"""Fallback editor for a planar end on a general BRep solid."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin
import freeform_tools_commands as common
from freeform_tools_commands import QtWidgets,MovePanel,vec,message,report
from freeform_tools_curved_extrude import CurvedExtrudePanel
from freeform_tools_curved_object import checked_shape
from freeform_tools_cap_object import CAD,InsetCAD,build_cap,build_scaled_inset,build_offset_inset
from freeform_tools_cap_core import cap_axis
from freeform_tools_inset_object import save_result

class LocalPanel(CurvedExtrudePanel):
    def setup(self,o,name,title,note):
        self.obj=o; self.doc=o.Document; self.name=name; self.source=checked_shape(o)
        self.view=Gui.activeDocument().activeView(); self.root=self.view.getSceneGraph(); self.overlay=None; self.closed=False
        self.form=QtWidgets.QWidget(); self.form.setWindowTitle(_fftr(title)); layout=QtWidgets.QVBoxLayout(self.form)
        self.form.setToolTip(_fftr(note))
        return layout
    def finish(self,layout):
        self.status=QtWidgets.QLabel();self.status.setWordWrap(True);layout.addWidget(self.status)
        b=QtWidgets.QPushButton(_fftr('Calcular vista CAD y validar'));b.clicked.connect(self.check);layout.addWidget(b)
        self.cache=None
    def draw_wire(self,layer,w,c,width):
        for e in w.Edges:self.line(layer,e.discretize(Number=65),c,width)
    def redraw(self,*args):
        self.cache=None
        if self.closed or self.overlay is None:return
        self.overlay.removeAllChildren();pick=coin.SoPickStyle();pick.style.setValue(coin.SoPickStyle.UNPICKABLE);self.overlay.addChild(pick)
        light=coin.SoLightModel();light.model.setValue(coin.SoLightModel.BASE_COLOR);self.overlay.addChild(light)
        layer=coin.SoAnnotation();self.overlay.addChild(layer)
        try:
            self.draw_wire(layer,self.face.OuterWire,(.25,.85,.95),2)
            self.draw_wire(layer,self.target(),(1.,.72,.13),3)
            self.status.setText(_fftr(self.description()))
        except Exception as exc:self.status.setText(_fftr(str(exc)))
    def check(self):
        try:
            for w in self.fields:w.interpretText()
            self.redraw();s=self.calculate();self.cache=(self.values(),s)
            for e in s.Edges:self.line(self.overlay,e.discretize(Number=41),(1.,.72,.13),2)
            self.status.setText(_fftr('BRep válido; %d caras; volumen %.6g mm³. Vista alámbrica.'%(len(s.Faces),s.Volume)))
        except Exception as exc:self.status.setText(_fftr(str(exc)));message(exc);report(exc)
    def accept(self):
        try:
            for w in self.fields:w.interpretText()
            o=self.doc.getObject(self.obj.Name)
            if o is None or App.ActiveDocument!=self.doc:raise ValueError('El documento original ya no está activo.')
            now=checked_shape(o)
            if not now.isEqual(self.source) and now.exportBrepToString()!=self.source.exportBrepToString():raise ValueError('El sólido original cambió durante la edición.')
            s=self.cache[1] if self.cache is not None and self.cache[0]==self.values() else self.calculate()
            self.doc.openTransaction('FreeForm Tools 3D: '+self.suffix)
            try:
                out=save_result(self.doc,o,s,self.suffix)
                if hasattr(self,'tag_result'):self.tag_result(out,s)
                self.doc.commitTransaction()
            except Exception:self.doc.abortTransaction();self.doc.recompute();raise
            Gui.Selection.clearSelection();self.cleanup();Gui.Control.closeDialog();return True
        except Exception as exc:message(exc);report(exc);return False

class CapPanel(LocalPanel):
    suffix=' — Extremo editado'
    def __init__(self,o,name,mode):
        layout=self.setup(o,name,'Editar extremo de sólido CAD','Edición local de una tapa plana extrema. Se conserva la región fuera del alcance. Se intenta un loft de cinco secciones reales; si falla, se prueban alternativas (transformación afín en desplazamientos, o loft de 7/3 secciones). La alternativa afín puede generar un cambio de tangencia en la unión. Crea una copia independiente.')
        self.face,self.center,self.axis,self.sign,self.bounds=cap_axis(CAD(),self.source,int(name[4:])-1)
        row=QtWidgets.QFormLayout();self.reach=MovePanel.spin(1.,95.,35.,' %',2,5.);row.addRow(_fftr('Alcance desde el extremo'),self.reach)
        self.shift=[MovePanel.spin(-1e5,1e5,0.,' mm',4,1.) for _ in range(3)]
        self.rotation=[MovePanel.spin(-90.,90.,0.,' °',3,5.) for _ in range(3)]
        self.scale=MovePanel.spin(.1,5.,1.,' ×',4,.1)
        for a,w in zip('XYZ',self.shift):row.addRow(_fftr('Desplazar '+a),w)
        for a,w in zip('XYZ',self.rotation):row.addRow(_fftr('Girar '+a),w)
        row.addRow(_fftr('Escala uniforme de tapa'),self.scale);layout.addLayout(row)
        self.fields=[self.reach]+self.shift+self.rotation+[self.scale];self.finish(layout)
        for w in self.fields:w.valueChanged.connect(self.redraw)
        (self.shift[0],self.rotation[0],self.scale)[min(2,max(0,mode))].setFocus()
    def values(self):return self.reach.value(),tuple(w.value() for w in self.shift),tuple(w.value() for w in self.rotation),self.scale.value()
    def target(self):
        _,d,r,k=self.values();return CAD().transform_wire(self.face,self.center,d,r,k)
    def description(self):
        lo,hi=self.bounds[self.axis];return 'Tramo reconstruido: %.5g mm desde la tapa. Contorno objetivo en amarillo; calcula el CAD para comprobar las uniones.'%((hi-lo)*self.reach.value()/100)
    def calculate(self):return build_cap(self.source,self.name,*self.values())

class ScaledInsetPanel(LocalPanel):
    suffix=' — Inset de contorno'
    def __init__(self,o,name):
        layout=self.setup(o,name,'Inset de contorno curvo','Elige margen interior constante en mm (desfase de contorno) o escala uniforme respecto al centroide. En caras cóncavas el escalado puede invadir el exterior. Se comprueba la contención antes de dibujar el contorno. Solo caras planas con un contorno, sin agujeros.')
        self.face=self.source.getElement(name);self.center,_,_=InsetCAD().cap_data(self.face);InsetCAD().simple_cap(self.face)
        row=QtWidgets.QFormLayout();self.mode=QtWidgets.QComboBox();self.mode.addItems(_fflist(['Margen interior (mm)','Escala uniforme']));row.addRow(_fftr('Modo'),self.mode)
        self.scale=MovePanel.spin(.001,.999,.75,' ×',4,.05);row.addRow(_fftr('Escala del contorno interior'),self.scale)
        initial=max(.00001,.2*self.face.Area/max(1e-8,self.face.OuterWire.Length))
        self.margin=MovePanel.spin(.00001,1e8,initial,' mm',5,.1);row.addRow(_fftr('Margen interior'),self.margin);layout.addLayout(row)
        # Preserve the familiar scale default when its preview is contained.
        try:InsetCAD().inset_faces(self.face,InsetCAD().transform_wire(self.face,self.center,(0,0,0),(0,0,0),.75));self.mode.setCurrentIndex(1)
        except Exception:self.mode.setCurrentIndex(0)
        self.fields=[self.scale,self.margin];self.finish(layout)
        self.mode.currentIndexChanged.connect(self.change_mode);self.scale.valueChanged.connect(self.redraw);self.margin.valueChanged.connect(self.redraw);self.change_mode()
    def change_mode(self,*args):
        scaled=self.mode.currentIndex()==1;self.scale.setEnabled(scaled);self.margin.setEnabled(not scaled);self.redraw()
    def values(self):
        mode=self.mode.currentIndex();return mode,self.scale.value() if mode else self.margin.value()
    def target(self):
        mode,v=self.values();cad=InsetCAD()
        if not mode:return cad.offset_wire(self.face,v)
        w=cad.transform_wire(self.face,self.center,(0,0,0),(0,0,0),v);cad.inset_faces(self.face,w);return w
    def description(self):
        mode,v=self.values();return ('Contorno interior a %.2f %% de escala.'%(100*v) if mode else 'Margen interior de %.5g mm.'%v)+' El volumen no cambia; validación BOP al aceptar.'
    def calculate(self):
        mode,v=self.values();return (build_scaled_inset if mode else build_offset_inset)(self.source,self.name,v)
