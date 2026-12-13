"""Exact polynomial patches from the FFD lattice; FreeCAD adapter and proxy."""
import FreeCAD as App
import Part
from freeform_tools_solid_object import vec,xyz
from freeform_tools_solid_math import bilinear_value
from freeform_tools_curved_object import checked_shape,polygon,close_faces
from freeform_tools_curved_edit_object import validate_source,same_keys
from freeform_tools_cage_math import (bounds_of,lattice,offsets,deform,check_field,patch_net,
    patch_points,is_planar_linear,sample_net)

TYPE='FFT3D_DeformationCage'


def source_data(s):
    points=[xyz(v.Point) for v in s.Vertexes]
    if len(s.Faces)>150:raise ValueError('Jaula: límite inicial de 150 caras.')
    try: specs=validate_source(s,points)
    except ValueError as exc: raise ValueError('La jaula actual solo deforma caras cuadrangulares planas o bilineales. Las superficies generales, contornos curvos y agujeros aún no están admitidos. '+str(exc)) from exc
    faces=[]
    for loop,spec in specs:
        if len(loop)!=4 or (spec is not None and (spec[5:]!=(1,1) or len(spec[0])!=2 or len(spec[0][0])!=2)):
            raise ValueError('Jaula: solo caras cuadrangulares planas convexas o B-splines bilineales de grado 1×1, sin agujeros.')
        faces.append((loop,[points[i] for i in loop],spec is not None))
    return points,faces,bounds_of(points)


def build_legacy(s,dims,controls,strict=True):
    points,data,bounds=source_data(s);delta=offsets(lattice(bounds,dims),controls)
    if max(abs(x) for d in delta for x in d)<=1e-12:return s.copy()
    check_field(bounds,dims,delta,strict=strict)
    target=[deform(p,bounds,dims,delta) for p in points];faces=[]
    for old,(loop,corners,curved) in zip(s.Faces,data):
        net,du,dv=patch_net(corners,bounds,dims,delta)
        # Verify the algebraic patch corners against the shared topology.
        if any((vec(p)-vec(target[i])).Length>1e-7 for p,i in zip(patch_points(net),loop)):
            raise ValueError('La superficie no coincide con sus vértices deformados.')
        a,b,c,d=corners
        for u,v in ((.23,.67),(.5,.5),(.79,.31)):
            expected=deform(bilinear_value(((a,d),(b,c)),u,v),bounds,dims,delta)
            if (vec(sample_net(net,u,v))-vec(expected)).Length>1e-7:
                raise ValueError('Error numérico al componer la superficie de la jaula.')
        if is_planar_linear(net,du,dv): f=polygon(patch_points(net))
        else:
            surf=Part.BSplineSurface();surf.buildFromPolesMultsKnots([[vec(p) for p in row] for row in net],[du+1,du+1],[dv+1,dv+1],[0.,1.],[0.,1.],False,False,du,dv);f=surf.toShape()
        if curved and str(old.Orientation)=='Reversed':f.reverse()
        faces.append(f)
    result=close_faces(faces,target,len(s.Edges))
    if same_keys(s,points)!=same_keys(result,target):raise ValueError('La jaula no conserva la conectividad del sólido.')
    return result


