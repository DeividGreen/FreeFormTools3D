# User manual — FreeForm Tools 3D

**BETA 0.26.24** · [Home](../README.md) · [Español](USER_MANUAL_ES.md) · [Demonstrations](../DEMOS.md)

## Getting started

1. Install the add-on as described in the [README](../README.md). Restart FreeCAD and select FreeForm Tools 3D.
2. Open or create a document. Select the object or subelements required by the command. Use Ctrl for multiple selection where supported.
3. Open the command from the toolbar (arrows open dropdown groups), the FreeForm Tools 3D menu or its shortcut. `J, M` means press J, then M.
4. Adjust parameters and inspect the preview. Accept with OK or cancel. A preview does not guarantee a valid final reconstruction.

The interface follows FreeCAD's language: Spanish or English (the default for other languages). Restart after changing language. Some diagnostics may still be Spanish. Dimensions are normally in mm and angles in degrees. CAD edits generally create independent copies; linked curve operations may edit their source. Keep originals. Hover over controls to read panel tooltips.

## Command reference

The 39 commands follow the toolbar order, grouped by family. A dash means no dedicated shortcut is declared in this version. English command names come from the translation catalog; instructions summarize intended use rather than guarantee support for every geometry.

### Polylines

#### <img src="../Resources/icons/create.svg" width="26" alt=""> Draw 3D path

**Shortcut:** — · `FFT3D_CreateWire`

Open a document and the command. Add points on XY, XZ or YZ, or enter absolute/relative coordinates. Finish the open chain.

#### <img src="../Resources/icons/convert.svg" width="26" alt=""> Convert sketch to 3D path

**Shortcut:** — · `FFT3D_FromSketch`

Select a sketch containing an open chain of connected straight lines. Convert it to a Draft polyline; the source sketch is retained.

#### <img src="../Resources/icons/insert.svg" width="26" alt=""> Add vertices

**Shortcut:** — · `FFT3D_AddVertex`

Select an edge of an open Draft path to insert a node, or an endpoint to extend it. Set the position of the new point.

#### <img src="../Resources/icons/remove.svg" width="26" alt=""> Remove vertex

**Shortcut:** — · `FFT3D_RemoveVertex`

Select a path node and run the command. Its neighbours are joined directly; use Undo to restore the point.


### B-splines

#### <img src="../Resources/icons/spline.svg" width="26" alt=""> Draw 3D B-spline

**Shortcut:** — · `FFT3D_DrawSpline`

Draw XYZ poles of an open curve. Poles control its shape, but the curve need not pass through every pole.

#### <img src="../Resources/icons/spline_link.svg" width="26" alt=""> B-spline from polyline

**Shortcut:** — · `FFT3D_LinkSpline`

Select an open Draft polyline. Create a B-spline using its vertices as linked poles; changing the polyline changes the curve.

#### <img src="../Resources/icons/spline_poles.svg" width="26" alt=""> Show / hide curve controls

**Shortcut:** — · `FFT3D_TogglePoles`

Select a compatible curve or its control polyline. Toggle the visibility of poles or interpolation points for editing.


### Interpolated curves and tangency

#### <img src="../Resources/icons/interp_draw.svg" width="26" alt=""> Draw 3D interpolated curve

**Shortcut:** — · `FFT3D_DrawInterpolated`

Draw interpolation points in space. Unlike control poles, the interpolated curve passes through these points.

#### <img src="../Resources/icons/interp_link.svg" width="26" alt=""> Interpolated curve from polyline

**Shortcut:** — · `FFT3D_LinkInterpolated`

Select an open Draft polyline and create an interpolated curve linked to its vertices.

#### <img src="../Resources/icons/interp_tangent.svg" width="26" alt=""> 3D tangent control

**Shortcut:** — · `FFT3D_Tangents`

Select a compatible pole-based or interpolated B-spline. Adjust the start and end tangents using the panel controls.

#### <img src="../Resources/icons/tangent_gizmo.svg" width="26" alt=""> Graphical tangent handles

**Shortcut:** `J, C` · `FFT3D_TangentGizmo`

Select a B-spline and enable its handles. Adjust the tangent graphically at compatible endpoints.


### Move, rotate and scale

