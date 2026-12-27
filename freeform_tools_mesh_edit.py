"""Direct indexed mesh element editor. Independent result; original remains intact."""
from freeform_tools_object_label import source_label
import math,os,traceback
import numpy as np
import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin
import freeform_tools_commands as common
from freeform_tools_commands import QtWidgets,MovePanel,vec,tup,COLORS,message,report
from freeform_tools_i18n import text as tr, texts
from freeform_tools_cage import CagePanel,_MeshNoRestrictions
from freeform_tools_gizmo_math import AXES,ring_points,ring_hit,radial,signed_increment,scale_factor
from freeform_tools_math import axis_parameter,segment_distance
from freeform_tools_gizmo import cube
from freeform_tools_mesh_edit_core import influence,front_facet
from freeform_tools_mesh_transform_stage import TransformStage,neutral,reference_ids,mirror_weights
from freeform_tools_mesh_geodesic import SurfaceGraph
from freeform_tools_mesh_elements import Elements,nearest_edge
from freeform_tools_mesh_contours import ContourIndex,combine_selection,nearest_candidate,geometric_section
from freeform_tools_mesh_gizmo_view import screen_scale
from freeform_tools_mesh_section_insert import insert_section
from freeform_tools_mesh_section_preview import preview_section,plane_frame,slider_level,level_slider
from freeform_tools_mesh_ffd import MAX_FACES
from freeform_tools_mesh_smoothing import LocalSmoother
from freeform_tools_mesh_brush import BrushStroke
from freeform_tools_mesh_direct_adaptive import refine_transform
from PySide import QtCore
from freeform_tools_mesh_selection import box_hits,brush_hits,Visibility,MirrorIndex,camera_coordinates,mirror_tolerance
from freeform_tools_mesh_ffd import validate
from types import SimpleNamespace
from freeform_tools_mesh_cad import is_mesh,source_arrays,signature,verified_native


