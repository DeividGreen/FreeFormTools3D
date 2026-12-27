import os,sys,types,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
if os.path.isdir('/usr/lib/freecad-python3/lib'):sys.path.insert(0,'/usr/lib/freecad-python3/lib')
import FreeCAD as A,Part,numpy as np
gui=types.ModuleType('FreeCADGui');gui.addCommand=lambda *a:None;sys.modules['FreeCADGui']=gui
sys.modules['freeform_tools_commands']=types.ModuleType('freeform_tools_commands')
from freeform_tools_global_twist_core import frame
from freeform_tools_local_axis_core import LocalAxisField,build_local_axis
from freeform_tools_organic_policy import validate_basic,boundary_euler
V=A.Vector
cases=[('box',Part.makeBox(10,8,25),(0,0,1),30,.2,.8,False),
('box-peak',Part.makeBox(10,8,25),(0,0,1),30,.15,.85,True),
('tube',Part.makeCylinder(8,25).cut(Part.makeCylinder(4,25)),(0,0,1),30,.2,.8,False),
('cone-hole',Part.makeCone(12,7,30).cut(Part.makeCylinder(2,30,V(3,0,0))),(0,0,1),30,.2,.8,False),
('axis-X',Part.makeBox(25,10,8),(1,0,0),45,.1,.9,True)]
for name,s,a,angle,start,end,peak in cases:
 t=time.time()
 try:
  f=LocalAxisField(*frame(s,a),angle,start,end,peak);before=s.exportBrepToString();r,info=build_local_axis(s,f)
  assert before==s.exportBrepToString();validate_basic(r);assert boundary_euler(s)==boundary_euler(r)
  assert info['error']<=.5 and abs(info['volume_error_percent'])<.5
  print('PASS',name,len(s.Faces),len(r.Faces),info,'seconds',time.time()-t,flush=True)
 except Exception as e: print('FAIL',name,str(e),'seconds',time.time()-t,flush=True);raise
# Chained global -> localized twist on a different axis.
from freeform_tools_global_twist_core import GlobalTwistField,build_global_twist
s=Part.makeBox(10,8,25)
q,i=build_global_twist(s,GlobalTwistField(*frame(s,[0,0,1]),30))
r,info=build_local_axis(q,LocalAxisField(*frame(q,[1,0,0]),20,.1,.9,True))
validate_basic(r);assert boundary_euler(s)==boundary_euler(r)
print('PASS global -> local on X',len(r.Faces),info,flush=True)
