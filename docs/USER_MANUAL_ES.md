# Manual de usuario — FreeForm Tools 3D

**BETA 0.26.24** · [Inicio](../README_ES.md) · [English](USER_MANUAL.md) · [Demostraciones](../DEMOS_ES.md)

## Primeros pasos

1. Instala el complemento según el [README](../README_ES.md). Reinicia FreeCAD y abre FreeForm Tools 3D.
2. Abre o crea un documento. Selecciona el objeto o subelementos que requiera el comando. Usa Ctrl para selección múltiple cuando la herramienta lo permita.
3. Abre el comando desde la barra (las flechas despliegan los grupos), el menú FreeForm Tools 3D o su atajo. `J, M` significa pulsar J y después M.
4. Ajusta parámetros y comprueba la previsualización. Acepta con OK o cancela. La previsualización no garantiza que la reconstrucción final sea válida.

La interfaz sigue el idioma de FreeCAD: español o inglés (por defecto para los demás idiomas). Reinicia al cambiarlo. Algunos diagnósticos todavía pueden aparecer en español. Las dimensiones se expresan normalmente en mm y los giros en grados. Las herramientas de edición CAD suelen crear copias independientes; las trayectorias vinculadas pueden editar su objeto base. Guarda los originales. Las ayudas de cada panel se consultan situando el cursor sobre los controles.

## Referencia de comandos

Los 39 comandos se presentan en el orden de la barra y agrupados por familia. Un guion indica que no se declara un atajo propio en esta versión. Los nombres ingleses proceden del catálogo de traducción; las instrucciones resumen el uso previsto, no garantizan la compatibilidad con cualquier geometría.

### Polilíneas

#### <img src="../Resources/icons/create.svg" width="26" alt=""> Dibujar trayectoria 3D

**Atajo:** — · `FFT3D_CreateWire`

Abre un documento y el comando. Añade puntos sobre XY, XZ o YZ, o introduce coordenadas absolutas/relativas. Finaliza la cadena abierta.

#### <img src="../Resources/icons/convert.svg" width="26" alt=""> Convertir sketch a trayectoria 3D

**Atajo:** — · `FFT3D_FromSketch`

Selecciona un sketch formado por una cadena abierta de líneas conectadas. Convierte a polilínea Draft; el sketch original se conserva.

#### <img src="../Resources/icons/insert.svg" width="26" alt=""> Añadir vértices

**Atajo:** — · `FFT3D_AddVertex`

Selecciona una arista de una trayectoria Draft abierta para insertar un nodo, o un extremo para prolongarla. Define la posición del nuevo punto.

#### <img src="../Resources/icons/remove.svg" width="26" alt=""> Eliminar vértice

**Atajo:** — · `FFT3D_RemoveVertex`

Selecciona un nodo de la trayectoria y ejecuta el comando. Los vecinos se unen directamente; usa Deshacer si necesitas recuperar el punto.


### B-splines

#### <img src="../Resources/icons/spline.svg" width="26" alt=""> Dibujar B-spline 3D

**Atajo:** — · `FFT3D_DrawSpline`

Dibuja los polos XYZ de una curva abierta. Los polos controlan la forma, pero la curva no tiene por qué pasar por cada polo.

#### <img src="../Resources/icons/spline_link.svg" width="26" alt=""> B-spline desde polilínea

**Atajo:** — · `FFT3D_LinkSpline`

Selecciona una polilínea Draft abierta. Crea una B-spline que utiliza los vértices como polos vinculados; editar la polilínea modifica la curva.

#### <img src="../Resources/icons/spline_poles.svg" width="26" alt=""> Mostrar / ocultar control de curva

**Atajo:** — · `FFT3D_TogglePoles`

Selecciona una curva compatible o su polilínea de control. Alterna la visibilidad de los polos o puntos de paso para facilitar su edición.


### Curvas interpoladas y tangencias

#### <img src="../Resources/icons/interp_draw.svg" width="26" alt=""> Dibujar curva por puntos 3D

