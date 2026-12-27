## 0.29.82 — Keyboard mode switching in task panels

- Shift+G/R/S switches the existing Move/Rotate/Scale tabs while the 3D viewport has keyboard focus.
- Shift+V/E/F switches the existing vertex/edge/face modes in the CAD brush/frame selector. Changing type retains the previous manual-control semantics (clears the previous-type selection).
- Scope keys to the owning session/view, idle pointer and enabled controls; exclude modal windows, popups, numeric fields and active picking. No mouse or acceptance behavior changes.
- See docs/PANEL_KEYS_02982.md.

## 0.29.81 — Native navigation during direct mesh editing

- Direct mesh editing no longer consumes the native mouse press/release stream. Arm selection only after the native viewer forwards a left press to Coin; commit clicks on release.
- Give middle/right-button navigation priority over pending click, frame and brush gestures, including a left-first chord. Leave the navigation cube and all navigation preferences with FreeCAD. Observe missing releases without consuming host events.
- Preserve actual mesh selection, transform handles, section handle, smoothing, Ctrl+Z and existing geometry engines. Other tools and profiles unchanged.
- See docs/MESH_NAVIGATION_02981.md for tests and platform limits.

## 0.29.80 — Recovery for chained direct CAD edits

- Preserve the original organic direct-edit route; only after exhausted fitting/sewing attempts, reuse the existing Bend recovery strategies on the same input solid and displacement field.
- Bounded rectangular UV, native NURBS conversion, local multipatch fitting and alternative verified sewing are available for vertex/edge/face edits, including explicitly restricted edits.
- Preserve the existing sampled fidelity, topology, BOP, nodal identity and fixed-geometry checks. Do not silently substitute a mesh, undo the cage, or change the requested displacement.
- No changes to cage deformation, mesh repair, mesh-to-BRep reconstruction, normal direct-edit routing or packaging profiles. No new dependencies.
- See docs/EDIT_RECOVERY_02980.md for test evidence and limits.

## 0.29.79 — Development/public packaging profiles

- One codebase; developer archives retain all four diagnostic exports, public archives only expose normal modeling/validation controls.
- Portable OpenSCAD location is confirmed once after installation; no persistent path or folder button in the repair panel. Existing installation and consent behavior preserved.
- No changes to geometry algorithms, tolerances, reconstruction selection, or repair backends.
- See docs/BUILD_PROFILES.md to create development or public ZIPs.

## 0.29.78 — Spatial rims and progressive preparation for shell union
- Minimum-area spatial disk triangulation, preserving original boundary vertices and facets; planar and native closure paths unchanged and preferred.
- Compose existing local repairs per component before the existing validated union; never publish an incomplete assembly or silently discard a component.
- Keep optional existing backends, no new dependencies or BRep changes.
- See docs/MESH_REPAIR_02978.md for evidence and outstanding cases.

## 0.29.77 — Progressive native mesh repair (based on 0.29.75)

- Retain the native BRep builder unchanged; no Untessellator WASM/Node or mesh2cad runtime.
- Accumulate conservative numerical hygiene, orientation, removal of an unambiguous dangling facet, boundary welding, T-junction stitching and planar/native closure on a working copy.
- Validate purely added hole patches against the original rim and the retained faces, rather than against absent material. Keep exact local and final native checks. Preserve legacy advanced repair paths as fallback.
- Separate inspection from the FFD subdivision budget, fix duplicate face multiset accounting and align numerical degeneracy checks. Add cooperative progress/cancellation between stages.
- Adapt boundary stitching from MIT Untessellator source; see vendor/LICENSE_Untessellator and docs/MESH_REPAIR_02977.md.
- Verified synthetic test results and outstanding limitations are documented in that note.

## 0.29.75 — Native-only reconstruction

- Remove the external runtime, worker, installer, bundled mesh2cad code and panel notification.
- Preserve the native 0.29.74 path and analytic retention checks without external candidate selection.
- Retain the MIT joint-projection adaptation from Untessellator as inactive reference code; not a full native implementation.
- No changes to geometric reconstruction, recognition, or repair algorithms in this release.

## 0.29.74 — Shared topology and analytic retention

- Integrate the MIT mesh2cad regional BRep builder and a NumPy adaptation of Untessellator joint projection.
- One canonical recognized partition and common measured retention before automatic acceptance. Preserve earlier smooth reconstruction and fallback as validated compatibility routes.
- Hundredth-mm geometric setting and topology acceptance budget; no artificial lowering of stored native tolerances.
- Isolated external Python runtime; documented setup, attribution, independent test cases and limitations in docs/BREP_02974.md.

## 0.29.73 — Regional native support recovery and local mesh repair

- Refine a validated hybrid solid using bounded local native material bands; preserve earlier valid candidates when topology, BOP, deviation or region correspondence checks fail.
- Evaluate the same recognized support inventory before/after regional refinement. Keep already matched regions and require positive sampled coverage gain.
- Repair confirmed local folded/sliver edges with manifold link condition, cumulative fidelity and exhaustive global audit; never publish partial repairs.
- Leave newly created reconstructed solids visible but unselected; no navigation preference changes.
- See docs/BREP_02973.md for verified results and scope.

## 0.29.72 — Native analytic guide recovery

- Carry forward enlarged recognition for a bounded hybrid recovery route instead of discarding it when the partition cannot close.
- Recover globally supported native planes, cylinders, cones, spheres and tori by trimming a disposable guide; retain residual facets locally.
- Validate one closed solid, Euler topology, BOP, volume and sampled two-way deviation with tessellation reserve. Original tolerance and existing CAD engines unchanged.
- Report actual matching source regions and sampled retained area separately from CAD face counts. See docs/BREP_02972.md for verified results and limitations.

## 0.29.71 — Reconstruction panel integration correction

- Fix missing legacy recognition reason keys in refined/extended partitions.
- Isolate optional report formatting failures from geometry validation and document creation, logging presentation failures without accepting an invalid shape.
- Default to the partition with smallest unassigned area; retain initial, meridian, extended and original views.
- Display the actual accepted refined freeform partition after reconstruction; preserve the fast initial preview.
- End-to-end panel tests cover calculation, comparison, document creation and deliberate report failure. No geometry engine or tolerance changes.
- See docs/BREP_02971.md.

## 0.29.70 — Expanded recognition and periodic freeform refinement

- Preserve the initial recognizer and its existing fit limits. Search independent local extrusion axes from adjacent unassigned triangle normals and validate with existing profile support fits.
- Additional preview/diagnostic partition only when coverage improves without changing existing surface types.
- Retry rejected two-boundary freeform patches using bounded angular and longitudinal refinement, preserving original rims and the existing CAD validation.
- No relaxation of tolerances, volume, BOP, or bidirectional error checks. Existing independent fallback routes retained.
- See docs/BREP_02970.md for tests and limitations.

## 0.29.69 — Mesh recognition preview and native surface inventory

- Optional analysis on the original mesh with the same initial settings as automatic reconstruction, stable type colors and area percentages.
- Separate view of the existing meridian recognition when applicable, bounded and never substituted for the initial partition.
- After analysis, compare detected regions with actual native CAD face counts before creating the validated solid. Direct reconstruction still commits in one action.
- Diagnostic ZIP records recognition labels, settings, per-region residuals, available rejected fits and actual output types. No geometric motor or acceptance threshold changed.
- Documented tolerance audit and regression tests in docs/BREP_02969.md.

## 0.29.68 — Interactive CAD through-cut
- New Cut command (J, X): draw a rectangle, circular contour or click-defined polygon on the orthographic viewport.
- Native Boolean remove inside, keep inside or separate; preserve each valid disconnected solid as an independent result. Original remains unchanged and is hidden only on accept.
- Contour preview, explicit calculation/validation; common CAD recovery and BOP policy. No changes to existing geometry engines.
- See docs/CUT_02968.md.

## 0.29.67 — Adaptive Inset on polar UV domains
- Read native pcurves even when their corresponding 3D edge collapses at a pole. Keep the true UV boundary; distinguish singular sides from periodic seams.
- Use the existing adaptive margin on compatible polar patches. Preserve the previous scale and approximate UV modes, extrusion, deformation, CAD recovery and BOP policy.
- Tests: ellipsoid subdivisions, cone tip, spherical patch, successive inset and positive/negative extrusion, panel routing and regular regression cases.
- See docs/INSET_POLES_02967.md.

