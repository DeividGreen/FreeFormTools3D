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
        src.Shape=part.Compound(faces).copy()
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


def sew_solid(app,part,faces,tol,force_native=False,report=None,max_margin=2e-6):
    faces=list(faces);tol=float(tol)
    if not faces or not math.isfinite(tol) or not 4e-8<=tol<=max_margin:raise ValueError('Margen CAD de cosido fuera del intervalo autorizado.')
    source_tol=max(float(f.getTolerance(1)) for f in faces)
    if not math.isfinite(source_tol):raise ValueError('Tolerancia de entrada no válida.')
    limit=max(source_tol,2*tol,1e-7)
    failures=[]
    if not force_native:
        try:
            c=part.Compound(faces).copy();c.sewShape(tol)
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


def sew_adaptive(app,part,faces,geometric=.1,exact_support=False):
    """Progressively sew actual surfaces; never force stored tolerances.
    Return the achieved tolerance and classified BOP notices.
    """
    from freeform_tools_organic_policy import sewing_levels,bop,validate_basic
    faces=list(faces); failures=[]
    for tol in sewing_levels(faces,geometric):
        try:
            method=[]
            s=sew_solid(app,part,faces,tol,max_margin=.05,report=method.append)
            validate_basic(s)
            warnings=bop(s)
            return s,dict(sew_margin=tol,topological_tolerance=float(s.getTolerance(1)),warnings=warnings,sew_method=method[0] if method else 'sewing')
        except Exception as exc: failures.append('%.6g mm: %s'%(tol,str(exc)))
        if exact_support and tol<=1e-5:
            try:
                # The general fuse splitter shares true intersection edges
                # where sewing alone cannot align independently cut trims.
                # Require a bijection: no lost, multiplied or overlapping faces.
                fused,mapping=faces[0].generalFuse(faces[1:],tol)
                if len(fused.Faces)!=len(faces) or any(len(m)!=1 or len(m[0].Faces)!=1 for m in mapping):
                    raise ValueError('La intersección cambia las regiones.')
                if any(mapping[i][0].isSame(mapping[j][0]) for i in range(len(mapping)) for j in range(i)):
                    raise ValueError('Regiones superpuestas.')
                shell=part.makeShell(fused.Faces)
                s=_solid(part,shell,len(faces),max(max(float(f.getTolerance(1)) for f in faces),2*tol,1e-7))
                validate_basic(s);warnings=bop(s)
                return s,dict(sew_margin=tol,topological_tolerance=float(s.getTolerance(1)),warnings=warnings,sew_method='generalFuse')
            except Exception as exc:failures.append('Intersección: '+str(exc))
    raise ValueError('No se pudo cerrar el sólido sin comprometer la topología. '+failures[-1])
