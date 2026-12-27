"""FFD-only protection selection. The shared UV restriction panel is unchanged."""
import FreeCADGui as Gui
from freeform_tools_commands import QtWidgets,QtCore,message,vec
from freeform_tools_i18n import text as tr,texts
from freeform_tools_constraints import parse_names,split_name,axis_name
from freeform_tools_constraints_object import items,make_mask
from freeform_tools_cage_rigid import parse_groups,serialize,merged_boxes,RigidField
from freeform_tools_cage_rigid_object import boxes,connected_groups

class ElementPanel:
    def __init__(self,owner,shape,layout,names,width,reference_only,moving,profile=False):
        self.owner=owner;self.shape=shape;self.moving=moving;self.reference_only=reference_only;self.profile=profile
        self.names=serialize(parse_groups(';'.join(names))) if moving else parse_names(' '.join(names))
        self.diagonal=float(shape.BoundBox.DiagonalLength)
        self.group=QtWidgets.QWidget();l=QtWidgets.QVBoxLayout(self.group);l.setContentsMargins(0,0,0,0)
        self.pick=QtWidgets.QCheckBox(tr('Seleccionar elementos en el visor'));self.pick.setEnabled(not reference_only);l.addWidget(self.pick);self.pick.toggled.connect(self.pick_changed)
        self.pick.setToolTip(tr('Clic izquierdo añade; clic derecho elimina. Desactiva para mover la jaula.'))
        if reference_only:
            note=QtWidgets.QLabel(tr('Jaula reeditada: identificadores del BRep base.'));note.setWordWrap(True);l.addWidget(note)
        if not moving:
            row=QtWidgets.QHBoxLayout();row.addWidget(QtWidgets.QLabel(tr('Ejes bloqueados al añadir:')));self.axis_checks=[]
            for a in 'XYZ':
                w=QtWidgets.QCheckBox(a);w.setChecked(True);w.setToolTip(tr('Bloquear el eje global '+a+' en los elementos que se añadan.'));row.addWidget(w);self.axis_checks.append(w)
            l.addLayout(row)
        self.list=QtWidgets.QListWidget();self.list.setMaximumHeight(100);l.addWidget(self.list)
        self.list.setToolTip(tr('Clic derecho sobre un elemento de la lista para eliminarlo.'))
        self.list.setContextMenuPolicy(QtCore.Qt.CustomContextMenu);self.list.customContextMenuRequested.connect(self.remove_list)
        if reference_only:
            self.entry=QtWidgets.QLineEdit();self.entry.setPlaceholderText(tr('Face1, Edge2… (Intro para añadir)'));l.addWidget(self.entry);self.entry.returnPressed.connect(self.manual_add)
        b=QtWidgets.QPushButton(tr('Liberar todos'));b.clicked.connect(self.clear);b.setToolTip(tr('Elimina todos los elementos protegidos.'));l.addWidget(b)
        f=QtWidgets.QFormLayout();self.width=QtWidgets.QDoubleSpinBox();self.width.setDecimals(5)
        # Keep legacy persisted values, even if larger than the new default maximum.
        self.width.setRange(.00001,max(.00001,2*self.diagonal,width or 0.));self.width.setSuffix(' mm');self.width.setKeyboardTracking(False);self.width.setValue(width if width and width>0 else max(.00001,self.diagonal*.2))
        self.width.setToolTip(tr('Distancia de transición. Los valores altos distribuyen la deformación; con dos regiones separadas se favorece la conservación de la sección.'))
        if not moving:self.width.setToolTip(tr('Distancia en la que disminuye el bloqueo de los elementos.'))
        f.addRow(tr('Transición suave'),self.width);l.addLayout(f)
        self.label=QtWidgets.QLabel();self.label.setWordWrap(True);l.addWidget(self.label);layout.addWidget(self.group)
        self.refresh();self.width.valueChanged.connect(self.change_width)
    def flat(self):
        return tuple(dict.fromkeys(n for g in parse_groups(';'.join(self.names)) for n in g)) if self.moving else tuple(split_name(n)[0] for n in self.names)
    def refresh(self):
        if self.moving:self.boxes=boxes(self.shape,parse_groups(';'.join(self.names)))
        else:self.mask=make_mask(self.shape,self.names,self.width.value())
        self.list.clear()
        for n in self.flat() if self.moving else self.names:self.list.addItem(n)
        self.label.setText(tr('%d elementos protegidos')%len(self.flat()))
        if self.moving and len(merged_boxes(self.boxes))<len(self.names):
            self.label.setText(self.label.text()+' · '+tr('Las envolventes que se tocan se moverán juntas.'))
    def changed(self):
        self.refresh();self.owner.restrictions_changed()
    def change_width(self,*args):
        if self.moving:self.profile=True
        self.changed()
    def pick_changed(self,on):
        if on:
            self.owner.drag=None;self.owner.box_select.setChecked(False);Gui.Selection.clearSelection()
    def select_element(self,token,remove=False):
        name,explicit_axes=split_name(token);items(self.shape,(name,))
        if self.moving:
            current=list(self.flat())
            if remove:
                if name not in current:return
                current.remove(name)
            else:
                if name in current:return
                current.append(name)
            # Preserve previously saved sets unless the user changes selection.
            self.names=serialize(connected_groups(self.shape,current))
        else:
            if remove:self.names=tuple(n for n in self.names if split_name(n)[0]!=name)
            else:
                axes=explicit_axes if ':' in token else ''.join(a for a,w in zip('XYZ',self.axis_checks) if w.isChecked())
                self.names=parse_names(' '.join((*self.names,axis_name(name,axes))))
        self.changed()
    def remove_list(self,pos):
        item=self.list.itemAt(pos)
        if item:self.select_element(item.text(),True)
    def manual_add(self):
        try:
            tokens=self.entry.text().replace(',',' ').replace(';',' ').split()
            for token in tokens:self.select_element(token)
            self.entry.clear()
        except Exception as exc:message(exc)
    def clear(self,*args):
        self.names=();self.changed()
    def draw(self,parent,field=None):
        import numpy as np
        colors=((1.,.53,.1),(.2,.8,1.),(.95,.3,.85),(.3,.95,.6))
        groups=parse_groups(';'.join(self.names)) if self.moving else (self.names,)
        for i,group in enumerate(groups):
            for name,e in items(self.shape,group):
                color=colors[i%len(colors)] if self.moving else ((.9,.25,.95) if split_name(name)[1]=='XYZ' else (.15,.9,.45))
                if name.startswith('Vertex'):
                    q=field(np.array([[e.Point.x,e.Point.y,e.Point.z]]))[0] if field else (e.Point.x,e.Point.y,e.Point.z)
                    self.owner.sphere(parent,vec(tuple(q)),max(self.owner.scale*.05,1e-6),color)
                else:
                    for edge in ([e] if name.startswith('Edge') else e.Edges):
                        p=np.array([(v.x,v.y,v.z) for v in edge.discretize(Number=33)])
                        q=field(p) if field else p
                        self.owner.line(parent,[vec(tuple(v)) for v in q],color,3)

