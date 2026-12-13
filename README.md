<p align="center"><img src="Resources/icons/freeform_tools3d.svg" width="100" alt="FreeForm Tools 3D icon"></p>

# FreeForm Tools 3D

**Advanced direct CAD editing, freeform deformation and organic modeling for FreeCAD.**

Create · Edit · Deform · Transform

[Español](README_ES.md) · [Demonstrations](DEMOS.md) · [Quick start](docs/QUICK_START.md) · [Detailed Spanish guide](GUIA_RAPIDA.md) · [Known limitations](docs/LIMITATIONS.md) · [User manual](docs/USER_MANUAL.md)

## See it in action

**Freeform deformation cage (FFD)** — reshape a CAD sphere by moving, rotating and scaling cage nodes.

![Freeform deformation cage demonstration in FreeCAD](media/demos/01-ffd-cage.gif)

[Open MP4](media/demos/01-ffd-cage.mp4) · [Explore all six demonstrations](DEMOS.md)

## What is it?

FreeForm Tools 3D brings direct editing and freeform modeling to FreeCAD while working with CAD boundary representation (BRep), rather than converting objects to polygon meshes. It complements traditional parametric modeling, combining technical precision with organic shape exploration.

## Main features

| Tool family | Capabilities |
|---|---|
| Direct CAD editing | Move, rotate and scale vertices, edges and faces; optional planarity and proportional editing |
| Selection and snapping | Brush and rectangular selection; axis-aligned vertex snapping; optional fusion on compatible planar solids |
| FFD cage | Move, rotate and scale control nodes or entire layers; successive deformation stages |
| Solid modifiers | Total and local twist; protected regions; compatible circular sections and holes |
| Surface modeling | Subdivision, inset, extrusion, crease smoothing, reconstruction and unification |
| Surface utilities | Independent face copies, native 3D offset, CAD preparation |
| 3D curves and sweeps | Polylines, B-splines, interpolated curves, tangency controls, profiles and complex sweeps |

## Installation

1. Download or clone this repository. For a ZIP download, extract it and rename the extracted directory to `FreeFormTools3D`.
2. In FreeCAD's Python console, run `print(App.getUserAppDataDir())` to find your user data directory.
3. Close FreeCAD and place the directory in its `Mod` subdirectory. The path must end in `Mod/FreeFormTools3D/InitGui.py`.
4. Remove or move any older VertexTools3D installation outside `Mod` to avoid shortcut conflicts.
5. Restart FreeCAD and select **FreeForm Tools 3D**.

Requires FreeCAD with Part, Draft, Qt/PySide, Pivy and NumPy available in its Python environment. Tested by the developer on Windows with FreeCAD 26.3.0; other versions and platforms have not yet been verified. The workbench follows the FreeCAD interface language: Spanish for Spanish, English for other languages. Restart FreeCAD after changing language. Some technical diagnostics may still appear in Spanish.

## Beta status

Version **0.26.24** — first public beta candidate. Keep backups. Many CAD editing operations create independent copies; some linked curve operations edit their source. Not every BRep topology is supported. Invalid reconstructions are rejected rather than deliberately bypassing BOP checks. See [known limitations](docs/LIMITATIONS.md).

## Feedback and development

Report reproducible issues with FreeCAD version, workbench version, selection, parameters, Report View output and a shareable minimal FCStd/BRep if possible. Do not upload confidential designs. Future development aims at a shared general-purpose deformation engine; Bend is planned, not implemented.

## License

MIT — see [LICENSE](LICENSE).

Translation contributions: [translation guide](docs/TRANSLATIONS.md).
