"""Periodic and mixed reconstruction in the FreeCAD 26.3 native runtime."""
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import native_brep_0291


def loft(r,z,closed=True,n=96):
    t = np.arange(n)*2*np.pi/n
    rings = [np.column_stack((rad*np.cos(t),rad*np.sin(t),np.broadcast_to(h,t.shape)))
             for rad,h in zip(r,z)]
    p = np.vstack(rings)
    a = np.arange(len(p)-n)
    b = a-a%n+(a+1)%n
    f = np.vstack((np.c_[a,b,b+n],np.c_[a,b+n,a+n]))
    if closed:
        i = np.arange(n)
        j = (i+1)%n
        end = len(p)-n
        f = np.vstack((f,np.c_[i*0+len(p),j,i],np.c_[i*0+len(p)+1,i+end,j+end]))
        p = np.vstack((p,[0.,0.,z[0]],[0.,0.,z[-1]]))
    return p,f


def shapes():
    z = np.linspace(0.,10.,21)
    a = np.arange(96)*2*np.pi/96
    bulge = np.sin(np.pi*z/10.)
    wave = 5.+bulge[:,None]*(.6+.3*np.cos(3*a))
    yield 'tube',loft(wave,z)
    yield 'ring',loft(np.linspace(3.,7.,21),bulge*.55,False)
    yield 'transition',loft([3.,*np.linspace(3.,6.,21),6.],[-4.,*(.7*bulge),4.])
    yield 'open',loft(wave,z,False)
    p,f = loft(wave,z)
    p[:,0] *= 1.15
    axis,_ = np.linalg.qr(np.random.default_rng(815).normal(size=(3,3)))
    yield 'oblique-oval',(p@axis+[5,-4,7],f)


def exercise():
    handles = native_brep_0291.bootstrap()
    import FreeCAD as App
    import Part
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0,str(root))
    from freeform_tools_brep_regions import analyze,Settings
    from freeform_tools_brep_cad import reconstruct
    assert tuple(App.Version()[:3])==('26','3','0')
    print(App.Version()[:4],Part.OCC_VERSION)
    failed = []
    for name,(p,f) in shapes():
        m = analyze(p,f,Settings(freeform=True,organic_tolerance=.1))
        print(name,len(f),m.seconds,m.freeform_issues,[(r.surface.kind,getattr(r.surface,'peak',None)) for r in m.regions])
        result = reconstruct(m)
        print(result.status,result.issues,result.coverage,result.seconds,result.organic,result.tolerance,
              [r.surface.net.shape for r in m.regions if r.surface.kind=='bspline'],m.volume,result.volume)
        try:
            closed = name not in ('ring','open')
            assert result.status==('complete' if closed else 'partial') and not result.issues
            assert not len(result.pending) and abs(result.coverage-1.)<1e-8
            shape = result.shape
            assert shape.isValid() and not shape.check(True) and result.tolerance<=2.01e-7
            assert len(shape.Faces)==(5 if name=='transition' else 3 if closed else 1)
            assert bool(shape.Solids)==closed and shape.isClosed()==closed
            assert len(result.organic)==1
            assert all(max(a.maximum,b.maximum)<=.1 for a,b in result.organic.values())
            patch = next(g for g in shape.Faces if type(g.Surface).__name__=='BSplineSurface')
            assert patch.Surface.isUPeriodic() and len(patch.Edges)==3
            assert len(patch.OuterWire.OrderedEdges)==4
            assert sum(any(e.isSame(h) for other in shape.Faces if not other.isSame(patch)
                           for h in other.Edges) for e in patch.Edges)==(2 if closed else 0)
            copy = Part.Shape()
            copy.importBrepFromString(shape.exportBrepToString())
            assert copy.isValid() and not copy.check(True)
        except AssertionError:
            failed.append(name)
    assert not failed,failed
    print('PASS')


if __name__=='__main__':
    import native_brep_0295
    native_brep_0295.exercise()
