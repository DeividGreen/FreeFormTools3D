FreeForm Tools 3D — Historical development notes / Historial técnico

Versión pública actual: 0.29.82. Consulta README_ES.md, README.md y GUIA_RAPIDA.md para instalación y uso vigentes.
Current public version: 0.29.82. See README.md and docs/QUICK_START.md for current instructions.
El contenido siguiente documenta versiones anteriores y puede describir controles y límites ya sustituidos.

FreeForm Tools 3D — BETA 0.29.78

**BETA 0.29.78:** Cierre de contornos espaciales y preparación progresiva de envolventes; reconstrucción BRep nativa conservada. Sin instalar otro entorno. [Detalles](docs/MESH_REPAIR_02978.md).

**BETA 0.29.73:** Recuperación analítica regional y reparación localizada de pliegues de malla. [Detalles](docs/BREP_02973.md).

**BETA 0.29.72:** Recuperación híbrida de superficies analíticas nativas reconocidas. [Detalles](docs/BREP_02972.md).

**BETA 0.29.70:** Reconocimiento analítico ampliado y refinamiento periódico B-spline en dos direcciones. [Detalles](docs/BREP_02970.md).

**BETA 0.29.69:** Análisis visual de superficies de malla, comparación de tipos reconocidos y caras CAD nativas. [Detalles](docs/BREP_02969.md).

**BETA 0.29.68:** Corte CAD interactivo pasante sobre el visor: rectángulo, círculo o polígono; eliminar, conservar o separar material. [Detalles](docs/CUT_02968.md).

**BETA 0.29.67:** Inset adaptativo sobre caras curvas compatibles con polos, conservando el contorno UV original. [Detalles](docs/INSET_POLES_02967.md).

**BETA 0.29.66:** Recuperación compartida de costuras periódicas CAD, validada antes de ejecutar los motores existentes. [Detalles](docs/CAD_INPUT_RECOVERY_02966.md).

**BETA 0.29.62:** Inset curvo por margen adaptativo, con recorte sobre el soporte CAD original. [Detalles](docs/INSET_ADAPTIVE_02962.md).

**BETA 0.29.61:** Inset unificado, caras planas perforadas y margen aproximado sobre superficies curvas. [Detalles](docs/INSET_02961.md).

**BETA 0.29.60:** Operaciones sobre sólidos CAD: criterio común de avisos BOP clasificados. [Detalles](docs/SOLID_BOP_02960.md).

**BETA 0.29.48:** Flexión total CAD (J, O), ángulo y radio sincronizados, dirección transversal, tiradores y previsualización sombreada. [Detalles](docs/BEND_02948.md).

**BETA 0.29.47:** secciones axiales y torsión con extremos protegidos en mallas (J, U), cortes conformes incluso a 0°, extremos rígidos y vista previa de los cortes. [Detalles](docs/MESH_REGION_02947.md).

**BETA 0.29.46:** torsión localizada de mallas (J, T), dos modos de influencia, tiradores de tramo y refinamiento adaptativo de franjas estrechas. [Detalles](docs/MESH_LOCAL_TWIST_02946.md).

**BETA 0.29.45:** torsión total de mallas desde el mismo comando J, P, con refinamiento adaptativo y validación nativa. [Detalles](docs/MESH_TWIST_02945.md).

**BETA 0.29.44:** simplificación de herramientas; inspección y reparación accesible directamente desde Reconstruir malla a BRep. [Detalles](docs/TOOL_CONSOLIDATION_02944.md).

**BETA 0.29.43:** tiradores de radio que siguen la guía de tangencia, sincronizados para radio constante e independientes en los extremos del radio variable (J, Q). [Detalles](docs/EDGE_SMOOTHING_02943.md).

**BETA 0.29.42:** optimización por aristas y de sólido completo, superposición provisional y guía roja en caso de fallo (J, Q). [Detalles](docs/EDGE_SMOOTHING_02942.md).

**BETA 0.29.41:** guía ligera del redondeo, combinación de radios por caras y diagnósticos breves (J, Q). [Detalles](docs/EDGE_SMOOTHING_02941.md).

**BETA 0.29.40:** vista en directo del redondeo CAD, búsqueda de mínimo/máximo variable y máximos independientes por cara (J, Q). [Detalles](docs/EDGE_SMOOTHING_02940.md).

**BETA 0.29.39:** Suavizado de aristas (J, Q), panel simplificado, tiradores de radio y búsqueda nativa del mayor radio comprobado. [Detalles](docs/EDGE_SMOOTHING_02939.md).

**BETA 0.29.38:** planos axiales con tiradores y distancias intercambiables en porcentaje/mm en torsión localizada y con extremos protegidos (J, T / J, U). [Detalles](docs/AXIAL_CONTROLS_02938.md).

**BETA 0.29.37:** secciones axiales y torsión con extremos protegidos (J, U) generalizadas: superficies curvas, secciones perforadas y múltiples componentes centrales; validación BOP estricta. [Detalles](docs/REGION_02937.md).

**BETA 0.29.36:** torsión localizada J, T por selección de sólido completo, eje X/Y/Z, tramo de influencia y dos modos suaves. [Validación y límites](docs/TWIST_LOCAL_02936.md).

**BETA 0.29.35:** J, P admite selección del sólido completo, eje X/Y/Z y giro lineal; conserva las rutas anteriores. [Validación y límites](docs/TWIST_02935.md).

**BETA 0.29.34:** recuperación UV de recortes y cosido orgánico alternativo verificado, sin cambiar las rutas CAD y de malla existentes. Véase [validación y límites](docs/ORGANIC_CAD_02934.md).

**BETA 0.29.32:** motor común de preparación, subdivisión y deformación orgánica CAD, con contornos recortados, tolerancias adaptativas y avisos. Conserva las restricciones explícitas. Véase [validación y límites](docs/ORGANIC_CAD_02932.md).

BETA 0.29.29: partición conjunta de soportes analíticos y aristas nativas compartidas; véase docs/BREP_02929.md.

BETA 0.29.28: atlas local meridiano, toroides, recortes compartidos y validación topológica adaptativa; véase docs/BREP_02928.md.

BETA 0.29.27: partición de celdas analíticas, simplificación residual protegida y recuperación de planos originales; véase docs/BREP_02927.md.

BETA 0.29.26: reconstrucción híbrida regional de cilindros parciales y planos; respaldo anterior intacto. Véase docs/BREP_02926.md.

BETA 0.29.25: reconstrucción por revolución nativa (perfiles de eje a eje) y ruta visible de OpenSCAD portátil. Véase docs/BREP_02925.md.

BETA 0.29.24.1: integración portátil de OpenSCAD bajo demanda, Windows x64. Véase docs/MESH_REPAIR_02924_1.md.

BETA 0.29.23: unión conservadora de envolventes superpuestas con validación independiente. Véase docs/MESH_REPAIR_02923.md.

BETA 0.29.18: reconstrucción automática con intersecciones cilíndricas, perforaciones finitas y respaldo híbrido; panel simplificado conservado. Véase docs/BREP_02918.md.

Atlas radial cerrado de seis parches B-spline, experimental.
Experimental six-patch closed radial B-spline atlas.
GUIA_RAPIDA.md · docs/BREP_0297.md

FreeForm Tools 3D — BETA 0.29.6
Bandas periódicas adaptables y diagnóstico de sustituciones analíticas.
Adaptive periodic bands and explicit analytic replacement reporting.

FreeForm Tools 3D — BETA 0.29.5
Bandas B-spline periódicas de dos contornos en la opción experimental de superficies libres.
Periodic two-rim B-spline bands in the experimental freeform option.

FreeForm Tools 3D — BETA 0.29.4
Ajuste experimental de superficies B-spline de cuatro lados con tolerancia orgánica independiente.
Experimental four-sided B-spline fitting with a separate organic tolerance.
GUIA_RAPIDA.md · docs/QUICK_START.md · docs/BREP_0294.md · docs/BREP_0294_RESULTS.md

FreeForm Tools 3D — BETA 0.29.3
Reconstrucción de planos, cilindros, conos y esferas. Límites circulares compartidos y control de la conectividad al crear mallas.
Plane, cylinder, cone and sphere reconstruction. Shared circles and verified native mesh connectivity.
GUIA_RAPIDA.md · docs/QUICK_START.md · docs/BREP_0293.md · docs/BREP_0293_RESULTS.md

FreeForm Tools 3D — BETA 0.29.2
Reconstrucción analítica de planos y cilindros con contornos compartidos y control de desviación.
Analytic plane and cylinder reconstruction with shared boundaries and deviation checks.
GUIA_RAPIDA.md · docs/QUICK_START.md · docs/BREP_0292.md · docs/BREP_0292_RESULTS.md

FreeForm Tools 3D — BETA 0.29.1
Reconstrucción de regiones planas de mallas a BRep. Se conservan el original y los índices de triángulos pendientes.
Planar mesh-to-BRep reconstruction with source preservation and pending triangle IDs.
GUIA_RAPIDA.md · docs/QUICK_START.md · docs/BREP_0291.md · docs/BREP_0291_RESULTS.md

FreeForm Tools 3D — BETA 0.26.23
Recuperación adaptativa de pcurvas, normalización de envolventes cerradas y edición directa de parches UV con un polo.

FreeForm Tools 3D — BETA 0.26.22
Recuperación conservadora de inconsistencias de curvas sobre superficies en edición directa; reconstrucción previa y BOP final obligatorios.

FreeForm Tools 3D — BETA 0.26.21
Limpieza de paneles y ayudas emergentes; sin cambios en motores geométricos, comandos ni atajos. Base: BETA 0.26.18.

FreeForm Tools 3D — BETA 0.26.18
Fusión simultánea de parejas de vértices conectadas en el snap de aristas y caras. Base: BETA 0.26.16.

FreeForm Tools 3D — BETA 0.26.16
Snap con confirmación visible y fusión opcional de dos vértices conectados en poliedros planos del editor general. Base: BETA 0.26.15.

FreeForm Tools 3D — BETA 0.26.11
Jaula orgánica por etapas, tapas recortadas deformables, selección rectangular y copia de superficies. Base: BETA 0.26.10. Consulta el apartado final.

FreeForm Tools 3D — BETA 0.26.10
Jaula FFD directa experimental sin subdivisiones auxiliares en superficies compatibles (J, K). Base: BETA 0.26.8. Consulta el apartado final.

FreeForm Tools 3D — BETA 0.22
Restricciones geométricas por ejes globales XYZ. Consulta el apartado final.

FreeForm Tools 3D — BETA 0.19.4.3
Consulta el apartado BETA 0.19.4.3 al final.

FreeForm Tools 3D — BETA 0.19.4.1
Consulta el apartado BETA 0.19.4.1 al final.

FreeForm Tools 3D — BETA 0.19.4
Consulta el apartado BETA 0.19.4 al final.

FreeForm Tools 3D — BETA 0.19.3
Consulta el apartado BETA 0.19.3 al final.

FreeForm Tools 3D — BETA 0.19.1.1
Consulta el apartado BETA 0.19.1.1 al final.

FreeForm Tools 3D — BETA 0.19.1
Consulta el apartado BETA 0.19.1 al final.

FreeForm Tools 3D — BETA 0.19
Consulta el apartado BETA 0.19 al final.

FreeForm Tools 3D — BETA 0.18.2
Consulta el apartado BETA 0.18.2 al final.

FreeForm Tools 3D — BETA 0.18.1.8
Consulta el apartado BETA 0.18.1.8 al final.

FreeForm Tools 3D — BETA 0.18.1.7
Consulta el apartado BETA 0.18.1.7 al final.

FreeForm Tools 3D — BETA 0.18.1.5
Consulta el apartado BETA 0.18.1.5 al final.

FreeForm Tools 3D — BETA 0.18.1.4
Consulta el apartado BETA 0.18.1.4 al final.

FreeForm Tools 3D — BETA 0.18.1.2
Consulta el apartado BETA 0.18.1.2 al final.

FreeForm Tools 3D — BETA 0.17.5.1
Consulta el apartado BETA 0.17.5.1 al final.

FreeForm Tools 3D — BETA 0.17.1
Consulta el apartado BETA 0.17.1 al final.

FreeForm Tools 3D — BETA 0.16.3.2
Consulta el apartado BETA 0.16.3.2 al final.

FreeForm Tools 3D — BETA 0.15
Consulta el apartado BETA 0.15 al final. Los apartados anteriores documentan versiones históricas.

FreeForm Tools 3D — BETA 0.14
Consulta el apartado BETA 0.14 al final. Los apartados anteriores documentan versiones históricas.

FreeForm Tools 3D — BETA 0.10.1
Consulta el apartado BETA 0.10.1 al final.

FreeForm Tools 3D — BETA 0.9.1
Consulta el apartado BETA 0.9.1 al final.

FreeForm Tools 3D — BETA 0.8
Consulta el apartado BETA 0.8 al final.

FreeForm Tools 3D — BETA 0.7
Consulta el apartado BETA 0.7 al final para las nuevas herramientas.

FREEFORM TOOLS 3D — BETA 0.6
Complemento experimental de FreeCAD · interfaz en español

INSTALACIÓN EN WINDOWS
1. En FreeCAD abre Ver > Paneles > Consola de Python y ejecuta:
   print(App.getUserAppDataDir())
2. Cierra FreeCAD. Abre esa carpeta en el Explorador de Windows.
3. Dentro de Mod (créala si no existe), extrae la carpeta FreeFormTools3D.
   Debe quedar Mod/FreeFormTools3D/InitGui.py, sin una carpeta duplicada.
4. Abre FreeCAD y elige FreeForm Tools 3D en la lista de bancos de trabajo.
No se necesita instalar paquetes adicionales si FreeCAD incluye Draft y Pivy.

PRIMER ENSAYO
- Abre un documento nuevo y pulsa Crear trayectoria de prueba.
- Selecciona un vértice de la polilínea en la vista isométrica.
- Pulsa Mover vértice 3D. Aparece el manipulador XYZ y el panel de tareas.
- Arrastra la flecha roja X, verde Y o azul Z, con el botón izquierdo.
- Los campos XYZ son coordenadas absolutas globales en mm. Los campos ΔXYZ
  permiten editar el desplazamiento respecto a la posición inicial.
- Marca Paso de arrastre y define, por ejemplo, 1 mm si quieres cuantizar.
- La línea amarilla es una previsualización, no un objeto nuevo.
- Aceptar aplica la edición al objeto Draft; Cancelar la descarta.
- Ctrl+Z deshace la edición aceptada (si Undo está habilitado).
- Repite con otro nodo. Para un eje casi perpendicular a la pantalla, gira
  la vista o usa los campos numéricos.

PRUEBA NUMÉRICA
Los nodos iniciales son (0,0,0), (35,0,0), (65,30,0), (100,30,0) mm.
Selecciona el segundo y cambia su Z a 25 mm. Los otros tres deben quedar
inmóviles. Acepta. Guarda y vuelve a abrir el FCStd; debe conservarse la
trayectoria como objeto Draft estándar.

CONVERTIR SKETCH
Selecciona un sketch finalizado de segmentos rectos, conectados en una
única cadena abierta. Pulsa Convertir sketch a trayectoria 3D.
Se crea una copia independiente como Draft Wire; no se altera el original.
Si se superponen, selecciona el original en el árbol y pulsa Espacio.
Después selecciona un vértice de la copia y edítalo.

LÍMITES DE ESTA BETA
- Líneas y polilíneas Draft abiertas, sin soportes activos, redondeos,
  subdivisiones, chaflanes ni contenedores transformados para la edición.
- Una polilínea por operación; selección múltiple en Mover vértices 3D.
  Coordenadas globales, no locales.
- No se modifican sketches nativos ni restricciones de Sketcher.
- Conversión sin curvas, ciclos ni ramificaciones y sin enlace paramétrico
  al sketch de origen. Se conserva el original.
- El manipulador se dimensiona al iniciar; si cambias mucho el zoom,
  cancela y abre de nuevo el comando. Vista isométrica recomendada.
- La geometría original no se modifica durante el arrastre; se muestra una
  copia gráfica temporal. Cierra el panel antes de cambiar de documento.
- Un barrido por segmentos puede necesitar transiciones o suavizado para
  evitar discontinuidades y autointersecciones. No se garantiza el sweep.

ESTADO DE VALIDACIÓN
Sintaxis Python y funciones matemáticas verificadas fuera de FreeCAD.
No se ha podido ejecutar la interfaz de FreeCAD en el entorno de creación.
Primera prueba recomendada en un documento nuevo, no en un modelo de trabajo.
Si falla, abre Ver > Paneles > Vista de informe y Consola de Python y copia
el mensaje de error, indicando la versión exacta de FreeCAD (Ayuda > Acerca de).

DESINSTALACIÓN
Cierra FreeCAD y elimina Mod/FreeFormTools3D. Los objetos generados son
objetos Draft estándar, no dependen de una clase Python del complemento.

BETA 0.1.1: registro separado en módulo Python importable para evitar
la dependencia de __file__ en InitGui.py. No cambia la geometría.

BETA 0.1.2: corrección de SoSFRotation.setValue al dibujar las flechas XYZ.
Se utiliza eje de rotación y ángulo en radianes. Sin cambios en la edición
de la geometría ni en el registro del banco de trabajo.

BETA 0.2: DIBUJAR TRAYECTORIA 3D
- Abre un documento nuevo, selecciona FreeForm Tools 3D y pulsa Dibujar
  trayectoria 3D (primer icono). Vista isométrica: tecla 0.
- Con el modo de clics activado, cada clic izquierdo sin modificadores
  añade un punto sobre el plano global seleccionado. Amarillo: puntos
  confirmados. Azul: segmento provisional y punto bajo el cursor.
- XY fija Z, XZ fija Y, YZ fija X. Con Plano por el último punto, la cota
  es la coordenada del último nodo (cero si todavía no hay puntos).
  Desmarca esta opción para introducir una cota manual. Si el plano está
  casi de canto respecto a la cámara, cambia de plano o gira la vista.
- Ajustar clics redondea únicamente las dos coordenadas libres a múltiplos
  globales del paso; no altera la cota del plano ni los puntos numéricos.
- Puedes desactivar los clics para trabajar exclusivamente por números.
  Introduce XYZ y pulsa Añadir punto por XYZ para confirmar cada nodo.
  Absolutas: respecto al origen. Relativas: incrementos respecto al último
  nodo (o al origen si es el primero). No están limitadas al plano de clic.
  Los valores de entrada se reinician al último punto o a cero (relativas)
  tras confirmar un punto, quitarlo o cambiar el modo numérico.
- Quitar último punto permite corregir el dibujo. Aceptar crea una única
  polilínea Draft abierta con los puntos confirmados (mínimo 2). Cancelar
  no crea ningún objeto. No se admiten nodos coincidentes ni cierre.
- Después deselecciona la trayectoria, selecciona un nodo y utiliza Mover
  vértice 3D, como en la beta anterior. No hay nuevas dependencias.

ENSAYO NUMÉRICO BETA 0.2
Desactiva los clics y usa XYZ absolutas. Añade uno a uno estos puntos (mm):
  (0,0,0), (40,0,0), (40,0,30), (40,35,30), (75,35,45).
Pulsa Aceptar. Debe resultar una única cadena espacial de cuatro segmentos.
Comprueba que se puede seleccionar y desplazar un nodo con el manipulador.
En un segundo ensayo utiliza clics y alterna XY, XZ e YZ con la opción
Plano por el último punto activada. Activa paso 5 mm si lo deseas.
No se han probado todavía los nuevos callbacks ni el panel en FreeCAD real.

BETA 0.2.1: DIBUJO AUTOMÁTICO Y EDICIÓN TOPOLÓGICA
- Corrección de la vista previa de puntos: SoPointSet.numPoints (no
  numVertices). El listado y Quitar último punto se actualizan al confirmar.
- Automático según vista es el modo inicial. Las seis vistas principales
  seleccionan XY (superior/inferior), XZ (frontal/posterior) o YZ
  (izquierda/derecha). Se detecta la orientación real de cámara, también
  al cambiar por teclado numérico o cubo de navegación. En vistas oblicuas
  permanece el último plano, inicialmente XY. El plano activo se muestra
  debajo del selector. Sigue disponible la elección manual de los 3 planos.
