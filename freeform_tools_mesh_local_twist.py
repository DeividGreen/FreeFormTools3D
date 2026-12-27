"""Localized mesh twist using the established CAD interval controls.

The total mesh panel retains preview/validation/transaction handling.
Only the field, its controls and cache key are specialized here.
"""
import numpy as np
import FreeCADGui as Gui
from freeform_tools_axial_controls import AxialControls
from freeform_tools_commands import QtWidgets
from freeform_tools_i18n import text as tr,texts as trs
from freeform_tools_mesh_twist import MeshTwistPanel
from freeform_tools_mesh_axial import mesh_frame
from freeform_tools_local_axis_core import LocalAxisField


class MeshLocalTwistPanel(MeshTwistPanel):
    transaction_name='FreeForm Tools 3D: localized mesh twist'
    result_name='FFT3DMeshLocalTwist'
    result_label='Torsión localizada'
    method='Localized mesh twist 0.29.46'

    def __init__(self,obj):
        super().__init__(obj)
        self.form.setWindowTitle(tr('Torsión localizada de malla'))
        self.view=Gui.activeDocument().activeView()
        controls=self.form.layout().itemAt(0).layout()
        self.mode=QtWidgets.QComboBox()
        self.mode.addItems(trs(['Transición: extremo girado','Local: ambos extremos fijos']))
        controls.addRow(tr('Tipo de influencia'),self.mode)
        bounds=tuple(zip(self.points.min(axis=0).tolist(),self.points.max(axis=0).tolist()))
        self.sections=AxialControls(self,controls,('Inicio del tramo','Final del tramo'),(20.,80.),
                                    self.section_frame,bounds,(0.,100.))
        self.reverse.setText(tr('Invertir sentido del eje'))
        self.axis.currentIndexChanged.connect(self.sections.reset_drag)
        self.reverse.toggled.connect(self.sections.reset_drag)
        self.mode.currentIndexChanged.connect(self.redraw)

    def activate(self):
        self.sections.activate()
        super().activate()

    def section_frame(self):
        return mesh_frame(self.points,self.axis.currentIndex(),self.reverse.isChecked())

    def field(self):
        base,axis,length=self.section_frame()
        lo,hi=self.sections.values()
        f=LocalAxisField(base,axis,length,self.angle.value(),lo/100.,hi/100.,self.mode.currentIndex()==1)
        self.span.setText(tr('Tramo: %.4f – %.4f mm (longitud total %.4f mm).')%
                          (f.start*length,f.end*length,length))
        return f

    def key(self):
        return (*super().key(),*self.sections.values(),self.mode.currentIndex())

    def redraw(self,*args):
        if self.closed or self.overlay is None:return
        try:self.sections.draw()
        except Exception as exc:self.status.setText(str(exc))
        super().redraw(*args)

    def calculate(self):
        self.sections.commit()
        return super().calculate()

    def cleanup(self):
        self.sections.cleanup()
        super().cleanup()