class MeshEditPanel:
    color=MovePanel.color;line=MovePanel.line;sphere=MovePanel.sphere
    draw_move_gizmo=MovePanel.draw_move_gizmo;getStandardButtons=MovePanel.getStandardButtons
    ray=CagePanel.ray
    def __init__(self,obj,field,source_signature):
        self.obj=obj;self.doc=obj.Document;self.mesh_field=field;self.source_signature=source_signature
        self.initial=field.points.copy();self.points=self.initial.copy();self.faces=field.faces;self.initial_faces=self.faces;self.ids=[];self.element_ids=[];self.elements=Elements(self.faces,len(self.points))
        self.mesh_mode=True;self.mesh_overlay=None;self.mesh_committed=False;self.mesh_hidden=False;self.mesh_visibility=bool(obj.ViewObject.Visibility)
        self.view=Gui.activeDocument().activeView();self.root=self.view.getSceneGraph();self.overlay=None;self.cursor_overlay=None;self.gizmo_overlay=None;self.gizmo_timer=None;self.gizmo_view_key=None;self.callbacks=[];self.closed=False;self.loading=False;self.drag=None;self.box_start=None
        self.stroke=[];self.screen_cache=None;self.mirror_cache=None;self.specular_index=None;self.surface_graph=None;self.contour_cache=None;self.restrictions=_MeshNoRestrictions();self.history=[];self.cache=None;self.revision=0;self.preview_revision=-1;self.validated_cache=None;self.stage=None;self.syncing_fields=False
        self.form=QtWidgets.QWidget();self.form.setWindowTitle(tr('Edición directa de malla'));outer=QtWidgets.QVBoxLayout(self.form);self.editor_panel=QtWidgets.QWidget();outer.addWidget(self.editor_panel);layout=QtWidgets.QVBoxLayout(self.editor_panel);layout.setContentsMargins(0,0,0,0)
        self.section_active=False;self.section_overlay=None;self.section_result=None;self.section_handle=None;self.section_view_key=None;self.section_sync=False
        self.count=QtWidgets.QLabel();layout.addWidget(self.count)
        self.selection_feedback=QtWidgets.QLabel();self.selection_feedback.setWordWrap(True);layout.addWidget(self.selection_feedback)
        self.brush_active=False;self.brush_stroke=None
        self.tabs=QtWidgets.QTabWidget();layout.addWidget(self.tabs)
        selection_page=QtWidgets.QWidget();transform_page=QtWidgets.QWidget();smooth_page=QtWidgets.QWidget()
        self.tabs.addTab(selection_page,tr('Selección'));self.tabs.addTab(transform_page,tr('Transformar'));self.tabs.addTab(smooth_page,tr('Suavizado'))
        sel_layout=QtWidgets.QVBoxLayout(selection_page);transform_layout=QtWidgets.QVBoxLayout(transform_page);smooth_layout=QtWidgets.QVBoxLayout(smooth_page)
        for page_layout in (sel_layout,transform_layout,smooth_layout):page_layout.setContentsMargins(4,4,4,4)
        hint=QtWidgets.QLabel(tr('Clic: selecciona un elemento visible. Ctrl+clic añade o quita. Marco: Ctrl añade. Pincel y contorno: añade; Ctrl quita. Pasa a Transformar para usar los manejadores y los campos XYZ.'));hint.setWordWrap(True);sel_layout.addWidget(hint);hint.hide()
        self.mode=QtWidgets.QComboBox();self.mode.addItems(texts(['Mover nodos (flechas XYZ)','Girar grupo (aros XYZ)','Escalar grupo (tiradores XYZ)']));transform_layout.addWidget(self.mode)
        selection=QtWidgets.QFormLayout();self.element_mode=QtWidgets.QComboBox();self.element_mode.addItems(texts(['Vértices','Aristas','Caras triangulares']));selection.addRow(tr('Tipo de elemento'),self.element_mode);self.element_mode.currentIndexChanged.connect(self.element_mode_changed);self.selection_mode=QtWidgets.QComboBox();self.selection_mode.addItems(texts(['Clic individual','Marco rectangular','Pincel de selección','Anillo / contorno']));selection.addRow(tr('Modo de selección'),self.selection_mode)
        self.through=QtWidgets.QCheckBox(tr('Atravesar la malla'));self.through.setEnabled(False);selection.addRow(self.through)
        self.brush_radius=MovePanel.spin(3,250,25,' px',0,5.);self.brush_radius.setEnabled(False);selection.addRow(tr('Radio del pincel'),self.brush_radius);self.selection_form=selection;sel_layout.addLayout(selection);self.through.hide();self.brush_radius.hide();selection.labelForField(self.brush_radius).hide()
        self.contour_panel=QtWidgets.QWidget();cl=QtWidgets.QFormLayout(self.contour_panel);cl.setContentsMargins(0,0,0,0)
        self.contour_mode=QtWidgets.QComboBox();self.contour_mode.addItems(texts(['Aristas características','Anillo plano YZ','Anillo plano XZ','Anillo plano XY','Sección geométrica YZ','Sección geométrica XZ','Sección geométrica XY']));cl.addRow(tr('Tipo de contorno'),self.contour_mode);self.contour_mode.setToolTip(tr('Aristas características y anillos planos siguen aristas existentes. Sección geométrica selecciona la banda de aristas y vértices atravesada por un plano paralelo a YZ, XZ o XY en el punto pulsado.'))
        self.contour_angle=MovePanel.spin(1.,180.,25.,' °',1,5.);cl.addRow(tr('Ángulo mínimo entre caras'),self.contour_angle)
        self.contour_tol=MovePanel.spin(.00001,1e5,max(.00001,mirror_tolerance(self.points,self.faces)/15),' mm',5,.01);cl.addRow(tr('Tolerancia del plano'),self.contour_tol);self.contour_tol.setEnabled(False)
        self.contour_mode.currentIndexChanged.connect(lambda i:(self.contour_angle.setEnabled(i==0),self.contour_tol.setEnabled(0<i<4)))
        ch=QtWidgets.QLabel(tr('Clic para añadir un contorno; Ctrl+clic para quitarlo. La sección geométrica selecciona las aristas y vértices próximos al corte sin crear geometría. Arrastra los manipuladores directamente.'));ch.setWordWrap(True);cl.addRow(ch);ch.hide();sel_layout.addWidget(self.contour_panel);self.contour_panel.hide()
        self.insert_section_button=QtWidgets.QPushButton(tr('Insertar sección real…'));self.insert_section_button.setToolTip(tr('Inserta un anillo de aristas en cada contorno del plano, sin separar la malla.'));self.insert_section_button.clicked.connect(self.insert_real_section);cl.addRow(self.insert_section_button)
        self.selection_mode.currentIndexChanged.connect(self.selection_mode_changed)
        row=QtWidgets.QHBoxLayout()
        for label,cb in [('Todos',lambda:self.select(range(self.elements.size(self.element_mode.currentIndex())))),('Ninguno',lambda:self.select([]))]:
            b=QtWidgets.QPushButton(tr(label));b.clicked.connect(cb);row.addWidget(b)
        sel_layout.addLayout(row)
        self.symmetric=QtWidgets.QCheckBox(tr('Selección simétrica'));sel_layout.addWidget(self.symmetric)
        self.sym_panel=QtWidgets.QWidget();sym=QtWidgets.QFormLayout(self.sym_panel);sym.setContentsMargins(0,0,0,0);self.sym_axis=QtWidgets.QComboBox();self.sym_axis.addItems(texts(['YZ (normal X)','XZ (normal Y)','XY (normal Z)']));sym.addRow(tr('Plano de simetría'),self.sym_axis)
        self.sym_offset=MovePanel.spin(-1e8,1e8,float((self.points[:,0].min()+self.points[:,0].max())/2),' mm',5,.1);sym.addRow(tr('Coordenada del plano'),self.sym_offset)
        self.sym_tol=MovePanel.spin(.00001,1e5,mirror_tolerance(self.points,self.faces),' mm',5,.001);sym.addRow(tr('Tolerancia de simetría'),self.sym_tol)
        self.sym_center=QtWidgets.QPushButton(tr('Centrar plano en la malla'));sym.addRow(self.sym_center);self.sym_auto=QtWidgets.QPushButton(tr('Calcular tolerancia según la malla'));sym.addRow(self.sym_auto);self.sym_auto.clicked.connect(self.auto_tolerance);self.sym_tol.setToolTip(tr('Distancia máxima para buscar parejas reflejadas. Auméntala si la triangulación no es perfectamente simétrica.'));sel_layout.addWidget(self.sym_panel);self.sym_panel.setVisible(False);self.symmetric.toggled.connect(self.sym_panel.setVisible)
        for w in (self.sym_axis,self.sym_offset,self.sym_tol,self.sym_center,self.sym_auto):w.setEnabled(False);self.symmetric.toggled.connect(w.setEnabled)
        self.specular=QtWidgets.QCheckBox(tr('Transformación especular'));sym.addRow(self.specular);self.specular.setToolTip(tr('Refleja movimiento, giro y escala respecto al plano de simetría.'))
        self.reference_side=QtWidgets.QComboBox();self.reference_side.addItems(texts(['Lado positivo','Lado negativo']));sym.addRow(tr('Lado de referencia'),self.reference_side);self.reference_side.setEnabled(False);self.specular.toggled.connect(self.reference_side.setEnabled);self.specular.toggled.connect(self.specular_toggled);self.reference_side.currentIndexChanged.connect(self.specular_changed)
        self.sym_axis.currentIndexChanged.connect(self.center_plane);self.sym_center.clicked.connect(self.center_plane)
        self.symmetric.toggled.connect(self.symmetry_changed);self.sym_offset.valueChanged.connect(self.symmetry_changed);self.sym_tol.valueChanged.connect(self.symmetry_changed)
        self.show_vertices=QtWidgets.QCheckBox(tr('Mostrar vértices'));self.show_vertices.setChecked(True);sel_layout.addWidget(self.show_vertices)
        self.proportional=QtWidgets.QCheckBox(tr('Edición proporcional'));transform_layout.addWidget(self.proportional)
        self.proportional_panel=QtWidgets.QWidget();controls=QtWidgets.QFormLayout(self.proportional_panel);diagonal=float(np.linalg.norm(np.ptp(self.points,axis=0)))
        self.radius=MovePanel.spin(.001,1e7,max(.001,diagonal/12),' mm',3,1.);self.radius.setEnabled(False);controls.addRow(tr('Radio de influencia'),self.radius)
        self.falloff=QtWidgets.QComboBox();self.falloff.addItems(texts(['Suave','Lineal']));self.falloff.setEnabled(False);controls.addRow(tr('Curva de influencia'),self.falloff)
        self.distance_mode=QtWidgets.QComboBox();self.distance_mode.addItems(texts(['Espacial (3D)','Geodésica (sobre la malla)']));self.distance_mode.setEnabled(False);self.distance_mode.setToolTip(tr('La distancia geodésica sigue las aristas de la superficie y no salta entre paredes próximas.'));controls.addRow(tr('Tipo de distancia'),self.distance_mode);transform_layout.addWidget(self.proportional_panel);self.proportional_panel.hide();self.proportional.toggled.connect(self.proportional_panel.setVisible)
        self.proportional.toggled.connect(self.radius.setEnabled);self.proportional.toggled.connect(self.falloff.setEnabled);self.proportional.toggled.connect(self.distance_mode.setEnabled);self.distance_mode.currentIndexChanged.connect(self.influence_changed)
        num=QtWidgets.QFormLayout();self.fields=[MovePanel.spin(-1e7,1e7,0.,' mm',4,1.) for _ in range(3)]
        for a,w in zip('XYZ',self.fields):
            num.addRow(tr('Incremento '+a),w);w.setKeyboardTracking(True);w.setEnabled(False);w.valueChanged.connect(self.numeric);w.editingFinished.connect(self.finalize_refinement)
        transform_layout.addLayout(num);b=QtWidgets.QPushButton(tr('Nueva transformación'));b.setToolTip(tr('Conserva el resultado actual y pone los incrementos a su valor inicial.'));b.clicked.connect(self.new_stage);transform_layout.addWidget(b)
        note=QtWidgets.QLabel(tr('Los valores se aplican en directo respecto al inicio de la transformación.'));note.setWordWrap(True);transform_layout.addWidget(note);note.hide()
        # Automatic smoothing is next to transforms, direct brush has its own tab.
        self.auto_smooth=QtWidgets.QCheckBox(tr('Suavizar automáticamente transiciones intensas'));transform_layout.addWidget(self.auto_smooth)
        self.auto_smooth.setToolTip(tr('Conserva los elementos seleccionados. Con edición proporcional respeta el radio; sin ella puede corregir dos anillos de vecinos. No actúa con transformación especular.'))
        self.auto_panel=QtWidgets.QWidget();al=QtWidgets.QFormLayout(self.auto_panel);al.setContentsMargins(0,0,0,0);transform_layout.addWidget(self.auto_panel)
        self.smooth_strength=MovePanel.spin(1.,100.,60.,' %',0,5.);al.addRow(tr('Intensidad de suavizado'),self.smooth_strength)
        self.smooth_protect=QtWidgets.QCheckBox(tr('Proteger aristas marcadas'));self.smooth_protect.setChecked(True);al.addRow(self.smooth_protect)
        self.auto_panel.hide();self.auto_smooth.toggled.connect(self.auto_panel.setVisible)
        self.auto_feedback=QtWidgets.QLabel();self.auto_feedback.setWordWrap(True);transform_layout.addWidget(self.auto_feedback)
        self.auto_refine=QtWidgets.QCheckBox(tr('Refinar automáticamente deformaciones proporcionales'));transform_layout.addWidget(self.auto_refine)
        self.auto_refine.setToolTip(tr('Inserta vértices donde el campo de deformación se desvía de la triangulación. Se aplica al terminar el arrastre o la edición numérica. No actúa con transformación especular.'))
        self.refine_panel=QtWidgets.QWidget();rl=QtWidgets.QFormLayout(self.refine_panel);rl.setContentsMargins(0,0,0,0);transform_layout.addWidget(self.refine_panel)
        self.refine_tol=MovePanel.spin(.001,1e5,max(.005,diagonal/2000),' mm',4,.01);rl.addRow(tr('Tolerancia de refinamiento'),self.refine_tol)
        self.refine_panel.hide();self.auto_refine.toggled.connect(self.refine_panel.setVisible)
        self.refine_feedback=QtWidgets.QLabel();self.refine_feedback.setWordWrap(True);transform_layout.addWidget(self.refine_feedback)
        self.auto_refine.toggled.connect(self.refinement_changed);self.refine_tol.valueChanged.connect(self.refinement_changed)
        note=QtWidgets.QLabel(tr('Arrastra el pincel sobre la superficie visible. Cada pasada es una operación de deshacer. No necesitas seleccionar elementos.'));note.setWordWrap(True);smooth_layout.addWidget(note);note.hide()
        bl=QtWidgets.QFormLayout();self.smooth_radius=MovePanel.spin(3,250,35,' px',0,5.);bl.addRow(tr('Radio del pincel'),self.smooth_radius)
        self.brush_strength=MovePanel.spin(1.,100.,65.,' %',0,5.);bl.addRow(tr('Intensidad de suavizado'),self.brush_strength)
        self.brush_protect=QtWidgets.QCheckBox(tr('Proteger aristas marcadas'));self.brush_protect.setChecked(True);bl.addRow(self.brush_protect);smooth_layout.addLayout(bl)
        note=QtWidgets.QLabel(tr('El pincel actúa sobre la superficie visible. Desactiva la protección de aristas si impide suavizar una irregularidad. La simetría especular debe estar desactivada.'));note.setWordWrap(True);smooth_layout.addWidget(note);note.hide()
        for page_layout in (sel_layout,transform_layout,smooth_layout):page_layout.addStretch(1)
        for signal in (self.auto_smooth.toggled,self.smooth_strength.valueChanged,self.smooth_protect.toggled):signal.connect(self.quality_changed)
        self.tabs.currentChanged.connect(self.tab_changed)
        row=QtWidgets.QHBoxLayout();b=QtWidgets.QPushButton(tr('Deshacer último cambio'));b.clicked.connect(self.undo);b.setToolTip(tr('Deshacer último cambio (Ctrl+Z)'));row.addWidget(b);b=QtWidgets.QPushButton(tr('Restablecer malla'));b.setToolTip(tr('Recupera la malla al abrir esta sesión de edición. Se puede deshacer.'));b.clicked.connect(self.reset);row.addWidget(b);layout.addLayout(row)
        b=QtWidgets.QPushButton(tr('Validar malla deformada'));b.clicked.connect(self.check);layout.addWidget(b)
        self.status=QtWidgets.QLabel();self.status.setWordWrap(True);layout.addWidget(self.status)
        self.mode.currentIndexChanged.connect(self.mode_changed);self.show_vertices.toggled.connect(self.redraw)
        self.proportional.toggled.connect(self.influence_changed);self.radius.valueChanged.connect(self.influence_changed);self.falloff.currentIndexChanged.connect(self.influence_changed)
        self.status.setText(tr('Selecciona uno o varios elementos de malla.'))
        self.section_panel=QtWidgets.QWidget();outer.addWidget(self.section_panel);sl=QtWidgets.QVBoxLayout(self.section_panel);sl.setContentsMargins(0,0,0,0)
        title=QtWidgets.QLabel(tr('Insertar sección real — previsualización'));sl.addWidget(title)
        note=QtWidgets.QLabel(tr('Mueve el deslizador o la flecha del visor, o introduce la coordenada exacta. La malla no cambia hasta insertar.'));note.setWordWrap(True);sl.addWidget(note);note.hide()
        sf=QtWidgets.QFormLayout();self.section_axis=QtWidgets.QComboBox();self.section_axis.addItems(texts(['YZ (normal X)','XZ (normal Y)','XY (normal Z)']));sf.addRow(tr('Plano de sección'),self.section_axis)
        self.section_level=MovePanel.spin(-1e8,1e8,0.,' mm',6,.1);self.section_level.setKeyboardTracking(True);sf.addRow(tr('Coordenada del plano (mm)'),self.section_level);sl.addLayout(sf)
        self.section_slider=QtWidgets.QSlider(QtCore.Qt.Horizontal);self.section_slider.setRange(0,10000);sl.addWidget(self.section_slider)
        self.section_position=QtWidgets.QLabel();self.section_position.setWordWrap(True);sl.addWidget(self.section_position)
        self.section_info=QtWidgets.QLabel();self.section_info.setWordWrap(True);sl.addWidget(self.section_info)
        row=QtWidgets.QHBoxLayout();self.section_confirm=QtWidgets.QPushButton(tr('Insertar sección'));self.section_confirm.clicked.connect(self.confirm_section);row.addWidget(self.section_confirm);b=QtWidgets.QPushButton(tr('Cancelar sección'));b.clicked.connect(self.close_section);row.addWidget(b);sl.addLayout(row)
        self.section_axis.currentIndexChanged.connect(self.section_axis_changed);self.section_level.valueChanged.connect(self.section_level_changed);self.section_slider.valueChanged.connect(self.section_slider_changed)
        self.section_timer=QtCore.QTimer(self.form);self.section_timer.setSingleShot(True);self.section_timer.setInterval(35);self.section_timer.timeout.connect(self.update_section_preview);self.section_panel.hide()
    def tab_changed(self,index):
        self.cancel_area();self.end_stage();self.brush_active=index==2
        if index==1 and self.selection_mode.currentIndex() in (1,2):self.selection_mode.setCurrentIndex(0)
        self.redraw()
        if self.brush_active:self.status.setText(tr('Pincel de suavizado: arrastra sobre la superficie visible.'))
    def activate(self):
        CagePanel.setup_mesh_preview(self);self.mesh_switch.whichChild.setValue(0)
        group=self.mesh_switch.getChild(0);self.mesh_face_node=group.getChild(group.getNumChildren()-1)
        self.overlay=coin.SoSeparator();self.root.addChild(self.overlay);self.cursor_overlay=coin.SoSeparator();self.root.addChild(self.cursor_overlay)
        self.gizmo_root=coin.SoSeparator();self.gizmo_overlay=coin.SoAnnotation();self.gizmo_root.addChild(self.gizmo_overlay);self.root.addChild(self.gizmo_root)
        for event,cb in ((coin.SoMouseButtonEvent,self.mouse),(coin.SoLocation2Event,self.motion)):
            kind=event.getClassTypeId();self.callbacks.append((kind,self.view.addEventCallbackPivy(kind,cb)))
        from freeform_tools_mesh_selection_input import MeshSelectionInput
        self.box_input=MeshSelectionInput(self)
        from freeform_tools_mesh_undo_input import MeshUndoInput
        self.undo_input=MeshUndoInput(self);self.redraw()
        self.gizmo_timer=QtCore.QTimer(self.form);self.gizmo_timer.setInterval(120);self.gizmo_timer.timeout.connect(self.refresh_gizmo);self.gizmo_timer.start()
    def cleanup(self):
        self.cancel_area();self.close_section(redraw=False)
        if self.gizmo_timer is not None:self.gizmo_timer.stop();self.gizmo_timer=None
        if self.gizmo_overlay is not None:
            try:self.root.removeChild(self.gizmo_root)
            except Exception:pass
            self.gizmo_overlay=None
        if hasattr(self,'undo_input'):self.undo_input.detach()
        CagePanel.cleanup(self)
    def reject(self):self.cleanup();Gui.Control.closeDialog();return True
    def gizmo_size(self):
        initial=getattr(self,'scale',None) or max(1e-8,float(np.linalg.norm(np.ptp(self.points,axis=0)))*.15)
        try:
            right=tup(self.view.getCameraOrientation().multVec(App.Vector(1,0,0)))
            return screen_scale(lambda q:self.view.getPointOnScreen(vec(tuple(q))),tup(self.target),right,initial)
        except Exception:
            try:return MovePanel.gizmo_size(self)
            except Exception:return initial
    def refresh_gizmo(self):
        # Only redraw the lightweight gizmo on zoom/navigation, not the mesh.
        if getattr(self,'section_active',False):
            try:
                key=(str(self.view.getCamera()),tuple(self.view.getSize()))
                if key!=self.section_view_key and self.section_result is not None and not self.section_timer.isActive():self.draw_section_preview()
            except Exception:pass
            return
        if self.closed or not self.ids or self.drag is not None or self.gizmo_overlay is None:return
        if getattr(self,'stage',None) is not None and getattr(self.stage,'drag_refinement',False):
            self.stage.drag_refinement=False;self.finalize_refinement()
        try:
            key=(str(self.view.getCamera()),tuple(self.view.getSize()))
            if key!=self.gizmo_view_key:self.redraw_gizmo()
        except Exception:pass
    def redraw_gizmo(self):
        layer=self.gizmo_overlay
        if layer is None:return
        layer.removeAllChildren()
        if getattr(self,'section_active',False) or getattr(self,'brush_active',False):return
        if not self.ids:return
        pick=coin.SoPickStyle();pick.style.setValue(coin.SoPickStyle.UNPICKABLE);layer.addChild(pick)
        light=coin.SoLightModel();light.model.setValue(coin.SoLightModel.BASE_COLOR);layer.addChild(light)
        self.scale=self.drag['size'] if self.drag else self.gizmo_size()
        try:self.gizmo_view_key=(str(self.view.getCamera()),tuple(self.view.getSize()))
        except Exception:self.gizmo_view_key=None
        saved=self.overlay;self.overlay=layer
        try:
            mode=self.mode.currentIndex()
            if mode==0:self.draw_move_gizmo()
            else:
                for i,(axis,col) in enumerate(zip(AXES,COLORS)):
                    if mode==1:self.line(layer,[vec(p) for p in ring_points(tup(self.target),axis,self.scale*(.78+.10*i))],col,3)
                    else:
                        end=self.target+vec(axis)*self.scale;self.line(layer,[self.target,end],col,3);cube(self,layer,end,self.scale*.13,col)
        finally:self.overlay=saved
    def select(self,ids):
        self.end_stage();self.element_ids=sorted(set(ids));self.ids=self.elements.vertices(self.element_mode.currentIndex(),self.element_ids).tolist();self.cache=None
        for w in self.fields:w.setEnabled(bool(self.ids))
        self.redraw()
    def element_mode_changed(self,*args):
        self.cancel_area();self.screen_cache=None;self.mirror_cache=None
        if self.element_mode.currentIndex()==2 and self.selection_mode.currentIndex()==3:self.selection_mode.setCurrentIndex(0)
        self.show_vertices.setText(tr('Mostrar vértices' if self.element_mode.currentIndex()==0 else 'Mostrar triangulación'))
        self.selection_feedback.setText(tr('La selección se reinicia al cambiar el tipo de elemento.'))
        self.select([])
    def influence_changed(self,*args):self.end_stage();self.cache=None;self.redraw()
    def weights(self):
        if self.cache is None:
            radius=self.radius.value() if self.proportional.isChecked() else 0.;falloff=('smooth','linear')[self.falloff.currentIndex()]
            if radius>0 and self.distance_mode.currentIndex()==1:
                if self.surface_graph is None:self.surface_graph=SurfaceGraph(self.elements.edges,len(self.points))
                self.cache=self.surface_graph.influence(self.points,self.ids,radius,falloff)
            else:self.cache=influence(self.points,self.ids,radius,falloff)
            if self.mirror_active():self.cache=mirror_weights(self.cache,self.symmetry_index())
        return self.cache
    def sync_fields(self,values):
        self.syncing_fields=True
        try:
            for w,value in zip(self.fields,values):MovePanel.write_field(w,float(value))
        finally:self.syncing_fields=False
    def end_stage(self):
        self.drag=None;self.stage=None;self.cache=None
        if hasattr(self,'fields'):self.sync_fields(neutral(self.mode.currentIndex()))
    def new_stage(self,*args):
        self.end_stage();self.redraw()
    def mode_changed(self,*args):
        self.end_stage();mode=self.mode.currentIndex();self.syncing_fields=True
        try:
            for w in self.fields:
                old=w.blockSignals(True)
                try:
                    w.setRange(*((-1e7,1e7) if mode==0 else (-36000.,36000.) if mode==1 else (.001,1000.)));w.setSuffix((' mm',' °',' ×')[mode]);w.setSingleStep((1.,5.,.1)[mode]);w.setValue(1. if mode==2 else 0.)
                finally:w.blockSignals(old)
        finally:self.syncing_fields=False
        self.redraw()
    def mirror_active(self):return self.symmetric.isChecked() and self.specular.isChecked()
    def side(self):return 1 if self.reference_side.currentIndex()==0 else -1
    def symmetry_index(self):
        # Fixed topology: keep reciprocal identities across successive mirrored
        # edits, even when approximate input pairs have moved beyond tolerance.
        if self.mirror_active():
            if self.specular_index is None:self.specular_index=MirrorIndex(self.points.copy(),self.sym_axis.currentIndex(),self.sym_offset.value(),self.sym_tol.value())
            return self.specular_index
        if self.mirror_cache is None:self.mirror_cache=MirrorIndex(self.points,self.sym_axis.currentIndex(),self.sym_offset.value(),self.sym_tol.value())
        return self.mirror_cache
    def specular_toggled(self,*args):
        self.specular_index=None;self.mirror_cache=None;self.specular_changed()
    def specular_changed(self,*args):
        self.end_stage();self.redraw()
    def choose_side(self,ids):
        if not self.mirror_active() or not len(ids):return
        verts=self.elements.vertices(self.element_mode.currentIndex(),ids)
        if len(verts):
            axis=self.sym_axis.currentIndex();d=float(self.symmetry_index().p[verts,axis].mean()-self.sym_offset.value())
            if abs(d)>5.1e-6:self.reference_side.setCurrentIndex(0 if d>0 else 1)
    def start_stage(self):
        mirror=None
        if self.mirror_active():mirror=self.symmetry_index()
        self.stage=TransformStage(self.points,self.ids,self.mode.currentIndex(),self.weights(),mirror,self.side())
        if hasattr(self,'auto_feedback'):
            self.auto_feedback.setText(tr('Suavizado automático suspendido durante la transformación especular.') if self.auto_smooth.isChecked() and mirror is not None else '')
        # Build once per frozen transform, never during every cursor event.
        if getattr(self,'auto_smooth',None) is not None and self.auto_smooth.isChecked() and mirror is None:
            self.stage.smoother=LocalSmoother(self.stage.points,self.faces,self.smooth_protect.isChecked())
            self.stage.smooth_strength=self.smooth_strength.value()/100.;self.stage.smooth_expand=not self.proportional.isChecked()
        if getattr(self,'auto_refine',None) is not None and self.auto_refine.isChecked():
            if mirror is not None or not self.proportional.isChecked():
                self.refine_feedback.setText(tr('Refinamiento: requiere edición proporcional sin transformación especular.'))
            else:
                self.stage.adaptive=(self.radius.value(),('smooth','linear')[self.falloff.currentIndex()],self.refine_tol.value(),self.element_mode.currentIndex())
                self.stage.base_faces=self.faces;self.stage.base_elements=self.element_ids.copy()
                self.stage.distances=None
                if self.distance_mode.currentIndex()==1:
                    if self.surface_graph is None:self.surface_graph=SurfaceGraph(self.elements.edges,len(self.points))
                    e=self.elements.edges;extra=float(np.linalg.norm(self.points[e[:,0]]-self.points[e[:,1]],axis=1).max())
                    self.stage.distances=self.surface_graph.distances(self.points,self.ids,self.radius.value()+extra)
                self.refine_feedback.setText(tr('Refinamiento: se evalúa al terminar la transformación.'))
        return self.stage
    def refinement_changed(self,*args):
        self.end_stage();self.redraw();self.refine_feedback.setText('')
    def stage_geometry(self,points,faces,element_ids,weights):
        stage=self.stage;stage.visual_weights=weights
        if faces is not self.faces:
            elements=Elements(faces,len(points));ix=np.column_stack((faces,np.full(len(faces),-1,np.int64))).ravel().tolist()
            self.mesh_face_node.coordIndex.setNum(len(ix));self.mesh_face_node.coordIndex.setValues(0,len(ix),ix)
            self.faces=faces;self.mesh_field.faces=faces;self.elements=elements
            self.surface_graph=None;self.specular_index=None;self.mirror_cache=None
        self.element_ids=list(element_ids);self.ids=self.elements.vertices(self.element_mode.currentIndex(),self.element_ids).tolist()
        self.changed(points)
    def finalize_refinement(self,*args):
        stage=self.stage
        if self.closed or stage is None or not hasattr(stage,'adaptive') or not stage.recorded or getattr(stage,'refinement_done',False) or self.drag is not None:return
        stage.refinement_done=True
        radius,falloff,tol,mode=stage.adaptive
        raw=self.points
        try:
            r=refine_transform(stage,stage.base_faces,raw,stage.values,radius,falloff,tol,mode,stage.base_elements,stage.distances)
            if r.passes:
                if self.history and not isinstance(self.history[-1],tuple):self.history[-1]=(stage.points.copy(),stage.base_faces)
                stage.refined=True;self.stage_geometry(r.points,r.faces,r.elements,r.weights)
            note=tr('Refinamiento: +%d triángulos; desviación muestreada %.4f mm.')%(len(r.faces)-len(stage.base_faces),r.error)
            if r.limited:note+=' '+tr('Límite de refinamiento alcanzado.')
            self.refine_feedback.setText(note)
        except Exception as e:
            if getattr(stage,'refined',False):
                stage.refined=False;self.stage_geometry(raw,stage.base_faces,stage.base_elements,stage.weights)
            self.refine_feedback.setText(tr('Refinamiento omitido: %s')%tr(str(e)));report(traceback.format_exc())
    def quality_changed(self,*args):
        self.end_stage();self.redraw()
        if self.auto_smooth.isChecked() and self.mirror_active():self.status.setText(tr('Suavizado automático suspendido durante la transformación especular.'))
        if hasattr(self,'auto_feedback'):self.auto_feedback.setText(tr('Se evalúa al iniciar la siguiente transformación.') if self.auto_smooth.isChecked() else '')
    def smooth_selection(self,*args):
        # Legacy internal helper retained for regression tests; not exposed in the panel.
        if not self.ids:self.status.setText(tr('Selecciona una región para suavizar.'));return
        if self.mirror_active():self.status.setText(tr('Desactiva la transformación especular para suavizar una región.'));return
        try:
            self.end_stage();weights=self.weights().copy()
            smoother=LocalSmoother(self.points,self.faces,self.smooth_protect.isChecked())
            q=smoother.smooth(self.points,weights,self.smooth_strength.value()/100.)
            count=int(np.count_nonzero(np.any(q!=self.points,axis=1)))
            if not count:self.status.setText(tr('No hay vértices suavizables con la selección y protección actuales.'));return
            validate(q,self.faces);verified_native(q,self.faces,True,report)
            self.remember();self.changed(q);self.status.setText(tr('Suavizado localizado: %d vértices modificados.')%count)
        except Exception as e:self.status.setText(tr(str(e)));message(e);report(traceback.format_exc())
    def remember(self,points=None):
        self.history.append(self.points.copy() if points is None else points.copy());self.history=self.history[-12:]
    def changed(self,q):
        self.points=q;self.revision+=1;self.contour_cache=None;self.screen_cache=None;self.mirror_cache=None;self.cache=None;self.validated_cache=None;self.redraw()
    def apply_stage(self,values,sync=True):
        stage=self.stage;values=np.asarray(values,float)
        if sync:values=np.asarray([round(max(w.minimum(),min(w.maximum(),v)),w.decimals()) for w,v in zip(self.fields,values)])
        if np.array_equal(values,stage.values):return
        q=stage.preview(values)
        if getattr(stage,'smoother',None) is not None:
            raw=q;q=stage.smoother.regularize(stage.points,q,stage.weights,stage.smooth_strength,expand_binary=stage.smooth_expand)
            if hasattr(self,'auto_feedback'):
                count=int(np.count_nonzero(np.any(q!=raw,axis=1)))
                self.auto_feedback.setText(tr('Suavizado automático: %d vértices corregidos.')%count if count else tr('Suavizado automático: sin corrección necesaria.'))
        if hasattr(stage,'adaptive'):
            stage.refinement_done=False
            if getattr(stage,'refined',False):
                stage.refined=False;self.stage_geometry(q,stage.base_faces,stage.base_elements,stage.weights)
        if not stage.recorded and not np.array_equal(q,stage.points):self.remember(stage.points);stage.recorded=True
        elif stage.recorded and np.array_equal(q,stage.points):
            if self.history:
                last=self.history[-1];base=last[0] if isinstance(last,tuple) else last
                if np.array_equal(base,stage.points):self.history.pop()
            stage.recorded=False
        stage.values=values.copy()
        if sync:self.sync_fields(values)
        if not np.array_equal(q,self.points):self.changed(q)
    def undo(self,*args):
        if getattr(self,'section_active',False):self.close_section();return
        if getattr(self,'brush_stroke',None) is not None:self.cancel_area();return
        self.cancel_area();self.end_stage()
        if self.history:
            snapshot=self.history.pop()
            if isinstance(snapshot,tuple):self.replace_topology(*snapshot)
            else:self.changed(snapshot)
        else:self.redraw()
    def reset(self,*args):
        if getattr(self,'brush_stroke',None) is not None:self.cancel_area()
        self.end_stage()
        if hasattr(self,'initial_faces') and self.faces is not self.initial_faces:
            self.remember_topology();self.replace_topology(self.initial.copy(),self.initial_faces)
        elif not np.array_equal(self.points,self.initial):self.remember();self.changed(self.initial.copy())
        else:self.redraw()
    def remember_topology(self):
        self.history.append((self.points.copy(),self.faces));self.history=self.history[-12:]
    def replace_topology(self,points,faces):
        # Invalidate indices, selections, and persistent symmetry identities.
        self.end_stage();self.cancel_area();self.faces=faces;self.mesh_field.faces=faces
        self.elements=Elements(faces,len(points));self.ids=[];self.element_ids=[]
        self.surface_graph=None;self.specular_index=None;self.mirror_cache=None
        ix=np.column_stack((faces,np.full(len(faces),-1,np.int64))).ravel().tolist()
        self.mesh_face_node.coordIndex.setNum(len(ix));self.mesh_face_node.coordIndex.setValues(0,len(ix),ix)
        for w in self.fields:w.setEnabled(False)
        self.selection_feedback.setText(tr('La topología ha cambiado; se ha reiniciado la selección.'))
        self.changed(points)
    def insert_real_section(self,*args):
        if self.section_active:return
        self.end_stage();self.cancel_area();self.section_active=True;self.section_result=None
        self.editor_panel.hide();self.section_panel.show();self.overlay.removeAllChildren();self.gizmo_overlay.removeAllChildren()
        self.section_overlay=coin.SoSeparator();self.root.addChild(self.section_overlay)
        mode=self.contour_mode.currentIndex();default=(mode-4 if mode>=4 else mode-1 if mode else 2)
        self.section_sync=True
        try:self.section_axis.setCurrentIndex(default)
        finally:self.section_sync=False
        self.section_axis_changed()
    def section_axis_changed(self,*args):
        if not self.section_active or self.section_sync:return
        self.drag=None;axis=self.section_axis.currentIndex();lo=float(self.points[:,axis].min());hi=float(self.points[:,axis].max())
        initial=float(self.points[self.ids,axis].mean()) if self.ids else (lo+hi)/2
        self.section_sync=True
        try:
            self.section_level.setRange(lo,hi);self.section_level.setSingleStep(max((hi-lo)/100.,.000001));self.section_level.setValue(initial)
            self.section_slider.setValue(level_slider(lo,hi,self.section_level.value()))
        finally:self.section_sync=False
        self.update_section_preview()
    def section_level_changed(self,*args):
        if not self.section_active or self.section_sync:return
        self.section_sync=True
        try:self.section_slider.setValue(level_slider(self.section_level.minimum(),self.section_level.maximum(),self.section_level.value()))
        finally:self.section_sync=False
        self.section_confirm.setEnabled(False)
        if not self.section_timer.isActive():self.section_timer.start()
    def section_slider_changed(self,value):
        if not self.section_active or self.section_sync:return
        self.section_level.setValue(slider_level(self.section_level.minimum(),self.section_level.maximum(),value))
    def update_section_preview(self):
        if not self.section_active:return
        try:
            axis=self.section_axis.currentIndex();level=self.section_level.value();lo=float(self.points[:,axis].min());hi=float(self.points[:,axis].max())
            self.section_position.setText(tr('Coordenada %s: %.6f mm; desde el mínimo: %.6f de %.6f mm.')%('XYZ'[axis],level,level-lo,hi-lo))
            self.section_result=preview_section(self.points,self.elements,axis,level)
            r=self.section_result
            info=tr('Vista previa: %d segmentos; %d vértices nuevos; %d triángulos resultantes.')%(len(r.segments),r.added_vertices,r.triangles)
            valid=r.closed and not r.near_vertex and r.triangles<=MAX_FACES
            if not r.closed:info+='\n'+tr('No hay contornos cerrados inequívocos. Desplaza el plano.')
            elif r.near_vertex:info+='\n'+tr('La sección pasa demasiado cerca de un vértice. Ajusta la coordenada del plano.')
            elif r.triangles>MAX_FACES:info+='\n'+tr('La sección supera el presupuesto de 300000 triángulos.')
            self.section_info.setText(info);self.draw_section_preview();self.section_confirm.setEnabled(valid)
        except Exception as e:
            self.section_result=None;self.section_handle=None;self.section_confirm.setEnabled(False);self.section_info.setText(tr(str(e)));self.section_overlay.removeAllChildren();report(traceback.format_exc())
    def draw_section_preview(self):
        layer=self.section_overlay
        if layer is None or self.section_result is None:return
        layer.removeAllChildren();pick=coin.SoPickStyle();pick.style.setValue(coin.SoPickStyle.UNPICKABLE);layer.addChild(pick)
        light=coin.SoLightModel();light.model.setValue(coin.SoLightModel.BASE_COLOR);layer.addChild(light)
        top=coin.SoAnnotation();layer.addChild(top)
        axis=self.section_axis.currentIndex();level=self.section_level.value();corners=plane_frame(self.points,axis,level)
        self.line(top,[vec(tuple(q)) for q in np.vstack((corners,corners[0]))],(.35,.8,.95),1.5)
        segs=self.section_result.segments
        if len(segs):
            sep=coin.SoSeparator();self.color(sep,(1.,.75,.12));style=coin.SoDrawStyle();style.lineWidth.setValue(3.);sep.addChild(style)
            coords=coin.SoCoordinate3();pts=segs.reshape(-1,3).tolist();coords.point.setValues(0,len(pts),[tuple(q) for q in pts]);sep.addChild(coords)
            lines=coin.SoLineSet();lines.numVertices.setValues(0,len(segs),[2]*len(segs));sep.addChild(lines);top.addChild(sep)
        # Handle at the plane corner, away from the contour itself.
        self.section_handle=None
        try:
            start=vec(tuple(corners[2]));direction=vec(AXES[axis]);right=tup(self.view.getCameraOrientation().multVec(App.Vector(1,0,0)))
            size=screen_scale(lambda q:self.view.getPointOnScreen(vec(tuple(q))),tup(start),right,max(1e-8,float(np.linalg.norm(np.ptp(self.points,axis=0)))*.15),pixels=70.)
            end=start+direction*size;self.line(top,[start,end],COLORS[axis],3);cube(self,top,end,size*.13,COLORS[axis]);self.section_handle=(tup(start),tup(end))
        except Exception:pass
        try:self.section_view_key=(str(self.view.getCamera()),tuple(self.view.getSize()))
        except Exception:self.section_view_key=None
    def close_section(self,*args,redraw=True):
        if not getattr(self,'section_active',False):return
        self.section_active=False;self.drag=None;self.section_timer.stop();self.section_result=None;self.section_handle=None
        if self.section_overlay is not None:
            try:self.root.removeChild(self.section_overlay)
            except Exception:pass
            self.section_overlay=None
        self.section_panel.hide();self.editor_panel.show()
        if redraw:self.redraw()
    def confirm_section(self,*args):
        if not self.section_active:return
        self.section_timer.stop();self.update_section_preview()
        if not self.section_confirm.isEnabled():return
        try:
            axis=self.section_axis.currentIndex();level=self.section_level.value();result=insert_section(self.points,self.faces,axis,level)
            if result.added_vertices:verified_native(result.points,result.faces,True,report)
            self.close_section(redraw=False)
            if result.added_vertices:self.remember_topology();self.replace_topology(result.points,result.faces)
            if self.element_mode.currentIndex()==2:self.element_mode.setCurrentIndex(1)
            ids=self.elements.vertices(1,result.edges) if self.element_mode.currentIndex()==0 else result.edges
            self.choose_side(ids);self.select(self.expand(ids))
            self.selection_feedback.setText(tr('Sección real: %d contornos, %d vértices nuevos, %d triángulos totales.')%(result.loops,result.added_vertices,len(self.faces)))
        except Exception as e:
            if self.section_active:self.section_info.setText(tr(str(e)))
            else:self.status.setText(tr(str(e)))
            message(e);report(traceback.format_exc())
    def section_mouse(self,cb):
        e=cb.getEvent()
        if e.getButton()!=coin.SoMouseButtonEvent.BUTTON1:return
        if e.getState()!=coin.SoButtonEvent.DOWN:return
        if self.section_handle is None:return
        p=e.getPosition().getValue();start,end=self.section_handle;aa=self.view.getPointOnScreen(vec(start));bb=self.view.getPointOnScreen(vec(end))
        if math.dist(aa,bb)<14:return
        dist,t=segment_distance(p,aa,bb)
        if dist>12 or not .1<=t<=1.2:return
        axis=self.section_axis.currentIndex();a,b=self.ray(p);param=axis_parameter(start,AXES[axis],a,b)
        if param is not None:
            self.drag=dict(section=True,axis=axis,origin=start,start=param,level=self.section_level.value())
            self.box_input.arm_drag()
    def section_motion(self,cb):
        d=self.drag
        if not d or not d.get('section'):return
        a,b=self.ray(cb.getEvent().getPosition().getValue());param=axis_parameter(d['origin'],AXES[d['axis']],a,b)
        if param is not None:self.section_level.setValue(d['level']+param-d['start']);cb.setHandled()
    def numeric(self,*args):
        if self.syncing_fields or self.closed or not self.ids:return
        try:
            v=tuple(w.value() for w in self.fields)
            if self.stage is None:self.start_stage()
            self.apply_stage(v,sync=False)
        except Exception as e:
            self.sync_fields(self.stage.values if self.stage is not None else neutral(self.mode.currentIndex()));self.status.setText(tr(str(e)))
    def point_batch(self,parent,pts,color,size):
        if not len(pts):return
        sep=coin.SoSeparator();self.color(sep,color);style=coin.SoDrawStyle();style.pointSize.setValue(size);sep.addChild(style)
        coords=coin.SoCoordinate3();coords.point.setValues(0,len(pts),[tuple(p) for p in pts.tolist()]);sep.addChild(coords)
        node=coin.SoPointSet();node.numPoints.setValue(len(pts));sep.addChild(node);parent.addChild(sep)
    def line_batch(self,parent,edges,color,width):
        if not len(edges):return
        sep=coin.SoSeparator();self.color(sep,color);style=coin.SoDrawStyle();style.lineWidth.setValue(width);sep.addChild(style)
        sep.addChild(self.mesh_coords)
        indices=np.column_stack((edges,np.full(len(edges),-1,np.int64))).ravel().tolist()
        node=coin.SoIndexedLineSet();node.coordIndex.setValues(0,len(indices),indices);sep.addChild(node);parent.addChild(sep)
    def face_batch(self,parent,faces):
        if not len(faces):return
        sep=coin.SoSeparator();mat=coin.SoMaterial();mat.diffuseColor.setValue(1.,.75,.12);mat.transparency.setValue(.35);sep.addChild(mat);sep.addChild(self.mesh_coords)
        indices=np.column_stack((faces,np.full(len(faces),-1,np.int64))).ravel().tolist()
        node=coin.SoIndexedFaceSet();node.coordIndex.setValues(0,len(indices),indices);sep.addChild(node);parent.addChild(sep)
    def update_preview(self):
        if self.preview_revision!=self.revision:
            if self.mesh_coords.point.getNum()!=len(self.points):self.mesh_coords.point.setNum(len(self.points))
            self.mesh_coords.point.setValues(0,len(self.points),[tuple(p) for p in self.points.tolist()]);self.preview_revision=self.revision
        self.obj.ViewObject.Visibility=False;self.mesh_hidden=True
    def redraw(self,*args):
        if self.closed or self.overlay is None or getattr(self,'section_active',False):return
        try:
            self.update_preview();self.overlay.removeAllChildren();pick=coin.SoPickStyle();pick.style.setValue(coin.SoPickStyle.UNPICKABLE);self.overlay.addChild(pick)
            light=coin.SoLightModel();light.model.setValue(coin.SoLightModel.BASE_COLOR);self.overlay.addChild(light)
            # Unselected points use normal depth testing (visible surface only).
            element_mode=self.element_mode.currentIndex()
            if self.show_vertices.isChecked() and not getattr(self,'brush_active',False):
                if element_mode==0:self.point_batch(self.overlay,self.points,(.18,.58,.75),3.)
                else:self.line_batch(self.overlay,self.elements.edges,(.18,.58,.75),1.)
            layer=coin.SoAnnotation();self.overlay.addChild(layer)
            if self.ids and not getattr(self,'brush_active',False):
                ref=self.ids
                if self.stage is not None:ref=self.stage.reference
                elif self.mirror_active():
                    r,_=reference_ids(self.symmetry_index().p,self.ids,self.sym_axis.currentIndex(),self.sym_offset.value(),self.side());ref=r if len(r) else self.ids
                self.target=vec(tuple(self.points[ref].mean(axis=0)))
                if self.proportional.isChecked():
                    w=getattr(self.stage,'visual_weights',self.stage.weights) if self.stage is not None else self.weights();mask=(w>0)&(w<1)
                    self.point_batch(self.overlay,self.points[mask],(.95,.48,.16),4.)
                if element_mode==0:self.point_batch(layer,self.points[self.ids],(1.,.75,.12),6.)
                elif element_mode==1:self.line_batch(layer,self.elements.edges[self.element_ids],(1.,.75,.12),3.)
                else:
                    self.face_batch(layer,self.faces[self.element_ids])
                    edge_ids=np.unique(self.elements.face_edges[self.element_ids]);self.line_batch(layer,self.elements.edges[edge_ids],(1.,.75,.12),2.)
            self.redraw_gizmo()
            self.count.setText(tr('%d vértices, %d triángulos; %d elementos seleccionados (%d vértices).')%(len(self.points),len(self.faces),len(self.element_ids),len(self.ids)))
        except Exception as e:self.status.setText(tr(str(e)));report(traceback.format_exc())
    def area_active(self):return not getattr(self,'section_active',False) and (getattr(self,'brush_active',False) or self.selection_mode.currentIndex() in (1,2))
    def selection_mode_changed(self,*args):
        self.cancel_area();self.through.setEnabled(self.area_active());self.brush_radius.setEnabled(self.selection_mode.currentIndex()==2)
        if hasattr(self,'selection_form'):
            self.through.setVisible(self.selection_mode.currentIndex() in (1,2));self.brush_radius.setVisible(self.selection_mode.currentIndex()==2);self.selection_form.labelForField(self.brush_radius).setVisible(self.selection_mode.currentIndex()==2)
        contour=self.selection_mode.currentIndex()==3;self.contour_panel.setVisible(contour)
        if contour and self.element_mode.currentIndex()==2:self.element_mode.setCurrentIndex(1)
    def cancel_area(self):
        if getattr(self,'brush_stroke',None) is not None:
            old=self.brush_stroke.initial;self.brush_stroke=None;self.changed(old)
        self.box_start=None;self.stroke=[];self.drag=None
        if hasattr(self,'box_input'):self.box_input.release()
        if self.cursor_overlay is not None:self.cursor_overlay.removeAllChildren()
    def center_plane(self,*args):
        a=self.sym_axis.currentIndex();self.sym_offset.setValue(float((self.points[:,a].min()+self.points[:,a].max())/2));self.symmetry_changed()
    def auto_tolerance(self,*args):self.sym_tol.setValue(mirror_tolerance(self.points,self.faces))
    def symmetry_changed(self,*args):
        self.end_stage();self.mirror_cache=None;self.specular_index=None
        if not self.symmetric.isChecked():self.specular.setChecked(False)
        if self.symmetric.isChecked() and self.element_ids:
            ids=self.expand(self.element_ids);self.select(ids)
        else:self.redraw()
    def expand(self,ids):
        ids=set(ids)
        if not ids or not self.symmetric.isChecked():return ids
        expanded,unmatched=self.elements.reflected(self.element_mode.currentIndex(),ids,self.symmetry_index())
        self.status.setText(tr('Simetría: %d elementos sin pareja dentro de la tolerancia.')%unmatched)
        self.selection_feedback.setText(tr('Simetría: %d parejas añadidas; %d sin pareja.')%(len(expanded)-len(ids),unmatched))
        return expanded
    @staticmethod
    def vector_array(value):
        if hasattr(value,'x'):return np.asarray(tup(value),float)
        if hasattr(value,'getValue'):value=value.getValue()
        return np.asarray(tuple(value),float)
    def camera_points(self,points=None):
        # FreeCAD's view direction points from the viewer into the scene.
        # Use the actual view API instead of relying on Pivy camera fields in
        # orthographic mode. Camera position may lie within the bounding box.
        perspective='perspective' in str(self.view.getCameraType()).lower()
        try:forward=self.vector_array(self.view.getViewDirection())
        except Exception:forward=self.vector_array(self.view.getCameraOrientation().multVec(App.Vector(0,0,-1)))
        try:up=self.vector_array(self.view.getUpDirection())
        except Exception:up=self.vector_array(self.view.getCameraOrientation().multVec(App.Vector(0,1,0)))
        eye=None
        if perspective:
            try:eye=self.vector_array(self.view.getCameraNode().position.getValue())
            except Exception:
                import re
                match=re.search(r'\bposition\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)',str(self.view.getCamera()))
                if match is None:raise ValueError('No se pudo determinar la dirección de la cámara.')
                eye=np.asarray(match.groups(),float)
        return camera_coordinates(self.points if points is None else points,forward,up,eye),perspective
    def selection_projection(self):
        mode=self.element_mode.currentIndex();key=(self.revision,mode,self.view.getCamera(),tuple(self.view.getSize()))
        if self.screen_cache is None or self.screen_cache[0]!=key:
            samples=self.elements.centers(self.points,mode)
            screen=np.asarray([tuple(self.view.getPointOnScreen(vec(tuple(q)))) for q in samples],float)
            self.screen_cache=[key,screen,None]
        if not self.through.isChecked() and self.screen_cache[2] is None:
            samples=self.elements.centers(self.points,mode)
            cp,perspective=self.camera_points(self.points if mode==0 else np.vstack((self.points,samples)))
            self.screen_cache[2]=Visibility(cp,self.faces,perspective)
        return self.screen_cache[1:]
    def begin_smooth_brush(self,p):
        if self.mirror_active():self.status.setText(tr('Desactiva la transformación especular para usar el pincel.'));return
        self.end_stage();screen=np.asarray([tuple(self.view.getPointOnScreen(vec(tuple(q)))) for q in self.points],float)
        cp,perspective=self.camera_points();visibility=Visibility(cp,self.faces,perspective)
        self.brush_view_key=(str(self.view.getCamera()),tuple(self.view.getSize()))
        self.brush_stroke=BrushStroke(self.points,self.faces,screen,visibility,self.smooth_radius.value(),self.brush_strength.value()/100.,self.brush_protect.isChecked())
        self.box_start=(tuple(p),False);self.stroke=[];self.draw_box(p)
    def finish_smooth_brush(self,p):
        stroke=self.brush_stroke
        if stroke is None:return
        try:
            if stroke.move(p,final=True):self.changed(stroke.points)
            count=int(np.count_nonzero(np.any(stroke.points!=stroke.initial,axis=1)))
            if count:
                validate(stroke.points,self.faces);verified_native(stroke.points,self.faces,True,report);self.remember(stroke.initial)
            self.status.setText(tr('Pincel de suavizado: %d vértices modificados.')%count)
        except Exception as e:
            self.changed(stroke.initial);self.status.setText(tr('Pasada descartada: ')+tr(str(e)));report(traceback.format_exc())
        finally:
            self.brush_stroke=None;self.box_start=None;self.stroke=[];self.draw_box(None)
    def begin_box(self,p,ctrl):
        if getattr(self,'brush_active',False):
            if self.box_start is None:self.begin_smooth_brush(p)
            return
        if self.box_start is None:self.box_start=(tuple(p),bool(ctrl));self.stroke=[tuple(p)];self.drag=None;self.draw_box(p)
    def draw_box(self,p):
        brushing=getattr(self,'brush_active',False)
        if not brushing and self.selection_mode.currentIndex()!=2:return CagePanel.draw_box(self,p)
        if self.cursor_overlay is None:return
        self.cursor_overlay.removeAllChildren()
        if p is None:return
        p=tuple(p)
        if brushing and self.brush_stroke is not None:
            try:
                if (str(self.view.getCamera()),tuple(self.view.getSize()))!=self.brush_view_key:
                    self.cancel_area();self.status.setText(tr('Pasada cancelada por cambio de cámara.'));return
                if self.brush_stroke.move(p):self.changed(self.brush_stroke.points)
            except Exception as e:
                self.cancel_area();self.status.setText(tr(str(e)));report(traceback.format_exc());return
        elif self.box_start is not None and (not self.stroke or p!=self.stroke[-1]):self.stroke.append(p)
        pick=coin.SoPickStyle();pick.style.setValue(coin.SoPickStyle.UNPICKABLE);self.cursor_overlay.addChild(pick)
        light=coin.SoLightModel();light.model.setValue(coin.SoLightModel.BASE_COLOR);self.cursor_overlay.addChild(light);group=coin.SoAnnotation();self.cursor_overlay.addChild(group)
        r=(self.smooth_radius if brushing else self.brush_radius).value();outline=[(p[0]+r*math.cos(i*math.tau/40),p[1]+r*math.sin(i*math.tau/40)) for i in range(41)]
        col=(1.,.35,.2) if self.box_start is not None and self.box_start[1] else (.3,.9,1.)
        self.line(group,[self.view.getPoint(round(x),round(y)) for x,y in outline],col,2)
        if len(self.stroke)>1:self.line(group,[self.view.getPoint(round(x),round(y)) for x,y in self.stroke],col,1)
    def finish_box(self,p):
        if getattr(self,'brush_active',False):self.finish_smooth_brush(p);return
        if self.box_start is None:return
        a,ctrl=self.box_start;mode=self.selection_mode.currentIndex();path=self.stroke+[tuple(p)];self.box_start=None;self.stroke=[]
        try:
            self.draw_box(None);screen,visibility=self.selection_projection()
            ids=box_hits(screen,a,p) if mode==1 else brush_hits(screen,path,self.brush_radius.value())
            total=len(ids)
            if not self.through.isChecked():
                offset=len(self.points) if self.element_mode.currentIndex()!=0 else 0
                ids=visibility.visible(ids+offset)-offset
            self.selection_feedback.setText(tr('Selección: %d de %d elementos candidatos.')%(len(ids),total))
            old=set(self.element_ids)
            if not old or (mode==1 and not ctrl):self.choose_side(ids)
            ids=self.expand(ids)
            self.select((old|ids if ctrl else ids) if mode==1 else (old-ids if ctrl else old|ids))
        except Exception as e:
            self.selection_feedback.setText(tr('Error de selección: ')+tr(str(e)));self.status.setText(tr(str(e)));report(traceback.format_exc())
    def pick_facet(self,p):
        a,b=self.ray(p);d=np.asarray(b)-a
        try:
            forward=np.asarray(tup(self.view.getCameraOrientation().multVec(App.Vector(0,0,-1))))
            if np.dot(d,forward)<0:d=-d
        except Exception:pass
        return front_facet(self.points,self.faces,a,d)
    def pick_element(self,p):
        hit=self.pick_facet(p)
        if hit is None:return None
        i,_=hit;mode=self.element_mode.currentIndex()
        if mode==2:return i
        if mode==1:
            screen=[self.view.getPointOnScreen(vec(tuple(self.points[j]))) for j in self.faces[i]]
            return int(self.elements.face_edges[i,nearest_edge(screen,p)])
        return min((int(j) for j in self.faces[i]),key=lambda j:math.dist(p,self.view.getPointOnScreen(vec(tuple(self.points[j])))))
    def contour_probes(self,p):
        # A silhouette click can land just outside the rendered triangles.
        # Probe nearby screen pixels, never select a remote/hidden contour.
        for r in (3,7,12):
            for dx,dy in ((r,0),(-r,0),(0,r),(0,-r)):
                h=self.pick_facet((p[0]+dx,p[1]+dy))
                if h is not None:yield h
    def select_contour(self,p,ctrl):
        hit=self.pick_facet(p)
        mode=self.contour_mode.currentIndex();angle=self.contour_angle.value();tol=self.contour_tol.value()
        if mode>=4:
            if hit is None:hit=next(self.contour_probes(p),None)
            if hit is None:self.selection_feedback.setText(tr('No se encontró una faceta visible.'));return
            axis=mode-4;target=np.asarray(hit[1],float)
            contour=geometric_section(self.points,self.elements,axis,target[axis],target)
            if not contour.edges:self.selection_feedback.setText(tr('No hay una sección conectada en ese punto. Prueba otro plano o posición.'));return
            ids=contour.vertices if self.element_mode.currentIndex()==0 else contour.edges
            kind=tr('Sección geométrica cerrada') if contour.closed else tr('Sección geométrica abierta')
        else:
            if self.contour_cache is None:self.contour_cache=ContourIndex(self.points,self.elements)
            index=self.contour_cache
            def find_seed(h):
                candidates=index.candidates(self.elements.face_edges[h[0]],mode,angle,tol)
                screen=[[self.view.getPointOnScreen(vec(tuple(self.points[j]))) for j in self.elements.edges[i]] for i in candidates]
                return nearest_candidate(screen,p,candidates)
            seed=find_seed(hit) if hit is not None else None
            if seed is None:
                for h in self.contour_probes(p):
                    seed=find_seed(h)
                    if seed is not None:break
            if seed is None:self.selection_feedback.setText(tr('No se encontró una arista de contorno cerca del clic. Ajusta el criterio o prueba Sección geométrica.'));return
            mask=index.feature_mask(angle) if mode==0 else index.plane_mask(seed,mode-1,tol)
            contour=index.trace(seed,mask)
            if not contour.edges:return
            ids=self.elements.vertices(1,contour.edges) if self.element_mode.currentIndex()==0 else contour.edges
            kind=tr('Anillo cerrado') if contour.closed else tr('Contorno abierto')
        if not self.element_ids and not ctrl:self.choose_side(ids)
        ids=self.expand(ids);self.select(combine_selection(self.element_ids,ids,ctrl))
        note=tr(' (detenido en una bifurcación)') if contour.junction else ''
        self.selection_feedback.setText(tr('%s: %d aristas; %d elementos seleccionados en total.')%(kind+note,len(contour.edges),len(self.element_ids)))
    def mouse(self,cb):
        if self.closed:return
        try:
            e=cb.getEvent()
            if e.getButton()!=coin.SoMouseButtonEvent.BUTTON1:return
            if self.box_input.navigation:return
            if e.getState()==coin.SoButtonEvent.UP:
                self.box_input.finish(e.getPosition().getValue());return
            if e.getState()!=coin.SoButtonEvent.DOWN:return
            if getattr(self,'section_active',False):self.section_mouse(cb);return
            if self.drag is None and getattr(self,'stage',None) is not None and getattr(self.stage,'drag_refinement',False):
                self.stage.drag_refinement=False;self.finalize_refinement()
            p=e.getPosition().getValue();ctrl=e.wasCtrlDown();hits=[];mode=self.mode.currentIndex()
            if self.area_active():self.box_input.arm_area(p,ctrl);return
            if self.ids and not ctrl:
                origin=tup(self.target);a,b=self.ray(p)
                for i,axis in enumerate(AXES):
                    if mode==1:
                        ring=ring_points(origin,axis,self.scale*(.78+.10*i));dist=ring_hit(p,[self.view.getPointOnScreen(vec(q)) for q in ring]);param=radial(a,b,origin,axis)
                        if dist<=10 and param is not None:hits.append((dist,i,param))
                    else:
                        start=self.view.getPointOnScreen(self.target);end=self.view.getPointOnScreen(self.target+vec(axis)*self.scale)
                        if math.dist(start,end)<14:continue
                        dist,t=segment_distance(p,start,end);param=axis_parameter(origin,axis,a,b)
                        if mode==2:dist=math.dist(p,end)
                        if dist<=11 and (mode==2 or .16<=t<=1.18) and param is not None:hits.append((dist,i,param))
                if hits:
                    _,i,param=min(hits,key=lambda h:h[0]);self.end_stage();stage=self.start_stage();self.drag=dict(mode=mode,axis=i,origin=tuple(stage.pivot),start=param,previous=param,total=0.,size=self.scale);stage.drag_refinement=True;self.box_input.arm_drag();return
            self.box_input.arm_click(p,ctrl)
        except Exception as e:self.drag=None;self.box_input.release();self.status.setText(tr(str(e)));report(traceback.format_exc())
    def click_element(self,p,ctrl):
        if self.selection_mode.currentIndex()==3:self.select_contour(p,ctrl);return
        i=self.pick_element(p)
        if i is not None:
            if not ctrl or not self.element_ids:self.choose_side([i])
            hits=self.expand([i]);old=set(self.element_ids);self.select((old-hits if i in old else old|hits) if ctrl else hits)
    def finish_pointer_drag(self):
        d=self.drag;self.drag=None
        if d is None or d.get('section'):return
        self.cache=None
        if self.stage is not None:self.stage.drag_refinement=False
        self.finalize_refinement();self.redraw()
    def motion(self,cb):
        if self.closed or self.box_input.navigation:return
        if getattr(self,'section_active',False):
            try:self.section_motion(cb)
            except Exception as e:self.drag=None;self.section_info.setText(tr(str(e)));report(traceback.format_exc())
            return
        if self.box_input.owned or self.box_input.pending is not None:
            self.box_input.move(cb.getEvent().getPosition().getValue());return
        if self.drag is None:
            if getattr(self,'brush_active',False) or self.selection_mode.currentIndex()==2:self.draw_box(cb.getEvent().getPosition().getValue())
            return
        try:
            d=self.drag;axis=AXES[d['axis']];a,b=self.ray(cb.getEvent().getPosition().getValue());mode=d['mode'];i=d['axis']
            if mode==1:
                r=radial(a,b,d['origin'],axis)
                if r is None:return
                d['total']+=signed_increment(d['previous'],r,axis);d['previous']=r;v=[0.]*3;v[i]=d['total']
            else:
                param=axis_parameter(d['origin'],axis,a,b)
                if param is None:return
                amount=param-d['start'];v=[0.]*3 if mode==0 else [1.]*3;v[i]=amount if mode==0 else scale_factor(1.,amount,d['size'])
            self.apply_stage(v);cb.setHandled()
        except Exception as e:self.drag=None;self.status.setText(tr(str(e)));report(traceback.format_exc())
    def validated(self):
        if self.validated_cache is None:
            volume=validate(self.points,self.faces);mesh,note=verified_native(self.points,self.faces,True,report)
            self.validated_cache=(mesh,volume,note)
        return self.validated_cache
    def check(self):
        try:
            self.finalize_refinement();mesh,volume,note=self.validated();self.status.setText(tr('Malla cerrada válida: %d triángulos; volumen %.5f mm³.')%(mesh.CountFacets,volume)+('\n'+note if note else ''))
        except Exception as e:self.status.setText(tr(str(e)));message(e)
    def accept(self):
        if getattr(self,'section_active',False):self.section_info.setText(tr('Inserta o cancela la sección antes de aceptar la edición.'));return False
        if getattr(self,'brush_stroke',None) is not None:self.status.setText(tr('Termina la pasada del pincel antes de aceptar.'));return False
        try:
            o=self.doc.getObject(self.obj.Name)
            if o is None or App.ActiveDocument!=self.doc:raise ValueError('El documento original no está activo.')
            if signature(o)!=self.source_signature:raise ValueError('La geometría original cambió durante la edición.')
            self.finalize_refinement();mesh,volume,note=self.validated()
            if self.mesh_hidden:o.ViewObject.Visibility=self.mesh_visibility;self.mesh_hidden=False
            self.doc.openTransaction('FreeForm Tools 3D: direct mesh edit')
            try:
                result=self.doc.addObject('Mesh::Feature','FFT3DEditedMesh');result.Mesh=mesh;result.Label=source_label(o, log=report)+' — '+tr('Malla editada')
                result.addProperty('App::PropertyString','FFT3DMethod','FreeForm Tools 3D');result.FFT3DMethod='Direct mesh edit 0.28.13';result.setEditorMode('FFT3DMethod',1)
                if note:result.addProperty('App::PropertyString','FFT3DValidation','FreeForm Tools 3D');result.FFT3DValidation=note;result.setEditorMode('FFT3DValidation',1)
                self.doc.recompute();o.ViewObject.Visibility=False;result.ViewObject.Visibility=True;self.doc.commitTransaction()
            except Exception:
                self.doc.abortTransaction();self.doc.recompute();self.update_preview();raise
            self.mesh_committed=True;Gui.Selection.clearSelection();self.cleanup();Gui.Control.closeDialog();Gui.Selection.addSelection(result);return True
        except Exception as e:self.status.setText(tr(str(e)));message(e);report(traceback.format_exc());return False


