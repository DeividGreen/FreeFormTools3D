"""Native CAD cases, independently generated; protected-end test and persistence."""
import os,sys,types
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
if os.path.isdir('/usr/lib/freecad-python3/lib'):sys.path.insert(0,'/usr/lib/freecad-python3/lib')
import FreeCAD as App,Part
import numpy as np
gui=types.ModuleType('FreeCADGui');gui.addCommand=lambda *a:None;sys.modules['FreeCADGui']=gui
sys.modules['freeform_tools_commands']=types.ModuleType('freeform_tools_commands')
from freeform_tools_cage_object import PreparedCage,CageProxy
from freeform_tools_cage_math import lattice
from freeform_tools_cage_general import CageField
from freeform_tools_cage_rigid_object import make_field,protection_error
from freeform_tools_organic_policy import validate_basic
V=App.Vector
for name,s in [('box',Part.makeBox(12,9,40)),('tube',Part.makeCylinder(8,40).cut(Part.makeCylinder(5,40))),('flanged tube',Part.makeCylinder(8,40).fuse(Part.makeCylinder(11,3)).fuse(Part.makeCylinder(11,3,V(0,0,37))).cut(Part.makeCylinder(5,40)).removeSplitter())]:
    p=PreparedCage(s);dims=(3,3,3);c=np.array(lattice(p.bounds,dims));L=p.bounds[2][1]-p.bounds[2][0]
    # Two independent end groups; include flange wall faces when applicable.
    groups=[]
    for z in [0,40]:
        fs=['Face%d'%(i+1) for i,f in enumerate(s.Faces) if max(abs(f.BoundBox.ZMin-z),abs(f.BoundBox.ZMax-z))<=3.00001]
        groups.append(' '.join(fs))
    assert all(groups),groups
    t=c[:,2]/L
    c[:,0]+=6*t*t;c[:,1]+=2*t;c[:,0]+=1.5*t*(c[:,0]-np.mean(c[:,0]))/max(1.,np.ptp(c[:,0]))
    field=make_field(s,groups,12,CageField(p.bounds,dims,c))
    q=p.build(dims,c,(),12,groups);validate_basic(q)
    error=protection_error(s,q,groups,field,p.tol)
    print('PASS',name,groups,p.last_method,error,len(q.Faces),p.warnings,flush=True)
    assert error<.15,(name,error)
    if name=='box':
        doc=App.newDocument();o=doc.addObject('Part::FeaturePython','Rigid');proxy=CageProxy(o,s,dims,c);o.CageRigidGroups=groups;o.CageFixedWidth=12
        doc.recompute();assert o.Status=='OK' and o.Shape.isValid()
        assert protection_error(s,o.Shape,groups,field,p.tol)<.15
        App.closeDocument(doc.Name)
