"""Shared visual interval selector for CAD twist panels.

Percentages remain the canonical parameters. Millimetres are distances from
the same axial origin as those percentages, not global coordinates.
No solid construction is performed by this module.
"""
import math
from pivy import coin
from PySide import QtCore
import FreeCAD as App
from freeform_tools_commands import QtWidgets, MovePanel, vec, tup, report
from freeform_tools_i18n import text as tr,texts as trs
from freeform_tools_math import axis_parameter,segment_distance
from freeform_tools_mesh_gizmo_view import screen_scale
from freeform_tools_gizmo import cube

COLORS=((.25,.8,1.),(1.,.72,.12))


class AxialControls:
    def __init__(self,panel,row,labels,values,frame,bounds,limits):
        self.panel=panel;self.frame=frame;self.bounds=bounds;self.limits=limits
        self.percent=list(map(float,values));self.closed=False;self.drag=None
        self.handles=[];self.callbacks=[];self.layer=None;self.timer=None;self.view_key=None
        self.status=panel.status if hasattr(panel,'status') else None
        self.units=QtWidgets.QComboBox()
        self.units.addItems(trs(['Porcentaje (%)','Distancia (mm)']))
        row.addRow(tr('Unidades del tramo'),self.units)
        self.fields=[MovePanel.spin(*limits,p,' %',6,1.) for p in self.percent]
        for label,w in zip(labels,self.fields):row.addRow(tr(label),w)
        self.hint=QtWidgets.QLabel()
        self.hint.setWordWrap(True);self.hint.setToolTip(tr("Si el eje apunta hacia la cámara, gira la vista para arrastrar los planos."));row.addRow(self.hint)
        self.units.currentIndexChanged.connect(self.change_units)
        for i,w in enumerate(self.fields):w.valueChanged.connect(lambda value,i=i:self.changed(i,value))
        self.mm=False;self.length=0.;self.sync()
    def values(self):
        return tuple(self.percent)
    def commit(self):
        for w in self.fields:w.interpretText()
    def sync(self):
        # Keep the canonical values unchanged across unit/axis changes.
        _,direction,length=self.frame();self.length=float(length)
        reverse=next((v<0 for v in direction if abs(v)>.5),False)
        self.hint.setText(tr('Desde el extremo de coordenada mayor.' if reverse else 'Desde el extremo de coordenada menor.'))
        scale=self.length/100. if self.mm else 1.
        for w,p in zip(self.fields,self.percent):
            old=w.blockSignals(True)
            try:
                w.setSuffix(' mm' if self.mm else ' %')
                w.setDecimals(min(9,max(4,4-int(math.floor(math.log10(max(self.length,1e-9)))))) if self.mm else 6)
                w.setRange(self.limits[0]*scale,self.limits[1]*scale)
                w.setSingleStep(1.)
                w.setValue(p*scale)
            finally:w.blockSignals(old)
    def change_units(self,index):
        self.drag=None;self.mm=index==1;self.sync()
    def changed(self,i,value):
        if self.mm and self.length<=0:return
        p=value*100./self.length if self.mm else value
        self.percent[i]=max(self.limits[0],min(self.limits[1],p))
        self.panel.redraw()
    def activate(self):
        self.view=self.panel.view
        self.status=self.panel.status
        self.layer=coin.SoSeparator();self.panel.root.addChild(self.layer)
        for event,callback in ((coin.SoMouseButtonEvent,self.mouse),(coin.SoLocation2Event,self.motion)):
            kind=event.getClassTypeId();self.callbacks.append((kind,self.view.addEventCallbackPivy(kind,callback)))
        from freeform_tools_drag_guard import install
        install(self)
        self.timer=QtCore.QTimer(self.panel.form);self.timer.setInterval(150)
        self.timer.timeout.connect(self.refresh);self.timer.start()
    def refresh(self):
        if self.closed or self.layer is None:return
        try:key=(str(self.view.getCamera()),tuple(self.view.getSize()))
        except Exception:return
        if key!=self.view_key:
            self.drag=None;self.draw(sync=False)
    def draw(self,sync=True):
        if self.layer is None:return
        if sync:self.sync()
        self.layer.removeAllChildren();self.handles=[]
        pick=coin.SoPickStyle();pick.style.setValue(coin.SoPickStyle.UNPICKABLE);self.layer.addChild(pick)
        light=coin.SoLightModel();light.model.setValue(coin.SoLightModel.BASE_COLOR);self.layer.addChild(light)
        top=coin.SoAnnotation();self.layer.addChild(top)
        base,direction,length=self.frame();base=tuple(base);direction=tuple(direction)
        axis=max(range(3),key=lambda i:abs(direction[i]))
        others=[i for i in range(3) if i!=axis]
        diag=math.sqrt(sum((hi-lo)**2 for lo,hi in self.bounds))
        pad=max(diag*.025,1e-8)
        for i,(p,c) in enumerate(zip(self.percent,COLORS)):
            level=base[axis]+direction[axis]*length*p/100.
            corners=[]
            for u,v in ((0,0),(1,0),(1,1),(0,1)):
                q=list(base);q[axis]=level
                for j,k in zip(others,(u,v)):
                    q[j]=self.bounds[j][k]+(pad if k else -pad)
                corners.append(tuple(q))
            self.panel.line(top,[vec(q) for q in corners+[corners[0]]],c,2)
            start=corners[0 if i==0 else 2]
            # Opposite corners and opposite-facing handles distinguish the two
            # planes even if their projections overlap.
            try:
                right=tup(self.view.getCameraOrientation().multVec(App.Vector(1,0,0)))
                size=screen_scale(lambda q:self.view.getPointOnScreen(vec(tuple(q))),start,right,max(diag*.15,1e-8),pixels=55.)
            except Exception:size=max(diag*.15,1e-8)
            sign=-1. if i==0 else 1.
            end=tuple(a+sign*b*size for a,b in zip(start,direction))
            self.panel.line(top,[vec(start),vec(end)],c,3)
            cube(self.panel,top,vec(end),size*.17,c)
            self.handles.append((i,start,end,direction,float(length)))
        try:self.view_key=(str(self.view.getCamera()),tuple(self.view.getSize()))
        except Exception:self.view_key=None
    def ray(self,p):
        a,b=self.view.projectPointToLine(int(p[0]),int(p[1]));return tup(a),tup(b)
    def mouse(self,cb):
        e=cb.getEvent()
        if e.getButton()!=coin.SoMouseButtonEvent.BUTTON1:return
        if e.getState()==coin.SoButtonEvent.UP:
            if self.drag is not None:self.drag=None;cb.setHandled()
            return
        if e.getState()!=coin.SoButtonEvent.DOWN:return
        try:
            p=e.getPosition().getValue();hits=[]
            for i,start,end,direction,length in self.handles:
                a=self.view.getPointOnScreen(vec(start));b=self.view.getPointOnScreen(vec(end))
                if math.dist(a,b)<14:continue
                dist,t=segment_distance(p,a,b)
                if dist>13 or not .1<=t<=1.2:continue
                ra,rb=self.ray(p);param=axis_parameter(start,direction,ra,rb)
                if param is not None:hits.append((dist,i,start,direction,length,param))
            if not hits:return
            _,i,start,direction,length,param=min(hits,key=lambda hit:hit[0])
            self.drag=(i,start,direction,length,param,self.percent[i]);cb.setHandled()
        except Exception as exc:report('Tirador axial: '+str(exc));self.drag=None
    def motion(self,cb):
        if self.drag is None:return
        try:
            i,origin,direction,length,start,initial=self.drag
            a,b=self.ray(cb.getEvent().getPosition().getValue())
            param=axis_parameter(origin,direction,a,b)
            if param is None or length<=0:return
            value=initial+100.*(param-start)/length
            low,high=self.limits
            gap=max(.000001,100.*1e-5/length)
            if i==0:high=min(high,self.percent[1]-gap)
            else:low=max(low,self.percent[0]+gap)
            if high<low:return
            self.percent[i]=max(low,min(high,value))
            self.sync();self.panel.redraw();cb.setHandled()
        except Exception as exc:report('Tirador axial: '+str(exc));self.drag=None
    def reset_drag(self,*args):
        self.drag=None;self.sync()
    def cleanup(self):
        self.closed=True;self.drag=None
        from freeform_tools_drag_guard import uninstall
        uninstall(self)
        if self.timer:self.timer.stop();self.timer=None
        for kind,token in self.callbacks:
            try:self.view.removeEventCallbackPivy(kind,token)
            except Exception:pass
        self.callbacks=[]
        if self.layer is not None:
            try:self.panel.root.removeChild(self.layer)
            except Exception:pass
            self.layer=None
