"""Independent mesh-to-BRep task panel and non-selectable region preview."""
from freeform_tools_object_label import source_label
import os
import traceback

import numpy as np
import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin

import freeform_tools_commands as common
from freeform_tools_commands import QtWidgets, MovePanel
from freeform_tools_build import DEVELOPMENT
from freeform_tools_i18n import text as tr
from freeform_tools_mesh_cad import is_mesh, source_arrays, signature
from freeform_tools_brep_regions import analyze, Settings
from freeform_tools_brep_cad import reconstruct


PLANES = ((.12, .65, .76), (.39, .73, .42), (.24, .48, .85), (.68, .79, .29))
COLORS = PLANES + ((.98, .69, .12), (.65, .36, .86), (.98, .42, .69), (.12, .91, .79),
                   (1., .94, .18))
PENDING = (.91, .25, .12)


def _view(obj):
    return obj.ViewObject if obj.ViewObject is not None else obj


def general_summary(model, result=None):
    lines = [tr('Atlas local B-spline'),
             tr('%d vértices · %d triángulos') % (len(model.points),len(model.faces)),
             'Euler: %d · %s %.6g mm³' % (model.euler,tr('Volumen de malla'),model.volume),
             tr('Tolerancia orgánica %.6g mm') % model.settings.organic_tolerance,
             tr('Atlas periódico o armazón local; refinamiento adaptativo (hasta 1152 parches).')]
    if result is not None and result.general.get('fallback_validated'):
        names = {'hybrid_local_native_bands':'Regional native surface hybrid BRep','hybrid_analytic_guide':'Native analytic guide hybrid BRep','hybrid_arrangement':'Shared analytic arrangement BRep','hybrid_meridian':'Local meridian analytic BRep','hybrid_plane_refit':'Original planar support hybrid BRep','hybrid_cells':'Analytic plane cell BRep','hybrid_protected':'Protected regional hybrid BRep','hybrid_regional':'Regional cylindrical hybrid BRep','hybrid_cylindrical':'Cylindrical hybrid BRep','hybrid_planar':'Planar hybrid BRep','faceted_simplified':'Simplified faceted BRep','faceted_exact':'Original faceted BRep'}
        lines = [names[result.general['strategy']],
                 '%d source triangles · %d BRep faces' % (len(model.faces),len(result.shape.Faces)),
                 ('%d planar faces matching supports · %d residual planar faces' if result.general.get('strategy')=='hybrid_local_native_bands' else '%d merged planar faces · %d individual facets') % (result.general['planar_faces'],result.general['faceted_faces']),
                 '%d reconstructed cylindrical faces' % result.general.get('cylindrical_faces',0),
                 ('Valid closed solid · BOP WARNINGS · Euler topology preserved' if result.general.get('bop_status')=='warnings' else 'Valid closed solid · BOP checked · Euler topology preserved'),
                 'Geometric tolerance: %.6g mm · %.3f s' % (model.settings.tolerance,result.seconds),
                 'Mesh → BRep: %.6g mm · BRep → mesh: %.6g mm (numerical margin / sampled distances)' % (result.forward.maximum,result.reverse.maximum),
                 ('Faceted regions remain; complex CAD operations may be limited.' if result.general['faceted_faces'] or result.general['strategy'] not in ('hybrid_arrangement','hybrid_meridian','hybrid_regional','hybrid_protected','hybrid_cells') else 'All retained regional faces use native analytic supports.'),
                 'Original mesh preserved.']
        if result.general.get('strategy') in ('hybrid_analytic_guide','hybrid_local_native_bands'):
            lines.append('%d conical · %d spherical · %d toroidal faces' % (result.general['conical_faces'],result.general['spherical_faces'],result.general['toroidal_faces']))
            lines.append('Recognized source area retained on matching native supports (sampled): %.2f %%' % result.general['retained_source_area_percent'])
            if 'regional_baseline_area_percent' in result.general:
                lines.append('Before regional refinement (same support inventory): %.2f %%' % result.general['regional_baseline_area_percent'])
            lines.append('Bidirectional tessellated distance with numerical reserve; actual native boundary samples checked. Not a certified bound.')
        if result.general.get('strategy')=='hybrid_arrangement':
            lines.append('%d conical · %d spherical · %d toroidal faces · %d analytic regions' %
                         (result.general['conical_faces'],result.general['spherical_faces'],result.general['toroidal_faces'],result.general['analytic_regions']))
            lines.append('%d native partition fragments · %d retained · topological tolerance %.6g mm' %
                         (result.general['partition_fragments'],result.general['retained_fragments'],result.tolerance))
        if result.general.get('strategy')=='hybrid_meridian':
            lines.append('%d conical faces · %d toroidal faces · %d original analytic regions' %
                         (result.general['conical_faces'],result.general['toroidal_faces'],result.general['analytic_regions']))
            lines.append('Topological tolerance: %.6g mm · sewing margin: %.6g mm · local cap: %.6g mm' %
                         (result.tolerance,result.general['sewing_margin_mm'],result.general['topological_budget_mm']))
            if result.general.get('bop_status')=='warnings':
                lines.append('WARNING: %d BOP curve-on-surface notices. Basic validity and geometry verified; advanced boolean/editing operations may fail.' %
                             result.general['bop_warning_count'])
                lines.extend(result.general.get('bop_warnings',[])[:8])
        if result.general.get('strategy') in ('hybrid_regional','hybrid_protected'):
            lines.append('%d cylindrical supports (may use multiple CAD faces); boundary displacement %.6g mm' % (result.general['cylindrical_supports'],result.general['regional_boundary_move_mm']))
        if result.general.get('strategy')=='hybrid_protected':
            lines.append('%d original planar supports protected · %d source residual triangles → %d residual triangles' %
                         (result.general['protected_planes'],result.general['residual_source_triangles'],result.general['residual_simplified_triangles']))
            lines.append('Residual sample peak before CAD: %.6g mm · actual final CAD checked against original mesh' % result.general['residual_sample_peak_mm'])
        if result.general.get('strategy')=='hybrid_plane_refit':
            lines.append('%d original planar supports recovered · %d reduced triangles assigned to their planes' %
                         (result.general['recovered_original_planes'],result.general['planar_triangles_assigned']))
        if result.general.get('strategy')=='hybrid_cells':
            lines.append('%d analytic cells classified · native plane/cylinder trims' % result.general['cell_count'])
        if result.general.get('restored_planar_triangles'):
            lines.append('%d simplified triangles aligned to original planar supports' % result.general['restored_planar_triangles'])
        return '\n'.join(lines + result.notes)
    if result is not None and result.general.get('strategy')=='revolution':
        lines[0]=tr('Sólido de revolución')
        lines[4]=tr('Meridiano de eje a eje · revolución CAD nativa')
    if result is not None:
        lines.extend(('',tr('Completa · sólido válido' if result.status=='complete' else 'Fallida · sin geometría'),
                      tr('Reconstrucción en %.3f s') % result.seconds))
        if result.shape is not None:
            lines.extend((tr('%d caras BRep · %.3f %% del área recuperada') % (len(result.shape.Faces),100.),
                          (tr('Perfil: %d tramos rectos · %d tramos cúbicos') % (result.general['linear_sections'],result.general['cubic_sections']) if result.general.get('strategy')=='revolution' else tr('Sección periódica: %d segmentos × %d sectores · %d polos B-spline') % (result.general['sections'],result.general['angular'],result.general['poles']) if result.general.get('strategy')=='section' else ('SubD: %d scaffold triangles · %d B-spline poles · %d creases' % (result.general['scaffold'],result.general['poles'],result.general['creases'])) if result.general.get('strategy')=='subd' else tr('Triángulos del armazón: %d · polos B-spline: %d · proyección %.2f') % (result.general['scaffold'],result.general['poles'],result.general['blend'])),
                          tr('Validez, orientación y BOP correctos.'),
                          tr('Tolerancia topológica %.6g mm') % result.tolerance,
                          tr('Cierre correcto · volumen de FreeCAD %.8g mm³ · cambio %+.5g %%') % (result.volume,100*(result.volume/model.volume-1)),
                          tr('Continuidad de tangentes entre tramos no garantizada.') if result.general.get('strategy')=='revolution' else tr('Bordes compartidos G0; tangencia G1 no garantizada.'),
                          tr('Desviación muestreada en zonas recuperadas, sin cota certificada')))
            if result.general.get('strategy')=='revolution':
                from collections import Counter
                lines.append(tr('Superficies nativas:')+' '+', '.join('%s × %d'%(k,v) for k,v in sorted(Counter(result.general['surface_types']).items())))
            if result.general.get('strategy')=='adaptive':
                lines.append('Adaptive local refinement: '+'; '.join(result.general.get('trace',[])))
            for title,metric in [('Malla → BRep',result.forward),('BRep → malla',result.reverse)]:
                lines.append(tr(title)+' · '+tr('%d muestras · máx. %.6g mm · RMS %.6g mm') % (metric.count,metric.maximum,metric.rms))
            lines.append(tr('El resultado es un objeto independiente.'))
        lines.extend(result.general.get('attempts',[]))
        lines.extend(tr(v) for v in result.notes)
        lines.extend(tr(v) for v in result.issues.values())
    return '\n'.join(lines)


