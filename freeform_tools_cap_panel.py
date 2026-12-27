"""Fallback editor for a planar end on a general BRep solid."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin
import freeform_tools_commands as common
from freeform_tools_commands import QtWidgets,MovePanel,vec,message,report
from freeform_tools_curved_extrude import CurvedExtrudePanel
from freeform_tools_curved_object import checked_shape
from freeform_tools_cap_object import CAD,build_cap
from freeform_tools_cap_core import cap_axis
from freeform_tools_inset_object import save_result

class LocalPanel(CurvedExtrudePanel):
    def setup(self,o,name,title,note):
        self.obj=o; self.doc=o.Document; self.name=name; self.source=checked_shape(o)
        self.original_source=self.source;self.preparation_notes=[]
        if isinstance(name,str):
            from freeform_tools_cad_input_recovery import prepare_selected
            self.source,mapped,self.preparation_notes=prepare_selected(self.source,(name,))
            self.name=mapped[0]
        self.view=Gui.activeDocument().activeView(); self.root=self.view.getSceneGraph(); self.overlay=None; self.closed=False
        self.form=QtWidgets.QWidget(); self.form.setWindowTitle(_fftr(title)); layout=QtWidgets.QVBoxLayout(self.form)
        self.form.setToolTip(_fftr(note))
        return layout
    def finish(self,layout):
        self.status=QtWidgets.QLabel();self.status.setWordWrap(True);layout.addWidget(self.status)
        b=QtWidgets.QPushButton(_fftr('Calcular vista CAD y validar'));b.clicked.connect(self.check);layout.addWidget(b)
        self.cache=None
    def draw_edge(self,layer,e,c,width,count):
        try:points=e.discretize(Number=count)
        except Exception:
            # Singular poles of a periodic support have no drawable segment.
            # Do not let a zero-length display edge invalidate a valid BRep.
            if e.Length<=1e-10:return
            raise
        if len(points)>1:self.line(layer,points,c,width)
    def draw_wire(self,layer,w,c,width):
        for e in w.Edges:self.draw_edge(layer,e,c,width,65)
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
            for e in s.Edges:self.draw_edge(self.overlay,e,(1.,.72,.13),2,41)
            from freeform_tools_organic_policy import solid_bop
            warnings=solid_bop(s)
            self.status.setText(_fftr('BRep válido; %d caras; volumen %.6g mm³. Vista alámbrica.'%(len(s.Faces),s.Volume))+('\n'+_fftr('Avisos BOP del resultado:')+' '+'; '.join(dict.fromkeys(warnings)) if warnings else ''))
        except Exception as exc:self.cache=None;self.status.setText(_fftr(str(exc)));message(exc);report(exc)
    def accept(self):
        try:
            for w in self.fields:w.interpretText()
            o=self.doc.getObject(self.obj.Name)
            if o is None or App.ActiveDocument!=self.doc:raise ValueError('El documento original ya no está activo.')
            now=checked_shape(o)
            if not now.isEqual(self.original_source) and now.exportBrepToString()!=self.original_source.exportBrepToString():raise ValueError('El sólido original cambió durante la edición.')
            s=self.cache[1] if self.cache is not None and self.cache[0]==self.values() else self.calculate()
            self.doc.openTransaction('FreeForm Tools 3D: '+self.suffix)
            try:
                out=save_result(self.doc,o,s,self.suffix)
                if self.source is not self.original_source:
                    from freeform_tools_organic_policy import store_warnings
                    store_warnings(out,self.preparation_notes,merge=True)
                if hasattr(self,'tag_result'):self.tag_result(out,s)
                self.doc.commitTransaction()
            except Exception:self.doc.abortTransaction();self.doc.recompute();raise
            Gui.Selection.clearSelection();self.cleanup();Gui.Control.closeDialog();return True
        except Exception as exc:message(exc);report(exc);return False

class CapPanel(LocalPanel):
    suffix=' — Extremo editado'
    def __init__(self,o,name,mode):
        layout=self.setup(o,name,'Editar extremo de sólido CAD','Edición local de una tapa plana extrema. Se conserva la región fuera del alcance. Se intenta un loft de cinco secciones reales; si falla, se prueban alternativas (transformación afín en desplazamientos, o loft de 7/3 secciones). La alternativa afín puede generar un cambio de tangencia en la unión. Crea una copia independiente.')
        name=self.name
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
    suffix=' — Inset'
    def __init__(self,o,name):
        from freeform_tools_inset_planar import planar_face,polygon_points,margin_reference
        layout=self.setup(o,name,'Inset — insertar cara interior','')
        name=self.name
        self.face=planar_face(self.source.getElement(name))
        self.points=polygon_points(self.source,name)
        self.holes=len(self.face.Wires)>1
        row=QtWidgets.QFormLayout();self.mode=QtWidgets.QComboBox()
        self.mode.addItems(_fflist(['Margen interior (mm)','Ancho conservado (%)' if self.holes else 'Escala uniforme (%)']))
        row.addRow(_fftr('Modo'),self.mode)
        self.mode.setToolTip(_fftr('Margen desde cada contorno. El porcentaje de una cara con agujeros aproxima el ancho de material conservado.' if self.holes else 'Margen constante o escala respecto al centro de la cara.'))
        self.scale=MovePanel.spin(.1,99.9,75.,' %',2,5.);row.addRow(_fftr('Ancho conservado' if self.holes else 'Escala interior'),self.scale)
        self.scale.setToolTip(_fftr('100 % corresponde a la cara original.'))
        initial=max(.00001,.2*margin_reference(self.face))
        self.margin=MovePanel.spin(.00001,1e8,initial,' mm',5,.1);row.addRow(_fftr('Margen interior'),self.margin)
        self.margin.setToolTip(_fftr('Distancia hacia el material desde todos los bordes.'));layout.addLayout(row)
        self.numbers=QtWidgets.QCheckBox(_fftr('Mostrar numeración de nuevos vértices'))
        if self.points is not None:layout.addWidget(self.numbers)
        else:self.numbers.hide()
        self.fields=[self.scale,self.margin];self.finish(layout)
        self.mode.currentIndexChanged.connect(self.change_mode);self.scale.valueChanged.connect(self.redraw);self.margin.valueChanged.connect(self.redraw);self.numbers.toggled.connect(self.redraw)
        if not self.holes and self.points is None:self.mode.setCurrentIndex(1)
        self.change_mode()
    def change_mode(self,*args):
        scaled=self.mode.currentIndex()==1;self.scale.setEnabled(scaled);self.margin.setEnabled(not scaled);self.redraw()
    def values(self):
        mode=self.mode.currentIndex();return mode,self.scale.value()/100 if mode else self.margin.value()
    def target(self):
        from freeform_tools_inset_planar import partitions,polygon_target
        from freeform_tools_curved_object import polygon
        mode,v=self.values()
        if self.points is not None:
            return polygon(polygon_target(self.points,self.face,mode,v)).OuterWire
        self.inset_info={}
        return partitions(self.face,mode,v,self.inset_info)[1]
    def description(self):
        mode,v=self.values()
        if self.holes and mode:
            from freeform_tools_inset_planar import margin_reference
            return 'Ancho conservado aproximado %.2f %%; margen %.5g mm.'%(v*100,(1-v)*margin_reference(self.face))
        return ('Escala interior %.2f %%.'%(100*v) if mode else 'Margen interior %.5g mm.'%v)+' La forma del sólido no cambia.'
    def redraw(self,*args):
        self.cache=None
        if self.closed or self.overlay is None:return
        self.overlay.removeAllChildren();pick=coin.SoPickStyle();pick.style.setValue(coin.SoPickStyle.UNPICKABLE);self.overlay.addChild(pick)
        light=coin.SoLightModel();light.model.setValue(coin.SoLightModel.BASE_COLOR);self.overlay.addChild(light)
        layer=coin.SoAnnotation();self.overlay.addChild(layer)
        try:
            for w in self.face.Wires:self.draw_wire(layer,w,(.25,.85,.95),2)
            self.draw_wire(layer,self.target(),(1.,.72,.13),3)
            if self.points is not None:
                from freeform_tools_inset_planar import polygon_target
                q=polygon_target(self.points,self.face,*self.values())
                for a,b in zip(self.points,q):self.line(layer,[vec(a),vec(b)],(.25,.85,.95),2)
                if self.numbers.isChecked():
                    from freeform_tools_vertex_labels import draw_labels
                    n=len(self.source.Vertexes);draw_labels(self.overlay,[v.Point for v in self.source.Vertexes]+[vec(p) for p in q],range(n,n+len(q)))
            detail=_fftr(self.description())
            if getattr(self,'inset_info',{}).get('approximate'):detail+='\n'+_fftr('Contorno interior aproximado; se conserva el borde original.')
            self.status.setText(detail)
        except Exception as exc:self.status.setText(_fftr(str(exc)))
    def check(self):
        super().check()
        if self.cache is not None and getattr(self,'inset_info',{}).get('approximate'):
            self.status.setText(self.status.text()+'\n'+_fftr('Contorno interior aproximado; se conserva el borde original.'))
    def calculate(self):
        from freeform_tools_inset_planar import build
        return build(self.source,self.name,*self.values(),self.points)
