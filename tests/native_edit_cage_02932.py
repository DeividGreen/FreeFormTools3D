import os,sys,types
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
if os.path.isdir('/usr/lib/freecad-python3/lib'):sys.path.insert(0,'/usr/lib/freecad-python3/lib')
import FreeCAD as App,Part
import numpy as np
gui=types.ModuleType('FreeCADGui');gui.addCommand=lambda *a:None;sys.modules['FreeCADGui']=gui
sys.modules['freeform_tools_commands']=types.ModuleType('freeform_tools_commands')
from freeform_tools_general_edit_object import model,selection_on_refinement,CAD
from freeform_tools_cage_object import PreparedCage,CageProxy
from freeform_tools_cage_math import lattice
from freeform_tools_organic_policy import validate_basic,bop
from freeform_tools_reconstruct_auto import euler
V=App.Vector
s=Part.makeCylinder(9,30).cut(Part.makeCylinder(4,30))
box=Part.makeBox(60,60,30,V(-30,-30,23));box.rotate(V(0,0,23),V(1,0,0),21);s=s.cut(box)
before=s.exportBrepToString()
m=model(s);print('actual model',type(m),len(m.points),len(m.faces),flush=True)
i=max(range(len(s.Vertexes)),key=lambda i:s.Vertexes[i].Point.z)
ids,es=selection_on_refinement(s,m,['Vertex%d'%(i+1)])
print('selected',ids,es,flush=True)
target=m.points.copy();target[list(ids)]+=np.array([.3,.15,.6])
q,info=m.build(target);validate_basic(q);print('edit',len(q.Faces),info,flush=True)
assert s.exportBrepToString()==before and euler(q)==euler(s)
p=PreparedCage(s); print('cage prepared',p.kind,len(p.lines),flush=True)
dims=(3,2,2);c=np.array(lattice(p.bounds,dims));c[-1]+=[1.,-.3,1.3]
q=p.build(dims,c);validate_basic(q);print('cage',p.last_method,len(q.Faces),p.direct_info,p.warnings,flush=True)
assert s.exportBrepToString()==before and euler(q)==euler(s)
doc=App.newDocument('Test');o=doc.addObject('Part::FeaturePython','Cage');CageProxy(o,s,dims,c);o.Proxy.set_validated(o,q);doc.recompute();assert o.Status=='OK' and o.Shape.isValid()
print('proxy actual save/recompute',o.Status,len(o.Shape.Faces),flush=True)
App.closeDocument(doc.Name)

from freeform_tools_uv_object import build_uv_mode
q,info=build_uv_mode(s,tuple(range(len(s.Faces))),2,2,'smooth',.25,False,30)
validate_basic(q);assert info.get('movement',0)>0 and info['method']!='exact-fallback'
print('public smooth',len(q.Faces),info,flush=True)