## 0.29.66 — Shared CAD input recovery
- Extend the validated periodic seam recovery to CAD bend, twist, editing, subdivision, explicit preparation and selected-face/edge modeling panels.
- Preserve the original source and existing deformation laws, fitting, tolerances and BOP classification. No preparation of healthy sources.
- Map original selected entities geometrically; do not silently select arbitrary fragments of a split face. Exact UV subdivision retains the requested original domain and counts.
- See docs/CAD_INPUT_RECOVERY_02966.md for verification and scope.

## 0.29.65 — CAD cage input seam recovery
- Recover full periodic rectangular CAD faces if the otherwise valid closed solid is rejected by BOP with a self-intersection diagnostic compatible with a seam issue. Try exact support partitions, starting with two patches per periodic direction.
- Recheck the candidate using the unchanged BOP policy, closed-solid validation, topology and sampled two-way coverage. No self-intersection exemptions or forced tolerances.
- Keep original BaseBRep and selection identifiers for cage protections and recomputation. Healthy inputs and all other tools follow their established paths.
- See docs/FFD_INPUT_RECOVERY_02965.md.

## 0.29.64 — Task-panel presentation audit
- Remove obsolete beta titles and experimental markers from task-panel controls; keep release metadata, numerical parameters and persistent IDs.
- Replace inherited panel-wide help with concise contextual tooltips for fields, buttons, tabs and relevant combo choices, in Spanish and English.
- Hide redundant static instructions while preserving actionable warnings, validation results, selection counts and reference dimensions.
- Audit covers CAD and mesh tools, shared interval/plane controls, path/profile/sweep assistants, and advanced reconstruction panels. No changes to geometric engines.

## 0.29.63 — Native CAD extrusion geometry audit
- Conventional curved extrusion: validate solid material intersection/containment by boolean sets; when mass balance disagrees, reconstruct the real prismatic boundary or verify actual boundary coverage, without a scalar mass-difference veto.
- Planar contour extrusion and blind recess share the same native geometric validation, preserving the original face ring. Polygonal frustum over BRep checks the independently built extension and contact every time.
- Smooth relief: only if its integrated volume direction disagrees, check actual sampled material change after existing geometric/BOP validation.
- Keep exact polynomial editable-ring checks, original BOP classification, and geometry of Inset unchanged. See docs/EXTRUSION_02963.md.

## 0.29.62 — Adaptive curved Inset
- Third curved Inset mode: approximate surface-distance contour in mm, computed on a sampled metric graph and fitted to the original CAD surface. No mesh conversion.
- Native trimmed inner region and rim; retain the two established UV modes unchanged and use the adaptive mode on compatible non-rectangular trims.
- Conventional curved extrusion on compatible trimmed faces; retain the existing smooth relief requirements. Shared BOP policy unchanged.
- See docs/INSET_ADAPTIVE_02962.md.

## 0.29.61 — Generalized Inset
- Common Inset panel for planar and compatible curved faces; margin and percent modes. Preserve polygon quadrilateral borders and vertex labels.
- Planar faces with multiple holes: shrink outer loop, enlarge inner loops, validate nesting and partition the original face. Native offset first; sampled approximate new contour fallback for segmented spline loops.
- Curved rectangular UV patches: optional approximate physical margins using sampled iso-parametric lengths; keep nine exact surface regions and the existing UV scale.
- No changes to mesh tools, extrusion geometry or the shared BOP policy. See docs/INSET_02961.md.

## 0.29.60 — Shared advisory BOP checks across CAD solid operations
- Audit native CAD solid commands, specialized and fallback routes. Apply the established organic BOP classification to solid modeling checks across local face editing, extrusion/inset/recess, hole and tube operations, vertex merge/planarity, legacy and axial twists, UV subdivision/smoothing, FFD direct/preparation, CAD preparation and surface unification/simplification.
- Preserve basic BRep validity, topology and operation-specific checks; no changes to geometric tolerance, volume checks or mesh-to-BRep reconstruction. Open-surface policy remains independent. Raw BOP retained only for source diagnostics/repair and deliberately strict non-native adapters.
- Persist actual result notices in a read-only property on saved CAD objects; distinguish a valid source with advisories from a failed result. No geometry modification merely to suppress a diagnostic.
- See docs/SOLID_BOP_02960.md.

## 0.29.59 — Edge smoothing on valid organic CAD solids
- Reuse the established organic BOP classification on both source and output, including constant/variable radii, maximum searches and mixed radius maps. No change to requested radius or existing deformation engines.
- Keep native validity, a closed single shell/solid, positive finite volume and hard rejection of unclassified or critical BOP diagnostics. Display source/result notices independently and persist actual result warnings.
- Native generic FFD flanged tube reproduced InvalidCurveOnSurface and accepted a 0.5 mm rim fillet without modifying the source. See docs/CREASE_BOP_02959.md.

## 0.29.58 — CAD FFD selection and progressive section preservation
- User confirmed .57 moving rigid protection works. Rename modes Preserve geometry (default for new cages) and Lock position; direct click add/right-click remove, internal connectivity groups, clear and list removal. No Apply List or Add Group in the FFD panel; legacy reedit uses base identifiers with Enter.
- Remove shared long FFD tooltip, use short contextual hints. New transition maximum: twice source bounding-box diagonal (retain older stored values).
- For two separate rigid envelopes, higher transition values progressively blend a chord-normal section transport with the established field. Full strength at twice the diagonal; protected cores retain priority. Other region counts retain the original field. Not a general ARAP solver or exact section guarantee.
- Persist opt-in profile flag; older documents keep their previous field until transition is adjusted. Other CAD and mesh motors unchanged.
- See docs/FFD_PROFILE_02958.md for scope, tests and limitations.

## 0.29.57 — Moving rigid protection for CAD FFD
- Opt-in rigid groups of selected CAD faces, edges and vertices. Each group follows the local cage translation and proper rotation, without stretching; independent separated groups can move differently.
- Smooth spatial transition to ordinary FFD; touching conservative envelopes share the same rigid transform. Existing fixed XYZ mode remains available (one mode per cage in this beta).
- Use native rigid face copies when covered by a group, existing organic trimmed reconstruction and compatible fallback, plus measured protection deviation. No new equality condition on volume or perimeter. No changes to Bend, mesh FFD or other deformation motors.
- Persist groups in CageRigidGroups and include them in the validation cache; old documents need no migration of their fixed elements.
- Synthetic FreeCAD prism, hollow tube and flanged tube produced closed valid solids; tube cases retain advisory BOP warnings. See docs/FFD_RIGID_02957.md.

## 0.29.56 — Shared mesh metadata compatibility
- Centralize the 0.29.55 Bend label fallback for all mesh tools reading source labels: total/local/section twist, FFD, direct mesh edit, inspection/repair and mesh-to-BRep (both panels).
- Keep valid Unicode, fall back to internal Name (or Mesh when no readable name exists), preserve source metadata and propagate unrelated errors. Existing Bend import remains compatible.
- No changes to geometry, tolerances, contact detection/recovery or angle range. Bend confirmed in normal practical CAD and mesh use; exceptional CAD reconstruction and mesh intersections remain open.
- Regression: 79 unit tests and three native mesh twist panel acceptance tests with the exact reported UTF8 getter failure simulated. See docs/MESH_LABELS_02956.md.

## 0.29.55 — Mesh Bend save and local contact recovery
- If imported mesh Label cannot be read as UTF-8, use its internal object name for the new mesh. Preserve readable Unicode labels and original metadata. Failed transaction restores preview without drawing the original over it; log traceback.
- For native self-intersection failures with mapped facets, optionally retry by conforming refinement on the reference mesh and reapply the exact same Bend field. Validate reference and deformed native meshes; no angle reduction, smoothing, merging or ignored contacts.
- Bounded recovery (two passes and soft time/triangle budget); other native defects and persistent intersections remain blocking. No change to CAD or other mesh deformation motors.
- Practical feedback: .54 both mesh modalities function on multiple meshes, moderate bends on problematic manguito, and UTF-8 failure when accepting a validated grip. See docs/BEND_02955.md.

