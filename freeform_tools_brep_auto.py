"""One-command reconstruction policy, independent of the task panel.

No object-name/shape-specific branches; never relax the selected tolerance.
The deadline is cooperative, not a way to interrupt native OCCT calls.
"""
from time import perf_counter
import numpy as np
import math
from freeform_tools_brep_regions import Settings, analyze
from freeform_tools_brep_cad import reconstruct
from freeform_tools_brep_general import analyze_general, reconstruct_general
from freeform_tools_mesh_ffd import arrays


class StopReconstruction(Exception):
    pass


class EffortLimit(StopReconstruction):
    """Internal cooperative deadline, distinct from user cancellation."""
    pass


def automatic_tolerance(points, faces):
    p, f = arrays(points, faces)
    diagonal = float(np.linalg.norm(np.ptp(p, axis=0)))
    if not np.isfinite(diagonal) or diagonal <= 0 or not len(f):
        raise ValueError('Invalid mesh dimensions.')
    tri = p[f[::max(1, len(f)//4096)]]
    edges = np.linalg.norm(tri - np.roll(tri, 1, axis=1), axis=2)
    # Scale-aware bounded heuristic, not a certified geometric error.
    raw=float(np.clip(max(.005*diagonal, .1*float(np.median(edges))),
                         .01, max(.01, min(.5, .01*diagonal))))
    return max(.01,math.ceil(raw*100-1e-10)/100)


def recognition_settings(tolerance):
    """Exactly the settings of the first automatic analytic/freeform pass."""
    from dataclasses import replace
    return replace(Settings(tolerance=tolerance, organic_tolerance=tolerance),
                   freeform=True, balance_radius=True, uv_freeform=True)


def complete_candidate(result, tolerance, source_count):
    if result.status != 'complete' or result.shape is None or len(result.pending):
        return False
    s = result.shape
    # Every underlying complete engine has already run native BOP, topology
    # and volume gates. Do not repeat expensive BOP at the panel boundary.
    return (not s.isNull() and len(s.Solids) == 1 and s.isClosed() and s.isValid()
            and np.isfinite(s.Volume) and s.Volume > 0
            and len(result.labels) == source_count
            and len(s.Faces)>0
            and all(m is not None and m.count > 0 and np.isfinite(m.maximum)
                    and m.maximum <= tolerance for m in (result.forward, result.reverse)))


def reconstruct_legacy(points, faces, tolerance=None, progress=None, seconds=180., diagnostic=None, fallback_seconds=130., canonical_model=None):
    """Return (model, result, report). Only complete, validated solids qualify."""
    from freeform_tools_brep_cad import Result
    start = perf_counter()
    auto = tolerance is None
    tolerance = automatic_tolerance(points, faces) if auto else float(tolerance)
    points, faces = arrays(points, faces)
    settings = Settings(tolerance=tolerance, organic_tolerance=tolerance)
    if diagnostic is not None:
        diagnostic.data.update(tolerance_mm=tolerance, automatic_tolerance=auto, effort_limit_seconds=seconds, fallback_limit_seconds=fallback_seconds)
    report = ['Geometric tolerance: %.6g mm (%s)' % (tolerance, 'automatic' if auto else 'custom')]
    def checkpoint(stage):
        if diagnostic is not None: diagnostic.stage(stage)
        if progress: progress(stage)
        if perf_counter()-start > seconds:
            raise EffortLimit('Automatic reconstruction effort limit reached (between operations).')
    base = None
    analytic_model = None
    retained_model = None
    cancelled = False
    advisory_candidate = None
    best = None
    def consider(model, result):
        nonlocal best
        if canonical_model is None:
            return True
        from freeform_tools_brep_retention import annotate, score
        try:
            m=annotate(result,canonical_model,progress or (lambda s:None))
        except StopReconstruction:raise
        except Exception as exc:
            report.append('Analytic verification unavailable: '+str(exc))
            if best is None:best=(model,result)
            return False
        if best is None or 'analytic_retention' not in best[1].general:
            best=(model,result)
        else:
            previous=best[1].general['analytic_retention']['region_coverage']
            if score(result)>score(best[1]) and all(m['region_coverage'].get(i,0)>=v for i,v in previous.items()):
                best=(model,result)
        return bool(m['all_confirmed_preserved'] or not m['recognized_area'])
    try:
        checkpoint('Checking mesh topology')
        base = analyze_general(points, faces, settings)
        if diagnostic is not None:
            diagnostic.data["topology"] = dict(euler=base.euler, volume_mm3=base.volume, area_mm2=base.area)
        # Retain exact and radial candidates from the prior release. Use the
        # same tolerance for both analytic and freeform portions of a solid.
        for name in ('Analytic and radial surfaces', 'Local meridian analytic atlas', 'Shared analytic arrangement', 'Secondary analytic recognition', 'Periodic section atlas',
                     'Axis-to-axis revolution', 'Analytic plane cell reconstruction', 'Regional cylindrical hybrid', 'Protected regional hybrid', 'Analytic guide recovery', 'Inverse SubD surfaces', 'Adaptive local atlas', 'Legacy local atlas'):
            if name == 'Local meridian analytic atlas' and not getattr(analytic_model,'cylinders',[]):
                continue
            if name == 'Shared analytic arrangement' and not getattr(analytic_model,'regions',[]):
                continue
            if name == 'Secondary analytic recognition' and not len(getattr(analytic_model,'pending',[])):
                continue
            if name == 'Periodic section atlas' and base.euler != 0:
                if diagnostic is not None: diagnostic.event('skipped', strategy=name, reason='Euler != 0')
                continue
            if name == 'Axis-to-axis revolution' and base.euler != 2:
                if diagnostic is not None: diagnostic.event('skipped', strategy=name, reason='Euler != 2')
                continue
            if name in ('Analytic plane cell reconstruction','Regional cylindrical hybrid','Protected regional hybrid') and not getattr(analytic_model, 'regions', None):
                continue
            if name == 'Analytic plane cell reconstruction' and (
                    len(getattr(analytic_model,'pending',[])) or
                    any(r.surface.kind not in ('plane','cylinder') for r in analytic_model.regions)):
                continue
            if name == 'Analytic guide recovery' and not getattr(retained_model,'curved',[]):
                continue
            if name == 'Protected regional hybrid' and len(faces)<=1200:
                continue
            checkpoint(name)
            if diagnostic is not None: diagnostic.begin_engine(name)
            try:
                if name == 'Analytic and radial surfaces':
                    model = analyze(points, faces, recognition_settings(tolerance))
                    analytic_model = retained_model = model
                    if diagnostic is not None:
                        # Diagnostics are observational; never veto an engine.
                        try:
                            diagnostic.recognition(model)
                        except Exception as exc:
                            diagnostic.event('recognition_inventory_unavailable', reason=str(exc))
                        for region in model.regions:
                            method = getattr(region.surface,'method','')
                            if method in ('constrained LSCM','positive-weight harmonic'):
                                diagnostic.event('uv_fit',method=method,triangles=len(region.indices),
                                                 poles=list(region.surface.net.shape[:2]),peak_mm=region.surface.peak)
                        for count, reason in model.freeform_issues:
                            diagnostic.event('freeform_region_rejected',triangles=count,reason=reason)
                    checkpoint('Validating analytic / radial surfaces')
                    # A fully covered fit may avoid building partial plane shells.
                    # Complete initial partitions and their fast paths are untouched.
                    result = None
                    if len(getattr(model,'pending',[])) and getattr(model,'freeform_issues',[]):
                        from freeform_tools_brep_freeform import retry_pending_bands
                        try:
                            refined = retry_pending_bands(model,checkpoint,diagnostic)
                            if refined is not None and not len(refined.pending):
                                if diagnostic is not None: diagnostic.recognition(refined,'adaptive_periodic')
                                trial = reconstruct(refined)
                                if complete_candidate(trial,tolerance,len(faces)) and trial.general.get('bop_status')!='warnings':
                                    result,model = trial,refined
                                    report.append('Adaptive periodic freeform: refined both spline directions.')
                        except StopReconstruction:
                            raise
                        except Exception as exc:
                            report.append('Adaptive periodic freeform: '+str(exc))
                    if result is None:
                        result = reconstruct(model)
                elif name == 'Local meridian analytic atlas':
                    from freeform_tools_brep_meridian_cad import reconstruct_meridian
                    model = base
                    result = reconstruct_meridian(analytic_model, checkpoint=checkpoint, diagnostic=diagnostic)
                elif name == 'Shared analytic arrangement':
                    from freeform_tools_brep_arrangement import reconstruct_arrangement
                    model = base
                    result = reconstruct_arrangement(analytic_model, checkpoint=checkpoint, diagnostic=diagnostic)
                elif name == 'Secondary analytic recognition':
                    from freeform_tools_brep_meridian import recognize,recognize_extended
                    from freeform_tools_brep_arrangement import reconstruct_arrangement
                    t0 = perf_counter()
                    def tick(stage):
                        checkpoint(stage)
                        if perf_counter()-t0>15.:
                            raise TimeoutError('Extended recognition budget reached.')
                    prior = recognize(analytic_model,tick) if analytic_model.cylinders else analytic_model
                    model = recognize_extended(analytic_model,tick,prior)
                    if model is None:
                        raise ValueError('No increased analytic coverage.')
                    model.seconds = perf_counter()-t0
                    if diagnostic is not None: diagnostic.recognition(model,'secondary_automatic')
                    # Keep the enlarged partition even when it cannot close by itself.
                    retained_model = model
                    if len(model.pending):
                        report.append('Extended recognition retained for hybrid reconstruction.')
                        if diagnostic is not None:diagnostic.end_engine('retained')
                        continue
                    result = reconstruct_arrangement(model,checkpoint=checkpoint,diagnostic=diagnostic)
                elif name == 'Axis-to-axis revolution':
                    from freeform_tools_brep_revolution import reconstruct_revolution
                    model = base
                    result = reconstruct_revolution(base, checkpoint=checkpoint, diagnostic=diagnostic)
                elif name == 'Analytic plane cell reconstruction':
                    from freeform_tools_brep_cells import reconstruct_cells
                    model = base
                    result = reconstruct_cells(analytic_model, checkpoint=checkpoint, diagnostic=diagnostic)
                elif name == 'Regional cylindrical hybrid':
                    from freeform_tools_brep_regional import reconstruct_regional
                    model = base
                    result = reconstruct_regional(analytic_model, checkpoint=checkpoint, diagnostic=diagnostic)
                elif name == 'Protected regional hybrid':
                    from freeform_tools_brep_protected import reconstruct_protected
                    model = base
                    result = reconstruct_protected(analytic_model, checkpoint=checkpoint, diagnostic=diagnostic)
                elif name == 'Analytic guide recovery':
                    from freeform_tools_brep_envelope import reconstruct_envelope
                    model = retained_model
                    result = reconstruct_envelope(model,checkpoint=checkpoint,diagnostic=diagnostic)
                    if complete_candidate(result,tolerance,len(faces)):
                        from freeform_tools_brep_local_refine import refine
                        # The previous validated candidate is retained automatically.
                        # Cancellation still propagates; an effort limit keeps the best
                        # strict candidate rather than discarding it.
                        try:result = refine(model,result,checkpoint=checkpoint,diagnostic=diagnostic)
                        except EffortLimit:pass
                        except StopReconstruction:raise
                        except Exception as exc:
                            report.append('Optional regional refinement: '+str(exc))
                elif name == 'Inverse SubD surfaces':
                    from freeform_tools_brep_subd import reconstruct_subd
                    model = base
                    result = reconstruct_subd(base, checkpoint=checkpoint, diagnostic=diagnostic)
                else:
                    model = base
                    mode = {'Periodic section atlas':'section','Adaptive local atlas':'adaptive',
                            'Legacy local atlas':'local'}[name]
                    result = reconstruct_general(base, mode=mode, checkpoint=checkpoint, **({"diagnostic": diagnostic} if diagnostic is not None else {}))
                # A finished, validated result must not be discarded solely
                # because a native call crossed the search deadline.
                if diagnostic is not None: diagnostic.stage('Checking reconstruction result')
                if progress: progress('Checking reconstruction result')
                if complete_candidate(result, tolerance, len(faces)):
                    if result.general.get('bop_status')=='warnings':
                        advisory_candidate=result
                        report.append('%s: valid closed candidate with %d curve-on-surface BOP warnings; checking strict alternatives.' %
                                      (name,result.general.get('bop_warning_count',0)))
                        if diagnostic is not None:diagnostic.end_engine('advisory',result)
                        continue
                    if consider(model,result):
                        report.append('%s: accepted, %d faces.' % (name, len(result.shape.Faces)))
                        result.seconds = perf_counter()-start
                        result.notes.extend(report)
                        if diagnostic is not None: diagnostic.end_engine("accepted", result)
                        return model, result, report
                    report.append('%s: valid candidate retained for comparison, analytic retention incomplete.' % name)
                    if diagnostic is not None: diagnostic.end_engine("candidate", result)
                    continue
                report.append('%s: no complete reduced solid within tolerance.' % name)
                report.extend(str(v) for v in result.general.get('attempts', []))
                report.extend(str(v) for v in result.notes)
                report.extend(str(v) for v in list(result.issues.values())[:12])
                if diagnostic is not None: diagnostic.end_engine("rejected", result)
            except StopReconstruction as exc:
                if diagnostic is not None: diagnostic.end_engine("interrupted", error=exc)
                raise
            except Exception as exc:
                report.append('%s: %s' % (name, str(exc) or type(exc).__name__))
                if diagnostic is not None: diagnostic.end_engine('exception', error=exc)
    except EffortLimit as exc:
        report.append(str(exc))
    except StopReconstruction as exc:
        report.append(str(exc))
        cancelled = True
    if base is None:
        raise ValueError('\n'.join(report) or 'Mesh analysis failed.')
    # A fully analytic, basic-valid result with explicitly classified
    # curve-on-surface warnings is useful, but never silently preferred to
    # a strict analytic result. Do not return it after user cancellation.
    if not cancelled and advisory_candidate is not None and best is None:
        advisory_candidate.seconds=perf_counter()-start
        report.append('Analytic candidate accepted with explicit BOP warnings; advanced CAD operations may fail.')
        advisory_candidate.notes.extend(report)
        return base,advisory_candidate,report
    # Reserve a separate bounded recovery window, including when the smooth
    # search exhausted its budget. Never resume after external cancellation.
    if not cancelled and fallback_seconds > 0:
        name = 'Planar hybrid / faceted fallback'
        fallback_start = perf_counter()
        def fallback_checkpoint(stage):
            if diagnostic is not None: diagnostic.stage(stage)
            if progress: progress(stage)
            if perf_counter()-fallback_start > fallback_seconds:
                raise EffortLimit('Faceted fallback effort limit reached (between operations).')
        if diagnostic is not None: diagnostic.begin_engine(name)
        try:
            from freeform_tools_brep_fallback import reconstruct_fallback
            fallback_checkpoint(name)
            candidate = reconstruct_fallback(base, checkpoint=fallback_checkpoint, diagnostic=diagnostic, analytic_model=analytic_model)
            if progress: progress('Checking fallback result')
            if complete_candidate(candidate, tolerance, len(faces)):
                if getattr(retained_model,'curved',[]) and candidate.general.get('fallback_validated'):
                    try:
                        from freeform_tools_brep_local_refine import refine
                        candidate=refine(retained_model,candidate,checkpoint=fallback_checkpoint,diagnostic=diagnostic)
                    except EffortLimit:pass
                    except StopReconstruction:raise
                    except Exception as exc:report.append('Optional regional refinement: '+str(exc))
                report.append('%s: accepted, %d faces (%s).' % (name, len(candidate.shape.Faces), candidate.general.get('strategy')))
                if consider(base,candidate):
                    candidate.seconds = perf_counter()-start
                    candidate.notes.extend(report)
                    if diagnostic is not None: diagnostic.end_engine('accepted',candidate)
                    return base,candidate,report
                if diagnostic is not None: diagnostic.end_engine('candidate',candidate)
            report.extend(candidate.notes)
            report.extend(candidate.issues.values())
            if diagnostic is not None: diagnostic.end_engine('rejected',candidate)
        except EffortLimit as exc:
            report.append(str(exc))
            if diagnostic is not None: diagnostic.end_engine('effort_limit',error=exc)
        except StopReconstruction as exc:
            cancelled=True
            report.append(str(exc))
            if diagnostic is not None: diagnostic.end_engine('interrupted',error=exc)
        except Exception as exc:
            report.append('%s: %s' % (name,str(exc) or type(exc).__name__))
            if diagnostic is not None: diagnostic.end_engine('exception',error=exc)
    if cancelled:
        raise StopReconstruction('Reconstruction cancelled.')
    if best is not None:
        chosen_model,chosen=best
        chosen.seconds=perf_counter()-start
        chosen.notes.extend(report)
        return chosen_model,chosen,report
    result = Result('failed', None, np.full(len(faces), -1, dtype=int),
                    issues={-1:'No validated complete solid returned.'},
                    seconds=perf_counter()-start, general={'attempts':report})
    return base, result, report


def reconstruct_auto(points, faces, tolerance=None, progress=None, seconds=180., diagnostic=None,
                     fallback_seconds=130., recognized_model=None):
    """Native reconstruction with a canonical recognition partition and retention checks."""
    from freeform_tools_brep_retention import annotate
    from freeform_tools_brep_meridian import recognize,recognize_extended
    start=perf_counter();tick=progress or (lambda s:None)
    tolerance=automatic_tolerance(points,faces) if tolerance is None else float(tolerance)
    p,f=arrays(points,faces)
    # Same exact partition as shown in the panel whenever present.
    if (recognized_model is not None and recognized_model.settings.tolerance==tolerance
            and np.array_equal(recognized_model.points,p) and np.array_equal(recognized_model.faces,f)):
        model=recognized_model
    else:
        model=analyze(p,f,recognition_settings(tolerance))
        if len(model.pending):
            try:
                r=recognize(model) if model.cylinders else model
                extended=recognize_extended(model,baseline=r)
                if extended is not None and extended.coverage>=model.coverage:model=extended
                elif r.coverage>=model.coverage:model=r
            except Exception:
                pass
    if diagnostic is not None:
        diagnostic.data.update(tolerance_mm=tolerance,automatic_tolerance=recognized_model is None)
        try:diagnostic.recognition(model,'canonical')
        except Exception as exc:diagnostic.event('recognition_inventory_unavailable',reason=str(exc))
    notes=[]
    # Retain the fast established organic reconstruction if it already succeeds
    # without sacrificing any recognized analytical region. No density or coverage gate.
    if model.closed_atlas is not None or any(r.surface.kind=='bspline' for r in model.regions):
        try:
            if diagnostic is not None:diagnostic.begin_engine('Established smooth reconstruction')
            tick('Checking established smooth reconstruction')
            smooth=reconstruct(model)
            if complete_candidate(smooth,tolerance,len(f)) and smooth.general.get('bop_status')!='warnings':
                m=annotate(smooth,model,tick)
                if (m['all_confirmed_preserved'] or not m['recognized_area']) and not smooth.general.get('faceted_faces',0):
                    smooth.seconds=perf_counter()-start
                    smooth.general['analytic_complete']=m['all_confirmed_preserved']
                    if diagnostic is not None:diagnostic.end_engine('accepted',smooth)
                    return model,smooth,['Established smooth reconstruction preserved.']
            if diagnostic is not None:diagnostic.end_engine('candidate',smooth)
        except StopReconstruction:raise
        except Exception as exc:
            notes.append('Established smooth reconstruction: '+str(exc))
            if diagnostic is not None:diagnostic.end_engine('exception',error=exc)
    legacy_model,old,report=reconstruct_legacy(p,f,tolerance,progress=progress,seconds=seconds,diagnostic=diagnostic,fallback_seconds=fallback_seconds,canonical_model=model)
    notes.extend(report)
    if complete_candidate(old,tolerance,len(f)) and 'analytic_retention' not in old.general:
        try:annotate(old,model,tick)
        except StopReconstruction:raise
        except Exception as exc:notes.append('Legacy retention measurement failed: '+str(exc))
    selected=old
    if selected.shape is not None:
        m=selected.general.get('analytic_retention')
        if m is not None:
            notes.append('Analytic source region retention: '+('%.2f %%'%m['retained_recognized_percent'] if m['retained_recognized_percent'] is not None else 'no analytic regions'))
            selected.general['analytic_complete']=m['all_confirmed_preserved']
    selected.notes.extend(notes);selected.seconds=perf_counter()-start
    return legacy_model,selected,notes