**Atajo:** — · `FFT3D_DrawInterpolated`

Dibuja los puntos de paso en el espacio. A diferencia de los polos de control, la curva interpolada pasa por estos puntos.

#### <img src="../Resources/icons/interp_link.svg" width="26" alt=""> Curva por puntos desde polilínea

**Atajo:** — · `FFT3D_LinkInterpolated`

Selecciona una polilínea Draft abierta y crea la curva interpolada vinculada a sus vértices.

#### <img src="../Resources/icons/interp_tangent.svg" width="26" alt=""> Control de tangencias 3D

**Atajo:** — · `FFT3D_Tangents`

Selecciona una B-spline compatible por polos o puntos de paso. Ajusta las tangentes de inicio y final mediante los controles del panel.

#### <img src="../Resources/icons/tangent_gizmo.svg" width="26" alt=""> Manejadores gráficos de tangencia

**Atajo:** `J, C` · `FFT3D_TangentGizmo`

Selecciona una B-spline y activa sus manejadores. Modifica gráficamente la tangencia en los extremos compatibles.


### Mover, girar y escalar

#### <img src="../Resources/icons/vertex.svg" width="26" alt=""> Mover vértices 3D

**Atajo:** `J, G` · `FFT3D_MoveVertex`

Selecciona nodos o subelementos compatibles. Arrastra las flechas XYZ o introduce coordenadas/desplazamientos. En CAD también puede abrir el editor general.

#### <img src="../Resources/icons/rotate.svg" width="26" alt=""> Girar vértices 3D

**Atajo:** `J, R` · `FFT3D_RotateVertex`

Selecciona los elementos y gira con los aros XYZ o ángulos numéricos alrededor del centro inicial de la selección. Comprueba la vista previa.

#### <img src="../Resources/icons/scale.svg" width="26" alt=""> Escalar vértices 3D

**Atajo:** `J, S` · `FFT3D_ScaleVertex`

Selecciona elementos y usa los tiradores XYZ o factores numéricos respecto al centro inicial de la selección. Evita colapsar la geometría.


### Alineación y longitud

#### <img src="../Resources/icons/align_horizontal.svg" width="26" alt=""> Alinear horizontal

**Atajo:** — · `FFT3D_AlignHorizontal`

Selecciona dos vértices de una trayectoria y utiliza una vista ortográfica adecuada. Alinea horizontalmente en esa vista conservando la profundidad.

#### <img src="../Resources/icons/align_vertical.svg" width="26" alt=""> Alinear vertical

**Atajo:** — · `FFT3D_AlignVertical`

Selecciona dos vértices y una vista ortográfica. Alinea verticalmente en pantalla conservando la profundidad.

#### <img src="../Resources/icons/length.svg" width="26" alt=""> Modificar longitud de arista 3D

**Atajo:** `J, A` · `FFT3D_EdgeLength`

Selecciona un segmento recto de la trayectoria. Introduce la longitud deseada sin cambiar la dirección espacial de la arista.


### Redondeos de trayectorias

#### <img src="../Resources/icons/fillet.svg" width="26" alt=""> Redondear / editar vértice 3D

**Atajo:** `J, F` · `FFT3D_Fillet`

Selecciona un nodo interior de una trayectoria compatible o un arco existente. Ajusta el radio de redondeo y comprueba que cabe entre los segmentos.

#### <img src="../Resources/icons/fillet_control.svg" width="26" alt=""> Alternar control de redondeos

**Atajo:** — · `FFT3D_FilletControl`

Selecciona una trayectoria redondeada o su polilínea de control. Alterna ambas vistas para acceder a la geometría de control.


### Perfiles y barridos

#### <img src="../Resources/icons/profile.svg" width="26" alt=""> Perfil perpendicular a trayectoria 3D

**Atajo:** — · `FFT3D_PathProfile`

Selecciona una trayectoria, opcionalmente junto con un sketch cerrado. Crea una sección normal a la trayectoria y define su posición y orientación; selecciona una sección existente para editarla.

