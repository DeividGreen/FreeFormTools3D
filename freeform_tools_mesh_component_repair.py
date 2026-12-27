"""Transactional preparation of multiple edge-connected shells for union.

Never publish a partially repaired assembly, silently delete a component,
or turn a negatively oriented cavity into positive material.
"""
import numpy as np
from freeform_tools_mesh_inspect import inspect
from freeform_tools_mesh_progressive import compact, progressive_candidate, defect_score
from freeform_tools_mesh_union import face_components,union_candidates
from freeform_tools_brep_regions import _groups

def prepare_components(report,native_arrays,log,progress):
    import Mesh
    p,f=report.points,report.faces
    points=[];faces=[];offset=0;changes=[]
    for i,ids in enumerate(_groups(face_components(f))):
        progress('Preparación de componente %d'% (i+1))
        q,g=compact(p,f[ids]);r=inspect(q,g)
        # Negative closed shells may be cavity boundaries. Open shells with
        # nonpositive signed volume are also ambiguous: never invert here.
        if r.signed_volume<=0:raise ValueError('Nonpositive component; cavity or fragment preserved.')
        if not r.clean_topology:
            m=Mesh.Mesh([tuple(x) for x in q[g].reshape(-1,3)])
            proposal=progressive_candidate(r,m,native_arrays,log,progress)
            if proposal is None:raise ValueError('Component %d could not be closed independently.'%(i+1))
            q,g,detail=proposal
            r=inspect(q,g)
            if not r.clean_topology:raise ValueError('Invalid repaired component.')
            changes.append(dict(component=i+1,**detail))
        points.append(q);faces.append(g+offset);offset+=len(q)
    if not changes:return None,changes
    q=np.concatenate(points);g=np.concatenate(faces)
    # No point weld across different shells; coincident shells are not a
    # positive-volume overlap by definition and must not be forced together.
    r=inspect(q,g)
    if r.components!=report.components:raise ValueError('Unexpected component connectivity.')
    return r,changes

def component_union_candidates(report,native_arrays,log,progress,ensure_openscad=None):
    if report.components<2 or not defect_score(report):return
    try:prepared,steps=prepare_components(report,native_arrays,log,progress)
    except InterruptedError:raise
    except Exception as exc:log('Component preparation: '+str(exc));return
    if prepared is None:return
    log('Prepared %d defective components for common union.'%len(steps))
    progress('Unión de componentes reparados')
    for tag,q,g,changes in union_candidates(prepared,native_arrays,log,ensure_openscad=ensure_openscad):
        yield tag+' · progressive preparation',q,g,dict(changes,component_repairs=steps)
