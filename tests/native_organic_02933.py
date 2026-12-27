"""Native regressions: independent synthetic geometry, no user model fixtures."""
import os,sys,types
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
if os.path.isdir('/usr/lib/freecad-python3/lib'):sys.path.insert(0,'/usr/lib/freecad-python3/lib')
import FreeCAD as App,Part
import numpy as np
gui=types.ModuleType('FreeCADGui');gui.addCommand=lambda *a:None;sys.modules['FreeCADGui']=gui
sys.modules['freeform_tools_commands']=types.ModuleType('freeform_tools_commands')
from freeform_tools_general_edit_object import CAD
from freeform_tools_cage_object import PreparedCage
from freeform_tools_cage_math import lattice
from freeform_tools_organic_surface import close_trim_wire,deform_solid,OrganicModel
from freeform_tools_organic_policy import validate_basic,bop
from freeform_tools_organic_policy import boundary_euler as euler
from freeform_tools_cage_general import CageField
from unittest.mock import patch
V=App.Vector
# Pcurve gap regression on two coordinate frames, at different scales.
for scale in (1.,12.):
    for gap in (.0002,.004):
        pts=[V(0,0,0),V(scale,0,0),V(scale,scale,0),V(0,scale,0)]
        es=[Part.makeLine(pts[i],pts[i+1]) for i in range(3)]+[Part.makeLine(pts[-1],V(0,gap,0))]
        assert not Part.Wire(es).isClosed()
        w=close_trim_wire(es,Part.Plane());assert w.isClosed() and w.isValid() and len(w.Edges)==4
        print('local wire repair',scale,gap,w.getTolerance(1),flush=True)
try:
    close_trim_wire([Part.makeLine(V(0,0,0),V(1,0,0)),Part.makeLine(V(1,0,0),V(1,1,0)),Part.makeLine(V(1,1,0),V(0,1,0)),Part.makeLine(V(0,1,0),V(0,.3,0))],Part.Plane())
except ValueError:print('large gap rejected',flush=True)
else:raise AssertionError('large gap passed')
# Force organic failure to exercise previously broken unmasked fallback.
s=Part.makeCylinder(8,18)
p=PreparedCage(s);p.kind='organic';p.direct=None
dims=(2,2,2);c=np.array(lattice(p.bounds,dims));c[-1]+=[.3,.2,.4]
with patch('freeform_tools_organic_surface.deform_solid',side_effect=ValueError('forced primary failure')):
    q=p.build(dims,c)
    assert p.last_method=='retícula compatible' and q.isValid()
    print('fallback without mask',len(q.Faces),flush=True)
# Test unrelated fillet, tapered loft, sphere segment and cross-axis cuts.
def loft():
    wires=[]
    for z,r,dx in [(0,5,0),(10,8,2),(22,6,-1)]:
        wires.append(Part.Wire([Part.makeCircle(r,V(dx,0,z))]))
    return Part.makeLoft(wires,True,False)
def fillet():
    s=Part.makeBox(18,13,22)
    return s.makeFillet(1.7,[s.Edges[0],s.Edges[4]])
def spherical():
    return Part.makeSphere(13).common(Part.makeBox(26,26,15,V(-13,-13,-5)))
def drilled():
    s=Part.makeCone(11,7,23).cut(Part.makeCylinder(4,23))
    return s.cut(Part.makeCylinder(2.2,30,V(-15,0,11),V(1,0,0)))
for name,fn in [('fillet',fillet),('loft',loft),('sphere cut',spherical),('cone cut',drilled)]:
    try:
        s=fn();validate_basic(s);before=s.exportBrepToString()
        p=PreparedCage(s);dims=(3,2,2);c=np.array(lattice(p.bounds,dims));c[-1]+=[.8,-.4,1.1]
        q=p.build(dims,c);validate_basic(q);assert euler(s)==euler(q) and before==s.exportBrepToString()
        print('PASS',name,len(s.Faces),'->',len(q.Faces),p.last_method,p.direct_info,flush=True)
    except Exception as exc:
        print('FAIL',name,str(exc),flush=True);raise
# Real kernel C0 warning, not a mock classification.
curve=Part.BSplineCurve();curve.buildFromPolesMultsKnots([V(0,0,0),V(4,0,0),V(5,2,0),V(6,4,0)],[2,1,1,2],[0.,.3,.6,1.],False,1)
s=Part.Face(Part.Wire([curve.toShape(),Part.makeLine(V(6,4,0),V(0,4,0)),Part.makeLine(V(0,4,0),V(0,0,0))])).extrude(V(0,0,8))
assert any('GeomAbs_C0' in w for w in bop(s))
p=PreparedCage(s);d=(3,2,2);c=np.array(lattice(p.bounds,d));c[-1]+=[.5,.1,.7]
q=p.build(d,c);validate_basic(q);assert euler(q)==euler(s) and any('GeomAbs_C0' in w for w in p.warnings)
print('PASS native C0 warning, nonlinear cage',p.direct_info,flush=True)
# Individual edit on a curved surface with ordinary (non-quad) trims.
from freeform_tools_general_edit_object import model,selection_on_refinement
s=fillet();m=model(s);ids,_=selection_on_refinement(s,m,['Vertex1'])
target=m.points.copy();target[list(ids)]+=[.2,.1,.35]
q,info=m.build(target);validate_basic(q);assert euler(q)==euler(s)
print('PASS individual vertex on filleted solid',len(q.Faces),info,flush=True)
print('native regression finished',flush=True)
