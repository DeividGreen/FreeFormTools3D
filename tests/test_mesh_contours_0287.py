import ast, unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
import numpy as np
from freeform_tools_mesh_elements import Elements
from freeform_tools_mesh_contours import ContourIndex,combine_selection,nearest_candidate
from freeform_tools_mesh_edit_core import transform
from freeform_tools_mesh_selection import MirrorIndex
from freeform_tools_mesh_ffd import validate


def tube(n=48,levels=(0.,4.,8.),square=False):
    # Profile loop: outer wall upward, cap inward, inner wall downward, cap outward.
    profile=[(5,z) for z in levels]+[(3,z) for z in reversed(levels)]
    a=np.arange(n)*2*np.pi/n;points=np.array([(r*np.cos(t),r*np.sin(t),z) for r,z in profile for t in a]);faces=[]
    for i in range(len(profile)):
        k=(i+1)%len(profile)
        for j in range(n):
            l=(j+1)%n;u,v,w,x=i*n+j,i*n+l,k*n+j,k*n+l;faces.extend([(u,v,w),(v,x,w)])
    return points,np.array(faces,np.int64)

class Contours(unittest.TestCase):
    def setUp(self):self.n=48;self.p,self.f=tube(self.n);self.e=Elements(self.f,len(self.p));self.c=ContourIndex(self.p,self.e)
    def seed(self,row):return self.e.lookup(1)[(row*self.n,row*self.n+1)]
    def ring(self,row):return set(self.e.lookup(1)[tuple(sorted((row*self.n+j,row*self.n+(j+1)%self.n)))] for j in range(self.n))
    def test_feature_rims(self):
        mask=self.c.feature_mask(25);self.assertEqual(mask.sum(),4*self.n)
        for row in (0,2,3,5):
            c=self.c.trace(self.seed(row),mask);self.assertTrue(c.closed);self.assertFalse(c.junction);self.assertEqual(set(c.edges),self.ring(row))
    def test_two_rims_one_mouth(self):
        mask=self.c.feature_mask(25);a=self.c.trace(self.seed(2),mask).edges;b=self.c.trace(self.seed(3),mask).edges
        s=combine_selection(a,b);self.assertEqual(len(s),96);self.assertEqual(len(self.e.vertices(1,s)),96);self.assertEqual(combine_selection(s,a,True),set(b));self.assertEqual(combine_selection(s,b),s)
    def test_through_hole_both_ends_scale(self):
        mask=self.c.feature_mask(25);ids=self.e.vertices(1,combine_selection(self.c.trace(self.seed(3),mask).edges,self.c.trace(self.seed(5),mask).edges));q=transform(self.p,ids,factors=(1.1,1.1,1))
        np.testing.assert_allclose(np.linalg.norm(q[ids,:2],axis=1),3.3);np.testing.assert_array_equal(q[:3*self.n],self.p[:3*self.n]);np.testing.assert_array_equal(q[:,2],self.p[:,2]);self.assertGreater(validate(q,self.f),0)
    def test_plane_middle(self):
        seed=self.seed(1);m=self.c.plane_mask(seed,2,1e-5);r=self.c.trace(seed,m);self.assertTrue(r.closed);self.assertEqual(set(r.edges),self.ring(1));self.assertEqual(m.sum(),2*self.n)
    def test_plane_cap_excludes_diagonals(self):
        seed=self.seed(2);m=self.c.plane_mask(seed,2,1e-5);r=self.c.trace(seed,m);self.assertTrue(r.closed);self.assertEqual(set(r.edges),self.ring(2));self.assertEqual(m.sum(),2*self.n)
    def test_planar_disk_internal_diagonals(self):
        # Cap with spokes: a closed cylinder with a center vertex on each cap.
        n=32;a=np.arange(n)*2*np.pi/n;p=np.array([(np.cos(t),np.sin(t),z) for z in (0,1) for t in a]+[(0,0,0),(0,0,1)])
        f=[]
        for i in range(n):
            j=(i+1)%n;f.extend([(i,j,n+i),(j,n+j,n+i),(2*n,j,i),(2*n+1,n+i,n+j)])
        e=Elements(np.array(f),len(p));c=ContourIndex(p,e);seed=e.lookup(1)[(n,n+1)];m=c.plane_mask(seed,2,1e-6);r=c.trace(seed,m);self.assertEqual(m.sum(),n);self.assertTrue(r.closed)
    def test_rotation_feature_invariant(self):
        R=np.array([[0,0,1],[0,1,0],[-1,0,0]]);p=self.p@R.T+[12,4,-3];c=ContourIndex(p,self.e);self.assertEqual(set(c.trace(self.seed(2),c.feature_mask(25)).edges),self.ring(2));r=c.trace(self.seed(2),c.plane_mask(self.seed(2),0,1e-5));self.assertEqual(set(r.edges),self.ring(2))
    def test_branch_stops(self):
        # Three feature segments meet at one vertex; trace cannot jump branches.
        a=self.e.lookup(1)[(0,1)];b=self.e.lookup(1)[(0,self.n-1)];c=self.e.lookup(1)[(0,self.n)];mask=np.zeros(len(self.e.edges),bool);mask[[a,b,c]]=True;r=self.c.trace(a,mask);self.assertEqual(r.edges,(a,));self.assertTrue(r.junction);self.assertFalse(r.closed)
    def test_square_bore_planar_junction(self):
        p,f=tube(4);e=Elements(f,len(p));c=ContourIndex(p,e);seed=e.lookup(1)[(12,13)]
        self.assertTrue(c.trace(seed,c.feature_mask(25)).junction)
        r=c.trace(seed,c.plane_mask(seed,2,1e-5));self.assertTrue(r.closed);self.assertEqual(len(r.edges),4)
    def test_elliptical_feature(self):
        p=self.p.copy();p[:,0]*=1.5;c=ContourIndex(p,self.e);r=c.trace(self.seed(2),c.feature_mask(25));self.assertTrue(r.closed);self.assertEqual(set(r.edges),self.ring(2))
    def test_mirror_opposite_bore_end(self):
        mirror=MirrorIndex(self.p,2,4,1e-5);r=self.c.trace(self.seed(3),self.c.feature_mask(25));ids,miss=self.e.reflected(1,r.edges,mirror);self.assertEqual(miss,0);self.assertEqual(ids,self.ring(3)|self.ring(5))
    def test_nonfeature_seed(self):self.assertFalse(self.c.trace(self.seed(1),self.c.feature_mask(25)).edges)
    def test_candidates_and_distance(self):
        seed=self.seed(2);inner=self.seed(3);mid=self.seed(1);self.assertEqual(self.c.candidates([seed,mid],0,25,.001),[seed]);self.assertEqual(self.c.candidates([seed,mid],3,25,.001),[seed,mid]);self.assertEqual(nearest_candidate([[[0,0],[10,0]],[[0,10],[10,10]]],[5,9],[seed,inner]),inner);self.assertIsNone(nearest_candidate([[[0,0],[10,0]]],[30,30],[seed]));self.assertIsNone(nearest_candidate([],[],[]))
    def test_open_chain(self):
        ids=list(self.ring(2));mask=np.zeros(len(self.e.edges),bool);mask[ids]=True;mask[ids[0]]=False;r=self.c.trace(ids[1],mask);self.assertEqual(len(r.edges),47);self.assertFalse(r.closed);self.assertFalse(r.junction)

