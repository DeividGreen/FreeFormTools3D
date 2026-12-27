"""Native synthetic regression cases for generic Bend recovery.
No customer model or special-case geometry is used.
"""
import os,sys,types,time,math
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
if os.path.isdir('/usr/lib/freecad-python3/lib'):sys.path.insert(0,'/usr/lib/freecad-python3/lib')
import FreeCAD as App,Part,numpy as np
gui=types.ModuleType('FreeCADGui');gui.addCommand=lambda *a:None;sys.modules['FreeCADGui']=gui
sys.modules['freeform_tools_commands']=types.ModuleType('freeform_tools_commands')
from freeform_tools_bend_recovery import fit_central_face,additional_margins,verify_sewing
from freeform_tools_bend_region import ProtectedBendField,build_protected_bend,close_region
from freeform_tools_bend_free import FreePlaneField,build_free_bend
from freeform_tools_organic_policy import validate_basic,bop,boundary_euler,sewing_levels
from freeform_tools_general_edit_object import CAD
from freeform_tools_global_twist_core import frame
from freeform_tools_organic_surface import fitted_face
from freeform_tools_bend_core import BendField
V=App.Vector
def revolution():
    c=Part.BSplineCurve()
    c.interpolate([V(8,0,0),V(10,0,12),V(12,0,29),V(8,0,50),V(6,0,65)])
    e=c.toShape()
    w=Part.Wire([e,Part.makeLine(V(6,0,65),V(0,0,65)),Part.makeLine(V(0,0,65),V(0,0,0)),Part.makeLine(V(0,0,0),V(8,0,0))])
    s=Part.Face(w).revolve(V(),V(0,0,1),360)
    validate_basic(s);return s
def check(s,f,build):
    t=time.monotonic();sig=s.exportBrepToString();r,info=build(s,f)
    validate_basic(r);assert boundary_euler(s)==boundary_euler(r);assert sig==s.exportBrepToString();bop(r)
    print('PASS',len(s.Faces),'->',len(r.Faces),info,'seconds',round(time.monotonic()-t,2),flush=True)
if sys.argv[1]=='rev':
    s=revolution();print('types',[type(f.Surface).__name__ for f in s.Faces],flush=True)
    b,a,L=frame(s,np.array([0,0,1]))
    check(s,ProtectedBendField(b,a,L,35,[1,0,0],.18,.83),build_protected_bend)
elif sys.argv[1]=='rev_oblique':
    s=revolution().cut(Part.makeCylinder(3,65));validate_basic(s)
    f=FreePlaneField([0,0,12],[.15,0,1],[0,0,54],[-.25,.1,-1],-30,[1,0,0])
    from freeform_tools_bend_free import split_free
    reg,caps=split_free(s,f);assert all(reg) and all(caps)
    print('PASS physical section fallback',list(map(len,reg)),flush=True)
    check(s,f,build_free_bend)
elif sys.argv[1]=='oblique':
    s=Part.makeCone(8,12,65).cut(Part.makeCylinder(3,65));validate_basic(s)
    f=FreePlaneField([0,0,12],[.15,0,1],[0,0,54],[-.25,.1,-1],-30,[1,0,0])
    check(s,f,build_free_bend)
elif sys.argv[1]=='multipatch_solid':
    s=revolution();b,a,L=frame(s,np.array([0,0,1]))
    field=ProtectedBendField(b,a,L,35,[1,0,0],.18,.83)
    from freeform_tools_bend_recovery import _rectangular_fit
    def reject_large(p,*args):
        if p.Area>500:raise ValueError('simulated failed large face')
        return fitted_face(p,*args)
    def reject_large_rect(cad,p,*args):
        if p.Area>500:raise ValueError('simulated failed large rectangle')
        return _rectangular_fit(cad,p,*args)
    with patch('freeform_tools_organic_surface.fitted_face',side_effect=reject_large),patch('freeform_tools_bend_recovery._rectangular_fit',side_effect=reject_large_rect):
        r,info=build_protected_bend(s,field)
        validate_basic(r);assert boundary_euler(s)==boundary_euler(r)
        assert any('multipatch' in w for w in info['warnings']),info
        print('PASS multipatch closed solid',len(s.Faces),'->',len(r.Faces),info,flush=True)
