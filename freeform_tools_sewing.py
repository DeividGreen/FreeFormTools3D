"""Bounded CAD sewing fallback. Native Surface feature in a temporary document.
Caller still validates geometry, topology, volume and BOP. No tolerance forcing.
"""
import math


def inherited_margin(faces):
    try:t=max(float(f.getTolerance(1)) for f in faces)
    except Exception:return None
    return min(t,2e-6) if math.isfinite(t) and 1e-6<t<=4e-6 else None


def _solid(part,shape,expected,limit):
    if shape.isNull() or len(shape.Shells)!=1 or not shape.Shells[0].isClosed():
        raise ValueError('No se pudo cerrar una única envolvente.')
    if len(shape.Faces)!=expected or len(shape.Shells[0].Faces)!=expected:
        raise ValueError('El cosido altera el número de caras.')
    s=part.makeSolid(shape.Shells[0])
    if s.Volume<0:s.reverse()
    if s.isNull() or not s.isValid() or len(s.Solids)!=1 or len(s.Shells)!=1 or not math.isfinite(s.Volume) or s.Volume<=1e-9:
        raise ValueError('Cosido: sólido inválido.')
    t=float(s.getTolerance(1))
    if not math.isfinite(t) or t>limit+1e-12:raise ValueError('Cosido: tolerancia topológica %.9g mm supera %.9g mm.'%(t,limit))
    return s


def _native(app,part,faces,tol):
    import Surface
    old=app.ActiveDocument; oldname=old.Name if old is not None else None
    doc=None
    try:
        try:doc=app.newDocument('FFT3DPrivateSewing',hidden=True,temporary=True)
        except TypeError:doc=app.newDocument('FFT3DPrivateSewing',hidden=True)
        src=doc.addObject('Part::Feature','InputFaces')
        src.Shape=part.makeCompound(faces).copy()
        feature=doc.addObject('Surface::Sewing','Sewing')
        feature.ShapeList=[(src,['Face%d'%(i+1) for i in range(len(src.Shape.Faces))])]
        feature.Tolerance=float(tol);feature.Nonmanifold=False
        feature.SewingOption=True;feature.DegenerateShape=True;feature.CutFreeEdges=True
        doc.recompute()
        if 'Invalid' in getattr(feature,'State',[]):raise ValueError('Surface::Sewing no pudo calcular la geometría.')
        return feature.Shape.copy()
    finally:
        try:
            if doc is not None:app.closeDocument(doc.Name)
        finally:
            if oldname is not None and (app.ActiveDocument is None or app.ActiveDocument.Name!=oldname):
                app.setActiveDocument(oldname)


def sew_solid(app,part,faces,tol,force_native=False,report=None):
    faces=list(faces);tol=float(tol)
    if not faces or not math.isfinite(tol) or not 4e-8<=tol<=2e-6:raise ValueError('Margen CAD de cosido fuera del intervalo autorizado.')
    source_tol=max(float(f.getTolerance(1)) for f in faces)
    if not math.isfinite(source_tol):raise ValueError('Tolerancia de entrada no válida.')
    limit=max(source_tol,2*tol,1e-7)
    failures=[]
    if not force_native:
        try:
            c=part.makeCompound(faces).copy();c.sewShape(tol)
            result=_solid(part,c,len(faces),limit)
            if report is not None:report("sewShape")
            return result
        except Exception as exc:failures.append('sewShape: '+str(exc))
    try:
        result=_solid(part,_native(app,part,faces,tol),len(faces),limit)
        if report is not None:report("Surface::Sewing")
        return result
    except Exception as exc:failures.append('Surface::Sewing: '+str(exc))
    raise ValueError('Cosido orgánico/compatible: '+'; '.join(failures)+' Se conserva el original.')