#### <img src="../Resources/icons/vertex.svg" width="26" alt=""> Move 3D vertices

**Shortcut:** `J, G` · `FFT3D_MoveVertex`

Select compatible nodes or subelements. Drag XYZ arrows or enter coordinates/displacements. For CAD objects this may open the general editor.

#### <img src="../Resources/icons/rotate.svg" width="26" alt=""> Rotate 3D vertices

**Shortcut:** `J, R` · `FFT3D_RotateVertex`

Select elements and rotate with XYZ rings or numeric angles around the initial selection centre. Check the preview.

#### <img src="../Resources/icons/scale.svg" width="26" alt=""> Scale 3D vertices

**Shortcut:** `J, S` · `FFT3D_ScaleVertex`

Select elements and use XYZ handles or numeric factors relative to the initial selection centre. Avoid collapsing geometry.


### Alignment and length

#### <img src="../Resources/icons/align_horizontal.svg" width="26" alt=""> Align horizontal

**Shortcut:** — · `FFT3D_AlignHorizontal`

Select two path vertices and use a suitable orthographic view. Align horizontally in that view while retaining depth.

#### <img src="../Resources/icons/align_vertical.svg" width="26" alt=""> Align vertical

**Shortcut:** — · `FFT3D_AlignVertical`

Select two vertices and an orthographic view. Align vertically on screen while retaining depth.

#### <img src="../Resources/icons/length.svg" width="26" alt=""> Change 3D edge length

**Shortcut:** `J, A` · `FFT3D_EdgeLength`

Select a straight path segment. Set its desired length without changing its spatial direction.


### Path fillets

#### <img src="../Resources/icons/fillet.svg" width="26" alt=""> Fillet / edit 3D vertex

**Shortcut:** `J, F` · `FFT3D_Fillet`

Select an interior node of a compatible path or an existing arc. Adjust the fillet radius and ensure it fits the adjoining segments.

#### <img src="../Resources/icons/fillet_control.svg" width="26" alt=""> Toggle fillet controls

**Shortcut:** — · `FFT3D_FilletControl`

Select a rounded path or its control polyline. Toggle the views to access the control geometry.


### Profiles and sweeps

#### <img src="../Resources/icons/profile.svg" width="26" alt=""> Profile normal to 3D path

**Shortcut:** — · `FFT3D_PathProfile`

Select a path, optionally with a closed sketch. Create a normal section and set its position and orientation; select an existing section to edit it.

#### <img src="../Resources/icons/sweep.svg" width="26" alt=""> 3D sweep wizard

**Shortcut:** — · `FFT3D_ComplexSweep`

Select a path or its linked profiles. Configure sections, orientation and twist as appropriate. Check the sweep and caps; sections and holes must be compatible.


### CAD editing and selection

#### <img src="../Resources/icons/solidvertex.svg" width="26" alt=""> Edit CAD vertices, edges and faces

**Shortcut:** `J, M` · `FFT3D_SolidVertex`

Ctrl-select one or more subelements. Choose Move, Rotate or Scale. Adjust XYZ controls; use planarity or proportional editing only when available. Accept after checking the shape.

#### <img src="../Resources/icons/paint_select.svg" width="26" alt=""> 3D drag selection

**Shortcut:** `J, B` · `FFT3D_PaintSelect`

Choose vertices, edges or faces and brush or box selection. Adjust visibility and selection; accept to retain the selected elements for another tool.

#### <img src="../Resources/icons/cage.svg" width="26" alt=""> Freeform deformation cage (FFD)

**Shortcut:** `J, K` · `FFT3D_DeformationCage`

Select a compatible solid, set 2–4 nodes per axis and select nodes or layers. Move, rotate or scale the selection. Check and accept the result; a new cage can start from the resulting solid.


### Twists and protected regions

#### <img src="../Resources/icons/solidtwist.svg" width="26" alt=""> Smooth 3D solid twist

**Shortcut:** `J, P` · `FFT3D_SolidTwist`

Select a compatible end face. Set the twist angle and check the result. Straight prisms and some other configurations are supported, not arbitrary BReps.

#### <img src="../Resources/icons/solidlocaltwist.svg" width="26" alt=""> Localized smooth twist

