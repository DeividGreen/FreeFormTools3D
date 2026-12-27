"""Native FreeCAD tests, no proprietary/user geometry required."""
from pathlib import Path
import os,sys,types,time,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
if os.path.isdir('/usr/lib/freecad-python3/lib'):sys.path.insert(0,'/usr/lib/freecad-python3/lib')
import FreeCAD as App,Part,numpy as np
gui=types.ModuleType('FreeCADGui');gui.addCommand=lambda *a:None;sys.modules['FreeCADGui']=gui
sys.modules['freeform_tools_commands']=types.ModuleType('freeform_tools_commands')
from freeform_tools_global_twist_core import GlobalTwistField,frame,build_global_twist
from freeform_tools_organic_policy import validate_basic,boundary_euler,bop
V=App.Vector
# Rotation and placement must not change the dimensional axial span.
s=Part.makeBox(10,8,25)
s.Placement=App.Placement(V(30,-7,42),App.Rotation(V(0,1,0),37))
a= s.Placement.Rotation.multVec(V(0,0,1))
base,axis,length=frame(s,(a.x,a.y,a.z))
assert abs(length-25)<1e-6,(base,axis,length)
print('PASS translated/rotated frame',base,axis,length,flush=True)
cases=[('box',Part.makeBox(10,8,25),(0,0,1),90),
('tube',Part.makeCylinder(8,25).cut(Part.makeCylinder(4,25)),(0,0,1),90),
('taper-hole',Part.makeCone(12,7,30).cut(Part.makeCylinder(2,30,V(3,0,0))),(0,0,1),45),
('irregular',Part.makeBox(20,15,28).cut(Part.makeCylinder(4,30,V(5,7,-1))),(0,0,1),60),
('side-axis',Part.makeBox(10,8,25),(1,0,0),45),
('full-turn',Part.makeBox(10,8,25),(0,0,1),360),
('moved',s,(a.x,a.y,a.z),-45)]
for name,s,a,angle in cases:
    t=time.time();before=s.exportBrepToString();f=GlobalTwistField(*frame(s,a),angle)
    r,info=build_global_twist(s,f)
    validate_basic(r);assert boundary_euler(s)==boundary_euler(r)
    assert before==s.exportBrepToString()
    assert abs(info['volume_error_percent'])<.5 and info['error']<=.5
    with tempfile.TemporaryDirectory() as d:
        path=os.path.join(d,'solid.brep');r.exportBrep(path);q=Part.Shape();q.read(path);validate_basic(q);bop(q)
    print('PASS',name,len(s.Faces),len(r.Faces),info,'seconds',time.time()-t,flush=True)
# Chained operation on a non-planar CAD cage result.
from freeform_tools_cage_object import PreparedCage
from freeform_tools_cage_math import lattice
s=Part.makeBox(10,8,25)
p=PreparedCage(s);d=(3,2,2);c=np.array(lattice(p.bounds,d));c[-1]+=[.5,.4,1.2]
q=p.build(d,c);validate_basic(q)
r,info=build_global_twist(q,GlobalTwistField(*frame(q,(0,0,1)),30))
validate_basic(r);assert boundary_euler(q)==boundary_euler(r)
print('PASS FFD -> twist',len(r.Faces),info,flush=True)
