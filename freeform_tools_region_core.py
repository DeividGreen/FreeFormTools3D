"""Split BRep into axial slabs; rigid outer zones, smooth central prism twist.
Backend supplies CAD operations; the same orchestration is exercised with OCP.
"""
import math
from freeform_tools_region_math import stations,slab_box,on_station,check_volume

def region_build(cad,source,axis,low,high,angle=0.,reverse=False):
    bounds=cad.bounds(source); x,y=stations(bounds,axis,low,high)
    if not math.isfinite(angle) or abs(angle)>180: raise ValueError('Giro entre −180° y +180°.')
    a,b=bounds[axis]; pad=max(1.,b-a)
    pieces=[]
    for lo,hi in ((a-pad,x),(x,y),(y,b+pad)):
        origin,size=slab_box(bounds,axis,lo,hi)
        pieces.append(cad.single(cad.common(source,cad.box(origin,size))))
    # Default OCC quadrature is not additive on general spline surfaces.
    # Strict check first; for zero-angle cuts, a small discrepancy requires
    # independent bidirectional geometric equivalence after sewing.
    before=cad.volume(source); summed=sum(cad.volume(p) for p in pieces)
    relaxed=False
    try: check_volume(before,summed,rel=2e-6)
    except ValueError:
        if angle or not hasattr(cad,'equivalent'): raise
        check_volume(before,summed,rel=.002); relaxed=True
    # Each partition must be one planar face. Zero-angle cuts can have inner
    # wires (e.g. tubes); the prism-twist path still requires simple caps.
    def cap(p,at):
        hits=[f for f in cad.faces(p) if on_station(cad.bounds(f),axis,at)]
        if len(hits)!=1: raise ValueError('Cada corte debe atravesar una única sección plana conectada. Evita secciones separadas o ramificaciones.')
        cad.check_cap(hits[0], allow_holes=not angle); return hits[0]
    caps=[(cap(pieces[0],x),),(cap(pieces[1],x),cap(pieces[1],y)),(cap(pieces[2],y),)]
    outside=[[f for f in cad.faces(p) if not any(cad.same(f,k) for k in ks)] for p,ks in zip(pieces,caps)]
    if angle:
        middle,center,normal=cad.twist(pieces[1],axis,x if reverse else y,angle)
        outside[1]=[f for f in cad.faces(middle) if not any(on_station(cad.bounds(f),axis,t) for t in (x,y))]
        if len(outside[1])!=len(cad.faces(middle))-2: raise ValueError('No se pudieron identificar las dos bases del tramo torsionado.')
        idx=0 if reverse else 2
        outside[idx]=[cad.rotate(f,center,normal,angle) for f in outside[idx]]
    result=cad.close([f for fs in outside for f in fs])
    try: check_volume(before,cad.volume(result),rel=.002 if angle else 2e-6)
    except ValueError:
        if angle or not hasattr(cad,'equivalent'): raise
        check_volume(before,cad.volume(result),rel=.002); relaxed=True
    if relaxed: cad.equivalent(source,result)
    return result
