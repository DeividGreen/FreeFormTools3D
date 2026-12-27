# Compatibilidad de etiquetas de malla — BETA 0.29.56

## Validación práctica anterior (23/12/2026)

David ha confirmado que en 0.29.55 la empuñadura ya permite varias
flexiones sucesivas y que las modalidades de Bend funcionan en general,
tanto en CAD como en mallas. No hay evidencia de un aumento sustancial
del rango admisible de flexión en mallas: persisten casos de
autointersección con deformaciones intensas, incluso entre piezas
aparentemente similares. Se aplaza el estudio global de estos fallos.
También quedan pendientes los casos excepcionales de reconstrucción CAD.

La torsión total de la empuñadura validó a 55° (19.720 → 19.732
triángulos, error muestreado 0,01131 mm, variación de volumen −0,010 %),
pero al aceptar apareció «UTF8 conversion failure at
PropertyString::getPyObject()». El usuario observó el mismo fallo en
Sección axial y torsión de malla.

## Corrección general

La aceptación de las tres torsiones comparte una lectura directa de
la propiedad Label; otras herramientas también la leían sin protección.
Se reutiliza el mecanismo que funcionó en Bend mediante un módulo
común, freeform_tools_object_label.py.

- Las etiquetas Unicode válidas se conservan.
- Una etiqueta ilegible, vacía o con codificación inválida se sustituye
  por Name en la nueva copia o en el texto del panel.
- Si tampoco es legible Name, se usa Mesh como etiqueta neutra.
- No se toca el nombre ni la geometría del objeto fuente.
- Sólo se recuperan los errores correspondientes a lectura de texto;
  los fallos ajenos siguen la gestión normal de excepciones.
- Se conserva el import anterior utilizado por Bend.

Aplicado a torsión total, torsión localizada, sección axial y torsión,
jaula FFD de malla, edición directa de elementos (incluidas las
operaciones de sección y suavizado del mismo editor), inspección y
reparación, y conversión a BRep (panel ordinario y de desarrollo).

El código de los campos, tolerancias, reconstrucción, refinamiento y
validación geométrica es idéntico al de 0.29.55. No se introducen nuevos
parámetros ni restricciones.

## Comprobaciones

- 79 pruebas unitarias: lector de etiquetas, auditoría de lecturas
  directas, Bend, torsiones, edición, FFD, inspección, reparación y unión.
- Tres pruebas de integración con mallas nativas FreeCAD, Qt/Coin y
  anfitrión de tareas simulado: torsión total, localizada y con sección.
  Simulación de la excepción exacta de Label al aceptar; se verifica la
  transacción confirmada, resultado sólido, etiqueta de respaldo,
  fuente geométricamente intacta y correcta visibilidad.
- Los otros recorridos de lectura de etiquetas quedan cubiertos por la
  auditoría de código; no se ha repetido una prueba interactiva de cada
  herramienta en FreeCAD Windows.
- No se dispone de la empuñadura original con metadatos corruptos para
  reproducir la importación real; pendiente de la prueba de David.

## Pendiente

Mantener Bend tal como está. Estudiar más adelante, de forma transversal,
las autointersecciones y los límites de discretización en malla, la
reconstrucción BRep, la protección de elementos rígidos en FFD, la
planitud de caras en edición y la edición de secciones CAD.
