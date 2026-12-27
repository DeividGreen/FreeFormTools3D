"""Native boolean kernel, all nine mode combinations."""
import sys,os,math,types
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
if os.path.isdir('/usr/lib/freecad-python3/lib'):sys.path.insert(0,'/usr/lib/freecad-python3/lib')
import FreeCAD as A,Part
gui=types.ModuleType('FreeCADGui');gui.addCommand=lambda *a:None;sys.modules['FreeCADGui']=gui
sys.modules['freeform_tools_commands']=types.ModuleType('freeform_tools_commands')
from freeform_tools_cut_core import Plane,build,profile,cutter,outline
from freeform_tools_organic_policy import solid_bop
V=A.Vector
s=Part.makeBox(20,20,20);sig=s.exportBrepToString()
p=Plane((0,0),V(0,0,10),V(1,0,0),V(0,1,0))
for kind,pts,expected in [('rectangle',[(3,4),(9,14)],1200),('circle',[(10,10),(14,10)],320*math.pi),('polygon',[(2,2),(12,2),(12,5),(5,5),(5,12),(2,12)],1020)]:
    for mode in ('remove','keep','split'):
        r=build(s,p,kind,pts,mode)
        assert s.exportBrepToString()==sig
        for role,shape,warnings in r:solid_bop(shape)
        # Native model volumes checked for these simple known test cases only.
        total=sum(q.Volume for _,q,_ in r)
        target={'remove':8000-expected,'keep':expected,'split':8000}[mode]
        assert abs(total-target)<1e-5,(kind,mode,total,target)
        print('PASS',kind,mode,len(r),flush=True)
# Rectangle crosses the entire box, splitting exterior into two.
r=build(s,p,'rectangle',[(8,-4),(12,24)],'split')
assert [role for role,_,_ in r].count('outside')==2 and len(r)==3
print('PASS multi-component split',flush=True)
# View rotated and translated; the cutter extends beyond source bounds.
n=V(1,2,3);n.normalize();u=n.cross(V(0,0,1));u.normalize();v=n.cross(u)
q=Plane((0,0),V(10,10,10),u*.2,v*.2)
r=build(s,q,'circle',[(0,0),(20,0)],'split')
assert len(r)>=2 and abs(sum(x.Volume for _,x,_ in r)-s.Volume)<1e-4
print('PASS oblique projection',flush=True)
# True circle rather than segmented sides.
tool=cutter(s,p,'circle',[(10,10),(14,10)])
assert any(type(f.Surface).__name__=='Cylinder' for f in tool.Faces)
for kind,pts,mode in [('rectangle',[(30,30),(40,40)],'remove'),('rectangle',[(-1,-1),(25,25)],'remove'),('polygon',[(2,2),(10,10),(2,10),(10,2)],'keep'),('circle',[(5,5),(5,5)],'keep')]:
    try:build(s,p,kind,pts,mode)
    except Exception as e:print('PASS rejected',kind,mode,str(e),flush=True)
    else:raise AssertionError((kind,pts,mode))
# Existing placement independently tested.
m=Part.makeBox(20,20,20);m.translate(V(100,50,5))
q=Plane((0,0),V(100,50,0),V(1,0,0),V(0,1,0))
assert abs(build(m,q,'rectangle',[(3,4),(9,14)],'keep')[0][1].Volume-1200)<1e-5
print('PASS translated solid',flush=True)
# Analytic curved solid and CAD input recovery on native ellipsoid.
c=Part.makeCylinder(8,20)
q=Plane((0,0),V(0,0,10),V(1,0,0),V(0,1,0))
for mode in ('remove','keep','split'):
    out=build(c,q,'rectangle',[(-3,-10),(3,10)],mode)
    assert out and all(sh.isValid() for _,sh,_ in out)
print('PASS curved cylinder',flush=True)
doc=A.newDocument();o=doc.addObject('Part::Ellipsoid','Ellipsoid')
o.Radius1=2;o.Radius2=4;o.Radius3=4;doc.recompute()
s=o.Shape;sig=s.exportBrepToString()
try:
    out=build(s,q,'rectangle',[(-1,-6),(1,6)],'split')
    assert len(out)>=2 and s.exportBrepToString()==sig
    print('PASS native ellipsoid recovery and cut',flush=True)
finally:A.closeDocument(doc.Name)
