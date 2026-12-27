<p align="center"><img src="Resources/icons/freeform_tools3d.svg" width="100" alt="FreeForm Tools 3D icon"></p>

# FreeForm Tools 3D

**Direct CAD editing, freeform deformation, mesh editing and reconstruction for FreeCAD.**

[Español](README_ES.md) · [Demonstrations](DEMOS.md) · [User manual (previous release)](docs/USER_MANUAL.md) · [Quick start](docs/QUICK_START.md) · [Spanish tool guide](GUIA_RAPIDA.md) · [Known limitations](docs/LIMITATIONS.md) · [Changelog](CHANGELOG.md)

## See it in action

**Direct mesh modeling** — transform a sphere into an organic helmet using cage deformation and interactive mesh editing.

![Direct mesh modeling demonstration in FreeCAD](https://raw.githubusercontent.com/DeividGreen/FreeFormTools3D-Demos/main/media/demos/10-mesh-modeling.gif)

[Open MP4](https://github.com/DeividGreen/FreeFormTools3D-Demos/blob/main/media/demos/10-mesh-modeling.mp4) · [Explore all 13 demonstrations](DEMOS.md)

The gallery includes seven new demonstrations for v0.29.82. The illustrated manual covers the earlier public release; for the new tools, see the updated [tool guide](GUIA_RAPIDA.md) (Spanish) and [changelog](CHANGELOG.md).

## Public release 0.29.82

FreeForm Tools 3D complements parametric modeling with interactive spatial tools. CAD operations work with BRep geometry where supported; mesh operations work directly on triangulated geometry. The workbench can also attempt to recover native CAD surfaces from a mesh.

| Tool family | Capabilities |
|---|---|
| 3D curves | Polylines, nodes, alignment, length, corner rounding, B-splines, interpolation and tangency controls |
| Profiles and sweeps | Normal profiles, multi-section sweeps, auxiliary guides and channel correspondence |
| Direct CAD editing | Movable vertices, edges and faces; proportional editing, snapping, compatible planarity and geometric constraints |
| Selection | Brush and rectangular CAD selection, with visible/through options |
| Freeform modifiers | FFD cage, global and local twist, protected regions and Bend for compatible CAD and meshes |
| Surface modeling | Subdivision, inset, extrusion and depression, edge smoothing, face unification |
| CAD utilities | Interactive viewport cut, face copies, native Part offset, independent copy and CAD preparation |
| Direct mesh editing | Vertex, edge and triangle selection, transforms, contours, section insertion, adaptive refinement and smoothing |
| Mesh to CAD | Automatic surface recognition, reconstruction, comparison of recognized regions and output face types |
| Mesh repair | Defect inspection, repair on a copy, local hole closure and preparation of compatible intersecting shells |

The tools are organized into toolbar groups. Open the arrow beside a group to see its related commands, or use the workbench menu. Hover over controls for contextual help.

### Highlights since the previous public release

- A dedicated mesh modeling, inspection, repair and mesh-to-BRep workflow.
- Bend and twist with protected ends, more flexible cage deformation with fixed elements and rigid mobile groups.
- Adaptive curved inset, CAD recovery for chained editing and an interactive viewport cut tool.
- Cleaner public panels, native viewport navigation in the mesh editor and task-local keyboard shortcuts for CAD transforms and selection.

### Keyboard shortcuts

When the 3D viewport has keyboard focus and the corresponding task panel is active:

- **Shift+G / R / S:** Move / Rotate / Scale.
- **Shift+V / E / F:** Vertex / Edge / Face selection in the CAD brush/frame selector.

## Installation

1. Download the public release ZIP from [GitHub Releases](https://github.com/DeividGreen/FreeFormTools3D/releases).
2. In FreeCAD's Python console, run `print(App.getUserAppDataDir())` to locate your user data directory.
3. Close FreeCAD. Extract the archive and place its `FreeFormTools3D` folder into the user directory's `Mod` folder. The final path must end in `Mod/FreeFormTools3D/InitGui.py`.
4. When updating, replace the previous workbench folder entirely (keep a backup outside `Mod`). Do not install two editions side by side. Move any obsolete VertexTools3D installation outside `Mod`.
5. Restart FreeCAD and select **FreeForm Tools 3D**.

Requires the FreeCAD Python environment with Part, Draft, Qt/PySide, Pivy and NumPy. No separate Python or external mesh-to-CAD engine is required. Some optional reconstruction candidates can use available SciPy/VTK; the regular reconstruction does not require installing them separately. Mesh repair may offer an optional portable OpenSCAD installation on supported Windows systems, with explicit consent.

The developer uses FreeCAD 26.3 on Windows; selected automated and native checks also ran on FreeCAD 1.0/Linux. Other versions and platforms are not comprehensively validated.

## Privacy, external tools and security

Modeling, mesh recognition, reconstruction and repair take place locally. The workbench does not implement telemetry or upload CAD documents or meshes to a remote service.

The optional mesh-shell union can use an existing local OpenSCAD installation. If none is available, on Windows x64 the repair panel may offer to download the official portable OpenSCAD 2021.01 archive (approximately 21 MB) from `https://files.openscad.org/`. The request is made only after explicit confirmation; it sends ordinary HTTP connection metadata to the download host, not model data. The installer checks the pinned archive size and SHA-256, rejects unsafe ZIP paths, and verifies the local executable before marking the installation ready. It stores the extracted files below FreeCAD's user-data directory, in `FreeFormTools3D/engines/OpenSCAD/`. The download is optional and declining it does not prevent use of the other tools. OpenSCAD processes temporary local STL files for the union operation.

NumPy is required. SciPy, Shapely, VTK and Manifold are used by selected optional algorithms when available in FreeCAD's environment; the workbench does not install these Python packages itself. Some advanced repair strategies are unavailable without their corresponding dependencies.

For a suspected security vulnerability, see [SECURITY.md](SECURITY.md). For normal modeling problems use the repository's issue tracker.

## Language and feedback

The interface follows FreeCAD's language: Spanish for Spanish and English otherwise. Restart FreeCAD after changing it. Some technical messages remain in Spanish.

Keep original models and verify results before manufacturing or exporting. Surface recognition does not guarantee that each recognized region will become a native CAD face; mixed or faceted reconstructions are possible. Mesh repair is not universal. See [known limitations](docs/LIMITATIONS.md).

To report an issue, include FreeCAD and workbench versions, the tool, selection, parameters, reproducible steps, screenshots/Report View output and, if possible, a small shareable FCStd or STL file. Do not upload confidential designs.

## License

MIT — [LICENSE](LICENSE). See [LICENSE_FcSubDModelerWB](LICENSE_FcSubDModelerWB) and [Untessellator license notice](vendor/LICENSE_Untessellator) for retained third-party code/reference attribution. The optional inverse SubD candidate adapts Catmull–Clark subdivision and interpolation from [FcSubDModelerWB](https://github.com/sedatkrn/FcSubDModelerWB), Sedat Kuran (MIT). See [technical notes](docs/BREP_02915.md).

[Translation guide](docs/TRANSLATIONS.md) · [Build profiles](docs/BUILD_PROFILES.md)
