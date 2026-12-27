# Pruebas opcionales con OCP · BETA 0.29.1

El Python de FreeCAD 26.3.0 omitió 453 pruebas de 80 módulos porque no incluye los enlaces Python OCP. Las pruebas nativas usan Part y Mesh directamente y se ejecutan por separado. La lista conserva los nombres de unittest.

## [test_adaptive_fit.py](../tests/test_adaptive_fit.py) · 1

- `Kernel.test_adaptive_cylinder`

## [test_advanced_cut.py](../tests/test_advanced_cut.py) · 2

- `AdvancedKernel.test_curved_offset`
- `AdvancedKernel.test_planar_offset`

## [test_analytic_extrude.py](../tests/test_analytic_extrude.py) · 9

- `Kernel.test_annulus`
- `Kernel.test_bottom`
- `Kernel.test_concave`
- `Kernel.test_curved_rejected`
- `Kernel.test_cylinder`
- `Kernel.test_overlap`
- `Kernel.test_plate`
- `Kernel.test_protected_twist`
- `Kernel.test_repeat`

## [test_axial_caps.py](../tests/test_axial_caps.py) · 1

- `Kernel.test_bent_pipe_trimmed_caps`

## [test_axis_constraints.py](../tests/test_axis_constraints.py) · 3

- `Kernel.test_ffd_edge_xy`
- `Kernel.test_ffd_vertex_x`
- `Kernel.test_uv_face_z`

## [test_budget.py](../tests/test_budget.py) · 1

- `Kernel.test_dense_and_reuse`

## [test_cage.py](../tests/test_cage.py) · 8

- `Kernel.test_bilinear_source`
- `Kernel.test_bump_cube`
- `Kernel.test_four_nodes`
- `Kernel.test_rotate_layer`
- `Kernel.test_scale_layer`
- `Kernel.test_translate_layer`
- `Kernel.test_trapezoid`
- `MoreKernel.test_subdivided_cube`

## [test_cage_direct.py](../tests/test_cage_direct.py) · 7

- `Kernel.test_affine_native_poles`
- `Kernel.test_box_nonlinear`
- `Kernel.test_real`
- `Kernel.test_reject_unsupported_periodic`
- `Kernel.test_reject_wrong_topology`
- `Kernel.test_segmented_curved`
- `Kernel.test_segmented_rect`

## [test_cage_general.py](../tests/test_cage_general.py) · 4

- `Kernel.test_L`
- `Kernel.test_cylinder`
- `Kernel.test_rounded_cylinder`
- `Kernel.test_sphere_and_reedit`

## [test_cage_organic_02611.py](../tests/test_cage_organic_02611.py) · 2

- `Kernel.test_compressed_sphere_can_be_valid`
- `Kernel.test_trimmed_planar_cap_can_bend`

## [test_cap_edit.py](../tests/test_cap_edit.py) · 12

- `Kernel.test_bad_face`
- `Kernel.test_bad_scale`
- `Kernel.test_bottom`
- `Kernel.test_edit_after_subdivision`
- `Kernel.test_extrude`
- `Kernel.test_identity`
- `Kernel.test_inset`
- `Kernel.test_inset_recess`
- `Kernel.test_rotate`
- `Kernel.test_scale`
- `Kernel.test_subdivision`
- `Kernel.test_translate`

## [test_cap_recovery.py](../tests/test_cap_recovery.py) · 10

- `Kernel.test_affine_bottom`
- `Kernel.test_affine_inversion`
- `Kernel.test_affine_move`
- `Kernel.test_mass_fallback`
- `Kernel.test_mass_fallback_requires_equivalence`
- `Kernel.test_mass_large_rejected`
- `Kernel.test_retry`
- `Kernel.test_spline_extrude`
- `Kernel.test_spline_move`
- `Kernel.test_spline_scale`

## [test_conform.py](../tests/test_conform.py) · 7