#### <img src="../Resources/icons/sweep.svg" width="26" alt=""> Asistente de barridos 3D

**Atajo:** — · `FFT3D_ComplexSweep`

Selecciona una trayectoria o sus perfiles vinculados. Configura secciones, orientación y torsión según el caso. Comprueba el barrido y las tapas; las secciones y agujeros deben ser compatibles.


### Edición CAD y selección

#### <img src="../Resources/icons/solidvertex.svg" width="26" alt=""> Editar vértices, aristas y caras CAD

**Atajo:** `J, M` · `FFT3D_SolidVertex`

Selecciona uno o varios subelementos con Ctrl. Elige Mover, Girar o Escalar. Ajusta los controles XYZ; usa planitud o edición proporcional solo cuando el panel las ofrezca. Acepta tras comprobar la forma.

#### <img src="../Resources/icons/paint_select.svg" width="26" alt=""> Selección por arrastre 3D

**Atajo:** `J, B` · `FFT3D_PaintSelect`

Elige vértices, aristas o caras y el modo pincel o marco rectangular. Ajusta visibilidad y selección; acepta para dejar los elementos seleccionados y abrir otra herramienta.

#### <img src="../Resources/icons/cage.svg" width="26" alt=""> Jaula de deformación libre (FFD)

**Atajo:** `J, K` · `FFT3D_DeformationCage`

Selecciona un sólido compatible, define 2–4 nodos por eje y elige nodos o capas. Mueve, gira o escala la selección. Comprueba el resultado y acepta; puedes iniciar otra jaula sobre el nuevo sólido.


### Torsiones y regiones protegidas

#### <img src="../Resources/icons/solidtwist.svg" width="26" alt=""> Torsión suave de sólido 3D

**Atajo:** `J, P` · `FFT3D_SolidTwist`

Selecciona una cara extrema compatible. Ajusta el ángulo de torsión y comprueba el resultado. Admite prismas rectos y algunas otras configuraciones, no cualquier BRep.

#### <img src="../Resources/icons/solidlocaltwist.svg" width="26" alt=""> Torsión suave localizada

**Atajo:** `J, T` · `FFT3D_LocalTwist`

Selecciona una cara compatible y define alcance y giro de la región. En retículas UV compatibles puede ofrecer escala radial; conserva las zonas fuera del alcance según el motor disponible.

#### <img src="../Resources/icons/region.svg" width="26" alt=""> Secciones axiales y torsión con extremos protegidos

**Atajo:** `J, U` · `FFT3D_ProtectedRegion`

Define dos cortes axiales en geometría compatible. Ajusta el giro de un extremo rígido para preservar detalles fuera de la región de transición.


### Subdivisión y modelado de superficies

#### <img src="../Resources/icons/subdivide.svg" width="26" alt=""> Subdividir caras y aristas de sólido 3D

**Atajo:** `J, L` · `FFT3D_SubdivideSolid`

Selecciona caras o aristas compatibles. Configura cortes de anillo o subdivisión, incluidos los segmentos adicionales cuando estén disponibles. En otras superficies se abre la modalidad U/V.

#### <img src="../Resources/icons/subdivideuv.svg" width="26" alt=""> Subdivisión CAD U/V (exacta o suave)

**Atajo:** `J, V` · `FFT3D_SubdivideUV`

Selecciona caras o sólido compatible. Define particiones U y V; el suavizado es opcional y experimental. Selecciona aristas a proteger cuando corresponda. Vigila densidad y validez.

#### <img src="../Resources/icons/inset.svg" width="26" alt=""> Inset — insertar cara interior

**Atajo:** `J, I` · `FFT3D_Inset`

Selecciona una cara. En contornos planos compatibles usa margen en mm o escala; en parches curvos rectangulares usa escala U/V. Crea una región interior sin modificar la forma inicial.

#### <img src="../Resources/icons/solidextrude.svg" width="26" alt=""> Extruir cara de sólido 3D

**Atajo:** `J, E` · `FFT3D_SolidExtrude`

