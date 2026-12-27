# BETA 0.29.24 — OpenSCAD on demand

Geometry algorithms, budgets, candidate validators and BRep reconstruction remain unchanged from 0.29.23. The new dependency integration is experimental.

- Normal discovery: PATH and standard Windows installation folders (including versioned OpenSCAD directories); standard macOS app locations; then managed portable cache on Windows x64. Existing OpenSCAD remains untouched.
- Only after individually valid intersecting shells are prepared and previous Boolean backends fail, the GUI offers the missing OpenSCAD dependency. No consent means no download. If the geometry is not eligible, the offer is not shown.
- Windows x64: OpenSCAD 2021.01 official ZIP, https://files.openscad.org/OpenSCAD-2021.01-x86-64.zip, 21,884,613 bytes, pinned SHA-256 `fb0caabf5bbc89f8f2f80c10b79ae64d697aaff6efd58b2756f5d6270edb7ba7` (official download index and SourceForge mirror checksum consulted). The official .sha256 endpoint could not be opened in the research tool; the pin is corroborated by the mirror. No executable bundled in this workbench ZIP.
- HTTPS download with size/digest checks; staging directory; safe bounded ZIP extraction; preserve the full upstream package including licenses; actual CLI binary STL probe; atomic publish. No changes to application-control policies, PATH, registry or system install. No upload of mesh data. A Windows security block is an error, not bypassed. Subsequent use is offline. Cache is in `App.getUserAppDataDir()/FreeFormTools3D/engines/OpenSCAD/2021.01-win-x64`, outside Mod, so survives workbench upgrades for that FreeCAD user profile. Linux/macOS retain system discovery, manual installation if unavailable.
- Progress/cancel during download/extraction; network operations may block until socket timeout (25 s), probe up to 30 s; cancellation cooperative. Subsequent Boolean calculation uses existing timeout and validators. Failure does not publish an incomplete installation. If an invalid pre-existing cache is found, it is not overwritten. If an existing installed OpenSCAD fails geometrically, no alternate download is triggered automatically.
- Manifold: log explicit missing package, explicit policy block, or other import/load failure; optional dependency remains optional.

## Windows acceptance tests (do not uninstall OpenSCAD)

1. Install beta normally; restart FreeCAD. Open original multi-shell Manillar OSSA, inspect and Repair Mesh. Existing OpenSCAD should be found; no download offer. In the report look for `Shell union · OpenSCAD CGAL` and `OpenSCAD executable:`.
2. Close panel, select original mesh (unhide if necessary). Python console:

```python
import freeform_tools_openscad as engine
engine.PORTABLE_TEST = True
print(engine.find_openscad())
```

On first use expect `None` if no managed package exists. The flag is session-only and excludes installed system OpenSCAD and other Boolean backends during the union path, without disabling any local repair strategy or changing security settings. Repair the original mesh again. Confirm the download offer, wait for the CLI probe and normal repair. The report should point into the cache. If the system blocks the portable executable, report the error; leave security enabled. The installed version remains available normally.

3. Close panel and repeat Repair Mesh with the original while test mode is still active. No download prompt; existing cache used. Reset in Python console:

```python
engine.PORTABLE_TEST = False
print(engine.find_openscad())
```

Restart also resets the flag. Existing system install is preferred by default.

## Test scope

76 selected tests (6 subtests) passed including prior reconstruction and repair regression tests, synthetic real Linux OpenSCAD Boolean and exact validation, staged installer fixture with fake archive/HTTP and probe mocks (including checksum, traversal, cancellation, OS block, reuse and consent callback routing). Actual Linux OpenSCAD CLI cube export probe passed. Windows network download, actual ZIP contents, GUI integration, Smart App Control, and Windows portable execution are not yet tested. No guarantee that the portable binary will be accepted by Windows application-control policies.
