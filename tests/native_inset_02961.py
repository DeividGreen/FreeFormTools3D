"""Native regressions for planar holes, polygon topology and curved metric inset."""
import runpy
from pathlib import Path
import os,sys,types
if len(sys.argv)>1:
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    if os.path.isdir('/usr/lib/freecad-python3/lib'):sys.path.insert(0,'/usr/lib/freecad-python3/lib')
    import FreeCAD as A,Part
    try:import PySide
    except ImportError:
        import PySide2;sys.modules['PySide']=PySide2
    from PySide import QtWidgets
    app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    gui=types.ModuleType('FreeCADGui');gui.addCommand=lambda *a:None;sys.modules['FreeCADGui']=gui
    q=Part.Shape();q.read(sys.argv[1])
else:
    ns=runpy.run_path(str(Path(__file__).with_name('native_crease_02959.py')))
    A,Part,q=ns['A'],ns['Part'],ns['q']
from freeform_tools_inset_planar import build,polygon_points,partitions,planar_face
from freeform_tools_organic_policy import solid_bop
from freeform_tools_curved_local import CAD
from freeform_tools_curved_local_core import metric_cells,inset
V=A.Vector

def check(s,name,mode,v):
    sig=s.exportBrepToString()
    r=build(s,name,mode,v,polygon_points(s,name))
    solid_bop(r)
    assert abs(r.Volume-s.Volume)<max(1e-6,s.Volume*.002)
    assert s.exportBrepToString()==sig and len(r.Faces)>len(s.Faces)
    print('PASS planar',len(s.Faces),len(r.Faces),'mode',mode,flush=True)
    return r
ann=Part.makeCylinder(10,20).cut(Part.makeCylinder(6,20))
plate=Part.makeBox(30,20,5).cut(Part.makeCylinder(3,5,V(8,10,0))).cut(Part.makeCylinder(4,5,V(22,10,0)))
box=Part.makeBox(20,10,5);circle=Part.makeCylinder(9,10)
for s in (ann,plate,box,circle):
    i=next(i for i,f in enumerate(s.Faces) if type(f.Surface).__name__=='Plane')
    for mode,v in ((0,.5),(1,.75)):check(s,'Face%d'%(i+1),mode,v)
    if s is ann:
        f=planar_face(s.Faces[i]);r,c=partitions(f,0,.5);assert len(r)==2 and len(c.Wires)==2
        try:partitions(f,0,2.1)
        except ValueError:pass
        else:raise AssertionError('overlapping margins accepted')
        print('PASS annular overlap rejected',flush=True)
# Both native protected ends can be tried; no success by suppressing BOP.
count=0
for i,f in enumerate(q.Faces):
    if type(f.Surface).__name__=='Plane' and len(f.Wires)==2:
        check(q,'Face%d'%(i+1),0,.5);count+=1
assert count
# Cylinder and tapered sector, rectangular nondegenerate UV domains.
cad=CAD()
for s in (Part.makeCylinder(12,30,V(),V(0,0,1),90),Part.makeCone(12,7,30,V(),V(0,0,1),90)):
    i=next(i for i,f in enumerate(s.Faces) if type(f.Surface).__name__!='Plane' and cad.rectangular(f));f=s.Faces[i]
    domains,span=metric_cells(cad,f,1.0);assert len(domains)==9
    for margin in (None,1.0):
        r=inset(cad,s,i,.7,margin=margin);solid_bop(r);assert len(r.Faces)==len(s.Faces)+8
        print('PASS curved',type(f.Surface).__name__,margin,span,len(r.Faces),flush=True)