- `Conform.test_cap_planar_and_nonplanar`
- `Conform.test_cylinder_all`
- `Conform.test_limit`
- `Conform.test_loft_all`
- `Conform.test_no_change_curved_only`
- `Conform.test_ring_scale`
- `Conform.test_tube_all`

## [test_conform_budget.py](../tests/test_conform_budget.py) · 2

- `LongPropagation.test_initial_limit`
- `LongPropagation.test_local_refinement_long_chain`

## [test_constraints.py](../tests/test_constraints.py) · 4

- `Kernel.test_cage_circular_cap`
- `Kernel.test_cage_fixed_edge`
- `Kernel.test_cage_fixed_vertex`
- `Kernel.test_uv_fixed_face`

## [test_crease.py](../tests/test_crease.py) · 14

- `Kernel.test_adaptive`
- `Kernel.test_bop_rejection`
- `Kernel.test_box_edge`
- `Kernel.test_curved_extrusion`
- `Kernel.test_cylinder_rim`
- `Kernel.test_extended_search`
- `Kernel.test_invalid_selection`
- `Kernel.test_rebalance_candidates`
- `Kernel.test_rebalance_opt_in`
- `Kernel.test_smooth_ignored`
- `Kernel.test_taper_variable_succeeds_where_constant_fails`
- `Kernel.test_variable_adaptive`
- `Kernel.test_variable_box`
- `Kernel.test_variable_selection`

## [test_curved_edit.py](../tests/test_curved_edit.py) · 7

- `EditKernel.test_after_extrusion`
- `EditKernel.test_edge`
- `EditKernel.test_face_rotate`
- `EditKernel.test_proportional`
- `EditKernel.test_rigid_translation`
- `EditKernel.test_scale`
- `EditKernel.test_vertex`

## [test_curved_extrusion.py](../tests/test_curved_extrusion.py) · 3

- `ExtrusionKernel.test_cube`
- `ExtrusionKernel.test_repeated`
- `ExtrusionKernel.test_taper`

## [test_curved_extrusion_volume.py](../tests/test_curved_extrusion_volume.py) · 2

- `Kernel.test_lower_cap_after_two_twists`
- `Kernel.test_real_intersection_rejected`

## [test_curved_local.py](../tests/test_curved_local.py) · 9

- `Kernel.test_bspline`
- `Kernel.test_extrude`
- `Kernel.test_hole_prepare`
- `Kernel.test_inset`
- `Kernel.test_inset_area_disagreement`
- `Kernel.test_inset_bounds_disagreement`
- `Kernel.test_reject_breakthrough`
- `Kernel.test_reject_large_patch`
- `Kernel.test_segmented_neighbour`

## [test_curved_twist.py](../tests/test_curved_twist.py) · 7

- `Kernel.test_deformed_curved_face`
- `Kernel.test_extrusion_and_edit`
- `Kernel.test_fixed_faces_and_third_twist`
- `Kernel.test_followup_edit_and_extrude`
- `Kernel.test_partial`
- `Kernel.test_second_twist`
- `Math.test_knot_grid`

## [test_cylinder_smooth.py](../tests/test_cylinder_smooth.py) · 6

- `Kernel.test_cap_quad_move_scale`
- `Kernel.test_dispatch_guards`
- `Kernel.test_half_and_short`
- `Kernel.test_rotated`
- `Kernel.test_round_full`
- `Kernel.test_round_reedit`

## [test_deviation.py](../tests/test_deviation.py) · 9

- `Kernel.test_adapted_region`
- `Kernel.test_budget`
- `Kernel.test_identity`
- `Kernel.test_interior_distance_not_zero`
- `Kernel.test_invalid_distance`
- `Kernel.test_outside_distance`
- `Kernel.test_rescue_missed_extremum`
- `Kernel.test_simplified_surface`
- `Kernel.test_trimmed_region`

## [test_fillet_edit.py](../tests/test_fillet_edit.py) · 1