- Con Plano por el último punto se conserva la coordenada fija del último
  nodo al cambiar de plano. Si la cota es manual, se reutiliza ese número
  en el nuevo eje fijo. Para atajos de vista, mantén el foco en la vista 3D.
- Eliminar vértice: selecciona un nodo y pulsa el nuevo icono rojo. Los
  nodos vecinos quedan unidos por un segmento. Mínimo dos nodos totales.
- Añadir vértices: selecciona una arista y pulsa el icono verde. Indica el
  porcentaje a lo largo de la arista (50% por defecto, desde el nodo de
  índice menor). Después puedes desplazar el nuevo nodo con Mover vértice.
- El mismo comando, con un extremo seleccionado, abre el panel de dibujo
  para prolongar la trayectoria original. Puedes añadir varios puntos
  mediante clics o XYZ. Quitar último punto elimina únicamente los nuevos
  nodos. Aceptar modifica el mismo objeto Draft; Cancelar no lo altera.
- Las ediciones de topología son transacciones deshacibles con Ctrl+Z.
  Aviso si hay objetos dependientes: al cambiar aristas/nodos podrían
  cambiar las referencias de subelementos. Prueba en una copia del modelo.
- Se mantiene el manipulador validado. En aquella beta no se admitían todavía splines,
  polilíneas cerradas ni selección múltiple. La GUI de las novedades no
  se ha ejecutado en FreeCAD real; ensayar primero en un documento nuevo.

BETA 0.2.2: CORRECCIÓN DE INSERCIÓN EN ARISTAS
Se corrige el formato del mensaje de posición (%) del cuadro de inserción.
No se modifican los algoritmos geométricos ni el resto de herramientas.


BETA 0.3: MOVER VARIOS VÉRTICES
- Selecciona un vértice y mantén Ctrl para seleccionar otros de la misma
  polilínea. Pueden ser consecutivos o no. Pulsa Mover vértices 3D
  (el mismo icono XYZ de las versiones anteriores).
- El manipulador se centra en la media de las coordenadas de los nodos
  seleccionados; el punto blanco indica ese pivote si hay varios nodos.
  Los nodos seleccionados se marcan en amarillo en la previsualización.
- Los campos XYZ representan la posición global absoluta del centro.
  La etiqueta delta indica el desplazamiento común. Si solo seleccionas
  un nodo, el comportamiento es el habitual.
- Arrastra una flecha, introduce coordenadas, activa Paso de arrastre
  o restablece la posición como en versiones anteriores. Cada nodo
  seleccionado recibe exactamente el mismo vector de desplazamiento.
- Aceptar modifica el mismo objeto Draft en una única transacción.
  Cancelar descarta la previsualización; Ctrl+Z deshace la operación.
  Se comprueba que no coincidan nodos y que Draft conserve las aristas.
- Por ahora no se permite seleccionar nodos de objetos diferentes,
  aristas ni objetos completos. Insertar, eliminar y prolongar siguen
  siendo comandos de selección individual. No hay rotación ni escala aún.

ENSAYO BETA 0.3
Crea la trayectoria de prueba de cuatro nodos. Selecciona P2 y P3 con
Ctrl + clic, pulsa Mover vértices 3D. El centro inicial es (50,15,0).
Introduce Z centro = 25. Tras aceptar los puntos deben ser (0,0,0),
(35,0,25), (65,30,25), (100,30,0). Comprueba deshacer, cancelar, mover
un solo nodo y mover dos nodos no consecutivos. Las pruebas automatizadas
(72) comprueban matemáticas y funciones con interfaces simuladas, no la
interacción gráfica de FreeCAD real.

BETA 0.4: TRANSFORMACIONES Y EDICIÓN PROPORCIONAL
El mismo comando Mover vértices 3D abre tres pestañas. Las flechas XYZ
siguen operativas desde cualquiera de ellas.
- Mover: XYZ absolutos y ΔXYZ editables (incrementos totales respecto
  al inicio de la operación, no incrementos acumulativos por pulsación).
  Ambos juegos de campos se sincronizan con el arrastre. Editar un eje
  no modifica los otros; se muestran cuatro decimales en mm.
- Girar / escalar: ángulos en grados respecto a los ejes globales XYZ,
  con pivote en el centro inicial de la selección. Escala uniforme por
  defecto; desmarca la casilla para ajustar cada factor por separado.
  Factor 1 no cambia nada; 0.5 reduce a la mitad y 2 duplica. Factores
  estrictamente positivos. Orden: escala, giro X, Y, Z, traslación.
  Para girar/escalar sin influencia proporcional, selecciona al menos
  dos nodos; un único nodo coincide con su pivote y no cambia al girar.
- Proporcional: desactivada por defecto. Marca Activar edición proporcional,
  ajusta el radio en mm y el tipo de influencia (Suave o Lineal).
  La distancia es euclídea 3D desde cada nodo original al seleccionado
  más cercano. Influencia 100% en los seleccionados, decreciente hasta
  cero en el radio; afecta también a giro y escala, con ángulos y factores
  interpolados. Los nodos cercanos afectados se señalan en cian.
- El pivote de la selección se desplaza con las flechas y los campos,
  pero los cálculos siempre parten de la geometría inicial. Restablecer
  transformación pone desplazamiento y giro a cero y factores a uno.
  Conserva las opciones de influencia, pero sin deformar la trayectoria.
- OK confirma en una transacción todos los nodos afectados, no solo los
  seleccionados; Cancel descarta la previsualización. Se rechazan nodos
  coincidentes y geometría no válida. Usa Ctrl+Z para deshacer.
- Giros y escalas son numéricos por ahora, no tienen aros/manijas gráficas.
  Se mantiene una sola polilínea Draft abierta por operación. La edición
  proporcional no crea nodos ni convierte segmentos en curvas suaves.

ENSAYO BETA 0.4
Crea la trayectoria de prueba. Selecciona P2/P3 y prueba ΔZ = 25,
restablece y prueba giro Z = 90°: el centro (50,15,0) no cambia.
Restablece y prueba factor uniforme = 2. Para la influencia, crea una
polilínea con puntos (-20,0,0), (-10,0,0), (0,0,0), (10,0,0), (20,0,0).
Selecciona el central, activa influencia radio 20 mm, y usa ΔZ = 10:
los Z finales deben ser 0, 5, 10, 5, 0 mm. Verifica Cancel y Ctrl+Z.
98 pruebas automatizadas (matemáticas y funciones con dobles de prueba)
completadas. La interacción real de las nuevas pestañas y el motor de
FreeCAD siguen pendientes de validación en la instalación del usuario.

BETA 0.5: ACCESOS DIRECTOS Y ALINEACIÓN SEGÚN VISTA
- Los tres comandos Mover, Girar y Escalar abren el mismo editor con la
  pestaña correspondiente activa. Se conservan las transformaciones combinadas.
- Edición proporcional: bloque común siempre visible debajo de las pestañas.
  Las flechas XYZ siguen siendo de desplazamiento; giro y escala numéricos.
- Alinear horizontal / vertical: en cámara ortográfica, selecciona dos
  vértices de una misma polilínea con Ctrl + clic. Cambia la vista con el
  teclado numérico y pulsa el icono. Elige mover ambos a la coordenada media,
  fijar el nodo de índice menor o fijar el de índice mayor (orden de la
  trayectoria, no de selección). Se conserva la profundidad de cada nodo.
  La alineación se aplica en pantalla, incluso en vista ortográfica oblicua;
  no crea restricciones persistentes. Para alinear según ejes globales, usa
  una vista principal. No se admite cámara de perspectiva cónica.
- Ejemplo: trayectoria de prueba, vista superior. Selecciona P2 y P3.
  Alinear horizontal, mover ambos: (35,15,0) y (65,15,0).
  Alinear vertical desde la geometría original: (50,0,0) y (50,30,0).
  Ctrl+Z deshace cada operación. Cancelar el diálogo no modifica la geometría.
- Si los nodos coincidirían después de la alineación, se rechaza la edición.

BETA 0.6: MODIFICAR LONGITUD DE ARISTA 3D
- Selecciona una única arista recta de una polilínea Draft abierta y pulsa
  Modificar longitud de arista 3D. No hace falta cambiar la vista.
- Elige longitud final o incremento ΔL, en mm. El cambio de modo conserva
  el objetivo. La ventana muestra longitud final, incremento y desplazamiento
  XYZ previsto de cada extremo. No hay previsualización gráfica en esta beta.
- Referencia: conservar el punto medio, fijar el primer nodo o fijar el
  segundo nodo (orden de la trayectoria). La dirección original se mantiene.
  Los demás nodos no cambian, pero los segmentos adyacentes se reajustan.
- Se rechazan longitudes no positivas, nodos coincidentes y geometría inválida.
  Aceptar modifica el mismo objeto Draft en una transacción; Cancel no cambia
  la geometría. Ctrl+Z deshace. Se avisa si hay objetos dependientes.
- Ensayo: trayectoria con nodos (0,0,0), (10,20,20), (40,20,20).
  La primera arista mide 30 mm. Fijar nodo 1 y ΔL=15 mm da (15,30,30)
  como nuevo nodo 2. Mover ambos y longitud 60 mm, desde la geometría inicial,
  da (-5,-10,-10) y (15,30,30). El nodo 3 no cambia en ambos ensayos.

BETA 0.7 — B-SPLINES ESPACIALES
================================
Tres nuevos comandos: Dibujar B-spline 3D, B-spline desde polilínea,
Mostrar / ocultar polos B-spline. Los comandos de polilínea se conservan.

1. Dibuja una B-spline directamente con clics o XYZ (mínimo tres polos).
   El modo automático de plano y las vistas del teclado funcionan como antes.
   La línea amarilla es el polígono; la curva azul previa se calcula a partir
   de los polos confirmados. Al aceptar se crean dos objetos vinculados en
   una sola transacción: polígono Draft y curva Part::FeaturePython.
2. Alternativamente, selecciona una polilínea Draft abierta de al menos tres
   vértices y pulsa B-spline desde polilínea. No se copia ni elimina el objeto
   original: queda vinculado como polígono de control. Los cambios posteriores
   de ese objeto se reflejan en la curva. La polilínea conserva su estilo.
3. Selecciona los vértices del polígono (no los de la curva) y usa Mover,
   Girar, Escalar, edición proporcional, alineación, añadir o eliminar nodos.
   El manipulador muestra el polígono provisional amarillo y una vista previa
   azul de la curva si esta está visible. Aceptar actualiza ambos mediante
   recompute; Cancelar no cambia el modelo. Si un polo coincide con el extremo
   de la curva, oculta la curva temporalmente con Espacio en el árbol para
   seleccionar el polo sin ambigüedad.
4. Selecciona la curva o su polígono y pulsa Mostrar / ocultar polos.
   Para un barrido, oculta el polígono y selecciona la curva azul como camino.
5. En las propiedades de datos de la curva, Degree (2 a 5) es el grado
   solicitado. EffectiveDegree informa el grado real, limitado a N-1.
   Curvas abiertas no racionales, nudos uniformes y extremos sujetos (clamped).
   Los polos intermedios no son necesariamente puntos de paso. El resultado
   geométrico es una única arista B-spline exacta de OpenCASCADE; la vista previa
   usa una evaluación discreta de de Boor solo para visualización.
6. Guarda y vuelve a abrir el FCStd con el complemento instalado para conservar
   el recálculo paramétrico. El complemento es necesario para recomputar la
   curva vinculada. No eliminar el polígono mientras se use la curva. Para
   exportar geometría independiente, selecciona la curva y exporta STEP/BREP.

Limitaciones: no se editan B-splines importadas ni sketches con splines; no hay
interpolación por puntos de paso, curvas periódicas, pesos ni edición de nudos.
Insertar/eliminar polos cambia el vector de nudos y puede alterar toda la curva;
no es una inserción de nudo que preserve exactamente la forma. Modificar la
longitud actúa sobre una arista recta del polígono, no sobre la longitud de arco.
El aviso de dependencias de las herramientas anteriores incluye la curva
vinculada. Evitar contenedores transformados (restricción anterior).

Prueba manual propuesta: crea una B-spline con polos (0,0,0), (25,0,35),
(50,30,10), (75,30,45), (100,0,0), grado 3. Mueve el polo central +20 mm en Z,
prueba cancelar, aceptar, Ctrl+Z, editar varios polos y guardar/reabrir.
Comprueba que al ocultar el polígono queda una sola arista curva. Prueba crear
una B-spline vinculada a una trayectoria de prueba ya existente.


BETA 0.8 — REDONDEOS CIRCULARES 3D
- Selecciona un vértice interior de una polilínea Draft abierta de segmentos
  rectos. Pulsa Redondear vértice 3D. Introduce el radio en mm (0 para quitarlo).
  Se muestra el máximo disponible, teniendo en cuenta los redondeos vecinos.
- Se crea una trayectoria Part::FeaturePython vinculada a la polilínea
  original. Es una única Wire de líneas y arcos circulares tangentes exactos,
  no una aproximación por segmentos. La polilínea se oculta sin eliminarse.
- Selecciona la trayectoria redondeada y pulsa Alternar control de redondeos
  para mostrar la polilínea original. Selecciona otro nodo y repite el comando
  para añadir otro radio o modificar el existente. Para volver a la trayectoria
  redondeada, selecciona el control y pulsa Alternar control de redondeos.
- También puedes modificar la lista Radii desde Datos (mm por nodo; extremos
  siempre 0). Los cambios de posición de los nodos recalculan la trayectoria
  al aceptar. Si los radios ya no caben, la edición desde FFT3D se rechaza.
- La edición del número de nodos se bloquea mientras exista el objeto de
  redondeos. Si necesitas cambiar la topología, elimina primero el objeto
  derivado (comprueba dependencias), no la polilínea de control.
- Los cambios hechos fuera de FFT3D pueden invalidar el objeto; corrige la
  polilínea o los radios. Un arco nuevo o eliminado cambia la numeración
  topológica y puede afectar a referencias y barridos dependientes.
- No se redondean por ahora esquinas de B-splines ni aristas ya curvas,
  polilíneas cerradas, retrocesos o esquinas colineales. Se conserva un
  tramo recto no nulo entre dos arcos vecinos. No hay previsualización
  gráfica de radios en el diálogo; el resultado aparece al aceptar.
- Prueba: dibuja (0,0,0), (30,0,0), (30,40,0), (30,40,50). Redondea P2
  con 10 mm y P3 con 8 mm. Deben quedar 3 rectas y 2 arcos, con radios
  distintos, en planos perpendiculares. Guarda y reabre con FFT3D instalado.


BETA 0.9 — CURVAS INTERPOLADAS Y TANGENCIAS
- Dibujar curva por puntos 3D: añade al menos tres puntos con clics o XYZ.
  La curva pasa por todos los puntos (a diferencia de la B-spline por polos de 0.7).
- Curva por puntos desde polilínea: selecciona una cadena Draft abierta, sin
  otra curva vinculada. Conserva la polilínea como geometría de control.
- Control de tangencias 3D: selecciona la curva interpolada o su control.
  En cada extremo puedes elegir Automática, Según segmento o Vector XYZ.
  El vector define dirección global, siempre en el sentido del recorrido desde
  el primer punto hacia el último; no su magnitud. La longitud de la derivada
  la calcula OpenCascade. El modo Según segmento sigue automáticamente la
  primera o última arista de la polilínea, incluso tras editar los puntos.
- Mostrar / ocultar control de curva: el icono anterior funciona en ambas
  modalidades de B-spline. Para mover puntos, selecciona los vértices de la
  polilínea de control, no los vértices topológicos de la curva.
- Mover, girar, escalar, editar proporcionalmente, alinear, insertar,
  eliminar o prolongar los puntos de paso recalcula la curva. Si una edición
  impide interpolar, se rechaza antes de modificar el documento.
- Al menos tres puntos distintos; curvas abiertas. Una curva puede presentar
  sobreoscilaciones o autointersecciones, que no se detectan automáticamente.
  No se impone continuidad G2 con una arista externa. No hay tiradores gráficos
  de tangencia ni control de magnitud en esta beta. El diálogo de tangencias
  recalcula tras aceptar; no previsualiza mientras editas los campos.
- Las curvas anteriores siguen siendo compatibles. Mantén instalado el addon
  para el recálculo de objetos FeaturePython guardados.
- Pruebas: python -m unittest discover -s tests -q (198 casos, incluidos 7
  opcionales con OCP si está instalado). OCP no es necesario para usar el addon
  en FreeCAD. La interfaz gráfica debe validarse en FreeCAD.


BETA 0.9.1 — TANGENCIAS DE B-SPLINES POR POLOS
- El mismo botón Control de tangencias 3D detecta la modalidad de curva.
  Selecciona la B-spline o su polígono de control (si solo hay una vinculada).
- Para curvas por polos, marca el extremo que quieras modificar. Selecciona
  Dirección actual, Vector XYZ o un eje global con sentido +/−. Ajusta la
  distancia entre el extremo y su polo adyacente en mm. La dirección final
  también sigue el recorrido, desde el penúltimo polo hacia el último.
- El segundo y/o penúltimo polo se recolocan; los extremos y los demás polos
  se mantienen. La curva y su control original se recalculan al aceptar.
  Previsualización temporal superpuesta sobre el modelo original; cancelar
  no cambia el documento. Ctrl+Z deshace la edición completa.
- Es un ajuste geométrico, no una restricción permanente. Mover después los
  polos extremos o adyacentes puede cambiar las tangencias.
- Con tres polos se comparte el polo central: ambas tangencias están ligadas.
  Se rechazan peticiones simultáneas incompatibles. Con dos polos no hay
  tangencias editables sin desplazar los extremos. Solo curvas propias abiertas
  por polos; no se incorporan todavía tiradores gráficos ni curvas importadas.
- Prueba: crea una B-spline con (0,0,0), (25,0,35), (50,30,10),
  (75,30,45), (100,0,0). Marca ambos extremos, +X y 20 mm. El segundo polo
  pasa a (20,0,0), el penúltimo a (80,0,0). Prueba cancelar, aceptar, Ctrl+Z,
  guardar/reabrir, y repetir el comando en una curva interpolada.
- Pruebas: python -m unittest discover -s tests -q (219 casos, incluidos
  5 nuevos con OCP). La GUI debe verificarse en FreeCAD.


BETA 0.10 — PERFILES PERPENDICULARES A TRAYECTORIAS
- Selecciona la trayectoria final (polilínea, spline por polos, interpolada
  o trayectoria con redondeos), no su polígono de control si quieres seguir
  la curva. Pulsa Perfil perpendicular a trayectoria 3D.
- Crea un círculo de radio exacto o un rectángulo de anchura y altura exactas.
  Para usar un sketch personalizado, selecciona el sketch y la trayectoria
  con Ctrl (orden indiferente). El sketch debe delimitar un único contorno
  cerrado y válido, sin agujeros. Su origen local XY se coloca sobre la ruta.
  No se modifica ni se oculta automáticamente el sketch original.
- Posición por porcentaje de longitud de arco (0, 100 = extremos) o por
  distancia recorrida en mm; puedes invertir el sentido de recorrido.
- El eje Z local del perfil es tangente al recorrido; el eje Y local apunta
  hacia la proyección de la referencia global Z, Y o X sobre el plano normal.
  El giro se aplica alrededor de la tangente según la regla de la mano derecha.
  Si la referencia es paralela a la tangente, se usa un eje alternativo y se
  muestra un aviso. Esta elección puede provocar saltos de orientación entre
  secciones; todavía no hay transporte paralelo ni minimización de torsión.
- El perfil es un objeto paramétrico Part::FeaturePython con un Wire cerrado.
  Está vinculado a la trayectoria y, si procede, al sketch. Selecciona el perfil
  creado y pulsa el mismo icono para editarlo. También puedes editar PositionMode,
  Percent, Distance, ReferenceAxis, Roll, Reverse y dimensiones en Datos.
- Si la ruta cambia, el perfil se recalcula. En modo porcentaje cambia la
  distancia absoluta; en modo distancia mantiene los mm desde el extremo
  elegido. Si la distancia supera la longitud nueva, el perfil queda inválido
  con un mensaje en Status hasta corregirla. En una esquina sin tangencia
  única se usa la dirección saliente (entrante al final).
