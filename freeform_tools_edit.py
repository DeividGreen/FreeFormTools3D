"""Topology edits for open Draft polylines. Keep original object and Undo."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import os
import FreeCAD as App
import FreeCADGui as Gui
import freeform_tools_commands as common
from freeform_tools_commands import QtWidgets, vec, tup, message, report
from freeform_tools_math import remove_node, insert_node, check_new_point

TOL=1e-5

class WireEdit:
    def __init__(self,obj):
        common.supported_wire(obj)
        self.obj=obj; self.doc=obj.Document; self.name=obj.Name
        self.placement=obj.Placement
        self.local=[vec(tup(p)) for p in obj.Points]
        self.world=[self.placement.multVec(p) for p in self.local]
        self.reverse=False

    def node(self,point):
        matches=[i for i,p in enumerate(self.world) if (p-point).Length<TOL]
        if len(matches)!=1: raise ValueError('No se puede asociar la selección a un vértice único.')
        return matches[0]

    def commit(self,world,description):
        if App.ActiveDocument!=self.doc: raise ValueError('Activa el documento original.')
        o=self.doc.getObject(self.name)
        if o is None: raise ValueError('La trayectoria original ya no existe.')
        common.supported_wire(o)
        if len(o.Points)!=len(self.local) or any((a-b).Length>1e-7 for a,b in zip(o.Points,self.local)) or any((o.Placement.multVec(p)-q).Length>1e-7 for p,q in zip(self.local,self.world)):
            raise ValueError('La trayectoria ha cambiado durante la edición. Vuelve a seleccionarla.')
        if len(world)<2: raise ValueError('Se necesitan al menos dos vértices.')
        validated=[]
        for p in world: check_new_point(validated,p); validated.append(tuple(p))
        from freeform_tools_fillet_math import validate_rounds, linked_rounds
        if len(validated)!=len(self.local) and linked_rounds(o):
            raise ValueError('La trayectoria controla redondeos. Elimina antes el objeto derivado de redondeos para cambiar el número de nodos.')
        validate_rounds(o,validated)
        from freeform_tools_interpolation_math import linked_interpolated
        if linked_interpolated(o):
            from freeform_tools_interpolation_object import validate_interpolated
            validate_interpolated(o,validated)
        local=[self.placement.inverse().multVec(vec(p)) for p in validated]
        self.doc.openTransaction(description)
        try:
            o.Points=local; self.doc.recompute()
            if o.Shape.isNull() or not o.Shape.isValid() or len(o.Shape.Edges)!=len(local)-1:
                raise ValueError('La trayectoria resultante no es válida o Draft no conservó todos los segmentos.')
            if len(o.Points)!=len(local) or any((o.Placement.multVec(p)-vec(q)).Length>1e-4 for p,q in zip(o.Points,validated)):
                raise ValueError('Draft no conservó las coordenadas solicitadas.')
            self.doc.commitTransaction()
        except Exception:
            self.doc.abortTransaction(); self.doc.recompute(); raise
        return o


def selection():
    if hasattr(Gui.Control,'activeDialog') and Gui.Control.activeDialog(): raise ValueError('Cierra primero el panel de tareas activo.')
    sel=common.selected_one(); edit=WireEdit(sel.Object)
    names=list(sel.SubElementNames)
    if len(names)!=1: raise ValueError('Selecciona un solo vértice o segmento en la vista 3D.')
    name=names[0]
    if not (name.startswith('Vertex') or name.startswith('Edge')): raise ValueError('Selecciona un vértice o segmento.')
    return edit,name,edit.obj.Shape.getElement(name)


def confirm(edit,action):
    if not edit.obj.InList: return True
    buttons=QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No
    return QtWidgets.QMessageBox.question(Gui.getMainWindow(),_fftr('FreeForm Tools 3D'),_fftr(action+' cambiará la numeración de aristas/vértices y puede afectar a operaciones dependientes (barridos, referencias, etc.). ¿Continuar?'),buttons,QtWidgets.QMessageBox.No)==QtWidgets.QMessageBox.Yes


def select_object(o):
    Gui.Selection.clearSelection(); Gui.Selection.addSelection(o)

class RemoveCommand:
    def GetResources(self): return {'Pixmap':os.path.join(common.ICONS,'remove.svg'),'MenuText':_fftr('Eliminar vértice'),'ToolTip':_fftr('Elimina el nodo seleccionado y une directamente sus vecinos. Ctrl+Z para deshacer.')}
    def IsActive(self): return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        try:
            edit,name,shape=selection()
            if not name.startswith('Vertex'): raise ValueError('Selecciona el vértice que quieres eliminar.')
            points=remove_node([tup(p) for p in edit.world],edit.node(shape.Point))
            if not confirm(edit,'Eliminar el vértice'): return
            select_object(edit.commit(points,'FreeForm Tools 3D: eliminar vértice'))
        except Exception as e: message(e); report(e)

class AddCommand:
    def GetResources(self): return {'Pixmap':os.path.join(common.ICONS,'insert.svg'),'MenuText':_fftr('Añadir vértices'),'ToolTip':_fftr('Selecciona una arista para insertar un nodo, o un extremo para prolongar la trayectoria.')}
    def IsActive(self): return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        panel=None
        try:
            edit,name,shape=selection()
            if name.startswith('Edge'):
                if len(shape.Vertexes)!=2: raise ValueError('Selecciona un segmento recto.')
                a,b=sorted(edit.node(v.Point) for v in shape.Vertexes)
                if b!=a+1: raise ValueError('No se puede asociar la arista a un segmento consecutivo.')
                percent,ok=QtWidgets.QInputDialog.getDouble(Gui.getMainWindow(),_fftr('Insertar vértice'),_fftr(f'Posición (%) desde el nodo {a+1} hacia el {b+1}:'),50.,.01,99.99,2)
                if not ok: return
                points=insert_node([tup(p) for p in edit.world],a,percent/100.)
                if not confirm(edit,'Insertar el vértice'): return
                o=edit.commit(points,'FreeForm Tools 3D: insertar vértice')
                # Select the actual new topological vertex, not its assumed number.
                Gui.Selection.clearSelection()
                for i,v in enumerate(o.Shape.Vertexes,1):
                    if (v.Point-vec(points[a+1])).Length<TOL:
                        Gui.Selection.addSelection(o,'Vertex%d'%i); break
                App.Console.PrintMessage('FFT3D: vértice insertado. Usa Mover vértice 3D para desplazarlo.\n')
            else:
                idx=edit.node(shape.Point)
                if idx not in (0,len(edit.world)-1): raise ValueError('Para prolongar, selecciona un extremo. Para insertar, selecciona una arista.')
                if not confirm(edit,'Prolongar la trayectoria'): return
                edit.reverse=idx==0
                from freeform_tools_create import CreatePanel
                panel=CreatePanel(edit.doc,extension=edit); panel.form.setWindowTitle(_fftr('Prolongar trayectoria 3D')); common.SESSION=panel
                Gui.Selection.clearSelection(); from freeform_tools_ui_help import compact_panel;compact_panel(panel);Gui.Control.showDialog(panel); panel.activate()
        except Exception as e:
            if panel is not None:
                panel.cleanup()
                try: Gui.Control.closeDialog()
                except Exception: pass
            message(e); report(e)

Gui.addCommand('FFT3D_RemoveVertex',RemoveCommand())
Gui.addCommand('FFT3D_AddVertex',AddCommand())
