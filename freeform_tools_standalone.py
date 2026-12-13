"""Explicit independent BRep copy from an ordinary placed document object.
Never change the assembly, its source objects, or their visibility.
"""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import FreeCAD as App
import FreeCADGui as Gui
import freeform_tools_commands as common
from freeform_tools_profile_object import root_coordinates


def world_shape(obj):
    if not hasattr(obj,'Shape') or not hasattr(obj,'Placement') or not hasattr(obj,'getGlobalPlacement'):
        raise ValueError('Selecciona un objeto geométrico individual en el árbol.')
    if obj.isDerivedFrom('App::Link') or getattr(obj,'Group',None):
        raise ValueError('Selecciona una pieza individual, no un enlace ni un contenedor.')
    s=obj.Shape.copy()
    if s.isNull() or not s.isValid() or not ((s.ShapeType=='Solid' and len(s.Solids)==1) or (s.ShapeType in ('Face','Shell') and not s.Solids)):
        raise ValueError('La copia independiente requiere un único sólido, cara o envolvente válida, sin geometría adicional.')
    # Shape already includes the local Placement. Apply only the ancestor
    # transformation, rather than applying the object's local placement twice.
    s.Placement=obj.getGlobalPlacement().multiply(obj.Placement.inverse()).multiply(s.Placement)
    if not s.isValid():raise ValueError('La copia en coordenadas globales no es válida.')
    return s


class StandaloneCommand:
    def GetResources(self):
        return {'Pixmap':common.ICONS+'/standalone.svg','MenuText':_fftr('Copia CAD independiente (coordenadas globales)'),
                'ToolTip':_fftr('Copia un sólido o superficie individual fuera de su contenedor; conserva la posición global y no modifica el original.')}
    def IsActive(self):return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        try:
            if common.SESSION is not None or (hasattr(Gui.Control,'activeDialog') and Gui.Control.activeDialog()):
                raise ValueError('Cierra primero el panel de tareas activo.')
            sel=Gui.Selection.getSelectionEx()
            if len(sel)!=1 or sel[0].SubElementNames:
                raise ValueError('Selecciona únicamente la pieza individual en el árbol, no una cara ni un ensamblaje.')
            obj=sel[0].Object;doc=obj.Document
            if doc!=App.ActiveDocument:raise ValueError('Activa el documento de la pieza.')
            s=world_shape(obj)
            doc.openTransaction('FreeForm Tools 3D: copia CAD independiente')
            try:
                out=doc.addObject('Part::Feature','FFT3DStandalone');out.Shape=s;out.Label=obj.Label+' — Copia CAD independiente'
                out.ViewObject.ShapeColor=obj.ViewObject.ShapeColor
                doc.recompute();root_coordinates(out)
                if out.Shape.isNull() or not out.Shape.isValid() or out.Shape.ShapeType!=s.ShapeType:
                    raise ValueError('No se pudo guardar una copia válida.')
                doc.commitTransaction()
            except Exception:
                doc.abortTransaction();doc.recompute();raise
            Gui.Selection.clearSelection();Gui.Selection.addSelection(out)
            App.Console.PrintMessage('FreeForm Tools 3D: copia independiente creada; original intacto. Oculta el original si se superpone.\n')
        except Exception as exc:common.message(exc);common.report(exc)

Gui.addCommand('FFT3D_StandaloneCopy',StandaloneCommand())