- Puedes repetir el comando para crear varias secciones independientes.
  Usa la ruta y el perfil resultante (no el control ni el sketch original)
  en Part Sweep, o en Loft según el caso. No se garantiza el sólido final:
  las secciones pueden intersectarse y los barridos pueden fallar.
- Limitaciones: una cadena abierta y conectada, sin objetos dentro de
  contenedores transformados; perfiles cerrados de un solo contorno;
  diálogo con previsualización numérica, no gráfica. No incluye aún el
  asistente de barridos. Mantén instalado FFT3D para recalcular los perfiles.
- Prueba: dibuja (0,0,0), (30,0,0), (30,40,0), (30,40,50). Crea un
  círculo R5 al 50 %: centro (30,30,0), normal (0,1,0). Luego crea un
  rectángulo 12x6 al 100 %, gira 45 grados y modifica la ruta. Comprueba
  la actualización, Ctrl+Z, y guardar/reabrir. Repite en una B-spline.
- Pruebas: python -m unittest discover -s tests -q (242 casos, incluidos
  23 nuevos, 5 de ellos con OCP). La GUI y los objetos FreeCAD deben
  validarse en la instalación real.

BETA 0.10.1 — ANCLAJE DE PERFILES Y PREVISUALIZACIÓN
- Usa el mismo icono Perfil perpendicular a trayectoria 3D. Selecciona la
  ruta y el sketch cerrado con Ctrl, o selecciona un perfil existente para
  editarlo. Los sketches nuevos se centran por centroide de área; los
  perfiles de documentos anteriores conservan origen local y offsets cero.
- Anclajes: origen XY local, centro de caja envolvente local, centroide de
  área de la cara delimitada, coordenadas XY firmadas o vértice del sketch.
  Para anclar a un vértice, selecciónalo junto con la ruta antes de iniciar
  el comando, o elige VertexN en el desplegable (con coordenadas locales).
  El índice de vértice puede cambiar si modificas la topología del sketch.
  Revisa el anclaje tras eliminar o añadir geometrías al sketch original.
- Desplazamientos ΔX y ΔY firmados, en mm, respecto al punto de la ruta.
  Se aplican según los ejes locales del perfil DESPUÉS del giro. No modifican
  la distancia recorrida ni la normal de la sección. El giro ocurre en torno
  al anclaje, no al origen original del sketch. También están disponibles
  para círculos y rectángulos. El sketch original no se modifica.
- Previsualización temporal: contorno amarillo, punto de ruta azul; si hay
  desplazamiento, anclaje final verde y línea entre ambos. El perfil anterior
  permanece visible durante la edición. Cancelar elimina la previsualización
  sin cambiar el documento. Se mantiene la geometría CAD exacta al aceptar.
- Propiedades paramétricas nuevas: AnchorMode, AnchorX, AnchorY, AnchorVertex,
  OffsetX, OffsetY. Las cuatro coordenadas/desplazamientos son números en mm.
  AnchorX/Y solo se usan para Coordenadas XY, AnchorVertex solo para Vértice.
- Prueba: sketch rectangular con esquinas locales (20,10), (40,10), (40,30),
  (20,30). Origen: desplazado; centroide o caja: (30,20) sobre la ruta.
  Anclaje personalizado (20,10) o vértice correspondiente: esa esquina queda
  sobre la ruta. ΔX=5, ΔY=-3: anclaje se mueve 5 y -3 mm según ejes locales.
  Cambia giro, posición y geometría original; prueba cancelar y guardar/abrir.
- Se mantienen las limitaciones de BETA 0.10: trayectorias abiertas, un solo
  contorno cerrado sin agujeros, sin contenedores transformados. El centroide
  de un perfil cóncavo puede quedar fuera de su área. La referencia de vértice
  no garantiza persistencia ante cambios topológicos. La GUI necesita prueba
  en FreeCAD; la previsualización es gráfica aproximada, no geometría final.

BETA 0.11 — ASISTENTE DE BARRIDOS 3D
- Crea una trayectoria abierta con la herramienta de dibujo, B-spline o redondeos.
- Crea los perfiles vinculados con Perfil perpendicular a trayectoria 3D.
- Sección constante: un perfil en el 0 % (en el sentido elegido).
- Sección variable: perfiles en el 0 % y 100 %, y opcionalmente intermedios.
  Todos deben pertenecer a la misma trayectoria y usar el mismo sentido de recorrido.
  El asistente los ordena por longitud recorrida, no por el orden de selección.
- Selecciona la trayectoria o los perfiles (Ctrl) y pulsa Asistente de barridos 3D.
  Marca los perfiles a utilizar, elige sólido o superficie, orientación y transición.
- Pulsa Calcular y previsualizar barrido. Aparecen aristas provisionales amarillas
  y la comprobación de validez y volumen (si sólido). Aceptar crea un objeto
  paramétrico; Cancelar elimina la previsualización sin modificar el documento.
- Para editar, selecciona el barrido y pulsa el mismo icono. Para modificar perfiles
  o trayectoria, localízalos en el árbol y vuelve a mostrar los objetos con Espacio.
- Frenet corregido (predeterminado) reduce las rotaciones del marco de transporte;
  Frenet sigue el triedro de la curva. Ningún modo garantiza torsión cero.
- Transiciones: transformada, esquina recta, esquina redondeada; no todas las
  combinaciones de aristas y perfiles admiten todos los modos.
- El núcleo OCC recibe cada perfil con su posición explícita, sin corrección ni
  traslado automáticos. Los anclajes, giros y desplazamientos se mantienen como
  entradas del barrido. El resultado depende de la interpolación del núcleo.
- Limitaciones: un contorno cerrado por sección, igual número de aristas entre
  secciones, trayectorias abiertas sin contenedores transformados. El mismo número
  de aristas no garantiza compatibilidad. Evita radios muy pequeños, perfiles muy
  grandes, discontinuidades y autointersecciones. Esta beta no incorpora agujeros,
  espesores de pared, ramificaciones ni control manual de correspondencia de aristas.
  Si cambia la geometría y deja de ser válida, se vacía el barrido y se indica el
  error en Status. Las dependencias se conservan; corrige la geometría y recalcula.
- Prueba inicial: línea de 100 mm y círculos R3/R6 al 0 % y 100 %; sólido cónico
  truncado de volumen 2100*pi mm³. Después, una B-spline suave y tres círculos.
- Pruebas: python -m unittest discover -s tests -q (OCP opcional para pruebas de
  núcleo; no se necesita OCP adicional para instalar en FreeCAD).


BETA 0.11.1 — COMPATIBILIDAD FREECAD 26.3
El constructor del barrido se obtiene de Part.BRepOffsetAPI.MakePipeShell,
según el registro oficial de FreeCAD 26.3. Se conserva la selección explícita
de estaciones, los giros y los desplazamientos. Se admite también el alias
directo si alguna distribución lo ofrece. Sin nuevas dependencias.
Prueba: línea de 100 mm y círculos R3/R6 al 0/100 %; volumen teórico
2100*pi = 6597.3445725 mm³.


BETA 0.12 — BARRIDOS ENTRE PERFILES DE TOPOLOGÍA VARIABLE
- El asistente admite secciones cerradas con distinto número de aristas.
  Usa el mismo icono y procedimiento que en 0.11.1. No modifica los perfiles
  ni los divide manualmente: MakePipeShell resuelve la correspondencia.
- El listado indica el número de aristas de cada sección. Tras calcular,
  el resumen muestra las aristas por sección y avisa si la topología varía.
- Prueba: línea de 100 mm, círculo R5 al 0 %, rectángulo 10 x 8 mm al 100 %.
  Calcula, revisa la previsualización y acepta. Después prueba una B-spline
  suave con círculo, rectángulo y círculo; o sketches de 3 y 6 aristas.
- Se mantienen estaciones explícitas, anclajes, giros, modos de orientación
  y transición, previsualización y dependencias paramétricas. No se usa Loft
  como alternativa automática: el resultado siempre es un barrido guiado.
- No todas las combinaciones funcionan: la correspondencia automática puede
  generar torsiones o fallar. El asistente rechaza resultados no válidos;
  revisa también visualmente la forma aunque el núcleo la considere válida.
  Si falla, prueba perfiles de tamaño moderado, giros menores o una sección
  intermedia. Aún no hay correspondencia manual ni perfiles con agujeros.
- Los perfiles y barridos existentes conservan sus propiedades y no requieren
  migración. La interfaz real de FreeCAD debe validarse en la instalación.


BETA 0.13 — PERFILES CON AGUJEROS Y BARRIDOS HUECOS
- Dibuja en Sketcher un contorno exterior y uno o varios interiores cerrados,
  sin cruces ni contacto. Selecciona sketch y trayectoria con Ctrl, y crea
  el perfil con la herramienta habitual. Se mantienen anclajes y offsets;
  el centroide de área excluye los agujeros.
- Para un barrido constante basta un perfil inicial. Para uno variable,
  crea perfiles al 0 % y 100 % y opcionalmente intermedios. Todos deben
  tener el mismo número de agujeros, aunque su geometría pueda variar.
- Activa Crear sólido cerrado: se barren por separado el exterior y los
  canales, y se restan los sólidos interiores. Las bocas quedan abiertas.
- Para varios canales, se ordenan por centroide X local y luego Y local
  del perfil; no cambies ese orden entre secciones. No hay asignación manual.
- No se admiten islas, contornos exteriores múltiples, canales ciegos,
  aparición/desaparición de agujeros o modo superficie con agujeros.
- Se comprueban validez, volumen retirado y contacto entre canales; no se
  garantiza la ausencia de contacto tangencial con la pared exterior en
  todos los casos ni espesor uniforme. Inspecciona la geometría resultante.
- Prueba: línea 100 mm, sketch de dos círculos concéntricos R10 y R7,
  perfil al 0 %, barrido sólido. Volumen esperado: 16022.1225 mm³.


BETA 0.13.1 — EDICIÓN DIRECTA DE REDONDEOS
- Selecciona un arco circular de una trayectoria redondeada de FFT3D y pulsa
  Redondear / editar vértice 3D. Se identifica el nodo por su geometría, no
  por el número de arista. Se muestra su radio actual y el máximo disponible.
- Selecciona la trayectoria completa en el árbol (o un tramo recto) y pulsa
  el mismo icono para elegir un nodo interior de la lista, con su radio actual.
  Puedes añadir un redondeo nuevo o quitar uno asignándole cero.
- Se conserva el objeto y su propiedad Radii, los enlaces y los demás radios.
  Cancelar no modifica el documento; Ctrl+Z deshace la edición aceptada.
- Se mantienen los avisos de operaciones dependientes. Cambiar radios puede
  afectar a perfiles situados por distancia y a referencias de aristas.
- No se cambia el algoritmo de construcción ni el formato de objetos guardados.
  No hay previsualización gráfica del nuevo radio antes de aceptar.


BETA 0.14 — ORIENTACIÓN AVANZADA Y CORRESPONDENCIA DE CANALES
================================================================
Se conserva el mismo icono Asistente de barridos 3D. Selecciona la trayectoria
principal o un barrido existente y abre el asistente. Los modos Frenet corregido
y Frenet no cambian. Las opciones adicionales son:

- Binormal fija: especifica un vector global XYZ, con accesos +X/+Y/+Z. La
  dirección no debe ser paralela a la tangente de la trayectoria. Se comprueba
  en 101 posiciones de muestreo; el núcleo realiza la validación final.
- Guía auxiliar: dibuja una segunda trayectoria abierta que no toque ni cruce
  la principal. Selecciónala en el desplegable. La guía define la dirección
  normal mediante correspondencia por fracción de longitud de arco, sin
  forzar contacto con la superficie ni variar automáticamente la anchura.
  Invierte la guía si el recorrido empieza en el extremo equivocado. La
  previsualización incluye la guía en cian. Se conserva el enlace paramétrico.
- Correspondencia de agujeros: selecciona los perfiles con varios agujeros y
  pulsa el botón correspondiente. Se muestran índices de agujeros y centroides
  XY locales. Para dos canales, 1,2 usa el orden natural; 2,1 invierte la
  asignación. El campo vacío restablece el orden automático. La misma posición
  de la lista representa el mismo canal en todas las secciones. El orden se
  guarda por nombre interno de perfil en el propio barrido. Si cambia la
  topología o el orden de centroides, revisa la correspondencia. No se admiten
  canales que aparezcan o desaparezcan, ni canales que se crucen o solapen.

Prueba A: trayectoria (0,0,0) a (0,0,100), perfil rectangular 10 x 6 al 0 %.
Elige binormal +X; el volumen esperado es 6000 mm3.
Prueba B: misma trayectoria y perfil, guía (20,0,0) a (0,20,100). Selecciona
Guía auxiliar. La orientación final del rectángulo debe girar 90 grados
respecto al inicio (la guía no debe tocar las paredes del sólido).
Prueba C: perfiles rectangulares 20 x 12 con dos agujeros de radios 2 y 3,
centros locales (-5,0) y (5,0), inicio y final. Gira el perfil final 180 grados
sobre su tangente; indica 2,1 para el perfil final si los canales deben seguir
el mismo lado espacial y no cruzarse. Verifica las coordenadas del panel.

Los barridos anteriores mantienen sus modos y correspondencia originales.
No se cambia ningún sketch ni se sustituye el barrido por un Loft. La
correspondencia individual de aristas de cada contorno sigue siendo automática
por OpenCascade; la guía y la binormal afectan a la orientación, no fijan
pares individuales de aristas. La torsión cero y la ausencia de intersecciones
no están garantizadas para cualquier geometría. El estado del cálculo y la
previsualización deben revisarse antes de aceptar. La guía es un objeto
paramétrico adicional y no se oculta automáticamente al aceptar.

Validación: 347 pruebas unittest (326 anteriores + 21 nuevas), incluidas
pruebas OCP de binormal en curva, guía paralela, giro de 90 grados, guía
multisección y barrido hueco, y reasignación de canales. No se ha ejecutado
la interfaz gráfica de FreeCAD; las llamadas a su API se comprobaron contra
el código fuente y con dobles de prueba. No requiere instalar OCP en FreeCAD.

BETA 0.14.1 — Orientación suave y torsión angular
------------------------------------------------
El modo anterior «Guía auxiliar» sigue disponible sin cambios (motor nativo).
Para evitar oscilaciones del resultado nativo en determinadas instalaciones,
selecciona «Guía auxiliar suave». El nuevo método toma secciones explícitas por
longitud de arco relativa en ambas trayectorias; proyecta la dirección de la
guía en el plano normal y conserva el giro inicial del perfil. Interpola las
secciones mediante Part.makeLoft de grado máximo 3. No es un barrido nativo
exacto: las secciones son exactas, la superficie entre ellas es aproximada.

«Torsión angular» no requiere guía: conserva el marco inicial por transporte
paralelo discreto y añade un giro firmado de -720 a +720 grados. Leyes Lineal,
Suave (3t²-2t³) y Progresiva (t²). Las propiedades TwistAngle (grados), TwistLaw
y SampleCount son paramétricas. Secciones mínimas: 9–241, por defecto 41;
para torsiones elevadas se aumenta automáticamente la resolución.

Ambos modos nuevos: un perfil inicial constante (0 % en el sentido elegido),
trayectoria abierta sin esquinas vivas; admite perfil con agujeros en sólido,
con los mismos controles de validez y sustracción. Los perfiles múltiples
siguen usando los modos nativos. Se rechazan cambios de orientación grandes
entre muestras; aumenta la resolución o suaviza la guía si ocurre. No hay
control exacto del error de interpolación entre todas las muestras. La
transición en esquinas no se aplica a estos dos modos. Revisa la geometría.

Para probar la captura: selecciona el barrido existente, abre el asistente,
elige «Guía auxiliar suave», mantén la misma guía, 41 secciones y calcula.
Para torsión directa: perfil rectangular 10x6 mm en una línea de 100 mm,
«Torsión angular», 90° o 180°, ley Lineal. Volumen aproximado 6000 mm³.
La representación de los nuevos barridos avanzados usa desviación 0,05 y
ángulo 5° si el visor expone estas propiedades.

Se preservan los valores de AdvancedMode antiguos al abrir documentos.
Pruebas: 347 anteriores + 15 nuevas (9 de marcos y 6 con OCP real); incluyen
la B-spline interpolada de cinco puntos del ejemplo, guía recta, media vuelta,
90°, 180° y 720°. FreeCAD GUI no ejecutado en el entorno de pruebas.

BETA 0.15 — MANIPULADORES GRÁFICOS AVANZADOS
-------------------------------------------
Girar vértices 3D: selecciona uno o varios vértices del mismo polígono
Draft (Ctrl+clic), abre Girar y arrastra el aro rojo X, verde Y o azul Z.
Los tres campos numéricos se actualizan con el arrastre. El pivote sigue
siendo el centro inicial de la selección más su desplazamiento. Los aros
representan los ejes efectivos de la composición Euler X -> Y -> Z: si
ya existe rotación, los aros X/Y pueden quedar reorientados para ser
coherentes con los parámetros. Evita una vista con el aro de canto.
El paso de arrastre se expresa en grados (predeterminado 5°).

Escalar vértices 3D: arrastra el cubo al extremo de un eje. Alejarlo del
pivote aumenta el factor, acercarlo lo reduce. Con escala uniforme
activada, cualquiera de los tres cubos cambia XYZ conjuntamente; si
la desactivas, cambia solo el factor del eje seleccionado. Los ejes de
escala se reorientan por la rotación ya aplicada, pues la escala se
calcula antes de la rotación. Factores positivos de 0,001 a 1000.
El paso de arrastre se expresa en factores (predeterminado 0,1).
Los modos Mover/Girar/Escalar conservan los campos numéricos y edición
proporcional; al cambiar de pestaña cambia el manipulador. El radio de
influencia usa las posiciones originales. Un solo nodo no gira ni escala
respecto a sí mismo salvo influencia sobre otros nodos. Aceptar aplica
una única transacción; Cancelar descarta la previsualización.

Nuevo icono Manejadores gráficos de tangencia (22 herramientas en total).
Selecciona la B-spline o su polígono de control y pulsa el nuevo icono.
Verde: extremo inicial. Violeta: extremo final. Arrastra los cuadrados
con el botón izquierdo, en el plano de pantalla o restringiendo a X/Y/Z
mundial. Cambia la vista si un eje está paralelo a la cámara. Puedes
ocultar/mostrar los manejadores con la casilla del panel (también el
icono si sigue habilitado por FreeCAD durante la tarea). Restablecer
recupera la configuración inicial; Aceptar aplica y cierra; Cancelar
cierra sin cambios. La edición numérica anterior permanece separada.

Por polos: mueve el polo contiguo, manteniendo fijos los extremos;
con tres polos ambos manejadores comparten el polo central.
Por puntos de paso: modifica el modo del extremo arrastrado a Vector XYZ,
conserva todos los puntos y el modo del extremo no editado. La longitud
visual del manejador interpolado no controla la magnitud de la derivada
(el interpolador sigue normalizando la dirección y usando Scale=True).
No se almacenan manejadores permanentes ni restricciones nuevas.

Pruebas sugeridas: línea de (0,0,0) a (40,0,0), selecciona ambos extremos,
vista superior y arrastra aro Z 90°: resultado (20,-20,0) y (20,20,0).
Restablece o usa otra línea; escala uniforme 2: (-20,0,0) y (60,0,0).
Para tangencias dibuja B-spline con 5 puntos y restringe arrastre a X,
Y o Z. Comprueba los extremos y Ctrl+Z. Repite con interpolación y
comprueba que los puntos de paso se conservan. Prueba Cancelar y cambiar
de pestaña. Las vistas ortográficas/isométricas facilitan el arrastre.

Validación: 362 pruebas anteriores + 25 nuevas (18 matemáticas, 5 de
arrastre simulado y 2 con OCP real); 387 ejecutadas sin fallos. La GUI de
FreeCAD y Pivy/Coin no se han ejecutado en este entorno. Se conserva la
compatibilidad de objetos paramétricos; la edición directa de sólidos
queda para una beta posterior.

