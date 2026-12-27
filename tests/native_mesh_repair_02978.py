"""Native regressions independent of user models; run with FreeCAD Python."""
import numpy as np
from native_mesh_repair_02977 import evaluate,cube
from test_mesh_spatial_cap_02978 import warped_prism

def main():
    for n in (11,47,105):
        p,f=warped_prism(n)
        r=evaluate('spatial rim %d'%n,p,f)
        assert r and r['global_complete'] and r['global_status']=='clear'
    p,f=cube(1)
    # A closed body penetrates an open shell; close the latter before union.
    for scale in (.2,1.,3.):
        q=np.vstack((p,p+[8,5,4]))*scale
        g=np.vstack((f[:-2],f+len(p)))
        r=evaluate('open overlapping shells %.1f'%scale,q,g)
        assert r and r['global_complete'] and r['global_status']=='clear'
        assert 'component_repairs' in r['changes']
        assert abs(r['volume']-13120*scale**3)<.01*scale**3
    # Open body separated from closed body: no silent deletion or bridging.
    q=np.vstack((p,p+30));g=np.vstack((f[:-2],f+len(p)))
    assert evaluate('open separate shells',q,g) is None
if __name__=='__main__':main()
