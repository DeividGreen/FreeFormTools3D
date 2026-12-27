# BETA 0.29.38 — Control visual del tramo de torsión CAD

Base exacta 0.29.37 SHA256
`db8a8ac2d8d3674afddca1457e0a0802d50763b6761fcbda99a4e59b76bfd19c`.

## J, T y J, U
- Los dos marcos de plano, azul (inicio) y naranja (final), delimitan el
  tramo axial. Sus tiradores se sitúan en esquinas opuestas. Los marcos
  representan los planos de referencia, no un cálculo booleano de la sección.
- Elegir Porcentaje (%) o Distancia (mm). Los mm se miden desde el origen
  axial de la herramienta, no desde el cero global. En J,U, desde el extremo
  de coordenada menor; en J,T, desde el menor o mayor según inversión.
- El porcentaje interno no cambia al conmutar unidades ni al elegir eje:
  la distancia mostrada se recalcula según la longitud de ese eje.
- El tirador se proyecta sobre el eje, actualiza ambos formatos y evita
  cruzar los límites. Si se mira exactamente a lo largo del eje, se debe
  girar la vista o usar los campos numéricos. La edición manual conserva la
  validación previa de intervalos.
- El desplazamiento solo redibuja referencias y, en J,T, la vista teórica
  alámbrica. No ejecuta operaciones geométricas CAD costosas por cada
  movimiento. El resultado validado sigue en caché al cambiar solo unidades.
- Se reutilizan las técnicas de selección de la herramienta de inserción
  de sección en malla: proyección, tamaño de tirador, distancia y protección
  Qt ante sueltas perdidas. Se retiran callbacks, temporizador y capas al salir.
- Las propiedades del resultado paramétrico de J,U siguen siendo porcentajes,
  por lo que un objeto de versiones anteriores permanece editable.
- Los motores geométricos de FFD y las tres torsiones no se modifican.
  No se pretende resolver en esta actualización fallos de vaso, cono, etc.

## Pruebas
`tests/native_axial_controls_02938.py`: Qt y Coin reales en modo offscreen,
FreeCAD 1.0/OCCT 7.8.1 y proyección ortográfica simulada; dos paneles reales,
conversión de unidades, tiradores, límites, inversión, cambio de eje,
reutilización de caché, torsión CAD real, limpieza y edición de propiedades
anteriores. El original permanece intacto. Falta prueba de interacción
en la vista gráfica real de FreeCAD en Windows (incluidas navegaciones).

Suite de regresión anterior test_region + test_gizmo: 37 pruebas OK.