BETA 0.16 — Edición directa de vértices de sólidos poliédricos
Nuevo icono Editar vértices de sólido 3D. Selecciona uno o varios VertexN de
un único sólido (Ctrl + clic); abre el icono. Pestañas Mover, Girar, Escalar,
con los mismos manejadores, campos numéricos, pasos y edición proporcional.
Vista previa alámbrica; la comprobación BRep y BOP se ejecuta al aceptar.
La primera edición crea una copia independiente Part::FeaturePython y oculta
el original sin borrarlo. No hay vínculo de recálculo con el sólido original.
Se guardan BaseVertices, FaceTopology y VertexOffsets; se puede reeditar la
misma copia con el icono. Si recupera la planitud, recupera su cara original.
Las caras inicialmente convexas no planas tras editar se reconstruyen con
triángulos planos CAD (abanico de diagonales fijo); no es un objeto Mesh.
Alcance: un sólido, una envolvente, caras planas convexas de un solo contorno
sin colinealidades, aristas rectas, hasta 500 vértices y 500 caras originales.
No superficies curvas, redondeos, contenedores transformados ni referencias
topológicas persistentes garantizadas. Se rechazan geometrías inválidas.
Pruebas: cubo Part de 20 mm, mover vértice (20,20,20) a (20,20,30): 7 caras,
8 vértices; volver a Z20: 6 caras. Mover los cuatro superiores +10 en Z:
6 caras y 12000 mm³. Rotar los cuatro superiores 15° en Z: caras trianguladas.
Validación: 409 pruebas automatizadas (22 nuevas, 8 OCP). GUI FreeCAD pendiente.

BETA 0.16.1 — Reconstrucción de caras regladas sin triangulación
Mismo icono Editar vértices de sólido 3D. Nuevo desplegable Reconstrucción
 de caras: Triangulación (0.16) o Superficies regladas (conservar caras).
Por defecto, las nuevas copias usan Superficies regladas. Las copias 0.16
conservan Triangulación. Para cambiar una copia anterior, selecciona un
vértice, abre el editor y cambia el modo; acepta incluso sin mover el nodo.
Se almacena ReconstructionMode; CurvedFaces informa de las caras regladas.
Una cara convexa plana conserva su geometría plana. Si un cuadrilátero
pierde la planitud, se crea una superficie B-spline bilineal de grado 1,1,
con sus cuatro vértices y aristas rectas exactos. La vista previa muestra
isolíneas cian en esas caras. No se introducen diagonales. Se valida el
volumen con la integral de flujo, la topología, las aristas y BOPCheck al
aceptar. Si la cara se pliega, el sólido no es válido o se deforma una cara
no cuadrangular que pierde la planitud/convexidad, se rechaza la edición;
puedes reducir la deformación o elegir explícitamente Triangulación.
El modo no añade restricciones de coplanaridad ni transforma aristas en
curvas helicoidales. No equivale a una torsión que conserve las secciones.
Para un cubo de 20 mm, elevar un nodo superior 10 mm: 6 caras, 12 aristas,
8 vértices, volumen 9000 mm³. Rotar los cuatro superiores 45° o 90°:
6 caras y 4 superficies regladas; en 90° el área de la sección central
es la mitad de la inicial (200 mm²), volumen 5333,333 mm³. Recuperar la
planitud restaura las caras originales. Limitaciones de la base 0.16
sin cambios: un sólido poliédrico con caras convexas planas inicialmente;
no se admiten como fuentes independientes sólidos con caras curvas.
Validación: 427 pruebas automatizadas (409 anteriores, 18 nuevas, incluidas
8 pruebas geométricas OCP y 2 de compatibilidad de propiedades). La GUI
FreeCAD y sus enlaces Python a Part quedan pendientes de validación real.


BETA 0.16.2 — Preservación de planitud y bloqueo de vértices
En el mismo editor de sólidos, activa Mantener todas las caras planas
(desplazamiento). Se conservan las modalidades de reconstrucción 0.16.1.
Solo desplazamiento de uno o varios vértices; giro, escalado y edición
proporcional incompatibles con este modo. Restablece giro/escala y
desactiva la influencia proporcional antes de activarlo. Requiere que
todas las caras iniciales sean planas y convexas. Los vértices seleccionados
se desplazan exactamente según el vector solicitado. Los demás ajustes
son paralelos a ese vector, de signo libre, con mínima suma de cuadrados.
Se resuelve un sistema de restricciones lineales simultáneas mediante
proyección perpendicular al vector de desplazamiento. No requiere NumPy.
Vecinos por arista (por defecto): solo los nodos directamente conectados
a la selección pueden ajustarse; Todo el sólido amplía ese alcance.
Bloquear vértices abre una lista con sus coordenadas globales iniciales;
los seleccionados para mover no pueden bloquearse. Verde: ajuste automático;
gris: bloqueo; amarillo: selección original. Si las restricciones son
incompatibles, se conserva la última vista previa válida; amplía alcance,
desbloquea nodos o reduce la deformación si procede. La comprobación BRep
y BOP sigue realizándose al aceptar. No se triangula en este modo.
La planitud y el bloqueo son opciones de la sesión, no restricciones
permanentes del documento; los desplazamientos resultantes se almacenan
como VertexOffsets, igual que en 0.16.1. No hay migración de propiedades.
Cubo de 20 mm: selecciona (20,20,20), mueve +10 en Z, con vecinos por
arista: (20,0,20) y (0,20,20) suben +5, el opuesto queda fijo. 6 caras,
12 aristas, 8 vértices y 10000 mm³. Si bloqueas (20,0,20), el otro
adyacente sube +10. Si bloqueas ambos, el desplazamiento se rechaza.
En alcance global puede ajustarse un vértice en sentido contrario al
seleccionado. Para caras con más de cuatro vértices puede ser necesario
ese alcance. Los sólidos con caras ya deformadas no son compatibles con
esta modalidad hasta que recuperen planitud. No equivale a conservar
longitudes, ángulos ni volúmenes. Los otros modos siguen disponibles.
Validación: 452 pruebas automatizadas (427 anteriores y 25 nuevas,
5 de ellas con OpenCascade). Interfaz real FreeCAD pendiente de validar.


BETA 0.16.3 — Torsión suave de sólidos y numeración de nodos
-----------------------------------------------------------
- Mostrar numeración de vértices en los paneles de transformación, dibujo y tangencias.
  La numeración es la de los nodos internos, no necesariamente VertexN de FreeCAD.
  En el editor de sólidos se activa al abrir Bloquear vértices. Las etiquetas son temporales.
- Nuevo icono Torsión suave de sólido 3D: selecciona una cara extrema completa
  o todos sus vértices, de un prisma recto con dos bases poligonales convexas
  congruentes y caras laterales cuadrangulares. Ángulo total −720 a +720 grados,
  respecto a la normal que va de la base fija hacia la seleccionada.
- Las aristas longitudinales se generan con interpolación Hermite cúbica
  de la rotación angular lineal (tramos de hasta 10 grados), y cada cara lateral
  se construye como una superficie B-spline de grados (1,3) con esas mismas
  curvas frontera. Se conserva la topología y prácticamente la sección;
  la rotación helicoidal se aproxima, no se representa de forma analíticamente exacta.
- Se crea una copia independiente, con ángulo TwistAngle editable, sin modificar
  el original. Selecciona la copia en el árbol y abre el mismo icono para reeditar.
- La edición libre de sólidos de versiones anteriores sigue disponible; no se
  combinan aún las deformaciones arbitrarias de vértices con el sólido torsionado.
  La torsión no admite prismas huecos, bases distintas o sólidos curvos de origen.
- Prueba: cubo de 20 mm, selecciona cara superior, aplica 90 grados. Resultado
  esperado: 6 caras, 12 aristas, 8 vértices y volumen próximo a 8000 mm3.
  Las etiquetas y la vista previa se validarán en FreeCAD real.


BETA 0.16.3.1 — Corrección de continuidad BOP en la torsión suave
----------------------------------------------------------------
- La BETA 0.16.3 utilizaba nudos interiores triples en superficies cúbicas,
  clasificadas como C0 por OpenCascade aunque las tangentes coincidían.
- Se elimina exactamente un polo redundante por unión de tramos y se
  reduce la multiplicidad interior a dos. La representación CAD es C1,
  sin modificar la geometría interpolada ni la vista previa.
- Se mantiene la comprobación BOP completa de FreeCAD, la topología,
  la parametrización y las demás herramientas.
- Regresión reproducida con OCP: un cubo girado 15 grados daba ocho
  errores GeomAbs_C0. El nuevo método pasa la comprobación de continuidad
  y autointersecciones, además de las pruebas de volumen y topología.
- 472 pruebas automatizadas superadas; interfaz FreeCAD real pendiente.


BETA 0.16.3.2 — Corrección de numeración de vértices
--------------------------------------------------
- Etiquetas SoText2 inicializadas mediante setValue de una sola cadena,
  como en Draft, con alternativas para bindings Pivy diferentes.
- SoAnnotation aísla las etiquetas del resto del manipulador y evita
  depender del campo SoDepthBuffer.write. Si no está disponible, se
  usa un separador con control de profundidad opcional.
- El manipulador se dibuja antes de las etiquetas; si alguna etiqueta
  falla, se conserva la geometría y se emite un aviso en la consola.
- Sin cambios en la reconstrucción de sólidos, torsión ni numeración
  interna de nodos. Las etiquetas siguen siendo temporales.


BETA 0.17 — Edición directa de aristas y caras
- El icono de sólidos existente admite Vertex, Edge y Face, también mezclados con Ctrl. El pivote sigue siendo el promedio de los nodos únicos. Las diagonales trianguladas visibles son aristas seleccionables y una cara triangular selecciona solo sus tres nodos.
- Los contornos seleccionados se resaltan en naranja. Se conservan los modos reglado, triangulado, proporcional, planitud y numeración; la planitud sigue limitada a desplazamiento.
- Nuevo icono Extruir cara de sólido 3D: selecciona una cara plana completa. Distancia positiva según normal exterior, escala uniforme opcional. Se añade un anillo de caras y vértices, sin refinar ni fusionar caras coplanarias. La copia independiente se puede editar con el editor de sólidos. El factor 1 no cambia el ancho; 0,5 reduce la cara nueva a la mitad.
- La extrusión requiere un sólido con todas las caras planas convexas, sin agujeros, y conserva el original. No es una operación paramétrica vinculada a la fuente: distancia y escala definen la nueva base. Para cambiar el tamaño después, usa el editor o deshaz y vuelve a extruir. No se admiten retracciones ni extrusión simultánea de caras. La validación BOP se mantiene.
- Límites de 500 nodos/caras y de geometrías del editor siguen vigentes. No admite superficies arbitrarias ni sólidos torsionados.


BETA 0.17.1 — Edición combinada de caras planas y regladas
------------------------------------------------------
- Extrusión: en un sólido editable en modo Superficies regladas, solo la cara
  seleccionada debe ser plana, convexa y sin vértices colineales. Las demás
  pueden ser cuadrangulares regladas. Se conserva su geometría, sin convertir
  las superficies curvas en triángulos. La extrusión sigue siendo exterior,
  sobre una única cara completa, sin agujeros. Se valida BRep y BOPCheck al aceptar.
- Las nuevas copias extruidas pueden almacenar una base con caras regladas
  (BaseAllowsRuled); se mantienen los nodos y topología para futuras ediciones.
  Los documentos previos mantienen la validación original de su base.
- Preservación de planitud (desplazamiento): selector «Caras a conservar»: Todas
  las caras (estricto), o Solo caras inicialmente planas. Este último conserva
  las caras planas convexas al inicio de cada sesión; no obliga a aplanar las
  caras regladas. Si se ajustan nodos compartidos, una cara reglada puede cambiar
  de forma o recuperar su planitud. El alcance y el bloqueo siguen disponibles.
  El modo parcial se preselecciona si la geometría ya tiene caras no planas.
- Los sólidos de partida externos con superficies curvas arbitrarias, las caras
  cóncavas, las caras curvas a extruir y las retracciones no se incorporan en esta
  beta. Los límites de geometría y la comprobación BOP se mantienen.
- Pruebas: 511 anteriores + 22 nuevas, incluidas 6 con OpenCascade mediante OCP.
  La interfaz FreeCAD y su API Part requieren validación en la instalación real.


BETA 0.17.2 — Torsión suave localizada

- Nuevo icono independiente, junto a Torsión suave de sólido 3D. Selecciona una sola cara plana convexa de un sólido admitido.
- Gira la cara alrededor de su normal exterior, por el centro medio de sus nodos. Alcance axial en porcentaje (100 % = profundidad máxima desde su plano). Se muestra también en mm. Por defecto 75 %. La ley de giro quintica mantiene derivadas primera y segunda nulas en los extremos. Los puntos en el semiespacio exterior giran íntegramente; los que están más allá del alcance no giran. No es un radio esférico.
- Admite sólidos de caras planas convexas y sólidos reglados propios de FreeForm Tools 3D. Las caras con giro variable deben ser cuadrangulares; las caras sometidas solo a una transformación rígida pueden tener más o menos nodos. Se rechazan triangulaciones que no correspondan a la topología base.
- Las caras afectadas se reconstruyen como B-splines cúbicas tensoriales C1 con aristas compartidas. Las caras completamente fuera del alcance se mantienen geométricamente; una cara que cruza el límite se aproxima como una única superficie, con pequeñas desviaciones posibles cerca de la transición. No se triangula ni se añade topología.
- Bloquear vértices limita el alcance axial a la profundidad del nodo bloqueado más próximo. No es un bloqueo arbitrario independiente de la región: quedan fijos también los nodos más profundos. No se pueden bloquear nodos en el plano de giro o por delante.
- Vista alámbrica teórica y numeración; la comprobación BRep, BOP, topología y volumen (tolerancia relativa 0,2 %) se ejecuta al aceptar. Giro de -180 a +180 grados; si el alcance es muy corto para las caras actuales, se pide aumentarlo o subdividir.
- Nueva copia independiente, con BaseVertices, FaceTopology, TwistCap, TwistAngle, TwistReach (mm), LockedNodes. Selecciona su objeto y pulsa el mismo icono para reeditar; no admite todavía edición directa posterior de sus aristas curvas ni nuevas extrusiones sobre el resultado. Torsión prismática anterior permanece intacta.
- Para instalar, cerrar FreeCAD y sustituir la carpeta FreeFormTools3D por la del ZIP.

BETA 0.17.3 — Extrusión BRep sobre torsiones
El icono de extrusión detecta las torsiones del complemento y sus extrusiones BRep. Conserva las caras existentes y no refina los anillos. Cara de destino plana, convexa, recta, sin agujeros. Copia Part::Feature independiente; validación BOP y de volumen. El editor convencional aún no admite esta nueva copia.

BETA 0.17.4 — Edición directa de superficies curvas
El icono de editar sólidos detecta las torsiones del complemento y las nuevas extrusiones BRep. Mover, girar, escalar, numeración, selección mixta e influencia proporcional. El primer cambio guarda BaseBRep, BaseVertices y VertexOffsets; las siguientes ediciones recalculan respecto a esa base, sin copiar el objeto cada vez. Se admiten polígonos planos convexos y superficies B-spline cuadrangulares completas, polinómicas no periódicas de grado <=3. Los desplazamientos de esquina se interpolan bilinealmente en UV y se representan en la base B-spline mediante abscisas de Greville. Las caras no afectadas se conservan. Se comprueba el cierre, la conectividad y BOP; si no coincide se rechaza. No conserva necesariamente planitud, volumen, tangencia entre caras ni sección durante una edición arbitraria. El ajuste de planitud y la torsión localizada adicional sobre aristas curvas quedan pendientes. Una extrusión posterior sobre cara plana sigue disponible. El motor BRep se prueba con OCP; interfaz FreeCAD pendiente de validación.


BETA 0.17.5 — Torsión localizada BRep encadenada
- El mismo icono de torsión localizada admite ahora los sólidos de torsión
  prismática/localizada, las extrusiones BRep y las ediciones curvas.
- Selecciona una sola cara plana convexa de aristas rectas para añadir una
  torsión. Selecciona un objeto de torsión en el árbol, sin subelementos,
  para cambiar sus parámetros existentes. La nueva copia guarda BaseBRep,
  TwistFace, TwistAngle, TwistReach (mm), LockedNodes. No altera la anterior.
- Deforma la superficie polinómica original, no solo las esquinas. Las caras
  fuera del alcance se conservan; las de giro rígido se rotan sin aproximar.
  Las demás se aproximan con B-splines bicúbicas C1 y una malla de nudos
  común simétrica que incluye los nudos base. La profundidad máxima se
  acota mediante los polos de las superficies; puede ser conservadora.
- Se mantiene el mismo intervalo angular, bloqueo axial, numeración,
  vista previa teórica y validación de cierre, BOP, topología y volumen
  (0,2 %). Se rechazan geometrías que no se puedan coser correctamente.
- La nueva copia es reconocida por extrusión BRep y edición curva. El motor
  anterior para sólidos planos/reglados, la torsión prismática, el editor
  y la extrusión no cambian de algoritmo.
- Requiere un BRep de la familia admitida por 0.17.4. Las caras de giro
  variable deben ser cuadrangulares, completas, polinómicas no periódicas,
  de grado <=3 y continuidad C1 interior. No admite superficies arbitrarias
  recortadas, cilindros, agujeros, ni una cara giratoria no plana. El alcance
  muy corto o la resolución acumulada excesiva pueden exigir ajustes.
  Las regiones de una cara que cruza el límite son una aproximación.
- Las pruebas geométricas usan OCP, no el runtime GUI de FreeCAD.
- Instalación: cerrar FreeCAD y sustituir la carpeta FreeFormTools3D completa.


BETA 0.17.5.1 — Validación de extrusión BRep
Cuando el volumen global calculado por el núcleo difiere ligeramente por
la integración de superficies curvas, se conserva la comprobación BOP
y se verifica adicionalmente la extensión aislada y su intersección
booleana con el sólido original. Solo se admite la discrepancia numérica
si es como máximo del 0,2 %, la extensión tiene el volumen teórico y la
intersección válida no contiene sólidos. No cambia la geometría generada.
Los demás motores y formatos de objeto se mantienen.


BETA 0.18 — Subdivisión conforme de caras y aristas de sólido
============================================================
Nueva herramienta: selecciona una o más caras cuadrangulares o aristas de un
mismo sólido y pulsa Subdividir caras y aristas de sólido 3D. Una cara se
divide en cuatro subcaras; una arista inicia un corte en su mitad. Los cortes
se propagan por las aristas opuestas de las caras cuadrangulares adyacentes
hasta cerrar el recorrido, sin vértices colgantes ni triangulación. La vista
previa muestra todos los cortes (cian) y los nuevos nodos numerados (amarillo).
Aceptar crea una copia independiente y oculta el original; Cancelar no cambia
el documento. Una segunda subdivisión puede aplicarse al resultado.

Las caras planas siguen planas. Las B-spline completas se segmentan exactamente
en UV mediante Part.BSplineSurface.segment; no se vuelven a interpolar.
El corte es al 50 % paramétrico, no necesariamente a media longitud de arco.
Los sólidos planos y reglados simples conservan el editor convencional con
planitud selectiva; los de aristas curvas se almacenan mediante CurvedEditProxy
con BaseBRep y nodos estables, para editar los nuevos vértices. La extrusión y
las torsiones mantienen sus propias restricciones y validaciones.

Prueba: cubo de 20 mm. Subdividir una cara: 16 caras, 32 aristas, 18 vértices.
Subdividir una arista vertical en un cubo nuevo: 10 caras, 20 aristas, 12
vértices. Seleccionar las seis caras: 24 caras, 48 aristas, 26 vértices.
El volumen inicial se conserva (8000 mm3); mover después un nuevo vértice cambia
la geometría. Probar también en un cubo torsionado y extruir una subcara plana.

Alcance: una sola envolvente cerrada, caras convexas planas o B-splines
cuadrangulares completas no racionales ni periódicas de grado <=3. Las caras
atravesadas por los cortes deben ser cuadrangulares. Una cara triangular o
poligonal no atravesada puede permanecer intacta. Se rechazan parametrizaciones
incompatibles en aristas compartidas, topología excesiva (500 nodos o caras)
y resultados inválidos. BOP y control de topología/volumen al aceptar; el cálculo
numérico de volumen puede variar ligeramente al dividir superficies curvas.
No se admiten todavía cortes a porcentajes arbitrarios, múltiples cortes de
un anillo, ni subdivisión localizada sin propagación.