elif sys.argv[1]=='routes':
    # Force only failure of the initial full-face fitter. These are native
    # shape-fit and coverage tests for the otherwise hard-to-trigger fallbacks.
    cad=CAD();s=revolution();f0=next(f for f in s.Faces if type(f.Surface).__name__=='SurfaceOfRevolution')
    # Nonperiodic angular sector with real original support, no pole.
    a,b,c,d=f0.ParameterRange
    f=cad.full_patch(f0,(a+.1*(b-a),a+.65*(b-a),c+.1*(d-c),c+.8*(d-c)))
    field=BendField([0,0,0],[0,0,1],65,25,[1,0,0])
    def blocked_full(p,*args):
        if p.isSame(f):raise ValueError('simulated full-face trim failure')
        return fitted_face(p,*args)
    with patch('freeform_tools_organic_surface.fitted_face',side_effect=blocked_full):
        fs,err,route=fit_central_face(cad,f,field,9,[],30)
        assert route!='direct' and all(q.isValid() for q in fs)
        print('PASS rectangular/converted route',route,err,flush=True)
    from freeform_tools_bend_recovery import _rectangular_fit
    def block_original_rectangle(cad,p,*args):
        if p.isSame(f):raise ValueError('simulated rectangular failure')
        return _rectangular_fit(cad,p,*args)
    with patch('freeform_tools_organic_surface.fitted_face',side_effect=blocked_full),patch('freeform_tools_bend_recovery._rectangular_fit',side_effect=block_original_rectangle):
        fs,err,route=fit_central_face(cad,f,field,9,[],30)
        assert route=='nurbs' and all(q.isValid() for q in fs),route
        print('PASS NURBS route',route,err,flush=True)
    # Force failure for all full-face paths; leave native subdivided fits.
    from freeform_tools_bend_recovery import _patches
    class NoRectangle(CAD):
        def rectangular(self,face):return False
    def reject_large(p,*args):
        if p.Area>f.Area*.75:raise ValueError('simulated failed full support')
        return fitted_face(p,*args)
    with patch('freeform_tools_organic_surface.fitted_face',side_effect=reject_large),patch('freeform_tools_bend_recovery._rectangular_fit',side_effect=ValueError('force subdivision')):
        fs,err,route=fit_central_face(cad,f,field,9,[],30)
        assert route=='multipatch' and len(fs)>1 and all(q.isValid() for q in fs)
        print('PASS multipatch route',len(fs),err,flush=True)
elif sys.argv[1]=='sew':
    # Native box with an extra tiny collinear edge in its bottom polygon.
    # Slightly offset one face to create a measurable gap, then sew it.
    p=[V(0,0,0),V(.000500,0,0),V(10,0,0),V(10,8,0),V(0,8,0),V(0,0,0)]
    source=Part.Face(Part.makePolygon(p)).extrude(V(0,0,15));validate_basic(source)
    faces=[f.copy() for f in source.Faces]
    top=max(range(len(faces)),key=lambda i:faces[i].CenterOfMass.z)
    faces[top].translate(V(0,0,.000075))
    print('primary',sewing_levels(faces), 'alternative',additional_margins(faces,.1),flush=True)
    assert max(sewing_levels(faces))<.0001
    r,margin,warnings=close_region(faces,[],source,.0001)
    validate_basic(r);assert boundary_euler(r)==boundary_euler(source)
    assert margin>max(sewing_levels(faces)) and any('alternativo' in w for w in warnings)
    print('PASS guarded sewing',margin,warnings,flush=True)
    from freeform_tools_bend_recovery import match_caps_geometrically
    f=Part.makePlane(3,3);q=f.copy()
    match_caps_geometrically([f],[q])
    q.translate(V(.2,0,0))
    try:match_caps_geometrically([f],[q])
    except ValueError:pass
    else:raise AssertionError('Distinct translated section accepted')
    print('PASS physical section rejection',flush=True)
