"""Offscreen Qt/Coin panel checks with real documents and a simulated GUI host."""
import os
from pathlib import Path
import sys
from unittest.mock import Mock, patch
from contextlib import contextmanager

sys.path.insert(0, str(Path(__file__).resolve().parent))
import native_brep_0291


@contextmanager
def developer_panel(app):
    prefs = app.ParamGet('User parameter:BaseApp/Preferences/Mod/FreeFormTools3D')
    old = prefs.GetBool('MeshBRepDeveloperPanel', False)
    prefs.SetBool('MeshBRepDeveloperPanel', True)
    try:
        yield
    finally:
        prefs.SetBool('MeshBRepDeveloperPanel', old)


def exercise():
    handles = native_brep_0291.bootstrap()
    root = Path(sys.executable).parent.parent
    project = Path(__file__).resolve().parents[1]
    os.environ['QT_QPA_PLATFORM'] = 'offscreen'
    os.environ['QT_QPA_PLATFORM_PLUGIN_PATH'] = str(root/'lib/qt6/plugins/platforms')
    import FreeCAD as App
    import Part
    import MeshPart
    import FreeCADGui
    from PySide import QtWidgets
    from pivy import coin
    assert tuple(App.Version()[:3]) == ('26', '3', '0')
    application = QtWidgets.QApplication.instance() or QtWidgets.QApplication(['FFT'])
    assert application.platformName() == 'offscreen'
    coin.SoDB.init()
    sys.path.insert(0, str(project))
    gui = Mock()
    gui.Control.activeDialog.return_value = False
    gui.getDocument.return_value.getObject.return_value = None
    scene = coin.SoSeparator()
    gui.activeDocument.return_value.activeView.return_value.getSceneGraph.return_value = scene
    with patch.dict(sys.modules, {'FreeCADGui': gui}), developer_panel(App):
        import freeform_tools_brep_panel as panel
        import freeform_tools_i18n as i18n
        assert Path(panel.__file__).parent == project
        assert gui.addCommand.call_args.args[0] == 'FFT3D_MeshToBRep'
        cmd = gui.addCommand.call_args.args[1]
        panel.common.message = Mock(side_effect=AssertionError)
        for lang, shape, state, title in (
                ('es', Part.makeBox(10, 10, 10), 'complete', 'Reconstruir malla a BRep'),
                ('en', Part.makeCylinder(5, 10), 'partial', 'Reconstruct mesh to BRep'),
                ('en', Part.makeCylinder(5, 10), 'complete', 'Reconstruct mesh to BRep'),
                ('es', Part.makeCone(5,2,10), 'complete', 'Reconstruir malla a BRep'),
                ('en', Part.makeSphere(5, App.Vector(0,0,5)), 'complete', 'Reconstruct mesh to BRep')):
            doc = App.newDocument('FFTPanelTest', hidden=True)
            try:
                obj = doc.addObject('Mesh::Feature', 'Source')
                kind = type(shape.Faces[0].Surface).__name__
                quadric = kind in ('Sphere','Cone')
                obj.Mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=.008 if quadric else .1,
                                                  AngularDeflection=.14 if quadric else .5, Relative=False)
                obj.Placement = App.Placement(App.Vector(10, 20, 30), App.Rotation())
                doc.recompute()
                obj.Visibility = True
                before = panel.signature(obj)
                gui.Selection.getSelection.return_value = [obj]
                with patch.object(i18n, 'language', return_value=lang):
                    cmd.Activated()
                    task = panel.common.SESSION
                    assert task.form.windowTitle() == title
                    if quadric:
                        task.tol.setValue(.025)
                        field = task.cones if kind == 'Cone' else task.spheres
                        field.setChecked(False)
                        task.analyze_button.click()
                        assert not task.model.curved
                        field.setChecked(True)
                        assert task.model is None and not task.generate.isEnabled()
                    elif lang == 'en' and state == 'complete':
                        task.tol.setValue(.025)
                        task.balance.setChecked(True)
                    assert not task.generate.isEnabled()
                    task.analyze_button.click()
                    assert task.generate.isEnabled() and scene.getNumChildren() == 1
                    assert not obj.Visibility, (obj.ViewObject, task.info.toPlainText(), task.overlay, task.colors.isChecked())
                    task.colors.click()
                    assert scene.getNumChildren() == 0 and obj.Visibility
                    task.colors.click()
                    task.generate.click()
                    assert task.result.status == state, task.info.toPlainText()
                    task.tol.setValue(.02)
                    assert task.result is None and obj.Visibility and not task.generate.isEnabled()
                    task.analyze_button.click()
                    task.reject()
                    assert panel.common.SESSION is None and scene.getNumChildren() == 0 and obj.Visibility
                    assert len(doc.Objects) == 1
                    cmd.Activated()
                    task = panel.common.SESSION
                    if quadric:
                        task.tol.setValue(.025)
                    elif lang == 'en' and state == 'complete':
                        task.tol.setValue(.025)
                        task.balance.setChecked(True)
                    task.analyze_button.click()
                    task.generate.click()
                    print(lang, task.info.toPlainText())
                    assert task.accept()
                    assert panel.common.SESSION is None and scene.getNumChildren() == 0
                    out = doc.getObject('FFT3DMeshBRep')
                    assert out.FFT3DStatus == state and out.Shape.isValid()
                    assert out.FFT3DSourceHash == before and panel.signature(obj) == before
                    assert not obj.Visibility and out.Visibility
                    assert abs(out.Shape.optimalBoundingBox(False,False).ZMin - 30.) < 1e-5
                    assert bool(out.FFT3DPendingTriangles) == (state == 'partial')
                    if quadric:
                        assert out.FFT3DCones and out.FFT3DSpheres
                        assert ('Semiángulo' if kind == 'Cone' else 'Center (') in out.FFT3DReport
                    elif lang == 'en' and state == 'complete':
                        assert out.FFT3DBalanceRadius and 'Initial radius' in out.FFT3DReport
                        assert 'Axis (' in out.FFT3DReport and len(out.Shape.Faces) == 3
                    assert len(doc.Objects) == 2
                    cmd.Activated()
                    task = panel.common.SESSION
                    if quadric:
                        task.tol.setValue(.025)
                    task.analyze_button.click()
                    assert task.generate.isEnabled()
                    obj.Placement = App.Placement()
                    task.generate.click()
                    assert task.model is None and task.result is None
                    task.reject()
                    assert not obj.Visibility
            finally:
                App.closeDocument(doc.Name)
        from native_brep_0294 import box
        from native_brep_0295 import shapes
        from freeform_tools_mesh_cad import native_mesh
        for lang,band in (('es',False),('en',False),('es',True),('en',True)):
            doc = App.newDocument('FFTOrganicPanel',hidden=True)
            try:
                obj = doc.addObject('Mesh::Feature','Input')
                data = next(shapes())[1] if band else box()
                obj.Mesh = native_mesh(*data)
                obj.Visibility = True
                doc.recompute()
                before = panel.signature(obj)
                gui.Selection.getSelection.return_value = [obj]
                with patch.object(i18n,'language',return_value=lang):
                    cmd.Activated()
                    task = panel.common.SESSION
                    assert not task.freeform.isChecked() and not task.organic_tol.isEnabled()
                    task.freeform.setChecked(True)
                    task.analyze_button.click()
                    assert task.model.curved and task.organic_tol.isEnabled()
                    task.organic_tol.setValue(.05)
                    assert task.model is None and not task.generate.isEnabled()
                    task.analyze_button.click()
                    assert max(panel.region_colors(task.model,task.model.labels))==len(panel.COLORS)-1
                    task.generate.click()
                    assert task.result.status=='complete',task.info.toPlainText()
                    assert task.accept()
                    out = doc.getObject('FFT3DMeshBRep')
                    assert out.FFT3DFreeform and out.FFT3DSplineFaces==1
                    if band:
                        assert ('periódica' if lang=='es' else 'Periodic') in out.FFT3DReport
                        spline = next(g.Surface for g in out.Shape.Faces if type(g.Surface).__name__=='BSplineSurface')
                        assert spline.isUPeriodic() and out.FFT3DSplinePoles==spline.NbUPoles*spline.NbVPoles
                    else:
                        assert out.FFT3DSplinePoles==25
                    assert abs(out.FFT3DOrganicTolerance.Value-.05)<1e-8
                    assert ('amarillo' if lang=='es' else 'yellow') in out.FFT3DReport
                    assert ('Unión G0' if lang=='es' else 'G0 join') in out.FFT3DReport
                    assert len(out.Shape.Faces)==(3 if band else 6) and not out.Shape.check(True)
                    assert panel.signature(obj)==before
                    print('PASS B-spline panel',lang)
            finally:
                App.closeDocument(doc.Name)
    print('PASS Qt offscreen + Coin + FreeCAD documents, mocked GUI host')


if __name__ == '__main__':
    import native_brep_panel_0291
    native_brep_panel_0291.exercise()
