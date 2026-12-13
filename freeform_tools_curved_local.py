"""FreeCAD task panels for exact UV inset and directional curved extrusion."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import Part
from freeform_tools_general_edit_object import CAD as GeneralCAD
from freeform_tools_solid_object import vec
from freeform_tools_curved_local_core import cells, inset, direction, extrude, patch_data
from freeform_tools_smooth_local_core import smooth_extrude, target_point
import numpy as np
from freeform_tools_cap_panel import LocalPanel
from freeform_tools_commands import QtWidgets, MovePanel

class CAD(GeneralCAD):
    def polynomial_spline(self,f):
        s=f.Surface
        if type(s).__name__!='BSplineSurface' or s.isURational() or s.isVRational() or s.isUPeriodic() or s.isVPeriodic():return None
        return ((s.getUKnots(),s.getUMultiplicities(),s.UDegree),(s.getVKnots(),s.getVMultiplicities(),s.VDegree))
    def native_relief_data(self,f,bounds):
        s=f.Surface
        if type(s).__name__!='BSplineSurface':raise ValueError('Soporte %s: se usa ajuste adaptativo.'%type(s).__name__)
        if s.isUPeriodic() or s.isVPeriodic():raise ValueError('Soporte B-spline periódico: se usa ajuste adaptativo.')
        s=s.copy();s.segment(*bounds)
        u=(s.getUKnots(),s.getUMultiplicities(),s.UDegree);v=(s.getVKnots(),s.getVMultiplicities(),s.VDegree)
        return u,v,np.asarray(s.getWeights(),float) if s.isURational() or s.isVRational() else None
    def make_relief_patch(self,f,p,ku,mu,kv,mv,du,dv,weights):
        s=Part.BSplineSurface();args=([[vec(tuple(x)) for x in row] for row in p],mu,mv,ku,kv,False,False,du,dv)
        s.buildFromPolesMultsKnots(*args) if weights is None else s.buildFromPolesMultsKnots(*args,weights.tolist())
        q=s.toShape()
        if str(q.Orientation)!=str(f.Orientation):q.reverse()
        return q
    def oriented_normal(self,f,u,v):return self.normal(f,u,v)
    def prism(self,f,d):return f.extrude(vec(tuple(d)))
    def intersection(self,a,b):return a.common(b)
    def union(self,a,b):return a.fuse(b)
    def subtract(self,a,b):return a.cut(b)
    def volume(self,s):return 0. if s.isNull() else s.Volume
    def check_blind(self,s,index,tool):
        # Contact along the original rim is allowed; any other contact is not.
        rim=s.Faces[index].OuterWire
        for i,f in enumerate(s.Faces):
            if i==index:continue
            hit=f.common(tool)
            if hit.isNull():continue
            if not hit.isValid() or hit.Faces:raise ValueError('El vaciado alcanza otra cara del sólido.')
            points=[v.Point for v in hit.Vertexes]
            for e in hit.Edges:points.extend(e.discretize(Number=17))
            if any(Part.Vertex(p).distToShape(rim)[0]>1e-6 for p in points):raise ValueError('El vaciado alcanza otra cara del sólido.')

class SurfaceLocalPanel(LocalPanel):
    def tag_result(self,out,s):
        # Prefer the general UV editor for compatible results. The actual
        # editing preparation remains deferred until the next operation.
        try:
            from freeform_tools_general_edit_object import model
            model(s)
        except ValueError:return
        out.addProperty('App::PropertyBool','FFT3DUVEditable','FreeForm Tools 3D').FFT3DUVEditable=True
        out.setEditorMode('FFT3DUVEditable',1)

class CurvedInsetPanel(SurfaceLocalPanel):
    suffix=' — Inset UV curvo'
    def __init__(self,o,name):
        layout=self.setup(o,name,'Inset sobre superficie curva (experimental)','Crea una cara interior y ocho regiones de borde sobre la superficie original. Escala en U/V, no margen constante en mm. No cambia la forma ni el volumen. Requiere un parche rectangular UV sin polos ni agujeros; admite lados con varias aristas.')
        self.face=self.source.getElement(name);self.index=int(name[4:])-1;cells(CAD(),self.face,.7)
        row=QtWidgets.QFormLayout();self.scale=MovePanel.spin(5.,95.,70.,' %',1,5.);row.addRow(_fftr('Escala UV interior'),self.scale);layout.addLayout(row);self.fields=[self.scale];self.finish(layout);self.scale.valueChanged.connect(self.redraw)
    def values(self):return (self.scale.value(),)
    def target(self):return CAD().full_patch(self.face,cells(CAD(),self.face,self.scale.value()/100)[4]).OuterWire
    def description(self):return 'Inset exacto en U/V. Escala %.1f %%; calcula CAD para ver las ocho regiones del borde.'%self.scale.value()
    def calculate(self):return inset(CAD(),self.source,self.index,self.scale.value()/100)

class SurfaceExtrudePanel(SurfaceLocalPanel):
    suffix=' — Extrusión de superficie curva'
    def __init__(self,o,name):
        layout=self.setup(o,name,'Extrusión de superficie curva (experimental)','Modo convencional: traslada la cara según su normal central y genera paredes. Modo suave: crea un relieve o depresión con meseta central, transición progresiva y contorno fijo; reconstrucción B-spline local. Ambos requieren una región UV rectangular sin polos ni agujeros. Distancia negativa: hacia dentro.')
        self.face=self.source.getElement(name);self.index=int(name[4:])-1;self.normal=direction(CAD(),self.face);self.bounds=patch_data(CAD(),self.face)
        initial=max(.00001,.1*self.face.Area/max(self.face.OuterWire.Length,1e-9))
        row=QtWidgets.QFormLayout();self.mode=QtWidgets.QComboBox();self.mode.addItems(_fflist(['Convencional — paredes','Suave — relieve o depresión']));row.addRow(_fftr('Modo'),self.mode)
        self.distance=MovePanel.spin(-1e8,1e8,initial,' mm',5,.1);row.addRow(_fftr('Distancia (+ / −)'),self.distance)
        self.scale=MovePanel.spin(10.,80.,50.,' %',1,5.);row.addRow(_fftr('Escala UV de la meseta'),self.scale);self.scale.setEnabled(False)
        layout.addLayout(row);self.fields=[self.distance,self.scale];self.finish(layout)
        self.mode.currentIndexChanged.connect(self.change_mode);self.distance.valueChanged.connect(self.redraw);self.scale.valueChanged.connect(self.redraw)
    def change_mode(self,*args):
        soft=bool(self.mode.currentIndex());self.scale.setEnabled(soft);self.suffix=' — Relieve suave' if soft else ' — Extrusión de superficie curva';self.redraw()
    def values(self):return (self.mode.currentIndex(),self.distance.value(),self.scale.value())
    def target(self):
        mode,d,s=self.values()
        w=(CAD().full_patch(self.face,cells(CAD(),self.face,s/100)[4]).OuterWire if mode else self.face.OuterWire).copy();w.translate(vec(tuple(self.normal*d)));return w
    def description(self):
        mode,d,s=self.values()
        if mode:return 'Relieve suave: %.5g mm; meseta UV %.1f %%. Amarillo: contorno objetivo y secciones aproximadas. El perímetro original queda fijo. Calcula CAD y valida.'%(d,s)
        return 'Desplazamiento de la cara: %.5g mm. Calcula CAD para comprobar paredes, volumen y BOP.'%d
    def redraw(self,*args):
        super().redraw(*args)
        if self.closed or self.overlay is None or not self.mode.currentIndex():return
        try:
            cad=CAD();_,d,s=self.values();scale=s/100;t=np.linspace(0,1,41)
            for k in (.25,.5,.75):
                for uv in ([(k,x) for x in t],[(x,k) for x in t]):
                    pts=[vec(tuple(target_point(cad,self.face,self.bounds,u,v,d,scale,self.normal))) for u,v in uv]
                    self.line(self.overlay,pts,(1.,.72,.13),2)
        except Exception as exc:self.status.setText(_fftr(str(exc)))
    def calculate(self):
        mode,d,s=self.values()
        if mode:
            result,info=smooth_extrude(CAD(),self.source,self.index,d,s/100);self.relief_info=info;return result
        self.relief_info=None;return extrude(CAD(),self.source,self.index,d)
    def check(self):
        super().check()
        if self.cache is not None and self.mode.currentIndex() and getattr(self,'relief_info',None):
            i=self.relief_info;self.status.setText(_fftr(self.status.text()+'\nAjuste %.6g mm; borde %.6g mm; desviación tangencial %.3f°. Método: %s; grados U/V %d/%d.'%(i['error'],i['rim'],i['angle'],('NURBS nativa' if i['rational'] else 'B-spline nativa') if i['native_knots'] else 'adaptativo',*i['degree'])))
