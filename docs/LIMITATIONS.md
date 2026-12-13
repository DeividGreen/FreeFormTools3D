# Known limitations — 0.26.23

- Experimental BRep reconstruction; not a universal mesh-style modifier system. Validity depends on geometry, topology, tolerances and deformation magnitude.
- FFD can reject multi-loop faces, periodic seams, dense B-splines and unsupported trimmed faces. Strong deformation may cause self-intersections. Successive cages can increase complexity and runtime.
- Twist has several reconstruction paths, including a specialized two-disc/circular-column case. Repeated twist is not guaranteed. Bend is not included.
- Direct UV editing supports compatible rectangular and four-sided trimmed patches, and some single-pole patches. Advanced continuity and field modifiers are not supported on all of them.
- Fusion supports compatible flat polyhedra and disjoint connected coincident vertex pairs, not arbitrary topology welding.
- Offset recovery may repair certain InvalidCurveOnSurface errors, but not all invalid shapes. Other BOP errors are rejected.
- Earlier Vertex Tools 3D object metadata and scripted features are not guaranteed compatible following the full identifier rename.
- Spanish UI; English localization, broad platform/version testing and full GUI regression testing remain pending.
