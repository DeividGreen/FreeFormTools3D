"""Native validation of new policies, physical reparameterization and trimmed chart.
Fixtures are synthetic, not based on one user model.
"""
from pathlib import Path
import math
fixture=(Path(__file__).resolve().parent/'native_reconstruct_02930.py').read_text(encoding='utf-8')
exec(fixture[:fixture.index("print('FreeCAD'")])
from freeform_tools_reconstruct_auto import group_options,stages
from freeform_tools_reconstruct_chart import candidates
from freeform_tools_reconstruct_grid import lattice
from freeform_tools_reconstruct_reparam import arc_mapping
print('FreeCAD',App.Version()[:3],'OCCT',Part.OCC_VERSION,flush=True)

# The shared physical edge is a straight line, but two independent nonlinear
# UV speeds differ greatly. Old same-parameter grid rejects even at 1 mm.
s=grid(2,1);ids=plane(s,2,10.);patches=[]
for i in ids:
    f=s.Faces[i];bb=f.BoundBox;sp=Part.BSplineSurface()
    ys=[0.,.45,1.2,3.8,5.] if bb.XMin<1 else [0.,1.25,2.5,3.75,5.]
    poles=[[V(bb.XMin+5*u/4,ys[v],10+(.18 if bb.XMin<1 else -.09)*(u==2 and v==2))
             for v in range(5)] for u in range(5)]
    sp.buildFromPolesMultsKnots(poles,[5,5],[5,5],[0.,1.],[0.,1.],False,False,4,4)
    q=sp.toShape()
    if q.normalAt(.5,.5).dot(f.normalAt(*f.Surface.parameter(f.CenterOfMass)))<0:q.reverse()
    patches.append(q)
s=sew(cad,[f for i,f in enumerate(s.Faces) if i not in ids]+patches,.001)
ids=[i for i,f in enumerate(s.Faces) if type(f.Surface).__name__=='BSplineSurface']
from freeform_tools_reconstruct_auto import topology
fs,es,own,internal=topology(cad,s,set(ids))
try:lattice(cad,[fs[i] for i in ids],[es[j] for j in internal],5.,2,True,.01)
except ValueError:print('Old UV correspondence rejects uneven speed',flush=True)
else:raise AssertionError('fixture must differ parametrically')
layout=lattice(cad,[fs[i] for i in ids],[es[j] for j in internal],10.,2,True,.025,policy=dict(reparam=True,uv_eps=1e-5,max_cells=48))
assert all(getattr(m,'warped',False) for _,m,_ in layout[0].values())
q,info=run('unequal UV speeds',s,ids,len(s.Faces)-1,tol=.5,expect_fit=True)
assert any('longitud de arco' in x.get('strategy','') for x in info['steps']),info
# Bent planar top panels, nonzero crests. Test multiple independent angle and
# dimensions, using non-identical planes and a shared physical edge.
for angle_deg,scale in ((8.,1.),(14.,1.5)):
    L=5*scale;h=10*scale
    p=[V(0,0,0),V(2*L,0,0),V(2*L,0,h-L*math.tan(math.radians(angle_deg))),V(L,0,h),V(0,0,h),V(0,0,0)]
    s=Part.Face(Part.makePolygon(p)).extrude(V(0,4*scale,0))
    ids=[i for i,f in enumerate(s.Faces) if f.normalAt(*f.Surface.parameter(f.CenterOfMass)).z>.8]
    print('angled fixture',angle_deg,len(s.Faces),ids,flush=True)
    q,info=run('creased planes %.0f deg'%angle_deg,s,ids,len(s.Faces)-1,tol=.5,expect_fit=True)
    assert info['analytic_replaced'].get('Plane',0)==2
