"""Common dimensional policy for organic solid edits (mm, not UV units).

A small preferred fit is not a validity gate. Native kernel epsilon is
intentionally separate: it identifies topology, not artistic fidelity.
"""
import math

MAX_FACES=1200
MAX_VERTICES=2400
MAX_EDGES=4800
FIT_LEVELS=(.01,.05,.1,.25,.5)
PREFERRED_FIT=.01
DEFAULT_FIT=.1

def fit_target(diagonal):
    return max(.01,min(.1,float(diagonal)*.001))

def sewing_levels(faces,geometric=.1):
    lengths=[float(e.Length) for f in faces for e in f.Edges if float(e.Length)>1e-8]
    source=max(float(f.getTolerance(1)) for f in faces)
    # A physical sewing tolerance must not consume short existing features.
    cap=min(.05,.5*geometric,.1*min(lengths,default=geometric))
    cap=max(1e-7,cap)
    # Existing tolerances are not permission to increase them.
    return sorted(set([1e-7]+[x for x in (1e-6,1e-5,.0001,.001,.005,.01,.025,.05,cap) if 1e-7<x<=cap]))

def bop(shape):
    from freeform_tools_brep_validation import check_bop
    return check_bop(shape,advisory=True,organic=True)

def validate_basic(s):
    if (s.isNull() or len(s.Solids)!=1 or len(s.Shells)!=1 or
        not s.Shells[0].isClosed() or not s.isValid() or
        not math.isfinite(s.Volume) or s.Volume<=0):
        raise ValueError('Se requiere un sólido válido y cerrado, de volumen positivo.')

def warnings_text(info):
    return '; '.join(str(x) for x in info.get('warnings',[]))


def boundary_euler(shape):
    """Euler characteristic of the boundary, not isolated internal markers.

    Native booleans can store INTERNAL vertices in a face (e.g. tangency
    points) that are not cells of its boundary. They must not count as new
    connected components. Degenerate pole vertices still participate.
    """
    vertices=sum(str(v.Orientation) not in ('Internal','External') for v in shape.Vertexes)
    edges=sum(float(e.Length)>1e-9 and str(e.Orientation) not in ('Internal','External') for e in shape.Edges)
    return vertices-edges+sum(2-len(f.Wires) for f in shape.Faces)


def solid_bop(shape):
    """Common BOP gate for native CAD solid operations, not mesh reconstruction."""
    validate_basic(shape)
    return bop(shape)


def operation_bop(cad,shape):
    """Native solid adapters opt in explicitly; open surfaces and external
    test adapters retain their original validation contract."""
    cad.basic(shape)
    validator=getattr(cad,'solid_bop',None)
    if validator is None and getattr(cad,'organic_policy',False):validator=getattr(cad,'organic_bop',None)
    if validator is not None and not getattr(cad,'allow_open',False):
        return list(validator(shape))
    err=cad.bop_error(shape)
    if err:raise ValueError('BOP validation: '+str(err)[:1600])
    return []


def store_warnings(obj,warnings,merge=False):
    """Keep warnings inspectable on saved CAD objects, without duplicate props."""
    previous=list(getattr(obj,'FFT3DGeometryWarnings',[])) if merge else []
    values=list(dict.fromkeys(previous+list(warnings)))
    if values or hasattr(obj,'FFT3DGeometryWarnings'):
        if not hasattr(obj,'FFT3DGeometryWarnings'):
            obj.addProperty('App::PropertyStringList','FFT3DGeometryWarnings','FreeForm Tools 3D')
            obj.setEditorMode('FFT3DGeometryWarnings',1)
        if list(obj.FFT3DGeometryWarnings)!=values:obj.FFT3DGeometryWarnings=values
    return values


def record_solid_warnings(obj,shape):
    """Evaluate the actual accepted shape, clearing stale warnings on re-edits."""
    warnings=solid_bop(shape)
    store_warnings(obj,warnings)
    if warnings:
        import FreeCAD as App
        App.Console.PrintWarning('FreeForm Tools 3D: avisos BOP del resultado: '+'; '.join(dict.fromkeys(warnings))+'\n')
    return warnings
