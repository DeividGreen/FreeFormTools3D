"""FreeCAD task panel for selective constant- and variable-radius CAD crease blends."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import os
import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin
import freeform_tools_commands as common
from freeform_tools_commands import QtWidgets, MovePanel, message, report
from freeform_tools_cap_panel import LocalPanel
from freeform_tools_general_edit_object import CAD as EditCAD
from freeform_tools_crease_core import selection, blend, variable_edge

class CAD(EditCAD):
    def fillet(self,s,ids,r):
        # Work on an independent copy; preserve the original document object.
        copy=s.copy()
        return copy.makeFillet(float(r),[copy.Edges[i] for i in ids])

    def fillet_variable(self,s,index,r1,r2):
        copy=s.copy()
        # FreeCAD 26.3 TopoShape.makeFillet(radius1, radius2, edgeList).
        # Do not silently fall back to a constant radius on older builds.
        try:return copy.makeFillet(float(r1),float(r2),[copy.Edges[index]])
        except TypeError as exc:raise ValueError('Esta versión de FreeCAD no admite makeFillet con dos radios: '+str(exc)) from exc

class CreasePanel(LocalPanel):
    suffix=' — Suavizado de crestas'
    def __init__(self,o,names):
        layout=self.setup(o,tuple(names),'Suavizado localizado de crestas CAD',
            'Redondeo tangencial de radio constante o variable entre dos extremos. Selecciona aristas o caras; se omiten las uniones ya tangentes según el umbral. El núcleo CAD puede prolongar el redondeo por cadenas tangentes y modificar las caras vecinas. Crea una copia independiente; validación BOP obligatoria.')
        self.names=tuple(names); self.cad=CAD()
        row=QtWidgets.QFormLayout()
        initial=max(.00001,min(5.,self.source.BoundBox.DiagonalLength*.025))
        self.radius=MovePanel.spin(.00001,1e6,initial,' mm',5,.1)
        self.threshold=MovePanel.spin(.1,90.,5.,' °',2,1.)
        self.mode=QtWidgets.QComboBox();self.mode.addItems(_fflist(['Radio constante','Radio variable (dos extremos)']));row.addRow(_fftr('Modo'),self.mode)
        self.end_radius=MovePanel.spin(.00001,1e6,max(.00001,initial*.5),' mm',5,.1)
        row.addRow(_fftr('Radio / radio inicial'),self.radius);row.addRow(_fftr('Radio final (variable)'),self.end_radius)
        row.addRow(_fftr('Umbral entre planos tangentes'),self.threshold);layout.addLayout(row)
        self.swap=QtWidgets.QPushButton(_fftr('Intercambiar radios de los extremos'));layout.addWidget(self.swap);self.swap.clicked.connect(self.swap_radii)
        self.adaptive=QtWidgets.QCheckBox(_fftr('Probar radios menores si falla (hasta 12,5 %)'));layout.addWidget(self.adaptive)
        self.extended=QtWidgets.QCheckBox(_fftr('Búsqueda extendida (hasta 1,5625 %; más lenta)'));layout.addWidget(self.extended)
        self.rebalance=QtWidgets.QCheckBox(_fftr('Reajustar extremo menor (puede aumentarlo)'));layout.addWidget(self.rebalance)
        self.rebalance.setToolTip(_fftr('Opcional: si falla el radio variable, prueba elevar el extremo menor al 5 o 10 % del mayor, sin cambiar este último en ese intento. Se muestran los dos radios reales antes de aceptar.'))
        self.rebalance.toggled.connect(self.redraw)
        self.fields=[self.radius,self.end_radius,self.threshold];self.finish(layout)
        self.mode.currentIndexChanged.connect(self.change_mode);self.adaptive.toggled.connect(self.change_mode);self.extended.toggled.connect(self.redraw)
        for w in self.fields:w.valueChanged.connect(self.redraw)
        self.change_mode()
        selection(self.cad,self.source,self.names,self.threshold.value())
    def change_mode(self,*args):
        variable=self.mode.currentIndex()==1
        self.end_radius.setEnabled(variable);self.swap.setEnabled(variable);self.extended.setEnabled(self.adaptive.isChecked());self.rebalance.setEnabled(variable and self.adaptive.isChecked());self.redraw()
    def swap_radii(self):
        a,b=self.radius.value(),self.end_radius.value();self.radius.setValue(b);self.end_radius.setValue(a)
    def values(self):return self.radius.value(),self.threshold.value(),self.adaptive.isChecked(),self.end_radius.value() if self.mode.currentIndex()==1 else None,self.extended.isChecked() and self.adaptive.isChecked(),self.rebalance.isChecked() and self.adaptive.isChecked() and self.mode.currentIndex()==1
    def redraw(self,*args):
        self.cache=None
        if self.closed or self.overlay is None:return
        self.overlay.removeAllChildren();pick=coin.SoPickStyle();pick.style.setValue(coin.SoPickStyle.UNPICKABLE);self.overlay.addChild(pick)
        light=coin.SoLightModel();light.model.setValue(coin.SoLightModel.BASE_COLOR);self.overlay.addChild(light)
        layer=coin.SoAnnotation();self.overlay.addChild(layer)
        try:
            selected,skipped=selection(self.cad,self.source,self.names,self.threshold.value())
            for i,a in selected:self.line(layer,self.source.Edges[i].discretize(Number=65),(1.,.62,.12),3)
            text='%d crestas seleccionadas; %d uniones omitidas. Amarillo: selección inicial. Calcula la vista CAD para validar.'%(len(selected),len(skipped))
            if self.mode.currentIndex()==1:
                if len(self.names)!=1 or not self.names[0].startswith('Edge'):raise ValueError('Radio variable: selecciona una sola arista abierta.')
                variable_edge(self.cad,self.source,[i for i,_ in selected])
                text+=' Los radios inicial y final siguen el orden del contorno del núcleo CAD; intercámbialos si la vista validada tiene el sentido opuesto.'
                if min(self.radius.value(),self.end_radius.value())<.01*max(self.radius.value(),self.end_radius.value()):text+=' Atención: un extremo casi nulo puede causar microaristas; reducir ambos radios no siempre ayuda.'
            self.status.setText(_fftr(text))
        except Exception as exc:self.status.setText(_fftr(str(exc)))
    def calculate(self):
        s,self.info=blend(self.cad,self.source,self.names,*self.values());return s
    def check(self):
        try:
            for w in self.fields:w.interpretText()
            self.redraw();s=self.calculate();self.cache=(self.values(),s)
            for e in s.Edges:self.line(self.overlay,e.discretize(Number=41),(.25,.85,.95),2)
            i=self.info
            if i['end_radius'] is None:rad='radio solicitado %.6g mm; radio aplicado %.6g mm'%(i['requested_radius'],i['radius'])
            else:rad='radios solicitados %.6g → %.6g mm; radios aplicados %.6g → %.6g mm'%(i['requested_radius'],i['requested_end_radius'],i['radius'],i['end_radius'])
            if i.get('rebalanced'):rad+=' (extremo menor reajustado con autorización)'
            self.status.setText(_fftr('BOP correcto; %s; %d intentos. Caras: %d → %d. Cian: resultado CAD.'%(rad,i['attempts'],i['faces_before'],i['faces_after'])))
        except Exception as exc:self.status.setText(_fftr(str(exc)));message(exc);report(exc)
    def accept(self):
        # In adaptive mode require the user to see and accept the actual radius.
        try:
            for w in self.fields:w.interpretText()
            if (self.adaptive.isChecked() or self.mode.currentIndex()==1) and (self.cache is None or self.cache[0]!=self.values()):
                self.check();return False
        except Exception as exc:message(exc);report(exc);return False
        return super().accept()
    def tag_result(self,out,s):
        i=self.info
        props=[('FFT3DRequestedRadius',i['requested_radius']),('FFT3DAppliedRadius',i['radius'])]
        if i['end_radius'] is not None:props.extend([('FFT3DRequestedEndRadius',i['requested_end_radius']),('FFT3DAppliedEndRadius',i['end_radius'])])
        for name,value in props:
            out.addProperty('App::PropertyLength',name,'FreeForm Tools 3D');setattr(out,name,value);out.setEditorMode(name,1)
        # Only tag as UV-editable if the reconstructed topology is compatible.
        # A rolling-ball blend can introduce nonrectangular trimmed surfaces.
        try:
            from freeform_tools_general_edit_object import model
            model(s)
        except Exception:return
        out.addProperty('App::PropertyBool','FFT3DUVEditable','FreeForm Tools 3D').FFT3DUVEditable=True;out.setEditorMode('FFT3DUVEditable',1)

class CreaseCommand:
    def GetResources(self):return {'Accel':'J, Q','Pixmap':os.path.join(common.ICONS,'crease.svg'),'MenuText':_fftr('Suavizar crestas de sólido CAD'),'ToolTip':_fftr('Redondeo tangencial constante o variable de aristas rectas o curvas. Selecciona aristas o caras. J, Q.')}
    def IsActive(self):return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        p=None
        try:
            if hasattr(Gui.Control,'activeDialog') and Gui.Control.activeDialog():raise ValueError('Cierra primero el panel de tareas activo.')
            sel=common.selected_one();p=CreasePanel(sel.Object,sel.SubElementNames);common.SESSION=p;Gui.Control.showDialog(p);p.activate()
        except Exception as exc:
            if p is not None:p.cleanup()
            message(exc);report(exc)

Gui.addCommand('FFT3D_CreaseSmooth',CreaseCommand())
