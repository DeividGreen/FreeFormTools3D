import unittest
import numpy as np
from test_mesh_axial_02945 import P,F
from freeform_tools_mesh_axial import mesh_frame,deform_mesh,edge_angular_travel
from freeform_tools_mesh_ffd import edge_data
from freeform_tools_local_axis_core import LocalAxisField
from freeform_tools_global_twist_core import GlobalTwistField

class LocalMeshTests(unittest.TestCase):
    def test_transition_and_peak(self):
        for peak in (False,True):
            field=LocalAxisField(*mesh_frame(P,2),90,.2,.8,peak)
            q,f,i=deform_mesh(P,F,field)
            np.testing.assert_allclose(q[:len(P)],field(P),atol=1e-10)
            np.testing.assert_allclose(q[:4],P[:4],atol=1e-10)
            if peak:
                np.testing.assert_allclose(q[4:8],P[4:8],atol=1e-10)
                self.assertGreater(np.max(np.abs(q[8:,0]-5)),5.)
            else:
                rigid=GlobalTwistField(*mesh_frame(P,2),90)
                np.testing.assert_allclose(q[4:8],rigid(P)[4:8],atol=1e-10)
            self.assertLessEqual(i['error'],i['tolerance'])
            self.assertLessEqual(i['angular_step'],15.)
            self.assertLess(abs(i['volume_error_percent']),1.)
            self.assertEqual(len(q)-len(edge_data(f)[1])+len(f),2)
    def test_narrow_peak_not_aliased(self):
        # Both endpoints lie outside, and ordinary samples miss the peak.
        # Angle is below angular guard, so exact interval samples must detect it.
        p=P.copy();f=F.copy()
        field=LocalAxisField(*mesh_frame(p,2),10,.303,.317,True)
        np.testing.assert_allclose(field(p),p,atol=1e-10)
        e=np.array([[0,4]])
        self.assertAlmostEqual(edge_angular_travel(p,e,field)[0],20.)
        # Smaller angle: entirely below 15-degree guard, still detected.
        field=LocalAxisField(*mesh_frame(p,2),5,.303,.317,True)
        self.assertAlmostEqual(edge_angular_travel(p,e,field)[0],10.)
        q,g,i=deform_mesh(p,f,field)
        self.assertGreater(len(g),len(f))
        self.assertLessEqual(i['error'],i['tolerance'])
        self.assertEqual(len(q)-len(edge_data(g)[1])+len(g),2)
        np.testing.assert_array_equal(p,P);np.testing.assert_array_equal(f,F)
    def test_reversed_and_translated(self):
        p=P+np.array((27,-4,45))
        f=LocalAxisField(*mesh_frame(p,0,True),-40,.25,.75,False)
        q,g,i=deform_mesh(p,F,f)
        fixed=p[:,0]==p[:,0].max()
        np.testing.assert_allclose(q[:len(p)][fixed],p[fixed],atol=1e-10)
        np.testing.assert_allclose(q[:len(p),0],p[:,0],atol=1e-10)
    def test_zero_and_invalid(self):
        q,f,i=deform_mesh(P,F,LocalAxisField(*mesh_frame(P,2),0,.1,.9,True))
        np.testing.assert_array_equal(q,P);np.testing.assert_array_equal(f,F)
        with self.assertRaises(ValueError):LocalAxisField(*mesh_frame(P,2),90,.8,.2,False)
        with self.assertRaises(ValueError):deform_mesh(P,F[:-1],LocalAxisField(*mesh_frame(P,2),30,.2,.8))
if __name__=='__main__':unittest.main()
