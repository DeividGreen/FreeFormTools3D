"""Run from the bundled FreeCAD Python on the user's machine; not a GUI test."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import native_brep_0291


def exercise():
    handles=native_brep_0291.bootstrap()
    import FreeCAD as App,Part
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    from test_brep_0298 import clipped_tube
    from freeform_tools_brep_regions import analyze,Settings
    from freeform_tools_brep_cad import reconstruct
    from freeform_tools_brep_volume import verify
    from native_brep_0296 import family
    for offset,slope in ((0.,.8),(.55,1.2)):
        m=analyze(*clipped_tube(offset=offset,slope=slope))
        r=reconstruct(m)
        print('compound',offset,slope,r.status,r.coverage,r.notes,r.issues,flush=True)
        assert r.status=='complete' and len(r.shape.Faces)==5 and not len(r.pending)
        assert r.shape.isValid() and not r.shape.check(True)
        assert max(r.forward.maximum,r.reverse.maximum)<=m.settings.tolerance
    name,p,f,closed=next(case for case in family() if case[0]=='offset')
    m=analyze(p,f,Settings(freeform=True,organic_tolerance=.1));r=reconstruct(m)
    assert r.status=='complete'
    print('independent volume',m.volume,r.volume,verify(r.shape,m),flush=True)
    print('PASS')

if __name__=='__main__':
    exercise()
