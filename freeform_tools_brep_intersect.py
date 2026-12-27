"""Conservative analytic CSG candidate for recognized intersecting cylinders.

One enclosing cylindrical support, globally supported plane cuts and finite
inward cylindrical tools. A planar blind end must identify a unique adjacent axial bore and have
the correct material-facing normal. Other tool ends extend
past the observed rim; unrecognized artificial faces are rejected by the
shared native face, incidence, BOP, volume and distance checks.
"""
import numpy as np
from freeform_tools_brep_compound_trim import ClipPlan


def plan(model, extension=1.):
    if model.volume is None or len(model.pending) or model.closed_atlas is not None:
        return None
    if any(r.surface.kind not in ('plane','cylinder') for r in model.regions):
        return None
    ids=model.cylinders
    outer=[k for k in ids if not model.regions[k].surface.inward]
    if len(outer)!=1 or not 2<=len(ids)<=12 or len(model.regions)>36:
        return None
    o=outer[0]; out=model.regions[o].surface
    if abs(out.sweep-360.)>1e-5:return None
    p=model.points; tol=model.settings.tolerance
    extent=max(float(np.linalg.norm(np.ptp(p,axis=0))),1.)
    if np.max(np.linalg.norm(out.radial(p),axis=1)-out.radius)>tol:return None
    neighbors={k:set() for k in range(len(model.regions))}
    for a,b in model.borders[:,2:].tolist():
        if a<0 or b<0:return None
        neighbors[a].add(b);neighbors[b].add(a)
    holes=tuple(k for k in ids if k!=o)
    caps={k:[] for k in holes}; planes=[]
    for k,r in enumerate(model.regions):
        s=r.surface
        if s.kind!='plane':continue
        if np.max((p-s.origin)@s.normal)<=tol:
            planes.append(k);continue
        # A non-global planar face is allowed only as the bottom of a bore.
        axial=[h for h in neighbors[k] if h in caps and abs(s.normal@model.regions[h].surface.axis)>1-1e-9]
        if len(axial)!=1 or not neighbors[k].issubset(set(ids)):return None
        h=axial[0]
        c=model.regions[h].surface
        if abs(s.normal@c.axis)<1-1e-9:return None
        v=p[np.unique(model.faces[r.indices])]
        if np.max(np.linalg.norm(c.radial(v),axis=1)-c.radius)>tol:return None
        caps[h].append(k)
    if len(planes)<2 or not (min(model.regions[k].surface.normal@out.axis for k in planes)<-.01 and max(model.regions[k].surface.normal@out.axis for k in planes)>.01):return None
    specs=[]
    z=(p-out.origin)@out.axis
    low,high=float(z.min())-extent,float(z.max())+extent
    specs.append((o,out.origin+low*out.axis,out.axis,out.radius,high-low))
    for k in holes:
        r=model.regions[k];c=r.surface
        if abs(c.sweep-360.)>1e-5:return None
        v=p[np.unique(model.faces[r.indices])]; z=(v-c.origin)@c.axis
        lo,hi=float(z.min()),float(z.max())
        # Bounded by observed extent, not the entire source bounding box:
        # a radial hole must not accidentally drill the opposite wall.
        margin=extension*max(c.radius*.25,2*tol)
        low,high=lo-margin,hi+margin
        ends=set()
        for j in caps[k]:
            s=model.regions[j].surface
            t=float((s.origin-c.origin)@s.normal/(c.axis@s.normal))
            if s.normal@c.axis>0:
                if 'low' in ends or abs(t-lo)>tol:return None
                low=t;ends.add('low')
            else:
                if 'high' in ends or abs(t-hi)>tol:return None
                high=t;ends.add('high')
        if high-low<=1e-8:return None
        # No source vertex may be strictly inside the proposed removed volume
        # by more than the user's tolerance (including finite cutter ends).
        z=(p-c.origin)@c.axis
        penetration=np.minimum(np.minimum(z-low,high-z),c.radius-np.linalg.norm(c.radial(p),axis=1))
        if np.max(penetration)>tol:return None
        specs.append((k,c.origin+low*c.axis,c.axis,c.radius,high-low))
    return ClipPlan(o,holes,tuple(planes),tuple(specs),extent)


def reconstruct(model):
    from freeform_tools_brep_compound_trim import build
    errors=[]
    for extension in (1.,2.,.5):
        spec=plan(model,extension)
        if spec is None:continue
        try:return build(model,spec,local_match=True),errors
        except Exception as exc:errors.append(str(exc) or type(exc).__name__)
    return None,errors