## 0.29.54 — Mesh Bend
- Existing J,O command automatically dispatches CAD or whole closed mesh. Total Bend and protected-end Bend with parallel or independent planes, same angle/radius and spatial handles.
- Conforming mesh cuts at protected planes and adaptive refinement on source triangles before mapping. Sampled approximation target; no exact volume or perimeter requirement, no CAD conversion, smoothing or silent repair.
- Reuse the native mesh validation and secondary intersection audit. Independent mesh output, source retained, transaction and zero-angle no-op. CAD-specific face alignment remains available only on CAD.
- CAD Bend 0.29.53 manually validated by David in general use; exceptional trim reconstruction failures remain open. See docs/BEND_02954.md.

## 0.29.53 — Local CAD Bend recovery in total mode
- Extend the opt-in .52 local trim reconstruction (rectangular, NURBS and multipatch alternatives) to total Bend. Preserve ordinary fit first and compatible-reticular fallback.
- Reuse the verified Bend sewing fallback even when local subdivision changes edge or face counts relative to the source. Keep closure, BOP, topology and actual boundary coverage; volume differences are diagnostic.
- No changes to the field, panel, protected mode or default shared engine paths used by other tools. See docs/BEND_02953.md.

## 0.29.52 — Generic protected Bend recovery
- Keep the ordinary native fit first. On local failure, recover bounded rectangular domains, convert the surface to NURBS without changing its trimmed coverage, or split only the failed surface into exact-support patches.
- If ordinary sewing fails, try additional guarded margins up to 0.005 mm with independent shell and edge coverage, identical face-count sewing, topology/BOP and rigid-end verification. A remote short edge alone does not veto these attempts.
- If cut-area integration disagrees and common native partition cannot recover, compare outer/inner loops and trimmed support geometrically in both directions. No volume or perimeter equality gate.
- Synthetic native tests, including deliberately forced fitter failures; no part-specific cases in production code. Both protected plane modes use the new module. See docs/BEND_02952.md.

## 0.29.51 — Shared native cuts for successive independent-plane bends
- Retry a failed independent-plane partition with a single native general fuse of the source and both half-spaces. Provenance classifies the three regions, and shared face identity verifies both interfaces without comparing separately integrated trimmed-face areas.
- Retain the successful 0.29.50 path; reject overlap, empty/invalid regions and nonmatching shared faces. Existing reconstruction, rigid end verification and final BOP checks are unchanged.
- Stack plane centers and action buttons vertically so all controls remain accessible in narrow task panels. No changes to total/parallel Bend or other tools. See docs/BEND_02951.md.

## 0.29.50 — Independently oriented protected CAD Bend planes
- Optional independent plane controls inside protected-end Bend: numerical center and normal orientation, normal offset, two rotation rings and optional alignment with a planar face of the original solid.
- Native arbitrary half-space cuts with rigid end geometry; central deformation blends between signed plane distances with a chord-based reference arc. No exact volume/perimeter constraint. Reject conflicting cuts or invalid native reconstruction.
- Shaded preview split at both planes. Existing parallel and total modes remain unchanged; no mesh Bend, mesh reconstruction, or other deformation engine changes.
- Native prism and successive 90°/62° collared tube tests; see docs/BEND_02950.md.

## 0.29.49 — Protected-end CAD Bend
- Extend the existing J,O Bend panel with total and protected-end modes. Numeric or draggable start/end planes, percentage/mm, same angle/radius and direction handles. Inverting the fixed end preserves the physical cut planes.
- Native cuts preserve both rigid ends and their actual surfaces; fit only central exterior faces with the circular field, sew and validate. Volume variation is diagnostic, not a pass/fail criterion. Visual preview splits triangles at the actual cuts before deformation.
- No changes to total Bend field, twist, FFD, mesh editing or reconstruction engines. Original retained, undo and zero-angle no-op; no mesh Bend yet. See docs/BEND_02949.md.

## 0.29.48 — Total CAD Bend (Flexión)
- New standalone command J,O; total circular bend of a complete CAD solid, signed angle and linked radius, world XYZ axis, arbitrary transverse azimuth, reversible fixed end, interactive angle/orientation handles and provisional shaded/wire preview.
- Separate vectorized field using the existing organic CAD reconstruction and compatible fallback. Volume change and deviation from the theoretical bend volume are diagnostic only. Local material collapse, invalid solids and critical BOP errors remain blocking.
- Independent result, undo, source retained, cached validation and zero-angle no-op. No changes to FFD, twist, mesh or BRep reconstruction engines. Localized protected-end Bend and mesh Bend remain future steps. See docs/BEND_02948.md.

## 0.29.47 — Protected axial mesh regions
- Existing J,U now dispatches meshes to a panel with two exact conforming section cuts, rigid protected ends, draggable interval planes, %/mm and live section preview.
- Shared edge intersections split the surface without internal caps or duplicate vertices. Zero angle creates only cuts. The central twist uses the established adaptive engine.
- Source and result native checks, independent result and undo remain mandatory. No change to CAD deformation or mesh-to-BRep reconstruction. See docs/MESH_REGION_02947.md.

## 0.29.46 — Localized mesh twist
- Existing J,T dispatches mesh objects automatically, retaining all CAD paths. Two localized influence modes, draggable axial planes, percent/mm, reverse axis and shaded preview.
- Shared adaptive mesh engine uses exact angular travel (including a peak inside an edge) and samples narrow bands at their defining axial levels. Preserves native validation and independent output transaction.
- No change to total twist field or mesh-to-BRep reconstruction. See docs/MESH_LOCAL_TWIST_02946.md.

## 0.29.45 — Total twist for meshes
- Existing J,P command dispatches closed mesh objects to a new mesh panel, preserving all CAD routes.
- Shared linear axial field, world-space axes, fixed-end inversion, adaptive conforming source-facet refinement with sampled error and angular anti-aliasing; live provisional preview.
- Source and result topology and native validation; independent Mesh::Feature on accept with undo and source retained.
- Default automatic resolution target; existing 300,000-triangle budget, no silent relaxation. See docs/MESH_TWIST_02945.md.

## 0.29.44 — Consolidate redundant tools
- Retire standalone Circular Tube Sections, Through Hole Edit and Inspect/Repair Mesh commands from menu, toolbar and command registration (including old inspection alias).
- General CAD tools now handle new tubes without automatic routing into the legacy tube editor. Previously created parametric tube objects retain their established routing and proxy.
- Inspect and repair remains available directly from Mesh to BRep before reconstruction; unchanged repair backend and original-mesh protection.
- Record general CAD section insertion as future work, not implemented in this beta. See docs/TOOL_CONSOLIDATION_02944.md.

## 0.29.43 — Moving radius handles
- Constant radius: two synchronized arrows along local tangent directions on the reference edge; no visual radius saturation.
- Variable radius: independent endpoint handles, with the most visible local tangent direction selected per view. Drag distance accounts for the dihedral angle. Fallback to the previous direction if a local guide frame is unavailable.
- Existing preview, optimizer, native fillet and strict BOP validation remain unchanged. See docs/EDGE_SMOOTHING_02943.md.

## 0.29.42 — Per-edge and whole-solid fillet optimization
- Select an entire solid, faces or edges; independent per-edge maxima, resume pending searches and combine all checked caps into a BOP-validated radius map. No silent omissions.
- Immediate guide, throttled native trial with generated-surface overlay; red clipped approximate guide when native trial fails. Explicit final check retains full strict BOP.
- See docs/EDGE_SMOOTHING_02942.md for FreeCAD upstream research, implementation differences and test limits.

## 0.29.41 — Lightweight fillet guide and combined face radii
- Local tangent rails and circular sections during editing, no native fillet or tessellation until explicit CAD validation.
- Practical near-zero endpoint search, then maximize the other; remove manual automatic-reduction controls from the panel (core API retained).
- Combine tested face caps into one validated edge-radius map using a hidden temporary Part::Fillet document, resolve shared edges conservatively and recover additional group/edge headroom within a bounded cancellable search.
- Concise selection/isolated-edge diagnostics; source and strict BOP guards preserved. See docs/EDGE_SMOOTHING_02941.md.

