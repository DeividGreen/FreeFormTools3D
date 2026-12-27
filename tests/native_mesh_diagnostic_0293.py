"""Audit an existing FFT3D diagnostic locally. No pickle, file writes or repair."""
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import native_brep_0291


def exercise(path):
    handles = native_brep_0291.bootstrap()
    import FreeCAD as App
    import Mesh
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0,str(root))
    from freeform_tools_mesh_cad import native_mesh, native_arrays
    from freeform_tools_mesh_ffd import validate, edge_data
    from freeform_tools_brep_regions import analyze
    from freeform_tools_brep_cad import reconstruct
    assert tuple(App.Version()[:3]) == ('26','3','0')
    assert Path(sys.modules[native_mesh.__module__].__file__).parent == root
    with np.load(path,allow_pickle=False) as data:
        p, f, q = data['reference'], data['faces'], data['deformed']
    print('Reference equals deformed',np.array_equal(p,q))
    for label,pts in (('reference',p),('deformed',q)):
        print(label, len(pts),len(f),'V', validate(pts,f))
        raw = pts.astype(np.float32)
        coords = list(map(tuple,pts.tolist()))
        previous = Mesh.Mesh([coords[i] for i in f.ravel().tolist()])
        originals = {tuple(x):i for i,x in enumerate(raw)}
        points,faces = native_arrays(previous)
        ids = np.array([originals.get(tuple(v),-1) for v in points])
        print('Previous',len(points),len(faces),'solid',previous.isSolid(),
              'unique',len(np.unique(points,axis=0)), 'mapped',np.array_equal(ids[faces],f))
        print('Old edge incidence',np.unique(edge_data(faces)[-1],return_counts=True))
        new = native_mesh(pts,f)
        stored,triangles = native_arrays(new)
        print('Indexed',len(stored),len(triangles),'solid',new.isSolid(),
              'V',validate(stored,triangles),'nonmanifold',new.hasNonManifolds(),
              'orientation',new.countNonUniformOrientedFacets(),'intersection',new.hasSelfIntersections())
        print('New edge incidence',np.unique(edge_data(triangles)[-1],return_counts=True))
        assert np.array_equal(stored,raw) and np.array_equal(triangles,f)
        assert new.isSolid() and not new.hasNonManifolds() and not new.hasSelfIntersections()
        assert new.countNonUniformOrientedFacets() == 0
    model = analyze(stored,triangles)
    result = reconstruct(model)
    print('Native reconstruction',len(model.regions),result.status,result.coverage,
          len(result.pending),result.forward,result.reverse,result.issues)
    assert result.shape is not None and result.shape.isValid() and not result.shape.check(True)
    print('PASS')


if __name__ == '__main__':
    import native_mesh_diagnostic_0293
    native_mesh_diagnostic_0293.exercise(Path(sys.argv[1]).resolve())
