# BETA 0.29.24.1 — Windows portable installer hotfix

Based on 0.29.24 ([original integration notes](MESH_REPAIR_02924.md)). A Windows user reported `PermissionError: [WinError 5]` at `stage.rename(dest)` after successful archive verification, extraction and CLI STL probe. The exact cause of the Windows lock/denial is not known. No security settings need changing.

- The official pinned ZIP is still downloaded into a temporary directory, checked for length and SHA-256, then safely extracted into an exclusively created new final directory. The CLI probe runs in that directory. The `fft3d-install.json` readiness manifest is written last; discovery does not accept a missing/invalid manifest. No executable directory is renamed after use.
- Existing caches are not overwritten. If this invocation's new directory fails validation, cleanup is attempted with bounded retries; if cleanup is denied, the precise incomplete path is reported. Pre-existing incomplete directories are not automatically deleted. No security policy changes or admin permissions.
- Installation errors now produce a visible dialog with the destination and actual error. Success logs the executable location and resumes the same repair using the existing union engine. Geometry algorithms and acceptance criteria are unchanged.
- The cache remains `App.getUserAppDataDir()/FreeFormTools3D/engines/OpenSCAD/2021.01-win-x64`.

## Acceptance on Windows

Keep ordinary OpenSCAD installed and Smart App Control enabled. Replace the workbench with this beta and restart FreeCAD. With the original Manillar OSSA selected, close the panel and execute:

```python
import freeform_tools_openscad as engine
engine.PORTABLE_TEST = True
print(engine.find_openscad())
```

If no managed cache exists, `None` is expected. Open Inspector & Repair, select Repair Mesh and authorize the one download. The repair should continue automatically. Check `print(engine.find_openscad(portable_only=True))` for a path in the managed cache. Repeat on the original mesh in the same session: no second download should occur. Reset `engine.PORTABLE_TEST = False` (or restart).

If a visible error appears, retain the diagnostic. Do not disable application-control policies or overwrite incomplete directories.

## Tests

81 selected tests and 6 subtests passed (previous regression selection plus five hotfix tests: directory rename denied, cancel after successful probe, preserve pre-existing incomplete directory, transient cleanup lock, persistent cleanup lock). Mocked archive, network and Windows lock behavior; actual Linux OpenSCAD CLI STL probe also passed. Actual Windows extraction, execution in final cache, GUI and repair continuation still require user validation.
