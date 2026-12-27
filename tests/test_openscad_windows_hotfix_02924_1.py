import hashlib
from pathlib import Path
from unittest.mock import patch
import pytest
import freeform_tools_openscad as e
from test_openscad_integration_02924 import archive, Response

@pytest.fixture
def setup_installer(tmp_path, monkeypatch):
    data=archive()
    monkeypatch.setattr(e,'supported',lambda:True)
    monkeypatch.setattr(e,'SIZE',len(data))
    monkeypatch.setattr(e,'SHA256',hashlib.sha256(data).hexdigest())
    return tmp_path, data

def test_windows_directory_rename_denied(setup_installer):
    root,data=setup_installer
    def probe(exe):
        assert exe.is_relative_to(e.install_dir(root))
        assert e.portable_executable(root) is None
        assert exe.is_file()
    with patch.object(e.urllib.request,'urlopen',side_effect=lambda *a,**k:Response(data)) as download, patch.object(Path,'rename',side_effect=PermissionError(5,'Access denied')) as rename, patch.object(e,'_probe',side_effect=probe) as test:
        path=e.install_portable(root)
        assert path==e.find_openscad(root,portable_only=True)
        assert e.install_portable(root)==path
        rename.assert_not_called();download.assert_called_once();test.assert_called_once()
    assert list(root.iterdir())==[e.install_dir(root)]

def test_cancel_after_successful_probe(setup_installer):
    root,data=setup_installer
    with patch.object(e.urllib.request,'urlopen',return_value=Response(data)),patch.object(e,'_probe') as probe:
        with pytest.raises(InterruptedError):
            e.install_portable(root,progress=lambda phase,done,total:not(phase=='probe' and done==1))
        probe.assert_called_once()
    assert not list(root.iterdir())

def test_incomplete_preexisting_directory_preserved(setup_installer):
    root,data=setup_installer
    dest=e.install_dir(root);dest.mkdir();(dest/'keep.txt').write_text('keep')
    with patch.object(e.urllib.request,'urlopen') as dl:
        with pytest.raises(RuntimeError,match='incomplete portable directory'):
            e.install_portable(root)
        dl.assert_not_called()
    assert (dest/'keep.txt').read_text()=='keep'
    assert e.portable_executable(root) is None

def test_cleanup_retries_on_transient_windows_lock(setup_installer):
    root,data=setup_installer
    original=e.shutil.rmtree;dest=e.install_dir(root);attempts=[]
    def remove(path,*args,**kwargs):
        if Path(path)==dest:
            attempts.append(path)
            if len(attempts)<3:raise PermissionError(5,'Access denied')
        return original(path,*args,**kwargs)
    with patch.object(e.urllib.request,'urlopen',return_value=Response(data)),patch.object(e,'_probe',side_effect=PermissionError('OS policy')),patch.object(e.shutil,'rmtree',side_effect=remove),patch.object(e.time,'sleep'):
        with pytest.raises(PermissionError,match='OS policy'):e.install_portable(root)
    assert len(attempts)==3
    assert not list(root.iterdir())

def test_cleanup_persistent_lock_reports_path(setup_installer):
    root,data=setup_installer
    original=e.shutil.rmtree;dest=e.install_dir(root)
    def remove(path,*args,**kwargs):
        if Path(path)==dest:raise PermissionError(5,'Access denied')
        return original(path,*args,**kwargs)
    with patch.object(e.urllib.request,'urlopen',return_value=Response(data)),patch.object(e,'_probe',side_effect=PermissionError('OS policy')),patch.object(e.shutil,'rmtree',side_effect=remove),patch.object(e.time,'sleep'):
        with pytest.raises(RuntimeError,match='incomplete directory could not be removed') as exc:
            e.install_portable(root)
        assert str(dest) in str(exc.value)
    assert e.portable_executable(root) is None
    assert dest.exists()