## 0.29.40 — Live edge rounding and radius searches
- Live native temporary fillet preview, shaded by tessellation; adaptive throttling, optional off switch, original visibility restored on failure/cancel. Final strict BOP unchanged.
- Variable radius search minimizes the chosen endpoint then maximizes the other while preserving the tested minimum; both values validated together, reversible endpoint choice.
- Separate common radius and independent per-face searches. Report tested values, limited/unprocessed faces, no silent application of independent radii together.
- Bounded cancellable searches; limits between native calls. See docs/EDGE_SMOOTHING_02940.md.

## 0.29.39 — Edge Smoothing UI and tested-radius search
- Rename J,Q to Edge Smoothing / Suavizado de aristas; retain the command ID, icon and shortcut. Individual plain-language tooltips; hide variable-only fields and move advanced recovery settings behind an expandable section.
- One shared constant-radius arrow or two variable-radius arrows, updated in the numeric fields. Lightweight drag preview; actual CAD preview/validation on request.
- Optional bounded radius search for the full selection using the same native fillet and strict BOP guards, with cancellation between kernel calls. For variable mode, enlarge both radii approximately proportionally. Reuse the validated maximum candidate if selected; no theoretical global maximum guarantee.
- Preserve the original constant/variable and adaptive recovery routes, plus all other geometry engines. See docs/EDGE_SMOOTHING_02939.md.

## 0.29.38 — Interactive axial span controls
- J, T and J, U share two colored axial-plane frames and draggable handles; percent and millimetre entry, with a common canonical percent state.
- Millimetres are distances from the selected axial origin, not global coordinates. Preserve existing reverse semantics and editable protected-region parameters.
- Lightweight geometry preview while dragging; no CAD reconstruction until explicitly calculated/accepted. Existing validated result reused when only display units change. Clean up callbacks and timer on exit.
- No changes to the deformation, surface fitting or sewing algorithms. See docs/AXIAL_CONTROLS_02938.md.

## 0.29.37 — General protected-end axial twist
- J, U retains the specialized prism path and adds native axial cuts with multiple matching sections, including holes and multiple central components.
- Keep the outer native CAD supports; rotate the mobile end rigidly and fit only the exterior faces of the central region with a smooth axial law.
- Check every cut interface, positive closed single solid, boundary Euler, volume, protected face correspondence and strict BOP. No mesh fallback or relaxed sewing thresholds.
- Reuse the validated panel result on acceptance/recompute when base and parameters match. No changes to the earlier FFD or global/local twist engines. See docs/REGION_02937.md.

## 0.29.36 — General localized axial twist
- J, T: whole-solid selection, world X/Y/Z, an independently adjustable axial interval in percent, C2 transition or local peak (both ends fixed), reversible axis and theoretical preview.
- Section-preserving spatial rotation; direct original BRep fitting via existing .35 engine, not mandatory compatible nodes. Axis angle range ±720°; high angle reconstructions are not guaranteed.
- Retain all former selected-section and parametric re-edit routes, including radial taper; preserve original geometry, BOP policy and sewing budgets. Global panel shares only save label hooks.
- Preserve input and report sampled reconstruction error, CAD volume deviation and classified warnings. No change to FFD/mesh/reconstruction. See docs/TWIST_LOCAL_02936.md.

## 0.29.35 — Whole-solid axial twist
- J, P: select the whole solid, choose world X/Y/Z, reverse the fixed end, preview and validate. Axis goes through the bounding-box centre; linear angle varies over the actual axial span. Range ±720 degrees (successful reconstruction depends on geometry).
- Preserve the editable prism and established face/column routes; if face preparation fails, allow the planar face normal as an axis reference. Full face calculation may retry original trims if preparation changed the source.
- Apply the analytic rotation directly to the CAD source with the .34 organic motor; compatible CAD grid is a fallback. No mesh fallback or changes to local twist, cage, sewing tolerances or mesh reconstruction.
- Preserve the original and record sampled CAD error, volume deviation and classified warnings. See docs/TWIST_02935.md.

## 0.29.34 — Guarded organic trim and sewing recovery
- Retain the established trim and sewing paths first; recover small UV endpoint gaps without bridges, with physical curve and edge-length checks.
- Retry native face repair only when outer and inner boundaries, edge and wire counts and physical coverage survive.
- If the ordinary organic sewing budget blocks closing the shell, attempt a bounded alternative (maximum 0.005 mm) with independent shell coverage, native validation, one-to-one sampled edge correspondence and boundary topology counts. No change to global sewing policy or STL reconstruction.
- Record repaired contours and alternative sewing margin/coverage; do not silently fix large input gaps. See docs/ORGANIC_CAD_02934.md.

## 0.29.33 — Organic CAD recovery and synchronized cage controls
- Fix unmasked FFD fallback import; optional exact direct route reports the measured input tolerance.
- Classify TooSmallEdge, GeomAbs_C0 and InvalidCurveOnSurface as advisory only in organic CAD, with basic validity and closed solid checks. Mixed unknown or self-intersection diagnostics still reject. Mesh-to-BRep and face-unification validation policy unchanged.
- Repair small trimming-wire endpoint gaps with actual native wire repair, local feature cap, unchanged edge count, two-way sampled curve checks and recorded warnings; retain hard checks on invalid trims.
- Boundary Euler ignores isolated INTERNAL markers, not real boundary cells. Check their transformed positions on the surface instead of on a trim edge.
- Cage numeric and visual transforms share a frozen reference, with a new-stage action. Applies to both CAD and mesh cage UI; does not change mesh geometry algorithms.
- Native generated CAD cases and offscreen Qt interaction tests; no user-specific model fixtures.

## 0.29.32 — Organic CAD preparation, subdivision and deformation
- Distinguish geometric fit, integration estimates, and kernel topological identity; sampled coverage replaces scalar rejection in native exact partition and preparation.
- Adaptive sewing with genuine closure, shared-edge intersection and native split fallback; partial partition is reported rather than silently discarded.
- Shared-field deformation of trimmed CAD domains (including periodic cuts and inner loops), with exact stable methods first where available.
- Preserve explicit protection, one closed valid solid, positive volume and topology; classified p-curve BOP warnings are advisory. Other BOP failures remain blocking.
- New native regression tests; original geometry is preserved in fallback results. No changes to the mesh deformation or mesh-to-BRep algorithms.

## 0.29.31 — Flexible CAD face unification

- Keep the single-tolerance panel, extend range to 0.001–5 mm.
- Preserve native common domains first; staged crease, tangency, seam and perimeter budgets.
- Arc-length boundary correspondence and transfinite UV maps for unequal parameter speeds, with foldover checks.
- Larger connected regions, smaller alternatives, trimmed physical B-spline charts for nonrectangular domains.
- Explicit notices and result metadata for replacement of analytical faces.
- Actual sewing retries, cumulative geometric/topological validation, partial results and explicit BOP advisories retained.
- Only ReconstructFaces changes behavior; mesh/solid editing engines and other commands unchanged.

## 0.29.30 — Automatic selected-face unification
- Only ReconstructFaces changes: one tolerance (0.1 mm), native same-domain grouping across independent regions, local smooth B-spline fitting and optional pole reduction.
- Preserve partial results, unselected faces and source; separate sampled fidelity from native topology, report absolute volume and BOP advisory status.
- Compact panel, optional diagnostics, explicit confirmation before saving advisory results.
- No changes to mesh conversion or other modeling engines.

## 0.29.29 — Shared analytic arrangement (experimental)

- Extend recognized local plane, cylinder, cone, sphere and torus supports and split them together with native OCCT General Fuse. Select trimmed fragments by oriented spatial evidence from the original mesh, then assemble using shared edges rather than independent boundary fitting.
- Require a complete analytic region partition and a closed strictly validated native solid. All previous search paths and fallback remain; no relaxed BOP, deviation or topology gates.
- Handle degenerate pole edges in final surface validation; display recovered surface types and common-partition statistics. No new required dependencies or mesh editor changes.
- Generalization tests, independent evaluation and limitations: docs/BREP_02929.md. Project development and release criteria: docs/BREP_ARQUITECTURA_Y_CRITERIOS.md.

