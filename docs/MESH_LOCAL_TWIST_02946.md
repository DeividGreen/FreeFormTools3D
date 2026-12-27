# 0.29.46 — Localized twist for CAD and meshes

Base: 0.29.45. Existing J,T command dispatches one mesh to the localized
mesh panel, without changing the existing CAD solver. No new toolbar command.

- Transition / rotated end: the selected span interpolates smoothly from
  zero to the requested angle; beyond it the end is rotated rigidly.
- Local / both ends fixed: the smooth angle reaches its peak at mid-span
  and returns to zero at the end; the exterior field is identity.
- X/Y/Z in world coordinates, reverse axis, % and mm from axial origin,
  draggable start/end planes. Display-unit changes do not invalidate a
  calculated candidate. Same independent mesh creation/undo and cleanup
  as total twist.

Adaptive conforming refinement happens on undeformed source facets; actual
vertices are transformed afterward. Exact angular travel along an edge
guards against missing an interior maximum even when endpoint angles match.
Sample error additionally checks the nine axial levels within the active
span, to detect narrow bands that regular sample points may miss.
The original total-twist angular rule is unchanged. Existing sampled error
target (max(0.005 mm, 0.001 * bounding-box diagonal)), 300,000-triangle budget
and native closed-manifold, degeneration and self-intersection checks are
retained. A continuous rigid/identity exterior field does not imply an
exact triangulated boundary cut; exact section cuts and protected end
regions are future work (0.29.47). Sampled error is not a certified global
Hausdorff bound.

## Verification
68 automated unit/regression tests passed. Native FreeCAD Linux tests:
12-triangle prism, transition 90 degrees (4,740 triangles); local peak 90
(19,288); local peak 180 (62,668); narrow 45–55% band with peak 60 (56,824);
hollow tube reverse transition -45 (52,416); eccentric-hole axial transition
30 (13,146). A transverse local peak 45 on an eccentric-hole solid was
rejected by native self-intersection validation (61,650 triangles); a finer
approximation was not established as valid. This is a known limitation,
not proof that the underlying continuous deformation is impossible.
Qt/Coin panel checks with simulated view interactions: dispatch, %/mm,
both handles, reverse, axis, preview, cache, cancellation and commit.
Native total-twist regression also passed (prism, full and double turn,
tube, eccentric hole, placed mesh, preview, validation, cancel, commit,
identity). Interactive Windows/FreeCAD 26.3 testing remains pending.

Mesh-to-BRep reconstruction unchanged. User feedback on 0.29.45:
total twist on meshes is fast and works; subsequent BRep conversion can
remain too faceted. Defer that motor's review until the twist family
is complete.
