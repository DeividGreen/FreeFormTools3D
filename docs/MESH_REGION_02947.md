# 0.29.47 — Axial mesh sections and protected-end twist

Base: verified 0.29.46 ZIP. Prior tester feedback: total and local mesh
twist work well; strong twists may present self-intersections. Defer
systematic intersection recovery and mesh-to-BRep reconstruction improvements.

The existing J,U command now dispatches a selected Mesh object through a
dedicated panel. All existing CAD routes and solver remain unchanged.
There are no new icons. Controls retain global XYZ, two interior cut
planes with draggable handles, percent/mm measured from the lower
coordinate, and optional rotation of the lower instead of the upper end.
The default axis follows the longest extent; the default cuts are 30/70%.
The angle range matches CAD (-180 to +180 degrees).

At angle zero the operation still produces an independent mesh with
triangulation cuts; original surface and oriented volume are preserved
up to floating point precision. Actual section edges are displayed in
blue and orange during the provisional shaded preview. No caps, separate
objects or arbitrary remeshing are inserted.

The core computes one shared intersection vertex per crossing edge
and subdivides its incident triangles consistently. It reuses existing
vertices on the plane (roundoff-scale classification without moving
them). Both planes are applied before deformation, so no triangle
straddles a section boundary. The original triangulated surface is
preserved by cuts, including holes; unchanged/fixed and rotated/rigid
end regions retain their geometry, even if conformity adds triangles
along the boundary. Central-region approximation uses the existing C2
local transition field and adaptive sampling. A native single-precision
mesh necessarily incurs coordinate rounding. No exact CAD cylinder or
other analytic surface is reconstructed.

The prior 300,000-facet budget, automatic sampled tolerance, source/result
topology and native self-intersection validation remain. An unresolved
native warning is rejected. No automatic refinement retry or relaxation
was introduced. The mesh remains independent, with undo; source preserved.
The shared split-edge helper accepts optional exact split coordinates;
its midpoint default is unchanged. The shared mesh panel adds operation
and deformation hooks to allow cut-only zero angle, with previous routes
unchanged for ordinary twist.

## Verification
85 unit/regression tests passed: split-plane including existing vertices,
zero-angle original area/volume, unchanged topology, rigid protected
regions in both directions, no cross-boundary triangles, narrow span,
invalid bounds/budget, and earlier tools.

Native FreeCAD Linux:
- 12-facet prism cut only: 52 facets, exactly same calculated volume;
  90 degrees: 6,440; 180 degrees: 19,524 (20–80%).
- 60 degrees in 45–55% band: 5,100 facets.
- Hollow tube, cuts only: 336 to 1,176; reversed -30 degrees: 54,096,
  validated. -45 degrees: 86,016; native intersection warning and
  inconclusive bounded exact audit, so rejected. This does not establish
  that the mathematical deformation is impossible.
- Eccentric-hole piece, cuts only: 184 to 644; axial 30 degrees:
  20,588, validated.
- Qt/Coin panel with simulated view interactions: mesh dispatch, both
  handles, %/mm, reverse without moving planes, axis, zero angle preview,
  validated result cache, cancellation and cut-only commit.
- Native regressions: total mesh twist, local mesh twist and CAD protected
  region (legacy box with cache, multi-section cut-only).
- Windows FreeCAD interactive tests remain for the user.

The mesh reconstruction engine is not changed in this beta.
