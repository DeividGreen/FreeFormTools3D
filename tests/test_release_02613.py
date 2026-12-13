import ast,sys,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
import numpy as np
from freeform_tools_geometry_kind import coplanar,surface_planar,is_open_surface
from freeform_tools_session import DocumentObserver
from freeform_tools_general_edit_core import Model
from test_general_edit import Adapter,HAS

ROOT=Path(__file__).resolve().parents[1]
class Geometry(unittest.TestCase):
    def test_spline_plane_poles(self):
        pts=[[NS(x=x,y=y,z=2*x+3*y) for y in range(3)] for x in range(3)]
        S=type('BSplineSurface',(),{'getPoles':lambda self:pts,'copy':lambda self:self,'segment':lambda self,*args:None})
        f=NS(Surface=S(),ParameterRange=(0,1,0,1))
        self.assertTrue(surface_planar(f));pts[1][1].z+=.01;self.assertFalse(surface_planar(f))
    def test_open_compound_without_loose_geometry(self):
        e=Mock();e.isSame.return_value=True;v=Mock();v.isSame.return_value=True;f=Mock();f.isSame.return_value=True;f.ShapeType='Face';f.Solids=[];f.Faces=[f];f.Edges=[e];f.Vertexes=[v]
        q=NS(ShapeType='Compound',Solids=[],Shells=[],Faces=[f],Edges=[e],Vertexes=[v]);self.assertTrue(is_open_surface(q));q.Edges.append(Mock());self.assertFalse(is_open_surface(q))
    def test_routing_actual_geometry(self):
        tree=ast.parse((ROOT/'freeform_tools_solid.py').read_text());node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='choose_solid_panel')
        general=Mock();solid=Mock();selected=Mock(return_value=('source',));env=dict(SolidPanel=solid,selected=selected)
        exec(compile(ast.Module(body=[node],type_ignores=[]),'solid','exec'),env)
        with patch.dict(sys.modules,{'freeform_tools_general_edit':NS(GeneralPanel=general),'freeform_tools_geometry_kind':NS(is_open_surface=lambda s:s.ShapeType=='Face',planar_polygonal=lambda s:s.ShapeType=='Solid')}):
            o=NS(FFT3DUVEditable=True,Shape=NS(ShapeType='Solid'));sels=[NS(Object=o,SubElementNames=['Vertex1'])]
            self.assertIs(env['choose_solid_panel'](sels,0,lambda _:True),solid.return_value)
            selected.side_effect=ValueError('concave');self.assertIs(env['choose_solid_panel'](sels,0,lambda _:True),general.return_value)
            o.Shape.ShapeType='Face';self.assertIs(env['choose_solid_panel'](sels,0,lambda _:False),general.return_value)
    def test_observer_releases_only_owner_even_if_cleanup_fails(self):
        doc=object();p=Mock();p.doc=doc;common=NS(SESSION=p,report=Mock());gui=Mock();gui.Control.activeDialog.return_value=True
        ob=DocumentObserver(common,gui);ob.slotDeletedDocument(object());p.cleanup.assert_not_called();self.assertIs(common.SESSION,p)
        p.cleanup.side_effect=RuntimeError('view destroyed');ob.slotDeletedDocument(doc);self.assertIsNone(common.SESSION);gui.Control.closeDialog.assert_called_once();gui.updateCommands.assert_called_once()
    def test_toolbar_complete_and_unique(self):
        tree=ast.parse((ROOT/'freeform_tools_workbench.py').read_text());commands=next(ast.literal_eval(n.value) for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='commands' for t in n.targets));toolbar=next(ast.literal_eval(n.args[1]) for n in ast.walk(tree) if isinstance(n,ast.Call) and getattr(n.func,'attr','')=='appendToolbar')
        gtree=ast.parse((ROOT/'freeform_tools_toolbar.py').read_text());groups=next(ast.literal_eval(n.value) for n in gtree.body if isinstance(n,ast.Assign) and any(getattr(t,'id','')=='GROUPS' for t in n.targets));mapping={g[0]:g[3] for g in groups};all_cmd=[x for c in toolbar if c!='Separator' for x in mapping.get(c,(c,))]
        self.assertEqual(len(all_cmd),len(set(all_cmd)));self.assertEqual(set(commands),set(all_cmd));self.assertEqual(len(commands),39)

