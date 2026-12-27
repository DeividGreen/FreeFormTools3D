"""Lightweight guide during interaction; actual CAD only on explicit validation."""
import time
from pivy import coin
from PySide import QtCore
from freeform_tools_commands import tup,vec
from freeform_tools_crease_guide import frames,paths,clipped_paths
from freeform_tools_crease_overlay import generated_faces
from freeform_tools_i18n import text as tr

class LiveFilletPreview:
    def __init__(self,panel):
        self.panel=panel;self.layer=None;self.key=None;self.hidden=False
        self.original_visibility=None;self.delay=25;self.slow=False;self.finished=False
        self.frame_key=None;self.frames={}
        self.timer=QtCore.QTimer(panel.form);self.timer.setSingleShot(True);self.timer.timeout.connect(self.run)
        self.probe_timer=QtCore.QTimer(panel.form);self.probe_timer.setSingleShot(True);self.probe_timer.timeout.connect(self.probe)
        self.probe_key=None;self.probe_delay=160;self.probe_state=None;self.ids=[]
    def activate(self):
        self.layer=coin.SoSeparator();self.panel.root.addChild(self.layer)
    def requested(self):
        p=self.panel
        if self.finished or self.layer is None or p.closed or p.searching or not p.live_preview.isChecked():return
        if not self.timer.isActive():self.timer.start(self.delay)
    def restore(self):
        if self.hidden:
            try:self.panel.obj.ViewObject.Visibility=self.original_visibility
            except Exception:pass
            self.hidden=False
    def clear(self):
        self.timer.stop();self.probe_timer.stop();self.key=None;self.probe_key=None;self.probe_state=None
        if self.layer is not None:self.layer.removeAllChildren()
        self.restore()
    def stopped_drag(self):
        self.slow=False;self.requested()
        if self.panel.live_preview.isChecked() and not self.panel.closed:self.probe_timer.start(100)
    def show(self,shape):
        if self.layer is None:return
        self.probe_timer.stop();self.layer.removeAllChildren()
        try:
            d=max(1e-5,self.panel.source.BoundBox.DiagonalLength*.0015)
            vertices,triangles=shape.tessellate(d)
            if not triangles or len(triangles)>150000:raise ValueError('preview budget')
            pick=coin.SoPickStyle();pick.style.setValue(coin.SoPickStyle.UNPICKABLE);self.layer.addChild(pick)
            light=coin.SoLightModel();light.model.setValue(coin.SoLightModel.PHONG);self.layer.addChild(light)
            mat=coin.SoMaterial();mat.diffuseColor.setValue(.65,.77,.82);self.layer.addChild(mat)
            hints=coin.SoShapeHints();hints.vertexOrdering.setValue(coin.SoShapeHints.COUNTERCLOCKWISE);hints.creaseAngle.setValue(.45);self.layer.addChild(hints)
            coords=coin.SoCoordinate3();pts=[tup(v) for v in vertices];coords.point.setValues(0,len(pts),pts);self.layer.addChild(coords)
            face=coin.SoIndexedFaceSet();ids=[int(i) for t in triangles for i in (*t,-1)];face.coordIndex.setValues(0,len(ids),ids);self.layer.addChild(face)
            try:
                vo=self.panel.obj.ViewObject
                if not self.hidden:self.original_visibility=bool(vo.Visibility);vo.Visibility=False;self.hidden=True
            except Exception:pass
        except Exception:
            self.layer.removeAllChildren();self.restore()
            pick=coin.SoPickStyle();pick.style.setValue(coin.SoPickStyle.UNPICKABLE);self.layer.addChild(pick)
            top=coin.SoAnnotation();self.layer.addChild(top)
            for e in shape.Edges:
                try:self.panel.line(top,e.discretize(Number=25),(.25,.85,.95),2)
                except Exception:continue
    def guide(self,a,b,color,clip=False):
        p=self.panel;self.layer.removeAllChildren();self.restore()
        pick=coin.SoPickStyle();pick.style.setValue(coin.SoPickStyle.UNPICKABLE);self.layer.addChild(pick)
        light=coin.SoLightModel();light.model.setValue(coin.SoLightModel.BASE_COLOR);self.layer.addChild(light)
        top=coin.SoAnnotation();self.layer.addChild(top)
        shown=0
        for i in self.ids:
            guide=clipped_paths(p.cad,p.source,i,self.frames[i],a,b,vec) if clip else paths(self.frames[i],a,b)
            if not guide and clip:guide=paths(self.frames[i],a,b)
            for line in guide:p.line(top,[vec(q) for q in line],color,2)
            if guide:shown+=1
        return shown
    def run(self):
        p=self.panel
        if self.finished or p.closed or p.searching or not p.live_preview.isChecked():return
        a,t,_,b,_,_=p.values();key=(a,t,b)
        if self.key==key:return
        if p.cache is not None and p.cache[0]==p.values():return
        self.key=key
        try:
            selected,_=p.selected();ids=[i for i,_ in selected]
            if b is not None:
                from freeform_tools_crease_core import variable_edge
                if len(p.names)!=1 or not p.names[0].startswith('Edge'):raise ValueError('selection')
                variable_edge(p.cad,p.source,ids)
            if self.frame_key!=tuple(ids):
                self.frames={i:frames(p.cad,p.source,i,vec) for i in ids};self.frame_key=tuple(ids)
            self.ids=ids
            self.guide(a,b,(.85,.35,1.))
            deferred=p.handles.drag is not None and (self.slow or len(ids)>16)
            p.status.setText(tr('Guía provisional; comprobación al soltar.' if deferred else 'Guía provisional; comprobando el radio…'))
            if not deferred and not self.probe_timer.isActive():self.probe_timer.start(self.probe_delay)
        except Exception:
            self.clear();self.key=key
            p.status.setText(tr('No se puede dibujar la guía local. Comprueba el CAD.'))
    def overlay(self,faces):
        p=self.panel
        # Build just the generated patches, never the whole solid.
        patches=[]
        for f in faces:
            try:
                pts,tri=f.tessellate(max(1e-5,p.source.BoundBox.DiagonalLength*.002))
                if pts and tri:patches.append((f,pts,tri))
            except Exception:continue
        if not patches or sum(len(x[2]) for x in patches)>50000:return False
        self.layer.removeAllChildren();self.restore()
        pick=coin.SoPickStyle();pick.style.setValue(coin.SoPickStyle.UNPICKABLE);self.layer.addChild(pick)
        top=coin.SoAnnotation();self.layer.addChild(top)
        for f,pts,tri in patches:
            patch=coin.SoSeparator();top.addChild(patch)
            mat=coin.SoMaterial();mat.diffuseColor.setValue(.82,.31,.95);mat.transparency.setValue(.62);patch.addChild(mat)
            coords=coin.SoCoordinate3();coords.point.setValues(0,len(pts),[tup(v) for v in pts]);patch.addChild(coords)
            node=coin.SoIndexedFaceSet();ids=[int(i) for t in tri for i in (*t,-1)];node.coordIndex.setValues(0,len(ids),ids);patch.addChild(node)
            for e in f.Edges:
                try:p.line(top,e.discretize(Number=30),(.85,.35,1.),2)
                except Exception:pass
        return True
    def probe(self):
        p=self.panel
        if self.finished or p.closed or p.searching or not p.live_preview.isChecked():return
        if p.cache is not None and p.cache[0]==p.values():return
        if p.handles.drag is not None and (self.slow or len(self.ids)>16):return
        a,t,_,b,_,_=p.values();key=(a,t,b)
        if self.key!=key:self.run()
        if self.key!=key or not self.ids or self.probe_key==key:return
        self.probe_key=key;started=time.monotonic()
        try:
            selected,_=p.selected();ids=[i for i,_ in selected]
            if b is not None:
                from freeform_tools_crease_core import variable_edge
                if len(p.names)!=1 or not p.names[0].startswith('Edge'):return
                variable_edge(p.cad,p.source,ids)
                candidate=p.cad.fillet_variable(p.source,ids[0],a,b)
            else:candidate=p.cad.fillet(p.source,ids,a)
            p.cad.basic(candidate)
        except Exception:
            self.probe_state='failed'
            try:self.guide(a,b,(1.,.12,.15),clip=True)
            except Exception:self.guide(a,b,(1.,.12,.15))
            p.status.setText(tr('Radio no compatible en la comprobación provisional.'))
        else:
            self.probe_state='ok'
            try:self.overlay(list(generated_faces(p.source,candidate)))
            except Exception:pass
            p.status.setText(tr('Radio provisional compatible. Validación BOP pendiente.'))
        duration=time.monotonic()-started
        self.probe_delay=max(160,min(1250,int(duration*2000)))
        if duration>.35:self.slow=True
    def cleanup(self):
        self.finished=True;self.clear()
        if self.layer is not None:
            try:self.panel.root.removeChild(self.layer)
            except Exception:pass
            self.layer=None
