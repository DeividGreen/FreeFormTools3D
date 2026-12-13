"""Exercise production sewing dispatch with an OCCT-backed FreeCAD facade.
No FreeCAD UI runtime required; the facade deliberately ignores sewShape(tol).
"""
import math,sys,types,unittest,os,json
from unittest.mock import patch
from freeform_tools_sewing import sew_solid,inherited_margin
from test_reconstruct_organic import OrganicCAD,HAS
if HAS:
    from OCP.BRep import BRep_Builder
    from OCP.BRepTools import BRepTools
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy,BRepBuilderAPI_Sewing,BRepBuilderAPI_MakeSolid,BRepBuilderAPI_Transform
    from OCP.BRepLib import BRepLib
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.TopoDS import TopoDS,TopoDS_Shape,TopoDS_Compound
    from OCP.TopAbs import TopAbs_SHELL,TopAbs_FACE,TopAbs_SOLID
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
    from OCP.gp import gp_Trsf,gp_Vec
    from test_solid import shapes


def sew(shape,tol):
    op=BRepBuilderAPI_Sewing(tol);op.Add(shape);op.Perform();return op.SewedShape()

class Shape:
    def __init__(self,s):self.s=s
    def copy(self):return Shape(BRepBuilderAPI_Copy(self.s).Shape())
    @property
    def Faces(self):return [Shape(x) for x in shapes(self.s,TopAbs_FACE)]
    @property
    def Shells(self):return [Shape(x) for x in shapes(self.s,TopAbs_SHELL)]
    @property
    def Solids(self):return [Shape(x) for x in shapes(self.s,TopAbs_SOLID)]
    @property
    def Volume(self):return OrganicCAD().volume(self.s)
    def getTolerance(self,mode):return OrganicCAD().max_tolerance(self.s)
    def isNull(self):return self.s.IsNull()
    def isClosed(self):return BRep_Tool_IsClosed(self.s)
    def isValid(self):return BRepCheck_Analyzer(self.s).IsValid()
    def reverse(self):self.s.Reverse()
    def sewShape(self,tol):self.s=sew(self.s,1e-6) # old wrapper ignores tol

def BRep_Tool_IsClosed(s):
    from OCP.BRep import BRep_Tool
    return BRep_Tool.IsClosed_s(s)

class Part:
    @staticmethod
    def makeCompound(faces):
        c=TopoDS_Compound();b=BRep_Builder();b.MakeCompound(c)
        for f in faces:b.Add(c,f.s)
        return Shape(c)
    @staticmethod
    def makeSolid(shell):
        s=BRepBuilderAPI_MakeSolid(TopoDS.Shell_s(shell.s)).Solid();BRepLib.OrientClosedSolid_s(s);return Shape(s)

class Doc:
    def __init__(self,app,name):self.Name=name;self.app=app;self.objects={}
    def addObject(self,kind,name):
        o=types.SimpleNamespace(State=[]);self.objects[name]=o;return o
    def recompute(self):
        f=self.objects['Sewing'];src,names=f.ShapeList[0]
        assert len(names)==len(src.Shape.Faces) and not f.Nonmanifold
        self.app.used.append(f.Tolerance)
        if self.app.fail:raise ValueError('native test failure')
        f.Shape=Shape(sew(src.Shape.s,f.Tolerance))

class App:
    def __init__(self):self.original=types.SimpleNamespace(Name='Original');self.ActiveDocument=self.original;self.closed=[];self.used=[];self.fail=False
    def newDocument(self,name,hidden=False,temporary=False):
        assert hidden and temporary
        d=Doc(self,name);self.ActiveDocument=d;return d
    def closeDocument(self,name):self.closed.append(name);self.ActiveDocument=None
    def setActiveDocument(self,name):assert name==self.original.Name;self.ActiveDocument=self.original

