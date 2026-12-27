"""Native FreeCAD tests for the common CAD engine. No mesh/STEP fixtures used.
The CAD classes are extracted without GUI imports (same as prior native tests).
"""
import ast, math, sys, os, time, types
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
if os.path.isdir('/usr/lib/freecad-python3/lib'):sys.path.insert(0,'/usr/lib/freecad-python3/lib')
import FreeCAD as App
import Part
import numpy as np
from freeform_tools_uv_core import partition
from freeform_tools_uv_boundary import rectangular_boundary
from freeform_tools_organic_surface import deform_solid,OrganicModel,open_seams
from freeform_tools_organic_policy import bop,validate_basic
from freeform_tools_reconstruct_auto import euler
from freeform_tools_general_edit_core import Model
from freeform_tools_conform import conform,open_periodic_cylinders
from freeform_tools_cage_general import CageField
from freeform_tools_cage_math import lattice
V=App.Vector
ns=dict(App=App,Part=Part,np=np,math=math,vec=lambda a:V(*a),xyz=lambda a:(a.x,a.y,a.z),rectangular_boundary=rectangular_boundary,Model=Model,conform=conform,open_periodic_cylinders=open_periodic_cylinders)
def extract(file,names):
    t=ast.parse((root/f'freeform_tools_{file}.py').read_text(encoding='utf-8'))
    nodes=[x for x in t.body if isinstance(x,(ast.FunctionDef,ast.ClassDef)) and x.name in names]
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(root/f'freeform_tools_{file}.py'),'exec'),ns)
def cls(file,base=None):
    if base:ns[base[0]]=base[1]
    extract(file,['CAD']);return ns['CAD']
p=cls('prepare');u=cls('uv_object',('PrepareCAD',p));g=cls('general_edit_object',('UVCAD',u))
extract('general_edit_object',['model','PlanarCAD','OpenCAD','selection_on_refinement'])
# Straight/planar predicates from real geometry.
g.straight=lambda self,e:len(e.Vertexes)==2 and type(e.Curve).__name__=='Line'
cad=g()
def oblique(h=25,r=10,ang=24):
    s=Part.makeCylinder(r,h).cut(Part.makeCylinder(r*.4,h))
    cutter=Part.makeBox(r*8,r*8,h*2,V(-r*4,-r*4,h*.72));cutter.rotate(V(0,0,h*.72),V(1,0,0),ang)
    return s.cut(cutter)
def cross_holes():
    s=Part.makeCylinder(12,24).cut(Part.makeCylinder(6,24))
    s=s.fuse(Part.makeBox(7,5,14,V(9,-2.5,5)))
    s=s.cut(Part.makeCylinder(2.4,40,V(-20,0,10),V(1,0,0)))
    s=s.cut(Part.makeCylinder(2.1,40,V(0,-20,17),V(0,1,0)))
    return s.removeSplitter()
def nonrect_prism():
    pts=[V(x,y,0) for x,y in [(0,0),(16,0),(16,5),(7,5),(7,14),(0,14)]]
    return Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(V(0,0,12)).cut(Part.makeCylinder(2,12,V(3,3,0)))
def ffd(s,mag=1.6):
    b=s.optimalBoundingBox(False,False)
    bounds=((b.XMin,b.XMax),(b.YMin,b.YMax),(b.ZMin,b.ZMax))
    dims=(3,2,2);c=np.array(lattice(bounds,dims))
    c[-1]+=np.array([mag,-mag*.35,mag*.75])
    c[5,0]-=mag*.7
    return CageField(bounds,dims,c)
def validate(s,r,info,label):
    validate_basic(r);assert euler(s)==euler(r),(label,euler(s),euler(r))
    assert not bop(r) or info.get('warnings'),label
def run(s,label,field=None):
    before=s.exportBrepToString();start=time.monotonic()
    q,info=deform_solid(g(),s,field or ffd(s))
    validate(s,q,info,label);assert before==s.exportBrepToString()
    assert info['error']<=.5 and q.Volume>0
    print(label,'faces',len(s.Faces),'->',len(q.Faces),'error',round(info['error'],7),'BOP',len(bop(q)),'sew',info.get('sew_margin'),'time',round(time.monotonic()-start,2),flush=True)
    return q,info
print('FreeCAD',App.Version()[:3],'OCCT',Part.OCC_VERSION,flush=True)
for h,r,ang in [(25,10,24),(47,7,17),(16,8,27)]:
    s=oblique(h,r,ang)
    b=s.exportBrepToString()
    q,info=partition(g(),s,range(len(s.Faces)),2,2)
    validate(s,q,info,'oblique partition')
    assert len(q.Faces)>len(s.Faces) and b==s.exportBrepToString()
    print('oblique exact subdivision',h,r,ang,len(s.Faces),'->',len(q.Faces),info.get('sew_method','sew'), 'area delta',info['max_area_delta'],'sampled',info['sampled_deviation'],flush=True)
    run(s,'oblique nonlinear cage %s'%h)
s=oblique()
class NumericalArea(g):
    # Simulate only an erroneous integral, not altered geometry.
    def area(self,f):
        return f.Area*(1.008 if f.Area>400 else 1.)
q,info=partition(NumericalArea(),s,[0],2,2)
assert any('integración de área' in w for w in info['warnings']),info
validate(s,q,info,'area discrepancy')
print('integration discrepancy accepted with coverage',info['max_area_delta'],flush=True)
# Trimmed face coverage must reject actual missing area even if geometry is valid alone.
from freeform_tools_organic_surface import verify_support_partition
try:verify_support_partition(s.Faces[0],[s.Faces[0].Surface.toShape(0,1,0,5)],.01)
except ValueError:print('missing trim correctly rejected',flush=True)
else:raise AssertionError('missing trim accepted')
# Affine and non-affine fields on unrelated shapes; multiple axes and holes.
run(nonrect_prism(),'concave prism with hole')
run(cross_holes(),'multi-axis holes and protrusion')
run(Part.makeCone(11,5,20).cut(Part.makeCylinder(2,20)), 'perforated cone')
run(Part.makeTorus(12,3),'torus')
s=oblique(34,9,20)
run(s,'affine stretch',lambda p:p*np.array([1.,1.,1.35]))
m=OrganicModel(g(),open_seams(g(),s));target=m.points.copy();target[np.argmax(target[:,2])]+=np.array([.5,.1,1.1])
q,info=m.build(target);validate(m.source,q,info,'individual vertex')
print('individual vertex',len(m.source.Faces),'->',len(q.Faces),'sampled error',info['error'],flush=True)
# An invalid open shell must never be treated as an acceptable solid.
try:deform_solid(g(),s.Faces[0],ffd(s))
except ValueError:print('open shell rejected',flush=True)
else:raise AssertionError('open shell accepted')
print('PASS native organic 0.29.32',flush=True)