@unittest.skipUnless(HAS,'OCP unavailable')
class OpenKernel(unittest.TestCase):
    def test_offset_face_repeated_vertex_edit(self):
        from OCP.Geom import Geom_CylindricalSurface,Geom_OffsetSurface
        from OCP.gp import gp_Ax3,gp_Pnt,gp_Dir
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace,BRepBuilderAPI_Sewing
        from OCP.BRepCheck import BRepCheck_Analyzer
        from OCP.TopAbs import TopAbs_FACE,TopAbs_SHELL
        from OCP.TopoDS import TopoDS
        from test_uv_general import shapes
        class OpenAdapter(Adapter):
            allow_open=True
            def basic(self,s):
                if s.ShapeType() not in (TopAbs_FACE,TopAbs_SHELL) or not BRepCheck_Analyzer(s).IsValid():raise ValueError('invalid open shape')
            def sew(self,faces):
                if len(faces)==1:return faces[0]
                sew=BRepBuilderAPI_Sewing(1e-7)
                for f in faces:sew.Add(f)
                sew.Perform();return sew.SewedShape()
        surf=Geom_CylindricalSurface(gp_Ax3(gp_Pnt(0,0,0),gp_Dir(0,0,1)),12.)
        offset=Geom_OffsetSurface(surf,1.)
        face=BRepBuilderAPI_MakeFace(offset,0.,1.2,0.,20.,1e-7).Face();c=OpenAdapter()
        self.assertFalse(c.bop_error(face))
        for k in range(2):
            m=Model(c,face);target=m.points.copy();target[0]+=[.3,0,.2];face,info=m.build(target,smooth=bool(k));self.assertFalse(c.bop_error(face));self.assertEqual(face.ShapeType(),TopAbs_FACE);self.assertEqual(len(c.edges(face)),4);self.assertEqual(len(c.nodes(face)),4);self.assertLessEqual(info['error'],info['tolerance'])

    def test_partial_planarity_mixed_solid(self):
        import math
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
        from OCP.BRepAdaptor import BRepAdaptor_Surface
        from OCP.GeomAbs import GeomAbs_BSplineSurface
        from freeform_tools_uv_planarity import eligible_rings,solve,build_partial
        class CAD(Adapter):
            def straight(self,e):
                q=self.edge_samples(e,np.linspace(0,1,17));a,b=q[0],q[-1]
                return np.linalg.norm(np.cross(q-a,b-a),axis=1).max()/max(np.linalg.norm(b-a),1e-12)<1e-7
            def geometric_planar(self,f):
                if self.planar(f):return True
                s=BRepAdaptor_Surface(f)
                if s.GetType()!=GeomAbs_BSplineSurface:return False
                bs=s.BSpline();return coplanar([bs.Pole(i,j).Coord() for i in range(1,bs.NbUPoles()+1) for j in range(1,bs.NbVPoles()+1)])
        c=CAD();m=Model(c,BRepPrimAPI_MakeCylinder(10,20,math.pi/2).Shape());rings=eligible_rings(m)
        self.assertEqual(len(rings),2)
        i=int(np.argmin(np.linalg.norm(m.points-[0,0,20],axis=1)))
        target=solve(m.points,list(rings.values()),[i],[.2,0,0]);r,info=build_partial(m,target,rings)
        self.assertFalse(c.bop_error(r));self.assertEqual(info['planarity_partial'],2);self.assertEqual(len(c.faces(r)),len(m.faces))
