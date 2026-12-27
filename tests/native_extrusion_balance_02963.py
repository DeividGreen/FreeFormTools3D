"""Reproduce the 0.29.62 mass gate failure on a synthetic thin B-spline."""
import os,sys,types,math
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
from freeform_tools_inset_adaptive import build
from freeform_tools_curved_local import CAD,trimmed_direction
from freeform_tools_curved_local_core import extrude
from freeform_tools_organic_policy import solid_bop
V=A.Vector
surf=Part.BSplineSurface()
poles=[[V((4+9*j/3)*(i/3-.5),15*j/3,4*math.sin(i*math.pi/3)+2*j/3+1.5*math.sin(j*math.pi/3)*(i/3)) for j in range(4)] for i in range(4)]
surf.buildFromPolesMultsKnots(poles,[4,4],[4,4],[0.,1.],[0.,1.],False,False,3,3)
s=surf.toShape().extrude(V(0,0,-.04))
i=next(i for i,f in enumerate(s.Faces) if type(f.Surface).__name__=='BSplineSurface' and f.CenterOfMass.z>1.8)
for k in range(2):
    r,_=build(s,i,.7);f0=s.Faces[i]
    j=min((j for j,f in enumerate(r.Faces) if type(f.Surface).__name__=='BSplineSurface' and len(f.Wires)==1 and f.Area<f0.Area and f.CenterOfMass.z>1.8),key=lambda j:abs(r.Faces[j].CenterOfMass.z-f0.CenterOfMass.z))
    f=r.Faces[j];n=trimmed_direction(f)
    if k==0:
        delta=V(*map(float,n*.015));s=r.fuse(f.extrude(delta));solid_bop(s)
        target=f.CenterOfMass+delta
        i=min(range(len(s.Faces)),key=lambda j:(s.Faces[j].CenterOfMass-target).Length)
        continue
    sig=r.exportBrepToString()
    for d in (.015,-.015):
        ref=r.copy(); t=ref.Faces[j].extrude(V(*map(float,n*d)));raw=ref.fuse(t) if d>0 else ref.cut(t)
        err=raw.Volume-ref.Volume-(t.Volume if d>0 else -t.Volume)
        old_limit=max(.002*r.Volume,.01*t.Volume,1e-6)
        print('Former limit',old_limit,'actual integration error',err,flush=True)
        # Numerical quadrature varies with OCCT release. On the baseline
        # kernel this exceeds the old gate in both directions.
        q=extrude(CAD(),r,j,d,normal=n);solid_bop(q)
        assert r.exportBrepToString()==sig and (q.Volume-r.Volume)*d>0
        assert len(q.Faces)==16
        print('PASS thin chained extrusion',d,len(q.Faces),flush=True)
