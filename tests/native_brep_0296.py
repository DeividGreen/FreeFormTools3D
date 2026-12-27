"""Small deformation family, periodic BRep checks and analytical fallback."""
from pathlib import Path
import sys
import numpy as np
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import native_brep_0291
from native_brep_0295 import loft


def family():
    theta = np.linspace(-2.,2.,33)
    yield 'returning',*loft(5.+1.2*np.cos(theta),1.2*np.sin(theta),False),False
    t = np.linspace(0.,1.,21)
    a = np.arange(96)*2*np.pi/96
    for name in ('offset','tilt','lobed','wavy','annular'):
        ring = name=='annular'
        closed = name not in ('wavy','annular')
        r = (3+3*t if ring else 4+.42*np.sin(np.pi*t))[:,None]
        r = r*(1.+(.05 if name in ('lobed','wavy','annular') else .0)*np.cos(3*a))
        z = .45*np.sin(np.pi*t) if ring else 10*t
        p,f = loft(r,z,closed)
        q = p[:len(t)*len(a)].reshape(len(t),len(a),3)
        v = t[:,None]
        q[:,:,0] *= 1.+.12*v
        if name=='tilt':
            q[:,:,2] += .22*v*q[:,:,0]
        if name=='wavy':
            q[:,:,2] += .32*np.sin(2*a)
        q[:,:,0] += (.55 if ring else 2.)*v
        q[:,:,1] += .22*np.sin(np.pi*v)
        if closed:
            p[-1,0] += 2.
        yield name,p,f,closed


def exercise():
    handles = native_brep_0291.bootstrap()
    import FreeCAD as App,Part
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    from freeform_tools_brep_regions import analyze,Settings
    from freeform_tools_brep_cad import reconstruct
    import freeform_tools_brep_mixed as mixed
    assert tuple(App.Version()[:3])==('26','3','0')
    cfg = Settings(freeform=True,organic_tolerance=.1)
    errors = []
    for name,p,f,closed in family():
        m = analyze(p,f,cfg)
        r = reconstruct(m)
        print(name,r.status,r.coverage,m.freeform_issues,r.issues,r.organic,m.seconds+r.seconds,flush=True)
        if r.status!=('complete' if closed else 'partial'):
            errors.append(name)
            continue
        assert r.shape.isValid() and not r.shape.check(True) and r.shape.isClosed()==closed
        assert len(r.shape.Faces)==(3 if closed else 1) and not len(r.pending)
        assert len(r.organic)==1 and r.tolerance<=2.01e-7
        assert all(max(a.maximum,b.maximum)<=.1 for a,b in r.organic.values())
        assert any(type(g.Surface).__name__=='BSplineSurface' and g.Surface.isUPeriodic()
                   for g in r.shape.Faces)
    p,f = loft(np.full(13,4.),np.linspace(0.,10.,13))
    m = analyze(p,f,cfg)
    assert len(m.cylinders)==1 and not reconstruct(m).alternatives
    with patch.object(mixed,'cylinder_patch',side_effect=ValueError('Rejected trim')):
        r = reconstruct(m)
        control = reconstruct(analyze(p,f))
    print('fallback',r.status,list(r.alternatives),r.issues,control.status)
    assert r.status=='complete' and set(r.alternatives)==set(m.cylinders)
    assert not r.shape.check(True) and r.shape.isValid() and m.regions[m.cylinders[0]].surface.kind=='cylinder'
    assert control.status=='partial' and not control.alternatives
    assert not errors,errors
    print('PASS')


if __name__=='__main__':
    import native_brep_0296
    native_brep_0296.exercise()
