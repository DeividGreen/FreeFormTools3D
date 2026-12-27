"""Native FreeCAD 1.x/26.x test of the actual automatic engine and adapter.
Run from the workbench root with FreeCAD Python. AST extracts only CAD class
definitions because installed headless FreeCAD may not provide Qt/Pivy.
No mocks in the geometric fixtures; warning classification tested separately.
"""
import ast, math, sys, os, time
from pathlib import Path
from unittest.mock import patch
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
if os.path.isdir('/usr/lib/freecad-python3/lib'):
    sys.path.insert(0,'/usr/lib/freecad-python3/lib')
import FreeCAD as App
import Part
import numpy as np
from freeform_tools_reconstruct_auto import automatic, basic, sew, validate, euler
from freeform_tools_brep_validation import check_bop

V=App.Vector
ns=dict(App=App,Part=Part,np=np,math=math,vec=lambda a:V(*a),xyz=lambda a:(a.x,a.y,a.z))
def cls(f,base=None):
    if base:ns[base[0]]=base[1]
    t=ast.parse((root/f'freeform_tools_{f}.py').read_text(encoding='utf-8'))
    c=next(x for x in t.body if isinstance(x,ast.ClassDef) and x.name=='CAD')
    exec(compile(ast.Module(body=[c],type_ignores=[]),str(root/f'freeform_tools_{f}.py'),'exec'),ns)
    return ns['CAD']
p=cls('prepare')
u=cls('uv_object',('PrepareCAD',p))
g=cls('general_edit_object',('UVCAD',u))
c=cls('curved_local',('GeneralCAD',g))
cad=cls('reconstruct',('EditCAD',c))()

def grid(nx,ny,nz=1,sizes=(5.,5.,10.)):
    a,b,c=sizes
    boxes=[Part.makeBox(a,b,c,V(a*x,b*y,c*z)) for z in range(nz) for y in range(ny) for x in range(nx)]
    return boxes[0].multiFuse(boxes[1:]).Solids[0] if len(boxes)>1 else boxes[0]

def names(ids):return ['Face%d'%(i+1) for i in ids]
def plane(s,axis,value):
    prefix='XYZ'[axis]
    return [i for i,f in enumerate(s.Faces) if max(abs(getattr(f.BoundBox,prefix+k)-value) for k in ('Min','Max'))<1e-7]

def run(label,s,ids,expected,tol=.1,expect_fit=False):
    before=s.exportBrepToString()
    out,info=automatic(cad,s,names(ids),tol)
    assert len(out.Faces)==expected,(label,info)
    basic(out);assert not out.check(True)
    assert euler(out)==euler(s)
    assert s.exportBrepToString()==before,'original geometry changed'
    assert max(info['error_forward'],info['error_backward'])<=tol
    assert not info['warnings']
    if expect_fit:assert any(x['method']=='Ajuste B-spline' for x in info['steps']),info
    print(label,info['before'],'->',info['after'],'selected',info['selected'],'->',info['selected_after'],
          'error',round(max(info['error_forward'],info['error_backward']),9),'volume',round(info['volume_delta'],9),
          's',round(info['seconds'],3),'steps',info['steps'],flush=True)
    return out,info

def reject(label,s,ids,tol=.1):
    before=s.exportBrepToString()
    try:automatic(cad,s,names(ids),tol)
    except ValueError as exc:
        assert before==s.exportBrepToString()
        print(label,'correctly rejected',str(exc).splitlines()[0],flush=True)
    else:raise AssertionError(label+' should reject')

print('FreeCAD',App.Version()[:3],'OCCT',Part.OCC_VERSION,flush=True)
s=grid(2,2)
top=plane(s,2,10.)
run('adjacent planar pair',s,top[:2],len(s.Faces)-1)
run('concave planar L',s,top[:3],len(s.Faces)-2)
run('full planar patch',s,top,len(s.Faces)-3)
run('two independent opposite groups',s,top+plane(s,2,0),len(s.Faces)-6)
run('mixed selection partial including sharp face',s,top+[plane(s,0,0)[0]],len(s.Faces)-3)
reject('disconnected diagonal only',s,[i for i in top if abs(s.Faces[i].CenterOfMass.x-s.Faces[i].CenterOfMass.y)<1e-9])
reject('one simple face',s,[top[0]])
s=grid(3,3,3)
assert len(s.Faces)==54
run('54 face cube',s,range(54),6)
s=grid(3,3,3,(1.9,7.1,14.4))
s.rotate(V(),V(1,2,3),37);s.translate(V(-30,77,11))
run('anisotropic rotated translated block',s,range(len(s.Faces)),6)
s=grid(2,2)
s=s.toNurbs()
run('planar NURBS group',s,plane(s,2,10),len(s.Faces)-3)
# Different ring sectors share native cylinder and annular plane domains.
sectors=[]
for k in range(4):
    p=Part.makeCylinder(10,10,V(),V(0,0,1),90).cut(Part.makeCylinder(4,10))
    p.rotate(V(),V(0,0,1),90*k);sectors.append(p)
