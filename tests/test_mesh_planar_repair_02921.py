import unittest
import numpy as np
from freeform_tools_mesh_inspect import inspect
from freeform_tools_mesh_planar_repair import planar_candidates,_triangulate
from freeform_tools_mesh_exact import audit_facets
from freeform_tools_mesh_repair import face_delta


def defect_cube(scale=1.,rot=False):
    p=np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1],[1.0001,.5,1.]])*scale
    f=np.array([[0,2,1],[0,3,2],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7],[4,5,8],[5,6,8],[6,7,8],[7,4,8]])
    if rot:
        a=.37;b=.81
        R=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])@np.array([[np.cos(b),0,np.sin(b)],[0,1,0],[-np.sin(b),0,np.cos(b)]])
        p=p@R.T+np.array([.7,-.3,1.9])*scale
    return p,f

class PlanarRepairTests(unittest.TestCase):
    def test_overlap_general_orientations(self):
        for scale,rot in [(1.,False),(10.,True),(.1,True)]:
            with self.subTest(scale=scale,rot=rot):
                p,f=defect_cube(scale,rot);r=inspect(p,f)
                hits=audit_facets(p,f,np.arange(len(f)),max_hits=32)
                self.assertEqual(hits['status'],'intersection')
                r.defects['intersections']=('face',np.unique(np.asarray(hits['intersections']).ravel()))
                messages=[];cand=next(planar_candidates(r,messages.append,use_shapely=False),None)
                self.assertIsNotNone(cand,messages);q,g,c=cand
                self.assertTrue(inspect(q,g).clean_topology)
                self.assertEqual(audit_facets(q,g,np.arange(len(g)))['status'],'clear')
                self.assertEqual(c['planar_faces_removed'],4);self.assertEqual(c['planar_faces_added'],2)
                self.assertEqual(len(face_delta(p,f,q,g)[0]),4)
                self.assertTrue(np.allclose(p[-1],defect_cube(scale,rot)[0][-1]))
    def test_clean_mesh_no_attempt(self):
        p,f=defect_cube();f=np.vstack((f[:10],[[4,5,6],[4,6,7]]));r=inspect(p[:8],f)
        self.assertEqual(list(planar_candidates(r,lambda _:None)),[])
    def test_disconnected_open_planes_rejected(self):
        p,f=defect_cube();f=np.vstack((f[2:10],[[4,5,6],[4,6,7]]));f=np.delete(f,8,axis=0);p=p[:8];r=inspect(p,f)
        self.assertEqual(list(planar_candidates(r,lambda _:None,use_shapely=False)),[])
    def test_boundary_vertices_retained(self):
        uv=np.array([[0,0],[.5,0],[1,0],[1,1],[.5,.4],[0,1.]])
        g,_=_triangulate(uv,[np.arange(len(uv))],False)
        edges=np.sort(np.concatenate([g[:,[0,1]],g[:,[1,2]],g[:,[2,0]]]),axis=1);e,c=np.unique(edges,axis=0,return_counts=True)
        self.assertEqual(set(map(tuple,e[c==1])),set(map(tuple,np.sort(np.c_[np.arange(len(uv)),np.roll(np.arange(len(uv)),-1)],axis=1))))

if __name__=='__main__':unittest.main()
