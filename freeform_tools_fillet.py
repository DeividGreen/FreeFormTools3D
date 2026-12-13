"""GUI: create and edit corner radii, toggle the source polygon."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import os
import FreeCAD as App
import FreeCADGui as Gui
import freeform_tools_commands as common
from freeform_tools_commands import QtWidgets, tup, message, report
from freeform_tools_edit import selection, WireEdit
from freeform_tools_fillet_math import plan, radius_limit, arc_node, radius_entries
from freeform_tools_fillet_object import RoundedProxy, linked_rounds, is_rounded

def ready():
    if hasattr(Gui.Control,'activeDialog') and Gui.Control.activeDialog(): raise ValueError('Cierra primero el panel de tareas activo.')

def choose_radius(points,radii,i):
    limit=radius_limit(points,radii,i)
    # Round down so the displayed upper limit never exceeds the geometric bound.
    import math
    limit=min(1e8,math.floor(limit*1000000)/1000000)
    if limit<=0 and radii[i]==0: raise ValueError('No queda espacio para un redondeo en este nodo.')
    default=radii[i] if radii[i]>0 else min(5.,limit/2)
    r,ok=QtWidgets.QInputDialog.getDouble(Gui.getMainWindow(),_fftr('Redondear / editar vértice 3D'),_fftr(f'Nodo {i+1} — radio actual: {radii[i]:.6f} mm.\nNuevo radio en mm (0 = quitar redondeo).\nMáximo disponible: {limit:.6f} mm'),min(default,limit),0.,limit,6)
    if not ok: return None
    if radii[i]>0 and r>0 and abs(r-radii[i])<=.500001e-6 and radii[i]<=limit+1e-6: r=radii[i]
    rs=list(radii); rs[i]=r; plan(points,rs); return rs


def selected_arc_node(obj, name, points, radii):
    edge=obj.Shape.getElement(name)
    if edge.ShapeType!='Edge' or type(edge.Curve).__name__ not in ('Circle','ArcOfCircle'):
        raise ValueError('Selecciona un arco circular o la trayectoria completa en el árbol.')
    # Shape points are in the object's parent frame, including its Placement.
    # Convert them to global coordinates, matching WireEdit.world.
    gp=obj.getGlobalPlacement() if hasattr(obj,'getGlobalPlacement') else obj.Placement
    inv=obj.Placement.inverse()
    u,v=edge.FirstParameter,edge.LastParameter
    samples=[tup(gp.multVec(inv.multVec(edge.valueAt(t)))) for t in (u,(u+v)/2,v)]
    return arc_node(points,radii,samples)


def choose_node(radii):
    entries=radius_entries(radii)
    if not entries: raise ValueError('La trayectoria no tiene nodos interiores.')
    default=next((i for i,r in enumerate(radii[1:-1]) if r>0),0)
    label,ok=QtWidgets.QInputDialog.getItem(Gui.getMainWindow(),_fftr('Editar redondeos'),_fftr('Selecciona un nodo de la polilínea de control:'),_fflist(entries),default,False)
    return _fflist(entries).index(label)+1 if ok else None


class FilletCommand:
    def GetResources(self): return {'Accel':'J, F','Pixmap':os.path.join(common.ICONS,'fillet.svg'),'MenuText':_fftr('Redondear / editar vértice 3D'),'ToolTip':_fftr('Selecciona un nodo interior para redondear, un arco existente para cambiar su radio o la trayectoria redondeada en el árbol para elegir un nodo. 0 elimina el redondeo.')}
    def IsActive(self): return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        try:
            ready(); sel=common.selected_one(); obj=None; direct=is_rounded(sel.Object)
            if direct:
                obj=sel.Object; edit=WireEdit(obj.ControlPolygon)
                points=[tup(p) for p in edit.world]; radii=list(obj.Radii)
                if len(radii)!=len(points): raise ValueError('Ha cambiado el número de nodos de control.')
                names=list(sel.SubElementNames)
                if len(names)>1: raise ValueError('Selecciona un solo arco o la trayectoria completa.')
                if names and names[0].startswith('Edge') and type(obj.Shape.getElement(names[0]).Curve).__name__ in ('Circle','ArcOfCircle'):
                    i=selected_arc_node(obj,names[0],points,radii)
                else:
                    i=choose_node(radii)
                    if i is None: return
            else:
                edit,name,shape=selection()
                if not name.startswith('Vertex'): raise ValueError('Selecciona el vértice intermedio de la polilínea de control o un arco de la trayectoria redondeada.')
                i=edit.node(shape.Point); points=[tup(p) for p in edit.world]
                if not 0<i<len(points)-1: raise ValueError('Selecciona un vértice intermedio; los extremos no tienen dos aristas.')
                found=linked_rounds(edit.obj)
                if len(found)>1: raise ValueError('Hay varias trayectorias redondeadas vinculadas. Selecciona una de ellas en el árbol.')
                obj=found[0] if found else None
                radii=list(obj.Radii) if obj else [0.]*len(points)
            rs=choose_radius(points,radii,i)
            if rs is None or rs==radii: return
            if obj and obj.InList:
                buttons=QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No
                if QtWidgets.QMessageBox.question(Gui.getMainWindow(),_fftr('FreeForm Tools 3D'),_fftr('Modificar radios puede cambiar la numeración de aristas y afectar a barridos dependientes. ¿Continuar?'),buttons,QtWidgets.QMessageBox.No)!=QtWidgets.QMessageBox.Yes: return
            doc=edit.doc; doc.openTransaction('FreeForm Tools 3D: redondear vértice')
            try:
                if obj is None:
                    obj=doc.addObject('Part::FeaturePython','FFT3DRoundedWire'); obj.Label=edit.obj.Label+' — Redondeos'
                    RoundedProxy(obj,edit.obj,rs); obj.ViewObject.Proxy=0; obj.ViewObject.LineColor=(.22,.68,.94); obj.ViewObject.LineWidth=3.
                    try: obj.ViewObject.Deviation=.1
                    except Exception: pass
                else: obj.Radii=rs
                doc.recompute()
                if obj.Shape.isNull() or not obj.Shape.isValid(): raise ValueError('No se pudo construir una trayectoria redondeada válida.')
                if not direct: edit.obj.ViewObject.Visibility=False; obj.ViewObject.Visibility=True
                doc.commitTransaction()
            except Exception:
                doc.abortTransaction(); doc.recompute(); raise
            Gui.Selection.clearSelection(); Gui.Selection.addSelection(obj)
        except Exception as e: message(e); report(e)

class ToggleControlCommand:
    def GetResources(self): return {'Pixmap':os.path.join(common.ICONS,'fillet_control.svg'),'MenuText':_fftr('Alternar control de redondeos'),'ToolTip':_fftr('Selecciona la trayectoria redondeada o su polilínea de control para alternar ambas vistas.')}
    def IsActive(self): return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        try:
            ready(); sel=common.selected_one().Object
            if is_rounded(sel): obj=sel; wire=obj.ControlPolygon; show=True
            else:
                wire=sel; found=linked_rounds(wire)
                if len(found)!=1: raise ValueError('Selecciona una trayectoria redondeada de FreeForm Tools 3D o su control.')
                obj=found[0]; show=False
            if wire is None: raise ValueError('Falta la polilínea de control.')
            wire.ViewObject.Visibility=show; obj.ViewObject.Visibility=not show
            Gui.Selection.clearSelection()
            if not show: Gui.Selection.addSelection(obj)
        except Exception as e: message(e); report(e)

Gui.addCommand('FFT3D_Fillet',FilletCommand())
Gui.addCommand('FFT3D_FilletControl',ToggleControlCommand())
