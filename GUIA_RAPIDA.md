# FreeForm Tools 3D · BETA 0.26.23

Guía inicial en español. Las herramientas de edición generan geometría CAD/BRep, no mallas. Esta beta es experimental; conserva los archivos originales. Los comandos de polilíneas vinculadas pueden editar su objeto base. Usa Deshacer cuando corresponda.

## Instalación

Cierra FreeCAD. Sustituye la carpeta `FreeFormTools3D` completa dentro de la carpeta de complementos `Mod` del usuario por la del ZIP. Abre FreeCAD y selecciona FreeForm Tools 3D. Si conservabas una barra personalizada, quizá necesites mostrar o restablecer la barra del workbench.

## Barra de herramientas

La flecha de cada grupo abre los comandos relacionados. El menú FreeForm Tools 3D conserva los 39 comandos individuales y sus atajos anteriores.

| Grupo o comando | Uso básico |
|---|---|
| Polilíneas | Crear una trayectoria 3D, convertir un sketch lineal abierto, añadir o eliminar nodos. |
| B-splines | Dibujar, vincular a polilínea y mostrar/ocultar polos. |
| Curvas interpoladas y tangencias | Dibujar/vincular curvas que pasan por sus nodos y editar tangentes numérica o gráficamente. |
| Mover, girar y escalar | Seleccionar nodos y arrastrar manejadores XYZ, aros o tiradores; también permite valores numéricos. |
| Alineación y longitud | Alinear nodos horizontal/verticalmente o editar la longitud de una arista de trayectoria. |
| Redondeos de trayectorias | Crear o controlar redondeos sobre una trayectoria compatible. |
| Perfil y barrido complejo | Vincular perfiles y construir barridos sobre trayectorias compatibles. |
| Editar vértices, aristas y caras CAD | Seleccionar subelementos con Ctrl; mover, girar, escalar. El motor se elige según geometría. |
| Selección por pincel o marco | Seleccionar conjuntos de elementos con controles de visibilidad y tipo. Aceptar deja la selección activa. |
| Jaula FFD | Deformar globalmente sólidos compatibles mediante 2–4 nodos por eje; mover, girar o escalar grupos de nodos y capas. Una nueva jaula puede partir del resultado anterior. |
| Torsiones | Giro de sólido o torsión suave localizada en una cara compatible. |
| Región protegida | Crear cortes por planos y, en geometría compatible, aplicar giro a una región. |
| Subdivisiones | Subdivisión propagada por aristas o partición U/V exacta/suave. |
| Inset | Crear una región interior sobre una cara compatible sin modificar su forma. |
| Extrusión | Extruir o hundir una cara compatible; la versión curva depende de su dominio UV. |
| Suavizar crestas | Aplicar un suavizado localizado a aristas compatibles. |
| Reconstruir caras | Unificar o simplificar regiones compatibles dentro de las tolerancias disponibles. |
| Secciones circulares | Editar centros, normales y radios de tubos compatibles. |
| Editar taladro | Desplazar o redimensionar un taladro compatible. |
| Copiar caras | Seleccionar caras y crear copias independientes sin grosor. |
| Desfase 3D | Ejecutar el comando nativo Part_Offset en FreeForm Tools 3D. |
| Copia CAD independiente | Copiar un sólido, cara o envolvente individual a coordenadas globales. |
| Preparar CAD | Analizar BOP y separar discontinuidades C0 compatibles. |

## Planitud

Selecciona un vértice, una arista o una cara y abre Editar CAD (J, M). Para poliedros convexos analíticos se usa el editor clásico; los contornos cóncavos o soportes B-spline planos pueden usar el editor general. Este reconoce la planitud de la superficie mediante sus polos, no solo el nombre del tipo CAD. Activa Preservar planitud, elige el alcance y desplaza. Si hay caras curvas, puede aparecer Preservar caras inicialmente planas (n/total), que protege únicamente las regiones elegibles. La modalidad UV de planitud solo admite traslación sin edición proporcional ni restricciones por ejes. Si la reconstrucción no conserva las caras protegidas o no supera BOP, no se guarda.

## Editar una cara copiada o un desfase abierto

1. Selecciona una cara y pulsa Copiar caras; oculta el sólido original si se superpone.
2. Opcionalmente aplica Desfase 3D; si es una cara/shell abierto, no hace falta añadir espesor.
3. Selecciona un vértice, una arista o una cara del objeto resultante en el visor. Pulsa J, M (o Mover/Girar/Escalar).
4. Transforma y valida. Aceptar crea una nueva copia CAD independiente; el offset paramétrico anterior se conserva, oculto.

