"""Native FreeCAD tests: fault injection is deliberate, not a real OCC defect."""
import os, sys, types, time
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
if os.path.isdir('/usr/lib/freecad-python3/lib'):sys.path.insert(0,'/usr/lib/freecad-python3/lib')
import FreeCAD as App, Part, numpy as np
gui=types.ModuleType('FreeCADGui');gui.addCommand=lambda *a:None;sys.modules['FreeCADGui']=gui
sys.modules['freeform_tools_commands']=types.ModuleType('freeform_tools_commands')
from freeform_tools_general_edit_object import CAD, model
from freeform_tools_organic_surface import OrganicModel, NodalField, fitted_face, OrganicDeformationError
from freeform_tools_organic_policy import validate_basic, boundary_euler, bop
from freeform_tools_bend_recovery import _rectangular_fit
from freeform_tools_cage_object import PreparedCage
from freeform_tools_cage_math import lattice
from freeform_tools_bend_core import BendField, build_bend
from freeform_tools_global_twist_core import frame
V=App.Vector

def check(s, kind='edge', magnitude=.2, public=False):
    signature=s.exportBrepToString()
    m=model(s) if public else OrganicModel(CAD(),s)
    target=m.points.copy()
    if kind=='edge':
        ids=next(list(set(e)) for e in m.ends if len(set(e))==2)
    elif kind=='face':
        ids=sorted({j for e in m.face_ids[0] for j in m.ends[e]})
    else:ids=[0]
    target[ids]+=np.array([magnitude,.3*magnitude,.2*magnitude])
    t=time.monotonic()
    q,info=m.build(target)
    validate_basic(q);bop(q)
    assert boundary_euler(q)==boundary_euler(s)
    assert signature==s.exportBrepToString()
    print('PASS',kind,type(m).__name__,len(s.Faces),'->',len(q.Faces),round(time.monotonic()-t,2),'s',info,flush=True)
    return q,info

def box():return Part.makeBox(8,10,16).toNurbs()

mode=sys.argv[1]
if mode=='dispatch':
    s=box()
    with patch('freeform_tools_edit_recovery.fit_central_face',side_effect=AssertionError('unexpected recovery')):
        _,info=check(s);assert not info.get('edit_recovery')
    m=OrganicModel(CAD(),s);f=NodalField(m.points,np.zeros_like(m.points))
    with patch('freeform_tools_organic_surface.deform_solid',side_effect=ValueError('bad input')) as fn:
        try:m.build_modifier(f)
        except ValueError as exc:assert str(exc)=='bad input'
        else:raise AssertionError('input error was swallowed')
        assert fn.call_count==1
    with patch('freeform_tools_organic_surface.deform_solid',side_effect=OrganicDeformationError('test')) as fn:
        try:m.build_modifier(f,'cage-ffd')
        except OrganicDeformationError:pass
        else:raise AssertionError('cage error was swallowed')
        assert fn.call_count==1
    print('PASS routing/input guards',flush=True)
elif mode in ('rect','multipatch'):
    s=box()
    def fail(p,*args):
        if p.Area>120:raise ValueError('simulated BRep_API failure')
        return fitted_face(p,*args)
    def fail_rect(cad,p,*args):
        if p.Area>120:raise ValueError('simulated rectangle failure')
        return _rectangular_fit(cad,p,*args)
    with patch('freeform_tools_organic_surface.fitted_face',side_effect=fail):
        if mode=='rect':q,info=check(s)
        else:
            with patch('freeform_tools_bend_recovery._rectangular_fit',side_effect=fail_rect):
                q,info=check(s)
    assert info['edit_recovery'] and any(('rectangular' if mode=='rect' else 'multipatch') in w for w in info['warnings']),info
elif mode=='sew':
    with patch('freeform_tools_organic_surface.sew_adaptive',side_effect=ValueError('forced sewing')),patch('freeform_tools_organic_surface.guarded_sew',side_effect=ValueError('forced edge correspondence')):
        q,info=check(box())
    assert info['edit_recovery'] and info['sew_method']=='edit-recovery',info
elif mode=='restricted':
    from freeform_tools_constraints_object import make_mask, verify
    s=box();m=OrganicModel(CAD(),s)
    delta=np.zeros_like(m.points);delta[-1]=[.15,.04,.05]
    names=['Vertex1'];field=make_mask(s,names,2.).wrap(NodalField(m.points,delta))
    def fail(p,*args):
        if p.Area>120:raise ValueError('simulated BRep_API failure')
        return fitted_face(p,*args)
    with patch('freeform_tools_organic_surface.fitted_face',side_effect=fail):
        q,info=m.build_modifier(field,'restricted')
    validate_basic(q);bop(q);assert boundary_euler(s)==boundary_euler(q)
    assert info['edit_recovery']
    fixed=verify(s,q,names,m.tol,field)
    print('PASS restricted recovery, fixed deviation',fixed,info,flush=True)
elif mode=='cage':
    s=Part.makeCylinder(9,30).cut(Part.makeCylinder(4,30))
    cutter=Part.makeBox(60,60,30,V(-30,-30,23));cutter.rotate(V(0,0,23),V(1,0,0),21);s=s.cut(cutter)
    p=PreparedCage(s);dims=(3,2,2);c=np.array(lattice(p.bounds,dims));c[-1]+=[1.,-.3,1.3]
    q=p.build(dims,c);validate_basic(q);bop(q);assert boundary_euler(q)==boundary_euler(s)
    q,_=check(q,'edge',.15,public=True)
    q,_=check(q,'vertex',.1,public=True)
    check(q,'face',.1,public=True)
elif mode=='bend':
    s=Part.makeBox(8,10,24)
    q,_=build_bend(s,BendField(*frame(s,[0,0,1]),20,[1,0,0]))
    validate_basic(q);bop(q);assert boundary_euler(q)==boundary_euler(s)
    check(q,'edge',.15,public=True)
else:raise ValueError(mode)
