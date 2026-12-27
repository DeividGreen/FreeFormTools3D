"""GUI commands to draw, link and show control polygons for spatial splines."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import os
import FreeCAD as App
import FreeCADGui as Gui
import freeform_tools_commands as common
from freeform_tools_commands import QtWidgets, vec, message, report
from freeform_tools_create import CreatePanel
from freeform_tools_spline_object import SplineProxy, is_spline, linked_splines
from freeform_tools_spline_math import sample_curve


def style_wire(wire):
    v=wire.ViewObject
    v.LineWidth=1.5; v.PointSize=8.; v.LineColor=(.83,.64,.20); v.PointColor=(1.,.75,.22)
    try: v.DisplayMode='Flat Lines'
    except Exception: pass
    try: v.DrawStyle='Dashed'
    except Exception: pass


def add_spline(doc,wire,label,degree):
    common.supported_wire(wire)
    obj=doc.addObject('Part::FeaturePython','FFT3DBSpline')
    obj.Label=label
    SplineProxy(obj,wire,degree)
    obj.ViewObject.Proxy=0
    obj.ViewObject.LineColor=(.22,.68,.94); obj.ViewObject.LineWidth=3.
    # Small tessellation error for a smooth view; the underlying edge is exact.
    try: obj.ViewObject.Deviation=.1
    except Exception: pass
    doc.recompute()
    if obj.Shape.isNull() or not obj.Shape.isValid() or len(obj.Shape.Edges)!=1:
        raise ValueError('FreeCAD no pudo generar la B-spline.')
    wire.ViewObject.Visibility=True
    return obj


def make_spline(doc,points,label,degree):
    import Draft
    if App.ActiveDocument!=doc: raise ValueError('Activa el documento original.')
    doc.openTransaction('FreeForm Tools 3D: crear B-spline')
    try:
        wire=Draft.make_wire(points,closed=False,face=False)
        if wire is None: raise ValueError('No se pudo crear el polígono de control.')
        wire.Label=label+' — Polos'
        style_wire(wire); doc.recompute()
        obj=add_spline(doc,wire,label,degree)
        doc.commitTransaction(); return obj
    except Exception:
        doc.abortTransaction(); doc.recompute(); raise


def ready():
    if hasattr(Gui.Control,'activeDialog') and Gui.Control.activeDialog(): raise ValueError('Cierra primero el panel de tareas activo.')


def reveal(obj):
    Gui.Selection.clearSelection(); Gui.Selection.addSelection(obj)


class SplinePanel(CreatePanel):
    def __init__(self,doc):
        self.curve_geometry=None
        super().__init__(doc)
        self.form.setWindowTitle(_fftr('Dibujar B-spline 3D'))
        self.label.setText(_fftr('B-spline 3D'))
        self.degree=QtWidgets.QSpinBox(); self.degree.setRange(2,5); self.degree.setValue(3)
        form=QtWidgets.QFormLayout(); form.addRow(_fftr('Grado solicitado'),self.degree)
        self.form.layout().insertLayout(2,form)
        self.degree.setToolTip(_fftr('Los clics y XYZ definen polos (no puntos de paso). La curva azul se actualiza al añadir polos. Grado efectivo ≤ polos − 1.'))
        self.degree.valueChanged.connect(self.redraw)

    def activate(self):
        super().activate()
        from pivy import coin
        sep=coin.SoSeparator(); c=coin.SoBaseColor(); c.rgb.setValue(.22,.75,1.); sep.addChild(c)
        style=coin.SoDrawStyle(); style.lineWidth.setValue(3.); sep.addChild(style)
        coord=coin.SoCoordinate3(); sep.addChild(coord); line=coin.SoLineSet(); sep.addChild(line)
        switch=coin.SoSwitch(); switch.addChild(sep); switch.whichChild.setValue(-1); self.overlay.addChild(switch)
        self.curve_geometry=(switch,coord,line,'line'); self.redraw()

    def redraw(self,*args):
        super().redraw()
        if self.closed or self.overlay is None or self.curve_geometry is None: return
        self.draw(self.curve_geometry,sample_curve(self.points,self.degree.value()) if len(self.points)>=2 else [])

    def accept(self):
        try:
            if len(self.points)<3: raise ValueError('Añade al menos tres polos; cuatro o más permiten grado 3.')
            obj=make_spline(self.doc,[vec(p) for p in self.points],self.label.text().strip() or 'B-spline 3D',self.degree.value())
        except Exception as e: message(e); return False
        self.cleanup(); Gui.Control.closeDialog()
        try: reveal(obj); self.view.fitAll()
        except Exception: pass
        return True


class DrawSplineCommand:
    def GetResources(self): return {'Pixmap':os.path.join(common.ICONS,'spline.svg'),'MenuText':_fftr('Dibujar B-spline 3D'),'ToolTip':_fftr('Dibuja los polos XYZ de una curva B-spline espacial abierta.')}
    def IsActive(self): return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        panel=None
        try:
            ready(); panel=SplinePanel(App.ActiveDocument); common.SESSION=panel
            Gui.Selection.clearSelection(); from freeform_tools_ui_help import compact_panel;compact_panel(panel);Gui.Control.showDialog(panel); panel.activate()
        except Exception as e:
            if panel is not None:
                panel.cleanup()
                try: Gui.Control.closeDialog()
                except Exception: pass
            message(e); report(e)


class LinkSplineCommand:
    def GetResources(self): return {'Pixmap':os.path.join(common.ICONS,'spline_link.svg'),'MenuText':_fftr('B-spline desde polilínea'),'ToolTip':_fftr('Usa los vértices de una polilínea Draft como polos de control vinculados.')}
    def IsActive(self): return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        try:
            ready(); wire=common.selected_one().Object; common.supported_wire(wire)
            if len(wire.Points)<3: raise ValueError('Selecciona una polilínea de al menos tres vértices.')
            if linked_splines(wire): raise ValueError('Esta polilínea ya controla una B-spline. Selecciona la curva existente.')
            degree,ok=QtWidgets.QInputDialog.getInt(Gui.getMainWindow(),_fftr('B-spline desde polilínea'),_fftr('Grado solicitado (limitado por el número de polos):'),3,2,5,1)
            if not ok: return
            doc=wire.Document; doc.openTransaction('FreeForm Tools 3D: vincular B-spline')
            try:
                obj=add_spline(doc,wire,wire.Label+' — B-spline',degree); doc.commitTransaction()
            except Exception:
                doc.abortTransaction(); doc.recompute(); raise
            reveal(obj)
        except Exception as e: message(e); report(e)


class TogglePolesCommand:
    def GetResources(self): return {'Pixmap':os.path.join(common.ICONS,'spline_poles.svg'),'MenuText':_fftr('Mostrar / ocultar control de curva'),'ToolTip':_fftr('Selecciona una curva o su polilínea de control para mostrar u ocultar polos o puntos de paso.')}
    def IsActive(self): return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        try:
            ready(); obj=common.selected_one().Object
            if is_spline(obj): spline=obj; wire=obj.ControlPolygon
            else:
                curves=linked_splines(obj)
                if len(curves)!=1: raise ValueError('Selecciona una B-spline de FreeForm Tools 3D o su polígono de control.')
                spline=curves[0]; wire=obj
            if wire is None: raise ValueError('Falta el polígono de control.')
            wire.ViewObject.Visibility=not wire.ViewObject.Visibility
            # Select the visible spline when hiding the polygon; clear otherwise for pole picking.
            Gui.Selection.clearSelection()
            if not wire.ViewObject.Visibility: Gui.Selection.addSelection(spline)
        except Exception as e: message(e); report(e)

Gui.addCommand('FFT3D_DrawSpline',DrawSplineCommand())
Gui.addCommand('FFT3D_LinkSpline',LinkSplineCommand())
Gui.addCommand('FFT3D_TogglePoles',TogglePolesCommand())