Selecciona una cara compatible y define distancia. En caras curvas rectangulares elige extrusión convencional o suave; una distancia negativa actúa hacia dentro. Comprueba las transiciones.

#### <img src="../Resources/icons/crease.svg" width="26" alt=""> Suavizar crestas de sólido CAD

**Atajo:** `J, Q` · `FFT3D_CreaseSmooth`

Selecciona aristas o caras. Ajusta radio constante o variable entre extremos. El núcleo puede prolongar el redondeo por cadenas tangentes y modificar caras vecinas.

#### <img src="../Resources/icons/reconstruct.svg" width="26" alt=""> Unificar / reconstruir caras CAD

**Atajo:** `J, W` · `FFT3D_ReconstructFaces`

Selecciona caras contiguas para unificación o reconstrucción, o caras B-spline compatibles para simplificación. Elige método exacto, B-spline u orgánico según el caso y revisa tolerancias y crestas.


### Secciones y taladros

#### <img src="../Resources/icons/tube.svg" width="26" alt=""> Editar secciones circulares de tubo

**Atajo:** `J, H` · `FFT3D_CircularSections`

Selecciona una sección circular compatible de un tubo. Desplaza, inclina o escala sus secciones; también puedes insertar o prolongar extremos cuando lo permita la geometría.

#### <img src="../Resources/icons/hole.svg" width="26" alt=""> Editar taladro cilíndrico pasante

**Atajo:** `J, D` · `FFT3D_HoleEdit`

Selecciona la pared de un taladro cilíndrico pasante o una arista circular completa. Cambia su posición o diámetro; comprueba el espesor de las paredes restantes.


### Utilidades de geometría CAD

#### <img src="../Resources/icons/copyface.svg" width="26" alt=""> Copiar caras como superficies independientes

**Atajo:** — · `FFT3D_CopyFaces`

Selecciona las caras y ejecuta el comando. Se crean copias CAD sin grosor. Oculta el sólido original si impide seleccionar las nuevas superficies.

#### <img src="../Resources/icons/offset3d.svg" width="26" alt=""> Desfase 3D (Part)

**Atajo:** — · `FFT3D_Offset3D`

Selecciona una superficie o sólido compatible. Ejecuta el desfase nativo de Part y configura distancia y relleno según el objeto. Comprueba la validez antes de editar el resultado.

#### <img src="../Resources/icons/standalone.svg" width="26" alt=""> Copia CAD independiente (coordenadas globales)

**Atajo:** — · `FFT3D_StandaloneCopy`

Selecciona un sólido o superficie individual. Crea una copia fuera de su contenedor conservando su posición global; el original no se modifica.

#### <img src="../Resources/icons/prepare.svg" width="26" alt=""> Preparar geometría CAD (continuidad C0)

**Atajo:** `J, N` · `FFT3D_PrepareCAD`

Selecciona la geometría que deseas analizar. Comprueba BOP y separa discontinuidades C0 compatibles sobre una copia. No suaviza, no convierte a malla y no garantiza reparar cualquier BRep.

## Procedimientos ilustrados

### Edición directa y planitud
Con J, M, selecciona el modo de transformación. La opción de planitud solo protege caras compatibles. La variante UV de planitud admite traslación sin edición proporcional ni restricciones por ejes. En caras curvas, puede aparecer la opción de preservar únicamente las caras inicialmente planas elegibles. La reconstrucción debe conservar la geometría protegida y superar BOP.

### Snap y fusión de vértices
En Mover, activa el snap a vértices. Selecciona nodo móvil, eje y referencia; arrastra una flecha o usa la alineación explícita de coordenada. Las otras dos coordenadas no cambian. Para fusión, activa la opción antes de alinear: solo se fusionan parejas disjuntas de nodos coincidentes en XYZ unidos por una arista original, en poliedros planos compatibles. La referencia de snap no tiene por qué coincidir con la pareja que se fusiona. Desactiva edición proporcional y restricciones por ejes. Si se rechaza la validación, reduce el desplazamiento o cancela.

