# FreeForm Tools 3D — Guía de herramientas 0.29.82

[English quick start](docs/QUICK_START.md) · [Instalación](README_ES.md#instalación-manual) · [Historial de cambios](CHANGELOG.md)

## Antes de empezar

Activa el banco FreeForm Tools 3D. Las flechas de los grupos de la barra permiten acceder a herramientas relacionadas; todos los comandos aparecen también en el menú del banco. Posar el cursor sobre un control muestra su ayuda. Los atajos escritos como **J, M** se pulsan sucesivamente (J y después M), no a la vez.

Selecciona primero el objeto o los elementos que indica cada herramienta. En edición CAD, Ctrl+clic permite seleccionar varios elementos del mismo sólido. La vista provisional no es el resultado definitivo: usa OK o el botón de creación de cada panel para validar. Guarda una copia de tu trabajo antes de encadenar operaciones complejas.

## 1. Trayectorias y curvas espaciales

| Herramienta | Cómo utilizarla |
|---|---|
| Dibujar trayectoria 3D | Crea una polilínea abierta con puntos en planos XY/XZ/YZ o coordenadas absolutas/relativas. |
| Convertir sketch a trayectoria 3D | Selecciona un sketch con cadena lineal abierta; genera una polilínea independiente. |
| Añadir vértices | Selecciona una arista para insertar nodos o un extremo de la trayectoria para prolongarla. |
| Eliminar vértice | Selecciona un nodo; une directamente sus vecinos. |
| Dibujar B-spline 3D | Define los polos de una curva espacial abierta. Los polos la controlan, no son necesariamente puntos de paso. |
| B-spline desde polilínea | Selecciona una polilínea abierta; vincula los vértices como polos. |
| Dibujar curva por puntos 3D | Define puntos por los que pasará la curva interpolada. |
| Curva por puntos desde polilínea | Selecciona una trayectoria abierta; interpola sus vértices. |
| Control de tangencias 3D | Selecciona una curva compatible; ajusta las tangentes inicial y final. |
| Manejadores gráficos de tangencia (J, C) | Activa o desactiva los manipuladores de tangencia de una B-spline compatible. |
| Mostrar/ocultar control de curva | Alterna la visibilidad de polos o puntos de paso de la curva vinculada. |
| Mover, girar, escalar (J, G / J, R / J, S) | Selecciona nodos y utiliza flechas, aros, cubos o valores numéricos. También abre el editor CAD en sólidos compatibles. |
| Alinear horizontal / vertical | Selecciona nodos de la trayectoria y elige la alineación. |
| Modificar longitud de arista 3D (J, A) | Selecciona un segmento recto; ajusta la longitud manteniendo la dirección y elige el anclaje. |
| Redondear / editar vértice 3D (J, F) | Selecciona un nodo interior, arco existente o trayectoria redondeada; establece el radio. Cero elimina el redondeo. |
| Alternar control de redondeos | Alterna la trayectoria redondeada y su polilínea de control. |

En las curvas vinculadas, editar la polilínea base puede actualizar la curva resultante.

## 2. Perfiles y barridos

- **Perfil perpendicular a trayectoria 3D:** selecciona una trayectoria, opcionalmente junto con un sketch cerrado. Crea una sección normal a la trayectoria y ajusta su ubicación y orientación. Selecciona una sección existente para editarla.
- **Asistente de barridos 3D:** selecciona la trayectoria o sus perfiles vinculados. Permite barridos de sección constante o variable entre varios perfiles, guía auxiliar y correspondencia manual de canales en contornos compatibles. Selecciona el barrido existente para modificar sus parámetros.

Comprueba las secciones y la orientación a lo largo del recorrido; una trayectoria muy cerrada o una sección grande pueden producir autointersecciones.

## 3. Edición y selección CAD

**Editar vértices, aristas y caras CAD (J, M)**

1. Selecciona uno o varios vértices, aristas o caras de un mismo sólido compatible.
2. Usa la pestaña Mover, Girar o Escalar. Arrastra los manipuladores o introduce valores numéricos.
3. Si necesitas modificar gradualmente los vecinos, activa la edición proporcional y ajusta el radio. Si necesitas conservar elementos, utiliza las restricciones geométricas cuando estén disponibles.
4. Si necesitas conservar las caras planas compatibles, activa la planitud; esta modalidad restringe giro, escala u otros controles incompatibles. El snap permite alinear una coordenada a un vértice de referencia. No implica fusionar vértices salvo que se active una opción explícita de fusión compatible.
5. Comprueba la vista y acepta. Si la reconstrucción no puede validarse, ajusta la modificación o cancela.

**Selección por arrastre 3D (J, B):** selecciona el sólido, elige vértices/aristas/caras y el método pincel o marco. Puedes añadir, quitar o reemplazar selección, incluir elementos ocultos y repetir varios gestos. OK deja la selección estándar de FreeCAD preparada para otra herramienta.

### Atajos con el foco en el visor

| Editor | Teclas simultáneas | Acción |
|---|---|---|
| Edición CAD/trayectorias | Mayús+G / Mayús+R / Mayús+S | Mover / Girar / Escalar |
| Selector CAD | Mayús+V / Mayús+E / Mayús+F | Vértices / Aristas / Caras |

Cambiar de transformación conserva los valores de la edición; cambiar el tipo de elemento vacía la selección anterior, igual que el desplegable. ⇧ significa Mayús. Los atajos no validan ni cierran el panel y no cambian la configuración de navegación del ratón.

## 4. Deformación CAD y mallas

- **Jaula de deformación libre (FFD, J, K):** selecciona un sólido o una malla cerrada compatible. Elige entre 2 y 4 nodos por eje, selecciona nodos o capas y mueve, gira o escala grupos. Los elementos fijos se mantienen en su sitio; los grupos rígidos móviles conservan su forma dentro de las posibilidades geométricas. Ajusta la transición y valida. Una nueva jaula puede partir de un resultado anterior.
- **Torsión total (J, P):** selecciona el sólido o malla completa, el eje X/Y/Z y el ángulo. En CAD también se admite una cara extrema en los casos compatibles.
- **Torsión suave localizada (J, T):** define la zona de influencia y el ángulo, manteniendo el efecto gradual fuera de la zona seleccionada.
- **Secciones axiales y torsión con extremos protegidos (J, U):** posiciona los dos planos de corte, ajusta la zona intermedia y gira un extremo rígido. Comprueba la orientación y el alcance en el visor.
- **Flexión CAD / malla (Bend, J, O):** selecciona el sólido o malla, elige flexión total o con extremos protegidos, el eje y la dirección transversal. Ajusta el ángulo/radio con los controles o tiradores. En la modalidad protegida ajusta los planos y su orientación; la región intermedia se flexiona y los extremos mantienen su forma en los casos compatibles.

La jaula, torsión y flexión pueden generar geometría incompatible cuando la deformación es excesiva o las superficies se cruzan. No todas las topologías admiten todas las modalidades. Conserva el original y revisa los avisos.

## 5. Modelado de superficies CAD

- **Subdividir caras y aristas de sólido 3D (J, L):** selecciona las caras o aristas compatibles; elige posición o distribución de cortes. El motor puede derivar a subdivisión U/V cuando corresponda.
- **Subdivisión CAD U/V exacta o suave (J, V):** divide las superficies seleccionadas o el sólido en direcciones paramétricas U/V. El modo exacto conserva el soporte; el suave puede modificar la forma. Usa las opciones de protección disponibles.
- **Inset — insertar cara interior (J, I):** selecciona una cara. Define margen o escala en caras planas (también con agujeros). En curvas compatibles, elige la modalidad UV o el margen adaptativo en mm. Genera una región interior y su marco, dejando el soporte original. La cara nueva puede extruirse después.
- **Corte interactivo (Cut, J, X):** selecciona un sólido CAD completo y orienta la vista. Dibuja rectángulo, círculo o polígono en el visor. Elige eliminar interior, conservar interior o separar, y ajusta el sentido o profundidad según los controles disponibles. Comprueba la vista antes de confirmar. No es un cortador directo de mallas.
- **Extruir cara de sólido 3D (J, E):** selecciona una cara plana o curva compatible. Una distancia positiva crea una extensión y una negativa un hundimiento. En curvas, la extrusión convencional sigue la normal central; el modo suave crea un relieve o depresión con transición. No todos los recortes, polos y curvas permiten ambos modos.
- **Suavizado de aristas (J, Q):** selecciona aristas, caras o el sólido. Ajusta un radio constante o variable cuando se ofrezca; utiliza los tiradores y la búsqueda del radio comprobado. El núcleo puede prolongar la transición por aristas tangentes.
- **Unificar caras CAD (J, W):** selecciona las regiones o el sólido entero. Indica tolerancia geométrica, calcula la unificación y revisa número de caras y desviación. Las regiones no compatibles se conservan cuando es posible. El botón Detalles permite consultar el resultado antes de aceptar.

## 6. Utilidades CAD

| Herramienta | Uso |
|---|---|
| Copiar caras como superficies independientes | Selecciona caras de un sólido y genera copias sin grosor. |
| Desfase 3D (Part) | Abre el comando nativo Part Offset en el mismo banco. |
| Copia CAD independiente (coordenadas globales) | Genera una copia autónoma del sólido, cara o envolvente compatible. |
| Preparar geometría CAD (continuidad C0, J, N) | Analiza la geometría y separa discontinuidades compatibles en una copia, sin convertir a malla. |

Las superficies copiadas y los desfases abiertos compatibles pueden editarse seleccionando subelementos con J, M. No todas las geometrías recuperadas admiten nuevos encadenamientos.

## 7. Edición directa de mallas

Selecciona una malla cerrada y abre **Editar elementos de malla**.

- **Selección:** elige vértices, aristas o caras triangulares; clic individual, marco, pincel o anillo/contorno. Configura visibilidad, simetría y tipo de contorno cuando corresponda. Las secciones geométricas permiten trabajar con planos que atraviesan la malla.
- **Transformar:** selecciona elementos y elige mover, girar o escalar. Ajusta la influencia proporcional; cuando proceda, utiliza el refinamiento adaptativo para repartir mejor la transformación.
- **Suavizado:** aplica el pincel y ajusta intensidad, radio y protección de aristas. Comprueba que no desaparezcan detalles importantes.

Ctrl+Z permite deshacer modificaciones dentro de esta sesión. El resultado aceptado conserva el original. La navegación del visor mantiene el comportamiento nativo de FreeCAD; la rueda y las combinaciones de navegación no se usan para aceptar la edición.

## 8. Reconstruir malla a BRep (J, Y)

1. Selecciona una malla (por ejemplo un STL) y abre **Reconstruir malla a BRep**.
2. Empieza con la tolerancia automática. Si hace falta, marca **Usar tolerancia personalizada** y establece un valor en mm. Cambiarla requiere repetir el análisis.
3. Pulsa **Analizar superficies**. La malla coloreada muestra planos, cilindros, conos, esferas, toroides, B-spline u otras clases cuando son reconocidas. El rojo indica las regiones sin identificar. El desplegable permite comparar los reconocimientos disponibles.
4. Pulsa **Reconstruir sólido**. El motor prueba estrategias automáticas según la geometría. Compara la columna **Regiones · área** de la malla con **Caras CAD** del resultado. Consulta **Detalles de reconstrucción** si necesitas información adicional.
5. Si el resultado te sirve y está validado, pulsa **Crear sólido**. Se añade un objeto BRep independiente y se conserva la malla de origen.

Una zona identificada puede acabar facetada si sus límites no permiten recortarla o unirla a otras superficies. Un 100 % reconocido no equivale a un 100 % conservado. La densidad y calidad de la triangulación condicionan el ajuste. Inspecciona la forma y la cantidad de caras antes de utilizar el sólido.

## 9. Inspeccionar y reparar malla

Desde el panel de reconstrucción, pulsa **Inspeccionar y reparar malla**.

1. Pulsa **Analizar malla**. Activa/desactiva las categorías de defectos y usa **Centrar defectos visibles** para localizarlos.
2. Pulsa **Reparar una copia**. Según los defectos, el motor intenta limpiar facetas, corregir orientación, cerrar bordes y reparar envolventes compatibles. El original no se modifica.
3. Revisa los resultados y activa **Mostrar regiones reparadas** cuando esté disponible. Comprueba la nueva malla y analízala de nuevo antes de reconstruirla a CAD.

Algunas reparaciones pueden necesitar OpenSCAD. En Windows compatible el panel puede ofrecer la instalación portátil opcional; solo se realiza con autorización y la carpeta se confirma al finalizar. En usos posteriores se reutiliza sin mostrar permanentemente la ruta.

Las mallas con fragmentos abiertos, logos superpuestos, costuras complejas o geometría ausente pueden no admitir reparación automática. No confundir una malla cerrada con una recuperación exacta del diseño.

## 10. Cómo comunicar una incidencia

Indica las versiones de FreeCAD y del workbench, comando, selección, pasos, parámetros y resultado. Adjunta una captura y, cuando sea posible, un archivo FCStd o STL que puedas compartir. Conserva una copia de la geometría original. No es necesario instalar herramientas de desarrollo para utilizar la versión pública.

Consulta [limitaciones](docs/LIMITATIONS.md) y [cambios por versión](CHANGELOG.md). Los documentos técnicos históricos explican los algoritmos; los controles descritos en esta guía corresponden a la versión 0.29.82.