## 0.29.28 — Local meridian analytic atlas (experimental)

- Recognize connected regions using repeated meridian stations and projected extrusion profiles; retain exact local cylindrical, conical and regular ring-torus supports despite asymmetric features.
- Build native iso-parametric trims and planar lines/arcs from common original boundary chains; split irregular periodic rims into charts when necessary.
- Adapt bounded native CAD tolerance to geometric budget and small-feature scale; keep mesh tolerance unchanged, never force BRep tolerances. Report limited explicitly classified BOP curve-on-surface advisories separately; critical errors remain rejection conditions.
- Preserve existing analytic, revolution, regional, organic and faceted paths, as well as mesh repair and OpenSCAD. No new required dependencies. See docs/BREP_02928.md for verified cases and STEP round-trip limitation.

## 0.29.27 — Analytic plane cells and protected regional reconstruction (experimental)

- Classify bounded native solid cells cut by recognized planar supports against the closed source mesh, for non-convex assemblies of a cylinder and parallel disjoint bores.
- Protect original plane/cylinder regions and exact residual interface edge IDs during local VTK reduction; validate actual CAD trims against the original mesh.
- Refit original finite planar supports on a previously validated simplified mesh; keep the earlier validated fallback if the optional proposal fails or does not reduce face count. Retain the original tolerance and topology, BOP, volume and sampled deviation gates.
- New report methods and counts. No changes to mesh repair, portable engine installation or editing. See docs/BREP_02927.md.

## 0.29.26 — Regional cylindrical hybrid (experimental)

- Recover cylindrical supports in non-axisymmetric closed meshes independently of whole-solid symmetry; include partial regions with multiple adjacent planar trims.
- Reuse the actual source adjacency and native common contour geometry; exact axial/transverse pcurves and source-generator subdivision when possible. Keep recognized planes and bounded residual planar/faceted regions.
- New automatic candidate after applicable analytic, periodic and revolution engines, before inverse SubD. Existing tolerance, source audit, sewing, Euler, BOP, volume and directed sampled-deviation gates remain mandatory.
- Report recovered cylindrical supports, CAD faces, residual facets, displacement and rejected proposals. No changes to mesh repair, OpenSCAD, editing or earlier fallback. See docs/BREP_02926.md.

## 0.29.25 — Axis-to-axis native revolution (experimental)

- New separate Euler-2 near-axisymmetric candidate after analytic/radial recognition; existing Euler-0 periodic atlas, SubD, local atlas and faceted fallback unchanged.
- Area-weighted axis inference, clipped triangle-plane graph, two axis endpoints, full source-vertex rotational symmetry screen. Adaptive straight and cubic meridian spans and actual native 360-degree revolution, preserving analytic planes/cylinders/cones where supported.
- Independent native source validation, BOP, one closed solid and shell, Euler and topological tolerance checks, bounded volume change and two-way sampled deviation at the original tolerance. No certified Hausdorff bound or G1 guarantee.
- Display exact portable OpenSCAD destination in consent dialog, persistent ready-cache path and open-folder button in the repair panel. Existing cache and download policy unchanged. See docs/BREP_02925.md.

## 0.29.24.1 — Windows portable installer hotfix

- Fix observed WinError 5 when moving a portable OpenSCAD directory after launching its executable. Verify the archive before claiming a new final directory; extract and probe there; publish the readiness manifest last. No rename of the executable directory.
- Clean up failed installations owned by the current invocation; bounded retries for transient file locks. Existing cache is not overwritten. Report failure and destination visibly in the GUI, and log the persistent executable path on success.
- No changes to geometric repair, BRep or deformation algorithms. See docs/MESH_REPAIR_02924_1.md.

## 0.29.24 — On-demand portable OpenSCAD integration (experimental)

- Discover existing OpenSCAD installations and persistent per-user portable cache. Windows x64: offer the official pinned OpenSCAD 2021.01 ZIP only after other union engines fail and shell preparation passes.
- Explicit consent, HTTPS, fixed size and SHA-256, bounded staged extraction, cancellation, local CLI probe and atomic publication. No security policy changes; no mesh upload.
- Continue same repair after integration, using unchanged geometry and exact validation. Session-only portable test switch, no uninstall needed.
- Classify missing/blocked/unloadable Manifold; retain Linux/macOS system discovery. No BRep or geometric repair algorithm changes. See docs/MESH_REPAIR_02924.md.

## 0.29.23 — Boolean repair of intersecting mesh shells (experimental)

- Inspect connected facet components and distinguish confirmed inter-component contacts from internal self-intersections.
- Try union of individually closed, outward-oriented and exactly audited shells. Reject nested, disconnected, merely touching, or invalid components.
- Optional Manifold, FreeCAD Mesh.unite and OpenSCAD CLI backends; VTK required for independent sampled containment/fidelity checks in this new path only.
- Complete exact intersection audit on native float32 output, volume bounds and exterior coverage checks; original preserved. No changes to BRep reconstruction algorithms.
- Known limitation: components with internal self-intersections or complex non-manifold connectivity are deferred. See docs/MESH_REPAIR_02923.md.

## 0.29.22 — Iterative planar mesh repair (experimental)

- Chain locally audited planar repairs on a private working copy of a closed mesh with confirmed intersections. Reinspect globally after each step; require removal of a confirmed contact participant and bound cumulative sampled deviation, area, volume and changed faces.
- Exhaustive 3D AABB broad phase with optional Shapely STRtree or dependency-free NumPy BVH and existing exact narrow phase. Incomplete audits never certify a clear mesh.
- Native topology and stored geometry checks remain mandatory; only an intersection-only native warning may be resolved by a complete exact global audit of identical stored geometry.
- Preserve all previous repair routes and BRep engines. See [notes](docs/MESH_REPAIR_02922.md).

## 0.29.21 — Defect-seeded planar region repair (experimental)

- Recover local coplanar regions from reported boundary/intersection defects; reconstruct from the retained mesh boundary, without moving existing points.
- Optional Shapely constrained Delaunay; NumPy single-loop ear clipping without new mandatory dependencies.
- Require closed oriented topology, sampled bidirectional fidelity, area/volume limits and exact local audit. Existing native validation and previous repair paths retained.
- See [notes](docs/MESH_REPAIR_02921.md). BRep engines unchanged.

## 0.29.20 — Unified inspector and progressive local mesh repair (experimental)

- One Mesh Inspector & Repair panel; legacy command ID remains an alias. Focus visible defect categories and overlay added/removed geometric facets on an accepted copy.
- Weld small disjoint complete groups of near-coincident boundary vertices at numerical precision, rejecting transitive chains and ambiguous groups.
- Optional direct triangulation of small simple planar holes, without moving existing points; strict local exact audit.
- Try native FreeCAD repair methods on separate copies, subject to unchanged healthy faces, local edit budgets, sampled distance, topology and intersection checks. No global remesh. No automatic repair in BRep reconstruction.
- See [notes](docs/MESH_REPAIR_02920.md).

## 0.29.19 — Independent mesh inspection and conservative repair (experimental)

- Add Inspect Mesh and Repair Mesh commands with color-coded, toggleable viewport defect overlays and report export.
- Detect open edges, non-manifold edges, inconsistent orientation, duplicate/degenerate facets, duplicate/unused points, disconnected vertex fans, inverted shell and nearly coincident boundary pairs; report connected components, area and signed volume.
- Use native self-intersection warnings and bounded exact auditing of reported facets; distinguish confirmed contacts and inconclusive checks.
- Propose conservative cleanup (duplicates, zero-area facets, numerical boundary welding and winding), require closed connected manifold, exact local audit for moved boundary vertices, native validation and native coordinate/connectivity check. Preserve source, create an independent object only on acceptance. No automatic gap filling or self-intersection repair in this release.
- Offer inspector/repair shortcuts after unsuccessful BRep reconstruction. No changes to reconstruction algorithms, tolerances or acceptance gates.
- See [notes](docs/MESH_INSPECTION_02919.md).

## 0.29.18 — Intersecting analytic supports (experimental)

