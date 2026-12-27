# FreeForm Tools 3D — beta 0.29.32: CAD orgánico

## Objetivo y alcance

La unidad de trabajo es un sólido BRep real, no una malla. La edición libre permite cambiar volumen, superficie y planitud; no intenta reproducir el volumen del sólido original después de una deformación deliberada. Preparación y subdivisión **exacta**, en cambio, deben conservar el dominio real de las caras. La beta modifica los caminos compartidos de preparación C0, subdivisión U/V, movimiento de nodos, jaula FFD, edición curva y, por reutilización del campo común, los modificadores axiales que pasan por la retícula general. Se mantiene la edición especializada de sólidos planos, el modo reglado y las opciones de planitud y elementos fijos. Si falla un editor especializado y no se pidió planitud/triangulación explícitamente, se puede crear una copia orgánica independiente. No se modifica la reconstrucción malla→BRep ni los algoritmos de triangulación/deformación de mallas. Tampoco se rediseñan las herramientas independientes de extrusión, inset, radios, offset, barrido, perfiles o tubos.

## Política dimensional

- Objetivo de ajuste de la retícula nativa: `max(0.01, min(0.1, diagonal × 0.001))` mm. El objetivo indica fidelidad **al campo deformado**, no al original. Una solución puede ser mucho más precisa; no se fuerza un deterioro de precisión.
- Nueva vía de contornos: rejillas bicúbicas de 9, 17, 33 y 65 muestras de interpolación por dirección, contrastadas en las muestras intermedias, los bordes recortados y las regiones reales. Cuando no puede alcanzar el objetivo preferido, se admite desviación muestreada hasta 0.5 mm con aviso explícito. No es una cota certificada de distancia global.
- Las curvas periódicas se abren mediante cortes exactos, conservando las superficies de soporte; el campo espacial común permite construir superficies B-spline con los recortes UV de origen, incluidos bucles internos. No se pretende un historial paramétrico original ni garantizar una superficie analítica de salida para una deformación no analítica. Plena conservación de planitud sigue siendo una opción cuando la retícula admite esa restricción.
- Cosido: intentos reales de 1e-7 a 0.05 mm, limitados también por el tamaño de las aristas (décima parte de la menor longitud positiva) y el ajuste geométrico. No se impone el mínimo de 0.01 mm a la identidad matemática de un vértice, un nudo o una costura. Son tolerancias topológicas internas, independientes de la tolerancia de modelado. No se escribe artificialmente una tolerancia en las entidades. Se registra margen intentado, método y máxima tolerancia nativa observada. El núcleo puede acumular tolerancias cercanas al doble del margen.
- Subdivisión exacta: el desacuerdo numérico de área/volumen ya no basta para rechazar una construcción cuya geometría se comprueba. Se para si falta cobertura, cambia la topología global, no queda un sólido válido o no hay ningún corte. Se conserva el soporte original. Contraste de recortes por pertenencia paramétrica y distancia (0.01 mm); contraste de la envolvente si hay discrepancia, cosido menos preciso o corte nativo (0.05 mm). El área y el volumen se registran como diagnóstico.
- Se intenta primero cosido, luego intersección compartida de regiones exactas mediante General Fuse (correspondencia uno a uno). Si no cierra, corte nativo sobre el sólido original (`Part.makeSplitShape`), capaz de ofrecer menos regiones que las solicitadas. Se avisa de las regiones obtenidas y previstas.
- La validación crítica exige un sólido cerrado, válido, de volumen positivo, una envolvente y conservación de topología (Euler; además de incidencia exacta en la vía compatible). En edición individual se contrasta la correspondencia inequívoca de vértices reales. Solamente el aviso clasificado `InvalidCurveOnSurface` se admite cuando la validación básica también es correcta; autointersecciones, errores desconocidos, topología inválida o sólido abierto se rechazan.
- Continuidad: 2° permanece como referencia de calidad en el antiguo motor, pero no bloquea la edición general nativa ni la jaula cuando se valida el sólido. Se informa de la desviación o de que la continuidad no pudo contrastarse. Las crestas expresamente protegidas y los elementos fijos conservan sus propias comprobaciones.
- Presupuestos: 1200 caras, 2400 vértices, 4800 aristas en la retícula general nativa y U/V, frente a 300/500/1200 en la antigua retícula de edición. La subdivisión admite hasta 4800 celdas previstas antes del recorte, contando el número de regiones efectivamente obtenidas. Muestreo directo/adaptativo hasta 3 millones de puntos, trabajo adaptativo 8 millones. No eliminamos los presupuestos de recursos. Las rutas especializadas heredadas conservan sus propios límites (por ejemplo, cortes en anillo con parámetros coincidentes).

## Uso y avisos

No se añade otro panel. J,V sigue siendo subdivisión U/V exacta o suave, y J,K la jaula. Cuando la compatibilización rectangular no es viable, el editor de elementos y la jaula recurren a la nueva vía de contornos CAD. La jaula puede abrir su panel desde la envolvente real sin forzar una retícula completa antes de mover. Si el suavizado rectangular falla, se intenta relajación laplaciana del grafo de vértices sobre los contornos CAD, con campo interpolado y protección de crestas; no es el mismo suavizado de cuadriláteros. Si no puede deformarse válidamente, se entrega la subdivisión exacta con aviso, **no** se afirma que se suavizó. La intensidad de relajación no corresponde a una tolerancia dimensional: se puede reducir si se desea menos cambio de forma o volumen.

