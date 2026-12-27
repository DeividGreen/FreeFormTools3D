"""Read-only diagnostics for mesh recognition and native CAD surface types.

Counts and areas are inventories, not a proof of region-to-face correspondence.
Never used as an acceptance gate.
"""
from collections import Counter
import math
import numpy as np

KINDS = ('plane','cylinder','cone','sphere','torus','bspline','other','pending')
PALETTE = ((.24,.67,.95),(.98,.65,.14),(.93,.35,.68),(.18,.83,.68),
           (.62,.38,.86),(.91,.88,.25),(.65,.65,.67),(.91,.25,.19))
NAMES = ('Planos','Cilindros','Conos','Esferas','Toroides','B-spline','Otras superficies','Sin identificar')
NATIVE = {'Plane':'plane','Cylinder':'cylinder','Cone':'cone','Sphere':'sphere',
          'Toroid':'torus','Torus':'torus','BSplineSurface':'bspline','BezierSurface':'other'}

def finite(value):
    try:
        v = float(value)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None

def kind(surface):
    k = getattr(surface,'kind','other')
    return k if k in KINDS[:-1] else 'other'

def type_labels(model):
    """Fixed color per surface type, including every unassigned triangle."""
    lut = np.array([KINDS.index(kind(r.surface)) for r in model.regions], dtype=int)
    labels = np.asarray(model.labels)
    out = np.full(labels.shape, KINDS.index('pending'),dtype=int)
    valid = (labels >= 0) & (labels < len(lut))
    out[valid] = lut[labels[valid]]
    return out

def recognition_inventory(model):
    tri = model.points[model.faces]
    area = np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)*.5
    labels = type_labels(model)
    total = float(area.sum())
    counts = Counter(kind(r.surface) for r in model.regions)
    types = {}
    for i,k in enumerate(KINDS):
        mask = labels == i
        a = float(area[mask].sum())
        types[k] = dict(regions=int(counts[k]), triangles=int(mask.sum()), area_mm2=a,
                        area_percent=100*a/total if total else 0.)
    regions = []
    for i,r in enumerate(model.regions):
        s = r.surface
        regions.append(dict(id=i, kind=kind(s), triangles=len(r.indices), area_mm2=float(r.area),
                            vertex_residual_mm=finite(getattr(s,'residual',None)),
                            facet_deviation_mm=finite(getattr(s,'facet',None)),
                            rms_mm=finite(getattr(s,'rms',None)),
                            spline_sample_peak_mm=finite(getattr(s,'peak',None))))
    rejected = [dict(kind=kind(s), vertex_residual_mm=finite(getattr(s,'residual',None)),
                     facet_deviation_mm=finite(getattr(s,'facet',None))) for s in getattr(model,'rejected',[])]
    from dataclasses import asdict
    return dict(types=types,regions=regions,rejected=rejected,
                tolerance_mm=float(model.settings.tolerance),settings=asdict(model.settings),
                seconds=float(model.seconds),pending_reasons=dict(model.reasons),
                freeform_issues=[(int(n),str(s)) for n,s in getattr(model,'freeform_issues',[])],
                total_area_mm2=total)

def native_inventory(shape):
    types = {k:dict(faces=0,area_mm2=0.,area_percent=0.) for k in KINDS[:-1]}
    native_types = Counter()
    triangles = 0
    for face in shape.Faces:
        native = type(face.Surface).__name__
        native_types[native]+=1
        k = NATIVE.get(native,'other')
        types[k]['faces'] += 1
        types[k]['area_mm2'] += float(face.Area)
        # This is an indicator, not a claim that every triangular planar face is a mesh facet.
        if k == 'plane' and len(face.Wires)==1 and len(face.Edges)==3:
            if all(type(e.Curve).__name__ in ('Line','LineSegment') for e in face.Edges):
                triangles += 1
    total = sum(v['area_mm2'] for v in types.values())
    for row in types.values():
        row['area_percent'] = 100*row['area_mm2']/total if total else 0.
    return dict(types=types,native_types=dict(native_types),triangular_planar_faces=triangles,
                total_area_mm2=total,total_faces=sum(native_types.values()))
