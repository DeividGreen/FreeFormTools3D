"""Native regression: curved Inset/extrude chains, planar routes and material guards."""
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
from freeform_tools_inset_adaptive import build
from freeform_tools_curved_local import CAD,trimmed_direction
from freeform_tools_curved_local_core import extrude,direction
from freeform_tools_organic_policy import solid_bop
from freeform_tools_extrusion_geometry import sweep,check_material,report_balance
from freeform_tools_analytic_extrude import extrude_analytic
from freeform_tools_inset_object import build_recess
from freeform_tools_curved_object import extrude_brep
V=A.Vector
def valid(s):solid_bop(s);assert s.isValid() and len(s.Solids)==1 and s.Shells[0].isClosed()
def rejects(fn):
    try:fn()
    except ValueError as e:print('PASS reject:',e,flush=True)
    else:raise AssertionError('Invalid geometry accepted')
def checked(source,i,d,normal=None):
    signature=source.exportBrepToString()
    r=extrude(CAD(),source,i,d,normal=normal);valid(r)
    assert source.exportBrepToString()==signature
    assert (r.Volume-source.Volume)*d>0
    print('PASS native curved',d,len(source.Faces),len(r.Faces),'volume',source.Volume,'->',r.Volume,flush=True)
    return r
surf=Part.BSplineSurface()
poles=[[V((4+9*j/3)*(i/3-.5),15*j/3,4*math.sin(i*math.pi/3)+2*j/3+1.5*math.sin(j*math.pi/3)*(i/3)) for j in range(4)] for i in range(4)]
surf.buildFromPolesMultsKnots(poles,[4,4],[4,4],[0.,1.],[0.,1.],False,False,3,3)
s=surf.toShape().extrude(V(0,0,-1.2))
i=next(i for i,f in enumerate(s.Faces) if type(f.Surface).__name__=='BSplineSurface' and f.CenterOfMass.z>1.8)
# Classic rectangular face; compare measured integration error to former gate.
for d in (.1,-.1):
    f=s.Faces[i];n=direction(CAD(),f);tool=f.extrude(V(*map(float,n*d)))
    r=s.fuse(tool) if d>0 else s.cut(tool)
    print('CLASSIC old mass discrepancy',d,r.Volume-s.Volume-(tool.Volume if d>0 else -tool.Volume),'old threshold',s.Volume*1e-5,flush=True)
    # Full-face negative may meet a side wall: do not require it.
    if d>0:checked(s,i,d)
for k in range(2):
    r,_=build(s,i,.7);valid(r)
    f=s.Faces[i]
    j=min((j for j,q in enumerate(r.Faces) if type(q.Surface).__name__=='BSplineSurface' and len(q.Wires)==1 and q.Area<f.Area and q.CenterOfMass.z>1.8),key=lambda j:abs(r.Faces[j].CenterOfMass.z-f.CenterOfMass.z))
    f=r.Faces[j];n=trimmed_direction(f)
    pos=checked(r,j,.55,n);checked(r,j,-.55,n)
    target=f.CenterOfMass+V(*map(float,n*.55))
    i=min(range(len(pos.Faces)),key=lambda j:(pos.Faces[j].CenterOfMass-target).Length)
    s=pos
# Arbitrary contour and annular planar faces: preserve rings.
ann=Part.makeCylinder(8,10).cut(Part.makeCylinder(5,10))
i=next(i for i,f in enumerate(ann.Faces) if type(f.Surface).__name__=='Plane' and f.CenterOfMass.z>9)
sig=ann.exportBrepToString()
r=extrude_analytic(ann,'Face%d'%(i+1),2);valid(r);assert len(r.Faces)==6 and ann.exportBrepToString()==sig
print('PASS annular planar extrusion',len(r.Faces),flush=True)
# Planar blind recess using an inner face of a box.
box=Part.makeBox(20,20,10)
i=next(i for i,f in enumerate(box.Faces) if type(f.Surface).__name__=='Plane' and f.CenterOfMass.z>9)
r=extrude_brep(box,'Face%d'%(i+1),2,.7);valid(r)
j=next(j for j,f in enumerate(r.Faces) if type(f.Surface).__name__=='Plane' and f.CenterOfMass.z>11.9)
print('PASS scaled planar frustum',len(r.Faces),flush=True)
# Inner planar region via existing Inset; independent source remains untouched.
from freeform_tools_inset_planar import build as planar_build,polygon_points
name='Face%d'%(i+1)
r=planar_build(box,name,0,2,polygon_points(box,name));valid(r)
j=next(j for j,f in enumerate(r.Faces) if abs(f.CenterOfMass.z-10)<1e-6 and abs(f.Area-256)<1e-4)
q=build_recess(r,'Face%d'%(j+1),2);valid(q);assert abs(q.Volume-3488)<1e-4
print('PASS blind planar recess',len(q.Faces),flush=True)
rejects(lambda:build_recess(r,'Face%d'%(j+1),11))
rejects(lambda:sweep(box,i,(0,0,-1),1))
rejects(lambda:build_recess(box,name,2))
# Diagnostic is deliberately not a bound after independent material and
# boundary verification; simulate a large numerical mass discrepancy only.
check_material(box,Part.makeBox(20,20,1,V(0,0,10)),False)
delta=report_balance(types.SimpleNamespace(Volume=4000.),types.SimpleNamespace(Volume=4500.),types.SimpleNamespace(Volume=400.),False)
assert delta==100
print('PASS diagnostic not a rejection (simulated quadrature)',flush=True)
