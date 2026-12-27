"""Protected axial mesh region, sharing the existing mesh twist panel."""
import numpy as np
import FreeCADGui as Gui
from pivy import coin
from freeform_tools_axial_controls import AxialControls,COLORS
from freeform_tools_i18n import text as tr
from freeform_tools_mesh_twist import MeshTwistPanel
from freeform_tools_mesh_axial import mesh_frame
from freeform_tools_mesh_region_core import region_field,deform_region
from freeform_tools_mesh_ffd import edge_data


class MeshRegionPanel(MeshTwistPanel):
    transaction_name='FreeForm Tools 3D: protected mesh region'
    result_name='FFT3DMeshProtectedRegion'
    result_label='Secciones axiales'
    method='Protected mesh region 0.29.47'

    def __init__(self,obj):
        super().__init__(obj)
        self.form.setWindowTitle(tr('Secciones axiales y torsión de malla'))
        self.view=Gui.activeDocument().activeView()
        self.angle.setRange(-180.,180.)
        self.axis.setCurrentIndex(int(np.argmax(np.ptp(self.points,axis=0))))
        controls=self.form.layout().itemAt(0).layout()
        bounds=tuple(zip(self.points.min(axis=0).tolist(),self.points.max(axis=0).tolist()))
        self.sections=AxialControls(self,controls,('Primer corte','Segundo corte'),(30.,70.),
                                    self.section_frame,bounds,(.01,99.99))
        self.reverse.setText(tr('Girar extremo de coordenada menor'))
        self.axis.currentIndexChanged.connect(self.sections.reset_drag)

    def activate(self):
        self.sections.activate()
        super().activate()

    def section_frame(self):
        return mesh_frame(self.points,self.axis.currentIndex(),False)

    def field(self):
        lo,hi=self.sections.values()
        f=region_field(self.points,self.axis.currentIndex(),lo,hi,self.angle.value(),self.reverse.isChecked())
        self.span.setText(tr('Extremos protegidos. Tramo central: %.4f mm. Giro 0°: solo crear cortes.')%
                          ((hi-lo)*f.length/100.))
        return f

    def key(self):
        return (*super().key(),*self.sections.values())

    def operation_needed(self,field):
        return True

    def deform(self,field,tolerance):
        return deform_region(self.points,self.faces,field,tolerance)

    def display(self,p,f,field):
        super().display(p,f,field)
        # Actual section edges, not just rectangular handle frames. Include
        # only edges separating triangles on opposite sides of the plane.
        axis=self.axis.currentIndex()
        _,e,inv,_=edge_data(f)
        coords=coin.SoCoordinate3();coords.point.setValues(0,len(p),list(map(tuple,p.tolist())))
        group=coin.SoSeparator();self.overlay.addChild(group);group.addChild(coords)
        light=coin.SoLightModel();light.model.setValue(coin.SoLightModel.BASE_COLOR);group.addChild(light)
        width=coin.SoDrawStyle();width.lineWidth.setValue(2.5);group.addChild(width)
        base,direction,length=self.section_frame()
        # Native FreeCAD mesh stores single precision, hence a scale-aware
        # display-only allowance. This is not a geometry or welding tolerance.
        eps=4*np.finfo(np.float32).eps*max(1.,float(np.max(np.abs(p[:,axis]))))
        for percent,color in zip(self.sections.values(),COLORS):
            level=base[axis]+length*percent/100.
            z=p[:,axis]-level
            candidate=np.all(np.abs(z[e])<=eps,axis=1)
            if not candidate.any():continue
            # Exclude original edges inside coplanar faces at this level.
            sides=np.sign(np.where(np.abs(z[f])<=eps,0.,z[f]).sum(axis=1))
            plus=np.bincount(inv.ravel(),weights=np.repeat(sides>0,3),minlength=len(e))
            minus=np.bincount(inv.ravel(),weights=np.repeat(sides<0,3),minlength=len(e))
            lines=e[candidate&(plus>0)&(minus>0)]
            if not len(lines):continue
            layer=coin.SoSeparator();group.addChild(layer)
            material=coin.SoMaterial();material.diffuseColor.setValue(*color);layer.addChild(material)
            node=coin.SoIndexedLineSet();ix=np.column_stack((lines,np.full(len(lines),-1,dtype=np.int64))).ravel().tolist()
            node.coordIndex.setValues(0,len(ix),ix);layer.addChild(node)

    def redraw(self,*args):
        if self.closed or self.overlay is None:return
        try:self.sections.draw()
        except Exception as exc:self.status.setText(str(exc))
        super().redraw(*args)

    def calculate(self):
        self.sections.commit()
        return super().calculate()

    def cleanup(self):
        self.sections.cleanup()
        super().cleanup()
