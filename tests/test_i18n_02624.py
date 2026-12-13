import unittest
from unittest.mock import patch
from types import SimpleNamespace as NS
import sys
import freeform_tools_i18n as i18n

class Combo:
    def addItems(self, items): self.items = items; self.index = 0
    def currentIndex(self): return self.index
    def currentText(self): return self.items[self.index]

class Localization(unittest.TestCase):
    def tearDown(self): i18n.language.cache_clear()
    def test_ui_locale(self):
        for name,expected in [('es_ES','es'),('Spanish','es'),('English','en'),('fr_FR','en')]:
            app=NS(ParamGet=lambda path: NS(GetString=lambda *a:name))
            with patch.dict(sys.modules,{'FreeCAD':app}):
                i18n.language.cache_clear(); self.assertEqual(i18n.language(),expected)
    def test_gui_locale_fallback(self):
        with patch.dict(sys.modules,{'FreeCAD':NS(), 'FreeCADGui':NS(getLocale=lambda:'es-ES')}):
            i18n.language.cache_clear(); self.assertEqual(i18n.language(),'es')
    def test_spanish_preserved(self):
        with patch.object(i18n,'language',return_value='es'):
            self.assertEqual(i18n.text('Mover'),'Mover')
            self.assertEqual(i18n.text('Fusión prevista: 2 vértices y 1 caras menos (BOP pendiente).'),'Fusión prevista: 2 vértices y 1 caras menos (BOP pendiente).')
    def test_english_static_dynamic(self):
        with patch.object(i18n,'language',return_value='en'):
            self.assertEqual(i18n.text('Mover'),'Move')
            self.assertEqual(i18n.text('Jaula de deformación libre (FFD)'),'Freeform deformation cage (FFD)')
            self.assertEqual(i18n.text('Pad — 2 de 8 vértices seleccionados'),'Pad — 2 of 8 vertices selected')
            self.assertEqual(i18n.text('Nodo 14 (0.000; 26.683; 7.000)'),'Node 14 (0.000; 26.683; 7.000)')
            self.assertEqual(i18n.text('Fusión prevista: 4 vértices y 4 caras menos (BOP pendiente).'),'Expected merge: 4 fewer vertices and 4 fewer faces (BOP pending).')
    def test_error_and_unknown_preserved(self):
        with patch.object(i18n,'language',return_value='en'):
            self.assertEqual(i18n.text('El original no supera BOP. Prepara CAD con J, N.\nBOPAlgo_InvalidCurveOnSurface'),'Original does not pass BOP. Prepare CAD with J, N.\nBOPAlgo_InvalidCurveOnSurface')
            self.assertEqual(i18n.text('Retícula FFD: No se pudo reconstruir la tapa plana.\nFFD directa: Margen original fuera del intervalo directo.'),'FFD grid: Could not reconstruct planar cap.\nDirect FFD: Original tolerance outside direct-fit range.')
            self.assertEqual(i18n.text('FFT3DGeometry'),'FFT3DGeometry')
            widget=object(); self.assertIs(i18n.text(widget),widget)
    def test_model_choices_stay_canonical(self):
        from freeform_tools_sweep_math import ORIENTATIONS
        from freeform_tools_profile_math import ANCHORS
        with patch.object(i18n,'language',return_value='en'):
            c=Combo(); i18n.add_choices(c,ORIENTATIONS)
            self.assertEqual(c.items[0],'Corrected Frenet'); self.assertEqual(i18n.choice(c),ORIENTATIONS[0])
            c=Combo(); i18n.add_choices(c,ANCHORS); c.index=2
            self.assertEqual(c.currentText(),'Area centroid'); self.assertEqual(i18n.choice(c),ANCHORS[2])
    def test_format_placeholders(self):
        with patch.object(i18n,'language',return_value='en'):
            self.assertEqual(i18n.text('BOP correcto; 4 columnas; error muestreado 1.2e-05 mm.'),'BOP passed; 4 columns; sampled error 1.2e-05 mm.')
            self.assertEqual(i18n.text('Preservar caras inicialmente planas (6/8)'),'Preserve initially planar faces (6/8)')
