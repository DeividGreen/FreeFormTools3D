import unittest
from freeform_tools_conform import conform
from freeform_tools_general_edit_core import Model
from test_general_edit import Adapter,HAS
if HAS:
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
    from freeform_tools_uv_core import partition

@unittest.skipUnless(HAS,'OCP unavailable')
class LongPropagation(unittest.TestCase):
    def test_local_refinement_long_chain(self):
        class Counting(Adapter):
            def __init__(self):self.rounds=0
            def sew(self,faces):self.rounds+=1;return super().sew(faces)
        c=Counting()
        base=partition(c,BRepPrimAPI_MakeBox(10,10,10).Shape(),range(6),6,6)[0]
        local=partition(c,base,[0],2,2)[0]
        c.rounds=0
        r=conform(c,local)
        self.assertGreaterEqual(c.rounds,12)
        self.assertEqual(len(c.faces(r)),266)
        self.assertFalse(c.bop_error(r))
        self.assertAlmostEqual(c.volume(r),c.volume(base),places=5)
        self.assertIs(conform(c,r),r)
        Model(c,r)
    def test_initial_limit(self):
        c=Adapter();s=BRepPrimAPI_MakeBox(10,10,10).Shape()
        with self.assertRaisesRegex(ValueError,'máximo'):conform(c,s,limit=5)
