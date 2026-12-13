"""Release task sessions when their source document is deleted."""

class DocumentObserver:
    def __init__(self,common,gui):self.common=common;self.gui=gui
    def slotDeletedDocument(self,doc):
        panel=self.common.SESSION
        if panel is None:return
        try:owned=panel.doc==doc or (getattr(panel.doc,'Name',None) is not None and panel.doc.Name==doc.Name)
        except Exception:owned=False
        if not owned:return  # e.g. private temporary sewing document
        try:
            panel.cleanup()
        except Exception as exc:
            self.common.report('Cierre de sesión: '+str(exc))
        finally:
            if self.common.SESSION is panel:self.common.SESSION=None
        try:
            if self.gui.Control.activeDialog():self.gui.Control.closeDialog()
        except Exception as exc:self.common.report('Cierre del panel: '+str(exc))
        try:self.gui.updateCommands()
        except Exception:pass

_observer=None

def install():
    global _observer
    if _observer is None:
        import FreeCAD as App
        import FreeCADGui as Gui
        import freeform_tools_commands as common
        observer=DocumentObserver(common,Gui)
        App.addDocumentObserver(observer);_observer=observer
