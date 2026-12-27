from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import os
import sys
import importlib
import FreeCADGui as Gui

class FreeFormTools3DWorkbench(Gui.Workbench):
    MenuText = 'FreeForm Tools 3D'
    ToolTip = _fftr('Edición espacial de vértices')
    Icon = os.path.join(os.path.dirname(__file__), 'Resources', 'icons', 'freeform_tools3d.svg')

    def Initialize(self):
        folder=os.path.realpath(os.path.dirname(__file__))
        if not sys.path or os.path.normcase(os.path.realpath(sys.path[0]))!=os.path.normcase(folder):
            sys.path.insert(0,folder)
        importlib.invalidate_caches()
        import freeform_tools_commands
        import freeform_tools_create
        import freeform_tools_edit
        import freeform_tools_align
        import freeform_tools_length
        import freeform_tools_spline
        import freeform_tools_interpolation
        import freeform_tools_tangent_gizmo
        import freeform_tools_fillet
        import freeform_tools_profile
        import freeform_tools_sweep
        import freeform_tools_solid
        import freeform_tools_bend
        import freeform_tools_solid_twist
        import freeform_tools_local_twist
        import freeform_tools_solid_extrude
        import freeform_tools_subdivide
        import freeform_tools_paint
        import freeform_tools_region
        import freeform_tools_inset
        import freeform_tools_cut
        import freeform_tools_cage
        import freeform_tools_mesh_edit
        import freeform_tools_brep_panel
        import freeform_tools_prepare
        import freeform_tools_uv_panel
        import freeform_tools_standalone
        import freeform_tools_face_copy
        import freeform_tools_offset
        import freeform_tools_crease
        import freeform_tools_reconstruct
        from freeform_tools_session import install
        install()
        from freeform_tools_toolbar import register_groups
        register_groups()
        commands = ['FFT3D_CreateWire', 'FFT3D_FromSketch', 'FFT3D_AddVertex', 'FFT3D_RemoveVertex', 'FFT3D_DrawSpline', 'FFT3D_LinkSpline', 'FFT3D_DrawInterpolated', 'FFT3D_LinkInterpolated', 'FFT3D_Tangents', 'FFT3D_TangentGizmo', 'FFT3D_TogglePoles', 'FFT3D_MoveVertex', 'FFT3D_RotateVertex', 'FFT3D_ScaleVertex', 'FFT3D_AlignHorizontal', 'FFT3D_AlignVertical', 'FFT3D_EdgeLength', 'FFT3D_Fillet', 'FFT3D_FilletControl', 'FFT3D_PathProfile', 'FFT3D_ComplexSweep', 'FFT3D_SolidVertex', 'FFT3D_PaintSelect', 'FFT3D_DeformationCage', 'FFT3D_MeshVertexEdit', 'FFT3D_MeshToBRep', 'FFT3D_SolidTwist', 'FFT3D_LocalTwist', 'FFT3D_ProtectedRegion', 'FFT3D_Bend', 'FFT3D_SubdivideSolid', 'FFT3D_SubdivideUV', 'FFT3D_Inset', 'FFT3D_Cut', 'FFT3D_SolidExtrude', 'FFT3D_CreaseSmooth', 'FFT3D_ReconstructFaces', 'FFT3D_CopyFaces', 'FFT3D_Offset3D', 'FFT3D_StandaloneCopy', 'FFT3D_PrepareCAD']
        self.appendToolbar('FreeForm Tools 3D', ['FFT3D_GroupWire','FFT3D_GroupSpline','FFT3D_GroupInterpolation','FFT3D_GroupTransform','FFT3D_GroupAlign','FFT3D_GroupFillet','FFT3D_PathProfile','FFT3D_ComplexSweep','Separator','FFT3D_SolidVertex','FFT3D_PaintSelect','FFT3D_DeformationCage','FFT3D_MeshVertexEdit','FFT3D_GroupTwist','FFT3D_ProtectedRegion', 'FFT3D_Bend','FFT3D_GroupSubdivision','FFT3D_Inset','FFT3D_Cut','FFT3D_SolidExtrude','FFT3D_CreaseSmooth','FFT3D_ReconstructFaces', 'FFT3D_CopyFaces','FFT3D_Offset3D','FFT3D_StandaloneCopy','FFT3D_PrepareCAD', 'FFT3D_MeshToBRep'])
        self.appendMenu('FreeForm Tools 3D', commands)

    def GetClassName(self):
        return 'Gui::PythonWorkbench'

def register():
    if 'FreeFormTools3DWorkbench' not in Gui.listWorkbenches():
        Gui.addWorkbench(FreeFormTools3DWorkbench())