def summary(model, result=None, panel=True):
    if result is not None and result.general:
        return general_summary(model,result)
    source = model
    if result is not None:
        model = result.resolved(model)
    labels = model.labels if result is None else result.labels
    planes = [r.surface for r in model.regions if r.surface.kind == 'plane']
    cylinders = model.cylinders
    cones = sum(r.surface.kind == 'cone' for r in model.regions)
    spheres = sum(r.surface.kind == 'sphere' for r in model.regions)
    lines = [
        tr('%d vértices · %d triángulos') % (len(model.points), len(labels)),
        tr('%d planos · %d cilindros · %d conos · %d esferas') %
        (len(planes), len(cylinders), cones, spheres),
        tr('Área reconocida %.3f %%') % (model.coverage * 100),
        tr('%d triángulos pendientes') % int(np.count_nonzero(labels < 0)),
        tr('Análisis en %.3f s') % model.seconds,
    ]
    if model.settings.freeform:
        active = [r.surface for r in model.regions if r.surface.kind == 'bspline'
                  and labels[r.indices[0]] >= 0]
        lines.append(tr('B-spline en amarillo · %d superficies · %d polos') %
                     (len(active),sum(s.net.shape[0]*s.net.shape[1] for s in active)))
        lines.append(tr('Tolerancia orgánica %.6g mm') % model.settings.organic_tolerance)
        if model.closed_atlas is not None:
            lines.append(tr('Atlas radial · 6 parches · G0 · desviación angular muestreada %.3g°') % model.closed_atlas_angle)
        for size,reason in model.freeform_issues[:5]:
            lines.append(tr('%d triángulos · ') % size + tr(reason))
    if model.volume is None:
        lines.append(tr('Malla abierta. Solo se generarán superficies.'))
    else:
        lines.append(tr('Volumen de malla %.8g mm³') % model.volume)
    if planes:
        lines.append(tr('Planos · residuo máximo %.6g mm · %.4g°') %
                     (max(p.residual for p in planes), max(p.angle for p in planes)))
    if not model.regions:
        lines.append(tr('Sin superficies compatibles dentro de la tolerancia.'))
    for key, label in [('bend', 'Bandas de posible curvatura'), ('fit', 'Ajuste rechazado'),
                       ('isolated', 'Facetas sin apoyo'),
                       ('remaining_after_refinement', 'Triángulos pendientes tras refinamiento'),
                       ('remaining_after_extended_recognition', 'Triángulos pendientes tras reconocimiento ampliado')]:
        count = model.reasons.get(key, 0)
        if count:
            lines.append('%s · %d' % (tr(label), count))
    if result is not None:
        for i in result.alternatives:
            kind = {'cylinder':tr('Cilindro'),'cone':tr('Cono'),'sphere':tr('Esfera')}
            lines.append(tr('Región %d · %s sustituido por B-spline. Se pierde la precisión analítica.') %
                         (i+1,kind[source.regions[i].surface.kind]))
        state = {'complete': 'Completa · sólido válido', 'partial': 'Parcial · solo superficies',
                 'failed': 'Fallida · sin geometría'}
        lines.extend(('', tr(state[result.status]), tr('Reconstrucción en %.3f s') % result.seconds))
        if result.shape is not None:
            lines.append(tr('%d caras BRep · %.3f %% del área recuperada') %
                         (len(result.shape.Faces), result.coverage * 100))
            lines.append(tr('Validez, orientación y BOP correctos.'))
            lines.append(tr('Tolerancia topológica %.6g mm') % result.tolerance)
            lines.append(tr('Desplazamiento de contorno %.6g mm · simplificación %.6g mm') %
                         (result.move, result.chord))
        if result.volume is not None:
            lines.append(tr('Cierre correcto · volumen de FreeCAD %.8g mm³ · cambio %+.5g %%') %
                         (result.volume, 100*(result.volume/model.volume-1.)))
        if result.forward:
            lines.append(tr('Desviación muestreada en zonas recuperadas, sin cota certificada'))
            for title, metric in [('Malla → BRep', result.forward), ('BRep → malla', result.reverse)]:
                lines.append(tr(title) + ' · ' + tr('%d muestras · máx. %.6g mm · RMS %.6g mm') %
                             (metric.count, metric.maximum, metric.rms))
        if result.volume_samples:
            if result.volume_method=='quadrature':
                lines.append(tr('Volumen nativo discrepante: integración por dominios paramétricos con dos órdenes de cuadratura.'))
            else:
                lines.append(tr('Volumen nativo discrepante: comprobación independiente por dos teselaciones convergentes.'))
            lines.append(tr('Volúmenes estimados %.8g y %.8g mm³ (sin cota certificada)') % result.volume_samples)
        for note in result.notes:
            lines.append(tr(note))
        for k, issue in sorted(result.issues.items()):
            lines.append((tr('Región %d · ') % (k+1) if k >= 0 else '') + tr(issue))
    if model.rejected:
        lines.append(tr('%d candidatos analíticos fuera de tolerancia') % len(model.rejected))
        lines.append(tr('Máx. en vértices %.6g mm · en facetas %.6g mm') %
                     (max(c.residual for c in model.rejected), max(c.facet for c in model.rejected)))
    if cylinders:
        lines.append(tr('Cilindros exteriores en ámbar e interiores en violeta.'))
    if cones or spheres:
        lines.append(tr('Conos en rosa y esferas en turquesa.'))
    if panel and result is not None and result.shape is not None:
        lines.append(tr('El resultado es un objeto independiente.'))
    joined = {}
    if result is not None and result.organic:
        for i,j in model.borders[:,2:].tolist():
            if min(i,j)>=0:
                joined.setdefault(i,set()).add(j)
                joined.setdefault(j,set()).add(i)
    for k in model.curved:
        c = model.regions[k].surface
        if c.kind == 'bspline':
            title = (tr('B-spline periódica · %d × %d polos') if getattr(c,'periodic',False)
                     else tr('B-spline cúbica · %d × %d polos'))
            lines.extend(('',tr('Región %d · ') % (k+1) + title % c.net.shape[:2],
                          tr('Ajuste muestreado · máx. %.6g mm · RMS %.6g mm') % (c.peak,c.rms)))
            if getattr(c,'atlas',False):
                lines.append(tr('Atlas radial cerrado · distancias por correspondencia UV'))
            elif getattr(c,'periodic',False):
                lines.append(tr('Banda periódica · malla → BRep por correspondencia UV'))
            if result is not None:
                if k not in result.organic:
                    lines.append(tr('Pendiente'))
                else:
                    neighbors = joined.get(k)
                    if not getattr(c,'atlas',False) and neighbors and all(labels[model.regions[j].indices[0]] >= 0 for j in neighbors):
                        lines.append(tr('Unión G0 · %d lados con tangencia G1') % len(c.tangent))
                    for title,metric in zip(('Malla → BRep','BRep → malla'),result.organic[k]):
                        lines.append(tr(title) + ' · ' + tr('%d muestras · máx. %.6g mm · RMS %.6g mm') %
                                     (metric.count,metric.maximum,metric.rms))
            continue
        label = tr('Interior') if c.inward else tr('Exterior')
        if result is not None and labels[model.regions[k].indices[0]] < 0:
            label += ' · ' + tr('Pendiente')
        kind = {'cone':tr('Cono'), 'sphere':tr('Esfera'), 'cylinder':tr('Cilindro')}[c.kind]
        lines.extend(('', tr('Región %d · ') % (k+1) + kind + ' · ' + label))
        if c.kind == 'sphere':
            vertices = np.unique(model.faces[model.regions[k].indices])
            span = np.ptp(model.points[vertices],axis=0)
            lines.extend((tr('Centro (%.6g, %.6g, %.6g) mm') % tuple(c.origin),
                          tr('Extensión XYZ observada (%.6g, %.6g, %.6g) mm') % tuple(span),
                          tr('Radio %.7g mm · fracción de esfera ≈ %.3f %%') % (c.radius,100*c.coverage)))
        else:
            lines.extend((tr('Eje (%+.5f, %+.5f, %+.5f)') % tuple(c.axis),
                          tr('Punto del eje (%.6g, %.6g, %.6g) mm') % tuple(c.origin),
                          tr('Extensión axial %.6g mm · arco %.4g°') % (c.high-c.low, c.sweep)))
            if c.kind == 'cone':
                lines.extend((tr('Vértice teórico (%.6g, %.6g, %.6g) mm') % tuple(c.apex),
                              tr('Semiángulo %.6g° · radios %.7g y %.7g mm') %
                              (np.degrees(c.semiangle),max(0.,c.radius_at(c.low)),max(0.,c.radius_at(c.high)))))
            else:
                lines.append(tr('Radio %.7g mm') % c.radius)
        lines.extend((tr('Máx. en vértices %.6g mm · en facetas %.6g mm') % (c.residual,c.facet),
                      tr('RMS de vértices %.6g mm') % c.rms))
        if c.kind == 'cylinder' and c.fitted_radius != c.radius:
            lines.append(tr('Radio inicial %.7g mm · vértices %.6g mm · facetas %.6g mm') %
                         (c.fitted_radius, c.fitted_residual, c.raw_facet))
    return '\n'.join(lines)