**Shortcut:** `J, T` · `FFT3D_LocalTwist`

Select a compatible face and set the region's extent and rotation. Compatible UV grids may offer radial scale; the area outside the extent is retained according to the available engine.

#### <img src="../Resources/icons/region.svg" width="26" alt=""> Axial sections and twist with protected ends

**Shortcut:** `J, U` · `FFT3D_ProtectedRegion`

Define two axial cuts on compatible geometry. Adjust the rotation of a rigid end to retain details outside the transition region.


### Subdivision and surface modeling

#### <img src="../Resources/icons/subdivide.svg" width="26" alt=""> Subdivide 3D solid faces and edges

**Shortcut:** `J, L` · `FFT3D_SubdivideSolid`

Select compatible faces or edges. Configure ring cuts or subdivision, including additional segments when available. Other surfaces open the U/V mode.

#### <img src="../Resources/icons/subdivideuv.svg" width="26" alt=""> CAD U/V subdivision (exact or smooth)

**Shortcut:** `J, V` · `FFT3D_SubdivideUV`

Select compatible faces or a solid. Set U and V divisions; smoothing is optional and experimental. Select edges to protect when appropriate. Monitor density and validity.

#### <img src="../Resources/icons/inset.svg" width="26" alt=""> Inset — insert inner face

**Shortcut:** `J, I` · `FFT3D_Inset`

Select a face. On compatible planar contours use margin in mm or scale; on rectangular curved patches use U/V scale. Create an interior region without altering the initial shape.

#### <img src="../Resources/icons/solidextrude.svg" width="26" alt=""> Extrude 3D solid face

**Shortcut:** `J, E` · `FFT3D_SolidExtrude`

Select a compatible face and set distance. On rectangular curved faces choose conventional or smooth extrusion; negative distance acts inward. Check transitions.

#### <img src="../Resources/icons/crease.svg" width="26" alt=""> Smooth CAD solid creases

**Shortcut:** `J, Q` · `FFT3D_CreaseSmooth`

Select edges or faces. Set a constant or varying radius between ends. The kernel may extend the fillet along tangent chains and modify neighbouring faces.

#### <img src="../Resources/icons/reconstruct.svg" width="26" alt=""> Unify / reconstruct CAD faces

**Shortcut:** `J, W` · `FFT3D_ReconstructFaces`

Select adjacent faces for unification/reconstruction, or compatible B-spline faces for simplification. Choose exact, B-spline or organic method as appropriate and review tolerances and creases.


### Sections and holes

#### <img src="../Resources/icons/tube.svg" width="26" alt=""> Edit circular tube sections

**Shortcut:** `J, H` · `FFT3D_CircularSections`

Select a compatible circular tube section. Move, tilt or scale sections; insert or extend ends when the geometry permits.

#### <img src="../Resources/icons/hole.svg" width="26" alt=""> Edit cylindrical through hole

**Shortcut:** `J, D` · `FFT3D_HoleEdit`

Select the wall of a through cylindrical hole or a complete circular edge. Change its position or diameter; check the remaining wall thickness.


### CAD geometry utilities

#### <img src="../Resources/icons/copyface.svg" width="26" alt=""> Copy faces as independent surfaces

**Shortcut:** — · `FFT3D_CopyFaces`

Select faces and run the command. Independent CAD copies without thickness are created. Hide the source solid if it obstructs selection of the new surfaces.

#### <img src="../Resources/icons/offset3d.svg" width="26" alt=""> 3D offset (Part)

**Shortcut:** — · `FFT3D_Offset3D`

Select a compatible surface or solid. Run Part's native offset and configure distance and fill as appropriate. Check validity before editing the result.

#### <img src="../Resources/icons/standalone.svg" width="26" alt=""> Independent CAD copy (global coordinates)

**Shortcut:** — · `FFT3D_StandaloneCopy`

Select an individual solid or surface. Create a copy outside its container while preserving its global position; the original is unchanged.

#### <img src="../Resources/icons/prepare.svg" width="26" alt=""> Prepare CAD geometry (C0 continuity)

**Shortcut:** `J, N` · `FFT3D_PrepareCAD`

Select the geometry to analyse. Check BOP and split compatible C0 discontinuities on a copy. It does not smooth, convert to mesh or guarantee repair of arbitrary BReps.

