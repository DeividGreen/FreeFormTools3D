"""Native FreeCAD tests for the adaptive inset and subsequent conventional extrusion."""
import os,sys,types,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
if os.path.isdir('/usr/lib/freecad-python3/lib'):sys.path.insert(0,'/usr/lib/freecad-python3/lib')
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import FreeCAD as A,Part
try:import PySide
except ImportError:
    import PySide2;sys.modules['PySide']=PySide2
from PySide import QtWidgets
app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
gui=types.ModuleType('FreeCADGui');gui.addCommand=lambda *a:None;sys.modules['FreeCADGui']=gui
from freeform_tools_inset_adaptive import AdaptiveInset,build
from freeform_tools_curved_local import CAD,trimmed_direction
from freeform_tools_curved_local_core import extrude,metric_cells
from freeform_tools_organic_policy import solid_bop
V=A.Vector
def sample(w,dist):
    vals=[dist(p) for e in w.Edges for p in e.discretize(Number=100)]
    return min(vals),max(vals)
def run(s,i,m):
    sig=s.exportBrepToString()
    a=AdaptiveInset(s.Faces[i]);w,info=a.preview(m)
    r,info=build(s,i,m,a);solid_bop(r)
    assert s.exportBrepToString()==sig
    assert len(r.Faces)==len(s.Faces)+1,(len(s.Faces),len(r.Faces))
    assert abs(r.Volume/s.Volume-1)<.002
    print('PASS adaptive',type(s.Faces[i].Surface).__name__,m,len(s.Faces),len(r.Faces),info,flush=True)
    return r,w
for s,cone in ((Part.makeCylinder(12,30,V(),V(0,0,1),90),False),(Part.makeCone(12,7,30,V(),V(0,0,1),90),True)):
    i=next(i for i,f in enumerate(s.Faces) if type(f.Surface).__name__!='Plane')
    r,w=run(s,i,1.)
    def dist(p):
        t=math.atan2(p.y,p.x);rad=math.hypot(p.x,p.y)
        if not cone:return min(12*t,12*(math.pi/2-t),p.z,30-p.z)
        k=5/math.hypot(30,5);l=rad/k
        def radial(a):
            d=l*math.cos(a);d=max(7/k,min(12/k,d))
            return math.hypot(l*math.sin(a),l*math.cos(a)-d)
        return min(l-7/k,12/k-l,radial(t*k),radial((math.pi/2-t)*k))
    domains,_=metric_cells(CAD(),s.Faces[i],1.)
    old=CAD().full_patch(s.Faces[i],domains[4]).OuterWire
    new=sample(w,dist);prior=sample(old,dist)
    print('Independent developed-surface distance: old',prior,'new',new,flush=True)
    assert max(abs(x-1) for x in new)<.2
    if cone:assert new[1]-new[0]<prior[1]-prior[0]
surf=Part.BSplineSurface()
poles=[[V((9+17*j/3)*(i/3-.5),30*j/3,3*math.sin(i*math.pi/3)+2*j/3+1.5*math.sin(j*math.pi/3)*(i/3)) for j in range(4)] for i in range(4)]
surf.buildFromPolesMultsKnots(poles,[4,4],[4,4],[0.,1.],[0.,1.],False,False,3,3)
s=surf.toShape().extrude(V(0,0,-6))
i=next(i for i,f in enumerate(s.Faces) if type(f.Surface).__name__=='BSplineSurface' and f.CenterOfMass.z>0)
r,_=run(s,i,2.3)
j=next(j for j,f in enumerate(r.Faces) if type(f.Surface).__name__=='BSplineSurface' and len(f.Wires)==1 and f.Area<s.Faces[i].Area and f.CenterOfMass.z>0)
run(r,j,.5)
for d in (.5,-.5):
    q=extrude(CAD(),r,j,d,normal=trimmed_direction(r.Faces[j]));solid_bop(q)
    assert (q.Volume-r.Volume)*d>0
    print('PASS conventional extrusion on adaptive cap',d,flush=True)