@unittest.skipUnless(HAS,'OCP unavailable')
class SewingCompat(unittest.TestCase):
    def setUp(self):self.app=App();self.c=OrganicCAD()
    def fixture(self,gap):
        s=BRepPrimAPI_MakeBox(10,10,10).Shape();fs=self.c.faces(s)
        # translate the face at x=10 outwards; other faces remain unchanged.
        i=next(i for i,f in enumerate(fs) if abs(self.c.bounds(f)[0]-10)<1e-8)
        t=gp_Trsf();t.SetTranslation(gp_Vec(gap,0,0));fs[i]=TopoDS.Face_s(BRepBuilderAPI_Transform(fs[i],t,True).Shape())
        return [Shape(f) for f in fs]
    def test_native_fallback(self):
        fs=self.fixture(1.4e-6)
        with patch.dict(sys.modules,{'Surface':types.ModuleType('Surface')}):r=sew_solid(self.app,Part,fs,2e-6)
        self.assertEqual(self.app.used,[2e-6]);self.assertEqual(len(self.app.closed),1);self.assertIs(self.app.ActiveDocument,self.app.original)
        self.assertFalse(self.c.bop_error(r.s));self.assertEqual(len(r.Faces),6)
    def test_fast_path(self):
        fs=[Shape(f) for f in self.c.faces(BRepPrimAPI_MakeBox(1,1,1).Shape())]
        r=sew_solid(self.app,Part,fs,2e-6);self.assertEqual(self.app.used,[]);self.assertEqual(len(r.Faces),6)
    def test_cleanup_on_error(self):
        self.app.fail=True
        with patch.dict(sys.modules,{'Surface':types.ModuleType('Surface')}), self.assertRaisesRegex(ValueError,'native test failure'):
            sew_solid(self.app,Part,self.fixture(1.4e-6),2e-6)
        self.assertEqual(len(self.app.closed),1);self.assertIs(self.app.ActiveDocument,self.app.original)
    def test_reject_gap_beyond_margin(self):
        with patch.dict(sys.modules,{'Surface':types.ModuleType('Surface')}), self.assertRaisesRegex(ValueError,'envolvente'):
            sew_solid(self.app,Part,self.fixture(1e-3),2e-6)
        self.assertIs(self.app.ActiveDocument,self.app.original)
    def test_budget(self):
        with self.assertRaisesRegex(ValueError,'intervalo'):sew_solid(self.app,Part,self.fixture(0),.001)
    def test_real_diagnostic(self):
        path=os.environ.get('FFT3D_SEW_FIXTURE')
        if not path:self.skipTest('External diagnostic not distributed')
        from freeform_tools_reconstruct_core import reconstruct
        class DispatchCAD(OrganicCAD):
            def sew_organic(inner,faces,tol):
                return sew_solid(self.app,Part,[Shape(f) for f in faces],tol).s
        s=TopoDS_Shape();self.assertTrue(BRepTools.Read_s(s,os.path.join(path,'solid.brep'),BRep_Builder()))
        with open(os.path.join(path,'case.json'),encoding='utf-8') as f:d=json.load(f)
        c=DispatchCAD()
        with patch.dict(sys.modules,{'Surface':types.ModuleType('Surface')}):
            r,i=reconstruct(c,s,d['selection'],'organic',d['interior_tolerance_mm'],d['crest_limit_deg'],d['volume_limit_percent'],d['rim_tolerance_mm'])
        self.assertEqual(i['after'],len(c.faces(s))-1);self.assertFalse(c.bop_error(r));self.assertTrue(self.app.used);self.assertIs(self.app.ActiveDocument,self.app.original)
        print('diagnostic fallback',i,'native tolerances',self.app.used,flush=True)

@unittest.skipUnless(HAS,'OCP unavailable')
class BoundaryCompatibility(unittest.TestCase):
    def test_external_segmented_faces(self):
        path=os.environ.get('FFT3D_SEW_FIXTURE')
        if not path:self.skipTest('External diagnostic not distributed')
        from freeform_tools_uv_boundary import rectangular_boundary
        from freeform_tools_curved_local_core import patch_data,direction
        from freeform_tools_conform import cuts
        class Compat(OrganicCAD):
            def rectangular(self,f):return super().rectangular(f) or rectangular_boundary(self,f)
        c=Compat();s=TopoDS_Shape();self.assertTrue(BRepTools.Read_s(s,os.path.join(path,'solid.brep'),BRep_Builder()))
        with open(os.path.join(path,'case.json'),encoding='utf-8') as f:d=json.load(f)
        for name in d['selection']:
            f=c.faces(s)[int(name[4:])-1];self.assertTrue(rectangular_boundary(c,f));patch_data(c,f);direction(c,f)
            u,v=cuts(c,f);self.assertGreater(len(u)*len(v),4)
