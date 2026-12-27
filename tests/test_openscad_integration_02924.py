import hashlib,io,os,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch,Mock
import freeform_tools_openscad as e
import freeform_tools_mesh_union as u

class Response(io.BytesIO):
    def geturl(self):return e.URL

def archive(entries=None):
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w') as z:
        for name,value in (entries or {'OpenSCAD-2021.01/openscad.exe':b'fixture only','OpenSCAD-2021.01/COPYING':b'license fixture'}).items():z.writestr(name,value)
    return b.getvalue()

class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
    def install(self,data,**kwargs):
        with patch.object(e,'supported',return_value=True),patch.object(e,'SIZE',len(data)),patch.object(e,'SHA256',hashlib.sha256(data).hexdigest()),patch.object(e.urllib.request,'urlopen',side_effect=lambda *a,**k:Response(data)) as download,patch.object(e,'_probe') as probe:
            path=e.install_portable(self.root,**kwargs)
            self.assertEqual(e.install_portable(self.root),path)
            self.assertEqual(e.find_openscad(self.root,portable_only=True),path)
            self.assertEqual(download.call_count,1);self.assertEqual(probe.call_count,1)
            return Path(path)
    def test_persistent_download_once(self):
        p=self.install(archive());self.assertTrue(p.is_file());self.assertTrue((p.parent/'COPYING').is_file());self.assertEqual(len(list(self.root.iterdir())),1)
    def test_managed_folder_only_for_ready_cache(self):
        self.assertIsNone(e.managed_installation(self.root))
        data=archive()
        with patch.object(e,'SHA256',hashlib.sha256(data).hexdigest()):
            self.install(data)
            self.assertEqual(e.managed_installation(self.root),e.install_dir(self.root))
            (e.install_dir(self.root)/'fft3d-install.json').unlink()
            self.assertIsNone(e.managed_installation(self.root))
    def test_hash_mismatch(self):
        data=archive()
        with patch.object(e,'supported',return_value=True),patch.object(e,'SIZE',len(data)),patch.object(e.urllib.request,'urlopen',return_value=Response(data)),patch.object(e,'_probe') as probe:
            with self.assertRaisesRegex(ValueError,'SHA-256'):e.install_portable(self.root)
            probe.assert_not_called();self.assertFalse(e.install_dir(self.root).exists());self.assertEqual(list(self.root.iterdir()),[])
    def test_traversal_rejected(self):
        with self.assertRaisesRegex(ValueError,'Unsafe'):self.install(archive({'../outside.exe':b'x'}))
        self.assertEqual(list(self.root.iterdir()),[])
    def test_cancel(self):
        with self.assertRaises(InterruptedError):self.install(archive(),progress=lambda phase,done,total:phase!='extract')
        self.assertEqual(list(self.root.iterdir()),[])
    def test_probe_failure_not_published(self):
        data=archive()
        with patch.object(e,'supported',return_value=True),patch.object(e,'SIZE',len(data)),patch.object(e,'SHA256',hashlib.sha256(data).hexdigest()),patch.object(e.urllib.request,'urlopen',return_value=Response(data)),patch.object(e,'_probe',side_effect=PermissionError('OS policy')):
            with self.assertRaises(PermissionError):e.install_portable(self.root)
        self.assertEqual(list(self.root.iterdir()),[])
    def test_unsupported_no_download(self):
        with patch.object(e,'supported',return_value=False),patch.object(e.urllib.request,'urlopen') as dl:
            with self.assertRaisesRegex(RuntimeError,'Windows x64'):e.install_portable(self.root)
            dl.assert_not_called()
    def test_existing_system_no_prompt(self):
        log=[];offer=Mock();report=object();prepared=([],None,None,None)
        with patch.object(u,'prepare',return_value=prepared),patch.object(u,'manifold_union',side_effect=ModuleNotFoundError(name='manifold3d')),patch.object(u,'native_union',side_effect=ValueError('bad')),patch.object(e,'find_openscad',return_value='installed'),patch.object(u,'openscad_union',return_value=(1,2)) as union,patch.object(u,'validate_union',return_value=(1,2,{})):
            self.assertEqual(len(list(u.union_candidates(report,None,log.append,offer))),1)
            offer.assert_not_called();union.assert_called_once_with([],exe='installed');self.assertTrue(any('not installed' in x for x in log))
    def test_missing_prompt_continues_same_preparation(self):
        offer=Mock(return_value='portable');log=[]
        with patch.object(u,'prepare',return_value=([],None,None,None)) as prep,patch.object(u,'manifold_union',side_effect=ImportError('Una directiva de Control de aplicaciones bloqueó este archivo.')),patch.object(u,'native_union',side_effect=ValueError('bad')),patch.object(e,'find_openscad',return_value=None),patch.object(u,'openscad_union',return_value=(1,2)) as union,patch.object(u,'validate_union',return_value=(1,2,{})):
            self.assertEqual(len(list(u.union_candidates(object(),None,log.append,offer))),1)
            prep.assert_called_once();offer.assert_called_once();union.assert_called_once_with([],exe='portable');self.assertTrue(any('blocked by OS' in x for x in log))
    def test_cancelled_offer_no_union(self):
        with patch.object(e,'PORTABLE_TEST',True),patch.object(u,'prepare',return_value=([],None,None,None)),patch.object(e,'find_openscad',return_value=None),patch.object(u,'openscad_union') as union:
            self.assertEqual(list(u.union_candidates(object(),None,lambda x:None,Mock(side_effect=InterruptedError('cancel')))),[]);union.assert_not_called()
    def test_portable_only_does_not_use_system_or_other_engines(self):
        with patch.object(e.shutil,'which',return_value='system') as which:
            self.assertIsNone(e.find_openscad(self.root,portable_only=True));which.assert_not_called()
        with patch.object(e,'PORTABLE_TEST',True),patch.object(u,'prepare',return_value=([],None,None,None)),patch.object(u,'manifold_union') as m,patch.object(u,'native_union') as n,patch.object(e,'find_openscad',return_value='portable'),patch.object(u,'openscad_union',return_value=(1,2)),patch.object(u,'validate_union',return_value=(1,2,{})):
            self.assertEqual(len(list(u.union_candidates(object(),None,lambda x:None))),1);m.assert_not_called();n.assert_not_called()
    def test_preparation_failure_never_offers_download(self):
        offer=Mock()
        with patch.object(u,'prepare',side_effect=ValueError('nested')):
            self.assertEqual(list(u.union_candidates(object(),None,lambda x:None,offer)),[]);offer.assert_not_called()
    def test_manifold_classification(self):
        self.assertIn('not installed',e.manifold_error(ModuleNotFoundError(name='manifold3d')))
        self.assertIn('blocked by OS',e.manifold_error(ImportError('application control policy has blocked this file')))
        self.assertIn('import/load failed',e.manifold_error(ImportError('DLL not found')))
        self.assertEqual(e.manifold_error(ValueError('geometry failed')),'geometry failed')

if __name__=='__main__':unittest.main()