def region_colors(model, labels):
    adjacent = [set() for _ in model.regions]
    for left, right in model.borders[:, 2:].tolist():
        if left >= 0 and right >= 0:
            adjacent[left].add(right)
            adjacent[right].add(left)
    palette = np.full(len(adjacent) + 1, -1, dtype=int)
    for k in sorted(range(len(adjacent)), key=lambda v: -len(adjacent[v])):
        used = {palette[j] for j in adjacent[k]}
        surface = model.regions[k].surface
        if surface.kind == 'bspline':
            palette[k] = len(PLANES)+4
        elif surface.kind == 'cylinder':
            palette[k] = len(PLANES) + int(surface.inward)
        elif surface.kind in ('cone','sphere'):
            palette[k] = len(PLANES) + (2 if surface.kind == 'cone' else 3)
        else:
            palette[k] = next((i for i in range(len(PLANES)) if i not in used), k % len(PLANES))
    return palette[labels]


def safe_summary(model, result, diagnostic=None):
    """Report rendering is observational, not a geometry acceptance gate."""
    try:
        return summary(model, result, panel=False)
    except Exception as exc:
        if diagnostic is not None:
            diagnostic.event('report_presentation_failed', reason=str(exc), traceback=traceback.format_exc())
        else:
            common.report(traceback.format_exc())
        lines = [tr('No se pudo completar el informe detallado.')]
        if result is not None:
            lines.append(tr('Reconstrucción en %.3f s') % result.seconds)
            if result.shape is not None:
                lines.append(tr('%d caras BRep · %.3f %% del área recuperada') %
                             (len(result.shape.Faces), result.coverage * 100))
            lines.extend(str(note) for note in result.notes)
        return '\n'.join(lines)


def preview(model, labels, by_type=False):
    group = coin.SoSeparator()
    pick = coin.SoPickStyle()
    pick.style.setValue(coin.SoPickStyle.UNPICKABLE)
    group.addChild(pick)
    coords = coin.SoCoordinate3()
    coords.point.setValues(0, len(model.points), list(map(tuple, model.points.tolist())))
    group.addChild(coords)
    if by_type:
        from freeform_tools_brep_inventory import type_labels, PALETTE
        indices, palette = type_labels(model), PALETTE
    else:
        indices, palette = region_colors(model, labels), COLORS + (PENDING,)
    for i, color in enumerate(palette):
        subset = model.faces[indices == (-1 if not by_type and i == len(COLORS) else i)]
        if not len(subset):
            continue
        material = coin.SoMaterial()
        material.diffuseColor.setValue(*color)
        group.addChild(material)
        node = coin.SoIndexedFaceSet()
        vertices = np.column_stack((subset, np.full(len(subset), -1, int))).ravel().tolist()
        node.coordIndex.setValues(0, len(vertices), vertices)
        group.addChild(node)
    return group


