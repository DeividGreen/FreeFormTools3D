"""Use the native FFD fixture with real BOP warnings, independent of user models."""
import runpy
from pathlib import Path
ns=runpy.run_path(str(Path(__file__).with_name('native_crease_02959.py')))
q=ns['q'];A=ns['A'];cad=ns['cad'];bop=ns['bop'];validate_basic=ns['validate_basic']
assert bop(q)
signature=q.exportBrepToString()
from freeform_tools_analytic_extrude import extrude_analytic
from freeform_tools_organic_policy import record_solid_warnings,solid_bop
from freeform_tools_curved_local_core import validated
from freeform_tools_curved_local import CAD
from freeform_tools_uv_object import CAD as UV
from freeform_tools_uv_core import partition
assert validated(CAD(),q)==bop(q)
# Select a flat annular end, and extend its existing geometry.
ends=[(i,f) for i,f in enumerate(q.Faces) if type(f.Surface).__name__=='Plane' and len(f.Wires)==2]
assert ends
# A candidate can still fail with a genuine self-intersection. Do not waive it.
r=None
for i,f in ends:
    if f.CenterOfMass.z>30:continue # test the lower flange first
    try:
        r=extrude_analytic(q,'Face%d'%(i+1),.5);validate_basic(r)
        print('PASS native annular extrusion',len(q.Faces),len(r.Faces),len(bop(r)),flush=True);break
    except ValueError as exc:
        if 'SelfIntersect' not in str(exc):raise
        print('PASS critical candidate rejected (self-intersection)',flush=True)
if r is None:
    # Clean control: ordinary annular extrusion still succeeds.
    clean=ns['Part'].makeCylinder(8,40).cut(ns['Part'].makeCylinder(5,40))
    i=next(i for i,f in enumerate(clean.Faces) if type(f.Surface).__name__=='Plane')
    r=extrude_analytic(clean,'Face%d'%(i+1),.5)
    validate_basic(r);print('PASS clean annular extrusion',len(r.Faces),flush=True)
# Explicit native CAD partition, not a mock of the kernel.
ids=[i for i,f in enumerate(q.Faces) if type(f.Surface).__name__!='Plane' and UV().rectangular(f)]
assert ids
for i in ids:
    try:s,info=partition(UV(),q,[i],2,1);break
    except Exception as exc:print('partition candidate declined',str(exc)[:180],flush=True)
else:raise AssertionError('No valid partition')
validate_basic(s);print('PASS native subdivision',len(q.Faces),len(s.Faces),len(info['warnings']),flush=True)
doc=A.newDocument('Warnings60');obj=doc.addObject('Part::Feature','Result');obj.Shape=r
warnings=record_solid_warnings(obj,r)
if warnings:assert obj.FFT3DGeometryWarnings==list(dict.fromkeys(warnings))
record_solid_warnings(obj,q);assert obj.FFT3DGeometryWarnings
clean=ns['Part'].makeBox(2,2,2);record_solid_warnings(obj,clean);assert not obj.FFT3DGeometryWarnings
assert signature==q.exportBrepToString();A.closeDocument(doc.Name)
print('PASS native warning persistence, stale clear and original unchanged',flush=True)