- `MatchTests.test_real_occ_arc`

## [test_general_edit.py](../tests/test_general_edit.py) · 12

- `Kernel.test_bent_pipe`
- `Kernel.test_cylinder_cap`
- `Kernel.test_cylinder_node`
- `Kernel.test_cylinder_ring_scale`
- `Kernel.test_face_rotate_reedit`
- `Kernel.test_identity`
- `Kernel.test_loft`
- `Kernel.test_nonplanar_four_edge_cap`
- `Kernel.test_organic`
- `Kernel.test_proportional_rotate`
- `Kernel.test_reject_unsplit`
- `Kernel.test_tube`

## [test_general_modifier.py](../tests/test_general_modifier.py) · 4

- `Kernel.test_box_twist`
- `Kernel.test_cylinder_ring`
- `Kernel.test_cylinder_twist_taper`
- `Kernel.test_user_sweep_modifier`

## [test_gizmo.py](../tests/test_gizmo.py) · 2

- `KernelTests.test_interpolated_drag_kernel`
- `KernelTests.test_pole_drag_kernel`

## [test_hole_edit.py](../tests/test_hole_edit.py) · 14

- `Kernel.test_blind`
- `Kernel.test_edge`
- `Kernel.test_external`
- `Kernel.test_internal_collision`
- `Kernel.test_move`
- `Kernel.test_move_resize`
- `Kernel.test_noop`
- `Kernel.test_outside`
- `Kernel.test_overlap`
- `Kernel.test_repeat`
- `Kernel.test_resize`
- `Kernel.test_shrink`
- `Kernel.test_torsioned`
- `Kernel.test_touch`

## [test_hollow.py](../tests/test_hollow.py) · 13

- `HollowOCC.test_annular_area_and_order`
- `HollowOCC.test_constant_tube`
- `HollowOCC.test_curved_tube`
- `HollowOCC.test_different_hole_counts`
- `HollowOCC.test_disconnected_rejected`
- `HollowOCC.test_eccentric_centroid`
- `HollowOCC.test_mixed_contours`
- `HollowOCC.test_nested_island_rejected`
- `HollowOCC.test_surface_rejected`
- `HollowOCC.test_taper`
- `HollowOCC.test_touching_rejected`
- `HollowOCC.test_two_channels`
- `HollowOCC.test_two_holes_sorted`

## [test_inset.py](../tests/test_inset.py) · 10

- `Kernel.test_analytic_surfaces_preserved`
- `Kernel.test_bottom`
- `Kernel.test_excessive_depth`
- `Kernel.test_full_face_rejected`
- `Kernel.test_hexagon`
- `Kernel.test_inset_cube`
- `Kernel.test_internal_hole_rejected`
- `Kernel.test_positive_after_inset`
- `Kernel.test_recess_cube`
- `Kernel.test_repeated`

## [test_interpolation.py](../tests/test_interpolation.py) · 7

- `KernelTests.test_auto`
- `KernelTests.test_manual_both`
- `KernelTests.test_moved_nodes`
- `KernelTests.test_segment_both`
- `KernelTests.test_single_end`
- `KernelTests.test_single_start`
- `KernelTests.test_three`

## [test_local_twist.py](../tests/test_local_twist.py) · 7

- `ExtraLocalKernel.test_180`
- `ExtraLocalKernel.test_multi_ring`
- `ExtraLocalKernel.test_oblique_cap`
- `LocalKernel.test_cube`
- `LocalKernel.test_deformed`
- `LocalKernel.test_local`
- `LocalKernel.test_taper`

## [test_offset_inset.py](../tests/test_offset_inset.py) · 3

- `Kernel.test_bad_margin`
- `Kernel.test_excess`
- `Kernel.test_sector`

## [test_offset_recovery_02622.py](../tests/test_offset_recovery_02622.py) · 3

