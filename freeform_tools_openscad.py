"""Optional OpenSCAD discovery and consent-driven portable installation.
No network access or file writes during discovery. Never changes OS security settings.
The GUI owns user consent; this module has no FreeCAD/Qt import at module load.
"""
import hashlib
import json
import os
import platform
import shutil
import stat
import subprocess
import tempfile
import time
import urllib.request
import urllib.parse
import zipfile
from pathlib import Path, PurePosixPath

VERSION = '2021.01'
URL = 'https://files.openscad.org/OpenSCAD-2021.01-x86-64.zip'
SHA256 = 'fb0caabf5bbc89f8f2f80c10b79ae64d697aaff6efd58b2756f5d6270edb7ba7'
SIZE = 21884613
# Explicit, session-only QA switch. Never enabled by default or persisted.
PORTABLE_TEST = False


def supported():
    return os.name == 'nt' and platform.machine().lower() in ('amd64','x86_64')


def cache_root():
    import FreeCAD as App
    return Path(App.getUserAppDataDir()) / 'FreeFormTools3D' / 'engines' / 'OpenSCAD'


def install_dir(root):
    return Path(root) / (VERSION + '-win-x64')


def portable_executable(root):
    base = install_dir(root)
    try:
        data = json.loads((base / 'fft3d-install.json').read_text(encoding='utf8'))
        if data['sha256'] != SHA256 or data['version'] != VERSION:
            return None
        exe = (base / data['executable']).resolve()
        if not exe.is_relative_to(base.resolve()) or exe.name.lower() not in ('openscad.exe','openscad.com'):
            return None
        return str(exe) if exe.is_file() else None
    except (OSError,ValueError,TypeError,KeyError):
        return None


def managed_installation(root=None):
    """Return the verified portable cache directory, not a system installation."""
    if root is None: root=cache_root()
    return install_dir(root) if portable_executable(root) else None

def find_openscad(root=None, portable_only=None):
    if portable_only is None: portable_only = PORTABLE_TEST
    if root is None:
        try: root = cache_root()
        except (ImportError,AttributeError): pass
    # Prefer system install normally; portable test excludes it without uninstalling.
    if not portable_only:
        for name in ('openscad','openscad.exe'):
            exe = shutil.which(name)
            if exe: return exe
        candidates = []
        if os.name == 'nt':
            for key in ('ProgramFiles','ProgramW6432','ProgramFiles(x86)'):
                base = Path(os.environ.get(key,r'C:\Program Files'))
                candidates.append(base / 'OpenSCAD' / 'openscad.exe')
                candidates.extend(sorted(base.glob('OpenSCAD-*/openscad.exe'),reverse=True))
        elif platform.system() == 'Darwin':
            candidates.extend((Path('/Applications/OpenSCAD.app/Contents/MacOS/OpenSCAD'),Path.home() / 'Applications/OpenSCAD.app/Contents/MacOS/OpenSCAD'))
        for path in candidates:
            if path.is_file(): return str(path)
    if root is not None and (supported() or portable_only):
        return portable_executable(root)
    return None


def manifold_error(exc):
    if isinstance(exc,ModuleNotFoundError) and getattr(exc,'name',None)=='manifold3d':
        return 'Manifold not installed (optional).'
    message=str(exc)
    # Windows localized loader text varies; report suspected policy block only
    # when explicit policy text or Win32 ERROR_ACCESS_DISABLED_BY_POLICY appears.
    low=message.casefold()
    if getattr(exc,'winerror',None) in (1260,577) or any(t in low for t in ('application control policy','application control','control de aplicaciones','blocked by policy','directiva de control','code integrity')):
        return 'Manifold binary blocked by OS application-control/signature policy; security settings unchanged. '+message
    if isinstance(exc,(ImportError,OSError)):
        return 'Manifold installed or dependency present, but import/load failed (ABI, dependency or OS policy possible): '+message
    return message


def _check_progress(progress, phase, done, total):
    if progress is not None and progress(phase,done,total) is False:
        raise InterruptedError('OpenSCAD integration cancelled; no installation published.')


def _extract(archive, dest, progress):
    # Reject traversal, Windows ADS/reserved names, links, duplicate paths and ZIP bombs.
    with zipfile.ZipFile(archive) as z:
        infos=z.infolist(); total=sum(i.file_size for i in infos)
        if len(infos)>10000 or total>300*1024*1024:
            raise ValueError('Unexpected OpenSCAD archive size.')
        seen=set(); done=0
        for i in infos:
            raw=i.filename; parts=PurePosixPath(raw).parts
            if (not parts or raw.startswith('/') or '\\' in raw or any(x in ('.','..') or ':' in x or x.endswith(('.', ' ')) or x.split('.')[0].upper() in {'CON','PRN','AUX','NUL',*[f'COM{k}' for k in range(1,10)],*[f'LPT{k}' for k in range(1,10)]} for x in parts) or stat.S_ISLNK(i.external_attr>>16)):
                raise ValueError('Unsafe path in OpenSCAD ZIP.')
            key='/'.join(parts).casefold()
            if key in seen: raise ValueError('Duplicate path in OpenSCAD ZIP.')
            seen.add(key)
            path=dest.joinpath(*parts)
            if not path.resolve().is_relative_to(dest.resolve()): raise ValueError('Unsafe ZIP destination.')
            if i.is_dir(): path.mkdir(parents=True,exist_ok=True)
            else:
                path.parent.mkdir(parents=True,exist_ok=True)
                with z.open(i) as src, open(path,'xb') as dst:
                    while True:
                        chunk=src.read(256*1024)
                        if not chunk:break
                        dst.write(chunk);done+=len(chunk)
                        _check_progress(progress,'extract',done,total)
    exes=list(dest.rglob('openscad.exe'))
    if len(exes)!=1: raise ValueError('Expected exactly one openscad.exe in official package.')
    return exes[0]


