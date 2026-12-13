"""One-shot screen-space alignment of two vertices in an orthographic view."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import os
import FreeCAD as App
import FreeCADGui as Gui
import freeform_tools_commands as common
from freeform_tools_commands import QtWidgets, vec, tup, message, report
from freeform_tools_edit import WireEdit
from freeform_tools_math import align_nodes

class AlignCommand:
    def __init__(self, horizontal): self.horizontal=horizontal
    def GetResources(self):
        direction='horizontal' if self.horizontal else 'vertical'
        return {'Pixmap':os.path.join(common.ICONS,'align_'+direction+'.svg'),
                'MenuText':_fftr('Alinear '+direction),
                'ToolTip':_fftr('Alinea dos vértices según la vista ortográfica actual, conservando su profundidad.')}
    def IsActive(self): return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        try:
            if hasattr(Gui.Control,'activeDialog') and Gui.Control.activeDialog():
                raise ValueError('Cierra primero el panel de tareas activo.')
            o,ids=common.selected_move_nodes()
            if len(ids)!=2: raise ValueError('Selecciona exactamente dos vértices con Ctrl + clic.')
            edit=WireEdit(o)
            view=Gui.activeDocument().activeView()
            if 'orthographic' not in str(view.getCameraType()).lower():
                raise ValueError('Usa una cámara ortográfica (no perspectiva) para alinear según la pantalla.')
            # Equal screen Y gives horizontal; equal screen X gives vertical.
            normal=tup(view.getCameraOrientation().multVec(App.Vector(0,1,0) if self.horizontal else App.Vector(1,0,0)))
            direction='horizontal' if self.horizontal else 'vertical'
            choices=['Mover ambos (posición media)',f'Fijar nodo {ids[0]+1} (mover {ids[1]+1})',f'Fijar nodo {ids[1]+1} (mover {ids[0]+1})']
            choice,ok=QtWidgets.QInputDialog.getItem(Gui.getMainWindow(),_fftr('Alinear '+direction),_fftr('Referencia (numeración según la trayectoria):'),_fflist(choices),0,False)
            if not ok: return
            points=align_nodes([tup(p) for p in edit.world],ids,normal,('middle','first','last')[_fflist(choices).index(choice)])
            if all((vec(p)-q).Length<1e-9 for p,q in zip(points,edit.world)):
                App.Console.PrintMessage('FFT3D: los vértices ya están alineados.\n'); return
            if o.InList:
                buttons=QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No
                if QtWidgets.QMessageBox.question(Gui.getMainWindow(),_fftr('FreeForm Tools 3D'),_fftr('La modificación puede afectar a operaciones dependientes. ¿Continuar?'),buttons,QtWidgets.QMessageBox.No)!=QtWidgets.QMessageBox.Yes: return
            edit.commit(points,'FreeForm Tools 3D: alinear '+direction)
            Gui.Selection.clearSelection()
            App.Console.PrintMessage('FFT3D: alineación '+direction+' aplicada.\n')
        except Exception as e: message(e); report(e)

Gui.addCommand('FFT3D_AlignHorizontal',AlignCommand(True))
Gui.addCommand('FFT3D_AlignVertical',AlignCommand(False))
