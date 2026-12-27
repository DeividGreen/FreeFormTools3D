"""Package either edition without modifying the source tree."""
import argparse
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
PROFILE = 'freeform_tools_build.py'
EXCLUDED = {'.git', '__pycache__', '.pytest_cache', '.mypy_cache', '.venv', 'venv'}


def build(profile, output_dir):
    if profile not in ('development', 'public'):
        raise ValueError('Unknown build profile')
    version = ET.parse(ROOT / 'package.xml').getroot().find('{*}version').text
    output_dir = Path(output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    tag = 'BETA' if profile == 'development' else 'PUBLIC'
    target = output_dir / f'FreeFormTools3D_{tag}_{version}.zip'
    temp = target.with_suffix('.zip.tmp')
    try:
        with ZipFile(temp, 'w', compression=ZIP_DEFLATED, compresslevel=9) as archive:
            for path in sorted(ROOT.rglob('*')):
                rel = path.relative_to(ROOT)
                if (any(part in EXCLUDED for part in rel.parts) or path.is_symlink()
                    or not path.is_file() or path.suffix.lower() in ('.pyc', '.pyo', '.zip', '.tmp')):
                    continue
                name = 'FreeFormTools3D/' + rel.as_posix()
                if rel.as_posix() == PROFILE:
                    content = '"""Packaging profile; public builds do not expose diagnostic exports."""\nDEVELOPMENT = '+str(profile == 'development')+'\n'
                    archive.writestr(name, content)
                else:
                    archive.write(path, name)
        with ZipFile(temp) as archive:
            if archive.testzip() is not None:
                raise RuntimeError('ZIP integrity check failed')
            assert 'FreeFormTools3D/' + PROFILE in archive.namelist()
        temp.replace(target)
    finally:
        if temp.exists(): temp.unlink()
    return target


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile', choices=('development','public'), default='development')
    parser.add_argument('--output-dir', type=Path, default=ROOT.parent)
    args = parser.parse_args()
    print(build(args.profile, args.output_dir))
