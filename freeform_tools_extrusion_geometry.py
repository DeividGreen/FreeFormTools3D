"""Native CAD extrusion validation by topology and actual material sets.

Mass integration is a diagnostic only once the swept solid and resulting
boundary have been geometrically established. Never accept a failed boolean
or an open shell on the basis of a plausible volume.
"""
import math
import FreeCAD as App
import Part
from freeform_tools_organic_policy import solid_bop,fit_target


def report_balance(source,result,tool,inward,reference=None):
    before,after,amount=source.Volume,result.Volume,tool.Volume
    if not all(math.isfinite(x) and x>0 for x in (before,after,amount)):
        raise ValueError('Volumen de sólido o herramienta no válido.')
    expected=before+(-amount if inward else amount)
    delta=after-expected
    if not math.isclose(after,expected,rel_tol=1e-5,abs_tol=1e-7):
        App.Console.PrintMessage('FreeForm Tools 3D: diferencia de integración de volumen %+.6g mm³; geometría de extrusión comprobada.\n'%delta)
    if reference is not None and not math.isclose(amount,reference,rel_tol=1e-5,abs_tol=1e-7):
        App.Console.PrintMessage('FreeForm Tools 3D: volumen teórico de herramienta %.6g mm³, medido %.6g mm³.\n'%(reference,amount))
    return delta


def checked_boolean(shape):
    # A successful FreeCAD common/cut with no material is an empty compound.
    # A null or invalid result is a failed verification, not an empty set.
    if shape.isNull() or not shape.isValid():
        raise ValueError('No se pudo verificar la intersección CAD de la extrusión.')
    return shape


def check_material(source,tool,inward):
    solid_bop(source);solid_bop(tool)
    if inward:
        # Containment is a set difference, not equality of two independent
        # quadratures of a possibly very thin trimmed B-spline solid.
        outside=checked_boolean(tool.cut(source))
        if outside.Solids:raise ValueError('El vaciado atraviesa el sólido o invade una cavidad existente.')
        overlap=checked_boolean(source.common(tool))
        if not overlap.Solids:raise ValueError('El vaciado no alcanza material del sólido.')
    else:
        overlap=checked_boolean(source.common(tool))
        if overlap.Solids:raise ValueError('La extensión invade el sólido original.')


def check_blind(source,index,tool,distance):
    face=source.Faces[index];rim=Part.Compound(face.Wires)
    # Account for existing kernel edge tolerance, without permitting a
    # macroscopic contact outside the entrance.
    inherited=max(float(face.getTolerance(1)),float(tool.getTolerance(1)),1e-7)
    tol=max(1e-6,min(.01,2*inherited,abs(distance)*.02))
    for i,f in enumerate(source.Faces):
        if i==index:continue
        hit=f.common(tool)
        if hit.isNull():continue
        if not hit.isValid() or hit.Faces:raise ValueError('El vaciado alcanza otra cara del sólido.')
        points=[v.Point for v in hit.Vertexes]
        for e in hit.Edges:points.extend(e.discretize(Number=17))
        if any(Part.Vertex(p).distToShape(rim)[0]>tol for p in points):
            raise ValueError('El vaciado alcanza otra cara del sólido.')


def boundary_check(faces,result,distance):
    """Check both directions against the intended source+prism boundary."""
    from freeform_tools_organic_surface import verify_exact_shell
    from types import SimpleNamespace
    tol=max(1e-6,min(fit_target(result.BoundBox.DiagonalLength),abs(distance)*.1))
    verify_exact_shell(SimpleNamespace(Faces=faces),result,tol)