class DeveloperReconstructionPanel:
    getStandardButtons = MovePanel.getStandardButtons

    def __init__(self, obj):
        self.obj = obj
        self.doc = obj.Document
        self.name = obj.Name
        self.root = Gui.activeDocument().activeView().getSceneGraph()
        self.overlay = self.model = self.result = None
        self.visible = bool(_view(obj).Visibility)
        self.closed = False
        self.form = QtWidgets.QWidget()
        self.form.setWindowTitle(tr('Reconstruir malla a BRep'))
        layout = QtWidgets.QVBoxLayout(self.form)
        name = QtWidgets.QLabel(tr('Malla de origen') + ' · ' + source_label(obj))
        name.setWordWrap(True)
        layout.addWidget(name)
        fields = QtWidgets.QFormLayout()
        self.tol = MovePanel.spin(.000001, 100., .01, ' mm', 6, .001)
        fields.addRow(tr('Tolerancia geométrica'), self.tol)
        layout.addLayout(fields)
        advanced = QtWidgets.QToolButton()
        advanced.setText(tr('Parámetros avanzados'))
        advanced.setCheckable(True)
        layout.addWidget(advanced)
        box = QtWidgets.QWidget()
        options = QtWidgets.QFormLayout(box)
        self.angle = MovePanel.spin(.01, 15., 1., '°', 2, .1)
        options.addRow(tr('Desviación angular máxima'), self.angle)
        self.angle.setToolTip(tr('Ángulo de cada normal respecto al plano de su región.'))
        self.cylinders = QtWidgets.QCheckBox(tr('Reconocer cilindros'))
        self.cylinders.setChecked(True)
        options.addRow(self.cylinders)
        self.step = MovePanel.spin(3., 35., 24., '°', 1, 1.)
        options.addRow(tr('Paso cilíndrico máximo'), self.step)
        self.step.setToolTip(tr('Ángulo máximo cubierto por una arista. Redúcelo para evitar confundir prismas con cilindros.'))
        self.balance = QtWidgets.QCheckBox(tr('Permitir compensación del radio'))
        self.balance.setToolTip(tr('Si es necesario, ajusta el radio lo mínimo para respetar la tolerancia de vértices y facetas.'))
        options.addRow(self.balance)
        self.cylinders.toggled.connect(self.step.setEnabled)
        self.cylinders.toggled.connect(self.balance.setEnabled)
        self.cones = QtWidgets.QCheckBox(tr('Reconocer conos'))
        self.spheres = QtWidgets.QCheckBox(tr('Reconocer esferas'))
        for field in (self.cones,self.spheres):
            field.setChecked(True)
            options.addRow(field)
            field.toggled.connect(self.invalidate)
        self.freeform = QtWidgets.QCheckBox(tr('Superficies libres B-spline'))
        self.freeform.setToolTip(tr('Ajusta regiones con cuatro lados rectos o dos contornos cerrados.'))
        options.addRow(self.freeform)
        self.organic_tol = MovePanel.spin(.000001,100.,.1,' mm',6,.05)
        options.addRow(tr('Tolerancia orgánica'),self.organic_tol)
        self.general = QtWidgets.QCheckBox(tr('Atlas local B-spline'))
        self.general.setToolTip(tr('Reconstrucción local o por sección periódica; ignora parámetros de regiones analíticas. Solo mallas cerradas de un componente.'))
        options.addRow(self.general)
        self.adaptive = QtWidgets.QCheckBox(tr('Refinamiento local adaptativo'))
        self.adaptive.setToolTip(tr('Prueba solo el nuevo motor adaptativo. No recurre al atlas periódico ni al local anterior.'))
        self.adaptive.setEnabled(False)
        options.addRow(self.adaptive)
        self.general.toggled.connect(self.adaptive.setEnabled)
        self.adaptive.toggled.connect(self.invalidate)
        self.organic_tol.setEnabled(False)
        self.freeform.toggled.connect(self.update_organic_enabled)
        self.general.toggled.connect(self.update_organic_enabled)
        self.general.toggled.connect(self.invalidate)
        self.freeform.toggled.connect(self.invalidate)
        self.organic_tol.valueChanged.connect(self.invalidate)
        box.hide()
        advanced.toggled.connect(box.setVisible)
        layout.addWidget(box)
        self.analyze_button = QtWidgets.QPushButton(tr('1. Analizar regiones'))
        self.analyze_button.clicked.connect(self.recognize)
        layout.addWidget(self.analyze_button)
        self.add_mesh_tools(layout)
        self.colors = QtWidgets.QCheckBox(tr('Colorear regiones · pendientes en rojo'))
        self.colors.setChecked(True)
        self.colors.toggled.connect(self.redraw)
        layout.addWidget(self.colors)
        self.generate = QtWidgets.QPushButton(tr('2. Generar y comprobar BRep'))
        self.generate.clicked.connect(self.build)
        layout.addWidget(self.generate)
        self.info = QtWidgets.QPlainTextEdit()
        self.info.setReadOnly(True)
        self.info.setMinimumHeight(190)
        layout.addWidget(self.info)
        self.tol.valueChanged.connect(self.invalidate)
        self.angle.valueChanged.connect(self.invalidate)
        self.step.valueChanged.connect(self.invalidate)
        self.cylinders.toggled.connect(self.invalidate)
        self.balance.toggled.connect(self.invalidate)
        self.invalidate()

    def add_mesh_tools(self, layout):
        self.mesh_tools = QtWidgets.QWidget()
        tools_layout = QtWidgets.QHBoxLayout(self.mesh_tools)
        tools_layout.setContentsMargins(0, 0, 0, 0)
        button = QtWidgets.QPushButton(tr('Inspeccionar y reparar malla'))
        button.clicked.connect(lambda checked=False: self.open_mesh_tool(True))
        tools_layout.addWidget(button)
        layout.addWidget(self.mesh_tools)

    def open_mesh_tool(self, repair=True):
        if getattr(self, 'busy', False) or self.closed:
            return
        if App.ActiveDocument != self.doc or self.doc.getObject(self.name) != self.obj:
            common.message(tr('El documento original no está activo.'))
            return
        from freeform_tools_mesh_inspect_panel import open_panel, QtCore
        obj = self.obj
        if self.reject():
            QtCore.QTimer.singleShot(0, lambda: open_panel(obj, repair))

    def update_organic_enabled(self,*args):
        self.organic_tol.setEnabled(self.freeform.isChecked() or self.general.isChecked())

    def clear_preview(self):
        if self.overlay is not None:
            try:
                self.root.removeChild(self.overlay)
            finally:
                self.overlay = None
                if self.doc.getObject(self.name) == self.obj:
                    _view(self.obj).Visibility = self.visible

    def redraw(self, *args):
        try:
            self.clear_preview()
            if self.model is not None and self.colors.isChecked() and not self.general.isChecked():
                labels = self.result.labels if self.result is not None else self.model.labels
                node = preview(self.result.resolved(self.model) if self.result else self.model, labels)
                self.root.addChild(node)
                self.overlay = node
                _view(self.obj).Visibility = False
        except Exception:
            common.report(traceback.format_exc())
            self.colors.setChecked(False)
            self.info.appendPlainText(tr('No se pudo mostrar la previsualización.'))

    def invalidate(self, *args):
        self.model = self.result = None
        self.generate.setEnabled(False)
        self.redraw()
        if self.general.isChecked():
            self.info.setPlainText(tr("Modo atlas local: analiza la topología de malla e intenta atlas de sección periódica o parches locales compartidos. Colores de regiones desactivados."))
        elif self.freeform.isChecked():
            self.info.setPlainText(tr('Ajuste B-spline activo. Los parches aparecen en amarillo y las zonas pendientes en rojo.'))
        else:
            self.info.setPlainText(tr('Analiza planos, cilindros, conos y esferas. Las zonas pendientes se mostrarán en rojo.'))

    def guard(self):
        if App.ActiveDocument != self.doc or self.doc.getObject(self.name) != self.obj:
            raise ValueError('El documento original no está activo.')
        if self.model is not None and signature(self.obj) != self.digest:
            self.invalidate()
            raise ValueError('La malla ha cambiado. Repite el análisis.')

    def recognize(self, *args):
        self.invalidate()
        try:
            self.guard()
            self.digest = signature(self.obj)
            p, f = source_arrays(self.obj, .05)
            settings = Settings(self.tol.value(), self.angle.value(),
                                               self.cylinders.isChecked(), self.step.value(),
                                               self.balance.isChecked(), self.cones.isChecked(),
                                               self.spheres.isChecked(),self.freeform.isChecked(),
                                               self.organic_tol.value())
            if self.general.isChecked():
                from freeform_tools_brep_general import analyze_general
                self.model = analyze_general(p,f,settings)
                self.generate.setEnabled(True)
                self.info.setPlainText(general_summary(self.model))
            else:
                self.model = analyze(p,f,settings)
                self.generate.setEnabled(bool(self.model.regions))
                self.info.setPlainText(summary(self.model))
            self.redraw()
        except Exception as exc:
            self.info.setPlainText(tr(str(exc)))
            common.report(traceback.format_exc())

    def build(self, *args):
        self.result = None
        try:
            self.guard()
            if self.model is None:
                return
            if self.general.isChecked():
                from freeform_tools_brep_general import reconstruct_general
                self.result = reconstruct_general(self.model, adaptive=self.adaptive.isChecked())
            else:
                self.result = reconstruct(self.model)
            self.info.setPlainText(summary(self.model, self.result))
            self.redraw()
        except Exception as exc:
            self.info.setPlainText(tr(str(exc)))
            common.report(traceback.format_exc())

    def accept(self):
        try:
            self.guard()
            if self.result is None or self.result.shape is None:
                self.info.appendPlainText(tr('Genera un BRep válido antes de aceptar.'))
                return False
            self.clear_preview()
            self.doc.openTransaction('FreeForm Tools 3D · Mesh to BRep')
            try:
                out = self.doc.addObject('Part::Feature', 'FFT3DMeshBRep')
                out.Shape = self.result.shape
                kind = 'Sólido BRep' if self.result.status == 'complete' else 'Superficies BRep parciales'
                out.Label = source_label(self.obj, log=common.report) + ' — ' + tr(kind)
                for typ, key, value in (
                        ('String', 'Method', ({'hybrid_local_native_bands':'Regional native surface hybrid 0.29.73','hybrid_analytic_guide':'Native analytic guide hybrid 0.29.72','hybrid_arrangement':'Shared analytic arrangement 0.29.29','hybrid_meridian':'Local meridian analytic atlas 0.29.29','hybrid_plane_refit':'Original planar supports 0.29.29','hybrid_cells':'Analytic plane cells 0.29.29','hybrid_protected':'Protected regional hybrid 0.29.29','hybrid_regional':'Regional cylindrical hybrid 0.29.29','hybrid_cylindrical':'Cylindrical hybrid 0.29.29','hybrid_planar':'Planar hybrid 0.29.29','faceted_simplified':'Simplified faceted 0.29.29','faceted_exact':'Original faceted 0.29.29'}[self.result.general['strategy']] if self.result.general.get('fallback_validated') else ('Inverse SubD 0.29.29' if self.result.general.get('strategy')=='subd' else 'Axis-to-axis revolution 0.29.29' if self.result.general.get('strategy')=='revolution' else 'Periodic section atlas 0.29.29' if self.result.general.get('strategy')=='section' else ('Adaptive local atlas 0.29.29' if self.result.general.get('strategy')=='adaptive' else 'Local B-spline atlas 0.29.29')) if self.result.general else 'Mesh reconstruction 0.29.29')),
                        ('String', 'Status', self.result.status),
                        ('String', 'SourceHash', self.digest),
                        ('Length', 'Tolerance', self.model.settings.tolerance),
                        ('Length', 'TopologicalTolerance', float(self.result.shape.getTolerance(1))),
                        ('String', 'BOPStatus', self.result.general.get('bop_status','passed')),
                        ('Integer', 'BOPWarningCount', self.result.general.get('bop_warning_count',0)),
                        ('Angle', 'Angle', self.model.settings.angle),
                        ('Bool', 'Cylinders', self.model.settings.cylinders),
                        ('Bool', 'Cones', self.model.settings.cones),
                        ('Bool', 'Spheres', self.model.settings.spheres),
                        ('Bool', 'Freeform', self.model.settings.freeform),
                        ('Length', 'OrganicTolerance', self.model.settings.organic_tolerance),
                        ('Integer', 'SplineFaces', self.result.general.get('patches',len(self.result.organic))),
                        ('Integer', 'AnalyticReplacements', len(self.result.alternatives)),
                        ('Integer', 'SplinePoles', self.result.general.get('poles',sum(int(np.prod(self.result.resolved(self.model).regions[k].surface.net.shape[:2]))
                                                      for k in self.result.organic))),
                        ('Angle', 'CylinderStep', self.model.settings.cylinder_step),
                        ('Bool', 'BalanceRadius', self.model.settings.balance_radius),
                        ('Float', 'AreaPercent', self.result.coverage * 100),
                        ('String', 'AnalyticRetention', ('%.2f %%' % self.result.general['analytic_retention']['retained_recognized_percent']) if self.result.general.get('analytic_retention',{}).get('retained_recognized_percent') is not None else 'Not measured / no analytic regions'),
                        ('IntegerList', 'PendingTriangles', self.result.pending.tolist()),
                        ('String', 'Report', safe_summary(self.model, self.result, getattr(self, 'diagnostic', None)) + getattr(self, 'inventory_report', ''))):
                    prop = 'FFT3D' + key
                    out.addProperty('App::Property' + typ, prop, 'FreeForm Tools 3D')
                    setattr(out, prop, value)
                    out.setEditorMode(prop, 1)
                self.doc.recompute()
                if 'Invalid' in out.State or out.Shape.isNull() or not out.Shape.isValid():
                    raise ValueError('Objeto BRep inválido tras recalcular.')
                _view(self.obj).Visibility = False
                _view(out).Visibility = True
                self.doc.commitTransaction()
            except Exception:
                self.doc.abortTransaction()
                _view(self.obj).Visibility = self.visible
                raise
        except Exception as exc:
            common.report(traceback.format_exc())
            common.message(exc)
            return False
        self.cleanup()
        Gui.Control.closeDialog()
        Gui.Selection.clearSelection()
        # Leave the visible result unselected; the native viewport owns selection.
        return True

    def cleanup(self):
        if self.closed:
            return
        self.closed = True
        try:
            self.clear_preview()
        finally:
            if common.SESSION is self:
                common.SESSION = None

    def reject(self):
        self.cleanup()
        Gui.Control.closeDialog()
        return True


