"""Actual FreeCAD / OCCT regression on a generic FFD-protected flanged tube."""
import os,sys,types
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
if os.path.isdir('/usr/lib/freecad-python3/lib'):sys.path.insert(0,'/usr/lib/freecad-python3/lib')
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import FreeCAD as A,Part
try:import PySide
except ImportError:
    import PySide2
    sys.modules['PySide']=PySide2
from PySide import QtWidgets
app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
gui=types.ModuleType('FreeCADGui');gui.addCommand=lambda *a:None;sys.modules['FreeCADGui']=gui
from freeform_tools_crease import CAD
from freeform_tools_crease_core import blend
from freeform_tools_cage_object import PreparedCage
from freeform_tools_cage_math import lattice
from freeform_tools_organic_policy import validate_basic,bop
import numpy as np
cad=CAD()
V=A.Vector
s=Part.makeCylinder(8,40).fuse(Part.makeCylinder(11,3)).fuse(Part.makeCylinder(11,3,V(0,0,37))).cut(Part.makeCylinder(5,40)).removeSplitter()
p=PreparedCage(s);dims=(3,3,3);c=np.array(lattice(p.bounds,dims));L=p.bounds[2][1]-p.bounds[2][0]
groups=[]
for z in [0,40]:
    groups.append(' '.join('Face%d'%(i+1) for i,f in enumerate(s.Faces) if max(abs(f.BoundBox.ZMin-z),abs(f.BoundBox.ZMax-z))<=3.00001))
t=c[:,2]/L
c[:,0]+=6*t*t;c[:,1]+=2*t;c[:,0]+=1.5*t*(c[:,0]-np.mean(c[:,0]))/max(1.,np.ptp(c[:,0]))
q=p.build(dims,c,(),12,groups);validate_basic(q)
notices=bop(q)
print('FFD',len(q.Faces),notices,flush=True)
signature=q.exportBrepToString()
# Choose a flange exterior rim by adjacency to planar annular face and length.
from freeform_tools_crease_core import selection
candidates=[]
for j,f in enumerate(q.Faces):
    if type(f.Surface).__name__!='Plane' or len(f.Wires)!=2:continue
    for i,_ in selection(cad,q,['Face%d'%(j+1)])[0]:
        candidates.append((q.Edges[i].Length,i))
assert candidates
success=False
for _,i in sorted(candidates,reverse=True):
    try:
        # Representative requested radius, no adapt or automatic reduction.
        result,info=blend(cad,q,['Edge%d'%(i+1)],.5)
    except Exception as exc:
        print('kernel declined',i,str(exc)[:350],flush=True);continue
    validate_basic(result);assert info['source_warnings']==notices;assert info['warnings']==bop(result)
    assert q.exportBrepToString()==signature
    print('PASS native fillet',i,len(q.Faces),len(result.Faces),info,flush=True)
    success=True;break
assert success
assert notices,'Fixture did not reproduce native advisory warnings on this kernel.'
