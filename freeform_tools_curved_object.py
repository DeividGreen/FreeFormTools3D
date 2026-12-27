"""Preserve existing BRep faces when extruding a planar polygonal face."""
import math
import FreeCAD as App
import Part
from freeform_tools_solid_object import vec, xyz, match
from freeform_tools_solid_math import loop_from_edges, planar_convex, edges, normal
from freeform_tools_curved_math import extrusion_ring
from freeform_tools_profile_object import root_coordinates


def is_curved_family(o):
    return getattr(getattr(o,'Proxy',None),'Type',None) in ('FFT3D_LocalTwist','FFT3D_TwistedSolid','FFT3D_CurvedEdit','FFT3D_CurvedLocalTwist') or getattr(o,'FFT3DGeometry','')=='CurvedBRep'


def checked_shape(o,organic=False):
    root_coordinates(o); s=o.Shape
    if s.isNull() or len(s.Solids)!=1 or not s.isValid():
        raise ValueError('Se requiere un único sólido BRep cerrado y válido. Si procede de CurvedArray, comprueba la propiedad Solid; una superficie abierta no es un sólido.')
    if s.ShapeType!='Solid':
        # External workbenches may wrap their single solid in a compound.
        # Never discard loose geometry or silently change FaceN/EdgeN/VertexN.
        if s.ShapeType not in ('Compound','CompSolid'): raise ValueError('Tipo de geometría no admitido.')
        solid=s.Solids[0]
        for attr in ('Faces','Edges','Vertexes'):
            a,b=getattr(s,attr),getattr(solid,attr)
            if len(a)!=len(b) or any(not x.isSame(y) for x,y in zip(a,b)):
                raise ValueError('El contenedor incluye elementos adicionales o su numeración no coincide. Crea una copia simple del sólido.')
        s=solid
    if len(s.Shells)!=1 or not s.isValid() or s.Volume<=1e-9:
        raise ValueError('Se requiere un sólido válido con una sola envolvente, sin cavidades cerradas.')
    if organic:
        from freeform_tools_organic_policy import MAX_FACES,MAX_VERTICES,MAX_EDGES
        if len(s.Vertexes)>MAX_VERTICES or len(s.Faces)>MAX_FACES or len(s.Edges)>MAX_EDGES:
            raise ValueError('Presupuesto de topología CAD superado.')
    elif len(s.Vertexes)>500 or len(s.Faces)>500: raise ValueError('Límite: 500 vértices y 500 caras.')
    return s


def face_loop(face,points):
    if len(face.Wires)!=1: raise ValueError('No se admiten caras con agujeros.')
    pairs=[]
    for e in face.Edges:
        if len(e.Vertexes)!=2: raise ValueError('Arista cerrada o degenerada no admitida.')
        pairs.append(tuple(match(points,xyz(v.Point)) for v in e.Vertexes))
    return loop_from_edges(pairs)


def straight(e):
    return len(e.Vertexes)==2 and math.isclose(e.Length,math.dist(*(xyz(v.Point) for v in e.Vertexes)),rel_tol=1e-8,abs_tol=1e-7)


def extrusion_data(s,name):
    f=s.getElement(name)
    if f.ShapeType!='Face' or type(f.Surface).__name__!='Plane' or not all(straight(e) for e in f.Edges):
        raise ValueError('La cara a extruir debe ser plana y tener aristas rectas.')
    points=[xyz(v.Point) for v in s.Vertexes]; loop=face_loop(f,points)
    if not planar_convex(points,loop): raise ValueError('La cara seleccionada debe ser convexa y sin vértices colineales.')
    n=normal(points,loop); c=f.CenterOfMass
    eps=max(1e-6,min(1e-3,s.BoundBox.DiagonalLength*1e-6))
    inside_plus=s.isInside(c+vec(n)*eps,eps*.1,False); inside_minus=s.isInside(c-vec(n)*eps,eps*.1,False)
    if inside_plus==inside_minus: raise ValueError('No se pudo determinar la normal exterior de forma segura.')
    if inside_plus: loop=tuple(reversed(loop)); n=tuple(-x for x in n)
    if len(points)+len(loop)>500 or len(s.Faces)+len(loop)>500: raise ValueError('La extrusión supera el límite de topología.')
    return f,points,loop,n


