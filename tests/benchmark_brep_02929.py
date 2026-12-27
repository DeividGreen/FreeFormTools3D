"""Reproduce the 0.29.29 independent geometry and full automatic benchmark.

Generate identical inputs once, then run each separately with either version's
modules on PYTHONPATH. No source CAD is passed to the reconstructor.
Example (native FreeCAD Python):
  python benchmark_brep_02929.py generate /tmp/fft3d_cases
  python benchmark_brep_02929.py run /tmp/fft3d_cases/dev_cross_cylinders.npz
For an earlier version, put that version's FreeFormTools3D on PYTHONPATH first.
"""
import argparse
import collections
import json
from pathlib import Path
import tempfile
from time import perf_counter
import numpy as np


def generate(destination):
    import FreeCAD as A, Part as P, MeshPart
    from freeform_tools_mesh_cad import native_arrays
    from test_brep_arrangement_02929 import fixtures
    v=A.Vector
    files=(('development',('dev_rectangular_multi','dev_oblique_bore','dev_cross_cylinders','dev_cone_clip')),
           ('evaluation',('holdout_sphere_bore','holdout_crossed_bores','holdout_torus_cut','holdout_cone_bore','holdout_noncoaxial_steps','holdout_holes_and_bosses')))
    destination.mkdir(parents=True,exist_ok=True)
    for group,names in files:
        for i,((_,s,_),name) in enumerate(zip(fixtures(A,P,group),names)):
            if i%2:s.rotate(v(),v(2,-3,1),33);s.translate(v(14,9,-7))
            p,f=native_arrays(MeshPart.meshFromShape(Shape=s,LinearDeflection=.04 if i%2 else .025,AngularDeflection=.18,Relative=False))
            np.savez_compressed(destination/(name+'.npz'),points=p,faces=f)
    s=P.makeCylinder(10,14)
    s=s.makeFillet(1.6,[e for e in s.Edges if type(e.Curve).__name__=='Circle' and e.CenterOfMass.z>13])
    reserved=(
        ('reserved_spherical_cap_bore',P.makeSphere(13).common(P.makeBox(30,30,22,v(-15,-15,-9))).cut(P.makeCylinder(2.8,36,v(-18,1,1),v(1,-.12,.14))).removeSplitter()),
        ('reserved_two_cones',P.makeCone(10,6,16).fuse(P.makeCone(4,2.2,15,v(0,0,9),v(.83,.34,.44))).removeSplitter()),
        ('reserved_skew_cylinder_network',P.makeCylinder(9,24).fuse(P.makeCylinder(4.5,17,v(-2,0,13),v(1,.17,.23))).cut(P.makeCylinder(2.1,38,v(-15,1,7),v(1,-.17,.23))).cut(P.makeCylinder(1.7,30,v(1,-14,18),v(-.08,1,-.14))).removeSplitter()),
        ('reserved_fillet_cross_bore',s.cut(P.makeCylinder(2.1,32,v(-16,1,6),v(1,.1,.13))).removeSplitter()))
    for i,(name,s) in enumerate(reserved):
        assert s.isValid() and len(s.Solids)==1
        if i%2==0:s.rotate(v(),v(3,2,-1),49);s.translate(v(-13,21,5))
        p,f=native_arrays(MeshPart.meshFromShape(Shape=s,LinearDeflection=(.018,.06,.035,.027)[i],AngularDeflection=(.14,.24,.2,.17)[i],Relative=False))
        np.savez_compressed(destination/(name+'.npz'),points=p,faces=f)


def run(path,step=False):
    import FreeCAD as A, Part as P
    if not hasattr(P,'makeCompound'):P.makeCompound=P.Compound
    from freeform_tools_brep_auto import reconstruct_auto,complete_candidate
    d=np.load(path);p,f=d['points'],d['faces']
    start=perf_counter();m,r,report=reconstruct_auto(p,f)
    out=dict(case=path.name,source_triangles=len(f),seconds=perf_counter()-start,
             tolerance=m.settings.tolerance,ok=complete_candidate(r,m.settings.tolerance,len(f)),report=report)
    if not out['ok']:return out
    s=r.shape
    out.update(faces=len(s.Faces),types=dict(collections.Counter(type(x.Surface).__name__ for x in s.Faces)),
               strategy=r.general.get('strategy','analytic'),facets=r.general.get('faceted_faces',0),
               bop=r.general.get('bop_status','passed'),forward=r.forward.maximum,reverse=r.reverse.maximum,
               volume_relative_error=abs(s.Volume-m.volume)/m.volume)
    t=P.Shape();t.importBrepFromString(s.exportBrepToString())
    out['brep_roundtrip']=bool(t.isValid() and t.isClosed() and not t.check(True))
    b=s.BoundBox;v=A.Vector
    try:
        c=s.cut(P.makeBox(b.XLength+2,b.YLength+2,b.ZLength*.18+1,v(b.XMin-1,b.YMin-1,b.ZMax-b.ZLength*.18)))
        out['actual_cut_valid']=bool(c.Solids and c.isValid() and not c.check(True) and c.Volume<s.Volume-1e-6)
        out['cut_volume_fraction']=(s.Volume-c.Volume)/s.Volume
    except Exception as e:out['actual_cut_valid']=False;out['cut_error']=str(e)
    if step:
        with tempfile.TemporaryDirectory() as td:
            fn=str(Path(td)/'result.step')
            try:
                s.exportStep(fn);t=P.Shape();t.read(fn)
                out['step_valid']=bool(t.isValid() and t.isClosed() and len(t.Solids)==1 and not t.check(True))
            except Exception as e:out['step_valid']=False;out['step_error']=str(e)
    return out


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action',choices=['generate','run']);ap.add_argument('path',type=Path);ap.add_argument('--step',action='store_true')
    a=ap.parse_args()
    if a.action=='generate':generate(a.path)
    else:print(json.dumps(run(a.path,a.step),ensure_ascii=False))
