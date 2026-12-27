"""Native independent-plane Bend, including repeated bends of collared tube."""
import os,sys,types,time,math,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
if os.path.isdir('/usr/lib/freecad-python3/lib'):sys.path.insert(0,'/usr/lib/freecad-python3/lib')
import FreeCAD as App,Part,numpy as np
gui=types.ModuleType('FreeCADGui');gui.addCommand=lambda *a:None;sys.modules['FreeCADGui']=gui
sys.modules['freeform_tools_commands']=types.ModuleType('freeform_tools_commands')
from freeform_tools_bend_region import ProtectedBendField,build_protected_bend
from freeform_tools_bend_free import FreePlaneField,build_free_bend,split_free,rigid_faces
from freeform_tools_region_general import _verify_protected
from freeform_tools_organic_policy import validate_basic,bop,boundary_euler
V=lambda p:App.Vector(*map(float,p))
def check(name,s,f):
    t=time.monotonic();sig=s.exportBrepToString();r,info=build_free_bend(s,f)
    validate_basic(r);assert boundary_euler(s)==boundary_euler(r);assert sig==s.exportBrepToString()
    pr,caps=split_free(s,f);_verify_protected(rigid_faces(pr,caps,f),r,info['margin'])
    with tempfile.TemporaryDirectory() as d:
        path=os.path.join(d,'solid.brep');r.exportBrep(path);q=Part.Shape();q.read(path);validate_basic(q);bop(q)
    print('PASS',name,len(s.Faces),'->',len(r.Faces),info,'seconds',round(time.monotonic()-t,2),flush=True)
if sys.argv[1]=='box':
    s=Part.makeBox(12,10,90,V((-6,-5,0)))
    f=FreePlaneField([0,0,20],[.2,0,1],[0,0,70],[-.35,.2,-1],45,[1,0,0])
    check('oblique cuts in prism',s,f)
    assert build_free_bend(s,FreePlaneField([0,0,20],[0,0,1],[0,0,70],[0,0,-1],0,[1,0,0]))[0] is s
else:
    angle=float(sys.argv[1])
    s=Part.makeCylinder(8,100).fuse(Part.makeCylinder(14,12)).fuse(Part.makeCylinder(14,12,V((0,0,88)))).cut(Part.makeCylinder(5,100)).removeSplitter()
    f=ProtectedBendField([0,0,0],[0,0,1],100,angle,[1,0,0],.2,.8)
    r,info=build_protected_bend(s,f);print('first bend',angle,info,flush=True)
    c0=np.array([0.,0.,16.]);c1=f(np.array([0.,0.,84.]))
    n1=[-math.sin(math.radians(angle)),0,-math.cos(math.radians(angle))]
    check('second bend after '+str(angle),r,FreePlaneField(c0,[0,0,1],c1,n1,30,[0,1,0]))
