"""Geometric fidelity and OCCT topological precision are distinct quantities."""
import math
import re


def topology_budget(shape, geometric):
    """Native tolerance acceptance at hundredth-mm or coarser scale.
    Never change stored tolerances or tie remote faces to the shortest edge.
    Geometry, topology and BOP must still pass independently.
    """
    return max(.01,math.ceil(float(geometric)*100-1e-10)/100)



def check_topology(shape, geometric):
    observed=float(shape.getTolerance(1))
    budget=topology_budget(shape,geometric)
    if not math.isfinite(observed) or observed>budget:
        raise ValueError('Topological tolerance %.9g mm exceeds local budget %.9g mm.'%(observed,budget))
    return observed,budget


def check_bop(shape, advisory=False, organic=False):
    """Only explicitly classified notices may be advisory.

    Organic CAD also permits small-edge and C0 diagnostics, not the
    mesh-to-BRep reconstruction policy.

    Unknown, unclassified, self-intersection, altered incidence and other
    BOP problems are not accepted. The caller must also check basic validity,
    closed topology, volume, and two-way deviation against the original.
    """
    try:
        problems=shape.check(True)
        if not problems:return []
        message=str(problems)
    except Exception as exc:
        message=str(exc)
    if advisory:
        # FreeCAD 1.x/26.x prints one line per OCCT status. Avoid substring
        # whitelisting: a mixed critical/advisory report is a hard failure.
        lines=[l.strip() for l in message.splitlines() if l.strip()]
        statuses=r'InvalidCurveOnSurface'
        if organic:statuses=r'(?:InvalidCurveOnSurface|TooSmallEdge|GeomAbs_C0)'
        errors=[l for l in lines if re.fullmatch(r'Error in (?:Edge|Face): (?:BOPAlgo[ _]|BRepCheck[ _])?'+statuses,l)]
        if errors and all(l in errors or l.startswith('BOP check found the following errors:') for l in lines):
            basic=shape.check(False)
            if not basic and (not organic or shape.isValid()):return errors
    raise ValueError('BOP validation: '+message[:1600])
