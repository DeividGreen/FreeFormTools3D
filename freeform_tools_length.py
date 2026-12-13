"""Precise one-shot segment length editor for supported Draft wires."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import math
import os
import FreeCAD as App
import FreeCADGui as Gui
import freeform_tools_commands as common
from freeform_tools_commands import QtWidgets, tup, message, report
from freeform_tools_edit import selection
from freeform_tools_math import resize_edge


def edge_nodes(edit,name,shape):
    if not name.startswith('Edge') or type(shape.Curve).__name__ not in ('Line','LineSegment') or len(shape.Vertexes)!=2:
        raise ValueError('Selecciona una única arista recta de una polilínea Draft abierta.')
    a,b=sorted(edit.node(v.Point) for v in shape.Vertexes)
    if b!=a+1:
        raise ValueError('La arista no corresponde a dos nodos consecutivos.')
    return a,b


def requested_length(original,value,relative):
    return original+value if relative else value


class LengthDialog:
    def __init__(self,points,index):
        self.points=points; self.index=index
        self.original=math.dist(points[index],points[index+1]); self.relative=False
        self.result=None; self.target=self.original
        self.dialog=QtWidgets.QDialog(Gui.getMainWindow())
        self.dialog.setWindowTitle(_fftr('Modificar longitud de arista 3D'))
        layout=QtWidgets.QVBoxLayout(self.dialog)
        layout.addWidget(QtWidgets.QLabel(_fftr('<b>FreeForm Tools 3D · BETA 0.26.24</b>')))
        layout.addWidget(QtWidgets.QLabel(_fftr(f'Nodos {index+1} → {index+2} (orden de la trayectoria)')))
        form=QtWidgets.QFormLayout(); layout.addLayout(form)
        form.addRow(_fftr('Longitud inicial:'),QtWidgets.QLabel(_fftr(f'{self.original:.6f} mm')))
        self.anchor=QtWidgets.QComboBox()
        self.anchor.addItems(_fflist(['Mover ambos (conservar punto medio)',f'Fijar nodo {index+1} (mover {index+2})',f'Fijar nodo {index+2} (mover {index+1})']))
        form.addRow(_fftr('Referencia:'),self.anchor)
        self.mode=QtWidgets.QComboBox(); self.mode.addItems(_fflist(['Longitud final','Incremento ΔL']))
        form.addRow(_fftr('Modo:'),self.mode)
        self.value=QtWidgets.QDoubleSpinBox(); self.value.setDecimals(6)
        self.value.setRange(-1e9,1e9); self.value.setSuffix(' mm'); self.value.setSingleStep(1.)
        self.value.setValue(self.original); self.value.setKeyboardTracking(False)
        # The unrounded starting value is kept until the user actually changes it.
        form.addRow(_fftr('Valor:'),self.value)
        self.summary=QtWidgets.QLabel(); self.summary.setWordWrap(True); layout.addWidget(self.summary)
        self.coords=QtWidgets.QLabel(); self.coords.setWordWrap(True); layout.addWidget(self.coords)
        self.dialog.setToolTip(_fftr('Se conserva la dirección 3D de la arista. Los demás nodos no se mueven; los segmentos vecinos pueden cambiar de longitud y dirección.'))
        self.status=QtWidgets.QLabel(); self.status.setWordWrap(True); layout.addWidget(self.status)
        self.buttons=QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
        layout.addWidget(self.buttons)
        self.buttons.accepted.connect(self.accept); self.buttons.rejected.connect(self.dialog.reject)
        self.anchor.currentIndexChanged.connect(self.refresh)
        self.mode.currentIndexChanged.connect(self.change_mode)
        self.value.valueChanged.connect(self.change_value)
        self.refresh()

    def change_mode(self,index):
        self.relative=index==1
        blocked=self.value.blockSignals(True)
        try:
            self.value.setValue(self.target-self.original if self.relative else self.target)
        finally: self.value.blockSignals(blocked)
        self.refresh()

    def change_value(self,value):
        self.target=requested_length(self.original,value,self.relative)
        self.refresh()

    def refresh(self,*args):
        self.summary.setText(_fftr(f'Longitud final: {self.target:.6f} mm\nΔL: {self.target-self.original:+.6f} mm'))
        try:
            result=resize_edge(self.points,self.index,self.target,('middle','first','last')[self.anchor.currentIndex()])
            lines=[]
            for i in (self.index,self.index+1):
                delta=tuple(a-b for a,b in zip(result[i],self.points[i]))
                lines.append(f'Nodo {i+1}: ΔX {delta[0]:+.6f}, ΔY {delta[1]:+.6f}, ΔZ {delta[2]:+.6f} mm')
            self.coords.setText(_fftr('\n'.join(lines))); self.status.setText('')
            self.result=result
        except ValueError as exc:
            self.coords.setText(''); self.status.setText(_fftr(str(exc))); self.result=None
        self.buttons.button(QtWidgets.QDialogButtonBox.Ok).setEnabled(self.result is not None)

    def accept(self):
        self.value.interpretText(); self.refresh()
        if self.result is not None: self.dialog.accept()

    def run(self):
        execute=getattr(self.dialog,'exec',None) or self.dialog.exec_
        return self.result if execute()==QtWidgets.QDialog.Accepted else None


class LengthCommand:
    def GetResources(self):
        return {'Accel':'J, A','Pixmap':os.path.join(common.ICONS,'length.svg'), 'MenuText':_fftr('Modificar longitud de arista 3D'), 'ToolTip':_fftr('Cambia la longitud de un segmento recto sin alterar su dirección espacial. Selecciona una arista.')}
    def IsActive(self): return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        try:
            edit,name,shape=selection()
            a,b=edge_nodes(edit,name,shape)
            points=[tup(p) for p in edit.world]
            result=LengthDialog(points,a).run()
            if result is None or result==points: return
            if edit.obj.InList:
                buttons=QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No
                if QtWidgets.QMessageBox.question(Gui.getMainWindow(),_fftr('FreeForm Tools 3D'),_fftr('El cambio de longitud puede afectar a operaciones dependientes. ¿Continuar?'),buttons,QtWidgets.QMessageBox.No)!=QtWidgets.QMessageBox.Yes: return
            edit.commit(result,'FreeForm Tools 3D: modificar longitud de arista')
            Gui.Selection.clearSelection()
            App.Console.PrintMessage(f'FFT3D: longitud aplicada: {math.dist(result[a],result[b]):.6f} mm.\n')
        except Exception as e: message(e); report(e)

Gui.addCommand('FFT3D_EdgeLength',LengthCommand())
