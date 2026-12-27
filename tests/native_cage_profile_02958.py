"""Native high-transition section transport on several solid shapes."""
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
from freeform_tools_cage_rigid_object import make_field,protection_error,connected_groups
from freeform_tools_organic_policy import validate_basic
V=App.Vector
cases={'box':Part.makeBox(8,10,40),'tube':Part.makeCylinder(8,40).cut(Part.makeCylinder(5,40)),
       'flange':Part.makeCylinder(8,40).fuse(Part.makeCylinder(11,3)).fuse(Part.makeCylinder(11,3,V(0,0,37))).cut(Part.makeCylinder(5,40)).removeSplitter()}
for name in sys.argv[1:] or cases:
    s=cases[name];p=PreparedCage(s);dims=(3,3,3);c=np.array(lattice(p.bounds,dims));L=p.bounds[2][1]-p.bounds[2][0]
    names=['Face%d'%(i+1) for i,f in enumerate(s.Faces) if any(max(abs(f.BoundBox.ZMin-z),abs(f.BoundBox.ZMax-z))<=3.00001 for z in [0,40])]
    groups=[' '.join(g) for g in connected_groups(s,names)]
    assert len(groups)==2,(name,groups)
    t=c[:,2]/L
    c[:,0]+=6*t*t;c[:,1]+=2*t;c[:,0]+=1.5*t*(c[:,0]-np.mean(c[:,0]))/max(1.,np.ptp(c[:,0]))
    width=2*s.BoundBox.DiagonalLength
    field=make_field(s,groups,width,CageField(p.bounds,dims,c),True)
    assert field.profile_strength==1.
    q=p.build(dims,c,(),width,groups,True);validate_basic(q)
    error=protection_error(s,q,groups,field,p.tol)
    print('PASS',name,groups,p.last_method,error,len(q.Faces),p.warnings,flush=True)
    if name=='box':
        doc=App.newDocument();o=doc.addObject('Part::FeaturePython','Rigid');proxy=CageProxy(o,s,dims,c);o.CageRigidGroups=groups;o.CageFixedWidth=width;o.CagePreserveForm=True
        proxy.set_validated(o,q);doc.recompute();assert o.Status=='OK' and o.Shape.isValid()
        assert bool(o.CagePreserveForm);App.closeDocument(doc.Name)
