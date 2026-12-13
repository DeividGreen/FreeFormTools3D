"""Shared restriction task panel; geometric logic is GUI-independent."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import FreeCADGui as Gui
from freeform_tools_commands import QtWidgets,message
from freeform_tools_constraints import parse_names,axis_name,split_name
from freeform_tools_constraints_object import items,make_mask

class RestrictionPanel:
    def __init__(self,owner,shape,layout,names=(),width=None,reference_only=False):
        self.owner=owner;self.shape=shape;self.names=parse_names(' '.join(names));self.reference_only=reference_only
        self.group=QtWidgets.QGroupBox(_fftr('Restricciones geométricas (experimental)'));l=QtWidgets.QVBoxLayout(self.group)
        note=QtWidgets.QLabel(_fftr('Fija coordenadas en ejes globales XYZ de cada elemento. Selecciona en el visor con Ctrl, elige los ejes y pulsa Añadir. Ej.: Face3:Z fija solo Z; Edge2:XY fija X e Y; Vertex1 fija XYZ. La transición reduce el desplazamiento cerca de la región. Para cambiar ejes ya añadidos, edita la lista y pulsa Aplicar lista. Añadir de nuevo acumula ejes. En caras curvas puede proteger una zona mayor.'));note.setWordWrap(True);l.addWidget(note);self.group.setToolTip(_fftr(note.text()));note.hide()
        if reference_only:
            note=QtWidgets.QLabel(_fftr('Jaula reeditada: los nombres corresponden a su BRep base, no a la geometría deformada. Usa los identificadores originales.'));note.setWordWrap(True);l.addWidget(note)
        self.pick=QtWidgets.QCheckBox(_fftr('Seleccionar elementos fijos en el visor (pausa manipuladores)'));self.pick.setEnabled(not reference_only);self.pick.toggled.connect(self.pick_changed);l.addWidget(self.pick)
        axes_row=QtWidgets.QHBoxLayout();axes_row.addWidget(QtWidgets.QLabel(_fftr('Ejes fijos al añadir:')));self.axis_checks=[]
        for a in 'XYZ':
            w=QtWidgets.QCheckBox(_fftr(a));w.setChecked(True);w.setEnabled(not reference_only);w.setToolTip(_fftr('Bloquear el eje global '+a+' en los elementos que se añadan.'));axes_row.addWidget(w);self.axis_checks.append(w)
        l.addLayout(axes_row)
        self.entry=QtWidgets.QLineEdit(', '.join(self.names));self.entry.setPlaceholderText(_fftr('Vertex1, Edge2:XY, Face3:Z'));l.addWidget(self.entry)
        row=QtWidgets.QHBoxLayout();self.capture=QtWidgets.QPushButton(_fftr('Añadir selección'));self.capture.setEnabled(not reference_only);row.addWidget(self.capture);b=QtWidgets.QPushButton(_fftr('Aplicar lista'));row.addWidget(b);clear=QtWidgets.QPushButton(_fftr('Liberar todos'));row.addWidget(clear);l.addLayout(row)
        form=QtWidgets.QFormLayout();self.width=QtWidgets.QDoubleSpinBox();self.width.setDecimals(5);self.width.setRange(.00001,1e8);self.width.setSuffix(' mm');self.width.setKeyboardTracking(False);self.width.setValue(width if width and width>0 else max(.001,shape.BoundBox.DiagonalLength*.2));form.addRow(_fftr('Transición suave'),self.width);l.addLayout(form)
        self.label=QtWidgets.QLabel();self.label.setWordWrap(True);l.addWidget(self.label);layout.addWidget(self.group)
        self.mask=make_mask(shape,self.names,self.width.value());self.update_label()
        self.capture.clicked.connect(self.add);b.clicked.connect(self.apply);clear.clicked.connect(self.clear);self.width.valueChanged.connect(self.change_width)
    def pick_changed(self,enabled):
        if enabled:
            self.owner.drag=None
            if hasattr(self.owner,'box_select'):self.owner.box_select.setChecked(False)
            Gui.Selection.clearSelection()
    def update_label(self):
        partial=sum(split_name(n)[1]!='XYZ' for n in self.names)
        self.label.setText(_fftr('%d elementos: %d completos (morado), %d parciales (verde). Los ejes de cada uno figuran en la lista.'%(len(self.names),len(self.names)-partial,partial)))
    def commit(self,names):
        names=parse_names(' '.join(names));mask=make_mask(self.shape,names,self.width.value());self.names=tuple(names);self.mask=mask;self.entry.setText(', '.join(self.names));self.update_label();self.owner.restrictions_changed()
    def apply(self,*args):
        try:self.commit(parse_names(self.entry.text()));self.pick.setChecked(False)
        except Exception as exc:message(exc)
    def clear(self,*args):self.commit(());self.pick.setChecked(False)
    def change_width(self,*args):self.commit(self.names)
    def add(self,*args):
        try:
            names=[n for s in Gui.Selection.getSelectionEx() if s.Object==self.owner.obj for n in s.SubElementNames]
            if not names:raise ValueError('Selecciona uno o varios elementos del sólido original en el visor.')
            axes=''.join(a for a,w in zip('XYZ',self.axis_checks) if w.isChecked())
            self.commit(parse_names(' '.join((*self.names,*(axis_name(n,axes) for n in names)))));Gui.Selection.clearSelection();self.pick.setChecked(False)
        except Exception as exc:message(exc)
    def key(self):
        if parse_names(self.entry.text())!=self.names:raise ValueError('Hay cambios en la lista de restricciones. Pulsa Aplicar lista antes de validar.')
        return self.names,self.width.value()
    def draw(self,parent):
        for name,e in items(self.shape,self.names):
            color=(.9,.25,.95) if split_name(name)[1]=='XYZ' else (.15,.9,.45)
            if name.startswith('Vertex'):self.owner.sphere(parent,e.Point,max(self.owner.scale*.05,1e-6),color)
            else:
                for edge in ([e] if name.startswith('Edge') else e.Edges):self.owner.line(parent,edge.discretize(Number=33),color,3)
