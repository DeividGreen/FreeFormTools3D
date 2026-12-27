"""Native polar faces, ordinary regression, and downstream editing."""
import sys,os,types,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
if os.path.isdir('/usr/lib/freecad-python3/lib'):sys.path.insert(0,'/usr/lib/freecad-python3/lib')
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import FreeCAD as A,Part
try:import PySide
except ImportError:
    import PySide2;sys.modules['PySide']=PySide2
from PySide import QtWidgets
app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
gui=types.ModuleType('FreeCADGui');gui.addCommand=lambda *a:None;sys.modules['FreeCADGui']=gui
from freeform_tools_uv_object import build_uv
from freeform_tools_inset_adaptive import AdaptiveInset,build,uv_domain
from freeform_tools_curved_local import CAD,trimmed_direction
from freeform_tools_curved_local_core import extrude,cells
from freeform_tools_organic_policy import solid_bop
V=A.Vector
doc=A.newDocument()
def run(s,i,m):
    sig=s.exportBrepToString()
    a=AdaptiveInset(s.Faces[i],resolution=97);w,info=a.preview(m)
    r,info=build(s,i,m,a);solid_bop(r)
    assert s.exportBrepToString()==sig
    assert len(r.Faces)==len(s.Faces)+1
    assert info['inner_faces']==1 and info['style'] in ('smooth','polygon')
    assert abs(r.Volume/s.Volume-1)<.01 # regression observation, not engine gate
    print('PASS polar inset',type(s.Faces[i].Surface).__name__,m,len(s.Faces),len(r.Faces),info['minimum'],info['maximum'],'BOP notices',len(info['warnings']),flush=True)
    return r,w
def inner_face(r,w):
    # Find the actual new face by bidirectional distance to its rim, not face index.
    from freeform_tools_organic_surface import on_face
    candidates=[]
    pts=[p for e in w.Edges for p in e.discretize(Number=17)]
    for j,f in enumerate(r.Faces):
        if len(f.Wires)!=1:continue
        rim=f.OuterWire
        error=max([Part.Vertex(p).distToShape(rim)[0] for p in pts]+[Part.Vertex(p).distToShape(w)[0] for e in rim.Edges if e.Length>1e-10 for p in e.discretize(Number=17)])
        candidates.append((error,j))
    error,j=min(candidates)
    assert error<.002,(error,j)
    return j
for dims in [(2,4,4),(20,13,9),(8,15,12)]:
    o=doc.addObject('Part::Ellipsoid','Ellipsoid');o.Radius1,o.Radius2,o.Radius3=dims;doc.recompute()
    q,_=build_uv(o.Shape,[0],2,2)
    for i in (0,1):
        m=.2*q.Faces[i].Area/q.Faces[i].OuterWire.Length
        r,w=run(q,i,m)
        if dims==(20,13,9) and i==0:
            j=inner_face(r,w)
            run(r,j,.5)
            for d in (.3,-.3):
                out=extrude(CAD(),r,j,d,normal=trimmed_direction(r.Faces[j]))
                solid_bop(out);assert (out.Volume-r.Volume)*d>0
                print('PASS chained polar cap extrusion',d,flush=True)
for s in (Part.makeCone(12,0,20,V(),V(0,0,1),90),Part.makeSphere(12,V(),V(0,0,1),0,90,90)):
    i=next(i for i,f in enumerate(s.Faces) if type(f.Surface).__name__!='Plane')
    run(s,i,.75)
# Full periodic face must still be rejected, not assigned an artificial seam.
for s in (Part.makeCylinder(8,15),Part.makeTorus(12,3)):
    i=next(i for i,f in enumerate(s.Faces) if type(f.Surface).__name__!='Plane')
    try:uv_domain(s.Faces[i])
    except ValueError as exc:assert 'costura' in str(exc)
    else:raise AssertionError('Full periodic face accepted')
print('PASS full-period seam guard',flush=True)
A.closeDocument(doc.Name)
