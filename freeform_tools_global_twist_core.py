"""Whole-solid linear torsion: world-space frame and CAD reconstruction.

No nodal correspondence is needed to define this bijective deformation.
Only the reconstruction is approximate.
"""
import numpy as np


class GlobalTwistField:
    def __init__(self, base, axis, length, angle):
        self.base = np.asarray(base, float)
        a = np.array(axis, dtype=float, copy=True)
        if (self.base.shape != (3,) or a.shape != (3,) or
            not np.isfinite(self.base).all() or not np.isfinite(a).all() or
            not np.isfinite([length, angle]).all() or np.linalg.norm(a) < 1e-12
            or length <= 1e-7 or abs(angle) > 720):
            raise ValueError('Eje, longitud o giro de torsión no válido.')
        self.axis = a / np.linalg.norm(a)
        self.length = float(length)
        self.angle = float(angle)

    def __call__(self, points):
        q = np.asarray(points, float) - self.base
        z = q @ self.axis
        radial = q - z[..., None] * self.axis
        # Linear continuation outside the solid also keeps the support smooth:
        # trimmed-face fitters sample the *untrimmed* underlying UV rectangle.
        theta = np.radians(self.angle) * z / self.length
        return (self.base + z[..., None] * self.axis +
                radial * np.cos(theta)[..., None] +
                np.cross(self.axis, radial) * np.sin(theta)[..., None])


def frame(shape, axis, origin=None):
    """Bounds in the axial frame, without relying on tessellation or vertices."""
    import FreeCAD as App
    a = np.array(axis, dtype=float, copy=True)
    if a.shape != (3,) or not np.isfinite(a).all() or np.linalg.norm(a) < 1e-12:
        raise ValueError('Eje de torsión no válido.')
    a /= np.linalg.norm(a)
    if origin is None:
        b = shape.optimalBoundingBox(False, False)
        origin = np.array([b.Center.x, b.Center.y, b.Center.z])
    origin = np.asarray(origin, float)
    q = shape.copy()
    q.translate(App.Vector(*map(float, -origin)))
    rotation = App.Rotation(App.Vector(*map(float,a)), App.Vector(0,0,1))
    # Apply in world coordinates, not by replacing the object's placement.
    q.Placement = App.Placement(App.Vector(), rotation).multiply(q.Placement)
    b = q.optimalBoundingBox(False, False)
    return origin + a * b.ZMin, a, b.ZLength


def build_global_twist(shape, field, recovery=None):
    """Use the .34 organic motor directly, then the existing compatible route
    if applicable. Neither path changes the selected field or sewing budgets.
    """
    from freeform_tools_general_edit_object import CAD, model
    from freeform_tools_organic_surface import deform_solid
    from freeform_tools_organic_policy import validate_basic, boundary_euler, bop
    validate_basic(shape)
    if abs(field.angle) < 1e-12:
        return shape, dict(error=0., warnings=[], field_mode='identity')
    original=shape
    from freeform_tools_cad_input_recovery import prepare_native
    shape,source_notes=prepare_native(shape,preserve_other_routes=True)
    try:
        result, info = (deform_solid(CAD(), shape, field) if recovery is None else
                        deform_solid(CAD(), shape, field, recovery=recovery))
    except ValueError as exc:
        # Avoid retrying the same organic route from OrganicModel. Try only
        # the established reticular algorithm, if a conforming model exists.
        try:
            m = model(shape)
            if getattr(m, 'organic', False):
                raise ValueError('No hay retícula CAD compatible.')
            result, info = m._build_modifier_compatible(field, 'axial')
        except Exception as other:
            raise ValueError(str(exc)+'\nAlternativa reticular: '+str(other)) from other
    validate_basic(result)
    if boundary_euler(result) != boundary_euler(original):
        raise ValueError('La torsión modifica la topología global.')
    # Pure torsion preserves volume analytically. Report the measured CAD
    # deviation; no arbitrary volume-percent gate for approximate integration.
    info['volume_error_percent'] = 100 * (result.Volume/original.Volume - 1)
    info['warnings'] = list(dict.fromkeys(source_notes + info.get('warnings', []) + bop(result)))
    return result, info