class MeshEditCommand:
    def GetResources(self):return {'Pixmap':os.path.join(common.ICONS,'mesh_edit.svg'),'MenuText':tr('Editar elementos de malla'),'ToolTip':tr('Mueve, gira y escala vértices, aristas y caras triangulares de una malla cerrada con influencia proporcional. Conserva el original.')}
    def IsActive(self):return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        panel=None
        try:
            if hasattr(Gui.Control,'activeDialog') and Gui.Control.activeDialog():raise ValueError('Cierra primero el panel de tareas activo.')
            objs=Gui.Selection.getSelection()
            if len(objs)!=1 or not is_mesh(objs[0]):raise ValueError('Selecciona una única malla cerrada (STL o resultado FFD).')
            obj=objs[0];p,f=source_arrays(obj,.05);validate(p,f)
            field=SimpleNamespace(points=p,faces=f)
            # Validate input as well; no automatic removal of real intersections.
            verified_native(field.points,field.faces,True,report)
            panel=MeshEditPanel(obj,field,signature(obj));common.SESSION=panel;from freeform_tools_ui_help import compact_panel;compact_panel(panel);Gui.Control.showDialog(panel);panel.activate();Gui.Selection.clearSelection()
        except Exception as e:
            if panel is not None:
                panel.cleanup()
                try:Gui.Control.closeDialog()
                except Exception:pass
            message(e);report(traceback.format_exc())
Gui.addCommand('FFT3D_MeshVertexEdit',MeshEditCommand())
