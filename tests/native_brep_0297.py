"""Run with FreeCAD's bundled Python; not required for normal installation.
Checks the actual FreeCAD mesh gate, native B-spline construction and solid.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import native_brep_0291


def exercise():
    handles=native_brep_0291.bootstrap()
    import FreeCAD as App
    import Part
    from test_brep_closed_0297 import organic
    from freeform_tools_brep_regions import analyze,Settings
    from freeform_tools_brep_cad import reconstruct
    print('FreeCAD',App.Version()[:4],'OCCT',Part.OCC_VERSION)
    for i,n in ((0,24),(1,24),(2,24),(0,81)):
        m=analyze(*organic(n,i),Settings(freeform=True,organic_tolerance=.1))
        assert m.closed_atlas is not None, m.freeform_issues
        r=reconstruct(m)
        print(i,n,r.status,r.coverage,r.issues,flush=True)
        assert r.status=='complete' and r.shape is not None
        assert r.shape.isValid() and not r.shape.check(True) and r.shape.isClosed()
        assert len(r.shape.Faces)==6 and len(r.shape.Edges)==12 and len(r.shape.Vertexes)==8
        assert r.coverage==1. and len(r.pending)==0 and len(r.organic)==6
        assert max(r.forward.maximum,r.reverse.maximum)<=.1
        assert r.tolerance<=2.01e-7
        print('max deviation',max(r.forward.maximum,r.reverse.maximum),'seam angle',m.closed_atlas_angle,'volume',r.volume)
    print('PASS')

if __name__=='__main__':
    import native_brep_0297
    native_brep_0297.exercise()