class PreparedCage:
    """One cached preparation per panel; persisted BaseBRep remains original."""
    def __init__(self,s,allow_direct=True):
        import numpy as np
        from freeform_tools_general_edit_object import CAD
        from freeform_tools_cage_general import prepare_model,model_lines,sphere_patches
        from freeform_tools_cage_math import preview_lines
        self.source=s;self.cad=CAD();self.cad.basic(s)
        b=s.optimalBoundingBox(False,False)
        self.bounds=((b.XMin,b.XMax),(b.YMin,b.YMax),(b.ZMin,b.ZMax))
        self.tol=max(1e-5,min(.005,float(b.DiagonalLength)*1e-4))
        if any(hi-lo<=1e-7 for lo,hi in self.bounds):raise ValueError('Caja de jaula degenerada.')
        self.kind='legacy';self.model=None;self.sphere=None;self.direct=None;self.last_method=None;self.direct_reason=None;self.field_min=None
        err=self.cad.bop_error(s)
        if err:raise ValueError('El original no supera BOP. Prepara CAD con J, N.\n'+err)
        # Keep the exact polynomial implementation for its supported inputs.
        try:
            _,faces,legacy_bounds=source_data(s)
        except ValueError:pass
        else:
            self.lines=[line for _,corners,_ in faces for line in preview_lines(corners)]
            self.lines=self.lines[::max(1,(len(self.lines)+159)//160)]
            # Exact polynomial engine uses vertex bounds, identical for these patches.
            self.bounds=legacy_bounds;return
        fs=s.Faces
        if fs and all(type(f.Surface).__name__=='Sphere' for f in fs):
            sph=fs[0].Surface;c=sph.Center;r=float(sph.Radius)
            if all((f.Surface.Center-c).Length<1e-7 and abs(float(f.Surface.Radius)-r)<1e-7 for f in fs) and abs(s.Volume-4*np.pi*r**3/3)<=max(1e-9,1e-6*s.Volume):
                self.kind='sphere';self.sphere=(xyz(c),r)
                self.bounds=tuple((a-r,a+r) for a in xyz(c));self.lines=[]
                for g in sphere_patches(*self.sphere,np.linspace(0,1,13)):
                    for i in (0,6,12):self.lines.extend((g[i,:],g[:,i]))
                return
        # Direct FFD is prepared without modifying the source or conforming it.
        # If unsupported, leave the original established workflow unchanged.
        from freeform_tools_cage_direct import DirectModel,should_try
        if allow_direct and should_try(self.cad,s):
            try:self.direct=DirectModel(self.cad,s)
            except Exception as exc:self.direct_reason=str(exc)
        if self.direct is not None:
            self.kind='direct';self.lines=self.direct.lines;return
        self.kind='general';self.model=prepare_model(self.cad,s);self.lines=model_lines(self.model)

    def build(self,dims,controls,names=(),width=0.):
        from freeform_tools_cage_general import CageField,build_sphere,build_model
        base=lattice(self.bounds,dims);delta=offsets(base,controls)
        self.last_method=None;self.direct_info=None;self.field_min=None;self.unverified_edges=0
        if max(abs(x) for d in delta for x in d)<=1e-12:self.last_method='original';return self.source.copy()
        self.field_min=check_field(self.bounds,dims,delta,strict=False)
        if self.kind=='legacy' and not names:
            self.last_method='exacta';result=build_legacy(self.source,dims,controls,strict=False)
            self.cad.basic(result)
            # build_legacy -> close_faces already performs the full BOP check.
            return result
        field=CageField(self.bounds,dims,controls)
        if names:
            from freeform_tools_constraints_object import make_mask,verify
            from freeform_tools_cage_general import prepare_model
            import numpy as np
            field=make_mask(self.source,names,width).wrap(field)
            probes=np.concatenate([np.asarray(q).reshape(-1,3) for q in self.lines])
            if np.max(np.abs(field(probes)-probes))<1e-10:raise ValueError('La jaula no desplaza la superficie protegida. Libera elementos o reduce la transición.')
            if self.kind=='legacy' and self.model is None:self.model=prepare_model(self.cad,self.source)
        if self.kind=='sphere':result=build_sphere(self.cad,self.source,*self.sphere,field,self.tol)[0];self.last_method='esférica'
        else:
            result=None
            # A restriction mask may be non-polynomial and discontinuous in
            # derivatives. Keep that established workflow for this first beta.
            if self.direct is not None and not names:
                try:
                    result,info=self.direct.build(field);self.last_method='directa';self.direct_info=info;self.unverified_edges=info.get('unverified_edges',0)
                except Exception as exc:self.direct_reason=str(exc)
            if result is None:
                try:
                    if self.model is None:
                        from freeform_tools_cage_general import prepare_model
                        self.model=prepare_model(self.cad,self.source)
                    result,info=build_model(self.model,field);self.unverified_edges=info.get('unverified_edges',0)
                except Exception as exc:
                    detail=('\nFFD directa: '+self.direct_reason) if self.direct_reason else ''
                    raise ValueError('Retícula FFD: '+str(exc)+detail) from exc
                self.last_method='retícula compatible'
        if names:verify(self.source,result,names,self.tol,field)
        return result


def build(s,dims,controls,names=(),width=0.,allow_direct=True):return PreparedCage(s,allow_direct).build(dims,controls,names,width)


class CageProxy:
    Type=TYPE
    def __init__(self,o,s,dims,controls):
        g='FreeForm Tools 3D'
        o.addProperty('Part::PropertyPartShape','BaseBRep',g,'Sólido de referencia sin deformar.').BaseBRep=s.copy()
        o.addProperty('App::PropertyIntegerList','CageDimensions',g,'Nodos de control en X, Y, Z.').CageDimensions=[int(x) for x in dims]
        o.addProperty('App::PropertyVectorList','CageControls',g,'Posiciones mundiales de la jaula.').CageControls=[vec(p) for p in controls]
        o.addProperty('App::PropertyString','Status',g)
        o.addProperty('App::PropertyBool','CageDirect',g,'Permite la FFD directa en nuevas jaulas.').CageDirect=True
        o.addProperty('App::PropertyString','FFT3DGeometry',g).FFT3DGeometry='CurvedBRep'
        for k in ('BaseBRep','CageDimensions','CageControls','Status','Placement','FFT3DGeometry'):o.setEditorMode(k,1)
        o.setEditorMode('CageDirect',2)
        self.ensure_restrictions(o);o.Proxy=self
    @staticmethod
    def ensure_restrictions(o):
        if not hasattr(o,'CageFixedElements'):
            o.addProperty('App::PropertyStringList','CageFixedElements','FreeForm Tools 3D');o.setEditorMode('CageFixedElements',1)
        if not hasattr(o,'CageFixedWidth'):
            o.addProperty('App::PropertyFloat','CageFixedWidth','FreeForm Tools 3D');o.setEditorMode('CageFixedWidth',1)
    def signature(self,o):
        return (o.BaseBRep.exportBrepToString(),tuple(o.CageDimensions),tuple(xyz(p) for p in o.CageControls),tuple(getattr(o,'CageFixedElements',())),float(getattr(o,'CageFixedWidth',0.)),bool(getattr(o,'CageDirect',False)))
    def set_validated(self,o,s):
        self._validated=(self.signature(o),s.copy())
    def execute(self,o):
        try:
            cached=getattr(self,'_validated',None)
            if cached is not None and cached[0]==self.signature(o):s=cached[1].copy()
            else:s=build(o.BaseBRep,tuple(o.CageDimensions),[xyz(p) for p in o.CageControls],tuple(getattr(o,'CageFixedElements',())),float(getattr(o,'CageFixedWidth',0.)),bool(getattr(o,'CageDirect',False)));self.set_validated(o,s)
            o.Shape=s;o.Status='OK'
        except Exception as exc:o.Status=str(exc);raise
    def dumps(self):return None
    def loads(self,state):pass
