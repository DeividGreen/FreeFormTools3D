"""Bounded scaffold alternatives. VTK is optional, never installed automatically."""
import hashlib
import numpy as np


def fingerprint(p, f):
    # Detect exact repeats, not merely equal face counts.
    h = hashlib.sha256()
    for a in (np.asarray(p, dtype='<f8'), np.asarray(f, dtype='<i8')):
        h.update(str(a.shape).encode()); h.update(np.ascontiguousarray(a).tobytes())
    return h.digest()


def vtk_backend(quadric=False):
    from vtkmodules.vtkCommonCore import vtkPoints
    from vtkmodules.vtkCommonDataModel import vtkCellArray, vtkPolyData
    from vtkmodules.vtkFiltersCore import vtkDecimatePro, vtkQuadricDecimation
    from vtkmodules.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray, vtk_to_numpy
    def simplify(p, f, target):
        pts = vtkPoints(); pts.SetData(numpy_to_vtk(np.ascontiguousarray(p), deep=True))
        cells = vtkCellArray()
        cells.SetData(3, numpy_to_vtkIdTypeArray(np.ascontiguousarray(f.ravel()), deep=True))
        poly = vtkPolyData(); poly.SetPoints(pts); poly.SetPolys(cells)
        dec = (vtkQuadricDecimation() if quadric else vtkDecimatePro()); dec.SetInputData(poly)
        dec.SetTargetReduction(max(0., 1.-target/len(f)))
        if quadric:
            dec.VolumePreservationOn()
        else:
            dec.PreserveTopologyOn(); dec.SplittingOff(); dec.BoundaryVertexDeletionOff()
            dec.SetFeatureAngle(180)
        dec.Update()
        out = dec.GetOutput()
        if not out.GetNumberOfPolys(): raise ValueError('VTK returned no triangles.')
        faces = vtk_to_numpy(out.GetPolys().GetConnectivityArray()).reshape(-1, 3).copy()
        return vtk_to_numpy(out.GetPoints().GetData()).astype(np.float64, copy=True), faces
    return simplify


def scaffolds(points, faces, targets, native, validate, limit, checkpoint, failure, event=None, alternative=True):
    """Yield independently validated, distinct scaffolds. Native first; VTK recovery.

    Callbacks propagate cancellation via checkpoints outside candidate exceptions.
    Validation is shared by both backends; no topology/fidelity gate is bypassed.
    """
    from freeform_tools_brep_auto import StopReconstruction
    event = event or (lambda *a, **k: None)
    seen = set(); tried = set(); backends = {}
    native_plateau = False; last_native = None
    for requested in targets:
        target = min(int(requested), len(faces))
        if target in tried: continue
        tried.add(target)
        valid = False
        for backend in ('native', 'vtk', 'quadric'):
            if backend == 'native' and native_plateau:
                event('scaffold_skipped', backend=backend, target=target, reason='Repeated oversized native result')
                continue
            if backend != 'native':
                if valid or not alternative: continue
                if backend not in backends:
                    try: backends[backend] = vtk_backend(quadric=True) if backend == 'quadric' else vtk_backend()
                    except Exception as exc:
                        backends[backend] = None
                        event('scaffold_backend_unavailable', backend=backend, reason=str(exc))
                        failure('Optional %s scaffold backend unavailable: %s' % (backend, exc))
                if backends[backend] is None: continue
            checkpoint('Simplifying %s scaffold (%d triangles)' % (backend, target))
            tag = '%s scaffold target %d' % (backend, target)
            try:
                p, f = native(target) if backend == 'native' else backends[backend](points, faces, target)
                tag += ' / actual %d' % len(f)
                event('scaffold', backend=backend, target=target, actual=len(f))
                key = fingerprint(p, f)
                if backend == 'native':
                    if key == last_native and len(f)>limit: native_plateau = True
                    last_native = key
                if key in seen:
                    event('scaffold_duplicate', backend=backend, target=target, actual=len(f))
                    continue
                seen.add(key)
                if len(f)>limit or len(f)*3>=len(faces):
                    raise ValueError('Scaffold exceeds patch budget or does not reduce face count.')
                validate(p, f)
                if backend == 'quadric':
                    # Audit every candidate pair, including native float32 storage.
                    from freeform_tools_mesh_exact import audit_facets
                    for precision in (np.float64, np.float32):
                        audit = audit_facets(np.asarray(p,dtype=precision),f,np.arange(len(f)),
                                             max_pairs=150000,max_seconds=4.)
                        event('scaffold_exact_audit',backend=backend,target=target,precision=precision.__name__,**audit)
                        if audit['status'] != 'clear':
                            raise ValueError('Quadric scaffold exact audit: '+audit['status'])
                valid = True
            except StopReconstruction: raise
            except Exception as exc:
                failure('%s: %s' % (tag, str(exc) or type(exc).__name__))
                continue
            checkpoint('Validated %s scaffold (%d triangles)' % (backend,len(f)))
            event('scaffold_validated', backend=backend, target=target, actual=len(f))
            yield p, f, tag, backend
