"""Independent exact CAD faces, without a mesh, thickness or source link."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import FreeCAD as App
import FreeCADGui as Gui
import freeform_tools_commands as common
from freeform_tools_profile_object import root_coordinates

class CopyFacesCommand:
    def GetResources(self):return {'Pixmap':common.ICONS+'/copyface.svg','MenuText':_fftr('Copiar caras como superficies independientes'),'ToolTip':_fftr('Duplica las caras seleccionadas como objetos CAD independientes sin grosor. Mantiene el sólido original.')}
    def IsActive(self):return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        try:
            if common.SESSION is not None or (hasattr(Gui.Control,'activeDialog') and Gui.Control.activeDialog()):raise ValueError('Cierra primero el panel de tareas activo.')
            sel=Gui.Selection.getSelectionEx();doc=App.ActiveDocument;copies=[];seen=set()
            if not sel:raise ValueError('Selecciona una o varias caras con Ctrl.')
            for item in sel:
                o=item.Object;root_coordinates(o)
                if o.Document!=doc or not item.SubElementNames:raise ValueError('Selecciona caras de objetos del documento activo.')
                for name in item.SubElementNames:
                    if not name.startswith('Face') or not name[4:].isdigit():raise ValueError('Solo se admiten caras, no aristas ni vértices.')
                    if (o.Name,name) in seen:continue
                    seen.add((o.Name,name));f=o.Shape.getElement(name).copy()
                    if f.ShapeType!='Face' or f.isNull() or not f.isValid():raise ValueError('Cara CAD no válida: '+name)
                    copies.append((o,name,f))
            doc.openTransaction('FreeForm Tools 3D: copiar caras independientes');out=[]
            try:
                for o,name,f in copies:
                    obj=doc.addObject('Part::Feature','FFT3DCopiedFace');obj.Label=o.Label+' — '+name+' (superficie)';obj.Shape=f;obj.ViewObject.ShapeColor=o.ViewObject.ShapeColor;out.append(obj)
                doc.recompute()
                if any(o.Shape.isNull() or not o.Shape.isValid() or o.Shape.ShapeType!='Face' for o in out):raise ValueError('No se pudo guardar una superficie válida.')
                doc.commitTransaction()
            except Exception:doc.abortTransaction();doc.recompute();raise
            Gui.Selection.clearSelection()
            for o in out:Gui.Selection.addSelection(o)
            App.Console.PrintMessage('FreeForm Tools 3D: superficies independientes creadas. Oculta el original si se superponen. Puedes editar superficies abiertas compatibles con J, M.\n')
        except Exception as exc:common.message(exc);common.report(exc)

Gui.addCommand('FFT3D_CopyFaces',CopyFacesCommand())
