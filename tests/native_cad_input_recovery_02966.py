"""Native entry points, original input unchanged; no test-only pre-repair."""
import os,sys,types
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
if os.path.isdir('/usr/lib/freecad-python3/lib'):sys.path.insert(0,'/usr/lib/freecad-python3/lib')
import FreeCAD as App,Part
import numpy as np
gui=types.ModuleType('FreeCADGui');gui.addCommand=lambda *a:None;sys.modules['FreeCADGui']=gui
sys.modules['freeform_tools_commands']=types.ModuleType('freeform_tools_commands')
from freeform_tools_bend_core import BendField,build_bend
from freeform_tools_bend_region import ProtectedBendField,build_protected_bend
from freeform_tools_bend_free import FreePlaneField,build_free_bend
from freeform_tools_global_twist_core import GlobalTwistField,build_global_twist,frame
from freeform_tools_local_axis_core import LocalAxisField,build_local_axis
from freeform_tools_region_object import build_region
from freeform_tools_general_edit_object import model,selection_on_refinement
from freeform_tools_uv_object import build_uv
from freeform_tools_cad_input_recovery import prepare_native,map_names
from freeform_tools_organic_policy import bop,validate_basic
doc=App.newDocument();o=doc.addObject('Part::Ellipsoid','Ellipsoid');o.Radius1=2;o.Radius2=4;o.Radius3=4;doc.recompute();s=o.Shape
before=s.exportBrepToString();base,a,l=frame(s,(0,0,1));d=(1,0,0)
for name,fn in [
('bend total',lambda:build_bend(s,BendField(base,a,l,15,d))),
('bend paralelo',lambda:build_protected_bend(s,ProtectedBendField(base,a,l,15,d,.2,.8))),
('bend independiente',lambda:build_free_bend(s,FreePlaneField(base+a*l*.2,a,base+a*l*.8,a,15,d))),
('torsion total',lambda:build_global_twist(s,GlobalTwistField(base,a,l,15))),
('torsion suave localizada',lambda:build_local_axis(s,LocalAxisField(base,a,l,15,.2,.8))),
('secciones axiales',lambda:build_region(s,2,20,80,15,False))]:
 r=fn();q=r[0] if isinstance(r,tuple) else r
 validate_basic(q);bop(q);assert s.exportBrepToString()==before
 print('PASS',name,len(q.Faces),flush=True)
work,notes=prepare_native(s)
if work is not s:
 assert len(map_names(s,work,('Face1',),multiple=True))==len(work.Faces)
 try:map_names(s,work,('Face1',))
 except ValueError:pass
 else:raise AssertionError('Single-face operation selected arbitrary split patch')
 for i,v in enumerate(s.Vertexes):
    names=map_names(s,work,('Vertex%d'%(i+1),));assert len(names)==1
 print('PASS full face and vertex mapping; single-face ambiguity refused',flush=True)
m=model(s)
ids,_=selection_on_refinement(s,m,['Vertex1']);assert ids
target=m.points.copy();target[list(ids)]+=[.1,.1,.1]
q,info=m.build(target);validate_basic(q);bop(q)
print('PASS edit vertex',len(q.Faces),flush=True)
for nu,nv in ((2,1),(2,2)):
 q,info=build_uv(s,[0],nu,nv);validate_basic(q);bop(q);assert len(q.Faces)==nu*nv;print('PASS UV',nu,nv,len(q.Faces),flush=True)
assert s.exportBrepToString()==before
# Partially closed periodic solid: select an unmodified end face that
# changes its number after the surface split; preserve the real selection.
from freeform_tools_cad_input_recovery import prepare_selected
from freeform_tools_inset_planar import planar_face,build
o2=doc.addObject('Part::Ellipsoid','Truncated');o2.Radius1=2;o2.Radius2=4;o2.Radius3=4;o2.Angle1=0;o2.Angle2=90
doc.recompute();s2=o2.Shape;before2=s2.exportBrepToString()
for i,f in enumerate(s2.Faces):
 try:planar_face(f)
 except ValueError:continue
 name='Face%d'%(i+1)
 work,mapped,notes=prepare_selected(s2,(name,))
 assert len(mapped)==1
 planar_face(work.getElement(mapped[0]))
 q=build(work,mapped[0],'margin',.2);validate_basic(q);bop(q)
 assert s2.exportBrepToString()==before2
 print('PASS selected planar inset',name,mapped[0],len(q.Faces),flush=True)
 break
else:raise AssertionError('No planar cap')
box=Part.makeBox(8,9,10);work,mapped,notes=prepare_selected(box,('Face2',))
assert work is box and mapped==('Face2',)
print('PASS healthy selection unchanged',flush=True)
App.closeDocument(doc.Name)