- `Recovery.test_invalid_baseline_still_rejected`
- `Recovery.test_mixed_error_still_rejected`
- `Recovery.test_recovery_with_simulated_source_diagnostic`

## [test_offset_recovery_02623.py](../tests/test_offset_recovery_02623.py) · 3

- `OffsetRegression.test_synthetic_spherical_offset`
- `OffsetRegression.test_user_closed_shell`
- `OffsetRegression.test_user_mouse_invalid_pcurves`

## [test_paint_events.py](../tests/test_paint_events.py) · 1

- `OCCIdentity.test_copy_identity`

## [test_planarity.py](../tests/test_planarity.py) · 5

- `PlanarityKernelTests.test_cube_corner`
- `PlanarityKernelTests.test_locked`
- `PlanarityKernelTests.test_oblique`
- `PlanarityKernelTests.test_pentagon`
- `PlanarityKernelTests.test_restore`

## [test_pole_tangents.py](../tests/test_pole_tangents.py) · 5

- `KernelTests.test_degree_five`
- `KernelTests.test_degree_four`
- `KernelTests.test_degree_three`
- `KernelTests.test_degree_two`
- `KernelTests.test_three`

## [test_polygon_subdivide.py](../tests/test_polygon_subdivide.py) · 5

- `RadialKernel.test_hex`
- `RadialKernel.test_partial`
- `RadialKernel.test_pent`
- `RadialKernel.test_triangle`
- `RadialKernel.test_vertical`

## [test_prepare.py](../tests/test_prepare.py) · 3

- `Kernel.test_box_unchanged`
- `Kernel.test_cylinder_unchanged`
- `Kernel.test_exact_user_shape`

## [test_profile.py](../tests/test_profile.py) · 5

- `KernelTests.test_arc`
- `KernelTests.test_chain`
- `KernelTests.test_reverse`
- `KernelTests.test_spatial_line`
- `KernelTests.test_spline`

## [test_profile_anchor.py](../tests/test_profile_anchor.py) · 1

- `AreaTests.test_triangle_centroid`

## [test_reconstruct.py](../tests/test_reconstruct.py) · 12

- `Kernel.test_dense_local_exact`
- `Kernel.test_exact_cylinder`
- `Kernel.test_exact_four_cylinder`
- `Kernel.test_exact_plane`
- `Kernel.test_fit_curved_deformed`
- `Kernel.test_fit_deformed`
- `Kernel.test_loft_high_degree`
- `Kernel.test_rational_successive`
- `Kernel.test_refined_cylinder`
- `Kernel.test_reject_corner`
- `Kernel.test_reject_disconnected`
- `Kernel.test_reject_equal_volume_different_solid`

## [test_reconstruct_crease.py](../tests/test_reconstruct_crease.py) · 3

- `Kernel.test_default_and_opt_in_crease`
- `Kernel.test_dense_selection_index`
- `Kernel.test_strong_crease_rejected_even_opt_in`

## [test_reconstruct_diagnostic.py](../tests/test_reconstruct_diagnostic.py) · 1

- `Retry.test_retry_after_first_volume_rejection`

## [test_reconstruct_grid.py](../tests/test_reconstruct_grid.py) · 10

- `Grid.test_crease_protection`
- `Grid.test_cylinder_nurbs_3x3`
- `Grid.test_cylinder_nurbs_strip`
- `Grid.test_deformed_2x2`
- `Grid.test_incomplete`
- `Grid.test_local_grid_single_validation`
- `Grid.test_periodic_ring_exact_fallback`
- `Grid.test_plane_3x3`
- `Grid.test_uniform_axis_breaks`
- `Grid.test_uniform_fallback_covers_all_cells`

## [test_reconstruct_irregular.py](../tests/test_reconstruct_irregular.py) · 7

