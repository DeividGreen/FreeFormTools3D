"""Pure control-net checks plus optional OCP validation of real BRep output."""
import unittest
import numpy as np
from freeform_tools_uv_smooth import control_grids,smooth_model,key,prepare_smooth_model,step,limit
from freeform_tools_general_edit_core import Model,nearest
from freeform_tools_smooth_field import continuity
from freeform_tools_uv_core import partition
from freeform_tools_conform import conform
from test_general_edit import Adapter,HAS
if HAS:
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox,BRepPrimAPI_MakeCylinder

class Math(unittest.TestCase):
    def test_limit_shared_edge(self):
        p=np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1]],float)
        f=[(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        g=control_grids(p,f,set(),3)
        np.testing.assert_allclose(g[0][:,0],g[2][:,0])
        self.assertTrue(np.all(g[0][0,0]>0))
        h=control_grids(p,f,{(0,1)},3)
        np.testing.assert_allclose(h[0][:,0],np.column_stack([np.linspace(0,1,9),np.zeros((9,2))]))

    def test_vectorized_refinement_matches_reference(self):
        p=np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1]],float)
        f=np.array([(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
        for fixed in (set(),{(0,1),(1,5)}):
            pp=p.copy();ff=f.copy();g=[np.array([[a,d],[b,c]]) for a,b,c,d in f];fix=fixed.copy()
            for _ in range(3):pp,ff,g,fix=step(pp,ff,g,fix)
            pp=limit(pp,ff,fix)
            np.testing.assert_allclose(control_grids(p,f,fixed,3),[pp[x] for x in g],atol=1e-12)

@unittest.skipUnless(HAS,'OCP unavailable')
class Kernel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=Adapter();s=BRepPrimAPI_MakeBox(10,10,10).Shape();cls.box=partition(cls.c,s,range(6),2,2)[0]
    def model(self):return Model(self.c,conform(self.c,self.box))
    def test_box_full(self):
        m=self.model();r,i=smooth_model(m,1,False);self.assertFalse(self.c.bop_error(r));self.assertEqual(len(self.c.faces(r)),24);self.assertLess(i['rounded_angle'],.2);self.assertLessEqual(i['error'],m.tol);self.assertLess(self.c.volume(r),900)
    def test_box_protected(self):
        m=self.model();r,i=smooth_model(m,.5,True);self.assertIs(r,m.source);self.assertEqual(i['protected'],24);self.assertAlmostEqual(self.c.volume(r),1000,places=5)
    def test_manual(self):
        m=self.model();fixed=[key(*e) for e in m.ends if np.max(abs(m.points[list(e),:2]))<1e-8];self.assertEqual(len(fixed),2)
        r,i=smooth_model(m,.5,False,manual=fixed);self.assertFalse(self.c.bop_error(r));self.assertEqual(i['protected'],2);self.assertLess(i['error'],m.tol)
        for k in fixed:
            self.assertTrue(all(any(np.linalg.norm(p-n)<1e-6 for n in self.c.nodes(r)) for p in m.points[list(k)]))
        # Original sharp line must remain sharp; locate new edges by unchanged endpoints.
        for k in fixed:
            es=[e for e in self.c.edges(r) if all(min(np.linalg.norm(m.points[list(k)]-p,axis=1))<1e-6 for p in self.c.edge_samples(e,np.array([0.,1.])))]
            self.assertEqual(len(es),1);self.assertLess(np.max(np.abs(self.c.edge_samples(es[0],np.linspace(0,1,17))[:,:2])),1e-6)
    def test_cylinder_relax_reedit(self):
        s=BRepPrimAPI_MakeCylinder(10,30).Shape();s=partition(self.c,s,[i for i,f in enumerate(self.c.faces(s)) if not self.c.planar(f)],4,2)[0];m=Model(self.c,conform(self.c,s));r,i=smooth_model(m,.25,True);self.assertFalse(self.c.bop_error(r));self.assertEqual(i['method'],'relax');self.assertEqual(i['protected'],8);self.assertLess(i['max_angle'],2.);self.assertGreater(i['movement'],0.)
        m2=Model(self.c,r);p=m2.points.copy();j=np.argmin(abs(p[:,2]-15));p[j,0]+=.1;out,_=m2.build(p,smooth=True);self.assertFalse(self.c.bop_error(out))
    def test_cylinder_duplicate_endpoints(self):
        s=BRepPrimAPI_MakeCylinder(2,10).Shape();ids=[i for i,f in enumerate(self.c.faces(s)) if not self.c.planar(f)]
        m0=Model(self.c,conform(self.c,partition(self.c,s,ids,2,2)[0]));self.assertLess(len(set(key(*e) for e in m0.ends)),len(m0.ends))
        m,info=prepare_smooth_model(self.c,s,ids,2,2);self.assertEqual(info['actual_uv'],(4,2));self.assertEqual(len(set(key(*e) for e in m.ends)),len(m.ends))
        r,i=smooth_model(m,.25,False);self.assertFalse(self.c.bop_error(r));self.assertLess(i['error'],m.tol)
    def test_multiple_manual_high_intensity(self):
        m=self.model()
        for perpendicular in (False,True):
            def selected(p):return np.max(abs(p[:,0]))<1e-8 and (np.max(abs(p[:,1]))<1e-8 or np.max(abs(p[:,2] if perpendicular else p[:,1]-10))<1e-8)
            fixed={key(*e) for e in m.ends if selected(m.points[list(e)])};self.assertEqual(len(fixed),4)
            r,i=smooth_model(m,1,False,manual=fixed);self.assertFalse(self.c.bop_error(r));self.assertEqual(i['protected'],4);self.assertLess(i['error'],m.tol)
            for k in fixed:
                es=[e for e in self.c.edges(r) if all(min(np.linalg.norm(m.points[list(k)]-p,axis=1))<1e-6 for p in self.c.edge_samples(e,np.array([0.,1.])))]
                self.assertEqual(len(es),1);q=self.c.edge_samples(es[0],np.linspace(0,1,17));a,b=m.points[list(k)];t=(q-a)@(b-a)/np.dot(b-a,b-a);self.assertLess(np.linalg.norm(q-a-t[:,None]*(b-a),axis=1).max(),1e-6)
    def test_orthogonal_l(self):
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon,BRepBuilderAPI_MakeFace
        from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism
        from OCP.gp import gp_Pnt,gp_Vec
        w=BRepBuilderAPI_MakePolygon()
        for x,y in [(0,0),(6,0),(6,1.3),(1.3,1.3),(1.3,6),(0,6)]:w.Add(gp_Pnt(x,y,0))
        w.Close();s=BRepPrimAPI_MakePrism(BRepBuilderAPI_MakeFace(w.Wire()).Face(),gp_Vec(0,0,4.5)).Shape()
        m,info=prepare_smooth_model(self.c,s,range(8),2,2,orthogonal=True)
        self.assertEqual(info['orthogonal_base'],14);self.assertEqual(len(m.faces),56)
        self.assertTrue(all(spec[0]=='quad' for spec in m.specs))
        r,i=smooth_model(m,.25,False,tangent_blend=True)
        self.assertLessEqual(i['error'],m.tol);self.assertLess(i['max_angle'],2.)
        self.assertEqual(len(self.c.faces(r)),56)
        print('L 2x2:',i,flush=True)
        m3,info3=prepare_smooth_model(self.c,s,range(8),3,3,orthogonal=True)
        self.assertEqual(len(m3.faces),126);self.assertTrue(all(spec[0]=='quad' for spec in m3.specs))
        self.assertFalse(self.c.bop_error(m3.source))
    def test_zero(self):
        m=self.model();r,i=smooth_model(m,0);self.assertIs(r,m.source)
    def test_invalid(self):
        with self.assertRaises(ValueError):smooth_model(self.model(),1.1)
