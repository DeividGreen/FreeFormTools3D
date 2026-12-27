# Known limitations — 0.29.82

## Mesh reconstruction and repair

- Surface recognition is approximate and depends on tessellation density, sampling, shape and tolerance. A nearly complete recognition does not guarantee complete analytic retention in the result. Inspect both recognition and actual CAD faces.
- Automatic reconstruction attempts several native CAD routes, including analytic, hybrid and freeform candidates. It may fall back to a solid containing planar facets. Fit measurements are sampled, not certified industrial dimensional accuracy. Some meshes cannot yield a valid solid.
- Repair operates on a copy. Supported defects include certain duplicate/degenerate facets, orientation issues, open boundaries and compatible intersecting closed shells. Complex open/overlapping assemblies, embedded logos made of separate solids and incomplete surfaces may remain unresolved. Do not interpret repair as proof that missing original geometry has been recovered.
- Optional repair backends depend on the platform and installed components; OpenSCAD may be offered on supported Windows systems with consent. No external Python installation is required for mesh reconstruction.
- Dense meshes and complex topologies may need substantial time and memory. Cancellation cannot always interrupt an indivisible native kernel operation.

## CAD and mesh modeling

- Tools have geometry-specific prerequisites; strong deformations, self-intersections, very dense surfaces, unusual trimmed patches, seams or poles can cause failure. Successive deformations may increase geometry complexity and calculation time.
- Bend, twist and FFD support compatible solids/meshes and protected regions. Fixed and rigid groups constrain the available motion; not every configuration is feasible.
- Some native CAD warnings are classified and reported even when an otherwise geometrically and structurally validated result is available. Warnings are not equivalent to a fully clean BOP check. Independently validate downstream edits and exported files.
- Direct CAD editing, subdivision, inset and extrusion cannot guarantee all trimmed surfaces or every operation sequence. Planarity and vertex fusion apply only in their supported modes.
- Cut is designed for compatible CAD solids, not direct mesh cuts. Mesh-edit topology operations and adaptive refinement have their own applicability limits.
- A shaded preview is not proof of geometric or topological validity. Keep a backup and inspect the created result before manufacturing.
- Earlier Vertex Tools 3D persistent object metadata is not guaranteed compatible. Use a single installed edition and keep originals.

## Platform and interface

The main UI is localized in Spanish and English. Some native messages and technical labels remain in Spanish. Developer testing uses Windows with FreeCAD 26.3; selected tests use FreeCAD 1.0/Linux. Full compatibility with every version, OS, navigation configuration and keyboard customization has not been established. The task-local keyboard shortcuts introduced in 0.29.82 have been checked with native Qt events on Linux; physical keyboard use in FreeCAD 26.3/Windows remains to be confirmed.

Historical algorithm notes and test evidence are in [the changelog](../CHANGELOG.md) and technical documents under `docs`. Older version-specific restrictions and UI instructions in those notes do not necessarily describe the current public panel.