- `IrregularCAD.test_cross_plane`
- `IrregularCAD.test_curved_l`
- `IrregularCAD.test_hole_rejected`
- `IrregularCAD.test_incorrect_trim_rejected`
- `IrregularCAD.test_l_plane`
- `IrregularCAD.test_reverse_selection`
- `IrregularCAD.test_stair_plane`

## [test_reconstruct_neighbors.py](../tests/test_reconstruct_neighbors.py) · 4

- `Neighbors.test_curved_strip`
- `Neighbors.test_mild_creases_move_neighbor`
- `Neighbors.test_no_strip_fallback`
- `Neighbors.test_plane_strip`

## [test_reconstruct_organic.py](../tests/test_reconstruct_organic.py) · 4

- `Organic.test_compact_plane`
- `Organic.test_excess_tolerance_rejected`
- `Organic.test_invalid_budget`
- `Organic.test_pair_deformed`

## [test_reconstruct_refinement.py](../tests/test_reconstruct_refinement.py) · 2

- `Exported.test_grip_fixed_boundary_still_rejected`
- `Exported.test_new_organic_cube`

## [test_reconstruct_rim.py](../tests/test_reconstruct_rim.py) · 1

- `Kernel.test_smooth_geometry_different_parameter_speeds`

## [test_reconstruct_shared_support.py](../tests/test_reconstruct_shared_support.py) · 3

- `Shared.test_external_diagnostic`
- `Shared.test_nonidentical_rejected`
- `Shared.test_shared_four`

## [test_reconstruct_successive_organic.py](../tests/test_reconstruct_successive_organic.py) · 1

- `Successive.test_area_false_negative_reconstruction`

## [test_reconstruct_volume.py](../tests/test_reconstruct_volume.py) · 4

- `Kernel.test_exported_cube`
- `Kernel.test_exported_grip`
- `Kernel.test_local_flux_accepts_identical`
- `Kernel.test_local_flux_rejects_real_change`

## [test_region.py](../tests/test_region.py) · 8

- `RegionAnalyticSplit.test_solid_cylinder`
- `RegionAnalyticSplit.test_tube`
- `RegionAnalyticSplit.test_tube_nonzero_rejected`
- `RegionKernel.test_cut_through_hole`
- `RegionKernel.test_cuts`
- `RegionKernel.test_rect_box`
- `RegionKernel.test_reverse`
- `RegionKernel.test_twist90`

## [test_release_02613.py](../tests/test_release_02613.py) · 2

- `OpenKernel.test_offset_face_repeated_vertex_edit`
- `OpenKernel.test_partial_planarity_mixed_solid`

## [test_release_02614.py](../tests/test_release_02614.py) · 2

- `Kernel.test_filled_cylindrical_offset`
- `Kernel.test_trimmed_curved_quad`

## [test_release_02616.py](../tests/test_release_02616.py) · 4

- `Kernel.test_collapse_shared_edge_and_bop`
- `Kernel.test_move_subdivision_edge_to_corner`
- `Kernel.test_nonadjacent_and_other_collision_rejected`
- `Kernel.test_planarity_opt_in`

## [test_release_02617.py](../tests/test_release_02617.py) · 6

- `MultiCollapse.test_entire_box_collapse_rejected`
- `MultiCollapse.test_face_snap_direct_and_planarity`
- `MultiCollapse.test_face_snap_feedback`
- `MultiCollapse.test_nonconnected_secondary_rejected`
- `MultiCollapse.test_three_node_cluster_rejected`
- `MultiCollapse.test_unrelated_collision_rejected`

## [test_release_02618.py](../tests/test_release_02618.py) · 2

- `AxialReference.test_reference_not_a_weld_target_and_subdivided_wall`
- `AxialReference.test_unrelated_reference_without_collision_not_a_merge`

## [test_release_02620.py](../tests/test_release_02620.py) · 4

- `Kernel.test_four_columns`
- `Kernel.test_reverse_stack`
- `Kernel.test_user_block`
- `Kernel.test_user_columns`

