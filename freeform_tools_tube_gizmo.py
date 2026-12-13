"""Viewport interaction for circular sections, independent of solid editing."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import math
from pivy import coin
from freeform_tools_commands import MovePanel,vec,tup,COLORS,report
from freeform_tools_gizmo_math import AXES,ring_points,ring_hit,radial,signed_increment,scale_factor
from freeform_tools_math import axis_parameter,segment_distance
from freeform_tools_gizmo import cube
from freeform_tools_vertex_labels import draw_labels
from freeform_tools_tube_math import axis_samples,transform_row

class TubeGizmo:
    color=MovePanel.color; line=MovePanel.line; sphere=MovePanel.sphere
    draw_move_gizmo=MovePanel.draw_move_gizmo; gizmo_size=MovePanel.gizmo_size
    def activate(self):
        self.overlay=coin.SoSeparator();self.root.addChild(self.overlay)
        for event,cb in ((coin.SoMouseButtonEvent,self.mouse),(coin.SoLocation2Event,self.motion)):
            kind=event.getClassTypeId();self.callbacks.append((kind,self.view.addEventCallbackPivy(kind,cb)))
        from freeform_tools_drag_guard import install
        install(self)
        self.redraw()
    def ray(self,p):
        a,b=self.view.projectPointToLine(int(p[0]),int(p[1]));return tup(a),tup(b)
    def write_row(self,row):
        c,n,r,h=row;self.loading=True
        try:
            for w,x in zip(self.fields(),(*c,*n,r,h)):w.setValue(x)
        finally:self.loading=False
    def mode_changed(self,*args):
        self.drag=None
        if self.mode.currentIndex()==1 and self.auto.isChecked():
            try:self.store();self.auto.setChecked(False)
            except Exception as e:self.status.setText(_fftr(str(e)));return
        self.redraw()
    def auto_changed(self,checked):
        self.drag=None
        for w in self.normal:w.setEnabled(not checked)
        if checked and self.mode.currentIndex()==1:self.mode.setCurrentIndex(0)
        self.redraw()
    def mouse(self,cb):
        if self.closed:return
        try:
            e=cb.getEvent()
            if e.getButton()!=coin.SoMouseButtonEvent.BUTTON1:return
            if e.getState()==coin.SoButtonEvent.UP:
                if self.drag is not None:self.drag=None;cb.setHandled();self.redraw()
                return
            if e.getState()!=coin.SoButtonEvent.DOWN:return
            p=e.getPosition().getValue();rows=self.snapshot();mode=self.mode.currentIndex();origin=rows[self.index][0];a,b=self.ray(p);hits=[]
            for i,axis in enumerate(AXES):
                if mode==1:
                    ring=ring_points(origin,axis,self.scale*(.78+.10*i));dist=ring_hit(p,[self.view.getPointOnScreen(vec(q)) for q in ring]);param=radial(a,b,origin,axis)
                    if dist<=10 and param is not None:hits.append((dist,i,param))
                else:
                    start=self.view.getPointOnScreen(vec(origin));end=self.view.getPointOnScreen(vec(origin)+vec(axis)*self.scale)
                    if math.dist(start,end)<14:continue
                    dist,t=segment_distance(p,start,end);param=axis_parameter(origin,axis,a,b)
                    if mode==2:dist=math.dist(p,end)
                    if dist<=11 and (mode==2 or .16<=t<=1.18) and param is not None:hits.append((dist,i,param))
            if hits:
                _,i,param=min(hits,key=lambda h:h[0]);self.drag=dict(mode=mode,axis=i,origin=origin,row=rows[self.index],start=param,previous=param,total=0.,size=self.scale);cb.setHandled();return
            if self.axis_check.isChecked():
                distances=[(math.dist(p,self.view.getPointOnScreen(vec(q[0]))),i) for i,q in enumerate(rows)]
                d,i=min(distances)
                if d<=12:self.store();self.refresh(i);cb.setHandled()
        except Exception as e:self.drag=None;self.status.setText(_fftr(str(e)));report(e)
    def motion(self,cb):
        if self.closed or self.drag is None:return
        try:
            d=self.drag;axis=AXES[d['axis']];a,b=self.ray(cb.getEvent().getPosition().getValue());mode=d['mode']
            if mode==1:
                r=radial(a,b,d['origin'],axis)
                if r is None:return
                d['total']+=signed_increment(d['previous'],r,axis);d['previous']=r;amount=d['total']
            else:
                param=axis_parameter(d['origin'],axis,a,b)
                if param is None:return
                amount=param-d['start']
                if mode==2:amount=scale_factor(1.,amount,d['size'])
            old=self.current();self.write_row(transform_row(d['row'],mode,d['axis'],amount))
            try:self.snapshot()
            except ValueError as exc:
                self.write_row(old);self.status.setText(_fftr(str(exc)));cb.setHandled();return
            self.redraw();cb.setHandled()
        except Exception as e:self.drag=None;self.status.setText(_fftr(str(e)));report(e)
    def draw_controls(self,rows):
        if self.auto.isChecked():
            for w,x in zip(self.normal,rows[self.index][1]):MovePanel.write_field(w,x)
        self.target=vec(rows[self.index][0]);self.scale=self.drag['size'] if self.drag else self.gizmo_size()
        controls=coin.SoAnnotation();self.overlay.addChild(controls)
        for i,(c,n,r,h) in enumerate(rows):
            col=(1.,.75,.12) if i==self.index else (.2,.8,1.)
            for rad in (r,h):
                if rad>0:self.line(controls,[vec(q) for q in ring_points(c,n,rad)],col,2)
            self.line(controls,[vec(c),vec(tuple(x+y*r for x,y in zip(c,n)))],col,2)
            if self.axis_check.isChecked():self.sphere(controls,vec(c),self.scale*.045,col)
        if self.axis_check.isChecked():
            try:self.line(controls,[vec(q) for q in axis_samples(rows)],(.5,.8,.5),2)
            except Exception as e:report(e)
            draw_labels(self.overlay,[vec(q[0]) for q in rows],(self.index,))
        original=self.overlay;self.overlay=controls
        try:
            mode=self.mode.currentIndex()
            if mode==0:self.draw_move_gizmo()
            else:
                for i,(axis,col) in enumerate(zip(AXES,COLORS)):
                    if mode==1:self.line(controls,[vec(q) for q in ring_points(tup(self.target),axis,self.scale*(.78+.10*i))],col,3)
                    else:
                        end=self.target+vec(axis)*self.scale;self.line(controls,[self.target,end],col,3);cube(self,controls,end,self.scale*.13,col)
        finally:self.overlay=original