- Add a conservative finite-cylinder CSG candidate for recognized closed plane/cylinder models, including transverse/oblique intersections and planar blind ends.
- Distinguish separate trimmed regions sharing the same mathematical support. Require complete source coverage, unchanged topology, native BOP, volume and bidirectional sample checks.
- Preserve all previous analytic successes and hybrid/faceted recovery, tolerances, panel and editing limits.
- Add synthetic OCCT tests with rigid transformations. See [notes](docs/BREP_02918.md).

## 0.29.17 — Cylindrical hybrid and smaller faceted recovery (experimental)

- Recover complete cylindrical bands with compatible planar rims, retaining unresolved original facets.
- Add 256/384/500 triangle targets and optional plane-aware correction with full revalidation.
- Keep previous smooth engines, exact planar fallback, dense simplification targets, panel and edit safety limits.
- Expand the bounded recovery effort window; retain all geometry acceptance gates.

## 0.29.16 — Conservative hybrid / faceted recovery (experimental)

- Preserve all five existing reconstruction engines and their order. After unsuccessful smooth reconstruction, try original coplanar islands with unchanged shared boundary segments and remaining facets; then bounded validated mesh simplification; finally original facets when feasible.
- Same geometric tolerance, topology, BOP, volume and native sewing checks. Allow an unreduced solid only from the explicitly validated original-facet fallback. Retain the original source object and distinguish fallback results in the report.
- Separate cooperative recovery budget; cancellation never triggers fallback. Fully validated earlier results are not discarded only because the deadline elapsed during a native call. No panel changes.
- Conservative face budget of 6000. Arbitrary curved trims joined to facets are not yet implemented. See [notes](docs/BREP_02916.md).

## 0.29.15 — Inverse SubD reconstruction (experimental)

- Add bounded automatic inverse cage fitting and B-spline interpolation, adapting MIT-licensed FcSubDModelerWB code by Sedat Kuran.
- Hard crease candidates, shared boundaries, unchanged fidelity and native validation gates; previous engines retained.
- See [notes](docs/BREP_02915.md).

## 0.29.14 — UV region fitting and quadric scaffold recovery (experimental)

- Add optional VTK QuadricDecimation after native and DecimatePro rejection. Require existing topology/native gates plus independent exhaustive AABB-pair contact audits in float64 and float32, fail closed on inconclusive audit.
- Automatically retry eligible four-sided regions with constrained LSCM (or positive-weight harmonic map) and regularized XYZ B-spline fitting with 4–16 poles per direction. Retain the previous graph fitting as first choice; no change to the sewing or final solid gates.
- SciPy is optional; missing dependencies are logged without disabling previous reconstruction methods. Panel and tolerance remain unchanged. See [notes](docs/BREP_02914.md).

## 0.29.13 — Scaffold recovery (experimental)

- Add optional VTK topology-preserving decimation fallback when native adaptive scaffolds fail. No automatic dependency installation.
- Skip exact duplicate scaffolds and repeated oversized native results; extend bounded adaptive initial and refinement budgets. Keep native mesh and final BRep acceptance gates unchanged.
- Record backend, candidate rejection and backend availability in diagnostics. No panel changes.

## 0.29.12 — Reconstruction diagnostics (experimental)

- Export a diagnostic ZIP after failed or cancelled automatic reconstruction. Includes exact source arrays and structured strategy, timing and failure data. No changes to acceptance criteria or strategy order.

## 0.29.11 — Automatic mesh reconstruction (experimental)

- Add local adaptive patch fitting and shared-boundary refinement.
- Default task panel automatically tries existing strategies and adaptive reconstruction, with optional custom tolerance.
- Cooperative cancellation and effort limit; native calls can block. No partial or unreduced output in automatic mode.
- Keep the developer panel behind an internal preference. See [notes](docs/BREP_02911.md).

## 0.29.10 — Mesh-derived periodic sections and local atlas recovery

- Try a periodic meridian atlas for compatible genus-one meshes, using a closed cross-section extracted from source triangles, not the original CAD or a recognized analytic primitive.
- Build shared bicubic patches; retain native solid, BOP, topology, volume, and bidirectional sampled distance checks. No relaxed geometric tolerance.
- Retain the previous local chart test; add a sampled Jacobian alternative, projection damping and a bounded 256-triangle scaffold attempt.
- Report strategy, actual scaffold count, projection factor and failed validation stage. Previous non-atlas reconstruction modes unchanged.
- Independent OCP tests on supplied funnel and torus meshes; FreeCAD execution still to be verified. See [notes](docs/BREP_02910.md).

## 0.29.9 — Experimental local B-spline atlas

- Optional independent local atlas with shared cubic patches, scaffold targets 32/64/128, no radial parameterization.
- Full native topology, BOP, volume and sampled bidirectional fidelity gates; no invalid or unreduced output.
- Previous reconstruction modes unchanged. See [local atlas notes](docs/BREP_0299.md).

## 0.29.8 — Compound trims and volume diagnostics

- Move Mesh to BRep to the end of the toolbar; add J, Y shortcut.
- Add bounded analytic clipping fallback for full cylindrical supports and planar halfspaces, preserving ordinary BRep checks.
- If organic native volume exceeds the approximation budget, attempt domain quadrature at two orders, or two convergent closed tessellations. Report both estimates; fail closed on disagreement.
- Reuse the existing exact audit of native-reported intersection facets before rejecting a closed source mesh. No global independent intersection certificate.

## 0.29.7 — Closed radial B-spline atlas (experimental)

- Fit six connected cubic B-spline patches to compatible closed genus-zero meshes with a common radial center. Verify shared control curves and sampled distances in both directions.
- Retain the native mesh gate, OCCT sewing, topology, volume, tolerance and BOP checks. Report sampled seam angles; G1 is not guaranteed.
- Keep previous analytic, four-sided and periodic reconstruction paths. No new runtime dependency. Independent OCP tests and a FreeCAD-native test script are included.

## 0.29.6 — Adaptive periodic reconstruction (experimental)

- Fit offset, tilted, oval and irregular rims with local frames. Use mesh distances when a profile turns back on itself.
- With freeform fitting enabled, retry eligible failed analytic bands as B-splines. Report substitutions and require increased coverage, retained faces and all native checks.
- Added six deformation cases and an isolated analytic failure test. Complex multi-face trims remain limited.

## 0.29.5 — Periodic B-spline reconstruction (experimental)

- Fit annular and tubular bands with two parallel, coaxial closed rims. Share curved trims with planar caps and compatible cylindrical or conical ends. Enable the existing freeform option.
- Use smooth periodic U, adaptive cubic V, area-weighted approximation and separate organic and sewing tolerances. Validate UV correspondence, reverse triangle distances, closure, incidence and BOP.
- Added native tests for wavy tubes, annuli, mixed transitions and oblique oval sections. Closed regions without boundaries and general curved spines remain unsupported.

## 0.29.4 — Experimental freeform mesh reconstruction

- Fit cubic B-spline patches to unassigned, projectable regions with four straight sides. Use area-weighted approximation, slope regularization, adaptive control nets and optional local knot concentration.
- Keep analytic faces and organic patches on separate approximation budgets. Reuse shared boundaries with planes and validate the sewed BRep with native OCCT, BOP, orientation, incidence, volume and bidirectional samples.
- Add an opt-in ES/EN control, an organic tolerance, a yellow preview and per-patch measurements. Keep the 0.29.3 analytic behavior by default.
- Added [design notes](docs/BREP_0294.md) and [native tests and measurements](docs/BREP_0294_RESULTS.md). CAD, FFD and mesh editing engines are unchanged.

## 0.29.3 — Cones, spheres and shared analytic boundaries (experimental)

- Added conical and spherical supports, robust local model selection, shared circular trims, sectors, peaks, poles and periodic seams. Coaxial transitions reuse one circle. Unsupported areas retain their original triangle IDs.
- Added a one-face solid path for closed spheres. Recheck topology, orientation, BOP, volume and sampled deviations. Isolate failed regions before returning a partial reconstruction.
- Extended the ES/EN preview and advanced settings with cones and spheres. The report separates vertex residuals, facet deviation and measurements on the resulting BRep.
- Fixed a reproducible native mesh construction issue. When FreeCAD splits shared vertices, retry with explicit indices and require identical coordinates at native precision and exact triangle connectivity. Preserve the existing native validation.
- Added [native results and diagnostic replay](docs/BREP_0293_RESULTS.md) and [technical notes](docs/BREP_0293.md). No new dependencies.

