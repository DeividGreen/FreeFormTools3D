"""Insert a local face without propagating cuts to neighbouring faces."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import os
import FreeCAD as App
import FreeCADGui as Gui
import freeform_tools_commands as common
from freeform_tools_commands import message, report
from freeform_tools_curved_object import checked_shape

from freeform_tools_cap_panel import ScaledInsetPanel

class InsetPanel(ScaledInsetPanel):
    """Common planar panel for straight and curved boundaries, including holes."""
    pass

class InsetCommand:
    def GetResources(self): return {'Accel':'J, I','Pixmap':os.path.join(common.ICONS,'inset.svg'),'MenuText':_fftr('Inset — insertar cara interior'),'ToolTip':_fftr('Inserta una cara interior por margen o escala, incluyendo caras planas con agujeros. Conserva la forma del sólido. En superficies curvas compatibles usa una partición UV o un margen adaptativo. J, E permite extruir o vaciar la nueva cara.')}
    def IsActive(self): return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        panel=None
        try:
            if hasattr(Gui.Control,'activeDialog') and Gui.Control.activeDialog(): raise ValueError('Cierra primero el panel de tareas activo.')
            sels=Gui.Selection.getSelectionEx()
            if len(sels)!=1 or len(sels[0].SubElementNames)!=1: raise ValueError('Selecciona exactamente una cara completa.')
            o=sels[0].Object; name=sels[0].SubElementNames[0]
            if not name.startswith('Face') or not name[4:].isdigit(): raise ValueError('Selecciona exactamente una cara completa.')
            try: panel=InsetPanel(o,name)
            except ValueError:
                from freeform_tools_cap_panel import ScaledInsetPanel
                try: panel=ScaledInsetPanel(o,name)
                except ValueError:
                    if type(checked_shape(o).getElement(name).Surface).__name__=='Plane':raise
                    from freeform_tools_curved_local import CurvedInsetPanel
                    panel=CurvedInsetPanel(o,name)
            common.SESSION=panel; from freeform_tools_ui_help import compact_panel;compact_panel(panel);Gui.Control.showDialog(panel); panel.activate(); Gui.Selection.clearSelection()
        except Exception as exc:
            if panel is not None:
                panel.cleanup()
                try: Gui.Control.closeDialog()
                except Exception: pass
            message(exc); report(exc)
Gui.addCommand('FFT3D_Inset',InsetCommand())
