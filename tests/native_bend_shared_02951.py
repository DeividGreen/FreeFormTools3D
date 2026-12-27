"""Regression for a shared arbitrary partition, optionally with a local FCStd.

Usage: python tests/native_bend_shared_02951.py [path/to/local.FCStd [angle [z]]]
No customer document is bundled or written back.
"""
import os,sys,types,tempfile,zipfile,math,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
if os.path.isdir('/usr/lib/freecad-python3/lib'):sys.path.insert(0,'/usr/lib/freecad-python3/lib')
import FreeCAD as App,Part,numpy as np
gui=types.ModuleType('FreeCADGui');gui.addCommand=lambda *a:None;sys.modules['FreeCADGui']=gui
sys.modules['freeform_tools_commands']=types.ModuleType('freeform_tools_commands')
from freeform_tools_bend_free import FreePlaneField,_split_shared,_split_independent,split_free,build_free_bend,rigid_faces,_shared_caps
from freeform_tools_organic_policy import validate_basic,bop,boundary_euler
from freeform_tools_region_general import _verify_protected
V=lambda x:App.Vector(*map(float,x))
if len(sys.argv)>1:
    with zipfile.ZipFile(sys.argv[1]) as z,tempfile.TemporaryDirectory() as td:
        p=os.path.join(td,'source.brep')
        Path(p).write_bytes(z.read('FFT3DLocalFace.Shape.brp'))
        s=Part.Shape();s.read(p)
    angle=float(sys.argv[2]) if len(sys.argv)>2 else 73.
    z=float(sys.argv[3]) if len(sys.argv)>3 else 9.
    f=FreePlaneField([0,0,z],[0,0,1],[42.568112,0,49.153476],[-1,0,0],angle,[0,1,0])
    try:_split_independent(s,f)
    except ValueError as exc:print('Old matcher:',exc,flush=True)
else:
    s=Part.makeBox(12,10,90,V((-6,-5,0)))
    f=FreePlaneField([0,0,20],[.2,0,1],[0,0,70],[-.35,.2,-1],30,[1,0,0])
    # Genuine conflicting cuts on the prism must still be rejected.
    bad=FreePlaneField([0,0,39],[1,0,.1],[0,0,41],[1,0,-.1],20,[0,1,0])
    for method in (_split_shared,split_free):
        try:method(s,bad)
        except ValueError:pass
        else:raise AssertionError('Conflicting regions accepted')
    # Equal-area but physically different faces must not be matched.
    a=Part.makePlane(3,3);b=Part.makePlane(3,3,V((1,0,0)))
    try:_shared_caps([a],[b])
    except ValueError:pass
    else:raise AssertionError('Distinct cap accepted')
sig=s.exportBrepToString();t=time.monotonic()
regions,caps=_split_shared(s,f)
assert all(regions) and all(caps)
r,info=build_free_bend(s,f)
validate_basic(r);assert boundary_euler(s)==boundary_euler(r)
assert sig==s.exportBrepToString()
_verify_protected(rigid_faces(regions,caps,f),r,info['margin'])
with tempfile.TemporaryDirectory() as td:
    p=os.path.join(td,'result.brep');r.exportBrep(p);q=Part.Shape();q.read(p);validate_basic(q);bop(q)
print('PASS',len(s.Faces),'->',len(r.Faces),info,'seconds',round(time.monotonic()-t,2),flush=True)
