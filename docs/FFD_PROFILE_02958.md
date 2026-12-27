# FFD CAD — selección directa y transición progresiva (0.29.58)

David valida la 0.29.57 en uso práctico: las zonas rígidas se mueven y
giran sin cambiar su forma. Solicita mejorar el panel y favorecer la
preservación de secciones en transiciones altas.

## Interfaz

Preservar geometría es la modalidad por defecto en nuevas jaulas.
Bloquear posición mantiene la opción anterior (XYZ). Al activar
Seleccionar elementos en el visor, clic izquierdo añade y derecho
elimina; la selección permanece activa. Se interceptan ambos botones
en el filtro del visor y existe respaldo Coin. Desactivar la casilla
para manipular nodos. Clic derecho en la lista elimina ese elemento;
Liberar todos limpia. No hay botones Añadir grupo ni Aplicar lista.

Los elementos del BRep fuente que comparten vértices topológicos se
agrupan automáticamente; los extremos separados conservan su independencia.
Como antes, envolventes conservadoras solapadas se mueven juntas.
En jaulas reeditadas se conservan los grupos guardados hasta editar la
selección; los identificadores refieren al BRep base, se pueden añadir
por texto + Intro y eliminar desde la lista. No se combinan ambas
modalidades en la misma jaula. El panel tiene ayuda breve contextual y
no usa los grandes cuadros de ayuda globales anteriores.

## Transición

Máximo normal = dos veces la diagonal del sólido fuente. Se conserva
un valor antiguo superior si estaba guardado. Para dos envolventes
rígidas separadas, entre media diagonal y dos diagonales se mezcla
progresivamente el campo original con un transporte de secciones
perpendiculares a la recta entre los centros de las envolventes.
La posición del centro sigue el campo FFD protegido anterior; la
rotación interpola las rotaciones rígidas de los extremos (sin interpolar
estiramiento). Las regiones protegidas tienen prioridad, con bandas
locales suaves. A máxima intensidad las secciones intermedias fuera de
esas bandas se transportan rígidamente en el campo matemático, no
necesariamente en el BRep reconstruido. El centro puede seguir una
trayectoria curva; no se exige que las secciones sean normales a la
tangente de esa curva ni se extrae el eje real de una pieza curvada.
No es un solver ARAP general. Con una, tres o más envolventes se mantiene
la transición 0.29.57. No es una regla de aceptación ni garantía de
sección exacta; se permiten aproximaciones y cambios longitudinales.
No se añaden parámetros al panel ni requisitos de volumen/perímetro.
Si falla el ajuste o validación, se conserva la gestión existente.

La propiedad CagePreserveForm activa el nuevo campo; al recomputar
jaulas de betas anteriores sin propiedad se conserva el anterior.
Al reeditar una jaula antigua, cambiar la transición activa la mejora.
Nuevas jaulas la incluyen por defecto en Preservar geometría.
CageRigidGroups y las restricciones XYZ anteriores siguen persistiendo.
Bend, mallas y el panel compartido UV no se modifican.

## Pruebas

- 70 pruebas unitarias: 44 realizadas correctamente, 26 omitidas por
  ausencia de OCP. Incluye comparación del campo de transición baja,
  dimensiones de secciones intermedias en el nuevo campo, extremos
  rígidos, otros números de regiones y rutas anteriores.
- Qt offscreen con visor simulado: clic izquierdo y derecho, captura de
  pulsación y liberación, agrupación topológica, cambio de modalidad,
  máximo, limpieza. Manipuladores previos CAD/mallas correctos.
- FreeCAD Linux nativo: prisma rectangular, tubo hueco y tubo con dos
  bridas, transición máxima. Los tres resultados fueron sólidos cerrados
  válidos sin avisos BOP en esas pruebas; las zonas seleccionadas
  presentan desviación muestreada despreciable. Se comprobó recomputación
  del resultado persistido en la prueba del prisma.
- No se ha medido la conservación de todas las secciones del BRep
  reconstruido; la prueba de distancias transversales es del campo.
  Queda pendiente el visor real en Windows, la pieza flexionada de David,
  geometrías complejas y cambios acusados.
