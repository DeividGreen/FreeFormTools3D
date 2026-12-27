"""Whole-solid localized twist panel, in addition to legacy face commands."""
import numpy as np
from pivy import coin
import FreeCADGui as Gui
from freeform_tools_axial_controls import AxialControls
from freeform_tools_commands import QtWidgets, MovePanel, vec
from freeform_tools_i18n import text as tr,texts as trs
from freeform_tools_global_twist import GlobalTwistPanel
from freeform_tools_local_axis_core import LocalAxisField,build_local_axis


class LocalAxisPanel(GlobalTwistPanel):
    transaction_name = 'FreeForm Tools 3D: torsión localizada CAD'
    result_suffix = ' — Torsión localizada'

    def __init__(self,obj):
        super().__init__(obj)
        self.form.setWindowTitle(tr('Torsión localizada CAD'))
        controls=self.form.layout().itemAt(0).layout()
        self.mode=QtWidgets.QComboBox()
        self.mode.addItems(trs(['Transición: extremo girado','Local: ambos extremos fijos']))
        controls.addRow(tr('Tipo de influencia'),self.mode)
        self.view=Gui.activeDocument().activeView()
        b=self.source.BoundBox
        bounds=((b.XMin,b.XMax),(b.YMin,b.YMax),(b.ZMin,b.ZMax))
        self.sections=AxialControls(self,controls,('Inicio del tramo','Final del tramo'),(20.,80.),self.section_frame,bounds,(0.,100.))
        self.reverse.setText(tr('Invertir sentido del eje'))
        self.axis.currentIndexChanged.connect(self.sections.reset_drag)
        self.reverse.toggled.connect(self.sections.reset_drag)
        self.mode.currentIndexChanged.connect(self.redraw)

    def activate(self):
        self.sections.activate()
        super().activate()

    def cleanup(self):
        self.sections.cleanup()
        super().cleanup()

    def section_frame(self):
        base,a,length=self.frames[self.axis.currentIndex()]
        if self.reverse.isChecked():base,a=base+length*a,-a
        return base,a,length

    def field(self):
        base,a,length=self.section_frame()
        lo,hi=self.sections.values()
        f=LocalAxisField(base,a,length,self.angle.value(),lo/100.,
                         hi/100.,self.mode.currentIndex()==1)
        self.span.setText(tr('Tramo: %.4f – %.4f mm (longitud total %.4f mm).' %
                             (f.start*length,f.end*length,length)))
        return f

    def redraw(self,*args):
        self.cache=None
        if self.closed or self.overlay is None:return
        self.overlay.removeAllChildren()
        pick=coin.SoPickStyle();pick.style.setValue(coin.SoPickStyle.UNPICKABLE);self.overlay.addChild(pick)
        light=coin.SoLightModel();light.model.setValue(coin.SoLightModel.BASE_COLOR);self.overlay.addChild(light)
        try:
            self.sections.draw()
            f=self.field()
            for ps in self.samples:
                q=f(ps)
                changed=np.max(np.linalg.norm(q-ps,axis=1))>1e-7
                self.line(self.overlay,[vec(tuple(p)) for p in q],(1.,.78,.13) if changed else (.55,.55,.55),1)
            lo,hi=f.base,f.base+f.axis*f.length
            self.line(self.overlay,[vec(tuple(lo)),vec(tuple(hi))],(.25,.8,1.),1)
            marks=[f.base+t*f.axis*f.length for t in (f.start,f.end)]
            self.line(self.overlay,[vec(tuple(p)) for p in marks],(.25,.8,1.),4)
            if f.peak:
                self.sphere(self.overlay,vec(tuple((marks[0]+marks[1])/2)),max(f.length*.012,1e-4),(1.,.78,.13))
            self.status.setText(tr('Vista teórica · %d caras. Validación CAD pendiente.' % len(self.source.Faces)))
        except Exception as exc:self.status.setText(tr(str(exc)))

    def calculate(self):
        self.sections.commit();self.angle.interpretText()
        f=self.field()
        key=(tuple(f.base),tuple(f.axis),f.length,f.angle,f.start,f.end,f.peak)
        if self.cache is None or self.cache[0]!=key:
            s,info=build_local_axis(self.source,f)
            self.cache=key,s,info
        return self.cache[1:]
