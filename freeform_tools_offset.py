"""Expose FreeCAD's native 3D offset dialog, without changing workbench."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import os
import FreeCAD as App
import FreeCADGui as Gui
import freeform_tools_commands as common

class OffsetCommand:
    def GetResources(self):
        return {'MenuText':_fftr('Desfase 3D (Part)'),'ToolTip':_fftr('Abre el desfase 3D nativo de Part sin cambiar de banco de trabajo.'),'Pixmap':os.path.join(os.path.dirname(__file__),'Resources','icons','offset3d.svg')}
    def IsActive(self):return App.ActiveDocument is not None and common.SESSION is None and bool(Gui.Selection.getSelection())
    def Activated(self):
        try:
            if common.SESSION is not None or (hasattr(Gui.Control,'activeDialog') and Gui.Control.activeDialog()):raise ValueError('Cierra primero el panel de tareas activo.')
            import PartGui
            if 'Part_Offset' not in Gui.listCommands():raise ValueError('Esta versión no registra el comando nativo Part_Offset.')
            Gui.runCommand('Part_Offset',0)
        except Exception as exc:common.message(exc);common.report(exc)

Gui.addCommand('FFT3D_Offset3D',OffsetCommand())
