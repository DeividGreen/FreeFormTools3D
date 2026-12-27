"""Reproduce a discretization-induced contact, without customer geometry.

Two thin, separated closed shells with offset axial stations. Different
triangulations approximate the same locally injective circular map with
different chords; the narrow gap can close numerically.
"""
import os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tests'))
if os.path.isdir('/usr/lib/freecad-python3/lib'):sys.path.insert(0,'/usr/lib/freecad-python3/lib')
import FreeCAD,Mesh,numpy as np
from test_mesh_bend_02954 import P,F
from freeform_tools_mesh_ffd import refine,validate
from freeform_tools_mesh_axial import mesh_frame
from freeform_tools_bend_core import BendField
from freeform_tools_mesh_bend_core import deform_bend_mesh
from freeform_tools_mesh_bend_recovery import verified_bend
from freeform_tools_mesh_cad import verified_native,NativeMeshError,native_arrays
a=P.copy();a[:,0]*=.1
b=a.copy();b[:,0]+=1.02;b[:,2]=b[:,2]*.95+.37
b,g=refine(b,F,5)
p=np.vstack((a,b));f=np.vstack((F,g+len(a)));before=p.copy()
verified_native(p,f,allow_exact=True)
field=BendField(*mesh_frame(p,2),60,[1,0,0])
q,h,i=deform_bend_mesh(p,f,field)
try:verified_native(q,h,allow_exact=True)
except NativeMeshError as exc:
    assert exc.failures==('Autointersecciones detectadas por FreeCAD.',),exc
    print('Initial native failure',len(h),flush=True)
else:
    raise AssertionError('Expected discretization-induced intersection not reproduced on this native kernel')
m,n,info=verified_bend(p,f,field,i['tolerance'],log=lambda x:None)
assert info['contact_refinement_passes']>0 and m.CountFacets>len(h)
assert field.angle==60
validate(*native_arrays(m));np.testing.assert_array_equal(p,before)
print('PASS native contact recovery',len(h),'->',m.CountFacets,info,n,flush=True)
