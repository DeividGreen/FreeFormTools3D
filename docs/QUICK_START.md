# Quick start — 0.29.82

[Installation](../README.md#installation) · [Spanish tool guide](../GUIA_RAPIDA.md) · [Known limitations](LIMITATIONS.md)

Activate FreeForm Tools 3D. Toolbar arrows expose grouped commands; the workbench menu lists individual tools. Hover over controls for help. Shortcuts written J, M mean press J, release, then M.

## CAD modeling

1. **Direct CAD edit (J, M).** Select vertices, edges or faces of a compatible solid, then drag the XYZ arrows, rotation rings or scale handles. Enter values if needed. Proportional editing, compatible planarity, snapping and constraints may be available. Validate with OK.
2. **CAD drag selection (J, B).** Select one solid, choose vertices/edges/faces and brush or rectangle. Set add/remove/replace and visibility options. OK leaves the native selection for another tool.
3. With the viewport focused, use Shift+G/R/S to switch the direct CAD editor's Move/Rotate/Scale tabs, keeping the current transform. In the CAD selector, Shift+V/E/F changes vertex/edge/face mode, clearing the previous selection as the combo box does.
4. **FFD cage (J, K).** Select compatible CAD or a closed mesh, choose 2–4 nodes per axis and move, rotate or scale nodes or groups. Where supported, protect fixed elements or define rigid mobile groups.
5. **Twist (J, P / J, T), protected axial regions (J, U) and Bend (J, O).** Select the solid or mesh, set the axis and angle, then adjust the region or protected ends when offered.
6. **Subdivision (J, L / J, V), Inset (J, I), extrusion (J, E), edge smoothing (J, Q), face unification (J, W).** Select relevant CAD faces or edges, use the task controls and validate. Inset creates an inner face that can be extruded or depressed afterward.
7. **Interactive cut (J, X).** Select a CAD solid and orient the view; draw a rectangle, circle or polygon and choose remove interior, keep interior or separate. Confirm after checking the preview.
8. The toolbar also includes independent face copies, native Part offset, standalone copies and CAD preparation (J, N).

## Curves and sweeps

Draw a 3D polyline with coordinates or a construction plane; add/remove nodes, align, set segment length (J, A) or round a corner (J, F). Draw or link B-splines (control poles) and interpolated curves (through points). Tangency controls include interactive handles (J, C). Create a perpendicular profile along a compatible path, then use the sweep assistant for constant or multiple sections, with optional auxiliary guide and channel correspondence.

## Direct mesh editing

Select a closed mesh and open **Edit mesh elements**. Choose vertex, edge or triangle-face selection and click, rectangle, brush or contour/ring mode. Switch to Transform for translation/rotation/scale and proportional influence; use the smoothing tab for local smoothing. Contour/section and adaptive refinement options are available for compatible operations. Ctrl+Z undoes changes within the session. Preserve the source and verify the accepted result.

## Mesh to BRep (J, Y)

1. Select the mesh and open **Reconstruct mesh to BRep**. Start with automatic tolerance; enable custom tolerance only if needed.
2. Click **Analyze surfaces**. The colored input indicates recognized surface classes; red denotes unidentified triangles. The table shows recognized regions and area.
3. Click **Reconstruct solid**. Compare the recognized regions with the actual CAD face counts. Open reconstruction details if needed.
4. Click **Create solid** after successful validation. The result is a separate BRep object; the source mesh is retained.

Recognized analytic regions may remain faceted in the output. The result depends on mesh quality, topology and sampling; do not assume CAD accuracy from a colored recognition preview alone.

## Mesh inspection and repair

Open **Inspect and repair mesh** from the reconstruction panel. Analyze the mesh, toggle defect categories and focus visible defects. Use **Repair a copy** and review the repaired regions when available. Analyze the repaired mesh before attempting CAD reconstruction. On supported Windows systems an optional portable OpenSCAD installation may be offered with consent. A successful installation confirms its location once, without a permanent path in the panel.

Some complex or incomplete meshes cannot be repaired automatically. Keep originals, save regularly and validate the final geometry for your intended use.