# Two triangular faces describing a slightly bent top, nonrectangular UV,
# with a closed lower solid and planar sides. Physical chart must be used.
p=[V(0,0,0),V(6,0,0),V(6,5,0),V(0,5,0)]
t=[V(0,0,5),V(6,0,5),V(6,5,5.28),V(0,5,5)]
def poly(points):return Part.Face(Part.makePolygon(points+[points[0]]))
faces=[poly(p[::-1]),*[poly([p[i],p[(i+1)%4],t[(i+1)%4],t[i]]) for i in range(4)],poly([t[0],t[1],t[2]]),poly([t[0],t[2],t[3]])]
s=sew(cad,faces,.001)
ids=[i for i,f in enumerate(s.Faces) if f.normalAt(*f.Surface.parameter(f.CenterOfMass)).z>.8]
print('trimmed fixture',ids,flush=True)
q,info=run('nonrectangular triangular regions',s,ids,len(s.Faces)-1,.5,expect_fit=True)
assert any(x.get('strategy')=='Carta física recortada' for x in info['steps']),info
assert info['analytic_replaced'].get('Plane',0)==2
# Mixed native analytic supports on one connected approximate region.
arc=Part.Arc(V(5,0,5),V(7.5,0,4.95),V(10,0,4.8)).toShape()
arc.reverse()
wire=Part.Wire([Part.makeLine(V(0,0,0),V(10,0,0)),
                Part.makeLine(V(10,0,0),V(10,0,4.8)),arc,
                Part.makeLine(V(5,0,5),V(0,0,5)),Part.makeLine(V(0,0,5),V(0,0,0))])
s=Part.Face(wire).extrude(V(0,4,0))
ids=[i for i,f in enumerate(s.Faces) if f.normalAt(*f.Surface.parameter(f.CenterOfMass)).z>.8]
assert sorted(type(s.Faces[i].Surface).__name__ for i in ids)==['Cylinder','Plane']
q,info=run('mixed plane and cylinder',s,ids,len(s.Faces)-1,.5,expect_fit=True)
assert info['analytic_replaced']=={'Plane':1,'Cylinder':1},info
# A nonplanar annular chart, eight triangular patches, true hole.
from time import perf_counter
def poly(points):return Part.Face(Part.makePolygon(points+[points[0]]))
o=[V(0,0,0),V(10,0,0),V(10,10,0),V(0,10,0)]
i=[V(3,3,0),V(7,3,0),V(7,7,0),V(3,7,0)]
def elevated(p):return V(p.x,p.y,5+.01*(p.x-5)*(p.y-5))
ot=list(map(elevated,o));it=list(map(elevated,i))
faces=[]
for j in range(4):
    k=(j+1)%4
    faces.extend([poly([o[j],i[j],i[k],o[k]]),poly([o[j],o[k],ot[k],ot[j]]),poly([i[k],i[j],it[j],it[k]]),poly([ot[j],ot[k],it[k]]),poly([ot[j],it[k],it[j]])])
s=sew(cad,faces,.001)
ids={j for j,f in enumerate(s.Faces) if f.normalAt(*f.Surface.parameter(f.CenterOfMass)).z>.8}
fs,es,own,internal=topology(cad,s,ids)
boundary=[e for j,e in enumerate(es) if len(own[j]&ids)==1 and j not in internal]
assert len(ids)==8
for patch,err,rim in candidates([fs[j] for j in sorted(ids)],boundary,.5,.15,perf_counter()+30,5.):
    print("Candidate",len(patch.Wires),err,rim,flush=True)
    try:
        assert len(patch.Wires)==2
        q=sew(cad,[f for j,f in enumerate(fs) if j not in ids]+[patch],.15)
        info,_=validate(cad,s,q,ids,.5,.15)
        print('Ring PASS', len(s.Faces),'->',len(q.Faces),info,flush=True);break
    except Exception as exc:print("Rejected",exc,flush=True)
else:raise AssertionError("No ring candidate")

q,info=run('ring automatic',s,sorted(ids),len(s.Faces)-len(ids)+1,.5,expect_fit=True)
assert any(x.get('strategy')=='Carta física recortada' for x in info['steps'])
# Pure graph check >36 candidates retain groups rather than jumping to pairs.
ids=set(range(100));owners=[{i,i+1} for i in range(99)];opts=group_options(ids,owners,list(range(99)),lambda *a:True,48)
assert any(len(g)==48 for g in opts) and all(2<=len(g)<=48 for g in opts)
assert all(max(g)-min(g)+1==len(g) for g in opts)
assert stages(5.)[-1]['rim']>.01
print('Large region options, 5 mm policy: PASS',flush=True)
print('ALL 02931 NATIVE TESTS PASSED',flush=True)
