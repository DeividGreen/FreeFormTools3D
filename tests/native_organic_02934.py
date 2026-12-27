"""Small independent checks on UV trim reconciliation and the refusal budget."""
from pathlib import Path
import os,sys,types
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
if os.path.isdir('/usr/lib/freecad-python3/lib'):sys.path.insert(0,'/usr/lib/freecad-python3/lib')
import FreeCAD as App,Part
gui=types.ModuleType('FreeCADGui');gui.addCommand=lambda *a:None;sys.modules['FreeCADGui']=gui
sys.modules['freeform_tools_commands']=types.ModuleType('freeform_tools_commands')
from freeform_tools_organic_surface import snap_trim_wire
V=App.Base.Vector2d
def fixture(gap):
    pts=[V(0,0),V(2,0),V(2,2),V(0,2)]
    pairs=list(zip(pts,pts[1:]+[V(0,gap)]))
    support=Part.Plane()
    curves=[];edges=[]
    for a,b in pairs:
        pc=Part.Geom2d.Line2dSegment(a,b)
        lo,hi=pc.FirstParameter,pc.LastParameter
        curves.append((pc,lo,hi,False));edges.append(pc.toShape(support,lo,hi))
    return support,curves,edges
for gap in (.0002,.004):
    support,curves,edges=fixture(gap);repairs=[]
    wire=snap_trim_wire(curves,edges,support,repairs)
    assert wire.isClosed() and wire.isValid() and len(wire.Edges)==4 and repairs
    print('PASS UV trim',gap,repairs)
support,curves,edges=fixture(1.2)
try:snap_trim_wire(curves,edges,support)
except ValueError:print('PASS reject inherited millimetric gap')
else:raise AssertionError('unsafe gap admitted')
print('native UV trim recovery finished')
