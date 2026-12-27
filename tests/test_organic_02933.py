import unittest
from freeform_tools_brep_validation import check_bop
from freeform_tools_cage_stage import CageTransform
class Shape:
    def __init__(self,status,valid=True):self.status=status;self.valid=valid
    def check(self,bop):return 'BOP check found the following errors:\n'+self.status if bop else ([] if self.valid else ['bad'])
    def isValid(self):return self.valid
class Policy(unittest.TestCase):
    def test_classification(self):
        for status in ('Error in Edge: BOPAlgo TooSmallEdge','Error in Face: BOPAlgo GeomAbs_C0','Error in Edge: BOPAlgo_InvalidCurveOnSurface'):
            self.assertEqual(check_bop(Shape(status),True,True),[status])
        mixed='Error in Edge: BOPAlgo GeomAbs_C0\nError in Face: BOPAlgo_InvalidCurveOnSurface'
        self.assertEqual(len(check_bop(Shape(mixed),True,True)),2)
        for status in ('Error in Edge: BOPAlgo TooSmallEdge','Error in Face: BOPAlgo GeomAbs_C0'):
            with self.assertRaises(ValueError):check_bop(Shape(status),True)
        with self.assertRaises(ValueError):check_bop(Shape(mixed+'\nError in Face: BOPAlgo SelfIntersect'),True,True)
        with self.assertRaises(ValueError):check_bop(Shape(mixed,False),True,True)
    def test_stage_translation_rotation_scale(self):
        pts=[(0.,0.,0.),(2.,0.,0.),(4.,4.,4.)]
        for mode,neutral,first,second in [(0,(0,0,0),(3,0,0),(5,0,0)),(1,(0,0,0),(0,0,45),(0,0,90)),(2,(1,1,1),(2,1,1),(3,1,1))]:
            s=CageTransform(pts,[0,1],mode);s.preview(first);a=s.preview(second)
            self.assertEqual(a,CageTransform(pts,[0,1],mode).preview(second))
            self.assertEqual(a[2],pts[2]);self.assertEqual(s.preview(neutral),pts)
if __name__=='__main__':unittest.main()
