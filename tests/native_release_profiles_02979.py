"""Offscreen Qt/FreeCAD checks of the four actual panel constructors and install UI."""
import os, sys, tempfile, types
from pathlib import Path
from unittest.mock import Mock, patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
for path in ('/usr/lib/freecad/lib','/usr/lib/freecad-python3/lib'):
    if Path(path).is_dir(): sys.path.insert(0,path)
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import FreeCAD as A, Part, MeshPart
try:
    from PySide import QtWidgets as Q
except ImportError:
    import PySide2
    sys.modules['PySide']=PySide2
    from PySide2 import QtWidgets as Q
from pivy import coin
app=Q.QApplication.instance() or Q.QApplication([])
gui=types.ModuleType('FreeCADGui')
gui.addCommand=Mock()
gui.getMainWindow=lambda:None
gui.activeDocument=lambda:types.SimpleNamespace(activeView=lambda:types.SimpleNamespace(getSceneGraph=lambda:coin.SoSeparator()))
gui.Selection=Mock();gui.Control=Mock();gui.Control.activeDialog.return_value=False
sys.modules['FreeCADGui']=gui

from freeform_tools_build import DEVELOPMENT
from freeform_tools_i18n import text
from freeform_tools_mesh_inspect_panel import MeshInspectionPanel
from freeform_tools_brep_panel import ReconstructionPanel,MeshToBRepCommand
from freeform_tools_cage import CagePanel
from freeform_tools_reconstruct import ReconstructPanel
from freeform_tools_mesh_cad import native_arrays
from freeform_tools_mesh_ffd import MeshField
import freeform_tools_openscad as engine

doc=A.newDocument('ProfileTest')
cad=doc.addObject('Part::Feature','Box');cad.Shape=Part.makeBox(8,10,12)
obj=doc.addObject('Mesh::Feature','MeshBox')
obj.Mesh=MeshPart.meshFromShape(Shape=cad.Shape,LinearDeflection=.1,AngularDeflection=.2,Relative=False)
doc.recompute()
field=MeshField(*native_arrays(obj.Mesh),0.)
view=types.SimpleNamespace(Visibility=True)
mesh_stub=types.SimpleNamespace(Document=doc,Name=obj.Name,Label=obj.Label,Mesh=obj.Mesh,ViewObject=view)
def has(panel,label):
    return any(b.text()==text(label) for b in panel.form.findChildren(Q.QPushButton))
for lang in ('es','en'):
    with patch('freeform_tools_i18n.language',return_value=lang):
        i=MeshInspectionPanel(obj,True)
        with patch('freeform_tools_brep_panel._view',return_value=view):
            b=ReconstructionPanel(obj)
            b.recognize()
            assert b.analysis is not None, b.status.text()
            assert b.details and not b.details.isHidden()
            if DEVELOPMENT: assert not b.export_diagnostic.isHidden()
            b.build()
            assert b.result is not None and b.result.shape.isValid(),b.status.text()
            assert not b.commit_button.isHidden(),b.status.text()
            if DEVELOPMENT:assert not b.export_diagnostic.isHidden()
            b.invalidate_analysis()
            if DEVELOPMENT: assert b.export_diagnostic.isHidden()
        with patch.object(CagePanel,'redraw'):
            c=CagePanel(mesh_stub,mesh_field=field)
        with patch.object(ReconstructPanel,'redraw'):
            r=ReconstructPanel(cad,['Face1','Face2'])
        for panel,label in [(i,'Guardar informe de inspección'),(b,'Guardar diagnóstico'),(c,'Guardar diagnóstico de malla'),(r,'Exportar diagnóstico')]:
            assert has(panel,label)==DEVELOPMENT,(label,lang)
        assert not has(i,'Abrir carpeta de OpenSCAD portátil')
        assert not hasattr(i,'engine_path') and not hasattr(i,'engine_folder')
        assert r.more.text()==text('Detalles y diagnóstico' if DEVELOPMENT else 'Detalles')
        i.run_inspection()
        assert i.report is not None,i.status.text()
        i.set_busy(True);i.set_busy(False)
        if DEVELOPMENT:
            assert i.export.isEnabled()
            with tempfile.TemporaryDirectory() as out:
                path=Path(out)/'inspection.txt'
                with patch.object(Q.QFileDialog,'getSaveFileName',return_value=(str(path),'Text')):
                    i.save_report()
                assert path.stat().st_size>0
        else:
            with patch.object(Q.QFileDialog,'getSaveFileName') as dialog:
                i.save_report();b.save_diagnostic();c.save_mesh_diagnostic();r.export_case()
                dialog.assert_not_called()
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            exe=str(engine.install_dir(root)/'openscad.exe')
            with patch.object(engine,'supported',return_value=True),patch.object(engine,'cache_root',return_value=root),patch.object(engine,'portable_executable',return_value=None),patch.object(engine,'install_portable',return_value=exe) as install,patch.object(Q.QMessageBox,'question',return_value=Q.QMessageBox.Yes),patch.object(Q.QMessageBox,'information') as info:
                assert i.offer_openscad()==exe
                install.assert_called_once();info.assert_called_once()
                assert str(engine.install_dir(root)) in info.call_args.args[2]
                assert str(root) not in i.status.text()
            with patch.object(engine,'supported',return_value=True),patch.object(engine,'cache_root',return_value=root),patch.object(engine,'portable_executable',return_value=exe),patch.object(engine,'install_portable') as install,patch.object(Q.QMessageBox,'question') as question,patch.object(Q.QMessageBox,'information') as info:
                assert i.offer_openscad()==exe
                question.assert_not_called();info.assert_not_called();install.assert_not_called()
            with patch.object(engine,'supported',return_value=True),patch.object(engine,'cache_root',return_value=root),patch.object(engine,'portable_executable',return_value=None),patch.object(engine,'install_portable') as install,patch.object(Q.QMessageBox,'question',return_value=Q.QMessageBox.No),patch.object(Q.QMessageBox,'information') as info:
                try:i.offer_openscad();raise AssertionError('Expected cancellation')
                except InterruptedError:pass
                install.assert_not_called();info.assert_not_called()
        print('PASS', 'development' if DEVELOPMENT else 'public',lang,'all four panels, recognition, inspection and simulated OpenSCAD install',flush=True)
A.closeDocument(doc.Name)
