import math, unittest
from types import SimpleNamespace as NS
from freeform_tools_solid_selection import selection_nodes
from freeform_tools_solid_extrude_math import extrude_face,face_loop
from freeform_tools_solid_math import volume,edges,validate_base,MODES,reconstruction
from freeform_tools_math import transform_nodes
from freeform_tools_planarity import preserve_planarity
from test_solid import P,L,HAS
import test_solid

class SelectionTests(unittest.TestCase):
    def setUp(self):
        # Simulate CAD vertex ordering different from stable editor ordering.
        self.v=[NS(ShapeType='Vertex',Point=p) for p in P]
        self.items={'Vertex1':self.v[6],'Vertex2':self.v[7],
                    'Edge1':NS(ShapeType='Edge',Vertexes=[self.v[6],self.v[5]]),
                    'Edge2':NS(ShapeType='Edge',Vertexes=[self.v[6],self.v[7]]),
                    'Face1':NS(ShapeType='Face',Vertexes=[self.v[i] for i in (6,4,7,5)]),
                    'Face2':NS(ShapeType='Face',Vertexes=[self.v[i] for i in (2,1,6,5)])}
        self.shape=NS(getElement=self.items.__getitem__)
    def get(self,*names): return selection_nodes(self.shape,names,P,lambda pts,p:pts.index(p),lambda p:p)
    def test_vertex(self): self.assertEqual(self.get('Vertex1')[0],(6,))
    def test_edge(self): self.assertEqual(self.get('Edge1')[0],(5,6))
    def test_face(self): self.assertEqual(self.get('Face1')[0],(4,5,6,7))
    def test_shared_edges(self): self.assertEqual(self.get('Edge1','Edge2')[0],(5,6,7))
    def test_mixed(self): self.assertEqual(self.get('Face1','Face2','Vertex1','Edge1')[0],(1,2,4,5,6,7))
    def test_duplicate(self): self.assertEqual(len(self.get('Face1','Face1')[1]),1)
    def test_bad(self):
        for names in [(),('Solid1',),('Face0',),('Edge-1',),('Vertex',)]:
            with self.subTest(names=names), self.assertRaises(ValueError): self.get(*names)
    def test_type_mismatch(self):
        self.items['Edge3']=self.v[0]
        with self.assertRaises(ValueError): self.get('Edge3')
    def test_edge_transform(self):
        q=transform_nodes(P,self.get('Edge1')[0],delta=(0,0,10)); self.assertEqual(q[6],(20,20,30)); self.assertEqual(q[5],(20,0,30)); self.assertEqual(len(reconstruction(q,L,MODES[1])),6)
    def test_face_scale(self):
        q=transform_nodes(P,self.get('Face1')[0],factors=(.5,.5,.5)); self.assertAlmostEqual(volume(q,L),4666.6666666667)
    def test_face_planarity(self):
        q=preserve_planarity(P,L,self.get('Face1')[0],(0,0,10)); self.assertEqual(q[:4],P[:4]); self.assertAlmostEqual(volume(q,L),12000)

class ExtrudeTests(unittest.TestCase):
    def test_ring(self):
        p,f,n=extrude_face(P,L,(4,5,6,7),10); self.assertEqual(p[:8],P); self.assertEqual(n,(8,9,10,11)); self.assertEqual(len(f),10); self.assertEqual(len({tuple(sorted(e)) for loop in f for e in edges(loop)}),20); self.assertAlmostEqual(volume(p,f),12000)
    def test_taper(self):
        p,f,n=extrude_face(P,L,(4,5,6,7),10,.5); self.assertAlmostEqual(volume(p,f),8000+4000*1.75/3); self.assertEqual(p[8],(5,5,30))
    def test_bottom(self):
        p,f,n=extrude_face(P,L,(0,1,2,3),5); self.assertTrue(all(p[i][2]==-5 for i in n)); self.assertAlmostEqual(volume(p,f),10000)
    def test_side(self):
        p,f,n=extrude_face(P,L,(1,2,5,6),5); self.assertTrue(all(p[i][0]==25 for i in n)); self.assertAlmostEqual(volume(p,f),10000)
    def test_invalid_face(self):
        with self.assertRaises(ValueError): extrude_face(P,L,(4,5,6),10)
    def test_invalid_parameters(self):
        for d,s in [(0,1),(-1,1),(math.nan,1),(5,0),(5,math.inf)]:
            with self.subTest(d=d,s=s), self.assertRaises(ValueError): extrude_face(P,L,(4,5,6,7),d,s)
    def test_curved_rejected(self):
        q=transform_nodes(P,[6],delta=(0,0,10))
        with self.assertRaises(ValueError): extrude_face(q,L,(0,1,2,3),10)
    def test_repeat(self):
        p,f,n=extrude_face(P,L,(4,5,6,7),10); p,f,n=extrude_face(p,f,n,5,.5); self.assertEqual(len(p),16); self.assertEqual(len(f),14); self.assertAlmostEqual(volume(p,f),12000+2000*1.75/3)
    def test_pentagonal(self):
        p=[(10*math.cos(i*math.tau/5),10*math.sin(i*math.tau/5),z) for z in (0,20) for i in range(5)]
        f=validate_base(p,[(0,1,2,3,4),(5,6,7,8,9)]+[(i,(i+1)%5,(i+1)%5+5,i+5) for i in range(5)])
        q,g,n=extrude_face(p,f,range(5,10),10); self.assertEqual(len(q),15); self.assertEqual(len(g),12); self.assertAlmostEqual(volume(q,g),volume(p,f)*1.5)

@unittest.skipUnless(HAS,'OCP not installed')
class ExtrudeKernelTests(unittest.TestCase):
    def check_shape(self,ids,dist,scale=1.):
        p,f,n=extrude_face(P,L,ids,dist,scale); v,count=test_solid.KernelTests().run_shape(p,f); self.assertAlmostEqual(v,volume(p,f)); self.assertEqual(count,10)
        return p,f,n
    def test_straight(self): self.check_shape((4,5,6,7),10)
    def test_taper(self): self.check_shape((4,5,6,7),10,.5)
    def test_outward_flare(self): self.check_shape((4,5,6,7),10,1.5)
    def test_bottom(self): self.check_shape((0,1,2,3),10)
    def test_side(self): self.check_shape((1,2,5,6),10)
    def test_reedit(self):
        p,f,n=self.check_shape((4,5,6,7),10,.5); q=transform_nodes(p,n,delta=(0,0,5)); test_solid.KernelTests().run_shape(q,f)
    def test_repeat(self):
        p,f,n=self.check_shape((4,5,6,7),10); p,f,n=extrude_face(p,f,n,5,.5); self.assertEqual(test_solid.KernelTests().run_shape(p,f)[1],14)
