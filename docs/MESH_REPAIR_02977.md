# BETA 0.29.77 — Reparación progresiva de mallas

Base: 0.29.75, no 0.29.76. La reconstrucción BRep nativa, el reconocimiento y las estrategias de recuperación no se han modificado. No se añade Node, WASM, mesh2cad, otro Python ni descarga obligatoria. Se mantienen los motores opcionales de unión de la base.

## Cambios

- La limpieza numérica rápida sigue disponible. El nuevo flujo trabaja sobre una copia de arrays y conserva de una etapa a la siguiente la higiene numérica, orientación coherente, retirada de una pestaña triangular inequívoca, soldado de frontera, cosido de uniones T y cierre por contorno planar o por FreeCAD. No publica una malla parcial.
- El cosido de uniones T adapta la idea del algoritmo de Untessellator: subdividir el triángulo vecino por los vértices colindantes no conformes, en lugar de tapar una falsa apertura. Busca cadenas de frontera, exige evidencia geométrica, disminución de defectos y comprobación exacta de las caras alteradas. Los casos con costuras ambiguas se difieren. Copyright y licencia MIT en vendor/LICENSE_Untessellator (upstream commit dd3a027f7b097d0aed57362896f95ad6dac9cf25, js/meshRepair.js).
- Los contornos simples se procesan por separado. Las tapas planas ya no se limitan a 64 aristas, 32 bucles o un 8 % del diámetro. Se conserva el borde exacto, se rechazan contactos impropios, se difieren contornos anidados ambiguos. El cierre nativo de agujeros no necesita comparar la nueva superficie contra material que no existía. Se exige conservar todas las caras antiguas, trazabilidad entre borde previo y parche (disco topológico), límites espaciales del contorno y auditoría exacta de lo añadido.
- Eliminar una faceta sobrante si tiene dos aristas libres, una arista triplemente ocupada y no hay otra faceta competidora para esa arista. La operación debe reducir defectos y no crear otros. No es una autorización de eliminar todas las facetas de una región defectuosa.
- Tolerancias internas calculadas sin redondear coordenadas. El cosido de frontera es conservador, con medidas relativas a escala y arista; los predicados exactos y la revisión nativa permanecen.
- El contador de caras retiradas y añadidas usa multiconjuntos, así que las copias duplicadas se representan correctamente.
- La inspección y las comprobaciones del panel reparador están separadas del límite de 300.000 triángulos de edición FFD (que se mantiene para subdivisión). La degeneración se comprueba de forma coherente y relativa a la escala de cada triángulo, no por el área absoluta de un triángulo minúsculo.
- Progreso por fases y cancelación cooperativa entre fases. Una llamada nativa de FreeCAD o un cálculo indivisible no se interrumpe a mitad. En cancelación no se crea una copia.
- El resultado final sigue pasando la comprobación topológica independiente, el kernel FreeCAD, la comparación de conectividad almacenada y la comprobación exacta de las facetas alteradas. Una advertencia de FreeCAD sólo se adjudica mediante la segunda opinión exacta ya presente en 0.29.75. El original se conserva y el informe de la copia incluye las etapas progresivas.

## Validación reproducible

Entorno de pruebas: Linux / FreeCAD 1.0.0, NumPy; sin piezas del usuario. La prueba nativa de reparación reproduce en headless las comprobaciones del panel y añade una auditoría global independiente de las salidas; no es una prueba de interacción GUI Windows.

16 casos de la auditoría:
- 13 reparaciones correctas, antes 9. Todas las salidas superan topología, validación nativa y auditoría global completa.
- 3 no intervenciones correctas: malla limpia, dos cuerpos separados, envolvente con cavidad.
- Cubo sin tapa: 10→12 caras, volumen 8000 mm³ y área 2400 mm², idénticos al cubo intacto.
- Esfera con hueco de seis triángulos: 826→830 caras; cierre nativo válido, sin intersecciones, error aproximado de volumen 0,0052 % frente a la teselación intacta.
- Pestaña sobrante: 193→192, geometría original del cubo recuperada.
- Unión T: 193→194; geometría original del cubo recuperada.
- Agujero grueso: 191→192 (antes 174 al retriangular la zona); ahora conserva todas las caras sanas.
- Defectos simultáneos (duplicado, orientación, agujero): 3072→3072; se registran las tres etapas.
- 10 variantes adicionales de cinco familias, rotadas, trasladadas y escaladas ×0,1 y ×10: las diez reparadas y auditadas.
- 11 nuevos tests unitarios: 11/11, incluyendo nueve variantes escala/densidad de unión T, cierre de tapas de hasta 72 aristas, combinación de defectos, geometría muy fina válida, contabilidad de duplicados, cavidad/cuerpos separados y diagnóstico de cubo cerrado de 303.372 triángulos.
- Suite seleccionada (reparación, exactitud, unión, FFD, recuperación, refinamiento adaptativo, localización): 100/102. Los mismos dos fallos preexistentes en 0.29.75: test_overlap_general_orientations y test_two_repairs_and_preserve_original en variaciones rotadas. No se modificaron sus expectativas ni los algoritmos involucrados. No se afirma que toda la suite del workbench esté validada.
- Regresión nativa BRep: cubo, perforación, cono y perforación rotada, los cuatro completos y 100 % de conservación analítica evaluada. Los archivos freeform_tools_brep_* coinciden byte a byte con .75.

Reproducción:
- tests/test_mesh_progressive_02977.py: pruebas NumPy; ejecutable con unittest.
- tests/native_mesh_repair_02977.py: 16 casos y 10 variantes, con FreeCAD Mesh y Part.
- tests/native_brep_without_external_02975.py: comprobación de regresión BRep.

## Límites pendientes (no disimulados)

- La nueva ruta acumulativa se aplica a una única componente conectada. La reparación de cada cuerpo de conjuntos multicuerpo complejos y clasificación de paredes opuestas/cavidades no se ha generalizado; se conserva el comportamiento de .75, incluidos los motores de unión y el rechazo de fusiones no justificadas. No se publica automáticamente una malla parcial.
- Los operadores avanzados de pliegues, intersecciones complejas, unión y retriangulación planar siguen disponibles como alternativas, con sus antiguos presupuestos y criterios de fidelidad para operaciones que modifican tejido existente. La aceptación por procedencia de borde sustituye la comparación estricta en cierres puros, no certifica cualquier remallado destructivo. El motor no puede deducir una forma desconocida detrás de un agujero.
- Para evitar bloqueos, se conservan límites de coste (60 s entre etapas del nuevo flujo, presupuestos de auditoría exacta por propuesta). No es un plazo total garantizado: los métodos heredados y llamadas nativas tienen sus propios presupuestos. No se declara "correcto" un cálculo exacto inconcluso.
- No se ha certificado cancelación dentro de FreeCAD ni la GUI de Windows/26.3.0. Tampoco se garantiza que cada configuración de malla real pueda repararse, ni que reparar una malla implique reconstruir todas sus superficies BRep.
