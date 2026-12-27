"""Existing manipulators, with a BRep-preserving commit for curved patches."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import math
import FreeCAD as App
import FreeCADGui as Gui
from freeform_tools_commands import MovePanel, QtWidgets, vec, tup, message, report
from freeform_tools_solid_object import match
from freeform_tools_solid_selection import selection_nodes
from freeform_tools_curved_object import checked_shape
from freeform_tools_curved_edit_object import copy_local, validate_source, build_curved, CurvedEditProxy, is_curved_edit, stored_curved

class CurvedPanel(MovePanel):
    def __init__(self,o,names):
        self.source=checked_shape(o); self.editable=is_curved_edit(o)
        if self.editable:
            self.base_shape=o.BaseBRep; self.base,current=stored_curved(o)
        else:
            self.base_shape=copy_local(self.source); self.base=[tup(v.Point) for v in self.base_shape.Vertexes]; current=self.base[:]
        validate_source(self.base_shape,self.base)
        world=[tup(o.Placement.multVec(vec(p))) for p in current]
        if len(world)!=len(self.source.Vertexes): raise ValueError('La topología del sólido cambió.')
        for v in self.source.Vertexes: match(world,tup(v.Point))
        ids,entities=selection_nodes(self.source,names,world,match,tup)
        self.selected_edges=set()
        for kind,name,_ in entities:
            if kind=='Vertex': continue
            item=self.source.getElement(name)
            for e in ([item] if kind=='Edge' else item.Edges): self.selected_edges.add(tuple(sorted(match(world,tup(v.Point)) for v in e.Vertexes)))
        # Sample the currently visible curves, not the chords between vertices.
        self.samples=[]
        for e in self.source.Edges:
            a,b=e.FirstParameter,e.LastParameter; samples=[tup(e.valueAt(a+(b-a)*t/32)) for t in range(33)]
            i,j=match(world,samples[0]),match(world,samples[-1]); self.samples.append((i,j,samples))
        super().__init__(o,ids,0,world_points=world)
        self.form.setWindowTitle(_fftr('Editar sólido con superficies curvas'))
        note=QtWidgets.QLabel(_fftr('Conserva las B-splines originales y adapta sus aristas a los nuevos nodos. Mover, girar, escalar e influencia proporcional. Sin preservación de planitud en este modo. Validación BOP al aceptar; las transformaciones que no puedan coserse se rechazan.')); note.setWordWrap(True); self.form.layout().insertWidget(2,note)
        self.form.setToolTip(_fftr((self.form.toolTip()+"\n\n"+note.text()).strip()));note.hide()
    def draw_geometry(self,pts):
        for i,j,samples in self.samples:
            a,b=pts[i]-self.world[i],pts[j]-self.world[j]
            path=[vec(p)+a*(1-k/32)+b*(k/32) for k,p in enumerate(samples)]
            sel=tuple(sorted((i,j))) in self.selected_edges
            self.line(self.overlay,path,(1.,.55,.12) if sel else (1.,.78,.13),4 if sel else 2)
    def accept(self):
        try:
            for field in self.fields+self.relative_fields+self.angle_fields+self.scale_fields+[self.radius_field]: field.interpretText()
            o=self.doc.getObject(self.obj.Name)
            if o is None or App.ActiveDocument!=self.doc or not checked_shape(o).isEqual(self.source): raise ValueError('La geometría original cambió durante la edición.')
            pts=self.preview_points(); target=[tup(o.Placement.inverse().multVec(p)) for p in pts]
            if any(math.dist(tup(p),q)>1e-9 for p,q in zip(pts,self.world_coords)):
                # Build first; no document changes on failure.
                try:build_curved(self.base_shape,self.base,target)
                except ValueError as exc:
                    from freeform_tools_organic_surface import save_organic_edit
                    out=save_organic_edit(self.doc,o,self.source,self.world_coords,[tup(p) for p in pts],exc)
                    Gui.Selection.clearSelection();Gui.Selection.addSelection(out)
                    self.cleanup();Gui.Control.closeDialog();return True
                self.doc.openTransaction('FreeForm Tools 3D: editar superficies curvas')
                try:
                    result=o if self.editable else self.doc.addObject('Part::FeaturePython','FFT3DCurvedEdit')
                    if not self.editable:
                        CurvedEditProxy(result,self.base_shape,self.base); result.Placement=o.Placement; result.ViewObject.Proxy=0; result.Label=o.Label+' — Edición curva'; result.ViewObject.ShapeColor=o.ViewObject.ShapeColor; result.ViewObject.DisplayMode='Flat Lines'
                    result.VertexOffsets=[vec(tuple(a-b for a,b in zip(p,q))) for p,q in zip(target,self.base)]
                    self.doc.recompute()
                    if result.Status!='OK' or result.Shape.isNull() or not result.Shape.isValid(): raise ValueError('No se pudo recalcular el sólido: '+result.Status)
                    if not self.editable: o.ViewObject.Visibility=False
                    result.ViewObject.Visibility=True; self.doc.commitTransaction()
                except Exception: self.doc.abortTransaction(); self.doc.recompute(); raise
                Gui.Selection.clearSelection()
            self.cleanup(); Gui.Control.closeDialog(); return True
        except Exception as exc: message(exc); report(exc); return False
