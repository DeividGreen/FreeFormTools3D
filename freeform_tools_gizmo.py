"""Coin viewport drawing and mouse dispatch for rotation and scaling."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import math
from pivy import coin
from freeform_tools_gizmo_math import euler_axis,ring_points,ring_hit,radial,signed_increment,scale_factor,snap
from freeform_tools_math import axis_parameter
from freeform_tools_commands import vec,tup,COLORS,report


def cube(panel,parent,point,size,color):
    sep=coin.SoSeparator(); panel.color(sep,color)
    tr=coin.SoTranslation(); tr.translation.setValue(*tup(point)); sep.addChild(tr)
    node=coin.SoCube(); node.width.setValue(size); node.height.setValue(size); node.depth.setValue(size); sep.addChild(node); parent.addChild(sep)


def draw(panel):
    mode=panel.tabs.currentIndex()
    for i,c in enumerate(COLORS):
        axis=euler_axis(i,panel.angles,mode==2)
        if mode==1:
            pts=ring_points(tup(panel.target),axis,panel.scale*(.78+.10*i))
            panel.line(panel.overlay,[vec(p) for p in pts],c,3)
        else:
            end=panel.target+vec(axis)*panel.scale
            panel.line(panel.overlay,[panel.target,end],c,3)
            cube(panel,panel.overlay,end,panel.scale*.13,c)


def ray(panel,p):
    a,b=panel.view.projectPointToLine(int(p[0]),int(p[1])); return tup(a),tup(b)


def mouse(panel,cb):
    e=cb.getEvent()
    if e.getButton()!=coin.SoMouseButtonEvent.BUTTON1: return
    if e.getState()==coin.SoButtonEvent.UP:
        if panel.drag is not None:
            panel.drag=None; cb.setHandled(); panel.status.setText(_fftr('Arrastra otro manejador o pulsa Aceptar.'))
        return
    if e.getState()!=coin.SoButtonEvent.DOWN: return
    p=e.getPosition().getValue(); mode=panel.tabs.currentIndex(); origin=tup(panel.target); a,b=ray(panel,p)
    hits=[]
    for i in range(3):
        axis=euler_axis(i,panel.angles,mode==2)
        if mode==1:
            ring=ring_points(origin,axis,panel.scale*(.78+.10*i))
            distance=ring_hit(p,[panel.view.getPointOnScreen(vec(q)) for q in ring])
            r=radial(a,b,origin,axis)
            if distance<=10 and r is not None: hits.append((distance,i,axis,r))
        else:
            end=panel.view.getPointOnScreen(panel.target+vec(axis)*panel.scale)
            center=panel.view.getPointOnScreen(panel.target)
            if math.dist(end,center)<14: continue
            distance=math.dist(p,end); param=axis_parameter(origin,axis,a,b)
            if distance<=13 and param is not None: hits.append((distance,i,axis,param))
    if not hits: return
    _,i,axis,start=min(hits,key=lambda h:h[0])
    panel.drag={'mode':mode,'i':i,'axis':axis,'origin':origin,'previous':start,'total':0.,'initial':(panel.angles if mode==1 else panel.factors)[i],'length':panel.scale}
    cb.setHandled(); panel.status.setText(_fftr(('Girando ' if mode==1 else 'Escalando ')+'XYZ'[i]))


def motion(panel,cb):
    d=panel.drag; a,b=ray(panel,cb.getEvent().getPosition().getValue()); i=d['i']; mode=d['mode']
    if mode==1:
        r=radial(a,b,d['origin'],d['axis'])
        if r is None: return
        d['total']+=signed_increment(d['previous'],r,d['axis']); d['previous']=r
        change=snap(d['total'],panel.step.value()) if panel.snap.isChecked() else d['total']
        value=max(-360.,min(360.,d['initial']+change)); field=panel.angle_fields[i]
    else:
        param=axis_parameter(d['origin'],d['axis'],a,b)
        if param is None: return
        value=scale_factor(d['initial'],param-d['previous'],d['length'])
        if panel.snap.isChecked(): value=max(.001,min(1000.,d['initial']+snap(value-d['initial'],panel.step.value())))
        field=panel.scale_fields[0 if panel.uniform.isChecked() else i]
    panel.write_field(field,value)
    # The numeric path shares validation and redraw. Preserve drag state across it.
    panel.transform_changed(); panel.drag=d; cb.setHandled()
