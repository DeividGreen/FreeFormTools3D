"""Pure field tests: rigid oblique ends, reverse, parallel equivalence and exact display cuts."""
import numpy as np
from freeform_tools_bend_free import FreePlaneField,preview_free
from freeform_tools_bend_region import ProtectedBendField
from freeform_tools_bend_core import BendField

c0=np.array([0.,0.,0.]);c1=np.array([12.,0.,30.])
n0=np.array([0.,0.,1.]);n1=np.array([-1.,0.,0.]);d=np.array([0.,1.,0.])
f=FreePlaneField(c0,n0,c1,n1,35,d)
p=np.array([[-2.,2.,-3.],[1.,-5.,0.],[2.,4.,-1.]])
q=np.array([[12.,2.,28.],[15.,-3.,31.],[13.,4.,32.]])
assert np.allclose(f(p),p)
assert np.allclose(np.linalg.norm(q[:,None]-q,axis=-1),np.linalg.norm(f(q)[:,None]-f(q),axis=-1))
r=FreePlaneField(c1,n1,c0,n0,35,d);assert np.allclose(r(q),q)
assert np.allclose(f.progress([c0,c1]),[0,1])
g=FreePlaneField([0,0,10],[0,0,1],[0,0,40],[0,0,-1],35,[1,0,0])
h=ProtectedBendField([0,0,0],[0,0,1],50,35,[1,0,0],.2,.8)
pts=np.random.default_rng(42).uniform([-5,-5,0],[5,5,50],size=(1000,3))
assert np.allclose(g(pts),h(pts))
# Two triangles crossing both nonparallel planes.
p=np.array([[0,0,-5],[18,0,35],[0,3,-5],[18,3,35]],float);faces=np.array([[0,1,2],[1,3,2]])
p2,f2,contours=preview_free(p,faces,f)
assert all(len(e)>0 for e in contours)
for (c,n),e in zip(f.planes(),contours):assert np.max(np.abs((p2[e]-c)@n))<1e-8
assert np.isfinite(f(p2)).all()
print('PASS independent rigid field, reverse, parallel equivalence, exact preview contours')