def _probe(exe):
    # Exercise the same export path as mesh union. An OS block is not bypassed.
    with tempfile.TemporaryDirectory(prefix='fft3d_openscad_probe_') as folder:
        script=Path(folder)/'probe.scad'; out=Path(folder)/'probe.stl'
        script.write_text('cube([1,1,1]);\n',encoding='ascii')
        r=subprocess.run([str(exe),'--export-format','binstl','-o',str(out),str(script)],cwd=folder,capture_output=True,timeout=30)
        if r.returncode or not out.is_file() or out.stat().st_size!=684:
            raise RuntimeError('Portable OpenSCAD CLI probe failed: '+r.stderr.decode(errors='replace')[-700:])


def install_portable(root, progress=None):
    """Called ONLY after explicit GUI consent. Verify archive, extract at final path,
    probe there, and publish the readiness marker last. No directory rename after
    running the executable. Failures do not replace existing installs.
    """
    if not supported(): raise RuntimeError('Automatic portable integration is currently available only for Windows x64.')
    root=Path(root); dest=install_dir(root)
    existing=portable_executable(root)
    if existing:return existing
    root.mkdir(parents=True,exist_ok=True)
    if dest.exists():raise RuntimeError('An incomplete portable directory already exists: '+str(dest)+'; no files overwritten.')
    with tempfile.TemporaryDirectory(prefix='.fft3d-stage-',dir=root) as work:
        work=Path(work); archive=work/'package.zip'
        digest=hashlib.sha256();n=0;start=time.monotonic()
        _check_progress(progress,'download',0,SIZE)
        req=urllib.request.Request(URL,headers={'User-Agent':'FreeFormTools3D/0.29.29'})
        with urllib.request.urlopen(req,timeout=25) as response, open(archive,'xb') as stream:
            final=urllib.parse.urlsplit(response.geturl())
            if final.scheme!='https' or final.hostname!='files.openscad.org':raise ValueError('Unexpected OpenSCAD download host.')
            while True:
                if time.monotonic()-start>180:raise TimeoutError('OpenSCAD download time limit reached.')
                chunk=response.read(256*1024)
                if not chunk:break
                n+=len(chunk)
                if n>SIZE:raise ValueError('OpenSCAD download exceeds pinned size.')
                stream.write(chunk);digest.update(chunk)
                _check_progress(progress,'download',n,SIZE)
        if n!=SIZE or digest.hexdigest()!=SHA256:raise ValueError('OpenSCAD ZIP SHA-256 or size mismatch; package not executed.')
        # Claim only a new directory, after validating the archive. A directory
        # containing recently executed EXE/DLL files can be locked against rename
        # on Windows even after the subprocess exits. Probe at the final path.
        # Discovery ignores it until the readiness manifest is fully written.
        dest.mkdir(exist_ok=False)
        phase='extract'
        try:
            exe=_extract(archive,dest,progress)
            marker=dest/'fft3d-install.json'
            if marker.exists():raise ValueError('Reserved readiness manifest in OpenSCAD archive.')
            phase='probe'
            _check_progress(progress,'probe',0,1)
            _probe(exe)
            _check_progress(progress,'probe',1,1)
            phase='publish'
            rel=exe.relative_to(dest).as_posix()
            # Write last, exclusively. No executable tree is moved or replaced.
            with marker.open('x',encoding='utf8') as stream:
                json.dump({'version':VERSION,'sha256':SHA256,'executable':rel},stream,indent=2)
                stream.flush()
                os.fsync(stream.fileno())
            if not portable_executable(root):raise RuntimeError('Portable installation could not be located.')
        except BaseException as exc:
            # This invocation alone owns dest. Never delete an existing cache.
            # Remove readiness marker first if a late failure occurred.
            try:
                marker=dest/'fft3d-install.json'
                if marker.is_file():marker.unlink()
            except OSError:
                pass
            for delay in (0.,.2,.5,1.):
                if delay:time.sleep(delay)
                try:
                    shutil.rmtree(dest)
                    break
                except FileNotFoundError:
                    break
                except OSError:
                    continue
            if dest.exists():
                raise RuntimeError('OpenSCAD '+phase+' failed: '+str(exc)+
                    '; incomplete directory could not be removed (possibly locked). '
                    'Close FreeCAD/OpenSCAD and inspect this directory before retrying: '+str(dest)) from exc
            if hasattr(exc,'add_note'):exc.add_note('OpenSCAD installation phase: '+phase+'; destination: '+str(dest))
            raise
    result=portable_executable(root)
    if not result:raise RuntimeError('Portable installation could not be located.')
    return result