### Jaula FFD
Selecciona un sólido compatible, crea una jaula de 2–4 nodos por eje y selecciona nodos, grupos o capas. Usa los modos de desplazamiento, giro y escala; comprueba la previsualización antes de confirmar. Las jaulas sucesivas pueden elevar la complejidad y el tiempo de cálculo. No se garantiza la reconstrucción de caras muy recortadas, costuras periódicas ni superficies densas.

### Modelado orgánico
En parches UV rectangulares sin polos ni agujeros, un inset curvo crea una región interior y ocho regiones de borde sobre la superficie original; la escala es paramétrica, no un margen constante en mm. La extrusión suave crea un relieve o depresión con transición y contorno fijo; la convencional desplaza la cara según su normal central y crea paredes. Usa J, V para subdivisión, J, I para inset y J, E para extrusión. No confundir la edición de un polo compatible con el soporte de inset o extrusión sobre polos.

### Torsiones y reconstrucción
J, P aplica torsión total; J, T, localizada. La modalidad para dos discos coaxiales y columnas cilíndricas macizas es una ruta específica; selecciona una cara exterior circular del disco. No se garantiza que una segunda torsión funcione. Para reconstrucción J, W: la unificación exacta requiere soportes compatibles; el ajuste B-spline u orgánico es experimental. Las retículas compatibles llegan hasta 36 caras; la simplificación matemática admite hasta 12 caras B-spline UV rectangulares. Revisa tolerancias, protección de crestas y desviaciones.

### Superficies y desfases
Copia una cara, aplica opcionalmente desfase nativo y selecciona un subelemento del resultado con J, M. Un shell realmente abierto permanece abierto; una envolvente cerrada compatible puede convertirse a sólido internamente. La recuperación de `BOPAlgo_InvalidCurveOnSurface` se intenta solo cuando ese es el diagnóstico exclusivo, con validación posterior. Se admiten ciertos parches con un polo mediante edición directa, sin continuidad avanzada ni modificadores por campo. No se garantiza reparar todos los offsets.

## Resolución de problemas

Si un comando no está disponible, comprueba el tipo de selección, que no exista otra sesión de edición activa y que el documento esté abierto. Si BOP rechaza el original, prueba Preparar CAD (J, N) cuando corresponda; si rechaza el resultado, reduce el alcance, la intensidad o la deformación. No desactives la validación para forzar una forma inválida. Consulta las [limitaciones conocidas](LIMITATIONS.md) y la [guía técnica](../GUIA_RAPIDA.md). Reporta fallos con versiones, selección, pasos, parámetros, Vista de informe y un FCStd o BRep compartible.

## Capturas de las demostraciones

Fotogramas reales de FreeCAD extraídos de los vídeos de la versión 0.26.24.

**Jaula FFD en una esfera: selección de capa y retícula.**

![Jaula FFD en una esfera: selección de capa y retícula.](images/01-ffd-cage.jpg)

[Ver demostración](../media/demos/01-ffd-cage.gif)

**Edición directa: cara seleccionada y manipulador.**

![Edición directa: cara seleccionada y manipulador.](images/02-direct-cad-editing.jpg)

[Ver demostración](../media/demos/02-direct-cad-editing.gif)

**Pieza escalonada: edición y controles de snap.**

![Pieza escalonada: edición y controles de snap.](images/03-snapping-and-merge.jpg)

[Ver demostración](../media/demos/03-snapping-and-merge.gif)

**Esfera subdividida durante la operación de modelado.**

![Esfera subdividida durante la operación de modelado.](images/04-organic-modeling.jpg)

[Ver demostración](../media/demos/04-organic-modeling.gif)

**Prisma después de una torsión.**

![Prisma después de una torsión.](images/05-solid-twist.jpg)

[Ver demostración](../media/demos/05-solid-twist.gif)

**Desfase de una cara curva durante la edición.**

![Desfase de una cara curva durante la edición.](images/06-surface-offset-editing.jpg)

[Ver demostración](../media/demos/06-surface-offset-editing.gif)
