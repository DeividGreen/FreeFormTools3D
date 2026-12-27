# BETA 0.29.43 — Moving fillet radius arrows

User feedback on 0.29.42 (22 December 2026): the rounded-edge preview and
whole-polyhedron optimization worked well, but the arrow did not track the
preview as the radius grew. The submitted video shows the native Part Design
arrows extending along the adjacent faces. Our old arrow pointed toward the
outward normal bisector, with its visible length capped at twice its
screen-size increment, independently of the radius in the panel.

## Change
- Reuse the local tangent directions and unit-radius offsets from our
  existing immediate guide (`freeform_tools_crease_guide.py`). There is no
  copied Part Design source in this change.
- Constant mode exposes two blue arrows on the reference edge, both editing
  the same radius. Their length grows with the requested tangent offset
  without an artificial cap. A short screen-sized extension keeps the arrow
  head accessible even near zero. The head size stays independent of radius.
- Variable mode keeps two separately colored handles, one per endpoint.
  Select the most visible of the local tangent directions for each end.
- Convert the projected displacement to actual radius with the local
  cotangent scale; this matters for non-right dihedral angles.
- If the local guide has no usable frame, keep the former general-purpose
  direction (without its cap). The rails and arrows represent local
  estimates on curved supports, not an exact general analytic intersection.
- Same reference-edge rule for multiple selections and whole solids.
  An invalid requested radius may still extend an arrow outside the piece;
  the red failure guide and the numeric radius continue to report the trial.
  No automatic radius reduction or relaxation of the solid checks.

## Scope and tests
Only manipulator drawing and input calibration, related short guidance,
release metadata and tests changed. The 0.29.42 preview, maximum searches,
combined per-face/per-edge optimizer, native fillet API and strict final BOP
checks are unchanged.

- Native FreeCAD/Qt/Coin test with simulated camera and mouse:
  `tests/native_crease_02943.py`. Includes both moving constant arrows
  beyond the old cap, independent end arrows, non-right-angle prism
  calibration, source immutability, cleanup and the previous 0.29.42
  maximum-search and optimizer regressions.
- 16 OCP regressions in `tests/test_crease.py`.
- Actual interactive rendering in the user's Windows FreeCAD remains
  to be verified; the view double does not reproduce the GPU or real camera.
