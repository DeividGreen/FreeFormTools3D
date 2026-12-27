"""Offscreen Qt presentation tests, no geometry or document mutations."""
import os,sys,types
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
try:from PySide import QtWidgets as Q,QtCore
except ImportError:from PySide2 import QtWidgets as Q,QtCore
from freeform_tools_ui_help import compact_panel
from freeform_tools_i18n import text
app=Q.QApplication.instance() or Q.QApplication([])
for lang in ('es','en'):
    with patch('freeform_tools_ui_help.language',return_value=lang),patch('freeform_tools_i18n.language',return_value=lang):
        root=Q.QWidget();layout=Q.QVBoxLayout(root);root.setToolTip('old global help '*25)
        group=Q.QGroupBox();group.setToolTip('old group help '*25);layout.addWidget(group)
        row=Q.QFormLayout(group)
        spin=Q.QDoubleSpinBox();spin.setRange(-10,30);spin.setValue(2.5);spin.setDecimals(5)
        row.addRow(text('Margen interior'),spin)
        check=Q.QCheckBox(text('Invertir extremo fijo'));check.setChecked(True);row.addRow(check)
        combo=Q.QComboBox();combo.addItem(text('Planos paralelos'),'p');combo.addItem(text('Planos independientes'),'i');combo.setCurrentIndex(1);row.addRow(text('Modo'),combo)
        button=Q.QPushButton(text('Liberar todos'));button.setToolTip('Existing short helpful tip');row.addRow(button)
        status=Q.QLabel('Actual validation warning');layout.addWidget(status)
        calls=[];spin.valueChanged.connect(calls.append);combo.currentIndexChanged.connect(calls.append)
        compact_panel(root)
        assert not root.toolTip() and not group.toolTip()
        assert spin.toolTip() and spin.toolTip()==row.labelForField(spin).toolTip()
        assert check.toolTip() and combo.toolTip()
        assert combo.itemData(1)=='i' and combo.currentIndex()==1
        assert combo.itemData(1,QtCore.Qt.ToolTipRole)
        assert button.toolTip()=='Existing short helpful tip'
        assert spin.value()==2.5 and spin.decimals()==5 and check.isChecked() and not calls
        assert status.text()=='Actual validation warning' and not status.isHidden()
        assert ('Distancia' in spin.toolTip()) == (lang=='es')
        print('PASS contextual Qt help',lang)
compact_panel(types.SimpleNamespace(form=None))

# The actual panel reported by the user, using native CAD and a mocked viewer.
if os.path.isdir('/usr/lib/freecad-python3/lib'):
    sys.path.insert(0,'/usr/lib/freecad-python3/lib')
import FreeCAD as A,Part
try:import PySide
except ImportError:
    import PySide2;sys.modules['PySide']=PySide2
from pivy import coin
gui=types.ModuleType('FreeCADGui');gui.addCommand=lambda *a:None
gui.activeDocument=lambda:types.SimpleNamespace(activeView=lambda:types.SimpleNamespace(getSceneGraph=lambda:coin.SoSeparator()))
sys.modules['FreeCADGui']=gui
from freeform_tools_general_edit import GeneralPanel
obj=types.SimpleNamespace(Label='Test',Name='Test',Shape=Part.makeCylinder(8,20).cut(Part.makeCylinder(4,20)),Placement=A.Placement(),Document=object())
panel=GeneralPanel(obj,['Face1'])
values=[w.value() for w in panel.fields+panel.relative_fields+panel.angle_fields+panel.scale_fields]
compact_panel(panel)
assert not panel.form.toolTip()
assert all(w.toolTip() for w in panel.fields+panel.relative_fields+panel.angle_fields+panel.scale_fields)
assert panel.hint.isHidden() and panel.smooth_check.toolTip() and 'experimental' not in panel.smooth_check.text()
assert values==[w.value() for w in panel.fields+panel.relative_fields+panel.angle_fields+panel.scale_fields]
assert not any('BETA' in w.text() for w in panel.form.findChildren(Q.QLabel) if not w.isHidden())
print('PASS native GeneralPanel, hollow cylinder, all numeric transform fields')
