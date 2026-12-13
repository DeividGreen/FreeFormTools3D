import unittest
from types import SimpleNamespace
from unittest.mock import Mock, call
from freeform_tools_sweep_api import pipe_factory, build_pipe


class SweepBindingTests(unittest.TestCase):
    def setUp(self):
        self.pipe = Mock()
        self.pipe.isReady.return_value = True
        self.pipe.makeSolid.return_value = True
        self.factory = Mock(return_value=self.pipe)
        self.part = SimpleNamespace(BRepOffsetAPI=SimpleNamespace(MakePipeShell=self.factory))
        self.records = [(0, ('p1','wire1',(0,0,0))), (100, ('p2','wire2',(100,0,0)))]

    def run_pipe(self, solid=True):
        return build_pipe(self.part,'spine',self.records,solid,False,1,lambda p: ('vertex',p))

    def test_namespace_26_3(self):
        self.assertIs(pipe_factory(self.part),self.factory)

    def test_prefer_namespace(self):
        self.part.BRepOffsetAPI_MakePipeShell = Mock()
        self.assertIs(pipe_factory(self.part),self.factory)

    def test_direct_alias(self):
        self.assertIs(pipe_factory(SimpleNamespace(BRepOffsetAPI_MakePipeShell=self.factory)),self.factory)

    def test_missing(self):
        with self.assertRaisesRegex(ValueError,'Part.BRepOffsetAPI.MakePipeShell'):
            pipe_factory(SimpleNamespace())

    def test_noncallable_nested(self):
        with self.assertRaises(ValueError):
            pipe_factory(SimpleNamespace(BRepOffsetAPI=SimpleNamespace(MakePipeShell=None)))

    def test_explicit_stations_and_call_order(self):
        self.assertIs(self.run_pipe(), self.pipe.shape.return_value)
        self.factory.assert_called_once_with('spine')
        self.assertEqual(self.pipe.method_calls, [call.setFrenetMode(False),call.setTransitionMode(1),call.add('wire1',('vertex',(0,0,0)),False,False),call.add('wire2',('vertex',(100,0,0)),False,False),call.isReady(),call.build(),call.makeSolid(),call.shape()])

    def test_shell(self):
        self.run_pipe(False)
        self.pipe.makeSolid.assert_not_called()

    def test_not_ready(self):
        self.pipe.isReady.return_value=False
        with self.assertRaises(ValueError): self.run_pipe()
        self.pipe.build.assert_not_called()

    def test_solid_failure(self):
        self.pipe.makeSolid.return_value=False
        with self.assertRaises(ValueError): self.run_pipe()
        self.pipe.shape.assert_not_called()
