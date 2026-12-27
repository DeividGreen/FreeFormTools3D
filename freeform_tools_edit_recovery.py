"""Opt-in direct CAD editing recovery using the tested Bend geometry routines.

The field, source, fit levels, topology checks and final nodal/constraint
validation remain those of the editor. No cage metadata or retessellation.
"""
from freeform_tools_bend_recovery import fit_central_face

label = 'Recuperación local de edición CAD'


def sew_total(faces, source, error):
    from freeform_tools_bend_recovery import sew_total as sew
    result, info = sew(faces, source, error)
    info['sew_method'] = 'edit-recovery'
    info['warnings'] = [
        w.replace('Cosido alternativo de flexión total:', 'Cosido alternativo de edición CAD:')
        for w in info.get('warnings', [])
    ]
    return result, info
