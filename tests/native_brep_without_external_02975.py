"""Native-only regression fixtures; no user meshes or external runtime needed."""
import json
import sys
import FreeCAD as A
import Part as P
import MeshPart
from freeform_tools_mesh_cad import native_arrays
from freeform_tools_brep_auto import reconstruct_auto, complete_candidate

# Optional reference run on 0.29.74 with external backend explicitly disabled.
if '--baseline-02974' in sys.argv:
    import freeform_tools_brep_mesh2cad as external
    external.runtime = lambda: None

v = A.Vector
block = P.makeBox(30, 20, 10)
for name, shape in [
    ('box', block),
    ('bore', block.cut(P.makeCylinder(4, 14, v(13, 10, -2)))),
    ('cone', P.makeCone(12, 7, 18)),
    ('rotated_bore', block.cut(P.makeCylinder(4, 14, v(13, 10, -2)))),
]:
    if name == 'rotated_bore':
        shape.rotate(v(), v(2, -3, 1), 33)
        shape.translate(v(14, 9, -7))
    points, faces = native_arrays(MeshPart.meshFromShape(Shape=shape, LinearDeflection=.04,
                                                        AngularDeflection=.18, Relative=False))
    model, result, _ = reconstruct_auto(points, faces, seconds=45, fallback_seconds=30)
    assert complete_candidate(result, model.settings.tolerance, len(faces)), name
    m = result.general.get('analytic_retention', {})
    row = dict(case=name, triangles=len(faces), faces=len(result.shape.Faces),
               types=sorted(type(f.Surface).__name__ for f in result.shape.Faces),
               retention=m.get('retained_recognized_percent'), strategy=result.general.get('strategy'),
               volume=round(result.shape.Volume, 5))
    print('REGRESSION '+json.dumps(row, sort_keys=True), flush=True)
if '--baseline-02974' not in sys.argv:
    assert 'freeform_tools_brep_mesh2cad' not in sys.modules
    assert 'freeform_tools_brep_mesh2cad_worker' not in sys.modules