## 0.29.2 — Analytic plane and cylinder reconstruction (experimental)

- Extended the existing mesh reconstruction command with independent cylinder fitting, interior and exterior walls, full bands, sectors and multiple axes. Added safeguards against systematic taper and ovality.
- Built shared analytic trims from native cylinder edges. Planar loops reuse circles, arcs, elliptical sections and generators. Unsupported trims return to the pending set.
- Separated vertex residuals, radial deviations across facets and bidirectional trim samples. Added optional minimum radius compensation, disabled by default. Sewing remains at 1e-7 mm. Mixed solids use a volume budget based on surface area and the authorized deviation.
- Updated the ES/EN panel with amber and violet cylinder previews, axes, radii, extent and advanced settings. Retained the planar-only option. The CAD, cage and direct mesh editing engines are unchanged.
- See [technical notes](docs/BREP_0292.md) and [native tests and regressions](docs/BREP_0292_RESULTS.md).

## 0.29.1 — Planar mesh-to-BRep reconstruction (experimental)

- Added the independent ES/EN command `FFT3D_MeshToBRep`, a colored overlay, advanced angular control and an independent output with diagnostic metadata. The source mesh is preserved.
- Added indexed connectivity checks, area-weighted plane fitting, conservative bend rejection, shared boundary chains, concave outlines and polygonal holes. Curved and unsupported areas remain pending.
- Checked native sewing, oriented topology, BOP, volume and sampled deviations in both directions. Successful results distinguish solids from partial surfaces. No faceted fallback.
- Added standalone regressions, FreeCAD 26.3 geometry and performance checks, and an offscreen Qt/Coin panel harness. Updated historic command counts, version assertions, Windows path comparison and optional OCP test discovery. Existing geometry and mesh editing engines are unchanged.
- See [technical notes](docs/BREP_0291.md), [results](docs/BREP_0291_RESULTS.md) and the [optional OCP tests](docs/BREP_0291_OCP.md).

## 0.28.13 — Adaptive direct mesh refinement (experimental)

- Optional Transform-tab refinement for proportional move, rotate and scale; spatial field evaluated at new points, discrete geodesic distance interpolated along subdivided edges. Conforming midpoint subdivision using shared edges, frozen stage and selection preserved. Refines on drag completion or numeric editing completion; editing the same XYZ values rebuilds from the original stage. Existing deformed vertices remain exact. Undo restores both geometry and topology in one step.
- Sampled chord deviations at 1/4, 1/2 and 3/4 of affected edges, tolerance in mm, maximum three passes and existing 300,000 triangle budget; reports actual sampled error and limit reached. No exhaustive error or collision certificate. Disabled by default, unavailable without proportional editing or with mirrored transforms. Existing smoothing remains optional; native final validation required.
- CAD and FFD modules unchanged. 239 mesh tests passed, including panel method simulations; native GUI not tested. See docs/MESH_EDIT_02813.md and docs/CODEX_BREP_HANDOFF.md.

## 0.28.12 — Direct smoothing brush and reorganized mesh editor (experimental)

- Three tabs: Selection, Transform and Smooth. Selection survives tab changes; Transform switches box/selection-brush mode to single click for handles. Section creation stays in the contour options. Proportional and automatic smoothing controls appear when enabled. Undo/reset/validation stay outside tabs.
- Direct visible-surface smoothing brush, 1–100% strength and independent radius/crease protection. Frozen projection and occlusion per stroke, live bounded local updates; native validation and one undo entry per completed stroke. Failed validation rolls back. No preselection or manual smoothing button. No mirrored brush strokes.
- Automatic displacement regularization 1–100%, stronger high-intensity iterations, actual corrected-vertex count. Optional two-ring neighbor transition without proportional editing; with proportional editing preserves selected and zero-weight vertices. Off by default, suspended for mirrored transforms. No topology changes or adaptive refinement.
- CAD and FFD code unchanged. Native FreeCAD GUI testing pending.

## 0.28.11 — Local smoothing (experimental)

- Collapsed Local quality / smoothing section in direct mesh editor. Smooth current selection using bounded Taubin-style alternating relaxation, with proportional influence and optional sharp-edge protection (45°). Existing brush/box selection defines the region; no sculpting mode or topology change.
- Optional automatic strong-transition regularization of proportional displacement on a frozen transform reference. Threshold: relative displacement across an edge exceeds 0.35. Selected and zero-weight vertices stay exact; sharp edges protected by default. No automatic subdivision. Disabled by default and suspended for mirrored transforms.
- Manual smoothing runs indexed and native validation before committing a session history entry; normal final validation remains mandatory for automatic edits. Local orientation guard and bounded movement are not a full collision test.
- CAD and FFD code unchanged. Native FreeCAD GUI testing pending.

## 0.28.10 — Interactive section preview (experimental)

- In Ring / contour mode, Insert actual section now opens an inline preview instead of two modal prompts. A plane frame and actual section intersection segments are visible in 3D without modifying mesh coordinates or connectivity.
- Axis, absolute world coordinate, distance from the minimum coordinate, normalized slider and viewport normal handle. Drag uses a fixed start coordinate; numeric updates are nonaccumulating. Use the slider or a different view if the normal is parallel to the viewing direction.
- Displays estimated resulting triangle count and rejects ambiguous sections, endpoint collapse and over-budget previews. Explicit insert runs the existing geometry and native validation; cancel or Ctrl+Z during preview closes the preview without editing topology. Session undo after insertion remains topology-aware.
- CAD and FFD code unchanged. Mathematical and event-dispatch tests run; native FreeCAD GUI interaction pending.

## 0.28.9 — Insert actual mesh sections (experimental)

- In Ring / contour mode, the Insert actual section button requests an axis-aligned plane and numeric coordinate. Creates shared intersection vertices on crossed edges and conformingly triangulates both sides of each affected triangle, without splitting the object into separate shells. Every closed section loop is selected; existing exact rings are reused. Subsequent contour selection can isolate individual loops.
- Original vertices remain unchanged. Rejects ambiguous/open sections, degenerate geometry, native validation failures, float32 endpoint collapse, and triangle budget overflow. No automatic remeshing, snapping, circle fitting, or oblique planes.
- Session undo and reset now restore both coordinates and topology. Selection and topology-dependent caches are reset on topology changes. Original mesh is retained as before. CAD/FFD code unchanged. Native GUI testing pending.

## 0.28.8 — Contour ergonomics and geometric sections (experimental)

- Handles take priority over contour picking and can be dragged without switching to single click. Ctrl still removes contours. Screen-calibrated size at pivot depth; lightweight camera-change refresh instead of rebuilding the mesh on zoom.
- Nearby visible-facet probes rescue some clicks just outside the silhouette or on a neighboring facet. No global selection of hidden contours by proximity alone.
- New geometric section YZ/XZ/XY: intersect the mesh with a plane through the picked surface point, follow indexed connectivity and select the support edges/vertices of that connected section. Distinguishes inner and outer loops, ignores coplanar cap interiors and stops at junctions. Exact existing rings remain exact; when crossing triangles this selects a band, not new planar vertices or edges.
- Multi-contour selection, numeric edits, undo, proportional and mirrored editing retained. CAD/FFD engines unchanged. Native GUI testing pending.

## 0.28.7 — Multi-ring and contour selection (experimental)

- New ring / contour selection gesture in vertex or edge mode. Click adds the connected chain; Ctrl-click removes it. Keep several rims or hole contours selected and switch to single click for transforms.
- Feature detection uses dihedral angle (default 25 degrees) or boundary edges. Optional planar mode uses existing edges near an axis-aligned plane through the seed, rejecting internal flat cap diagonals. Trace stops at ambiguous junctions.
- Initial seed is picked on a visible facet; the rest of the chain follows connectivity, including occluded portions. No new edges, automatic hole recognition or topology changes.
- Existing proportional, mirrored, numeric and undo behavior retained. CAD and FFD unchanged. Native GUI test pending.