class ProtectionPanel:
    def __init__(self,owner,shape,layout,names,width,reference_only,groups,profile=True):
        self.owner=owner;self.shape=shape
        heading=QtWidgets.QGroupBox(tr('Protección de elementos'));l=QtWidgets.QVBoxLayout(heading);layout.addWidget(heading)
        self.mode=QtWidgets.QComboBox();self.mode.addItems(texts(['Preservar geometría','Bloquear posición']))
        for i,tip in enumerate(['Permite desplazar y girar sin deformar los elementos.','Impide el desplazamiento en los ejes seleccionados.']):
            self.mode.setItemData(i,tr(tip),QtCore.Qt.ToolTipRole)
        l.addWidget(self.mode)
        self.rigid=ElementPanel(owner,shape,l,groups,width,reference_only,True,profile)
        self.fixed=ElementPanel(owner,shape,l,names,width,reference_only,False)
        self.mode.setCurrentIndex(1 if names and not groups else 0);self.show_active();self.mode.currentIndexChanged.connect(self.changed)
    @property
    def moving(self):return self.mode.currentIndex()==0
    @property
    def active(self):return self.rigid if self.moving else self.fixed
    @property
    def names(self):return self.active.names
    @property
    def width(self):return self.active.width
    @property
    def pick(self):return self.active.pick
    def show_active(self):
        self.fixed.group.setVisible(not self.moving);self.rigid.group.setVisible(self.moving)
    def changed(self,*args):
        self.fixed.pick.setChecked(False);self.rigid.pick.setChecked(False);self.show_active();self.owner.restrictions_changed()
    def hit(self,pos,remove=False):
        try:
            info=self.owner.view.getObjectInfo(tuple(map(int,pos)))
            if not info or info.get('Document')!=self.owner.doc.Name or info.get('Object')!=self.owner.obj.Name:return
            component=info.get('Component','')
            if not component:return
            self.active.select_element(component,remove)
        except Exception as exc:message(exc)
    def key(self):
        if self.moving:return (),self.width.value(),self.rigid.names,self.rigid.profile
        return self.fixed.names,self.width.value(),(),False
    def field(self,base):
        if not self.names:return base
        return RigidField(base,self.rigid.boxes,self.width.value(),self.rigid.diagonal if self.rigid.profile else None) if self.moving else self.fixed.mask.wrap(base)
    def draw(self,parent,field=None):
        self.active.draw(parent,field if self.moving else None)
