"""Native FreeCAD adapter for C0 continuity preparation; no extra dependency."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import math
import FreeCAD as App
import FreeCADGui as Gui
import Part
import freeform_tools_commands as common
from freeform_tools_curved_object import checked_shape
from freeform_tools_prepare_core import intervals,normalize

class CAD:
    def faces(self,s): return list(s.Faces)
    def volume(self,s): return s.Volume
    def basic(self,s):
        if s.isNull() or not s.isValid() or len(s.Solids)!=1 or len(s.Shells)!=1 or s.Volume<=1e-9:
            raise ValueError('Se requiere un sólido cerrado, válido y de una sola envolvente.')
    def bop_error(self,s):
        try:
            issues=s.check(True)
            return str(issues) if issues else ''
        except Exception as exc: return str(exc)
    def edge_intervals(self,e):
        c=e.Curve; a,b=e.FirstParameter,e.LastParameter
        if type(c).__name__!='BSplineCurve': return [(a,b)]
        return intervals(a,b,c.getKnots(),c.getMultiplicities(),c.Degree)
    def has_c0_edges(self,s): return any(len(self.edge_intervals(e))>1 for e in s.Edges)
    def orient(self,f,ref,p):
        u,v=ref.Surface.parameter(p); a=ref.normalAt(u,v)
        u,v=f.Surface.parameter(p); b=f.normalAt(u,v)
        if a.dot(b)<0: f.reverse()
        return f
    def planar(self,f):
        if not any(len(self.edge_intervals(e))>1 for e in f.Edges): return [f]
        wires=[]
        for w in [f.OuterWire]+[w for w in f.Wires if not w.isSame(f.OuterWire)]:
            edges=[]
            for e in w.OrderedEdges:
                c=e.Curve; parts=[]
                for a,b in self.edge_intervals(e):
                    cc=c.copy()
                    if type(cc).__name__=='BSplineCurve': cc.segment(a,b)
                    parts.append(cc.toShape(a,b))
                if str(e.Orientation)=='Reversed':
                    parts.reverse()
                    for p in parts: p.reverse()
                edges.extend(parts)
            wire=Part.Wire(edges)
            if not wire.isClosed() or not wire.isValid(): raise ValueError('El contorno plano reconstruido no es válido.')
            wires.append(wire)
        cap=Part.Face(wires[0]) if len(wires)==1 else Part.makeFace(wires,'Part::FaceMakerBullseye')
        if cap.ShapeType!='Face' or len(cap.Wires)!=len(f.Wires) or not cap.isValid(): raise ValueError('No se pudo reconstruir la cara plana.')
        if not math.isclose(f.Area,cap.Area,rel_tol=.001,abs_tol=1e-7): raise ValueError('El área de la cara plana no coincide.')
        return [self.orient(cap,f,f.CenterOfMass)]
    def split_face(self,f):
        s=f.Surface; kind=type(s).__name__
        if kind=='Plane': return self.planar(f)
        if kind!='BSplineSurface': return [f]
        a,b,c,d=f.ParameterRange
        us=intervals(a,b,s.getUKnots(),s.getUMultiplicities(),s.UDegree)
        vs=intervals(c,d,s.getVKnots(),s.getVMultiplicities(),s.VDegree)
        if len(us)*len(vs)==1:return [f]
        if s.isUPeriodic() or s.isVPeriodic() or len(f.Wires)!=1:
            raise ValueError('B-spline C0 con agujeros o periódica: todavía no admitida.')
        if len(us)*len(vs)>500: raise ValueError('Demasiadas divisiones por continuidad.')
        # Check that the actual trim is the full UV rectangle; never fill a trimmed-off region.
        full=s.copy(); full.segment(a,b,c,d); full=full.toShape()
        if not math.isclose(full.Area,f.Area,rel_tol=.001,abs_tol=1e-7): raise ValueError('La cara no ocupa todo su rectángulo UV.')
        # Check the trim in UV, not costly 3D closest-point projections.
        for e in f.Edges:
            pc,lo,hi=f.curveOnSurface(e)
            uv=[pc.value(lo+(hi-lo)*i/16) for i in range(17)]
            eps=max(b-a,d-c)*1e-7
            if not any(all(abs(getattr(p,k)-v)<=eps for p in uv) for k,v in (('x',a),('x',b),('y',c),('y',d))):
                raise ValueError('El contorno UV no es rectangular.')
        parts=[]
        for u0,u1 in us:
            for v0,v1 in vs:
                q=s.copy(); q.segment(u0,u1,v0,v1); g=q.toShape()
                if not g.isValid(): raise ValueError('Parche B-spline no válido.')
                if str(g.Orientation)!=str(f.Orientation):g.reverse()
                parts.append(g)
        return parts
    def sew(self,faces):
        c=Part.makeCompound(faces); c.sewShape(1e-7)
        if len(c.Shells)!=1 or not c.Shells[0].isClosed():raise ValueError('No se pudo coser una única envolvente cerrada.')
        s=Part.makeSolid(c.Shells[0])
        if s.Volume<0:s.reverse()
        return s
    def check_bounds(self,a,b):
        x,y=a.optimalBoundingBox(False,False),b.optimalBoundingBox(False,False)
        tol=max(1e-6,x.DiagonalLength*1e-6)
        if any(abs(getattr(x,k)-getattr(y,k))>tol for k in ('XMin','XMax','YMin','YMax','ZMin','ZMax')):raise ValueError('Las dimensiones exteriores han cambiado.')

class PrepareCommand:
    def GetResources(self):return {'Pixmap':common.ICONS+'/prepare.svg','Accel':'J, N','MenuText':_fftr('Preparar geometría CAD (continuidad C0)'),'ToolTip':_fftr('Analiza BOP y separa discontinuidades C0 en una copia independiente; no suaviza ni convierte a malla. J, N.')}
    def IsActive(self):return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        doc=App.ActiveDocument
        try:
            if hasattr(Gui.Control,'activeDialog') and Gui.Control.activeDialog():raise ValueError('Cierra primero el panel de tareas activo.')
            sel=Gui.Selection.getSelection()
            if len(sel)!=1:raise ValueError('Selecciona un único sólido en el árbol.')
            o=sel[0]; source=checked_shape(o).copy(); result,info=normalize(CAD(),source)
            if info is None:
                common.message('El sólido ya supera BOP. No necesita preparación. No se ha modificado.');return
            doc.openTransaction('FreeForm Tools 3D: preparar CAD')
            try:
                out=doc.addObject('Part::Feature','FFT3DPreparedCAD');out.Label=o.Label+' — CAD preparado';out.Shape=result
                doc.recompute(); CAD().basic(out.Shape)
                if CAD().bop_error(out.Shape):raise ValueError('La copia final no supera BOP.')
                o.ViewObject.Visibility=False;out.ViewObject.Visibility=True;doc.commitTransaction()
            except Exception:doc.abortTransaction();doc.recompute();raise
            Gui.Selection.clearSelection();Gui.Selection.addSelection(out)
            common.message('Preparación correcta. BOP sin errores. Caras: %(before)d → %(after)d. Volumen (integración del núcleo): %(volume_before).8g → %(volume_after).8g mm³. Original conservado.'%info)
        except Exception as exc:common.message(exc);common.report(exc)
Gui.addCommand('FFT3D_PrepareCAD',PrepareCommand())