## [test_sewing_compat.py](../tests/test_sewing_compat.py) · 7

- `BoundaryCompatibility.test_external_segmented_faces`
- `SewingCompat.test_budget`
- `SewingCompat.test_cleanup_on_error`
- `SewingCompat.test_fast_path`
- `SewingCompat.test_native_fallback`
- `SewingCompat.test_real_diagnostic`
- `SewingCompat.test_reject_gap_beyond_margin`

## [test_simplify_many.py](../tests/test_simplify_many.py) · 5

- `Batch.test_batch_and_validation_counts`
- `Batch.test_disconnected_only_for_selection_panel`
- `Batch.test_invalid_selection`
- `Batch.test_reject_combined`
- `Batch.test_skip_unsupported`

## [test_simplify_surface.py](../tests/test_simplify_surface.py) · 6

- `Simplify.test_compact`
- `Simplify.test_curved_degree_reduction`
- `Simplify.test_native`
- `Simplify.test_no_reduction`
- `Simplify.test_rim_reject`
- `Simplify.test_selection_reject`

## [test_smooth_edit.py](../tests/test_smooth_edit.py) · 5

- `Kernel.test_cylinder`
- `Kernel.test_dense_sweep_field`
- `Kernel.test_trimmed_caps_stay_fixed`
- `Kernel.test_user_saved_ring_scale`
- `Kernel.test_user_sweep`

## [test_smooth_local.py](../tests/test_smooth_local.py) · 11

- `Kernel.test_bspline`
- `Kernel.test_depression`
- `Kernel.test_high_degree`
- `Kernel.test_invalid`
- `Kernel.test_nonuniform_polynomial`
- `Kernel.test_rational_cylinder`
- `Kernel.test_reedit`
- `Kernel.test_reedit_smooth`
- `Kernel.test_relief`
- `Kernel.test_segmented`
- `Kernel.test_wide_plateau`

## [test_solid.py](../tests/test_solid.py) · 8

- `KernelTests.test_cube`
- `KernelTests.test_lift_corner`
- `KernelTests.test_pull_corner`
- `KernelTests.test_reedit_restore`
- `KernelTests.test_rotate_top`
- `KernelTests.test_scale_top`
- `KernelTests.test_tetra`
- `KernelTests.test_top_face`

## [test_solid_mixed_edit.py](../tests/test_solid_mixed_edit.py) · 6

- `MixedKernelTests.test_extrude_adjacent`
- `MixedKernelTests.test_extrude_base`
- `MixedKernelTests.test_extrude_rotated`
- `MixedKernelTests.test_partial_edge`
- `MixedKernelTests.test_partial_vertex`
- `MixedKernelTests.test_reedit_extrusion`

## [test_solid_ruled.py](../tests/test_solid_ruled.py) · 8

- `RuledKernelTests.test_lift`
- `RuledKernelTests.test_mode_switch`
- `RuledKernelTests.test_restore`
- `RuledKernelTests.test_rot15`
- `RuledKernelTests.test_rot45`
- `RuledKernelTests.test_rot90`
- `RuledKernelTests.test_rot_negative`
- `RuledKernelTests.test_xyz`

## [test_solid_selection_extrude.py](../tests/test_solid_selection_extrude.py) · 7

- `ExtrudeKernelTests.test_bottom`
- `ExtrudeKernelTests.test_outward_flare`
- `ExtrudeKernelTests.test_reedit`
- `ExtrudeKernelTests.test_repeat`
- `ExtrudeKernelTests.test_side`
- `ExtrudeKernelTests.test_straight`
- `ExtrudeKernelTests.test_taper`

## [test_solid_twist.py](../tests/test_solid_twist.py) · 12