def polygon(points):
    vs=[vec(p) for p in points]; return Part.Face(Part.makePolygon(vs+[vs[0]]))


def close_faces(faces,points,edge_count,thorough=True):
    if any(f.isNull() or f.ShapeType!='Face' or not f.isValid() for f in faces): raise ValueError('Una cara reconstruida no es válida.')
    shell=Part.makeShell(faces)
    if shell.isNull() or not shell.isClosed() or not shell.isValid(): raise ValueError('No se pudo coser una envolvente cerrada sin alterar sus aristas.')
    s=Part.makeSolid(shell)
    if s.isNull() or not s.isValid() or s.Volume<=1e-9 or len(s.Solids)!=1: raise ValueError('No se obtuvo un sólido válido.')
    if len(s.Vertexes)!=len(points) or len(s.Edges)!=edge_count or len(s.Faces)!=len(faces): raise ValueError('La reconstrucción no conserva la topología esperada.')
    for v in s.Vertexes: match(points,xyz(v.Point))
    if thorough:
        from freeform_tools_organic_policy import solid_bop
        solid_bop(s)
    return s


def validate_extrusion_volume(source,result,added,build_extension):
    """Legacy external-adapter regression helper (not used by native extrusion).

    Fast mass balance, with independent geometric fallback for curved BReps.

    Shape.Volume uses the kernel's default quadrature. Resealing the same
    curved faces can change its integration reference and numerical error.
    Never relax the test on volume alone: the independent extension must have
    its exact polygonal volume and no volumetric intersection with the source.
    """
    before,after=source.Volume,result.Volume
    expected=before+added
    if not all(math.isfinite(v) and v>0 for v in (before,after,added,expected)):
        raise ValueError('Volumen de extrusión no válido.')
    if math.isclose(after,expected,rel_tol=2e-6,abs_tol=1e-6):
        return False
    detail=('Volumen previsto %.9g mm³; obtenido %.9g mm³; diferencia %+.9g mm³.'
            %(expected,after,after-expected))
    # This is an upper bound on the numerical discrepancy, not an overlap
    # tolerance. BOP and the independent common operation must both succeed.
    if not math.isclose(after,expected,rel_tol=.002,abs_tol=1e-6):
        raise ValueError('Discrepancia de volumen superior al 0,2 %. '+detail)
    try:
        extension=build_extension()
        if not math.isclose(extension.Volume,added,rel_tol=2e-6,abs_tol=1e-6):
            raise ValueError('El volumen de la extensión aislada no coincide.')
        overlap=source.common(extension)
        if overlap.isNull() or not overlap.isValid():
            raise ValueError('La intersección booleana no se pudo validar.')
        if overlap.Solids:
            raise ValueError('La extensión se solapa con el sólido original.')
    except Exception as exc:
        raise ValueError('No se pudo confirmar una extrusión sin solapamientos. '+detail+' '+str(exc)) from exc
    return True


def extrude_brep(s,name,distance,factor):
    s=s.copy()
    f,p,loop,n=extrusion_data(s,name); new=extrusion_ring(p,loop,n,distance,factor)
    # Use face index, not geometric equality; retain all other surfaces verbatim.
    index=int(name[4:])-1
    faces=[face for i,face in enumerate(s.Faces) if i!=index]
    cap=polygon(new); sides=[]
    for j,i in enumerate(loop):
        k=(j+1)%len(loop); sides.append(polygon([p[i],p[loop[k]],new[k],new[j]]))
    result=close_faces(faces+[cap]+sides,p+new,len(s.Edges)+2*len(loop))
    added=f.Area*distance*(1+factor+factor*factor)/3
    def extension():
        # Independent closed frustum with the original cap as its base.
        base=[p[i] for i in loop]
        return close_faces([polygon(list(reversed(base))),cap.copy()]+[side.copy() for side in sides],base+new,3*len(loop))
    from freeform_tools_extrusion_geometry import confirm_frustum
    confirm_frustum(s,result,extension(),added)
    return result
