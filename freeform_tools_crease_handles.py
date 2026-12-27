"""Indicative radius arrows on selected CAD edges; no kernel fillet on motion."""
import math
import numpy as np
import FreeCAD as App
from pivy import coin
from PySide import QtCore
from freeform_tools_commands import vec,tup,report
from freeform_tools_math import axis_parameter,segment_distance
from freeform_tools_mesh_gizmo_view import screen_scale
from freeform_tools_crease_core import adjacent,variable_edge
from freeform_tools_crease_guide import frames as guide_frames
from freeform_tools_drag_guard import install,uninstall

COLORS=((.25,.78,1.),(1.,.65,.12))

def fallback_directions(cad,shape,index,variable):
    e=cad.edges(shape)[index];faces=adjacent(cad,shape,e)
    result=[]
    for i,t in enumerate((.1,.9) if variable else (.5,)):
        p,q,r=cad.edge_samples(e,[t-.001,t,t+.001])
        tangent=r-p;tangent/=np.linalg.norm(tangent)
        ns=[]
        for f in faces:
            try:
                uv=f.Surface.parameter(vec(q))
                n=np.array(cad.normal(f,*uv),float);n-=tangent*np.dot(tangent,n)
                if np.linalg.norm(n)>1e-10:ns.append(n/np.linalg.norm(n))
            except Exception:continue
        n=sum(ns,np.zeros(3))
        if np.linalg.norm(n)<1e-8:
            if ns:n=ns[0]
            else:n=np.cross(tangent,np.eye(3)[np.argmin(np.abs(tangent))])
        n/=np.linalg.norm(n)
        if np.isfinite(n).all() and np.isfinite(q).all():result.append((i,tuple(q),tuple(n),1.))
    return result

def directions(cad,shape,index,variable):
    """Use the same unit-radius tangent offsets as the immediate visual guide."""
    try:samples=guide_frames(cad,shape,index,vec,count=3)
    except Exception:samples=[]
    requested=((0,0),(1,2)) if variable else ((0,1),)
    result=[]
    fallback=None
    for i,k in requested:
        item=samples[k] if len(samples)==3 else None
        if item is not None:
            _,origin,x,y,_=item
            for offset in (x,y):
                scale=float(np.linalg.norm(offset))
                if np.isfinite(scale) and scale>1e-10:
                    result.append((i,tuple(origin),tuple(offset/scale),scale))
        if not any(frame[0]==i for frame in result):
            # Curved/singular supports that cannot supply a local guide
            # retain the former general-purpose drag direction.
            if fallback is None:fallback=fallback_directions(cad,shape,index,variable)
            result.extend(frame for frame in fallback if frame[0]==i)
    return result

