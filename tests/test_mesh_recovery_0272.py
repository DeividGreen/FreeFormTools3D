"""Exercise native adapter orchestration with test doubles, not FreeCAD itself."""
import importlib
import sys
import types
import unittest
from unittest.mock import patch
import numpy as np
from freeform_tools_mesh_ffd import MeshField
from freeform_tools_cage_math import lattice
from test_mesh_ffd_0271 import P,F


class RecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Mesh adapter only imports App at module scope; do not shadow real App.
        try: import FreeCAD
        except ImportError:
            with patch.dict(sys.modules,{'FreeCAD':types.ModuleType('FreeCAD')}):
                cls.adapter=importlib.import_module('freeform_tools_mesh_cad')
        else: cls.adapter=importlib.import_module('freeform_tools_mesh_cad')

    def setUp(self):
        self.field=MeshField(P,F,0)
        self.dims=(3,3,3)
        self.controls=lattice(self.field.bounds,self.dims)
        self.controls[-1]=(1,1,1.1)

    def test_native_distinct_failures(self):
        adapter=self.adapter
        class Fake:
            CountPoints=len(P);CountFacets=len(F)
            def isSolid(self):return False
            def hasNonManifolds(self):return True
            def countNonUniformOrientedFacets(self):return 2
            def hasSelfIntersections(self):return True
        with patch.dict(sys.modules,{'Mesh':types.SimpleNamespace(Mesh=lambda _:Fake())}):
            with self.assertRaises(adapter.NativeMeshError) as e:adapter.native_mesh(P,F)
            self.assertEqual(len(e.exception.failures),4)

    def test_no_retry_if_native_passes(self):
        with patch.object(self.adapter,'native_mesh',return_value='OK') as fn:
            r=self.adapter.validate_with_recovery(self.field,self.dims,self.controls)
        self.assertIs(r[3],self.field);self.assertEqual(fn.call_count,1)

    def test_refine_then_validate(self):
        adapter=self.adapter
        def native(p,f):
            if len(f)==len(F) and p[:,2].max()>1.01:raise adapter.NativeMeshError(('Autointersecciones detectadas por FreeCAD.',))
            return 'OK'
        with patch.object(adapter,'native_mesh',side_effect=native):
            r=adapter.validate_with_recovery(self.field,self.dims,self.controls)
        self.assertGreater(len(r[3].faces),len(F));self.assertEqual(r[3].bounds,self.field.bounds)
        self.assertEqual(r[0],'OK');self.assertTrue(r[4])

    def test_cad_retriangulate_when_baseline_fails(self):
        adapter=self.adapter
        def native(p,f):
            if len(f)==len(F):raise adapter.NativeMeshError(('Autointersecciones detectadas por FreeCAD.',))
            return 'OK'
        better=MeshField(P,F,.5)
        with patch.object(adapter,'native_mesh',side_effect=native),patch.object(adapter,'is_mesh',return_value=False),patch.object(adapter,'source_arrays',return_value=(better.points,better.faces)) as source:
            r=adapter.validate_with_recovery(self.field,self.dims,self.controls,obj=object())
        source.assert_called_once();self.assertEqual(r[3].bounds,self.field.bounds);self.assertGreater(len(r[3].faces),len(F))

    def test_strict_resolution(self):
        with patch.object(self.adapter,'native_mesh',side_effect=self.adapter.NativeMeshError(('Autointersecciones detectadas por FreeCAD.',))) as native:
            with self.assertRaisesRegex(ValueError,'Malla de referencia'):
                self.adapter.validate_with_recovery(self.field,self.dims,self.controls,allow_retry=False)
        self.assertEqual(native.call_count,2)

    def test_fail_closed(self):
        with patch.object(self.adapter,'native_mesh',side_effect=self.adapter.NativeMeshError(('Autointersecciones detectadas por FreeCAD.',))) as native:
            with self.assertRaisesRegex(ValueError,'No se ha creado ninguna malla'):
                self.adapter.validate_with_recovery(self.field,self.dims,self.controls)
        self.assertEqual(native.call_count,2)
        self.assertEqual(len(self.field.faces),len(F))

    def test_fold_not_retried(self):
        c=[(x,y,-z) for x,y,z in self.controls]
        with patch.object(self.adapter,'native_mesh') as native:
            with self.assertRaises(ValueError):self.adapter.validate_with_recovery(self.field,self.dims,c)
        native.assert_not_called()