# Exercise actual panel selection and picking dispatch with lightweight doubles.
base=Path(__file__).resolve().parents[1];t=ast.parse((base/'freeform_tools_mesh_edit.py').read_text());c=next(n for n in t.body if isinstance(n,ast.ClassDef) and n.name=='MeshEditPanel');c.body=[n for n in c.body if isinstance(n,ast.FunctionDef) and n.name in {'area_active','select_contour','selection_mode_changed'}];env=dict(ContourIndex=ContourIndex,nearest_candidate=nearest_candidate,combine_selection=combine_selection,tr=str,vec=lambda v:v);exec(compile(ast.Module(body=[c],type_ignores=[]),'panel','exec'),env)
class Panel(unittest.TestCase):
    def test_multi_select_and_remove(self):
        p=env['MeshEditPanel']();p.points,f=tube();p.elements=Elements(f,len(p.points));p.contour_cache=None;p.contour_mode=SimpleNamespace(currentIndex=lambda:0);p.contour_angle=SimpleNamespace(value=lambda:25);p.contour_tol=SimpleNamespace(value=lambda:.01);p.element_mode=SimpleNamespace(currentIndex=lambda:1);p.element_ids=[];p.choose_side=Mock();p.expand=lambda ids:set(ids);p.select=lambda ids:setattr(p,'element_ids',sorted(ids));p.selection_feedback=Mock();p.view=SimpleNamespace(getPointOnScreen=lambda q:(q[0],q[2]));n=48
        for row in (0,2,0):
            seed=p.elements.lookup(1)[(row*n,row*n+1)];fi=np.argwhere(p.elements.face_edges==seed)[0,0];p.pick_facet=lambda click:(fi,0);center=p.points[p.elements.edges[seed]].mean(axis=0);p.select_contour((center[0],center[2]),row==0 and len(p.element_ids)>0)
        self.assertEqual(len(p.element_ids),n)
    def test_contour_not_area_gesture(self):
        p=env['MeshEditPanel']()
        for i,result in enumerate([False,True,True,False]):p.selection_mode=SimpleNamespace(currentIndex=lambda:i);self.assertEqual(p.area_active(),result)

if __name__=='__main__':unittest.main()
