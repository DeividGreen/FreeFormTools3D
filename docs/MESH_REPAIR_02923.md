# BETA 0.29.23 — Mesh Inspector & Repair: overlapping shells

The existing panel and single-shell repairs are retained. The repair command now also considers an experimental Boolean union when a mesh contains several intersecting connected components. Inspection reports component facet counts and, if exact intersection pairs are available, whether the reported contacts are between components or within a component. Counts may be partial.

## Preconditions and limits

- 2–16 closed, consistently outward-oriented, individually manifold components; each must pass a complete independent triangle intersection audit. A component with internal geometric defects is deferred in this version. No deletion of components or automatic cavity filling.
- Sampled positive penetration must connect all components. Separated, merely touching, inward-oriented and nested components are deferred; the tool does not guess whether they are intended to be separate bodies or cavities.
- VTK is used for nearest-surface distances and ray-based point containment. It is required only for this new union route. Existing repairs still work without it. Optional Boolean backends are attempted in order: `manifold3d` if available, `Mesh.Mesh.unite()` in FreeCAD, then OpenSCAD executable if found on PATH or in the standard Windows Program Files location. No package is automatically installed or downloaded. OpenSCAD's external operation uses temporary local files, a 120-second subprocess timeout and binary STL output. FreeCAD's native call is synchronous; its duration depends on the installation.
- The union changes area and volume by removing internal interfaces. Do not compare it as if it were a numerical weld. Volume must remain between the largest individual volume and the sum of input volumes (small numeric margin). Source exterior coverage, removal of buried interfaces and result-to-input boundary deviation are checked by samples, not certified Hausdorff bounds. The sampling deviation cap is min(0.05 mm, 0.1% of the bounding diagonal), with a 1e-6 mm floor. The final float32 mesh must have positive volume, one closed oriented manifold shell and pass a complete exact global intersection audit. Each audit has existing limits of 4 million pairs and 90 seconds; incomplete audits reject the candidate.
- No partial repair is published. The original object remains unchanged, and the original panel's native storage/topology validation and change overlay remain in place.

## Testing

Synthetic overlapping boxes (including scale/rotation/translation) were tested through OpenSCAD and independent validation. Separated, nested, inward, nonmanifold and missing-exterior cases were rejected. A user-supplied four-component STL was also successfully united through OpenSCAD, yielding 22,308 triangles and a complete exact global audit. FreeCAD native and optional Manifold backends were not executed here. The other supplied two-component mesh has internal intersections in one component; it is correctly rejected by this initial union path. No FreeCAD GUI testing was possible in the development environment.

References for optional external tools (not bundled): https://github.com/elalish/manifold and https://openscad.org/. Existing workbench license is unchanged.
