"""Native regressions. Run in FreeCAD Python, or /usr/bin/python3 on Debian."""
import os,sys,types,time
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
if os.path.isdir('/usr/lib/freecad-python3/lib'):sys.path.insert(0,'/usr/lib/freecad-python3/lib')
import FreeCAD as A,Part
gui=types.ModuleType('FreeCADGui');gui.addCommand=lambda *a:None;sys.modules['FreeCADGui']=gui
sys.modules['freeform_tools_commands']=types.ModuleType('freeform_tools_commands')
from freeform_tools_region_object import build_region,RegionProxy
from freeform_tools_organic_policy import validate_basic,boundary_euler
from freeform_tools_brep_validation import check_bop
V=A.Vector
def framepiece():
    return Part.makeBox(30,18,8).cut(Part.makeBox(22,8,10,V(4,5,-1))).removeSplitter()
cases=[
('legacy-box',Part.makeBox(10,8,25),2,25,75,30,False),
('multi',framepiece(),0,25,75,30,False),
('drilled',Part.makeBox(30,16,8).cut(Part.makeCylinder(3,30,V(0,8,4),V(1,0,0))),0,25,75,25,False),
('taper',Part.makeCone(9,6,30),2,25,75,30,False),
('tube-reverse',Part.makeCylinder(8,30).cut(Part.makeCylinder(4,30)),2,25,75,30,True),
('multi-zero',framepiece(),0,25,75,0,False)]
for name,s,*args in cases:
    if len(sys.argv)>1 and name not in sys.argv[1:]:continue
    t=time.time();before=s.exportBrepToString();r=build_region(s,*args)
    assert before==s.exportBrepToString()
    validate_basic(r);check_bop(r)
    assert boundary_euler(s)==boundary_euler(r)
    assert abs(r.Volume/s.Volume-1)<.002
    print('PASS',name,len(s.Faces),len(r.Faces),'volume ratio',r.Volume/s.Volume,'seconds',time.time()-t,flush=True)
    if name=='legacy-box':
        d=A.newDocument('Region37Test');o=d.addObject('Part::FeaturePython','Region')
        try:
            proxy=RegionProxy(o,s,*args);proxy.stage_validated(o,o.BaseBRep.exportBrepToString(),tuple(args),r)
            assert getattr(proxy,'_pending',None)
            with patch('freeform_tools_region_object.build_region',side_effect=AssertionError('unexpected recalculation')):
                d.recompute()
            assert o.Status=='OK' and o.Shape.isValid()
            print('PASS cached validated result on recompute',flush=True)
        finally:A.closeDocument(d.Name)