## Illustrated workflows

### Direct editing and planarity
With J, M, select the transformation mode. Planarity protects compatible faces only. UV planarity supports translation without proportional editing or axis constraints. On curved shapes, a control may protect only eligible initially planar faces. Reconstruction must retain the protected geometry and pass BOP.

### Snapping and vertex merging
In Move mode, enable vertex snapping. Choose the moving node, axis and reference; drag an arrow or explicitly align the coordinate. The other two coordinates remain unchanged. For merging, enable the option before aligning: only disjoint pairs of coincident XYZ nodes connected by an original edge are merged, on compatible flat polyhedra. The snap reference need not be the pair that merges. Disable proportional editing and axis constraints. If validation rejects the operation, reduce the displacement or cancel.

### FFD cage
Select a compatible solid, create a cage with 2–4 nodes per axis and select nodes, groups or layers. Use move, rotate and scale modes; inspect the preview before accepting. Successive cages can increase complexity and runtime. Reconstruction is not guaranteed for heavily trimmed faces, periodic seams or dense surfaces.

### Organic modeling
On rectangular UV patches without poles or holes, curved inset creates an interior region and eight border regions on the original surface; scaling is parametric, not a constant margin in mm. Smooth extrusion creates a relief or depression with a transition and fixed boundary; conventional extrusion translates the face along its central normal and creates walls. Use J, V for subdivision, J, I for inset and J, E for extrusion. Support for direct editing of a compatible pole does not imply inset or extrusion support on poles.

### Twists and reconstruction
J, P applies total twist; J, T applies localized twist. Two coaxial discs joined by solid cylindrical columns use a specialized route; select an outer circular disc face. A second twist is not guaranteed. For reconstruction (J, W), exact unification requires compatible supports; B-spline or organic fitting is experimental. Compatible grids may contain up to 36 faces; mathematical simplification supports up to 12 rectangular UV B-spline faces. Review tolerances, crease protection and deviations.

### Surfaces and offsets
Copy a face, optionally apply the native offset, then select a subelement of the result with J, M. An actually open shell stays open; a compatible closed shell may be converted internally to a solid. Recovery of `BOPAlgo_InvalidCurveOnSurface` is attempted only when it is the exclusive diagnostic, with subsequent validation. Some single-pole patches are supported for direct editing without advanced continuity or field modifiers. Repair of every offset is not guaranteed.

## Troubleshooting

If a command is unavailable, check the selection type, that no other edit session is active, and that a document is open. If BOP rejects the input, try Prepare CAD (J, N) where appropriate; if it rejects the result, reduce the extent, intensity or deformation. Do not disable validation to force an invalid shape. See [known limitations](LIMITATIONS.md) and the [detailed Spanish technical guide](../GUIA_RAPIDA.md). Report issues with versions, selection, steps, parameters, Report View output and a shareable FCStd or BRep.

## Demonstration stills

Real FreeCAD frames extracted from the 0.26.24 demonstration videos.

**FFD cage on a sphere: layer selection and lattice.**

![FFD cage on a sphere: layer selection and lattice.](images/01-ffd-cage.jpg)

[Watch demonstration](../media/demos/01-ffd-cage.gif)

**Direct editing: selected face and manipulator.**

![Direct editing: selected face and manipulator.](images/02-direct-cad-editing.jpg)

[Watch demonstration](../media/demos/02-direct-cad-editing.gif)

**Stepped solid: editing and snapping controls.**

![Stepped solid: editing and snapping controls.](images/03-snapping-and-merge.jpg)

[Watch demonstration](../media/demos/03-snapping-and-merge.gif)

**Subdivided sphere during the modeling operation.**

![Subdivided sphere during the modeling operation.](images/04-organic-modeling.jpg)

[Watch demonstration](../media/demos/04-organic-modeling.gif)

**Prism after twisting.**

![Prism after twisting.](images/05-solid-twist.jpg)

[Watch demonstration](../media/demos/05-solid-twist.gif)

**Offset of a curved face during editing.**

![Offset of a curved face during editing.](images/06-surface-offset-editing.jpg)

[Watch demonstration](../media/demos/06-surface-offset-editing.gif)