Los avisos se muestran al calcular, se guardan en la propiedad `FFT3DGeometryWarnings` y se escriben en la consola cuando se acepta. El error de ajuste se informa en mm; no es una comparación de la forma editada contra la forma original. Las restricciones explícitas se verifican y pueden seguir provocando rechazo.

## Validación reproducible

Entorno de pruebas: FreeCAD 1.0.0, Open CASCADE 7.8.1, Linux. Se han usado formas generadas con el núcleo CAD, no modelos ajustados a los STL del usuario. No se ha ejecutado la interfaz gráfica de FreeCAD 26.3 de Windows. `tests/native_organic_02932.py` usa las clases CAD sin inicializar GUI y `tests/native_edit_cage_02932.py` importa las clases reales de edición y jaula con registro de comandos GUI sustituido por un stub. Las operaciones geométricas, selección de vértice y recomputación de FeaturePython se ejecutan realmente.

| Familia de prueba | Operación | Resultado |
| --- | --- | --- |
| Tubo oblicuo: 25×r10, 24° | Subdivisión 2×2 de todas las caras | 4 → 16, válido |
| Tubo oblicuo: 47×r7, 17° | Subdivisión | 4 → 16, válido |
| Tubo oblicuo: 16×r8, 27° | Subdivisión | 4 → 9 de 17 regiones previstas; corte parcial válido |
| Tres tubos oblicuos de arriba | FFD no lineal | 4 → 10, errores 0.00057, 0.00047, 0.00049 mm |
| Prisma cóncavo perforado | Deformación | 9 → 12, 0.00009 mm |
| Cilindro con resalte y agujeros de ejes distintos | Deformación | 13 → 31, 0.00063 mm |
| Cono perforado | Deformación | 4 → 10, 0.00044 mm |
| Toroide | Deformación | 1 → 16, 0.00081 mm |
| Tubo oblicuo alargado | Campo afín | 4 → 10, 0.00037 mm; vía ajustada |
| Tubo oblicuo | Edición de vértice | 10 → 10, ajuste 0.00962 mm |
| Error de integración inducido (solo se altera la lectura de área) | Subdivisión | Diferencia 9.05 mm², aceptada tras contrastar el dominio |
| Cubrir solo una fracción real de una cara | Validación | Rechazo correcto |
| Cara abierta presentada como sólido | Deformación | Rechazo correcto |
| Edición, FFD y FeaturePython reales | Prueba integrada | Sólido válido, guardado y recomputación OK |
| Suavizado público U/V de tubo oblicuo | Relajación alternativa, 25 %, sin protección | 4 → 16, error 0.00965 mm; cambio de volumen deliberado |

Todas las formas aceptadas de la batería nativa 0.29.32 superaron la comprobación BOP sin errores. La suite nativa de unificación 0.29.31 volvió a pasar sin fallos. La batería de 51 pruebas de regresión de jaula, relieve, subconjuntos, preparación y planitud terminó con 49 aprobadas y 2 saltadas (fixtures no distribuidos). Los avisos deliberados y las discrepancias simuladas no equivalen a aceptar cualquier defecto BOP.

## Límites pendientes

La deformación de recortes complejos sigue siendo aproximada; polos, costuras dobles mal definidas, B-spline muy oscilantes, cavidades internas de envolventes múltiples y autointersecciones pueden impedir obtener un sólido. Una subdivisión exacta parcial no promete una retícula cuadrangular uniforme. En la vía orgánica alternativa no está disponible el ajuste completo de planitud CAD del editor original; sí pueden fijarse elementos mediante las restricciones existentes y comprobarlas. La precisión de detección de detalles pequeños limita el cosido. La editabilidad de sólidos válidos tras operaciones booleanas posteriores depende del núcleo FreeCAD/OCCT; no se garantiza que cualquier operación posterior tenga éxito. El objetivo es abrir más posibilidades de modelado, no declarar universalidad para toda geometría imaginable. Los motores de mallas y conversión a sólido conservan su política de la beta anterior; su revisión global es una tarea separada.

### Regresión ampliada

La ejecución ampliada de 98 pruebas dio 87 aprobadas, 9 omitidas por falta de fixtures y dos incidencias. Una era una expectativa del adaptador de pruebas heredado sobre el límite de 500 caras: se restableció el contrato de ese adaptador (el motor nativo sigue usando 1200 regiones). La repetición de 12 pruebas específicas —incluidas esa limitación, rutas de editor y propagación— pasó completa. La segunda incidencia ocurre **antes** de llamar al workbench: `BRepOffsetAPI_MakePipeShell.MakeSolid()` devuelve `NCollection_Array1::Value` en la versión OCP del entorno; se reprodujo exactamente igual ejecutando el caso sobre la beta 0.29.31 sin modificar. No se contabiliza como aprobada ni se atribuye a este cambio. El test nativo integrado confirmó además la correspondencia del vértice movido (error máximo del conjunto de nodos 0.00201 mm), la recomputación de jaula y el suavizado público.