Validación: 614 pruebas en la regresión completa (597 anteriores + 17 nuevas),
y 19/19 en la ejecución final del módulo de subdivisión (dos adicionales).
Ocho casos de geometría real OCP; interfaz FreeCAD pendiente de prueba.


BETA 0.18.1 — Cortes en anillo avanzados y selector por arrastre
- Subdivisión: 1–12 cortes por dirección. Con un corte se introduce la posición UV 1–99 %. Con varios se usa distribución uniforme o desplazada (-90 a +90 % de sesgo, no una traslación literal). Invertir sentido de las aristas cambia el origen del parámetro. La previsualización y los recuentos se recalculan. Se conserva la geometría y se propagan los parámetros orientados; si dos selecciones imponen cortes incompatibles se rechazan. Siguen vigentes los límites y validaciones BOP de 0.18.
- Selector por arrastre: seleccionar primero un objeto en el árbol, abrir el icono nuevo, elegir vértices/aristas/caras y pincel/marco. Arrastrar botón izquierdo. Añadir, quitar o reemplazar por gesto. Radio de pincel en píxeles. La opción atravesar incluye geometría posterior; sin ella se usa el ray-pick de FreeCAD y proximidad al punto 3D. El marco usa vértices proyectados, muestras de aristas o centro de masa de caras; el pincel de caras usa ray-pick nativo muestreado. Aceptar deja una selección estándar; cancelar restaura la anterior. Cambiar el filtro limpia la selección. Los puntos cian/amarillos son ayudas temporales. No altera el documento ni el motor geométrico.
- Alcance: un objeto Part a la vez sin contenedor transformado; hasta 500 vértices, 500 caras y 1500 aristas. La selección visible es aproximada en siluetas y las aristas se muestrean; para seleccionar anillos completos es útil el marco con atravesar activado. El panel no es un modo de selección global permanente.
- Pruebas matemáticas y OCP; interfaz FreeCAD/Pivy pendiente de validación real.


BETA 0.18.1.1 — Corrección del selector por arrastre
- El selector conserva una referencia TopoShape de solo lectura y no una copia profunda. La comprobación isEqual requiere identidad interna TShape además de ubicación y orientación. La copia anterior causaba un falso cambio de objeto al pulsar/soltar o aceptar.
- Se mantiene la comprobación de que el objeto sigue en el documento activo y no ha cambiado.
- El contorno circular del pincel sigue al ratón incluso antes de pulsar. El marco se dibuja durante el arrastre. Rama gráfica independiente, no seleccionable; no consume eventos de navegación cuando no se está arrastrando.
- Sin cambios en los cortes en anillo ni en los motores geométricos. Usar botón izquierdo, sin Ctrl ni Shift. Para un anillo completo, vista frontal y Atravesar el sólido.
- Pruebas de callbacks simulados y de identidad real OCC; queda por validar la interfaz FreeCAD/Pivy.


BETA 0.18.1.2 — Atajos de teclado
---------------------------------
Atajos nativos de FreeCAD, personalizables. Pulsa J, suelta y pulsa la letra
indicada (no simultáneamente). Activa primero FreeForm Tools 3D y trabaja con
el foco en la vista 3D, sin otro panel de tareas abierto.
 J, G  Mover (Grab)       J, R  Girar        J, S  Escalar
 J, B  Selección por arrastre (pincel o marco)
 J, M  Editor de sólidos (pestaña Mover)
 J, E  Extruir cara       J, L  Subdivisión / Loop Cut
 J, T  Torsión localizada J, P  Torsión prismática
 J, C  Manejadores gráficos de tangencia
 J, F  Redondear / editar radio de trayectoria
 J, A  Longitud de arista de trayectoria
G/R/S abren el editor de trayectorias o de sólidos según la selección y
activan directamente la pestaña correspondiente. En una B-spline, selecciona
los polos o puntos de paso editables igual que antes. Se conservan las
validaciones, los paneles y la aceptación/cancelación de cada herramienta.
FreeCAD 26.3: Editar > Preferencias > General > Teclado (Keyboard). Busca
el nombre del comando y asigna o restaura el atajo. El complemento no escribe
las preferencias de teclado ni reasigna comandos de otros bancos. Los atajos
personalizados o de otros complementos pueden requerir resolver conflictos.
No se han modificado los algoritmos geométricos ni sus comprobaciones BOP.


BETA 0.18.1.3 — Secciones axiales y torsión con extremos protegidos
- Nuevo comando J, U. Selecciona el Body final o un sólido único en el árbol.
- Eje global X/Y/Z; dos posiciones porcentuales en su caja envolvente. Por defecto, eje mayor, 30 y 70 %.
- Giro 0°: crea dos cortes de las superficies sin eliminar material; se conservan los anillos.
- Giro distinto de cero: el tramo central debe ser un prisma recto poligonal, bases congruentes, laterales cuadrangulares; extremos rígidos, agujeros y redondeos intactos.
- No atravesar agujeros o ramificaciones en los planos. Seleccionar el extremo móvil mediante la casilla de inversión.
- El resultado es una copia BRep independiente, con BaseBRep y parámetros editables. Seleccionar en árbol y J,U para reeditar.
- La vista dinámica muestra los planos. Calcular y previsualizar geometría CAD valida y muestra el contorno alámbrico sin modificar el documento.
- No amplía aún el editor libre de vértices a caras con agujeros o cilindros; tampoco el Loop Cut general. No se asigna la marca CurvedBRep a sólidos de esta familia.
- No se cambia ninguno de los motores existentes. La comprobación BOP se mantiene.


BETA 0.18.1.4 — Subdivisión poligonal y cortes de tubos
- J, L: las caras planas convexas triangulares o de más de cuatro lados pueden subdividirse.
- Un corte al 50 % en todas las aristas de un polígono genera un nodo central y, si son convexas, subcaras cuadrangulares; la propagación continúa por cuadriláteros y termina de forma conforme en los polígonos.
- Cortes parciales, múltiples o asimétricos en polígonos pueden generar subcaras triangulares planas. No se elimina ni se aproxima la superficie original.
- Se mantiene el motor UV original para las caras cuadrangulares y B-spline admitidas.
- J, U con giro 0°: dos cortes axiales también en cilindros y tubos, incluyendo una sección plana conectada con contornos interiores. Se conservan las superficies analíticas.
- J, U con giro distinto de cero sigue requiriendo un tramo prismático recto poligonal sin agujeros.
- Los tubos subdivididos aún no admiten el editor general de vértices ni una torsión del tramo anular.
- Límite 500 caras/vértices; validación BOP; original conservado.


BETA 0.18.1.5 — Secciones circulares (J, H)
Seleccionar cilindro o tubo recto de radios constantes, con círculos completos, con o sin cortes axiales de J, U. Se crea una copia independiente; seleccionar nuevamente la copia para modificar sus secciones. Centro XYZ, normal (o giro incremental en eje global), radios exterior/interior, inserción a mitad del tramo siguiente y prolongación de extremos en su normal. Vista de secciones rápida y cálculo CAD explícito. Reconstrucción por loft por tramos, envolvente cerrada y BOPCheck. Las secciones de control son círculos exactos; las intermedias se interpolan, no se garantiza espesor constante ni continuidad G1 en uniones. La inserción en tramo curvo recalcula el loft y puede alterar ligeramente la forma. Un giro de 90 grados puede requerir mover el centro y disponer de espacio; las geometrías inválidas se rechazan. No se modifica el editor convencional, ni se promete edición arbitraria de cilindros en piezas complejas.


BETA 0.18.1.6 — Manipuladores de secciones circulares
J, H: panel de tubos. Elige un centro en la vista o en la lista.
J, G / R / S: abre el panel en mover centro, girar normal o escalar ambos radios, respectivamente, para un tubo reconocido. Los tres manipuladores son globales XYZ; la escala es uniforme.
J, E: abre el panel con el botón de prolongación del extremo enfocado. J, L: abre el panel con el botón de insertar sección enfocado. No aplican cambios automáticamente.
Las aristas de anillos pueden ser círculos o arcos B-spline del loft. Se asocian mediante muestras sobre el círculo de control. Si no se identifica una sección, selecciona el tubo en el árbol.
La casilla del eje muestra la trayectoria Hermite de construcción, centros numerados y permite elegir un centro por clic. Autoorientar estima normales mediante las cuerdas entre centros; afecta a todas las secciones y es opcional, solo durante la sesión. Al activar giro manual se desactiva la orientación automática.
Los campos de radios siguen siendo independientes. Los arrastres muestran controles, no reconstruyen el sólido hasta Calcular o Aceptar. Se mantiene la comprobación BOP y las limitaciones de 0.18.1.5.

BETA 0.18.1.7 — Extrusión de caras perforadas y contornos curvos
J, E: conserva el despacho de tubos y los dos motores de extrusión previos.
Si la cara no es compatible con los motores poligonales, abre el modo de
extrusión de contornos. Seleccionar exactamente una cara plana de un sólido
válido. Admite varios contornos cerrados, agujeros, arcos y caras cóncavas.
Distancia positiva, sección constante (sin escalado en esta rama).
Se extruye la cara completa; se elimina la base de unión de la extensión y
se cosen las caras nuevas con las caras originales no seleccionadas, sin
refinar ni eliminar las aristas de unión. Se comprueba la extensión aislada,
el volumen, la intersección booleana y el sólido final con BOP. Se conserva
el original oculto y el resultado es una copia BRep independiente.
No se admite extruir directamente superficies no planas en esta rama.
El editor libre de vértices aún no admite todas las geometrías analíticas.
En tubos reconocidos J, E sigue abriendo el editor de secciones circulares.
Pruebas: pletina de extremos semicirculares y dos taladros, extrusión superior
e inferior, sucesiva, cara cóncava, tubo, cilindro y pletina torsionada.

BETA 0.18.1.8 — Edición directa de taladros cilíndricos pasantes
J, D: selecciona una sola pared cilíndrica interior o una arista circular completa de su boca.
El panel indica las direcciones globales U y V perpendiculares al eje; introduce desplazamientos y diámetro.
La vista previa alámbrica no modifica el original. Calcular valida las dos bocas, el volumen del nuevo cilindro dentro del sólido cerrado y la envolvente resultante con BOP.
Se crea una copia independiente, manteniendo el original oculto. Se puede seleccionar otro agujero o reeditar el mismo en la copia.
Requiere cilindro completo, dos bocas circulares en caras planas perpendiculares al eje, sin avellanados ni taladros partidos o ciegos. No admite inclinación del eje ni edición directa de cilindros exteriores. No cambia los demás motores ni sus atajos.
Para tubos sigue disponible J, H. Para extrusión de caras perforadas J, E.

BETA 0.18.2 — Inset y extrusión negativa
- J, I: Inset local de una cara plana convexa, de aristas rectas, sin agujeros. Margen real en mm, perpendicular a cada arista. Se conserva el contorno exterior y el volumen; se genera un anillo de cuadriláteros y una cara interior. No se propagan cortes a las caras vecinas.
- J, E: distancia positiva conserva la extrusión anterior; distancia negativa crea un vaciado ciego recto de sección constante. El factor de escala se fija en 1 durante el vaciado. Se verifica el volumen del prisma, la contención, el contacto con otras caras y la validez BOP. No se admiten vaciados pasantes ni que alcancen otras caras. En tubos compatibles se conserva el comportamiento específico del editor de secciones.
- Se preservan las superficies no afectadas; la edición posterior de vértices depende de que el sólido cumpla los requisitos de los motores existentes. En sólidos poliédricos resultantes se puede continuar editando los nuevos nodos. En sólidos con cilindros o agujeros, la geometría se conserva, pero la edición general de vértices sigue limitada.
- El icono de polilínea de prueba desaparece de la barra y el menú principal; el comando interno sigue registrado para compatibilidad. Inset ocupa el sitio funcional liberado: 31 iconos visibles.
- Prueba: cubo de 20 mm, Inset superior de 3 mm; cara interior 14 × 14 mm. Extruir −5 mm: volumen 7020 mm³. Extruir +5 mm desde el Inset original: 8980 mm³.


BETA 0.19 — JAULA DE DEFORMACIÓN LIBRE (FFD)
------------------------------------------------
Nuevo comando J, K. Selecciona un sólido de caras cuadrangulares planas
convexas o B-splines bilineales (grado 1×1, no recortadas, 2×2 polos).
Límite inicial: 150 caras, una envolvente cerrada, sin agujeros en caras.
La jaula global XYZ utiliza 2–4 nodos por eje (8–64 nodos); por defecto 3³.
El botón Crear/restablecer descarta los cambios de jaula y aplica la resolución
indicada. La resolución no cambia hasta pulsar ese botón.
Clic en nodo, Ctrl+clic para añadir/quitar; lista de selección múltiple y capas
por eje. Selecciona varios nodos para girar o escalar respecto a su centro.
Manipuladores gráficos XYZ o incrementos numéricos; la escala es por eje.
La retícula verde es una vista de control de las superficies deformadas,
limitada a un muestreo de caras para facilitar la interacción. La vista CAD
valida el sólido real y dibuja sus aristas. La reconstrucción siempre usa
todas las caras; se conserva el número de caras, aristas y vértices.
El campo FFD de Bernstein se compone algebraicamente con cada cara bilineal.
Se reconstruyen superficies polinómicas B-spline, no triángulos. La jaula
controla la forma pero el sólido no interpola necesariamente sus nodos.
Se comprueba el jacobiano en una rejilla de muestras y la validez BOP del sólido.
No se garantiza volumen constante, espesor constante ni inyectividad global
solo a partir de las muestras. Se rechazan pliegues y sólidos no válidos.
La copia conserva el BRep original y las posiciones de control; selecciona
la copia en el árbol y vuelve a pulsar J, K para editar la misma jaula.
El sólido original se conserva oculto. Cancelar no cambia el documento.
Las caras de salida pueden superar el grado 3: los editores de vértices
y cortes anteriores solo admitirán resultados compatibles con sus límites.
No admite aún superficies cilíndricas, racionales, polígonos no cuadrangulares
ni superficies B-spline generales de grado superior en el sólido de partida.

Prueba: cubo de 20 mm, jaula 3×3×3, nodo 15 (X2 Y2 Z3) en (10,10,20).
Mover Z +8 mm: centro de la superficie superior a Z=22 mm, esquinas fijas.
Volumen teórico 8355,5556 mm³; 6 caras, 12 aristas, 8 vértices.
Restablecer jaula: seleccionar capa Z2 y mover X +6 mm.
Otra prueba: capa Z3 y giro Z 40°, o escala X/Y 1,3; Z 1.


BETA 0.19.1 — Compatibilidad con sólidos externos (primera fase)
- J,G / J,R / J,S: si el editor anterior no admite el sólido, se ofrece edición local de una tapa plana extrema, perpendicular a un eje global, con un único contorno cerrado y sin agujeros. El tramo se reconstruye mediante un loft de cinco secciones reales, con desplazamiento, giro XYZ y escala uniforme ponderados; fuera del alcance se mantienen las superficies originales. La reconstrucción del tramo es aproximada y no garantiza continuidad tangencial ni conservación de volumen. Valores moderados recomendados; el BRep y el solapamiento se comprueban antes de guardar. Edición numérica y previsualización, sin nuevos iconos.
- J,I: si el Inset poligonal no admite la cara, se ofrece Inset por escala uniforme de un único contorno plano cerrado, sin agujeros. En curvas no es margen constante; genera una cara central y una cara anular. Comprueba contención y separación de los bordes. J,E permite extrusión positiva o vaciado ciego cuando la geometría lo admite.
- J,U, giro cero: si las pequeñas diferencias de cuadratura numérica impiden validar los cortes de una superficie B-spline, se admite como máximo una discrepancia de 0,2 % solo si las dos diferencias booleanas entre el sólido original y reconstruido no contienen sólidos y son válidas. Las superficies del corte se conservan; los nuevos anillos no son automáticamente editables con todos los modificadores.
- Se admite un Compound/CompSolid que envuelve exactamente un sólido y conserva el orden de los subelementos; se rechazan otros elementos y envolventes abiertas. CurvedArray debe tener Solid=true.
- Jaula FFD general, subdivisión UV de caras recortadas, edición de aristas curvas arbitrarias, y giro de tapas inclinadas no extremos: pendientes. La jaula exacta anterior se conserva.
- Se mantiene el número de iconos de la BETA 0.19. No se altera el original.


BETA 0.19.1.1 — Correcciones en sólidos de contorno B-spline
- Extrusión de contornos: si las integraciones de área y volumen discrepan,
  hasta un 1 % como máximo, se exige la equivalencia por diferencias
  booleanas en ambos sentidos con una unión independiente válida y BOP.
  Se mantienen el rechazo de solapamientos, el cosido y la validación BOP.
- Editor de extremos: se conserva el loft original de cinco secciones.
  Si falla un desplazamiento puro, se intenta una transformación afín
  del tramo original con la sección de unión fija; puede haber un cambio
  de tangencia en dicha unión. Para los fallos de reconstrucción se prueban
  también siete y tres secciones. No se suprimen las comprobaciones BOP.
- Ante un fallo se verifica por separado el BOP de la geometría original.
  Se distingue un fallo heredado de uno durante la operación.
- No se añaden iconos. No se incorpora todavía una jaula general.


BETA 0.19.1.2 — Finalización de arrastres gráficos
- Protección Qt para finalizar el arrastre al soltar el botón izquierdo incluso sobre el sólido.
- Recuperación al mover sin botón pulsado, perder el foco de la aplicación o recibir un nuevo clic tras una liberación perdida.
- Aplicada a trayectorias, sólidos, jaulas FFD, tangencias y secciones circulares. No modifica la geometría ni confirma la operación; Aceptar/Cancelar siguen controlando el resultado.
- Sin cambios en los motores CAD, sin iconos nuevos.


BETA 0.19.2 — Preparación CAD
J, N (menú FreeForm Tools 3D, sin icono adicional): analiza BOP y separa nudos C0 de caras B-spline rectangulares UV; reconstruye contornos planos afectados. Crea copia independiente solo si supera BOP, contraste de volumen (0,1 %) y dimensiones. Sin OCP externo en FreeCAD. No repara arbitrariamente recortes, periodicidad, autointersecciones reales ni sólidos inválidos.

BETA 0.19.3 — Subdivisión CAD exacta U/V
J, V: menú Subdivisión CAD exacta U/V. Selecciona caras o el sólido completo.
1–16 regiones por dirección (2 regiones = 1 corte), alcance: caras elegidas,
caras curvas o todas. U/V son parámetros locales. Se usan parches exactos
de las superficies y recorte por intersección si la cara tiene otros límites.
Cosido y comprobación BOP; si la geometría original no supera BOP, usar J, N.
No se cambia el original; se genera una copia BRep independiente.
J, L mantiene cortes tradicionales y ofrece U/V en caras no compatibles;
J, V fuerza la nueva modalidad, incluyendo superficies cilíndricas.
Límites: 500 caras/500 vértices/1500 aristas; el cosido puede fallar en
recortes complejos, singularidades o bordes incompatibles. No suaviza ni
confiere por sí solo edición libre general de vértices o anillos.
Subdivisión orgánica con suavizado: próxima fase separada.


