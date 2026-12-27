"""FreeCAD task panels for exact UV inset and directional curved extrusion."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import Part
from freeform_tools_general_edit_object import CAD as GeneralCAD
from freeform_tools_solid_object import vec
from freeform_tools_curved_local_core import cells, inset, direction, extrude, patch_data, metric_cells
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
    def local_sweep(self,source,index,n,distance):
        from freeform_tools_extrusion_geometry import sweep
        return sweep(source,index,n,distance)
    def prism(self,f,d):return f.extrude(vec(tuple(d)))
    def intersection(self,a,b):return a.common(b)
    def union(self,a,b):return a.fuse(b)
    def subtract(self,a,b):return a.cut(b)
    def volume(self,s):return 0. if s.isNull() else s.Volume
    def confirm_relief_direction(self,source,result,old,new,bounds,distance):
        # The constructed surface and BOP have already been checked. In
        # case of contradictory numerical mass integration, verify material
        # actually changes between the old and new surfaces.
        from freeform_tools_extrusion_geometry import confirm_relief
        return confirm_relief(source,result,old,new,bounds,distance)
    def check_blind(self,s,index,tool):
        # Contact along the original rim is allowed; any other contact is not.
        face=s.Faces[index];rim=face.OuterWire if len(face.Wires)==1 else Part.Compound(face.Wires)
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
        layout=self.setup(o,name,'Inset — insertar cara interior','')
        name=self.name
        self.face=self.source.getElement(name);self.index=int(name[4:])-1
        self.adaptive=None;self.adaptive_info=None
        try:cells(CAD(),self.face,.7);self.uv_compatible=True
        except ValueError:
            from freeform_tools_inset_adaptive import uv_domain
            uv_domain(self.face);self.uv_compatible=False
        row=QtWidgets.QFormLayout();self.mode=QtWidgets.QComboBox()
        self.mode.addItems(_fflist(['Margen interior aproximado (mm)','Escala UV (%)','Margen adaptativo (mm)']));row.addRow(_fftr('Modo'),self.mode)
        self.mode.setToolTip(_fftr('El margen adaptativo sigue la distancia estimada sobre la propia superficie. Los otros dos modos conservan la partición UV.'))
        self.scale=MovePanel.spin(5.,95.,70.,' %',1,5.);row.addRow(_fftr('Escala interior'),self.scale)
        self.margin=MovePanel.spin(.00001,1e8,max(.00001,.2*self.face.Area/max(self.face.OuterWire.Length,1e-9)),' mm',5,.1)
        row.addRow(_fftr('Margen interior'),self.margin);self.margin.setToolTip(_fftr('Distancia interior aproximada en milímetros; el margen adaptativo calcula un contorno libre sobre la superficie.'))
        layout.addLayout(row);self.fields=[self.scale,self.margin];self.finish(layout)
        if not self.uv_compatible:
            for i in (0,1):self.mode.model().item(i).setEnabled(False)
        self.mode.setCurrentIndex(1 if self.uv_compatible else 2);self.mode.currentIndexChanged.connect(self.change_mode);self.scale.valueChanged.connect(self.redraw);self.margin.valueChanged.connect(self.redraw);self.change_mode()
    def change_mode(self,*args):
        mode=self.mode.currentIndex();scaled=mode==1;self.scale.setEnabled(scaled);self.margin.setEnabled(not scaled)
        self.suffix=' — Inset adaptativo' if mode==2 else ' — Inset UV curvo';self.redraw()
    def values(self):
        mode=self.mode.currentIndex();return mode,self.scale.value()/100 if mode==1 else self.margin.value()
    def domains(self):
        mode,v=self.values()
        if mode==1:return cells(CAD(),self.face,v),None
        return metric_cells(CAD(),self.face,v)
    def adaptive_prepared(self):
        if self.adaptive is None:
            from freeform_tools_inset_adaptive import AdaptiveInset
            self.adaptive=AdaptiveInset(self.face)
        return self.adaptive
    def target(self):
        mode,v=self.values()
        if mode==2:
            wire,self.adaptive_info=self.adaptive_prepared().preview(v)
            return wire
        domains,self.metric_range=self.domains()
        return CAD().full_patch(self.face,domains[4]).OuterWire
    def description(self):
        mode,v=self.values()
        if mode==1:return 'Escala UV %.1f %%. El margen físico puede variar.'%(v*100)
        if mode==2:
            info=self.adaptive_info
            note=_fftr('Margen adaptativo: %.4g mm. Distancia superficial estimada: %.4g–%.4g mm.'%(v,info['minimum'],info['maximum']))
            if info['style']=='polygon':note+=' '+_fftr('Contorno aproximado por tramos.')
            if 'new_faces' in info:note+=' '+_fftr('Regiones resultantes: %d.'%info['new_faces'])
            return note
        lo,hi=self.metric_range
        return 'Margen aproximado: %.4g mm. Intervalo muestreado sobre líneas UV: %.4g–%.4g mm.'%(v,lo,hi)
    def redraw(self,*args):
        super().redraw(*args)
        if self.closed or self.overlay is None:return
        for w in self.face.Wires:
            if not w.isSame(self.face.OuterWire):self.draw_wire(self.overlay,w,(.25,.85,.95),2)
    def check(self):
        super().check()
        if self.cache is not None:self.status.setText(self.status.text()+'\n'+_fftr(self.description()))
    def calculate(self):
        mode,v=self.values()
        if mode==2:
            from freeform_tools_inset_adaptive import build
            result,self.adaptive_info=build(self.source,self.index,v,self.adaptive_prepared())
            return result
        return inset(CAD(),self.source,self.index,v if mode==1 else .7,margin=None if mode==1 else v)

def trimmed_direction(face):
    """Normal at an actual interior point of a trimmed CAD surface."""
    center=face.CenterOfMass;a,b,c,d=face.ParameterRange
    try:
        u,v=face.Surface.parameter(center)
        if face.isPartOfDomain(u,v):
            n=np.asarray(vec_to_xyz(face.normalAt(u,v)),float)
            if np.isfinite(n).all() and np.linalg.norm(n)>0:return n/np.linalg.norm(n)
    except Exception:pass
    candidates=[]
    for u in np.linspace(a,b,17):
        for v in np.linspace(c,d,17):
            try:
                if not face.isPartOfDomain(float(u),float(v)):continue
                q=face.valueAt(float(u),float(v));n=np.asarray(vec_to_xyz(face.normalAt(float(u),float(v))),float)
                if np.isfinite(n).all() and np.linalg.norm(n)>0:candidates.append(((q-center).Length,n))
            except Exception:continue
    if not candidates:raise ValueError('No se pudo determinar una normal de la cara recortada.')
    n=min(candidates,key=lambda x:x[0])[1];return n/np.linalg.norm(n)

def vec_to_xyz(p):return (p.x,p.y,p.z)

class SurfaceExtrudePanel(SurfaceLocalPanel):
    suffix=' — Extrusión de superficie curva'
    def __init__(self,o,name):
        layout=self.setup(o,name,'Extrusión de superficie curva','Modo convencional: traslada la cara según su normal central y genera paredes. Modo suave: crea un relieve o depresión con meseta central, transición progresiva y contorno fijo; reconstrucción B-spline local. El relieve suave requiere una región UV rectangular sin polos ni agujeros. Distancia negativa: hacia dentro.')
        name=self.name
        self.face=self.source.getElement(name);self.index=int(name[4:])-1
        try:self.bounds=patch_data(CAD(),self.face)
        except ValueError:
            self.bounds=None
            self.normal=trimmed_direction(self.face)
        else:self.normal=direction(CAD(),self.face)
        initial=max(.00001,.1*self.face.Area/max(self.face.OuterWire.Length,1e-9))
        row=QtWidgets.QFormLayout();self.mode=QtWidgets.QComboBox();self.mode.addItems(_fflist(['Convencional — paredes','Suave — relieve o depresión']));row.addRow(_fftr('Modo'),self.mode)
        self.distance=MovePanel.spin(-1e8,1e8,initial,' mm',5,.1);row.addRow(_fftr('Distancia (+ / −)'),self.distance)
        self.scale=MovePanel.spin(10.,80.,50.,' %',1,5.);row.addRow(_fftr('Escala UV de la meseta'),self.scale);self.scale.setEnabled(False)
        if self.bounds is None:
            self.mode.model().item(1).setEnabled(False)
            self.mode.setToolTip(_fftr('En caras curvas recortadas se admite la extrusión convencional; el relieve suave necesita un parche UV rectangular.'))
        layout.addLayout(row);self.fields=[self.distance,self.scale];self.finish(layout)
        self.mode.currentIndexChanged.connect(self.change_mode);self.distance.valueChanged.connect(self.redraw);self.scale.valueChanged.connect(self.redraw)
    def change_mode(self,*args):
        soft=bool(self.mode.currentIndex());self.scale.setEnabled(soft);self.suffix=' — Relieve suave' if soft else ' — Extrusión de superficie curva';self.redraw()
    def values(self):return (self.mode.currentIndex(),self.distance.value(),self.scale.value())
    def target(self):
        mode,d,s=self.values()
        w=(CAD().full_patch(self.face,cells(CAD(),self.face,s/100)[4]).OuterWire if mode else Part.Compound(self.face.Wires) if self.bounds is None else self.face.OuterWire).copy();w.translate(vec(tuple(self.normal*d)));return w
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
        self.relief_info=None;return extrude(CAD(),self.source,self.index,d,normal=self.normal if self.bounds is None else None)
    def check(self):
        super().check()
        if self.cache is not None and self.mode.currentIndex() and getattr(self,'relief_info',None):
            i=self.relief_info;self.status.setText(_fftr(self.status.text()+'\nAjuste %.6g mm; borde %.6g mm; desviación tangencial %.3f°. Método: %s; grados U/V %d/%d.'%(i['error'],i['rim'],i['angle'],('NURBS nativa' if i['rational'] else 'B-spline nativa') if i['native_knots'] else 'adaptativo',*i['degree'])))