Soporte inicial: parches rectangulares UV no degenerados, parches recortados de cuatro bordes con mapa UV sin plegamiento y contornos planos compatibles. Un offset con relleno también puede editarse si todas sus caras son compatibles. No se garantiza edición de cualquier recorte curvo, polos, costuras, envolvente compleja u offset problemático. Las herramientas de extrusión, jaula e inset que requieren sólido mantienen sus requisitos. BOP sigue siendo obligatorio.

## Snap a vértices

En la pestaña Mover, activa **Snap a vértices (eje activo)**. Aparecen los números de nodos y los controles adicionales. Selecciona un nodo móvil (por ejemplo un extremo de la arista seleccionada). Al arrastrar una flecha, el nodo móvil se ajusta a la coordenada del eje activo de un nodo no seleccionado cercano en pantalla. El marcador turquesa indica la referencia. Para alinear aunque no estén próximos en pantalla, elige el nodo de referencia y el eje X/Y/Z y pulsa **Alinear coordenada**. También puedes elegir el eje y pulsar **Elegir y alinear en visor**: haz clic en un vértice turquesa; se elige y alinea directamente. Esc cancela. Si hay referencias superpuestas en pantalla, gira la vista o usa la lista. Se mantienen las coordenadas de los otros ejes. El selector de eje sigue el último desplazamiento; se puede cambiar manualmente. El mensaje junto al botón confirma el desplazamiento o que la coordenada ya coincidía. Si dos nodos coinciden en XYZ, se avisa; sin la opción de fusión, la edición CAD no admite esa coincidencia. Con planitud activa, el nodo destino queda fijo para ese ajuste. Una nueva transformación libre libera esta referencia temporal. Desactiva edición proporcional y restricciones geométricas antes de usar snap. Aceptar sigue requiriendo la validación del sólido.

**Fusión experimental:** en el editor general de sólidos totalmente planos de aristas rectas, marca **Fusionar nodos coincidentes (aristas conectadas)** antes de alinear. La referencia del snap fija solo la coordenada elegida; no necesita coincidir en XYZ con el nodo móvil. Se fusionan las parejas disjuntas reales de nodos seleccionados y no seleccionados que coincidan en XYZ y compartan una arista original. Al desplazar una cara pueden desaparecer sus paredes laterales si se colapsan, incluso con vértices intermedios colineales; se conservan los segmentos compartidos necesarios. El panel indica la cantidad de vértices y caras que se eliminarían. Se exige una envolvente cerrada, conexa, orientable, sin pinzamientos y BOP correcto; se genera una copia independiente. No se fusionan grupos de tres o más nodos ni coincidencias no conectadas. No disponible en el editor clásico ni en superficies abiertas o curvas. Sin suavizado, edición proporcional, giro, escala o restricciones por ejes. Si el cálculo rechaza la fusión, modifica el desplazamiento o cancela.

## Reportar un fallo

Indica versión de FreeCAD, versión de FreeForm Tools 3D, comando, selección, pasos y valores exactos. Incluye captura, texto de Vista de informe y, si es posible, el FCStd o BRep de prueba. En la jaula FFD siguen existiendo límites de densidad y casos no reconstruibles (por ejemplo, tapas muy recortadas o superficies muy densas). No se relajan las comprobaciones BOP para aceptar geometría inválida.


## Ayuda de los paneles

Las explicaciones generales se muestran al posar el cursor sobre los controles o el panel. Los avisos, datos de selección y resultados de validación siguen visibles.

### Reconstrucción y unificación de caras

Selecciona caras contiguas. Exacta: une regiones de la misma superficie geométrica. B-spline experimental: aproxima dos parches UV o una retícula rectangular completa de hasta 36 caras con lados comunes completos (también segmentados), reutiliza nudos compatibles y mantiene el perímetro fijo dentro de tolerancia. Para dos caras, si falla, prueba reparametrización longitudinal compatible; para retículas, ajuste conjunto alternativo (puede ser más lento). En ciclos UV o parametrizaciones incompatibles se intenta unificación exacta si es viable, sin alterar la geometría. Por defecto protege las crestas mayores de 1°; puedes autorizar una transición suave de crestas leves (experimental). Orgánica experimental: reutiliza directamente un soporte B-spline idéntico compartido cuando es posible; si no, intenta una B-spline cúbica compacta, permite mayor error interior, variación de volumen y un pequeño margen de unión CAD explícito. Admite regiones irregulares sin agujeros dentro de un soporte rectangular compatible de hasta 36 celdas (usa caras vecinas solo como referencia). Simplificación matemática: selecciona de 1 a 12 caras B-spline rectangulares UV (no necesitan ser contiguas), reduce nudos y polos sin cambiar el número de caras. Orgánica: margen adaptativo opcional hasta 0,000002 mm; adaptación voluntaria de una banda UV vecina de hasta cuatro caras, conservando el contorno exterior ampliado. No modifica el original. BOP obligatorio.