class RadiusHandles:
    def __init__(self,panel):
        self.panel=panel;self.view=panel.view;self.status=panel.status
        self.closed=False;self.drag=None;self.layer=None;self.callbacks=[];self.handles=[];self.scales=[];self.timer=None
        self.key=None;self.frames=[];self.view_key=None
    def activate(self):
        self.layer=coin.SoSeparator();self.panel.root.addChild(self.layer)
        for event,fn in ((coin.SoMouseButtonEvent,self.mouse),(coin.SoLocation2Event,self.motion)):
            kind=event.getClassTypeId();self.callbacks.append((kind,self.view.addEventCallbackPivy(kind,fn)))
        install(self)
        self.timer=QtCore.QTimer(self.panel.form);self.timer.setInterval(150);self.timer.timeout.connect(self.refresh);self.timer.start()
    def refresh(self):
        if self.closed or self.layer is None:return
        try:
            k=(str(self.view.getCamera()),tuple(self.view.getSize()))
            if k!=self.view_key:self.drag=None;self.draw()
        except Exception:pass
    def draw(self):
        if self.layer is None:return
        self.layer.removeAllChildren();self.handles=[];self.scales=[]
        pick=coin.SoPickStyle();pick.style.setValue(coin.SoPickStyle.UNPICKABLE);self.layer.addChild(pick)
        light=coin.SoLightModel();light.model.setValue(coin.SoLightModel.BASE_COLOR);self.layer.addChild(light)
        top=coin.SoAnnotation();self.layer.addChild(top)
        try:self.view_key=(str(self.view.getCamera()),tuple(self.view.getSize()))
        except Exception:self.view_key=None
        p=self.panel
        try:selected,_=p.selected()
        except ValueError:return
        try:
            index=selected[0][0];variable=p.mode.currentIndex()==1
            if variable:
                if len(p.names)!=1 or not p.names[0].startswith('Edge') or len(selected)!=1:return
                try:variable_edge(p.cad,p.source,[index])
                except ValueError:return
            key=index,variable
            if key!=self.key:self.frames=directions(p.cad,p.source,index,variable);self.key=key
            diag=p.source.BoundBox.DiagonalLength
            # Prefer the rail with the largest projected extent, so one
            # variable-end arrow remains usable even in an axial view.
            def visibility(frame):
                _,origin,direction,_=frame
                try:
                    a=self.view.getPointOnScreen(vec(origin))
                    b=self.view.getPointOnScreen(vec(tuple(o+d*max(diag*.1,1e-7) for o,d in zip(origin,direction))))
                    return math.dist(a,b)
                except Exception:return 0.
            ordered=sorted(self.frames,key=lambda f:(f[0],-visibility(f)))
            seen=set()
            for i,origin,direction,scale in ordered:
                if variable and i in seen:continue
                seen.add(i)
                field=(p.radius,p.end_radius)[i];value=field.value()
                try:
                    right=tup(self.view.getCameraOrientation().multVec(App.Vector(1,0,0)))
                    size=screen_scale(lambda q:self.view.getPointOnScreen(vec(tuple(q))),origin,right,max(diag*.1,1e-7),pixels=45.)
                except Exception:size=max(diag*.1,1e-7)
                # The arrow tip follows the requested tangent offset without
                # saturation. A short screen-sized extension keeps the head
                # clickable at tiny radii and just outside the preview rail.
                length=value*scale+.40*size
                end=tuple(a+b*length for a,b in zip(origin,direction));c=COLORS[i]
                p.line(top,[vec(origin),vec(end)],c,3)
                sep=coin.SoSeparator();p.color(sep,c)
                center=tuple(a-b*.12*size for a,b in zip(end,direction))
                trans=coin.SoTranslation();trans.translation.setValue(*center);sep.addChild(trans)
                rot=coin.SoRotation();rotation=App.Rotation(App.Vector(0,1,0),vec(direction))
                rot.rotation.setValue(coin.SbVec3f(*tup(rotation.Axis)),float(rotation.Angle));sep.addChild(rot)
                cone=coin.SoCone();cone.height.setValue(.24*size);cone.bottomRadius.setValue(.09*size);sep.addChild(cone);top.addChild(sep)
                self.handles.append((i,origin,end,direction));self.scales.append(scale)
        except Exception as exc:report('Tirador de radio: '+str(exc))
        try:self.view_key=(str(self.view.getCamera()),tuple(self.view.getSize()))
        except Exception:self.view_key=None
    def ray(self,p):
        a,b=self.view.projectPointToLine(int(p[0]),int(p[1]));return tup(a),tup(b)
    def mouse(self,cb):
        e=cb.getEvent()
        if e.getButton()!=coin.SoMouseButtonEvent.BUTTON1:return
        if e.getState()==coin.SoButtonEvent.UP:
            if self.drag is not None:self.drag=None;self.panel.live.stopped_drag();cb.setHandled()
            return
        if e.getState()!=coin.SoButtonEvent.DOWN or self.panel.searching:return
        try:
            p=e.getPosition().getValue();hits=[]
            for (i,origin,end,direction),scale in zip(self.handles,self.scales):
                a,b=(self.view.getPointOnScreen(vec(q)) for q in (origin,end))
                if math.dist(a,b)<8:continue
                dist,t=segment_distance(p,a,b)
                if dist>13 or not .1<=t<=1.2:continue
                v=axis_parameter(origin,direction,*self.ray(p))
                if v is not None:hits.append((dist,math.dist(p,b),i,origin,direction,v,scale))
            if hits:
                _,_,i,origin,direction,v,scale=min(hits,key=lambda h:(h[0],h[1]))
                self.drag=(i,origin,direction,v,(self.panel.radius,self.panel.end_radius)[i].value(),scale);cb.setHandled()
        except Exception as exc:report('Tirador de radio: '+str(exc));self.drag=None
    def motion(self,cb):
        if self.drag is None:return
        try:
            i,origin,direction,start,initial,scale=self.drag
            v=axis_parameter(origin,direction,*self.ray(cb.getEvent().getPosition().getValue()))
            if v is not None:
                field=(self.panel.radius,self.panel.end_radius)[i]
                field.setValue(max(field.minimum(),min(field.maximum(),initial+(v-start)/scale)));cb.setHandled()
        except Exception as exc:report('Tirador de radio: '+str(exc));self.drag=None
    def snap_feedback(self):
        self.panel.live.stopped_drag();return True
    def cleanup(self):
        self.closed=True;self.drag=None;uninstall(self)
        if self.timer:self.timer.stop();self.timer=None
        for kind,token in self.callbacks:
            try:self.view.removeEventCallbackPivy(kind,token)
            except Exception:pass
        self.callbacks=[]
        if self.layer is not None:
            try:self.panel.root.removeChild(self.layer)
            except Exception:pass
            self.layer=None
