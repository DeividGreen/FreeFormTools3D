"""Opt-in export of one reconstruction run; no network or automatic file writes."""
import io
import json
import platform
import re
import zipfile
from time import perf_counter
from collections import Counter
from dataclasses import asdict
import numpy as np

VERSION = '0.29.73'


class Diagnostic:
    def __init__(self, app_version=(), custom_tolerance=None):
        self.start = perf_counter()
        self.data = dict(schema=1, workbench=VERSION, freecad=list(app_version),
                         python=platform.python_version(), numpy=np.__version__,
                         system=platform.system(), custom_tolerance_mm=custom_tolerance,
                         engines=[], events=[], stages=[], outcome='running')
        self.points = self.faces = None
        self.analysis_labels = {}
        self.engine = None
        self.stage_start = self.start

    def elapsed(self):
        return round(perf_counter()-self.start, 6)

    def source(self, points, faces):
        self.points, self.faces = np.asarray(points), np.asarray(faces)
        self.data['mesh'] = dict(vertices=len(points), triangles=len(faces),
                                 extent_mm=np.ptp(points, axis=0).tolist())

    def recognition(self, model, stage='automatic'):
        if not hasattr(model,'labels'):
            return
        from freeform_tools_brep_inventory import recognition_inventory
        self.data.setdefault('recognition',{})[stage] = recognition_inventory(model)
        self.analysis_labels[stage] = np.asarray(model.labels,dtype=int).copy()

    def native_result(self, shape):
        from freeform_tools_brep_inventory import native_inventory
        self.data['native_result'] = native_inventory(shape)
        try:
            from freeform_tools_brep_validation import topology_budget
            t = self.data.get('tolerance_mm')
            self.data['native_result']['topological_tolerance_mm'] = float(shape.getTolerance(1))
            if t is not None:
                self.data['native_result']['reference_topology_budget_mm'] = topology_budget(shape,t)
        except Exception:
            pass

    def event(self, kind, **fields):
        self.data['events'].append(dict(seconds=self.elapsed(), engine=self.engine,
                                        kind=kind, **fields))

    def stage(self, message):
        now = perf_counter()
        # Coalesce repeated patch/sample checkpoints; retain the last exact label.
        key = re.sub(r'\d+(?:\.\d+)?', '#', str(message))
        stages = self.data['stages']
        if stages:
            stages[-1]['seconds_spent'] = round(now-self.stage_start, 6)
        if stages and stages[-1]['group'] == key and stages[-1]['engine'] == self.engine:
            stages[-1]['last'] = str(message)
            stages[-1]['checkpoints'] += 1
            return
        self.stage_start = now
        stages.append(dict(engine=self.engine, group=key, first=str(message), last=str(message),
                           start_seconds=self.elapsed(), seconds_spent=0., checkpoints=1))

    def begin_engine(self, name):
        self.engine = name
        self.data['engines'].append(dict(name=name, start_seconds=self.elapsed(), status='running'))

    def end_engine(self, status, result=None, error=None):
        row = self.data['engines'][-1]
        row.update(status=status, seconds=round(self.elapsed()-row['start_seconds'], 6))
        if error is not None: row['error'] = str(error)
        if result is not None:
            row.update(result_status=result.status, notes=list(result.notes),
                       issues={str(k):str(v) for k,v in result.issues.items()},
                       pending_triangles=len(result.pending),
                       faces=len(result.shape.Faces) if result.shape is not None else None,
                       forward=asdict(result.forward) if result.forward is not None else None,
                       reverse=asdict(result.reverse) if result.reverse is not None else None)
        if result is not None and 'analytic_retention' in result.general:
            row['analytic_retention']=result.general['analytic_retention']
        self.engine = None

    def finish(self, outcome, report=None, error=None):
        if self.data['stages']:
            self.data['stages'][-1]['seconds_spent'] = round(perf_counter()-self.stage_start, 6)
        self.data.update(outcome=outcome, total_seconds=self.elapsed())
        if report is not None: self.data['report'] = list(report)
        if error is not None: self.data['error'] = str(error)

    def save(self, path):
        # Include the exact input arrays so an unseen failure can be reproduced.
        with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr('diagnostic.json', json.dumps(self.data, ensure_ascii=False, indent=2, allow_nan=False))
            if self.points is not None:
                b = io.BytesIO()
                np.savez(b, points=self.points, faces=self.faces)
                z.writestr('source_mesh.npz', b.getvalue())
            if self.analysis_labels:
                b = io.BytesIO()
                np.savez(b, **self.analysis_labels)
                z.writestr('recognition_labels.npz', b.getvalue())
