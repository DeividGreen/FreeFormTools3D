"""Regression for source/result advisory policy, with deterministic BOP reports."""
import unittest
from unittest.mock import patch
from freeform_tools_organic_policy import validate_basic,bop
from freeform_tools_crease_core import blend,checked_result
from freeform_tools_crease_limit import search_limit,search_extremes
from freeform_tools_crease_joint import optimize_map
from freeform_tools_crease_edges import search_edges,combine_edges
from types import SimpleNamespace
WARN='Error in Edge: BOPAlgo_InvalidCurveOnSurface'
OTHER='Error in Face: BOPAlgo_InvalidCurveOnSurface'
CRITICAL='Error in Face: BOPAlgo_SelfIntersect'
class Shape:
    def __init__(self,status='',valid=True,n=6,volume=100,closed=True,basic_report=None):
        self.status=status;self.valid=valid;self.Volume=volume;self.Faces=list(range(n));self.Solids=[self]
        self.Shells=[SimpleNamespace(isClosed=lambda:closed)];self.BoundBox=SimpleNamespace(DiagonalLength=15.)
        self.basic_report=basic_report
    def isNull(self):return False
    def isValid(self):return self.valid
    def check(self,advanced):
        if not advanced:return self.basic_report
        if self.status:raise ValueError('BOP check found the following errors:\n'+self.status)
        return []
class CAD:
    def __init__(self,out):self.out=out;self.called=0
    def basic(self,s):validate_basic(s)
    def fillet_warnings(self,s):self.basic(s);return bop(s)
    def faces(self,s):return s.Faces
    def volume(self,s):return s.Volume
    def fillet(self,s,ids,r):
        self.called+=1
        if r>2:raise ValueError('too large')
        return self.out
    def fillet_variable(self,s,index,a,b):return self.fillet(s,[index],max(a,b))
    def fillet_mixed(self,s,radii):return self.fillet(s,list(radii),max(radii.values()))
class Policy(unittest.TestCase):
    def setUp(self):
        self.s=Shape(WARN);self.q=Shape(OTHER,n=7,volume=99);self.c=CAD(self.q)
        for mod in ('freeform_tools_crease_core.selection','freeform_tools_crease_core.variable_edge'):
            p=patch(mod,return_value=([(0,90.)],[]));p.start();self.addCleanup(p.stop)
    def test_constant_variable_and_warnings(self):
        for end in (None,.8):
            out,info=blend(self.c,self.s,['Edge1'],1.,end_radius=end)
            self.assertIs(out,self.q);self.assertEqual(info['source_warnings'],[WARN]);self.assertEqual(info['warnings'],[OTHER])
        clean,info=blend(CAD(Shape(n=7)),self.s,['Edge1'],1.)
        self.assertEqual(info['warnings'],[])
    def test_searches_and_mixed(self):
        for r in (search_limit(self.c,self.s,['Edge1'],1.,5.,budget=5),search_extremes(self.c,self.s,['Edge1'],1.,5.,.8,budget=5)):
            self.assertIs(r['shape'],self.q);self.assertEqual(r['info']['warnings'],[OTHER])
        r=optimize_map(self.c,self.s,{0:1.},{},[0],[])
        self.assertEqual(r['warnings'],[OTHER]);self.assertEqual(r['source_warnings'],[WARN])
        rec=search_edges(self.c,self.s,['Edge1'],1.,5.,budget=5)
        r=combine_edges(self.c,self.s,['Edge1'],rec,5.)
        self.assertEqual(r['warnings'],[OTHER])
    def test_reject_critical_source(self):
        for status in (CRITICAL,WARN+'\n'+CRITICAL,'Error in Face: UnknownDiagnostic'):
            with self.assertRaises(ValueError):blend(self.c,Shape(status),['Edge1'],1.)
        self.assertEqual(self.c.called,0)
    def test_reject_bad_output_and_noop(self):
        for q in (Shape(WARN+'\n'+CRITICAL,n=7),Shape(WARN,valid=False,n=7),Shape(WARN,closed=False,n=7),
                  Shape(WARN,n=7,volume=0),Shape(WARN,n=7,basic_report=['bad']),self.s):
            with self.assertRaises(ValueError):checked_result(self.c,self.s,q)
            self.assertIsNone(optimize_map(CAD(q),self.s,{0:1.},{},[0],[],budget=2)['shape'])
if __name__=='__main__':unittest.main()