def sweep(source,index,direction,distance,prefer_shell=False):
    """Build the exact shifted face and walls; retain existing BRep faces.

    Curved extrusion keeps the native boolean as its usual route. If mass
    integration disagrees or the boolean fails, reconstruct the boundary
    explicitly by removing the common base from the two sets of faces.
    Planar extrusion prefers the explicit shell to preserve editing seams.
    """
    source=source.copy()
    if not 0<=index<len(source.Faces):raise ValueError('Cara no encontrada.')
    fs=list(source.Faces);f=fs[index]
    delta=App.Vector(*map(float,direction))*distance
    tool=f.extrude(delta)
    inward=distance<0
    check_material(source,tool,inward)
    if inward:check_blind(source,index,tool,distance)
    base=[i for i,q in enumerate(tool.Faces) if q.isSame(f)]
    if len(base)!=1:
        # Sweeping a native face normally carries exactly the original
        # base TShape. Do not select by area alone (the translated cap has
        # the same area); fail explicitly if topology is not identifiable.
        raise ValueError('No se pudo identificar la base de unión de la extrusión.')
    sides=[q for i,q in enumerate(tool.Faces) if i!=base[0]]
    if inward:
        sides=[q.copy() for q in sides]
        for q in sides:q.reverse()
    faces=fs[:index]+fs[index+1:]+sides
    failures=[]
    boolean=None
    def boolean_result():
        q=source.cut(tool) if inward else source.fuse(tool)
        solid_bop(q)
        return q
    if not prefer_shell:
        try:
            boolean=boolean_result()
            expected=source.Volume+(-tool.Volume if inward else tool.Volume)
            if math.isclose(boolean.Volume,expected,rel_tol=1e-5,abs_tol=1e-7):
                return boolean
        except Exception as exc:failures.append('Booleana: '+str(exc))
    # Exact construction: checked material relations + unmodified source
    # faces + the real swept boundary (not refitted).
    try:
        shell=Part.makeShell(faces)
        if shell.isNull() or not shell.isClosed() or not shell.isValid():
            raise ValueError('No se pudo cerrar la envolvente de la extrusión.')
        result=Part.makeSolid(shell)
        solid_bop(result)
        if len(result.Faces)!=len(faces):raise ValueError('El cosido cambia las regiones de la extrusión.')
        report_balance(source,result,tool,inward)
        return result
    except Exception as exc:failures.append('Envolvente: '+str(exc))
    try:
        if boolean is None:boolean=boolean_result()
        boundary_check(faces,boolean,distance)
        report_balance(source,boolean,tool,inward)
        return boolean
    except Exception as exc:failures.append('Contraste geométrico: '+str(exc))
    # Last alternative, controlled sewing of the same original faces.
    try:
        from freeform_tools_sewing import sew_adaptive
        result,_=sew_adaptive(App,Part,faces,geometric=min(.1,abs(distance)*.5),exact_support=True)
        solid_bop(result)
        boundary_check(faces,result,distance)
        report_balance(source,result,tool,inward)
        return result
    except Exception as exc:failures.append('Cosido: '+str(exc))
    raise ValueError('No se pudo reconstruir la extrusión con una envolvente válida. '+'; '.join(failures))


def confirm_frustum(source,result,tool,reference):
    """The frustum and edited shell are constructed independently from
    the same explicit polygon rings. Validate material intersection even
    when measured volumes happen to agree."""
    check_material(source,tool,False)
    solid_bop(result)
    return report_balance(source,result,tool,False,reference)


def confirm_relief(source,result,old,new,bounds,distance):
    """Only invoked when a valid smooth relief has contradictory mass data."""
    a,b,c,d=bounds
    x,y,z,w=new.ParameterRange
    count=0
    for u in (.35,.5,.65):
        for v in (.35,.5,.65):
            p=old.valueAt(a+(b-a)*u,c+(d-c)*v)
            q=new.valueAt(x+(y-x)*u,z+(w-z)*v)
            span=(q-p).Length
            if span<=1e-8:continue
            tol=max(1e-8,min(.001,span*.02))
            mid=(p+q)*.5
            before=source.isInside(mid,tol,False)
            after=result.isInside(mid,tol,False)
            if (before,after)!=(distance<0,distance>0):
                raise ValueError('El relieve no produce el cambio de material solicitado.')
            count+=1
    if not count:raise ValueError('No se pudo verificar el cambio de material del relieve.')
    App.Console.PrintMessage('FreeForm Tools 3D: sentido del relieve comprobado por presencia de material, pese a la diferencia de volumen.\n')
