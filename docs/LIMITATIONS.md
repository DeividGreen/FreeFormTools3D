# Known limitations — 0.26.24

- Experimental BRep reconstruction; not a universal mesh-style modifier system. Validity depends on geometry, topology, tolerances and deformation magnitude.
- FFD can reject multi-loop faces, periodic seams, dense B-splines and unsupported trimmed faces. Strong deformation may cause self-intersections. Successive cages can increase complexity and runtime.
- Twist has several reconstruction paths, including a specialized two-disc/circular-column case. Repeated twist is not guaranteed. Bend is not included.
- Direct UV editing supports compatible rectangular and four-sided trimmed patches, and some single-pole patches. Advanced continuity and field modifiers are not supported on all of them.
- Fusion supports compatible flat polyhedra and disjoint connected coincident vertex pairs, not arbitrary topology welding.
- Offset recovery may repair certain InvalidCurveOnSurface errors, but not all invalid shapes. Other BOP errors are rejected.
- Earlier Vertex Tools 3D object metadata and scripted features are not guaranteed compatible following the full identifier rename.
- Spanish and English UI; the developer has confirmed English display in FreeCAD. Broad platform/version testing and full bilingual GUI regression testing remain pending.
- English localization covers the main command and task-panel interface. Some specialist diagnostic strings, persistent object labels and console messages remain in Spanish. Restart FreeCAD when changing languages.
