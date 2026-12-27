"""Bend-only recovery of contacts caused by chordal approximation.

Refine on the original triangulation, reapply exactly the requested field,
and revalidate. Never adjust the deformation or accept intersecting output.
"""
import time
from freeform_tools_mesh_bend_core import deform_bend_mesh,angular_travel
from freeform_tools_mesh_ffd import validate,refine_facets,MAX_FACES
from freeform_tools_mesh_axial import deformation_marks


def verified_bend(points,faces,field,tolerance,log=None,limit=MAX_FACES,max_retries=2,max_seconds=20.):
    from freeform_tools_mesh_cad import verified_native,NativeMeshError,report_intersections
    log=log or (lambda msg:None)
    q,f,info,p=deform_bend_mesh(points,faces,field,tolerance,limit=limit,return_reference=True)
    before=validate(points,faces);initial_count=len(f)
    start=None
    for attempt in range(max_retries+1):
        try:
            mesh,note=verified_native(q,f,allow_exact=True,log=log)
        except NativeMeshError as exc:
            if exc.failures!=('Autointersecciones detectadas por FreeCAD.',):raise
            if start is None:start=time.monotonic()
            # Include all mapped native participants, not only the bounded
            # sample of pairs returned by the exact narrow-phase audit.
            ids=sorted(set(exc.details.get('source_ids',[]))|set(exc.details.get('repair_ids',[])))
            if len(ids)==0 or attempt==max_retries or time.monotonic()-start>=max_seconds:
                raise
            try:
                # The reported IDs refer to the current deformed facets,
                # not the original unrefined mesh. Their reference triangles
                # have precisely the same incidence.
                report_intersections(exc,q,f,log)
                pp,ff=refine_facets(p,f,ids,limit=limit)
                validate(pp,ff)
                # Refined reference must itself still be a valid native mesh.
                verified_native(pp,ff,allow_exact=True,log=log)
                qq=field(pp);v=validate(qq,ff)
                _,_,_,error,angular=deformation_marks(pp,ff,field,tolerance,angular_travel=angular_travel)
                log('Bend — local contact refinement %d: %d → %d triangles.'%(attempt+1,len(f),len(ff)))
            except (ValueError,RuntimeError,TypeError) as retry_error:
                log('Bend — local contact refinement unavailable: '+str(retry_error))
                raise exc from retry_error
            p,f,q=pp,ff,qq
            info.update(error=error,angular_step=angular,volume=v,volume_error_percent=100*(v/before-1))
            continue
        if attempt:
            info['warnings']=list(info['warnings'])+['Reintento automático correcto: %d → %d triángulos.'%(initial_count,len(f))]
            info['contact_refinement_passes']=attempt
        return mesh,note,info
    raise AssertionError('unreachable')
