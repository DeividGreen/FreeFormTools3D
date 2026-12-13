import math,unittest
from freeform_tools_cap_core import inset_scaled,inset_offset
from test_cap_edit import HAS,CapCAD,shapes
from test_uv_general import UVAdapter,partition
if HAS:
    from OCP.BRepOffsetAPI import BRepOffsetAPI_MakeOffset
    from OCP.GeomAbs import GeomAbs_Intersection
    from OCP.BRepTools import BRepTools
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
    from OCP.TopAbs import TopAbs_WIRE
    from OCP.TopoDS import TopoDS

class OffsetCAD(CapCAD):
    def offset_wire(self,f,d):
        valid=[];outer=BRepTools.OuterWire_s(f)
        for sign in (-1,1):
            try:
                b=BRepOffsetAPI_MakeOffset(outer,GeomAbs_Intersection,False);b.Perform(sign*d)
                if not b.IsDone():continue
                ws=shapes(b.Shape(),TopAbs_WIRE)
                if len(ws)!=1:continue
                w=TopoDS.Wire_s(ws[0]);self.inset_faces(f,w)
                dist=BRepExtrema_DistShapeShape(outer,w);dist.Perform()
                if dist.Value()<d-max(1e-6,d*1e-5):continue
                valid.append(w)
            except Exception:continue
        if len(valid)!=1:raise ValueError('no unique interior')
        return valid[0]

@unittest.skipUnless(HAS,'OCP unavailable')
class Kernel(unittest.TestCase):
    def setUp(self):
        c=UVAdapter();self.c=OffsetCAD();s=BRepAlgoAPI_Cut(BRepPrimAPI_MakeCylinder(10,30).Shape(),BRepPrimAPI_MakeCylinder(6,30).Shape()).Shape()
        ids=[i for i,f in enumerate(self.c.faces(s)) if self.c.is_plane(f)]
        self.s=partition(c,s,ids,2,2)[0]
        self.i=next(i for i,f in enumerate(self.c.faces(self.s)) if self.c.is_plane(f))
    def test_sector(self):
        with self.assertRaises(ValueError):inset_scaled(self.c,self.s,self.i,.75)
        r=inset_offset(self.c,self.s,self.i,.5);self.assertEqual(len(self.c.faces(r)),len(self.c.faces(self.s))+1);self.assertAlmostEqual(self.c.volume(r),self.c.volume(self.s),delta=1e-5)
    def test_excess(self):
        with self.assertRaises(ValueError):inset_offset(self.c,self.s,self.i,2.1)
    def test_bad_margin(self):
        with self.assertRaises(ValueError):inset_offset(self.c,self.s,self.i,0)