- `TwistKernelTests.test_180`
- `TwistKernelTests.test_360`
- `TwistKernelTests.test_720`
- `TwistKernelTests.test_90`
- `TwistKernelTests.test_corrected_15`
- `TwistKernelTests.test_corrected_non_integer_angle`
- `TwistKernelTests.test_corrected_small_angle`
- `TwistKernelTests.test_corrected_zero`
- `TwistKernelTests.test_legacy_reproduces_eight_c0_errors`
- `TwistKernelTests.test_negative`
- `TwistKernelTests.test_pentagon`
- `TwistKernelTests.test_reverse`

## [test_subdivide.py](../tests/test_subdivide.py) · 8

- `Kernel.test_after_curved_edit`
- `Kernel.test_extrude_subdivided_face`
- `Kernel.test_planar_edge`
- `Kernel.test_planar_face`
- `Kernel.test_repeat_curved`
- `Kernel.test_ruled`
- `Kernel.test_twisted_cap`
- `Kernel.test_twisted_side`

## [test_sweep.py](../tests/test_sweep.py) · 13

- `KernelTests.test_arc`
- `KernelTests.test_arc_mixed`
- `KernelTests.test_circle_to_rectangle`
- `KernelTests.test_constant`
- `KernelTests.test_mixed_shell`
- `KernelTests.test_offset_three_sections`
- `KernelTests.test_rectangle_roll`
- `KernelTests.test_rectangle_to_circle`
- `KernelTests.test_reverse`
- `KernelTests.test_shell`
- `KernelTests.test_taper`
- `KernelTests.test_three_mixed_sections`
- `KernelTests.test_triangle_to_hexagon`

## [test_sweep_advanced.py](../tests/test_sweep_advanced.py) · 8

- `RealGeometry.test_bad_mapping_rejected_before_kernel`
- `RealGeometry.test_binormal_curved`
- `RealGeometry.test_binormal_rectangular_straight`
- `RealGeometry.test_guide_hollow`
- `RealGeometry.test_guide_multisection`
- `RealGeometry.test_guide_rectangular_straight`
- `RealGeometry.test_guide_rotates_section`
- `RealGeometry.test_manual_channels_preserve_volume`

## [test_sweep_frames.py](../tests/test_sweep_frames.py) · 6

- `LoftOCC.test_180`
- `LoftOCC.test_720`
- `LoftOCC.test_90`
- `LoftOCC.test_guide_half_turn`
- `LoftOCC.test_guide_line`
- `LoftOCC.test_suggested_bspline_guide`

## [test_tube.py](../tests/test_tube.py) · 5

- `TubeKernel.test_append`
- `TubeKernel.test_bend90`
- `TubeKernel.test_scale`
- `TubeKernel.test_solid`
- `TubeKernel.test_straight`

## [test_tube_gizmo.py](../tests/test_tube_gizmo.py) · 2

- `TubeGizmoKernel.test_auto_and_scale`
- `TubeGizmoKernel.test_loft_ring_arcs`

## [test_uv_general.py](../tests/test_uv_general.py) · 12

- `Kernel.test_all_organic`
- `Kernel.test_cone`
- `Kernel.test_cube`
- `Kernel.test_cylinder`
- `Kernel.test_exact_organic`
- `Kernel.test_limit`
- `Kernel.test_loft`
- `Kernel.test_pipe`
- `Kernel.test_single_organic`
- `Kernel.test_sphere`
- `Kernel.test_tube`
- `Kernel.test_tube_caps`

## [test_uv_planarity_02612.py](../tests/test_uv_planarity_02612.py) · 1

- `Kernel.test_concave_L_exact_planar`

## [test_uv_smooth.py](../tests/test_uv_smooth.py) · 9

- `Kernel.test_box_full`
- `Kernel.test_box_protected`
- `Kernel.test_cylinder_duplicate_endpoints`
- `Kernel.test_cylinder_relax_reedit`
- `Kernel.test_invalid`
- `Kernel.test_manual`
- `Kernel.test_multiple_manual_high_intensity`
- `Kernel.test_orthogonal_l`
- `Kernel.test_zero`
