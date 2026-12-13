"""Native FreeCAD dropdown groups; original commands/accelerators unchanged."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import os
import FreeCADGui as Gui
from freeform_tools_commands import ICONS

GROUPS=(
 ('FFT3D_GroupWire','Polilíneas','create.svg',('FFT3D_CreateWire','FFT3D_FromSketch','FFT3D_AddVertex','FFT3D_RemoveVertex')),
 ('FFT3D_GroupSpline','B-splines','spline.svg',('FFT3D_DrawSpline','FFT3D_LinkSpline','FFT3D_TogglePoles')),
 ('FFT3D_GroupInterpolation','Curvas interpoladas y tangencias','interp_draw.svg',('FFT3D_DrawInterpolated','FFT3D_LinkInterpolated','FFT3D_Tangents','FFT3D_TangentGizmo')),
 ('FFT3D_GroupTransform','Mover, girar y escalar','vertex.svg',('FFT3D_MoveVertex','FFT3D_RotateVertex','FFT3D_ScaleVertex')),
 ('FFT3D_GroupAlign','Alineación y longitud','align_horizontal.svg',('FFT3D_AlignHorizontal','FFT3D_AlignVertical','FFT3D_EdgeLength')),
 ('FFT3D_GroupFillet','Redondeos de trayectorias','fillet.svg',('FFT3D_Fillet','FFT3D_FilletControl')),
 ('FFT3D_GroupTwist','Torsiones','solidtwist.svg',('FFT3D_SolidTwist','FFT3D_LocalTwist')),
 ('FFT3D_GroupSubdivision','Subdivisiones','subdivide.svg',('FFT3D_SubdivideSolid','FFT3D_SubdivideUV')),
)
class CommandGroup:
    def __init__(self,title,icon,commands):self.title=title;self.icon=icon;self.commands=commands
    def GetCommands(self):return self.commands
    def GetDefaultCommand(self):return 0
    def GetResources(self):return {'MenuText':_fftr(self.title),'ToolTip':_fftr(self.title),'Pixmap':os.path.join(ICONS,self.icon),'DropDownMenu':True,'Exclusive':False}
    def IsActive(self):
        import FreeCAD as App
        import freeform_tools_commands as common
        return common.SESSION is None and App.ActiveDocument is not None

def register_groups():
    for name,title,icon,commands in GROUPS:Gui.addCommand(name,CommandGroup(title,icon,commands))
