"""Native regressions for automatic periodic-seam preparation, no special primitives."""
import os, sys, types
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
if os.path.isdir('/usr/lib/freecad-python3/lib'):
    sys.path.insert(0,'/usr/lib/freecad-python3/lib')
import FreeCAD as App, Part
import numpy as np
gui=types.ModuleType('FreeCADGui');gui.addCommand=lambda *a:None;sys.modules['FreeCADGui']=gui
sys.modules['freeform_tools_commands']=types.ModuleType('freeform_tools_commands')
from freeform_tools_cage_object import PreparedCage,CageProxy
from freeform_tools_cage_math import lattice
from freeform_tools_cad_input_recovery import prepare_source, seam_diagnostic
from freeform_tools_organic_policy import bop,validate_basic,boundary_euler
from freeform_tools_general_edit_object import CAD

doc=App.newDocument()
dims=(3,3,3)
for radii in ((2,4,4),(4,2,4),(4,3,2),(4,4,4)):
    obj=doc.addObject('Part::Ellipsoid','Ellipsoid')
    obj.Radius1,obj.Radius2,obj.Radius3=radii
    if radii==(4,3,2):
        obj.Placement=App.Placement(App.Vector(3,5,-2),App.Rotation(App.Vector(1,1,0),25))
    doc.recompute();s=obj.Shape
    before=s.exportBrepToString()
    try:
        bop(s);rejected=False
    except ValueError as exc:
        assert seam_diagnostic(exc),str(exc)
        rejected=True
    p=PreparedCage(s)
    assert p.source is s
    if rejected:
        assert p.working is not s and len(p.working.Faces)>len(s.Faces)
        assert any(w.startswith('Preparación CAD:') for w in p.source_warnings)
    else:
        assert p.working is s
    assert boundary_euler(s)==boundary_euler(p.working)
    validate_basic(p.working);bop(p.working)
    c=np.array(lattice(p.bounds,dims))
    q=p.build(dims,c)
    validate_basic(q);bop(q)
    c[18:,0]+=.8
    q=p.build(dims,c)
    validate_basic(q);bop(q)
    assert boundary_euler(q)==boundary_euler(s)
    assert q.optimalBoundingBox(False,False).XMax > s.optimalBoundingBox(False,False).XMax+.1
    assert s.exportBrepToString()==before
    print('PASS',radii,'recovered',rejected,'faces',len(s.Faces),len(q.Faces),p.last_method,p.warnings,flush=True)
    if radii==(2,4,4):
        o=doc.addObject('Part::FeaturePython','RecoveredCage')
        proxy=CageProxy(o,s,dims,c)
        doc.recompute();assert o.Status=='OK'
        validate_basic(o.Shape);bop(o.Shape)
        assert len(o.BaseBRep.Faces)==len(s.Faces)
        print('PASS proxy recompute, original BaseBRep',flush=True)
for name,s in [('box',Part.makeBox(8,9,10)),('cylinder',Part.makeCylinder(4,10)),('sphere',Part.makeSphere(4)),('torus',Part.makeTorus(8,2)),('tube',Part.makeCylinder(5,12).cut(Part.makeCylinder(3,12)))]:
    bop(s)
    p=PreparedCage(s)
    assert p.working is s
    print('PASS unchanged healthy input',name,flush=True)
App.closeDocument(doc.Name)