### Editar extremo de sólido CAD

Edición local de una tapa plana extrema. Se conserva la región fuera del alcance. Se intenta un loft de cinco secciones reales; si falla, se prueban alternativas (transformación afín en desplazamientos, o loft de 7/3 secciones). La alternativa afín puede generar un cambio de tangencia en la unión. Crea una copia independiente.

### Inset de contorno curvo

Elige margen interior constante en mm (desfase de contorno) o escala uniforme respecto al centroide. En caras cóncavas el escalado puede invadir el exterior. Se comprueba la contención antes de dibujar el contorno. Solo caras planas con un contorno, sin agujeros.

### Inset sobre superficie curva (experimental)

Crea una cara interior y ocho regiones de borde sobre la superficie original. Escala en U/V, no margen constante en mm. No cambia la forma ni el volumen. Requiere un parche rectangular UV sin polos ni agujeros; admite lados con varias aristas.

### Extrusión de superficie curva (experimental)

Modo convencional: traslada la cara según su normal central y genera paredes. Modo suave: crea un relieve o depresión con meseta central, transición progresiva y contorno fijo; reconstrucción B-spline local. Ambos requieren una región UV rectangular sin polos ni agujeros. Distancia negativa: hacia dentro.

### Suavizado localizado de crestas CAD

Redondeo tangencial de radio constante o variable entre dos extremos. Selecciona aristas o caras; se omiten las uniones ya tangentes según el umbral. El núcleo CAD puede prolongar el redondeo por cadenas tangentes y modificar las caras vecinas. Crea una copia independiente; validación BOP obligatoria.

### Torsiones: prismas con aristas segmentadas y conjuntos de columnas (0.26.20)

- J, P: torsión total. Conserva el motor paramétrico de prismas rectos; si la selección es una cara plana extrema y el motor clásico no admite la geometría, intenta el modificador CAD general con giro lineal a lo largo del eje (±180° en esta ruta).
- J, T: torsión localizada, con transición suave. Para una cara plana de un poliedro se intenta limpiar vértices colineales redundantes en una copia interna, sin modificar la geometría original. Se comprueban contornos, volumen y BOP.
- Para un sólido formado por dos discos coaxiales y columnas cilíndricas macizas, selecciona una cara exterior circular de un disco. J, P aplica el giro total entre las caras interiores de ambos discos; J, T permite controlar su alcance con transición suave. Los discos mantienen su geometría, y las columnas siguen secciones circulares giradas conjuntamente alrededor del eje. No se ofrece escala radial en esta modalidad. El resultado es una copia BRep no paramétrica, validada por BOP; el ajuste de las columnas es aproximado y se comprueba por muestreo. No se garantiza la edición posterior de todos sus parches periódicos.
- Se rechazan geometrías que no encajan en el modelo, uniones inválidas y errores de precisión. La pieza original se conserva. No se prometen torsiones de cualquier BRep.

### Offsets con errores de curvas sobre superficies
En edición directa, si BOP detecta exclusivamente `BOPAlgo_InvalidCurveOnSurface`, se intenta reconstruir la geometría sin deformarla antes de editar. La recuperación exige ajuste dentro de la precisión del editor, conectividad, contraste de volumen (o área) y BOP correcto. La edición final también debe superar BOP. No se garantiza recuperar todos los offsets; los demás errores BOP siguen bloqueando la operación.

### 0.26.23 — Edición de desfases y polos

El editor directo puede convertir una única envolvente cerrada válida a sólido sobre una copia de trabajo, conservando la numeración de sus subelementos y comprobando BOP. Si el BRep tiene exclusivamente errores InvalidCurveOnSurface, la reconstrucción previa refina el ajuste si las dimensiones exteriores no coinciden. Se admiten parches UV rectangulares con un único borde degenerado en un polo; en estos casos se usa edición directa sin continuidad avanzada ni modificadores por campo. Una superficie realmente abierta permanece abierta. No se eliminan las comprobaciones BOP.