BETA 0.19.4 — Edición de subdivisiones curvas e Inset por margen
J,G / J,R / J,S / J,M: los editores anteriores se conservan. Cuando no
pueden editar un sólido, se intenta un nuevo motor de parches UV. Usa
la selección de vértices/aristas/caras y los manipuladores existentes,
con transformación afín por nodo y pesos lineales/bilineales en el
interior de las aristas/caras. Incluye edición proporcional por distancia.
Los parches curvos deben ser rectangulares UV, con cuatro aristas y
cuatro vértices distintos. Las tapas planas recortadas pueden tener
contornos múltiples, pero sus bordes deben permanecer coplanares.
Para cilindro o barrido: J,V, todas las curvas, U=4 V=3; selecciona
un nodo intermedio, una arista, una cara lateral o un anillo con Ctrl.
Para CurvedArray: J,N y J,V, todas las curvas, U=2 V=2.
El resultado es una copia BRep con B-splines bicúbicas ajustadas a la
geometría deformada, no una malla. Se reconstruyen también las caras
no seleccionadas para obtener aristas compatibles; no se garantiza
conservar sus superficies analíticas ni continuidad tangencial G1/G2.
Error objetivo de ajuste en puntos de comprobación: escala del modelo
x 0,0001, limitado a 0,00001–0,005 mm (no cota global certificada).
9/17/33/65 muestras por dirección, con límites de memoria. El cosido
y BOP deben pasar; se comprueban números y conectividad de elementos.
Límites: 150 caras, 500 vértices, 600 aristas; costuras cerradas, polos
degenerados, superficies curvas recortadas y caras con más de cuatro
aristas pueden requerir subdivisión adicional y aún no están admitidos.
Una tapa plana recortada no se puede deformar fuera de su plano salvo
una transformación coplanar de todo su contorno. Selecciones grandes
pueden tardar al calcular CAD. La previsualización alámbrica no es una
validación hasta pulsar Calcular o Aceptar. Reedición sobre copia nueva.
J,I: conserva Inset poligonal exacto. Para caras planas de un contorno
curvo o cóncavo, ofrece margen interior en mm (offset 2D) o escala
uniforme. Comprueba contención antes de dibujar; por defecto margen
si la escala 0,75 no cabe. No admite contornos interiores múltiples
ni offsets que se dividen en varias regiones. Ejemplo: sector de tapa
anular de tubo R10/R6, J,I margen 0,5 mm. Original intacto y BOP obligatorio.
Sin iconos nuevos. Suavizado y jaula general quedan para fases futuras.


BETA 0.19.4.1 — Compatibilidad de retículas U/V y caras planas
-------------------------------------------------------------
- J,G / J,R / J,S / J,M: si las tapas subdivididas han añadido aristas en los lados de un parche rectangular UV, se propagan cortes exactos hasta obtener parches conformes. No se altera el original.
- Se muestran los recuentos de caras antes/después; al confirmar una transformación se guarda una copia con la nueva topología. Selección de la cara/arista original incluye los nodos nuevos de esa región.
- Las caras planas de contorno simple de cuatro aristas compatibles pueden curvarse mediante interpolación Coons y ajuste B-spline. Si permanecen planas se reconstruyen como planos. Se mantiene la comprobación BOP y de conectividad.
- Sigue sin admitirse toda deformación de caras recortadas de tres o más de cuatro aristas, con agujeros, polos o contornos UV no rectangulares. Límites: 150 caras, 500 vértices, 600 aristas; propagación acotada a 12 iteraciones.
- J,T: mensaje más explícito si el motor de torsión localizada rechaza el sólido completo; no amplía todavía el motor de torsión.
- Se conservan las herramientas anteriores, sin iconos nuevos.


BETA 0.19.4.2 — Edición suave experimental de subdivisiones CAD
================================================================
Nueva casilla «Preservar continuidad de superficies (experimental)» en el
panel de edición general UV (J, G / J, R / J, S / J, M). Sin marcar por
 defecto, para mantener el comportamiento de 0.19.4.1. No añade iconos.

- Campo espacial de desplazamientos RBF poliarmónico r^3 con término afín.
  Todas las superficies y aristas usan el mismo campo. Los desplazamientos
  de los nodos seleccionados y no seleccionados se respetan; con edición
  proporcional, también se respetan los desplazamientos que esta calcule.
  No es un suavizado de malla ni una conversión a triángulos.
- El modo suave interpola las posiciones nodales resultantes de mover,
  girar y escalar. No garantiza una transformación rígida de toda la región
  entre nodos; puede influir en regiones vecinas aunque sus nodos no se muevan.
  El modo directo conserva su ley de transformación anterior. Si el giro
  no cambia las posiciones nodales, el modo suave no lo admite.
- Las aristas y parches se ajustan a B-splines y se cosen. Se comprueba
  BOP, topología, posiciones de nodos y error posicional muestreado. Las
  uniones con ángulo original de planos tangentes <= 1 grado en 13 muestras
  interiores deben tener ángulo <= 2 grados en las muestras del resultado.
  En las aristas con ángulo original >= 15 grados en todas las muestras se
  exige conservar al menos min(10 grados, mitad del ángulo mínimo original).
  No es prueba analítica de G1 ni G2. No repara quiebros preexistentes.
- Se reintenta a mayor resolución cuando falla la comprobación angular,
  dentro de los límites existentes. Se rechazan geometrías ambiguas o
  degeneradas, tapas no reconstruibles, ajustes insuficientes y resultados
  no válidos. No se aplica automáticamente el modo directo ante un fallo.
- Se guarda una copia independiente, con FFT3DSmoothEdit y
  FFT3DMaxTangentAngle en sus propiedades de datos; la vista previa amarilla
  representa las aristas deformadas, no la superficie CAD renderizada.
- La casilla solo aparece en el editor general UV, no en los editores
  especializados de sólidos planos, tubos o familias paramétricas. No se
  modifica todavía J, T (torsión), extrusión ni Inset.

Pruebas recomendadas en FreeCAD:
A) Abrir el barrido sencillo original, seleccionar la subdivisión de 18
   caras (anterior a las ediciones), seleccionar una sección de cuatro
   aristas o sus cuatro vértices, escalar en modo directo y en modo suave
   partiendo de la misma pieza. Comparar uniones y validar BOP.
B) Mover un vértice 1 mm, girar una selección de varios nodos 5-10 grados,
   y desplazar una sección 2 mm. Comprobar la vista previa y las propiedades.
C) Cilindro, cilindro hueco y empuñadura: subdividir como en 0.19.4.1,
   probar desplazamientos moderados, comprobar las tapas y aristas vivas.
D) Barrido complejo: reducir el radio circular de 5 a 3 mm y recalcular.
   La trayectoria original tiene radio mínimo muestreado de 3,58 mm; la
   geometría de 5 mm falla BOP antes de subdividir. Preparar CAD no corrige
   autointersecciones. No se ha eliminado la validación BOP.
E) Desmarcar la casilla y verificar regresión del modo directo. Cancelar
   una operación o forzar una transformación excesiva: no perder original.

Pruebas automatizadas: tests/test_smooth_edit.py. El archivo de FreeCAD del
usuario no se distribuye; puede indicarse con FFT3D_SMOOTH_FIXTURE.
Hoja de ruta revisada: 0.19.4.2 edición suave experimental; 0.19.4.3
ampliación de modificadores y torsión; 0.19.5 subdivisión con suavizado;
0.19.6 jaulas generalizadas; 0.20 rendimiento; historial paramétrico futuro.


BETA 0.19.4.2.1 — Estabilización del modo suave y selección por defecto
=====================================================================
- Selector de arrastre: Solo vértices, Marco rectangular y Atravesar el
  sólido activados al abrir. Se mantienen los vértices preseleccionados;
  cambiar de tipo y cancelar conserva el flujo anterior.
- El campo suave global se contrasta en una retícula de puntos de aristas
  y caras. Si la amplitud muestreada supera dos veces la mayor traslación
  nodal, se usa un RBF compacto Wendland C2, con soporte de seis veces la
  mediana de la distancia al tercer vecino. Evita basar el alcance en
  los cortes casi coincidentes introducidos por la compatibilización UV.
  Un limitador suave de magnitud acota el desplazamiento del campo local
  no afín a dos veces el máximo nodal, conservando los objetivos nodales.
  Se mantiene el campo global de 0.19.4.2 cuando supera el contraste.
- Misma ley de deformación en vista previa y reconstrucción CAD. El modo
  directo no cambia. En retículas refinadas, si los dos extremos de una
  arista original están seleccionados, se incorporan sus nodos nuevos
  intermedios; un único vértice no arrastra automáticamente sus vecinos.
- Las tapas planas recortadas que no disponen de una parametrización de
  cuatro lados utilizable y cuyos nodos no se mueven se protegen mediante
  una máscara espacial suave, siempre que sea compatible con los nodos
  movidos. Esto evita curvar accidentalmente tapas no seleccionadas.
  Una tapa recortada seleccionada que necesite curvarse sigue requiriendo
  subdivisión compatible; no se garantiza la edición de todo contorno.
- La validación BOP, la topología, el error de ajuste y el control angular
  de la beta anterior siguen siendo obligatorios. El campo local no
  garantiza una deformación invertible; movimientos grandes respecto a
  la separación nodal pueden rechazarse. No se fuerza ninguna aceptación.
- El mensaje de validación indica campo global o local estabilizado.
- Pruebas: tests/test_smooth_edit.py y tests/test_paint_events.py. Para el
  barrido complejo del usuario, FFT3D_DENSE_REFINED_BREP apunta a su BRep
  compatibilizado de 50 caras. El archivo del usuario no se distribuye.

Pruebas en FreeCAD: repetir el barrido corregido de radio 5 mm con solo
caras curvas y con todas las caras; mover y escalar secciones completas,
validar antes de aceptar. Revisar tapas no seleccionadas, empuñadura,
cilindro hueco y el modo directo. La visualización amarilla es alámbrica.

Hoja de ruta: 0.19.4.2.1 estabilización suave; 0.19.4.3 modificadores y
torsión; 0.19.5 subdivisión suavizada y protección de aristas; 0.19.6
jaulas generalizadas; 0.20 rendimiento. Pendiente adicional: restricciones
explícitas de aristas y caras inmóviles durante la deformación suave.


BETA 0.19.4.2.2 — Reconstrucción B-spline adaptativa U/V
=========================================================
- El modo suave empieza con 17 muestras de interpolación por dirección y
  refina los grupos de aristas/direcciones con residuo excesivo a 33, 65
  o 129, sin añadir caras ni vértices a la topología compatibilizada.
- Las aristas compartidas y los lados opuestos de cada parche mantienen
  el mismo grado, número de polos y vector de nudos en su dirección.
  Los parches pueden tener distinto número de polos en U y V. Se reutilizan
  los ajustes que no cambian de resolución durante una validación.
- Se mide el residuo en puntos intermedios independientes. Se mantiene la
  tolerancia previa, el cosido, la incidencia topológica, BOP y el control
  de tangencias. No se garantiza una cota global exacta ni se garantiza
  que todas las deformaciones sean realizables.
- Presupuesto conservador de 2 millones de puntos previstos por ronda
  de ajuste y 5 millones de puntos de trabajo para cada ajuste adaptativo;
  hasta tres intentos si falla la comprobación de continuidad. Se limita
  la caché de geometría base a las resoluciones pequeñas. El coste BOP
  puede seguir siendo elevado. El modo directo conserva su algoritmo.
- El panel informa de la resolución mínima y máxima de interpolación,
  del presupuesto de puntos de la ronda final y del error muestreado.
- Pruebas: tests/test_adaptive_fit.py, test_smooth_edit.py y regresión
  matemática/selección. Los modelos privados del usuario no se incluyen.
- Pendiente: reproducir el gesto exacto de la última captura de FreeCAD y
  validar en la interfaz real. Siguiente beta de la hoja de ruta: 0.19.4.3
  ampliación de modificadores y torsión.


BETA 0.19.4.3 — Modificadores axiales CAD
-----------------------------------------
J, T conserva los motores especializados anteriores. En una retícula UV
(FFT3DUVEditable), o al seleccionar una sección coplanar de varios elementos,
abre el nuevo panel de torsión y escala radial. También actúa como alternativa
cuando una cara plana no es compatible con los editores anteriores.
- Subdivide las caras curvas con J, V antes de usarlo, si es necesario.
- Selecciona una tapa plana o un anillo de al menos tres vértices no alineados
  (puedes usar marco rectangular y atravesar sólido). El eje es normal al plano.
- Una tapa usa por defecto una transición unilateral: giro/escala completos
  en el plano y el semiespacio exterior, que se atenúan hacia el interior.
- Una sección de varios elementos usa por defecto transición a ambos lados,
  que se extingue al alcanzar la distancia indicada desde el plano.
- Giro ±180 grados; escala radial 25–200 %. 100 % no cambia el radio.
  El porcentaje de alcance usa la extensión axial muestreada, no la longitud
  de una trayectoria. Invertir el eje invierte el signo del giro y el lado.
- Campo analítico C2, no RBF nodal. La reconstrucción adaptativa conserva la
  topología compatibilizada y exige ajuste, tangencias muestreadas y BOP.
- Vista alámbrica teórica; Calcular y validar CAD comprueba antes de guardar.
  Guarda una copia BRep independiente, no un historial paramétrico.
- Limitaciones: siguen vigentes las restricciones de la retícula general UV;
  una tapa plana recortada incompatible puede bloquear el resultado; no se
  aceptan sólidos inválidos. En un barrido curvo el eje es recto, no sigue la
  trayectoria; el campo puede afectar otras zonas situadas en la misma banda.
  No es una jaula ni un sistema de restricciones de elementos.


BETA 0.19.4.3.1 — Corrección de carga del modificador axial
------------------------------------------------------------
- No cambia el motor de geometría de 0.19.4.3.
- Se prioriza la carpeta real del workbench al inicializarlo y al cargar J,T;
  se invalida la caché de búsqueda de importlib.
- Se comprueba que los dos módulos nuevos existen y que no se reutilicen
  módulos de otra instalación ya cargados. Los errores muestran la ruta
  instalada y el detalle de la dependencia que no se puede importar.
- Instalación recomendada: cerrar todas las ventanas de FreeCAD, mover la
  carpeta anterior FreeFormTools3D fuera de Mod (copia de seguridad), extraer
  la carpeta completa del ZIP dentro de Mod, y volver a abrir FreeCAD.
  No dejar copias antiguas de FreeFormTools3D dentro de Mod. No borrar otros
  workbenches ni documentos. Comprobar Mod/FreeFormTools3D/InitGui.py y los
  archivos freeform_tools_general_modifier.py y freeform_tools_modifier_field.py.


BETA 0.19.4.3.2 — Protección de tapas planas en modificadores axiales
-------------------------------------------------------------------
- J,T aplica automáticamente un peso axial constante a las regiones planas
  recortadas incompatibles que de otro modo perderían su planaridad.
- Agrupa las caras coplanares adyacentes de una tapa subdividida y suaviza
  la transición espacial mediante una máscara C2 de soporte compacto.
- Conserva las posiciones objetivo de los nodos y muestras de aristas de
  la sección seleccionada. No modifica las tapas ya compatibles.
- La vista teórica y el cálculo CAD usan el mismo campo corregido. El panel
  informa del número de regiones planas protegidas.
- Se mantienen los controles de ajuste adaptativo, conectividad, tangencias
  y BOP. No se aumenta el número de subdivisiones para resolver este caso.
- Si la protección entra en conflicto con la selección o con tapas próximas,
  se informa de ello y se conserva la geometría original. No es una torsión
  siguiendo la trayectoria ni una garantía de validez para todo alcance.
- No se modifica la torsión especializada anterior ni la edición G/R/S/M.


BETA 0.19.5 — Subdivisión con suavizado y protección de aristas (experimental)
J, V conserva la subdivisión exacta como modo predeterminado. El modo suave
subdivide primero y suaviza después la retícula compatible de todo el sólido.
En retículas de caras planas cuadrangulares usa aproximación Catmull-Clark
con reconstrucción bicúbica BRep; 100 % aproxima el límite, intensidades
intermedias mezclan con la forma de origen. En sólidos con caras curvas usa
relajación nodal mediante campo espacial suave y conserva las crestas, no
es un SubD universal de superficies NURBS. La forma, dimensiones y volumen
pueden cambiar; el original se conserva como objeto independiente.
Protección automática por ángulo (30° por defecto). Para proteger aristas
manualmente, preselecciónalas con Ctrl antes de J, V; su descendencia en la
retícula se fija dentro de la tolerancia de ajuste. Puedes desmarcar la
protección automática para conservar solo las manuales. Las tapas recortadas
no cuadrangulares conservan su contorno por seguridad.
Primera prueba: cubo de 10 mm, todas las caras, U=V=2, intensidad 100 %,
protección automática desactivada. Repite con protección activada y con una
arista preseleccionada al 25–50 %. Cilindro: solo caras curvas, U=4 V=2,
intensidad 25 %, protección activada. La región controla los cortes; el
suavizado es global. Calcular muestra las aristas del resultado validado;
OK crea la copia editable. Se mantienen los límites de edición UV (150 caras,
500 vértices, 600 aristas), el presupuesto de reconstrucción, BOP y el control
muestreado de tangencias. No hay garantía G1/G2 exacta ni soporte de todas las
geometrías; algunos casos se rechazan conservando el original.

BETA 0.19.5.2 — estabilidad del suavizado
En modo suave, si la retícula contiene aristas distintas con extremos
idénticos, se reintenta la partición exacta con U >= 4 y, si hace falta,
V >= 4. Se informa de las divisiones efectivas; el modo exacto no cambia.
Refinamiento virtual vectorizado de Catmull-Clark, mayor resolución interna
para protecciones parciales y máscara multiplicativa en zonas de influencia
solapadas. No se relajan las tolerancias ni BOP. El motor de relajación de
caras curvas conserva crestas y tapas recortadas: todavía no es redondeo
general de tapas de cilindros. Para proteger manualmente usar J, V (no J, L).

BETA 0.19.5.3 — Redondeo circular de cilindros
En J, V, modo suave, todas las caras, protección desactivada y sin aristas
manuales, un cilindro recto original de tres caras se redondea analíticamente
en ambas tapas antes de subdividir. Radio = intensidad x 0,5 x min(R, H/2).
Mantiene simetría de revolución y las tapas conservan un disco plano central.
No es SubD NURBS universal; la transición es tangente, no G2. Retícula curva
U>=4, tapas U/V>=2; la cifra real se indica en el panel. Se comprueba BOP,
compatibilidad de edición y tangencias; no se relajan tolerancias. Los demás
casos mantienen el motor anterior.


BETA 0.19.5.4 — Tapas cuadrangulares y preparación ortogonal
- Los cilindros suavizados se regeneran desde el cilindro original: cada tapa usa una corona cuadrangular con arcos exactos y un núcleo rectangular. U se redondea hacia arriba a un múltiplo de cuatro; V controla las regiones axiales de las superficies curvas. Las tapas se cosen con aristas compartidas; se valida área, volumen, tangencias, BOP y parametrización de todos los parches.
- En sólidos íntegramente planos con caras cóncavas rectilíneas alineadas con los ejes UV, al elegir todas las caras sin protección, se pueden preparar rectángulos exactos siguiendo sus vértices antes de la subdivisión. El ajuste parcial reparametriza la referencia plana para mejorar la tangencia en las uniones con tamaños desiguales.
- Conserva las tolerancias originales y los límites de 150 caras, 500 vértices, 600 aristas del editor. La preparación ortogonal puede requerir más caras que las previstas inicialmente; muestra el número real. El presupuesto de muestreo de este modo es de hasta 600000 puntos de la retícula virtual (no son caras editables). Si no se alcanza la continuidad requerida, reintenta con mayor resolución dentro de ese presupuesto.
- La edición de modelos previos no se convierte automáticamente. Recrear los cilindros suavizados de betas anteriores para obtener las nuevas tapas. El tratamiento ortogonal no es universal para polígonos arbitrarios, agujeros, caras curvas o protección activa. Las transformaciones grandes pueden ser rechazadas por BOP o tolerancia.


BETA 0.19.5.5 — Prioridad UV, ajuste ortogonal e Inset planar
- J,G/R/S/M priorizan el editor general cuando FFT3DUVEditable es verdadero, incluso en geometría CurvedBRep. La marca ya se conserva al guardar desde GeneralPanel. No se degrada silenciosamente a un editor antiguo en caso de incompatibilidad. Los sólidos especializados sin marca siguen su ruta original. Para resultados creados por un editor antiguo que perdieron la marca, volver al último objeto UV marcado (o regenerar desde el original).
- En el suavizado ortogonal, la opción desactivada por defecto «Refinamiento adicional ortogonal (lento)» permite una ronda virtual adicional cuando cabe en un presupuesto de 1000000 puntos (normal: 600000). No cambia la tolerancia, BOP ni los límites de topología. Puede aumentar el tiempo/memoria; no garantiza todos los casos al 100 %.
- Inset de contorno: admite un soporte B-spline si todos sus polos son coplanares dentro de 1e-7 mm y se recupera una cara plana válida con el mismo contorno y área. La reconstrucción debe conservar volumen y superar BOP. Si la superficie es curva o no se puede certificar, se rechaza; no se aplana automáticamente.