## 0.28.6 — Persistent mirrored editing and surface distance (experimental)

- Preserve reciprocal vertex identities and reference-side labels across successive mirrored operations on fixed topology. Rebuild when changing plane/tolerance or toggling mirrored mode. Approximate pairs are not snapped; reciprocal influenced vertices share the larger weight of the two.
- Optional proportional distance along the mesh edge graph (multi-source bounded shortest paths). Spatial mode remains the default. Disconnected components and nearby but topologically distant surfaces do not share influence unless separately selected or intentionally linked by mirrored pairs. Distances use current geometry at the start of each operation. Optional SciPy acceleration; NumPy/heap fallback requires no new package.
- Existing numeric fields, selection modes, undo and final native validation retained. CAD and FFD unchanged. Native GUI test pending.

## 0.28.5 — Live transform fields and mirrored editing (experimental)

- XYZ fields track the handle and update the preview as valid numeric values are typed. A frozen baseline avoids cumulative application; a new drag, mode, selection or influence setting starts another stage. New transformation explicitly keeps the current geometry and resets the fields.
- Session-local Ctrl+Z and existing Undo button restore the last effective stage, up to 12. Restore mesh returns to session entry and is undoable.
- Optional mirrored transformation with side-local pivots and positive/negative reference side. Reciprocal selected partners are required off the plane. Plane vertices retain their normal coordinate. Proportional weights retain the existing spatial criterion; approximate input symmetry is not repaired.
- CAD and FFD unchanged. Native FreeCAD GUI testing pending.

## 0.28.4 — Direct mesh edge and facet editing (experimental)

- Unified vertex, unique edge and triangular facet modes in the existing editor. Selected elements map to deduplicated vertices for transforms and proportional weights.
- Click picks the visible facet or its closest projected edge; box and brush test edge midpoints or facet centroids, with the existing visibility filter or through mode.
- Mirror selection of edges/facets requires reciprocal vertex matches and an existing reflected element. Fixed topology, not mirrored deformation.
- Element highlights, optional triangulation display and element/vertex counts. Changing element type clears selection; changing selection gesture retains it.
- Existing CAD and FFD code unchanged. No smoothing or remeshing.

## 0.28.3 — Visible selection and mirror tolerance (experimental)

- Orthographic depth is independent of camera position; use native view direction and up vector. Perspective retains optical-centre depth.
- Adaptive default mirror tolerance (75% of median triangle edge length); explicit recalculation and selection feedback. Reciprocal matching retained.
- Area selection reports candidate count and errors near the top of the panel. No CAD or FFD changes.

## 0.28.2 — Mesh vertex area and mirror selection (experimental)

- Rectangle and continuous brush strokes, visible-only or through mesh; Ctrl adds rectangle hits or subtracts brush hits.
- Mesh-depth visibility in orthographic and perspective views; cached projection and per-vertex visibility.
- Optional reciprocal geometric mirror selection on XY/XZ/YZ planes, with configurable plane offset and matching tolerance. Selection only, not mirrored deformation.
- Return to individual click mode to use XYZ manipulators; brush commits on release. No changes to FFD or CAD geometry engines.

## 0.28.1 — Direct mesh vertex editing (experimental)

- Independent closed-mesh vertex editor with XYZ translation, rotation and scaling.
- Spatial proportional influence (smooth/linear), single/multiple and through-rectangle selection.
- Batched Coin preview, session undo, exact secondary validation, non-destructive result.
- Fixed topology; no automatic remeshing, open-mesh editing or CAD reconstruction.
- FFD 0.27.9 code unchanged.

## 0.27.9 — Automatic mesh validation policy
- FFD panel defaults to automatic recovery and exact contrast of reported native alerts; manual controls are available on demand.
- Try initial resolution first. Prioritize confirmed intersecting pairs (including previously unreported partners), then reserve adaptive refinement for recovery.
- More selective bounding-box search; bounded collection of exact intersections. Incomplete audits never certify a clear result.
- Additional CAD recovery candidate: 0.02 mm or finer / 0.15 rad, validated before acceptance.

## 0.27.8 — Progressive contact-guided mesh refinement

- Prioritize bounded successive conforming refinements of reported intersecting facets on a validated reference mesh. Recheck both the reference and result each pass; never accept unresolved intersections.
- Keep the 300,000 triangle budget. Optional best-effort adaptive mode prioritizes larger errors and reports unmet target tolerance; strict mode remains the default. Export adaptive settings and last validation error in diagnostics.

## 0.27.7 — Optional deformation-adaptive mesh refinement

- Sample edge and face-interior chord error and split shared edges conformingly before final validation.
- Optional tolerance in mm; existing mesh mode remains unchanged when disabled.
- Original CAD and mesh validation retained. No repair of existing CAD tessellation intersections.

## 0.27.6 — CAD angular deflection and budget-aware recovery

- Expose angular deflection in the CAD mesh setup, default unchanged (0.25 rad).
- Prioritize moderate 0.02 mm / 0.5 rad remeshing when the reference fails.
- If optional refinement alone exceeds the budget during enabled recovery, try the unrefined CAD tessellation and report the change. All validators remain active.
- Include angular deflection in diagnostic exports.

## 0.27.5 — Experimental mesh diagnostics and finer CAD recovery

- Try 0.01 mm chordal deflection / 0.5 rad first when a coarse CAD reference has intersections.
- Report secondary audit status explicitly and export actual native coordinates and topology, plus selected validation options.
- Preserve strict checks and the opt-in exact audit.

# Changelog

## 0.27.4 — exact secondary intersection audit

- Optional, off by default: exact binary-coordinate intersection checks for all AABB neighbours of native-reported facets, on the constructed mesh. Disagreement is recorded in the report and result property. Other native failures and incomplete audits remain blocking.
- No automatic Mefisto/Netgen calls in the GUI thread; maximum four retry candidates and a soft 25-second budget between attempts. A single native call is not interruptible.
- Moderate CAD deflection retry when requested deflection is finer than 0.05 mm; limited local diagonal flips and conforming refinement.
- Public 0.26.24 remains unchanged.

## 0.27.3 — native intersection diagnostics
- Fresh CAD triangulations without cached display tessellation; optional alternative meshing with sampled fidelity guards.
- Local conforming refinement of reported facets when the undeformed mesh passes native validation.
- Detailed native intersection facet IDs and optional explicit diagnostic NPZ export.
- All native validation checks retained; no automatic deletion of intersecting facets.

## 0.27.2 — mesh FFD validation and recovery
- Separate native validation diagnostics and compare the reference mesh with the deformed result after a rejection.
- Optional automatic retries with conforming refinement or fresh CAD tessellation, keeping the original FFD field and every validation check.
- Successful retries update the preview; failed attempts leave the original intact.
- Public branch unchanged; native GUI validation pending.

## 0.27.1 — experimental mesh FFD
- Existing cage now offers CAD or polygon mesh output. Closed native meshes can be used directly.
- Shared Bernstein field, conforming long-edge subdivision, shaded transient mesh preview.
- Independent native Mesh::Feature output, closed/oriented mesh and native intersection checks.
- No changes to the CAD reconstruction algorithms.
- Local experimental build; GUI validation pending.

## 0.26.24 — internationalization beta
- English interface catalog; Spanish source UI remains available.
- Locale follows FreeCAD settings; other languages default to English. Restart required after language change.
- Canonical command identifiers, persisted enumeration values and geometry algorithms unchanged.
- Untranslated specialist diagnostics fall back to their original Spanish text.

## 0.26.23 — first public beta candidate
- Adaptive recovery of compatible invalid curve-on-surface geometry.
- Closed-shell recognition and conversion to a working solid.
- Direct UV editing for compatible single-pole patches.
- Public packaging and bilingual introductory documentation.

## Earlier development
0.26.21 renamed Vertex Tools 3D to FreeForm Tools 3D, including internal identifiers. 0.26.20 improved twist reconstruction; earlier 0.26.x releases introduced FFD stages, direct surface editing, snapping/fusion, and toolbar grouping. Historical development notes are in README.txt.