s=sectors[0].multiFuse(sectors[1:]).Solids[0]
run('annular planar face with hole',s,plane(s,2,10.),len(s.Faces)-3)
q,_=run('cylindrical and planar groups',s,range(len(s.Faces)),4)
assert sum(type(f.Surface).__name__=='Cylinder' for f in q.Faces)==2
# Original command imposed a 500-face solid ceiling. Exercise a large source
# using a small selection to isolate the removal of that arbitrary limit.
s=grid(1,1,130,(3.,4.,.7))
assert len(s.Faces)>500
side=plane(s,0,0.)
side.sort(key=lambda i:s.Faces[i].CenterOfMass.z)
run('large source, local pair',s,side[20:22],len(s.Faces)-1)
# Mildly deformed adjacent patches: distinct native supports, common straight
# perimeter and tangent seam. Neither exact nor global symmetry is available.
for scale,height in ((1.,1.),(.7,1.3)):
    s=grid(2,1,sizes=(5*scale,5*scale,10*height));ids=plane(s,2,10*height);patches=[]
    for i in ids:
        f=s.Faces[i];bb=f.BoundBox;sp=Part.BSplineSurface()
        poles=[[V(bb.XMin+(bb.XMax-bb.XMin)*u/4,bb.YMin+(bb.YMax-bb.YMin)*v/4,
                  10*height+(.15 if bb.XMin<1 else -.07)*height*(u==2 and v==2))
                for v in range(5)] for u in range(5)]
        sp.buildFromPolesMultsKnots(poles,[5,5],[5,5],[0.,1.],[0.,1.],False,False,4,4)
        q=sp.toShape()
        if q.normalAt(.5,.5).dot(f.normalAt(*f.Surface.parameter(f.CenterOfMass)))<0:q.reverse()
        patches.append(q)
    s=sew(cad,[f for i,f in enumerate(s.Faces) if i not in ids]+patches,.001)
    ids=[i for i,f in enumerate(s.Faces) if type(f.Surface).__name__=='BSplineSurface']
    run('smooth independent B-splines %.2g/%.2g'%(scale,height),s,ids,len(s.Faces)-1,expect_fit=True)
# Ensure gross drift, invalid topology, and altered unselected faces cannot
# pass the new relaxed policy, independently of native same-domain behavior.
s=Part.makeBox(10,10,10)
reject('sharp 90 degree corner',s,[0,2])
for label,q,ids in [('translated solid',Part.makeBox(10,10,10,V(.15,0,0)),set(range(6))),
                    ('lost hole',Part.makeBox(10,10,10),set(range(7)))]:
    src=s if label!='lost hole' else s.cut(Part.makeCylinder(2,10,V(5,5,0)))
    try:validate(cad,src,q,ids,.1)
    except ValueError as exc:print(label,'correctly rejected',str(exc).splitlines()[0],flush=True)
    else:raise AssertionError(label)
# Test the real classifier with deterministic statuses, not an assertion
# that a synthetic shape has a native invalid-curve error.
class BopStatus:
    def __init__(self,status):self.status=status
    def check(self,bop):
        if bop:raise ValueError(self.status)
        return []
warning='BOP check found the following errors:\nError in Edge: BOPAlgo_InvalidCurveOnSurface'
assert check_bop(BopStatus(warning),True)
for status in (warning+'\nError in Face: SelfIntersect', 'unknown report'):
    try:check_bop(BopStatus(status),True)
    except ValueError:pass
    else:raise AssertionError('unsafe BOP allowed')
# Verify that warnings are propagated through the automatic result contract.
s=grid(2,2)
with patch('freeform_tools_reconstruct_auto.check_bop',return_value=['Error in Edge: BOPAlgo_InvalidCurveOnSurface']):
    q,i=automatic(cad,s,names(plane(s,2,10.)))
    assert q.isValid() and i['warnings']
print('BOP classifier and advisory propagation: PASS (injected statuses)',flush=True)
print('ALL NATIVE RECONSTRUCT TESTS PASSED',flush=True)