BETA 0.19.6 — Jaulas CAD generalizadas (experimental)
J, K conserva las jaulas exactas polinomiales de las versiones anteriores.
Admite además sólidos con retículas compatibles, cilindros completos,
esferas completas (incluidas las subdivididas exactamente), y algunas
geometrías cóncavas ortogonales y barridos con tapas circulares.
La jaula utiliza 2–4 nodos por eje, 3 por defecto. Los polos son controles
de un campo de Bernstein, no vértices del sólido. Seleccionar una capa,
Ctrl+clic o marcar Marco rectangular, arrastrar y soltar (atraviesa la
jaula; Ctrl suma). El marco se desactiva al soltar para usar los gizmos.
La retícula verde es una previsualización, no geometría CAD definitiva.
Calcular vista CAD y validar; OK guarda una copia paramétrica con BaseBRep,
CageDimensions y CageControls. Seleccionarla y repetir J, K permite reeditar.
La esfera se reconstruye al deformarla con seis parches cúbico-esféricos
B-spline, sin polos; es una aproximación controlada, no una esfera exacta.
Si no se desplaza ningún nodo se devuelve la geometría original exacta.
La reconstrucción general usa ajuste adaptativo y verificación BOP y de
tangencias. Se conservan los límites de 150 caras de la retícula general.
No se admiten todas las superficies recortadas ni deformaciones extremas;
no se altera el original si falla la validación. Se mantienen pendientes
las restricciones de elementos, los modificadores sobre trayectoria,
el Inset/extrusión curva universal y el suavizado intenso de ciertas L.

BETA 0.19.7 — Restricciones geométricas experimentales
J,G/R/S/M en retículas UV y J,K en jaulas: lista independiente de VertexN, EdgeN, FaceN.
Seleccionar en visor y Añadir selección, o escribir identificadores y Aplicar lista.
Liberar todos o editar la lista. Morado identifica las entidades de referencia.
Las máscaras de atenuación suave preservan envolventes conservadoras y atenúan los desplazamientos
próximos; las caras curvas pueden proteger más región de la deseada. La transición
es regulable. El editor UV fuerza modo suave con restricciones, que son de sesión.
Las jaulas guardan nombres del BRep base y radio; al reeditar se usan esos nombres,
no la numeración de la geometría deformada. BOP y control muestreado de protección
son obligatorios. No es una garantía de igualdad algebraica de superficies.

BETA 0.20 — Rendimiento, fase 1
- Editor UV y compatibilización: hasta 300 caras, 500 vértices y 1200 aristas.
- Retículas densas comienzan el ajuste suave con 9 muestras/eje; se refinan
  automáticamente dentro de los presupuestos anteriores (2 M puntos por ronda,
  5 M acumulados). Modo directo conserva su presupuesto de 1,5 M.
- Caché LRU de muestras originales, máximo 32 MiB por modelo; no reutiliza
  resultados de deformaciones diferentes. Distancias RBF por componentes.
- El panel UV muestra segundos de cálculo y validación y rejillas reutilizadas.
- No se cambia la tolerancia, BOP, ni las restricciones/tangencias.
- No es todavía un cálculo asíncrono ni un motor de reconstrucción regional;
  los límites de los editores antiguos, selección y subdivisión exacta se mantienen.

BETA 0.20.1 — Compatibilización UV y copia independiente
- La propagación deja de estar limitada a 12 rondas: cada ronda debe aumentar
  el número de caras y sigue limitada por el presupuesto topológico de 300.
- Menú FreeForm Tools 3D > Copia CAD independiente (coordenadas globales):
  selecciona un sólido individual en el árbol. Se crea una copia BRep raíz
  en posición global, sin tocar el original. No admite enlaces ni conjuntos
  de sólidos. Oculta el original manualmente si las piezas se superponen.
- No se edita directamente el ensamblaje ni se modifican sus relaciones.


BETA 0.21 — Inset UV y extrusión de caras curvas (experimental)
J, I: sobre una cara curva rectangular UV de cuatro aristas distintas,
crea nueve parches exactos (central + ocho periféricos). Escala UV,
no margen constante en milímetros. Mantiene área, volumen y BOP.
J, E: sobre un parche compatible, traslada la cara según la normal
central. Saliente o vaciado ciego. No es un offset normal punto a punto.
Se comprueban dirección, solapamiento, contacto con caras vecinas,
volumen y BOP. Para vaciados se recomienda el parche interior de un Inset.
Se conserva el original. Las aristas de extrusión son intencionadas;
no se aplica tangencia en las nuevas paredes.
Preparación del editor UV y FFD: apertura exacta de paredes periódicas
simples (cuatro sectores U). Las caras planas perforadas deben mantener
su planaridad; no se garantiza la deformación arbitraria de agujeros.
J, D sigue siendo el editor específico para taladros pasantes compatibles.
Las operaciones planas preexistentes mantienen su prioridad.


BETA 0.21.1 — Encadenamiento de operaciones sobre superficies curvas
- Inset y extrusión: admite dominios rectangulares UV con lados segmentados, aunque tengan más de cuatro aristas topológicas. Continúan excluidos los agujeros, polos y contornos no rectangulares.
- Inset: ante discrepancia de área numérica, verifica los dominios y la coincidencia muestreada de los parches, valida BOP y exige equivalencia booleana del sólido. No relaja la tolerancia de área.
- El editor UV puede propagar cortes exactos antes de editar; se conservan al aceptar. Las caras planas perforadas no admiten todavía deformación arbitraria.
- Validación: pruebas OCP de caras vecinas con seis aristas, discrepancia de área simulada y regresiones. No se ha comprobado la interfaz FreeCAD.


BETA 0.21.2 — Relieve / depresión con transición suave
J, E sobre caras curvas rectangulares UV compatibles: el modo convencional permanece predeterminado.
Modo suave: distancia positiva/negativa y escala UV central 10–80 %, por defecto 50 %.
Se reconstruye únicamente la cara seleccionada en nueve regiones B-spline, con perfil cúbico C1 y perímetro fijo dentro de tolerancia. El resto de caras se reutiliza antes del cosido global.
La meseta se desplaza según la normal central; el contorno original conserva su posición y tangencia dentro de las comprobaciones muestreadas. No se garantiza continuidad G2. BOP obligatorio. No admite polos ni agujeros en la región seleccionada. No se modifica la extrusión plana anterior.


BETA 0.21.2.1 — Relieve sobre B-splines polinómicas
Reutiliza los nudos y multiplicidades de superficies no racionales de grado hasta 3, combinándolos con los del perfil C1. Mantiene el límite de borde 4e-8 mm, la comprobación angular y BOP. Si no se admite el espacio de origen, conserva el ajuste adaptativo anterior. Mensajes de ajuste desglosados.


BETA 0.21.2.2 — Relieve en espacios B-spline de grado superior y NURBS
Amplía la reconstrucción nativa a grados de origen 1–12, no periódicos, con presupuestos de 240 controles por dirección y 50000 en total. En superficies racionales se interpola el numerador homogéneo y el denominador con grados elevados en tres, conservando los pesos positivos. Ajusta el redondeo de los extremos del dominio tras segmentar la superficie. Conserva el límite de borde de 4e-8 mm, la comprobación angular y BOP. El panel indica método y grados; en caso de ajuste insuficiente incluye el diagnóstico de la vía nativa. No modifica la extrusión convencional. Pruebas OCP con B-splines polinómicas de grado 5 y NURBS cilíndricas, en ambos sentidos.


BETA 0.22 — Restricciones geométricas por ejes
------------------------------------------------
En J,G / J,R / J,S / J,M (editor general UV) y J,K (jaula),
marca X, Y, Z en Ejes fijos al añadir y añade la selección. Los
ejes marcados quedan bloqueados; los demás siguen el campo de deformación.
Ejemplos: Face3:Z, Edge2:XY, Vertex1 (XYZ). Los bloqueos se combinan
por unión cuando se añade dos veces el mismo elemento. Para cambiar o
liberar ejes, edita la lista y pulsa Aplicar lista. El color morado indica
bloqueo completo, verde indica parcial. La representación es de referencia.
La transición atenúa únicamente los componentes bloqueados, y los ejes son
globales. Las jaulas conservan los sufijos en CageFixedElements; los nombres
antiguos sin sufijo se interpretan como bloqueo completo. En las jaulas
reeditadas, los nombres pertenecen al BRep base. Las restricciones del editor
UV siguen siendo propias de cada sesión. La verificación comprueba puntos
objetivo de las restricciones contra el contorno reconstruido y mantiene BOP
y las tolerancias existentes. Puede haber restricciones incompatibles o
envolventes curvas conservadoras; no se garantiza una deformación arbitraria.


BETA 0.23 — Suavizado localizado de crestas
Seleccionar una o varias aristas o caras de un sólido y pulsar J, Q.
El umbral (5 grados por defecto) mide el ángulo máximo muestreado entre planos tangentes; las costuras y las uniones tangentes se omiten.
Introduce un radio en mm. Calcular vista CAD y validar dibuja el resultado en cian. La opción de radios menores es voluntaria y requiere previsualizar antes de aceptar.
Se utiliza el redondeo nativo de OpenCASCADE, que puede extenderse por cadenas tangentes. Se conserva el original oculto y se crea una copia independiente. Se comprueba BOP antes y después.
No garantiza G2, radio variable ni compatibilidad universal de superficies recortadas con el editor UV. No se alteran las herramientas de subdivisión suave o extrusión.


BETA 0.23.1 — Radio variable de crestas
J,Q mantiene el modo constante y añade dos radios positivos para una sola arista abierta. El núcleo CAD interpola el radio a lo largo de su contorno tangente; el sentido se comprueba en la vista CAD y se puede invertir intercambiando radios. No admite crestas cerradas en este modo. No se garantiza la posibilidad de redondear cualquier arista ni se calcula un radio local óptimo automático.
La búsqueda adaptativa escala ambos radios por el mismo factor, preservando su proporción. La búsqueda extendida opcional añade 6,25 %, 3,125 % y 1,5625 %. El modo variable y el adaptativo requieren calcular y revisar el resultado antes de aceptar. Se conserva BOP obligatorio y la copia independiente. Límites de jaulas sin cambios.

BETA 0.23.2 — Reajuste opcional de radios extremos
J, Q: permite aumentar el extremo menor al 5 o 10 % del mayor, en hasta seis intentos adicionales, solo con búsqueda adaptativa y autorización explícita. Los valores reales se muestran antes de aceptar. Conserva BOP. Diagnóstico de preparación FFD ampliado; no cambia el motor de jaula ni admite nuevos recortes.


BETA 0.26 — Reconstrucción y unificación de caras (adelantada)
J, W: seleccionar caras contiguas de un sólido. Unificación exacta de superficies del mismo dominio (equivalencia booleana y BOP). Reconstrucción experimental de dos parches rectangulares UV con lado común y tangencia, error interior muestreado configurable y perímetro fijo dentro de 4e-8 mm. No suaviza crestas; no admite regiones arbitrarias ni agujeros en modo aproximado. Conserva el original. Las versiones 0.24 y 0.25 se aplazan.

BETA 0.26.1 — Unificación exacta y reconstrucción con nudos compatibles
J,W: para verificar la equivalencia exacta se usan copias refinadas independientes, diferencias booleanas en ambos sentidos y volumen común; los cortes nulos no se aceptan sin comprobar la intersección. Se mantienen las caras no seleccionadas y BOP. El ajuste de dos caras aprovecha los nudos de ambas superficies y sus grados compatibles (hasta 20, sujeto a condicionamiento y presupuesto), incluidos pesos NURBS cuando el denominador de la unión es proporcional. Si no es posible, prueba un ajuste adaptativo con un nudo C1 en la unión. Admite lados comunes segmentados que cubran toda la frontera UV, no uniones parciales. Conserva el límite de perímetro de 4e-8 mm y la tangencia de 0,2 grados. No garantiza una reconstrucción universal ni permite aún más de dos caras en modo aproximado.


BETA 0.26.2 — Reconstrucción de crestas leves y diagnóstico de rendimiento
J,W: conserva por defecto el umbral de 1 grado. Si se activa expresamente
«Permitir suavizar crestas leves (experimental)», se puede autorizar un
ángulo interno máximo entre 1 y 5 grados. El ajuste puede alterar la
geometría dentro de la tolerancia interior muestreada; no garantiza que
cualquier cresta sea reconstruible. Se mantiene el perímetro fijo (4e-8 mm),
la tangencia de perímetro (0,2 grados), el control de volumen y BOP antes
y después. Se comprueba además la tangencia a ambos lados de la antigua
unión (33 muestras, máximo 0,2 grados). El modo exacto no suaviza crestas.
El diagnóstico distingue ángulo de error de posición y muestra tiempos de
validación original, selección, construcción/cosido, comprobaciones y
BOP final. El índice topológico utiliza identidad confirmada y alternativa
lineal si no hay hash compatible; se reutilizan muestras originales en
cada intento y la vista validada si sus parámetros no cambian. El coste
de BOP del sólido completo permanece. La reconstrucción aproximada sigue
limitada a dos parches; las retículas múltiples quedan pendientes.

BETA 0.26.2.1 — Reconstrucción con parametrización compatible
- Favorece la razón de velocidades de ambos extremos de la unión cuando coincide.
- Refinamiento nativo localizado cerca de la unión, manteniendo continuidad C1 del espacio.
- Compara el perímetro geométrico muestreado en ambos sentidos si difieren las parametrizaciones; esquinas fijas y tangencias en puntos correspondientes.
- Si el ajuste inicial o su cosido/validación fallan, ensaya una reparametrización longitudinal por proyección monótona, sin desplazar la superficie objetivo. Rechaza recorridos no monótonos detectados.
- Conserva tolerancias de perímetro, interior, tangencia, volumen y BOP. No garantiza reconstrucción de cualquier cresta: una discontinuidad que alcanza el perímetro puede ser incompatible con el contorno fijo.
- Solo dos caras UV rectangulares compatibles. La vía alternativa puede ser más lenta.


BETA 0.26.2.2 — Reintentos y casos reproducibles
J, W: si un ajuste local supera perímetro, error y tangencia pero falla al coser, comprobar volumen o BOP, se prueban otros candidatos (hasta tres rechazos por familia). Se conserva la tolerancia de perímetro de 4e-8 mm y BOP obligatorio. Se informa del volumen original, final y límite, y del mejor ajuste paramétrico probado en fallos de ajuste. Botón Exportar caso de diagnóstico: guarda explícitamente un ZIP local con solid.brep y case.json (selección, parámetros, mensaje y propiedades geométricas), sin modificar ni enviar la pieza. No resuelve todavía todos los fallos de perímetro ni recorridos no monótonos.


BETA 0.26.2.3 — Refinamiento local y verificación independiente del volumen
J, W: tres escalas más de refinamiento concentrado en la unión de los parches;
se conserva el objetivo de perímetro de 4e-8 mm y la validación BOP obligatoria.
Si el volumen ordinario rechaza una reconstrucción casi exacta, se contrasta
la correspondencia de todas las caras exteriores y se integra el flujo local
sobre los intervalos de nudos B-spline con control de convergencia. Se mantiene
el límite original de variación de volumen. No se usa malla ni dependencia
externa nueva. Los casos que no se pueden comprobar se rechazan.
Los volúmenes ordinarios pueden diferir por la integración del núcleo CAD;
el panel distingue esa diferencia aparente de la integral local calculada.
Se informa también del cambio de dirección en los extremos de la antigua
unión cuando falla el ajuste y se detecta un quiebro del perímetro.
Ensayos con los dos BRep de diagnóstico del usuario: 43→42 y 294→293 caras,
BOP correcto mediante OCP. No se incluyen los archivos del usuario en el ZIP.
La reconstrucción de dos caras grandes con perímetro quebrado sigue pendiente;
no se altera la tolerancia de cosido ni se admite una cresta C0 por fuerza.

BETA 0.26.2.4 — Refinamiento local acotado y verificación de intervalos
- Dos niveles extra de refinamiento de la antigua unión (fracciones 1/32768 y 1/131072 de cada dominio longitudinal).
- Muestreo de cada intervalo de nudos en los octavos exteriores, cuartos y centro; verificación adicional del perímetro de la superficie CAD construida en esos parámetros.
- Sin cambios en la tolerancia de perímetro (4e-8 mm), continuidad, volumen o BOP.
- Diagnósticos reproducibles: cubo orgánico Face150/Face149; empuñadura Face34/Face33 sigue fuera de tolerancia.
- La reconstrucción sigue limitada a dos parches; las regiones con quiebros en el perímetro requieren una estrategia regional diferente.


BETA 0.26.3 — Reconstrucción simultánea de retículas UV
J, W: el modo B-spline admite dos caras (motor previo) o una retícula
rectangular completa de 3 a 36 parches UV (por ejemplo 1×3, 2×2, 3×3).
- Reconoce topología por lados compartidos completos, orienta los dominios
  locales y determina las coordenadas de la retícula independientemente
  del orden de selección. No admite T internas, huecos, polos ni periodicidad
  cerrada de la región.
- Ajusta una sola superficie tensorial a la selección completa; reutiliza
  nudos y pesos compatibles, estima intervalos mediante velocidades de
  parametrización y ofrece ajuste adaptativo alternativo.
- Se cosen las caras originales exteriores con el nuevo parche una sola vez
  por candidato; validación BOP del original y del candidato final obligatoria.
  Verifica error interior muestreado, perímetro 4e-8 mm, tangencia 0,2 grados
  y volumen con las reglas previas. En caso de fallo conserva el original.
- El modo exacto y el motor de parejas permanecen disponibles. Límites
  internos: 20.000 puntos de control, 200.000 muestras por candidato.
- El modo orgánico de tolerancia flexible y la adaptación de caras vecinas
  NO están implementados en esta revisión; tampoco se promete resolver
  uniones incompatibles con perímetro fijo.

Limitación observada: una retícula NURBS cilíndrica de 3×3 puede superar el
ajuste local pero no cerrar al coser el perímetro segmentado; se rechaza.


BETA 0.26.3.1 — Corrección de retículas y anillos
- Corrige la parametrización uniforme de reserva: un intervalo por celda,
  incluso si la estimación ponderada falla.
- Cuatro niveles adicionales de refinamiento local, hasta 1/131072 del
  intervalo UV. Se mantienen los presupuestos y las tolerancias.
- Si detecta un ciclo UV o una parametrización incompatible, prueba
  unificación exacta; solo se
  acepta si supera todos los controles de equivalencia, selección y BOP.
  No es reconstrucción aproximada periódica general.
- Casos reales: anillo del cilindro 58→55 y cubo orgánico 294→291,
  con BOP válido en el adaptador OCCT. Empuñadura 2×2: ya no produce
  error de matrices; el perímetro todavía excede 4e-8 mm.
- El modo orgánico y adaptación de vecinos siguen pendientes.


BETA 0.26.4 — Reconstrucción orgánica experimental
J, W: selecciona 2–36 caras contiguas en retícula UV completa; el modo nuevo
intenta espacios cúbicos compactos y ajuste interior por mínimos cuadrados,
con las dos capas exteriores de polos fijas. Si falla, usa espacios nativos
y refinamiento localizado. Los modos exacto y de precisión conservan sus
tolerancias. Valores orgánicos iniciales: error interior muestreado 0,02 mm;
variación de volumen total 0,5 %; margen geométrico del perímetro 0,000001 mm
(regulable entre 4e-8 y 2e-6 mm); umbral de cresta original 3° con suavizado
leve activado (1° si se desactiva); umbral de desviación angular muestreada
1° para perímetro y antigua unión. No se fuerza la tolerancia de aristas.
Cosido cerrado, límite de tolerancia topológica (máximo entre tolerancia
original, 2× margen y 1e-7 mm), recuento de caras y BOP obligatorios.
El error y el volumen son comprobaciones numéricas, no cotas certificadas.
No se adaptan caras vecinas ni se admiten retículas irregulares. El motor
puede necesitar espacios densos para preservar el perímetro. Algunos
FreeCAD pueden ignorar el argumento de tolerancia de sewShape; se verifica
el resultado, nunca se acepta una envolvente abierta. No se garantiza
compatibilidad de edición posterior. Exportación de diagnósticos incluye
los nuevos parámetros. Instala la carpeta completa con FreeCAD cerrado.


