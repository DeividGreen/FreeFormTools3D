"""Independent protected bend plane editor; no native BRep work while dragging."""
import math
import numpy as np
from pivy import coin
from freeform_tools_commands import QtWidgets, MovePanel, vec, tup, report
from freeform_tools_i18n import text as tr,texts as trs
from freeform_tools_bend_core import transverse_axes
from freeform_tools_bend_free import unit,inward
from freeform_tools_gizmo_math import ring_points,ring_hit,radial,signed_increment
from freeform_tools_math import axis_parameter
from freeform_tools_drag_guard import install,uninstall
from freeform_tools_gizmo import cube

COLORS=((.25,.8,1.),(1.,.72,.12))


class FreePlaneControls:
    def __init__(self,panel,layout):
        self.panel=panel;self.poses=None;self.drag=None;self.closed=True;self.handles=[]
        self.group=QtWidgets.QWidget();row=QtWidgets.QFormLayout(self.group);row.setContentsMargins(0,0,0,0)
        layout.addWidget(self.group);self.group.hide()
        self.active=QtWidgets.QComboBox();self.active.addItems(trs(['Plano azul (inicio)','Plano naranja (final)']))
        row.addRow(tr('Plano activo'),self.active)
        self.xyz=[MovePanel.spin(-1e12,1e12,0,' mm',6,1) for _ in range(3)]
        # A horizontal row of three wide spinboxes forced the task panel to
        # exceed its available width (Z and face-align button disappeared).
        for label,w in zip(('Centro X','Centro Y','Centro Z'),self.xyz):
            row.addRow(tr(label),w)
        self.az=MovePanel.spin(-180,180,0,' °',3,5);self.el=MovePanel.spin(-90,90,0,' °',3,5)
        row.addRow(tr('Azimut de la normal'),self.az);row.addRow(tr('Elevación de la normal'),self.el)
        self.offset=MovePanel.spin(-1e9,1e9,1,' mm',4,1)
        row.addRow(tr('Desplazamiento normal'),self.offset)
        go=QtWidgets.QPushButton(tr('Desplazar'));go.clicked.connect(self.shift);row.addRow(go)
        if not getattr(panel,'mesh_input',False):
            self.face=QtWidgets.QComboBox();self.planar=[]
            import Part
            for i,f in enumerate(panel.source.Faces,1):
                if isinstance(f.Surface,Part.Plane):
                    self.planar.append((np.asarray(tup(f.CenterOfMass)),np.asarray(tup(f.Surface.Axis))))
                    self.face.addItem('Face%d'%i,i)
            align=QtWidgets.QPushButton(tr('Alinear con cara'));align.clicked.connect(self.align)
            align.setEnabled(bool(self.planar));self.face.setEnabled(bool(self.planar))
            row.addRow(tr('Cara plana'),self.face);row.addRow(align)
            pick=QtWidgets.QPushButton(tr('Usar cara seleccionada'));pick.clicked.connect(self.pick_face);row.addRow(pick)
        reset=QtWidgets.QPushButton(tr('Restablecer planos'));reset.clicked.connect(self.reset);row.addRow(reset)
        hint=QtWidgets.QLabel(tr('Selecciona el plano activo. Arrastra su cubo para desplazarlo y los aros para rotarlo. Desplazamiento positivo hacia el otro plano.' if getattr(panel,'mesh_input',False) else 'Selecciona el plano activo. Arrastra su cubo para desplazarlo y los aros para rotarlo. Desplazamiento positivo hacia el otro plano. Tras alinear con una cara extrema, desplaza el plano hacia el interior.'));hint.setWordWrap(True);row.addRow(hint);hint.hide()
        self.active.currentIndexChanged.connect(self.select)
        for w in self.xyz:w.valueChanged.connect(self.change_center)
        for w in (self.az,self.el):w.valueChanged.connect(self.change_normal)
    @property
    def status(self):return self.panel.status
    def index(self):return self.active.currentIndex() ^ int(self.panel.reverse.isChecked())
    def initialize(self):
        if self.poses is not None:return
        base,a,length=self.panel.section_frame();lo,hi=self.panel.sections.values()
        poses=[[base+a*length*p/100.,a.copy()] for p in (lo,hi)]
        # Center each plane on the sampled section, not the global bounding box.
        if self.panel.tri is not None:
            from freeform_tools_mesh_ffd import edge_data
            p,faces=self.panel.tri;_,edges,_,_=edge_data(faces)
            for pose in poses:
                c,n=pose;d=(p-c)@n;x,y=d[edges].T
                m=(x*y<0);e=edges[m]
                q=p[e[:,0]]+(x[m]/(x[m]-y[m]))[:,None]*(p[e[:,1]]-p[e[:,0]])
                on=p[np.abs(d)<1e-8*max(1.,self.panel.diag)]
                q=np.concatenate((q,on))
                if len(q):
                    u,v=transverse_axes(n);x=(q-c)@u;y=(q-c)@v
                    pose[0]=c+u*(x.min()+x.max())*.5+v*(y.min()+y.max())*.5
        self.poses=poses[::-1] if self.panel.reverse.isChecked() else poses
        self.sync()
    def ordered(self):
        self.initialize();return self.poses[::-1] if self.panel.reverse.isChecked() else self.poses
    def basis(self):
        self.initialize();a=unit(self.poses[1][0]-self.poses[0][0])
        seed=transverse_axes(self.panel.frames[self.panel.axis.currentIndex()][1])[0]
        u=seed-np.dot(seed,a)*a
        if np.linalg.norm(u)<1e-8:u=transverse_axes(a)[0]
        u=unit(u);return a,u,np.cross(a,u)
    def pose(self):
        self.initialize();i=self.index();c,n=self.poses[i]
        return c,inward(c,self.poses[1-i][0],n)
    def sync(self):
        if self.poses is None:return
        c,n=self.pose()
        values=[*c,math.degrees(math.atan2(n[1],n[0])),math.degrees(math.asin(np.clip(n[2],-1,1)))]
        for w,x in zip(self.xyz+[self.az,self.el],values):
            old=w.blockSignals(True);w.setValue(float(x));w.blockSignals(old)
    def select(self,*args):self.drag=None;self.sync();self.panel.redraw()
    def changed(self):self.sync();self.panel.changed()
    def reset(self,*args):self.drag=None;self.poses=None;self.initialize();self.panel.changed()
    def change_center(self,*args):
        if self.poses is None:return
        self.poses[self.index()][0]=np.array([w.value() for w in self.xyz]);self.panel.changed()
    def change_normal(self,*args):
        if self.poses is None:return
        az,el=map(math.radians,(self.az.value(),self.el.value()))
        self.poses[self.index()][1]=np.array([math.cos(el)*math.cos(az),math.cos(el)*math.sin(az),math.sin(el)])
        self.panel.changed()
    def shift(self,*args):
        c,n=self.pose();self.poses[self.index()][0]=c+n*self.offset.value();self.changed()
    def align(self,*args):
        i=self.face.currentIndex()
        if i>=0:
            self.poses[self.index()]=[v.copy() for v in self.planar[i]];self.changed()
    def pick_face(self,*args):
        import FreeCADGui as Gui
        names=[name for s in Gui.Selection.getSelectionEx() if s.Object==self.panel.obj for name in s.SubElementNames]
        if len(names)==1 and names[0].startswith('Face'):
            try:i=self.face.findData(int(names[0][4:]))
            except ValueError:i=-1
            if i>=0:self.face.setCurrentIndex(i);self.align();Gui.Selection.clearSelection();return
        self.status.setText(tr('Selecciona una cara plana del sólido original (desactiva la vista sombreada si es necesario), o elígela en la lista.'))
    def commit(self):
        for w in self.xyz+[self.az,self.el]:w.interpretText()
    def activate(self):self.closed=False;install(self)
    def cleanup(self):self.closed=True;self.drag=None;uninstall(self)
    def draw(self,guide):
        self.handles=[];self.initialize();panel=self.panel;size=max(panel.diag*.18,1e-5)
        for i,((c,n),color) in enumerate(zip(self.ordered(),COLORS)):
            n=unit(n);u,v=transverse_axes(n)
            # Finite, visual rectangle. The real cutting plane is infinite.
            corners=[c+size*(x*u+y*v) for x,y in ((-1,-1),(1,-1),(1,1),(-1,1),(-1,-1))]
            panel.line(guide,[vec(q) for q in corners],color,2)
            if i!=self.active.currentIndex():continue
            c,n=self.pose();end=c+n*size*.85
            panel.line(guide,[vec(c),vec(end)],color,3);cube(panel,guide,vec(end),size*.16,color)
            self.handles.append(('move',c,n,end))
            for axis,col in zip((u,v),((.95,.35,.65),(.55,.65,1.))):
                points=ring_points(tuple(c),tuple(axis),size*.72)
                panel.line(guide,[vec(q) for q in points],col,2)
                self.handles.append(('rotate',c,axis,points))
    def mouse(self,cb):
        e=cb.getEvent()
        if e.getButton()!=coin.SoMouseButtonEvent.BUTTON1:return False
        if e.getState()==coin.SoButtonEvent.UP:
            if self.drag is not None:self.drag=None;cb.setHandled();return True
            return False
        if e.getState()!=coin.SoButtonEvent.DOWN:return False
        try:
            p=e.getPosition().getValue();ray=self.panel.ray(p);screen=lambda q:self.panel.view.getPointOnScreen(vec(q))
            hits=[]
            for kind,c,a,geometry in self.handles:
                if kind=='move':
                    d=math.dist(p,screen(geometry))
                    val=axis_parameter(tuple(c),tuple(a),*ray)
                else:
                    d=ring_hit(p,[screen(q) for q in geometry])
                    val=radial(*ray,tuple(c),tuple(a))
                if d<=12 and val is not None:hits.append((d,kind,c.copy(),a.copy(),val))
            if not hits:return False
            _,kind,c,a,val=min(hits,key=lambda h:h[0]);self.drag=(kind,c,a,val,self.pose()[1].copy())
            cb.setHandled();return True
        except Exception as exc:report(exc);self.drag=None;return False
    def motion(self,cb):
        if self.drag is None:return False
        try:
            kind,c,a,previous,n=self.drag;ray=self.panel.ray(cb.getEvent().getPosition().getValue())
            if kind=='move':
                val=axis_parameter(tuple(c),tuple(a),*ray)
                if val is None:return True
                self.poses[self.index()][0]=c+a*(val-previous)
            else:
                r=radial(*ray,tuple(c),tuple(a))
                if r is None:return True
                th=math.radians(signed_increment(previous,r,tuple(a)))
                n=unit(n*math.cos(th)+np.cross(a,n)*math.sin(th)+a*np.dot(a,n)*(1-math.cos(th)))
                self.poses[self.index()][1]=n;self.drag=(kind,c,a,r,n)
            self.changed();cb.setHandled();return True
        except Exception as exc:report(exc);self.drag=None;return False
