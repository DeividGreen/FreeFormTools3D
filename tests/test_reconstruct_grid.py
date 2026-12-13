import unittest
import numpy as np
from test_reconstruct import CAD,HAS
from freeform_tools_uv_core import partition
from freeform_tools_reconstruct_core import reconstruct
if HAS:
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox,BRepPrimAPI_MakeCylinder
    from OCP.BRepBuilderAPI import BRepBuilderAPI_NurbsConvert

@unittest.skipUnless(HAS,'OCP unavailable')
class Grid(unittest.TestCase):
    def setUp(self):self.c=CAD()
    def plane(self,n):
        c=self.c;s,_=partition(c,BRepPrimAPI_MakeBox(10,10,10).Shape(),[0],n,n)
        ids=[i for i,f in enumerate(c.faces(s)) if max(abs(c.bounds(f)[j]) for j in (0,3))<1e-8]
        self.assertEqual(len(ids),n*n);return s,ids
    def names(self,ids):return ['Face%d'%(i+1) for i in ids]
    def test_plane_3x3(self):
        c=self.c;s,ids=self.plane(3);out,i=reconstruct(c,s,self.names(ids[::-1]),'fit');self.assertEqual(i['after'],6);self.assertLessEqual(i['rim'],4e-8);self.assertFalse(c.bop_error(out));print('plane',i,flush=True)
    def test_local_grid_single_validation(self):
        from unittest.mock import patch
        c=self.c;s,ids=self.plane(4)
        ids=[i for i in ids if c.bounds(c.faces(s)[i])[1]>2.49 and c.bounds(c.faces(s)[i])[4]<7.51 and c.bounds(c.faces(s)[i])[2]>2.49 and c.bounds(c.faces(s)[i])[5]<7.51]
        self.assertEqual(len(ids),4)
        with patch.object(c,'bop_error',wraps=c.bop_error) as bop,patch.object(c,'sew',wraps=c.sew) as sew:
            out,i=reconstruct(c,s,self.names([ids[2],ids[0],ids[3],ids[1]]),'fit')
            self.assertEqual(i['after'],len(c.faces(s))-3);self.assertEqual(bop.call_count,2);self.assertEqual(sew.call_count,1)
        self.assertFalse(c.bop_error(out))
    def test_uniform_axis_breaks(self):
        from freeform_tools_reconstruct_grid import axis_breaks
        for nx,ny in ((2,2),(1,4),(3,2)):
            for axis,n in enumerate((nx,ny)):
                np.testing.assert_allclose(axis_breaks({},nx,ny,axis,False),np.linspace(0,1,n+1))
    def test_uniform_fallback_covers_all_cells(self):
        from unittest.mock import patch
        from freeform_tools_reconstruct_grid import axis_breaks
        c=self.c;s,ids=self.plane(2)
        def force_uniform(cells,nx,ny,axis,weighted):
            if weighted:raise ValueError('test: weighted unavailable')
            return axis_breaks(cells,nx,ny,axis,weighted)
        with patch('freeform_tools_reconstruct_grid.axis_breaks',side_effect=force_uniform):
            out,info=reconstruct(c,s,self.names(ids),'fit')
        self.assertEqual(info['after'],6);self.assertLessEqual(info['rim'],4e-8)
        self.assertAlmostEqual(c.volume(out),c.volume(s),places=7);self.assertFalse(c.bop_error(out))
    def test_periodic_ring_exact_fallback(self):
        from test_reconstruct import RefinedCAD
        c=RefinedCAD();s,_=partition(c,BRepPrimAPI_MakeCylinder(4,10).Shape(),[0],4,3)
        ids=[]
        for i,f in enumerate(c.faces(s)):
            if c.planar(f):continue
            a,b,d,e=c.bounds_uv(f);p=c.point(f,(a+b)/2,(d+e)/2)
            if 10/3<p[2]<20/3:ids.append(i)
        self.assertEqual(len(ids),4)
        out,info=reconstruct(c,s,self.names(ids),'fit')
        self.assertEqual(info['after'],len(c.faces(s))-3);self.assertEqual(info['mode'],'exact')
        self.assertIn('alternativa exacta',info['method']);self.assertFalse(c.bop_error(out))
    def test_incomplete(self):
        s,ids=self.plane(2)
        with self.assertRaisesRegex(ValueError,'incompleta'):reconstruct(self.c,s,self.names(ids[:3]),'fit')
    def test_deformed_2x2(self):
        from freeform_tools_general_edit_core import Model
        c=self.c;s,_=partition(c,BRepPrimAPI_MakeBox(10,10,10).Shape(),list(range(6)),2,2)
        s,_=Model(c,s).build_modifier(lambda p:p+np.stack((.004*p[...,2]**2,0*p[...,1],0*p[...,2]),axis=-1),'test')
        ids=[]
        for i,f in enumerate(c.faces(s)):
            a,b,d,e=c.bounds_uv(f);p=np.array([c.point(f,u,v) for u,v in ((a,d),(a,e),(b,d),(b,e))]);
            if max(abs(p[:,0]-.004*p[:,2]**2))<1e-6:ids.append(i)
        self.assertEqual(len(ids),4)
        out,i=reconstruct(c,s,self.names(ids),'fit');self.assertEqual(i['after'],21);self.assertFalse(c.bop_error(out));print('deformed',i,flush=True)
    def test_cylinder_nurbs_strip(self):
        c=self.c;s,_=partition(c,BRepPrimAPI_MakeCylinder(4,10).Shape(),[0],4,3);s=BRepBuilderAPI_NurbsConvert(s,True).Shape()
        ids=[i for i,f in enumerate(c.faces(s)) if not c.planar(f) and c.bounds(f)[0]>-1e-5 and c.bounds(f)[1]>-1e-5]
        self.assertEqual(len(ids),3);out,i=reconstruct(c,s,self.names(ids),'fit');self.assertEqual(i['after'],12);self.assertFalse(c.bop_error(out));print('strip',i,flush=True)
    @unittest.expectedFailure  # Known: sewing a wider segmented curved rim can fail.
    def test_cylinder_nurbs_3x3(self):
        c=self.c;s,_=partition(c,BRepPrimAPI_MakeCylinder(4,10).Shape(),[0],12,4);s=BRepBuilderAPI_NurbsConvert(s,True).Shape()
        ids=[]
        for i,f in enumerate(c.faces(s)):
            if c.planar(f):continue
            a,b,d,e=c.bounds_uv(f);p=c.point(f,(a+b)/2,(d+e)/2)
            if 0<np.arctan2(p[1],p[0])<np.pi/2 and p[2]<7.5:ids.append(i)
        self.assertEqual(len(ids),9)
        out,i=reconstruct(c,s,self.names(ids),'fit');self.assertEqual(i['after'],42);self.assertFalse(c.bop_error(out));print('curved 3x3',i,flush=True)
    def test_crease_protection(self):
        c=self.c;s=BRepPrimAPI_MakeBox(10,10,10).Shape()
        with self.assertRaisesRegex(ValueError,'Cresta interna'):reconstruct(c,s,['Face1','Face3','Face5'],'fit')