BETA 0.26.4.1 — Reconstrucciones orgánicas sucesivas
- Reconoce contornos UV de cuatro lados completos aunque tengan varias
  aristas por lado y el área integrada 3D del parche difiera ligeramente.
  Comprueba un único contorno, cobertura, monotonía y ausencia de colapsos
  mediante muestreo. No admite regiones arbitrarias ni agujeros.
- Solo orgánica: compatibilidad de soportes en la antigua unión limitada
  por el menor de margen CAD y 1/4 de tolerancia interior. Permite generar
  candidatos NURBS con pesos casi proporcionales; verifica ambos soportes
  de cada antigua unión, contorno exterior, tangencia, cosido, volumen y BOP.
- Mantiene los valores y límites configurables de la 0.26.4. El diagnóstico
  puede sugerir 0,000002 mm de margen si el ajuste lo requiere. No aumenta
  el margen automáticamente. El caso real Face24/Face25 pasa con ese
  margen, pero no con el predeterminado de 0,000001 mm.
- No se ha optimizado BOP ni implementado todavía regiones irregulares.
  Instala la carpeta completa con FreeCAD cerrado.


BETA 0.26.4.2 — Cosido y compatibilidad UV
- Si sewShape no cierra un candidato orgánico, prueba Surface::Sewing con
  el margen solicitado en un documento temporal oculto. No fuerza las
  tolerancias ni modifica el original. Mantiene controles posteriores.
- Reconocimiento de rectángulos UV B-spline no periódicos con lados
  segmentados compartido con jaulas, extrusiones, inset y edición general.
  Si falla el cálculo de área, comprueba los cuatro lados completos en UV.
- Si el cosido normal de edición falla y hay tolerancia elevada previa,
  permite reutilizar un margen acotado (máximo 2e-6 mm).
- Revisión experimental. Instala la carpeta completa con FreeCAD cerrado.


BETA 0.26.4.3 — Compatibilización de cortes UV casi coincidentes
- Evita microparches de refinamiento debidos a extremos de pcurvas casi coincidentes.
- Fusiona únicamente cortes artificiales cercanos en UV y en 17 muestras 3D (máximo 1e-7 mm); conserva los límites del dominio.
- Mantiene las comprobaciones de número de caras, cotas, volumen y BOP y el presupuesto de 300 caras.
- Diagnóstico del número de regiones previstas y obtenidas si el cosido cambia la topología.


BETA 0.26.4.4 — Selector acumulativo de elementos
- J, B: el pincel solo selecciona al mantener pulsado el botón izquierdo;
  al soltar se detiene inmediatamente, incluso sobre el sólido.
- Filtro Qt de eventos del visor con callbacks Coin de reserva. No depende
  de una segunda pulsación para terminar el gesto. El botón central y la
  rueda mantienen su función de navegación; clic derecho cancela el gesto
  actual sin borrar elementos ya añadidos.
- Marco parcial predeterminado: basta intersectar el interior de la cara
  proyectada; no hace falta incluir el centro ni los cuatro lados.
  Criterio alternativo: contener completamente el elemento. Las aristas
  se comprueban también entre muestras. Los vértices se seleccionan dentro
  del marco.
- Se pueden realizar varios marcos sucesivos, dentro o fuera de la silueta,
  con Añadir a selección, sin Ctrl. Quitar resta elementos; Reemplazar
  sustituye únicamente al primer acierto del gesto, nunca en un clic vacío.
- Se conserva Atravesar el sólido, activado por defecto. Sin atravesar,
  la visibilidad se comprueba por ray-pick en puntos interiores.
- Las caras usan una triangulación temporal de selección; no se modifica
  la geometría BRep. Se reutilizan proyecciones mientras la cámara no cambie.
  Las siluetas y la visibilidad parcial son aproximadas.
- Aceptar devuelve selección estándar FreeCAD; Cancelar restaura la original.
  Se mantienen los límites del selector y todos los motores geométricos.
- 70 pruebas de selector, arrastre y atajos superadas con eventos simulados
  y prueba OCP de identidad; comprobadas las proyecciones sobre las dos
  piezas del FCStd de referencia (25 y 52 caras). Interfaz real de FreeCAD
  pendiente de probar.


BETA 0.26.4.5 — Captura del arrastre y rueda del pincel
- Un único controlador Qt/Coin mantiene la pulsación hasta su liberación.
  No cancela el gesto por cambiar el receptor Qt (QWidget/QWindow).
- Captura de ratón si está disponible y temporizador de 25 ms solo durante
  el gesto. En Windows comprueba el estado físico del botón primario;
  en otros sistemas consulta Qt. Si falta el evento de liberación, termina
  el marco en la última posición observada durante la pulsación.
- Rueda sobre el visor en modo pincel: cambia el radio (2 px por paso;
  rango 3–60 px), sincronizado con el campo del panel. Ctrl + rueda:
  zoom entre gestos. En modo marco la rueda conserva el zoom normal.
- Conserva las selecciones acumuladas, el criterio parcial/completo y
  Atravesar el sólido. La selección no se borra al pulsar en vacío.
- No modifica los algoritmos CAD. Interacción gráfica real de FreeCAD
  pendiente de validar; los ensayos de eventos son simulados.


BETA 0.26.5 — Regiones orgánicas irregulares (experimental)
- J, W → Reconstrucción orgánica. Admite selecciones conectadas en L,
  escalera o cruz, con un contorno simple sin agujeros, compuestas por
  caras rectangulares UV con lados compartidos completos.
- Si faltan celdas del rectángulo UV que engloba la selección, el motor
  busca caras vecinas existentes compatibles y las utiliza solo como
  referencia para ajustar una superficie B-spline de soporte. Máximo
  36 celdas incluyendo las auxiliares. No extrapola ni modifica esas
  caras vecinas. Si no encuentra soporte compatible, rechaza la operación.
- Construye un único recorte CAD mediante curvas 2D sobre el soporte.
  Verifica el dominio de las celdas seleccionadas y excluidas, la
  desviación y tangencia del perímetro real, la envolvente cerrada,
  las caras exteriores, tolerancias, volumen y BOP.
- Sin cambios en los modos exacto y de precisión ni en el selector.
  No admite todavía agujeros, polos, ciclos periódicos, uniones en T
  internas ni caras previamente recortadas no rectangulares en este motor.
  Los modificadores que requieren cuatro lados UV pueden necesitar
  subdividir de nuevo la nueva cara irregular.
- Ensayos OCP: L, escalera, cruz, L curva, rechazo de huecos y contacto
  puntual; también L sobre el diagnóstico de empuñadura de 32 caras.
  El adaptador de recorte Python de FreeCAD no se ha probado en su GUI.


BETA 0.26.6 — Simplificación matemática de superficies (experimental)
J, W: selecciona UNA cara B-spline rectangular UV no periódica, el modo
Simplificación matemática se activa al abrir el panel. Mantiene el número de
caras. Intenta primero retirar nudos o reducir su multiplicidad mediante OCCT,
conservando los pesos racionales. Si conviene, prueba un ajuste cúbico compacto
con perímetro y tangencia comprobados. Solo acepta una reducción efectiva de
polos; compara contra la cara original, con muestreo por intervalos de nudos,
volumen, caras exteriores, tolerancia topológica, cierre y BOP obligatorios.
La tolerancia de forma, volumen y perímetro utiliza los controles orgánicos
existentes. El panel muestra polos y grados U/V antes/después, errores y tiempo.
Si no se encuentra una solución válida se conserva el original. No simplifica
aún caras irregulares, periódicas ni con agujeros. No garantiza una aceleración
de operaciones posteriores; las validaciones del sólido completo permanecen.

BETA 0.26.6.1 — Simplificación múltiple (experimental)
J, W: selecciona 2–12 caras, incluso no contiguas, y elige Simplificación matemática. Las caras no compatibles o sin reducción se conservan; se informa por cara. Se realiza un único cosido y validación BOP final de la combinación, además de BOP inicial. Si falla la validación conjunta no se modifica el original. Sigue limitado a dominios UV rectangulares no periódicos.


BETA 0.26.6.2 — Reconstrucción después de simplificar
- En modo orgánico, detección del soporte B-spline compartido mediante comparación completa de grado, nudos, multiplicidades, polos y pesos; reutilización directa para retículas rectangulares compatibles. Se comprueban las regiones, muestras, perímetro 3D real, tangencia, caras exteriores, tolerancias, volumen y BOP antes de aceptar. Si no procede, se mantiene el ajuste anterior.
- Normalización de extremos de segmentos UV que el núcleo aproxima a nudos existentes; rechazo de dominios realmente incompatibles.
- No se cambia el motor de simplificación múltiple, ni se aumentan tolerancias.
- Diagnóstico externo de empuñadura: cuatro caras (28 a 25) y pareja (28 a 27), BOP correcto con margen 1e-6 mm en el adaptador OpenCASCADE. Validación GUI FreeCAD pendiente.


BETA 0.26.7 — Margen adaptativo y adaptación de superficies vecinas
- Orgánica: casilla de margen adaptativo activada por defecto. Empieza por el valor configurado; solo reintenta a 2e-6 mm ante un diagnóstico de insuficiencia de perímetro compatible con ese límite. No se amplía ante un mero fallo BOP.
- Adaptar una banda vecina: opción experimental desactivada por defecto. Selección rectangular de al menos dos caras; busca la primera banda UV completa compatible de hasta cuatro caras, máximo 36 celdas conjuntas. Reconstruye un soporte y lo recorta en una cara seleccionada y una por cada vecina. Mantiene el perímetro 3D exterior ampliado dentro del margen CAD y aplica el presupuesto orgánico de desviación interior también a cada vecina. No altera caras fuera de la banda. Verifica las máscaras, el número de caras, volumen, tolerancia topológica y BOP. Si la banda no es admisible o no se puede reconstruir, intenta reconstrucción ordinaria. Reporta las caras vecinas y errores muestreados, y el margen usado. No es una cota certificada de distancia ni una adaptación de regiones arbitrarias.
- Los modos exacto, precisión y simplificación no usan estas opciones.


BETA 0.26.8 — Mapa visual de desviaciones
- J → W: tras validar la vista CAD, Calcular mapa mide puntos de las caras originales seleccionadas (incluye la banda vecina adaptada) frente a la envolvente BRep resultante, no al interior del sólido.
- Muestreo UV recortado y puntos de borde, resoluciones 7/11/19 y límite global de 2400 muestras.
- Escalas automática, tolerancia interior y margen CAD; colores y máximo, media y RMS muestreados.
- Puntos temporales sobre el original, con opción de ver a través del sólido. Cambiar parámetros invalida el mapa; ocultar o cambiar escala no recalcula geometría.
- Contrasta las distancias CAD con una búsqueda local sobre la superficie recortada para reducir falsos extremos en NURBS complejas.
- Es un mapa dirigido original → resultado, no una cota certificada ni una distancia de Hausdorff simétrica. La densidad y proximidad de caras pueden afectar la detección. No sustituye a las comprobaciones BOP.
- No modifica los motores geométricos ni guarda mallas en el documento.


BETA 0.26.10 — Jaula FFD directa sin subdivisiones auxiliares
Base: 0.26.8, sin ventana de progreso ni cancelación de la 0.26.9.
- J, K: mismas herramientas y controles. En nuevas jaulas sobre sólidos de hasta 100 caras con superficies curvas de contorno segmentado se intenta el ajuste directo de los soportes B-spline originales, sin compatibilizar ni propagar cortes. Se preservan los contornos UV de un solo hilo, incluidas las aristas intermedias, y cuando es posible las tapas planas.
- Ajustes acotados por número de polos y muestras. Error muestreado objetivo 2e-8 mm o hasta 1e-7 mm según una fracción del margen original. No se amplía deliberadamente el margen de cosido por encima de la tolerancia original (máximo 2e-6 mm). Validación geométrica, correspondencia de vértices, aristas y caras, continuidad y BOP final obligatorias. No es una cota certificada del error.
- Si el ajuste no es compatible o no supera las comprobaciones, se utiliza la retícula tradicional. Las restricciones, los motores exacto y esférico y las jaulas guardadas antes de esta beta conservan sus procedimientos. No hay nuevos controles ni barra de progreso.
- El resultado muestra el método y el número de caras inicial/final. La vía directa puede incrementar los polos matemáticos aunque conserve la topología. No se garantiza una aceleración universal. No se prepara una retícula al aceptar una jaula directa solo para asignar la etiqueta UV; las herramientas posteriores hacen su preparación cuando se necesitan.
- Limitaciones: soportes no periódicos B-spline y planos, contorno de un solo hilo, sin aristas cerradas o degeneradas, sin restricciones activas. La vía directa inicial no se intenta en sólidos de más de 100 caras. Deformaciones grandes o superficies de elevada complejidad pueden requerir el método anterior. No modifica la reconstrucción J, W ni el selector.


BETA 0.26.11 — FFD orgánica por etapas
- J, K sobre una jaula existente: «Nueva jaula sobre el sólido deformado» toma el BRep visible como referencia independiente y conserva el original oculto; «Editar la jaula anterior» conserva los controles guardados. Restablecer solo reinicia la etapa abierta.
- FFD directa también se intenta en tapas recortadas no cuadrangulares; la superficie de soporte se deforma, conservando el contorno UV. Se amplían acotadamente las opciones de grado para composición polinómica. La retícula de respaldo todavía tiene limitaciones para ciertas tapas, y la vía directa conserva sus límites de cosido, topología, polos y tiempo de cálculo.
- Jacobiano de la caja: el antiguo umbral de 0,02 se convierte en aviso de la jaula; la reconstrucción sigue exigiendo BRep sólido y BOP válidos. El aviso no certifica que todo el campo sea inyectivo. Las deformaciones con autointersección pueden fallar.
- Previsualización vectorizada; evita volver a preparar una retícula solo para asignar el indicador UV cuando el método ya es conocido. El cálculo CAD puede seguir siendo costoso en sólidos complejos.
- Marco rectangular: captura de eventos Qt en modo marco, con Coin como respaldo; permite comenzar sobre la pieza y seleccionar nodos a través de ella. Ctrl suma a la selección.
- Inset UV: si difieren las cajas envolventes, verifica los nueve dominios y sus puntos muestreados, más equivalencia sólida bidireccional; no se acepta una deformación real.
- Menú FreeForm Tools 3D > Copiar caras como superficies independientes: una copia Part::Feature por cara seleccionada, sin espesor y sin vínculo al original. No se convierte a malla. Las herramientas de edición de sólidos siguen necesitando un sólido; usa Part para dar espesor/extruir si procede.
- Diagnóstico: traza completa en Vista de informe en errores de jaula; las normales aisladas indefinidas se excluyen del muestreo tangencial solo cuando quedan al menos 11 pares válidos de 13 y no hay muestras inválidas adyacentes. BOP sigue siendo obligatorio. El error «a string or integer is required» no se ha reproducido con la interfaz FreeCAD; se normalizan tipos básicos en la ruta directa y se amplía diagnóstico.
- Validación: pruebas geométricas OpenCascade vía OCP, no GUI FreeCAD. La empuñadura exacta no está incluida en el ZIP de entrada. Verificar en FreeCAD Windows el selector, las dos modalidades de jaula y la copia de caras.


BETA 0.26.12
- Editor UV: planitud opcional para sólidos de caras planas, un único contorno por cara y aristas rectas, incluso contornos cóncavos. Alcance global o vecinos. Solo desplazamiento, sin giro, escala, influencia proporcional ni restricciones de ejes simultáneas. Valida conectividad, caras planas y BOP.
- Desfase 3D (Part): icono en barra y menú; abre Part_Offset mediante PartGui sin cambiar de banco.
- Jaula FFD: una normal no verificable no impide aceptar un sólido que supera BOP y las comprobaciones tangenciales restantes. Se avisa en el panel y la Vista de informe. No se eliminan límites de densidad ni BOP. Los errores de densidad indican polos y límite.
- Pruebas mediante OCP: prisma cóncavo en L; comprobación parcial de tangencias. Interfaz FreeCAD pendiente de probar.

BETA 0.26.13 — consolidación e interfaz
- Selección del editor por geometría real: poliedros analíticos compatibles al editor clásico, poliedros cóncavos y superficies planas B-spline al general. Planitud global o parcial de caras rectas inicialmente planas, con validación posterior.
- Edición UV experimental de caras y envolventes abiertas compatibles; copia CAD independiente también admite superficies individuales. Se conserva el objeto paramétrico de origen; las demás herramientas de sólido conservan su ámbito.
- Observador de eliminación de documento para limpiar la sesión de tareas propietaria, sin afectar a documentos temporales ajenos.
- 39 comandos individuales, ocho grupos nativos desplegables, cuatro iconos añadidos y ayudas largas trasladadas a tooltips. Véase GUIA_RAPIDA.md.
- No se modifica la jaula FFD ni sus límites en esta beta; empuñadura compleja pendiente como caso de regresión.


BETA 0.26.14 — ajuste de planitud y snap a vértices
- Editor UV: detecta contornos cruzados/solapados. Si el alcance es global y no hay nodo de snap fijado, prueba un ajuste alternativo que redistribuye desplazamientos sin alterar el delta seleccionado. Conserva BOP.
- Admite parches curvos recortados de cuatro bordes compatibles mediante parametrización Coons UV, también en offsets rellenos. No admite todos los recortes, polos o agujeros.
- Snap por eje a otro nodo del mismo objeto: durante el arrastre o mediante selector de nodo móvil, nodo destino y eje. Fija el destino en modo planitud. No suelda nodos; no se combina con edición proporcional o restricciones geométricas. No altera barra ni atajos.

BETA 0.26.15 — selección gráfica del snap
- Elige nodo móvil y eje, pulsa Elegir y alinear en visor y haz clic en una referencia turquesa. Mantiene el selector numérico y el snap por arrastre. Esc cancela la elección.
- Diagnóstico de coincidencia 3D con números de nodo. No fusiona topología automáticamente. BOP permanece obligatorio; si el offset original falla, prueba Preparar CAD (J, N) o rehacer el desfase.


BETA 0.26.16 — fusión experimental de vértices y feedback de snap
- El selector de eje sigue el último desplazamiento. Alinear coordenada muestra el incremento o confirma que ya coincide.
- En el editor general de sólidos de caras planas y aristas rectas, activa Fusionar nodo coincidente antes del snap. Solo se permite una coincidencia XYZ entre el nodo móvil y el destino unidos por una arista. El resultado debe conservar caras planas, una envolvente cerrada y conexa y superar BOP. Las caras degeneradas se eliminan únicamente si la topología resultante es válida. No se aplica al editor clásico, superficies curvas o abiertas, ni a giros/escalados, edición proporcional, suavizado o restricciones. Desactivada por defecto.
- Crea una copia CAD independiente; no altera el original. Pruebas OCP con arista subdividida y colapso de un extremo; interfaz FreeCAD pendiente.

BETA 0.26.17 — fusión múltiple controlada
- La opción Fusionar nodos coincidentes admite varias parejas disjuntas, siempre entre un nodo seleccionado y otro no seleccionado unido por una arista original. El nodo móvil de referencia debe coincidir con el destino elegido.
- Los contornos degenerados por colapso se eliminan si queda una envolvente cerrada, conexa, orientable y válida según BOP; no se fusionan grupos de tres o más nodos ni nodos no conectados. Se conservan las caras planas restantes y la pieza original.
- En planitud se fijan también los destinos conectados previstos por el desplazamiento. El panel indica cuántos vértices y caras se eliminarían, antes de validar CAD.
- Limitaciones de la beta anterior: solo editor general de sólidos planos de aristas rectas, desplazamiento sin edición proporcional, suavizado ni restricciones. No es una operación booleana ni un merge global por distancia.

BETA 0.26.18 — referencia axial independiente de la fusión
- La referencia de snap fija una coordenada, no necesariamente el vértice que se fusiona. Se detectan las parejas reales conectadas.
- Las paredes colapsadas con vértices intermedios colineales se eliminan y los segmentos necesarios se transfieren al contorno vecino. Se mantienen los controles de conectividad, planitud y BOP.
- Regresión con la topología de una pieza escalonada subdividida; prueba adicional del BRep real en OCP. No se incluye el documento de usuario.

0.26.20: preparación conservadora de poliedros con vértices colineales para torsión; J,P conserva el motor clásico y añade ruta CAD total para caras extremas; torsión de dos discos coaxiales con columnas cilíndricas, con secciones circulares y control de error muestreado. BOP obligatorio.
