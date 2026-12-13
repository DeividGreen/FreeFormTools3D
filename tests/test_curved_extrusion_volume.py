import ast, math, unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from test_solid import P,L,HAS,shapes
from test_local_twist import CAP
from freeform_tools_curved_math import extrusion_ring

# Execute the production functions without needing FreeCAD GUI/bindings.
path=Path(__file__).resolve().parents[1]/'freeform_tools_curved_object.py'
node=next(n for n in ast.parse(path.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='validate_extrusion_volume')
ns={'math':math}; exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),ns)
validate=ns[node.name]

class Guard(unittest.TestCase):
    def setUp(self):
        self.source=SimpleNamespace(Volume=8000.,common=Mock(return_value=SimpleNamespace(isNull=lambda:False,isValid=lambda:True,Solids=[])))
        self.result=SimpleNamespace(Volume=11999.9); self.extension=Mock(return_value=SimpleNamespace(Volume=4000.))
    def test_exact_fast(self):
        self.result.Volume=12000.; self.assertFalse(validate(self.source,self.result,4000.,self.extension)); self.extension.assert_not_called(); self.source.common.assert_not_called()
    def test_fallback(self):
        self.assertTrue(validate(self.source,self.result,4000.,self.extension)); self.source.common.assert_called_once_with(self.extension.return_value)
    def test_actual_overlap_reject(self):
        self.source.common.return_value.Solids=[object()]
        with self.assertRaisesRegex(ValueError,'solapa'): validate(self.source,self.result,4000.,self.extension)
    def test_null_reject(self):
        self.source.common.return_value.isNull=lambda:True
        with self.assertRaisesRegex(ValueError,'intersección'): validate(self.source,self.result,4000.,self.extension)
    def test_invalid_reject(self):
        self.source.common.return_value.isValid=lambda:False
        with self.assertRaisesRegex(ValueError,'intersección'): validate(self.source,self.result,4000.,self.extension)
    def test_boolean_error_reject(self):
        self.source.common.side_effect=RuntimeError('BOP failed')
        with self.assertRaisesRegex(ValueError,'BOP failed'): validate(self.source,self.result,4000.,self.extension)
    def test_bad_extension_reject(self):
        self.extension.return_value.Volume=3999.
        with self.assertRaisesRegex(ValueError,'aislada'): validate(self.source,self.result,4000.,self.extension)
        self.source.common.assert_not_called()
    def test_gross_mismatch_reject(self):
        self.result.Volume=11900.
        with self.assertRaisesRegex(ValueError,'0,2'): validate(self.source,self.result,4000.,self.extension)
        self.extension.assert_not_called()
    def test_nonfinite(self):
        self.result.Volume=float('nan')
        with self.assertRaisesRegex(ValueError,'no válido'): validate(self.source,self.result,4000.,self.extension)

if HAS:
    from test_curved_extrusion import (twisted_faces,poly,solid_check,BRepBuilderAPI_Sewing,BRepBuilderAPI_MakeSolid,TopoDS,TopAbs_SHELL,BRepGProp,GProp_GProps,BRepCheck_Analyzer)
    import test_curved_twist as twist_tests
    from test_curved_twist import specs_of
    from test_solid import TopAbs_SOLID
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
    from OCP.gp import gp_Pnt

def sew(faces):
    maker=BRepBuilderAPI_Sewing(1e-7)
    for f in faces: maker.Add(f)
    maker.Perform()
    return BRepBuilderAPI_MakeSolid(TopoDS.Shell_s(shapes(maker.SewedShape(),TopAbs_SHELL)[0])).Solid()

def mass(s,eps=None):
    g=GProp_GProps()
    if eps is None: BRepGProp.VolumeProperties_s(s,g)
    else: BRepGProp.VolumeProperties_s(s,g,eps)
    return g.Mass()

class ShapeAdapter:
    def __init__(self,s): self.shape=s
    @property
    def Volume(self): return mass(self.shape)
    @property
    def Solids(self): return shapes(self.shape,TopAbs_SOLID)
    def isNull(self): return self.shape.IsNull()
    def isValid(self): return BRepCheck_Analyzer(self.shape).IsValid()
    def common(self,other):
        op=BRepAlgoAPI_Common(self.shape,other.shape)
        if not op.IsDone(): raise RuntimeError('common failed')
        return ShapeAdapter(op.Shape())

@unittest.skipUnless(HAS,'OCP unavailable')
class Kernel(unittest.TestCase):
    def test_lower_cap_after_two_twists(self):
        p,patch,faces=twisted_faces(P,L,CAP,75,15); p,sp,faces=twist_tests.Kernel().apply(p,specs_of(patch),faces,CAP,70,20)
        ix=next(i for i,(f,_) in enumerate(sp) if set(f)=={0,1,2,3}); loop=sp[ix][0]
        base=[p[i] for i in loop]; new=extrusion_ring(p,loop,(0,0,-1),10,1)
        sides=[poly([base[j],base[(j+1)%4],new[(j+1)%4],new[j]]) for j in range(4)]
        ef=[poly(list(reversed(base))),poly(new)]+sides; rf=faces[:ix]+faces[ix+1:]+[poly(new)]+sides
        solid_check(self,ef,8,12); solid_check(self,rf,12,20)
        a,b,e=sew(faces),sew(rf),sew(ef)
        err=mass(b)-mass(a)-4000
        self.assertGreater(abs(err),2e-6*12000); self.assertLess(abs(mass(b,1e-9)-mass(a,1e-9)-4000),.001)
        self.assertTrue(validate(ShapeAdapter(a),ShapeAdapter(b),4000.,lambda:ShapeAdapter(e)))
        print('extrusion volume regression: default error',err,'adaptive error',mass(b,1e-9)-mass(a,1e-9)-4000,flush=True)
    def test_real_intersection_rejected(self):
        a=ShapeAdapter(BRepPrimAPI_MakeBox(20,20,20).Solid()); e=ShapeAdapter(BRepPrimAPI_MakeBox(gp_Pnt(0,0,19.99975),20,20,10).Solid())
        # 0.1 mm³ overlap, small enough to trigger the numerical fallback.
        self.assertTrue(a.common(e).Solids)
        with self.assertRaisesRegex(ValueError,'solapa'): validate(a,SimpleNamespace(Volume=11999.9),4000.,lambda:e)
