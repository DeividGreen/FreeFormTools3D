"""Run with FreeCAD's bundled Python; exercises actual native decimation and Part."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import native_brep_0291


def exercise():
    handles=native_brep_0291.bootstrap()
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    from test_brep_general_0299 import torus
    from freeform_tools_brep_general import analyze_general,reconstruct_general
    from freeform_tools_brep_regions import Settings
    m=analyze_general(*torus(96,48),Settings(organic_tolerance=.25))
    r=reconstruct_general(m)
    print('native local atlas',r.status,r.general,r.issues,flush=True)
    if r.shape is not None:
        assert r.status=='complete' and not len(r.pending)
        assert r.shape.isValid() and not r.shape.check(True)
        assert len(r.shape.Faces)<len(m.faces)
        assert max(r.forward.maximum,r.reverse.maximum)<=m.settings.organic_tolerance
        print('PASS',r.forward,r.reverse,flush=True)
    else:
        raise RuntimeError('No valid local atlas: '+str(r.general))

if __name__=='__main__': exercise()