class ReconstructionPanel(DeveloperReconstructionPanel):
    """Optional read-only region preview, followed by the unchanged auto engine.

    Direct reconstruction still commits automatically, as in previous versions.
    After explicit analysis, keep a candidate in the panel for comparison.
    """
    def __init__(self, obj):
        self.obj = obj
        self.doc = obj.Document
        self.name = obj.Name
        self.overlay = self.model = self.result = None
        self.root = Gui.activeDocument().activeView().getSceneGraph()
        self.analysis = self.meridian = self.secondary = self.refined = self.analysis_digest = None
        self.analysis_inventory = self.meridian_inventory = self.secondary_inventory = self.refined_inventory = self.output_inventory = None
        self.inventory_report = ''
        self.visible = bool(_view(obj).Visibility)
        self.closed = self.busy = self.cancelled = False
        self.diagnostic = None
        self.form = QtWidgets.QWidget()
        self.form.setWindowTitle(tr('Reconstruir malla a BRep'))
        layout = QtWidgets.QVBoxLayout(self.form)
        name = QtWidgets.QLabel(tr('Malla de origen') + ' · ' + source_label(obj))
        name.setWordWrap(True)
        layout.addWidget(name)
        count = getattr(obj.Mesh, 'CountFacets', None)
        if count is not None:
            layout.addWidget(QtWidgets.QLabel(tr('%d triángulos') % int(count)))
        self.custom = QtWidgets.QCheckBox(tr('Usar tolerancia personalizada'))
        layout.addWidget(self.custom)
        self.tol = MovePanel.spin(.01, 100., .1, ' mm', 2, .01)
        self.tol.hide()
        self.custom.toggled.connect(self.tol.setVisible)
        self.tol.setToolTip(tr('La tolerancia indicada no se ampliará automáticamente.'))
        layout.addWidget(self.tol)
        self.analyze_button = QtWidgets.QPushButton(tr('Analizar superficies'))
        self.analyze_button.setToolTip(tr('Identifica regiones sobre la malla, sin modificarla.'))
        self.analyze_button.clicked.connect(self.recognize)
        layout.addWidget(self.analyze_button)
        self.analysis_view = QtWidgets.QComboBox()
        self.analysis_view.addItem(tr('Reconocimiento inicial'),'base')
        self.analysis_view.addItem(tr('Malla original'),'original')
        self.analysis_view.setToolTip(tr('Cambia la visualización de las regiones reconocidas.'))
        self.analysis_view.currentIndexChanged.connect(self.redraw)
        self.analysis_view.hide()
        layout.addWidget(self.analysis_view)
        self.legend = QtWidgets.QWidget()
        grid = QtWidgets.QGridLayout(self.legend)
        grid.setContentsMargins(0,0,0,0)
        from freeform_tools_brep_inventory import KINDS, NAMES, PALETTE
        self.legend_rows = {}
        grid.addWidget(QtWidgets.QLabel(tr('Superficie')),0,0,1,2)
        grid.addWidget(QtWidgets.QLabel(tr('Regiones · área')),0,2)
        grid.addWidget(QtWidgets.QLabel(tr('Caras CAD')),0,3)
        for i,(k,name,col) in enumerate(zip(KINDS,NAMES,PALETTE),1):
            swatch = QtWidgets.QLabel()
            swatch.setFixedSize(11,11)
            swatch.setStyleSheet('background-color: rgb(%d,%d,%d); border-radius: 2px;' %
                                tuple(round(v*255) for v in col))
            label = QtWidgets.QLabel(tr(name))
            source = QtWidgets.QLabel('—')
            output = QtWidgets.QLabel('—')
            grid.addWidget(swatch,i,0); grid.addWidget(label,i,1)
            grid.addWidget(source,i,2); grid.addWidget(output,i,3)
            self.legend_rows[k] = (source,output)
        self.legend.hide()
        layout.addWidget(self.legend)
        self.generate = QtWidgets.QPushButton(tr('Reconstruir sólido'))
        self.generate.clicked.connect(self.build)
        self.generate.setToolTip(tr('Calcula el sólido con los motores automáticos existentes.'))
        layout.addWidget(self.generate)
        self.commit_button = QtWidgets.QPushButton(tr('Crear sólido'))
        self.commit_button.setToolTip(tr('Añade el sólido validado al documento y conserva la malla original.'))
        self.commit_button.clicked.connect(self.commit_analyzed)
        self.commit_button.hide()
        layout.addWidget(self.commit_button)
        self.add_mesh_tools(layout)
        self.status = QtWidgets.QLabel(tr('Listo para reconstruir.'))
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.progress = QtWidgets.QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.hide()
        layout.addWidget(self.progress)
        self.details = QtWidgets.QToolButton()
        self.details.setText(tr('Detalles de reconstrucción'))
        self.details.setCheckable(True)
        self.details.hide()
        layout.addWidget(self.details)
        self.info = QtWidgets.QPlainTextEdit()
        self.info.setReadOnly(True)
        self.info.setMinimumHeight(160)
        self.info.hide()
        self.details.toggled.connect(self.info.setVisible)
        layout.addWidget(self.info)
        self.export_diagnostic = None
        if DEVELOPMENT:
            self.export_diagnostic = QtWidgets.QPushButton(tr("Guardar diagnóstico"))
            self.export_diagnostic.setToolTip(tr("Incluye el informe técnico y la malla de origen."))
            self.export_diagnostic.clicked.connect(self.save_diagnostic)
            if self.export_diagnostic is not None:
                self.export_diagnostic.hide()
            layout.addWidget(self.export_diagnostic)
        self.custom.toggled.connect(self.invalidate_analysis)
        self.tol.valueChanged.connect(self.invalidate_analysis)

    def invalidate_analysis(self,*args):
        if self.busy or self.closed:
            return
        self.clear_preview()
        self.analysis = self.meridian = self.secondary = self.refined = self.analysis_digest = None
        self.analysis_inventory = self.meridian_inventory = self.secondary_inventory = self.refined_inventory = self.output_inventory = None
        self.model = self.result = None
        self.inventory_report = ''
        self.diagnostic = None
        self.analysis_view.hide()
        self.legend.hide()
        self.commit_button.hide()
        if self.export_diagnostic is not None:
            self.export_diagnostic.hide()
        self.details.setChecked(False)
        self.details.hide()
        self.info.clear()
        self.status.setText(tr('Listo para reconstruir.'))

    def redraw(self,*args):
        if self.closed:
            return
        try:
            self.clear_preview()
            mode = self.analysis_view.currentData()
            if self.analysis is None:
                return
            model = self.meridian if mode == 'meridian' and self.meridian is not None else self.analysis
            inventory = self.meridian_inventory if model is self.meridian else self.analysis_inventory
            if mode == 'secondary' and self.secondary is not None:
                model,inventory = self.secondary,self.secondary_inventory
            if mode == 'refined' and self.refined is not None:
                model,inventory = self.refined,self.refined_inventory
            for k,(source,output) in self.legend_rows.items():
                row = inventory['types'][k]
                source.setText(('%d · %.1f %%' % (row['regions'],row['area_percent'])) if k != 'pending' else
                               ('%d △ · %.1f %%' % (row['triangles'],row['area_percent'])))
                output.setText(str(self.output_inventory['types'][k]['faces']) if self.output_inventory is not None and k != 'pending' else '—')
            if self.diagnostic is not None:
                self.diagnostic.data['displayed_recognition'] = mode
            if mode != 'original':
                self.overlay = preview(model, model.labels, by_type=True)
                self.root.addChild(self.overlay)
                _view(self.obj).Visibility = False
        except Exception:
            self.clear_preview()
            self.status.setText(tr('No se pudo mostrar la previsualización.'))
            common.report(traceback.format_exc())

    def recognize(self,*args):
        from time import perf_counter
        from freeform_tools_brep_auto import automatic_tolerance, recognition_settings, StopReconstruction, EffortLimit
        from freeform_tools_brep_diagnostic import Diagnostic
        from freeform_tools_brep_inventory import recognition_inventory
        if self.busy or self.closed:
            return
        self.invalidate_analysis()
        self.cancelled = False
        self.busy = True
        for w in (self.analyze_button,self.generate,self.custom,self.tol,self.mesh_tools):
            w.setEnabled(False)
        self.progress.show()
        def checkpoint(stage):
            self.status.setText(tr(stage))
            QtWidgets.QApplication.processEvents()
            if self.cancelled or self.closed or App.ActiveDocument != self.doc or self.doc.getObject(self.name) != self.obj:
                raise StopReconstruction(tr('Análisis cancelado.'))
        try:
            self.guard()
            checkpoint('Analizando superficies')
            digest = signature(self.obj)
            p,f = source_arrays(self.obj,.05)
            custom = self.tol.value() if self.custom.isChecked() else None
            tol = automatic_tolerance(p,f) if custom is None else custom
            diagnostic = Diagnostic(App.Version(),custom)
            diagnostic.source(p,f)
            diagnostic.data['tolerance_mm'] = tol
            model = analyze(p,f,recognition_settings(tol))
            checkpoint('Análisis inicial completado')
            self.analysis = model
            self.analysis_inventory = recognition_inventory(model)
            self.analysis_digest = digest
            diagnostic.recognition(model,'preview')
            # The existing meridian recognizer has different evidence and can
            # recover tori, but is not a replacement for the initial partition.
            # Display it separately, with bounded cooperative effort.
            if model.cylinders and (len(model.pending) or any(r.surface.kind=='bspline' for r in model.regions)):
                try:
                    from freeform_tools_brep_meridian import recognize
                    start = perf_counter()
                    def tick(stage):
                        checkpoint(stage)
                        if perf_counter()-start > 12.:
                            raise EffortLimit('Meridian preview budget reached.')
                    other = recognize(model,tick)
                    other.seconds = perf_counter()-start
                    checkpoint('Análisis de perfiles completado')
                    if other.regions:
                        self.meridian = other
                        self.meridian_inventory = recognition_inventory(other)
                        diagnostic.recognition(other,'meridian_preview')
                except EffortLimit as exc:
                    diagnostic.event('meridian_preview_skipped', reason=str(exc))
                except StopReconstruction:
                    raise
                except Exception as exc:
                    diagnostic.event('meridian_preview_unavailable', reason=str(exc))
            if len(model.pending):
                try:
                    from freeform_tools_brep_meridian import recognize_extended
                    start = perf_counter()
                    def tick(stage):
                        checkpoint(stage)
                        if perf_counter()-start > 12.:
                            raise TimeoutError('Extended recognition budget reached.')
                    other = recognize_extended(model,tick,self.meridian)
                    if other is not None:
                        other.seconds = perf_counter()-start
                        self.secondary = other
                        self.secondary_inventory = recognition_inventory(other)
                        diagnostic.recognition(other,'secondary_preview')
                except StopReconstruction:
                    raise
                except Exception as exc:
                    diagnostic.event('secondary_preview_unavailable', reason=str(exc))
            if signature(self.obj) != digest:
                raise ValueError(tr('La malla ha cambiado. Repite el análisis.'))
            self.analysis_view.blockSignals(True)
            self.analysis_view.clear()
            self.analysis_view.addItem(tr('Reconocimiento inicial'),'base')
            if self.meridian is not None:
                self.analysis_view.addItem(tr('Reconocimiento meridiano'),'meridian')
            if self.secondary is not None:
                self.analysis_view.addItem(tr('Reconocimiento ampliado'),'secondary')
            self.analysis_view.addItem(tr('Malla original'),'original')
            # Display the best recognized partition, not invariably the first.
            choices = [('base',self.analysis_inventory),('meridian',self.meridian_inventory),
                       ('secondary',self.secondary_inventory)]
            best = min(((tag,inv) for tag,inv in choices if inv is not None),
                       key=lambda pair: pair[1]['types']['pending']['area_percent'])[0]
            self.analysis_view.setCurrentIndex(self.analysis_view.findData(best))
            diagnostic.data['displayed_recognition'] = best
            self.analysis_view.blockSignals(False)
            self.analysis_view.show()
            self.legend.show()
            self.diagnostic = diagnostic
            self.diagnostic.finish('analysis_only')
            if self.export_diagnostic is not None:
                self.export_diagnostic.show()
            self.status.setText(tr('Análisis: tolerancia %.5g mm. Colores sobre la malla original.') % tol)
            self.info.setPlainText(self.comparison_text())
            self.details.show()
            self.redraw()
        except Exception as exc:
            self.analysis = self.meridian = self.secondary = self.refined = self.analysis_digest = None
            self.analysis_inventory = self.meridian_inventory = self.secondary_inventory = self.refined_inventory = None
            self.clear_preview()
            self.status.setText(tr(str(exc)))
            self.analysis_view.hide(); self.legend.hide()
            if not isinstance(exc,StopReconstruction):
                common.report(traceback.format_exc())
        finally:
            self.busy = False
            self.progress.hide()
            for w in (self.analyze_button,self.generate,self.custom,self.tol,self.mesh_tools):
                w.setEnabled(True)

    def comparison_text(self):
        from freeform_tools_brep_inventory import KINDS,NAMES
        lines = []
        for title,inv in ((tr('Reconocimiento inicial'),self.analysis_inventory),
                          (tr('Reconocimiento meridiano'),self.meridian_inventory),
                          (tr('Reconocimiento ampliado'),self.secondary_inventory),
                          (tr('Reconocimiento refinado'),self.refined_inventory)):
            if inv is None: continue
            lines.append(title + ' · ' + tr('Tolerancia %.6g mm') % inv['tolerance_mm'])
            for k,name in zip(KINDS,NAMES):
                t = inv['types'][k]
                if t['triangles']:
                    lines.append('%s: %d / %d △ · %.2f %%' % (tr(name),t['regions'],t['triangles'],t['area_percent']))
            lines.append(tr('Candidatos rechazados registrados: %d') % len(inv['rejected']))
        if self.output_inventory is not None:
            lines.append(tr('Superficies nativas del sólido'))
            for k,name in zip(KINDS[:-1],NAMES[:-1]):
                t = self.output_inventory['types'][k]
                if t['faces']:
                    lines.append('%s: %d · %.2f %%' % (tr(name),t['faces'],t['area_percent']))
            lines.append(tr('Caras planas triangulares: %d (indicador, no prueba de facetado).') % self.output_inventory['triangular_planar_faces'])
            lines.append(tr('Inventarios por tipo; no indican correspondencia individual entre regiones y caras.'))
        return '\n'.join(lines)

    def commit_analyzed(self,*args):
        if self.busy or self.closed:
            return
        try:
            self.guard()
        except Exception as exc:
            self.status.setText(tr(str(exc)))
            return
        if self.accept():
            self.diagnostic.finish('complete')
        else:
            self.status.setText(tr('No se ha podido crear el sólido.'))

    def save_diagnostic(self, *args):
        if not DEVELOPMENT or self.busy or self.diagnostic is None:
            return
        try:
            path, _ = QtWidgets.QFileDialog.getSaveFileName(self.form, tr("Guardar diagnóstico"),
                    "FFT3D_reconstruction_diagnostic.zip", "ZIP (*.zip)")
            if path:
                if not path.lower().endswith(".zip"):
                    path += ".zip"
                self.diagnostic.save(path)
        except Exception as exc:
            common.message(exc)

    def getStandardButtons(self):
        button = QtWidgets.QDialogButtonBox.Cancel
        return int(getattr(button, 'value', button))

    def clear_preview(self):
        return super().clear_preview()

    def guard(self):
        if self.closed or App.ActiveDocument != self.doc or self.doc.getObject(self.name) != self.obj:
            raise ValueError(tr('El documento original no está activo.'))
        if self.analysis is not None and signature(self.obj) != self.analysis_digest:
            self.analysis = self.meridian = self.secondary = self.refined = self.analysis_digest = None
            self.analysis_inventory = self.meridian_inventory = self.secondary_inventory = self.refined_inventory = self.output_inventory = None
            self.model = self.result = None
            self.clear_preview()
            self.legend.hide(); self.analysis_view.hide(); self.commit_button.hide()
            raise ValueError(tr('La malla ha cambiado. Repite el análisis.'))
        if self.model is not None and signature(self.obj) != self.digest:
            self.model = self.result = None
            raise ValueError(tr('La malla ha cambiado. Repite el análisis.'))

    def build(self, *args):
        from freeform_tools_brep_auto import reconstruct_auto, complete_candidate, StopReconstruction
        from freeform_tools_brep_diagnostic import Diagnostic
        if self.busy or self.closed:
            return
        self.model = self.result = None
        self.output_inventory = None
        self.refined = self.refined_inventory = None
        index = self.analysis_view.findData('refined')
        if index >= 0:
            self.analysis_view.removeItem(index)
        self.inventory_report = ''
        self.commit_button.hide()
        for source, output in self.legend_rows.values():
            output.setText('—')
        self.cancelled = False
        self.busy = True
        self.analyze_button.setEnabled(False)
        self.analysis_view.setEnabled(False)
        self.generate.setEnabled(False)
        self.custom.setEnabled(False)
        self.tol.setEnabled(False)
        self.details.setChecked(False)
        self.details.hide()
        self.info.clear()
        if self.export_diagnostic is not None:
            self.export_diagnostic.hide()
        self.mesh_tools.setEnabled(False)
        self.diagnostic = Diagnostic(App.Version(), self.tol.value() if self.custom.isChecked() else None)
        report = None
        outcome = "failed"
        error = None
        self.progress.show()
        def checkpoint(stage):
            self.status.setText(tr(stage))
            QtWidgets.QApplication.processEvents()
            if self.cancelled or self.closed:
                raise StopReconstruction(tr('Reconstrucción cancelada.'))
            if App.ActiveDocument != self.doc or self.doc.getObject(self.name) != self.obj:
                raise StopReconstruction(tr('El documento original no está activo.'))
        try:
            self.guard()
            checkpoint('Analizando malla')
            self.digest = signature(self.obj)
            p, f = source_arrays(self.obj, .05)
            tolerance = self.tol.value() if self.custom.isChecked() else None
            self.diagnostic.source(p, f)
            if self.analysis is not None:
                self.diagnostic.data['displayed_recognition'] = self.analysis_view.currentData()
            for tag,model in (('preview',self.analysis),('meridian_preview',self.meridian),('secondary_preview',self.secondary)):
                if model is not None:
                    try:
                        self.diagnostic.recognition(model,tag)
                    except Exception as exc:
                        self.diagnostic.event('preview_inventory_unavailable',reason=str(exc))
            canonical = {"base":self.analysis,"meridian":self.meridian,"secondary":self.secondary,"refined":self.refined}.get(self.analysis_view.currentData())
            self.model, self.result, report = reconstruct_auto(p, f, tolerance, progress=checkpoint, diagnostic=self.diagnostic, recognized_model=canonical)
            # Diagnostic inventory is best-effort: never reject a valid result
            # solely because a face type or a report could not be inspected.
            try:
                if self.result.shape is not None:
                    self.diagnostic.native_result(self.result.shape)
                    self.output_inventory = self.diagnostic.data['native_result']
                if self.analysis_inventory is None:
                    inv = self.diagnostic.data.get('recognition',{}).get('automatic')
                    self.analysis_inventory = inv
                # An adaptive fit was calculated during reconstruction, not
                # during the initial fast analysis. Show the actual partition.
                inv = self.diagnostic.data.get('recognition',{}).get('adaptive_periodic')
                if (self.analysis is not None and inv is not None and
                        hasattr(self.model,'regions') and len(self.model.pending)==0 and
                        np.array_equal(self.model.labels,self.diagnostic.analysis_labels.get('adaptive_periodic')) and
                        complete_candidate(self.result,self.model.settings.tolerance,len(f))):
                    self.refined,self.refined_inventory = self.model,inv
                    idx = self.analysis_view.findData('original')
                    self.analysis_view.blockSignals(True)
                    try:
                        self.analysis_view.insertItem(max(0,idx),tr('Reconocimiento refinado'),'refined')
                        self.analysis_view.setCurrentIndex(self.analysis_view.findData('refined'))
                        self.diagnostic.data['displayed_recognition'] = 'refined'
                    finally:
                        self.analysis_view.blockSignals(False)
                self.inventory_report = '\n\n' + self.comparison_text()
            except Exception as exc:
                self.diagnostic.event('native_inventory_unavailable',reason=str(exc))
            try:
                self.info.setPlainText(safe_summary(self.model, self.result, self.diagnostic) + self.inventory_report)
                self.details.show()
            except Exception as exc:
                self.diagnostic.event('report_widget_failed', reason=str(exc))
            if self.cancelled:
                outcome = "cancelled"
                self.model = self.result = None
                self.status.setText(tr('Reconstrucción cancelada.'))
                return
            if not complete_candidate(self.result, self.model.settings.tolerance, len(f)):
                self.status.setText(tr('No se ha obtenido un sólido válido dentro de la tolerancia.'))
                return
            self.guard()
            if self.result.general.get('bop_status')=='warnings':
                QtWidgets.QMessageBox.warning(None,tr('Reconstrucción con advertencias BOP'),
                    tr('El sólido está cerrado y supera la validación geométrica, pero hay avisos curva-superficie en BOP. Las operaciones booleanas o de edición pueden fallar. Consulta FFT3DReport; se conserva la malla original.'))
            if self.analysis is not None:
                outcome = 'validated_candidate'
                retention = self.result.general.get('analytic_retention',{}).get('retained_recognized_percent')
                self.status.setText((tr('Sólido válido · conservación analítica muestreada: %.2f %%') % retention) if retention is not None else tr('Sólido válido · conservación analítica no comprobada.'))
                self.commit_button.show()
                self.redraw()
                return
            self.status.setText(tr('Creando sólido'))
            if not self.accept():
                outcome = "document_creation_failed"
                self.status.setText(tr('No se ha podido crear el sólido.'))
            else:
                outcome = "complete"
        except StopReconstruction as exc:
            outcome = "cancelled" if self.cancelled else "interrupted"
            error = str(exc)
            self.model = self.result = None
            self.status.setText(tr(str(exc)))
        except Exception as exc:
            error = traceback.format_exc()
            self.model = self.result = None
            self.status.setText(tr(str(exc)))
            self.info.setPlainText(traceback.format_exc())
            self.details.show()
            common.report(traceback.format_exc())
        finally:
            if self.cancelled: outcome = "cancelled"
            self.diagnostic.finish(outcome, report, error)
            self.busy = False
            if not self.closed:
                self.progress.hide()
                self.generate.setEnabled(True)
                self.analyze_button.setEnabled(True)
                self.analysis_view.setEnabled(True)
                self.custom.setEnabled(True)
                self.tol.setEnabled(True)
                self.mesh_tools.setEnabled(True)
                if outcome != "complete":
                    if self.export_diagnostic is not None:
                        self.export_diagnostic.show()
                    if outcome not in ("cancelled","validated_candidate"):
                        # Give a useful topology hint without modifying the mesh
                        # or changing the reconstruction dispatcher.
                        if self.diagnostic.points is not None:
                            try:
                                from freeform_tools_mesh_inspect import inspect
                                r = inspect(self.diagnostic.points, self.diagnostic.faces)
                                if not r.clean_topology:
                                    self.status.setText(tr('Defectos de topología detectados. Usa Inspeccionar y reparar malla para localizar las zonas afectadas.'))
                                    self.info.appendPlainText('\n' + self.status.text())
                                    self.info.appendPlainText(tr('Aristas abiertas') + ': %d · ' % r.counts['open_edges'] + tr('Aristas no manifold') + ': %d' % r.counts['nonmanifold_edges'])
                                    self.details.show()
                            except Exception:
                                pass

    def accept(self):
        # Also protect against an external host invoking accept directly.
        from freeform_tools_brep_auto import complete_candidate
        if (self.cancelled or self.model is None or self.result is None or
                not complete_candidate(self.result, self.model.settings.tolerance, len(self.model.faces))):
            return False
        return super().accept()

    def reject(self):
        if self.busy:
            self.cancelled = True
            self.status.setText(tr('Cancelando al terminar la operación actual…'))
            return False
        return super().reject()


