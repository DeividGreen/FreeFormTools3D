"""Native protected Bend development cases (no GUI required)."""
import os,sys,types,time,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
if os.path.isdir('/usr/lib/freecad-python3/lib'):sys.path.insert(0,'/usr/lib/freecad-python3/lib')
import FreeCAD as App,Part,numpy as np
gui=types.ModuleType('FreeCADGui');gui.addCommand=lambda *a:None;sys.modules['FreeCADGui']=gui
sys.modules['freeform_tools_commands']=types.ModuleType('freeform_tools_commands')
from freeform_tools_bend_region import ProtectedBendField,build_protected_bend,split_regions,protected_faces
from freeform_tools_global_twist_core import frame
from freeform_tools_organic_policy import validate_basic,boundary_euler,bop
from freeform_tools_region_general import _verify_protected
V=App.Vector
def run(name,s,axis,angle,direction,start=.2,end=.8,reverse=False):
    t=time.monotonic();sig=s.exportBrepToString();base,a,L=frame(s,axis)
    if reverse:base,a=base+L*a,-a
    f=ProtectedBendField(base,a,L,angle,direction,start,end)
    r,info=build_protected_bend(s,f)
    validate_basic(r);assert boundary_euler(s)==boundary_euler(r)
    assert sig==s.exportBrepToString()
    pr,caps=split_regions(s,f);_verify_protected(protected_faces(pr,caps,f),r,info['margin'])
    with tempfile.TemporaryDirectory() as d:
        path=os.path.join(d,'solid.brep');r.exportBrep(path);q=Part.Shape();q.read(path);validate_basic(q);bop(q)
    print('PASS',name,len(s.Faces),'->',len(r.Faces),info,'seconds',round(time.monotonic()-t,2),flush=True)
    return r
collared=Part.makeCylinder(8,100).fuse(Part.makeCylinder(14,12)).fuse(Part.makeCylinder(16,12,V(0,0,88))).cut(Part.makeCylinder(5,100)).removeSplitter()
cases=[
    ('box',Part.makeBox(10,8,80),(0,0,1),60,(1,0,0),.25,.75,False),
    ('tube',Part.makeCylinder(8,100).cut(Part.makeCylinder(5,100)),(0,0,1),90,(1,0,0),.2,.8,False),
    ('tube reversed oblique',Part.makeCylinder(8,100).cut(Part.makeCylinder(5,100)),(0,0,1),-70,(1,1,0),.25,.8,True),
    ('eccentric hole',Part.makeBox(14,12,100).cut(Part.makeCylinder(2,100,V(10,6,0))),(0,0,1),75,(1,0,0),.2,.8,False),
    ('cone',Part.makeCone(9,5,100),(0,0,1),60,(0,1,0),.2,.8,False),
    ('collared tube',collared,(0,0,1),90,(1,0,0),.2,.8,False),
    ('placed X',Part.makeBox(100,10,8,V(20,30,40)),(1,0,0),-75,(0,1,1),.3,.85,False),
]
if len(sys.argv)>1:collared=Part.makeCylinder(8,100).fuse(Part.makeCylinder(14,12)).fuse(Part.makeCylinder(16,12,V(0,0,88))).cut(Part.makeCylinder(5,100)).removeSplitter()
cases=[cases[int(sys.argv[1])]]
for name,s,axis,angle,d,start,end,reverse in cases:run(name,s,axis,angle,d,start,end,reverse)