class MeshToBRepCommand:
    def GetResources(self):
        return {'Pixmap': os.path.join(common.ICONS, 'mesh_brep.svg'),
                'Accel': 'J, Y',
                'MenuText': tr('Reconstruir malla a BRep'),
                'ToolTip': tr('Recupera superficies analíticas y B-spline. Conserva la malla original. J, Y.')}

    def IsActive(self):
        return App.ActiveDocument is not None and common.SESSION is None

    def Activated(self):
        panel = None
        try:
            if common.SESSION is not None or (hasattr(Gui.Control, 'activeDialog') and Gui.Control.activeDialog()):
                raise ValueError('Cierra primero el panel de tareas activo.')
            objects = Gui.Selection.getSelection()
            if len(objects) != 1 or not is_mesh(objects[0]):
                raise ValueError('Selecciona una única malla para reconstruir.')
            developer = DEVELOPMENT and App.ParamGet("User parameter:BaseApp/Preferences/Mod/FreeFormTools3D").GetBool("MeshBRepDeveloperPanel", False)
            panel = (DeveloperReconstructionPanel if developer else ReconstructionPanel)(objects[0])
            common.SESSION = panel
            from freeform_tools_ui_help import compact_panel;compact_panel(panel);Gui.Control.showDialog(panel)
            Gui.Selection.clearSelection()
        except Exception as exc:
            if panel is not None:
                panel.cleanup()
            common.message(exc)


Gui.addCommand('FFT3D_MeshToBRep', MeshToBRepCommand())
