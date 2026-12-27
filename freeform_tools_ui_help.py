"""Presentation-only contextual help, shared by task panels and assistants.

Never touches values, selection, enabled state, signals, or geometry. Existing
concise help takes precedence; no tooltip is inherited from a panel container.
"""
from freeform_tools_i18n import text, language

# Spanish label | Spanish help | English help. Labels are resolved through the
# existing translation catalog, keeping widget IDs and option data untouched.
_ROWS = """
Modalidad|Elige qué zona se deforma y cuáles quedan protegidas.|Choose which region deforms and which regions remain protected.
Eje longitudinal|Eje global a lo largo del cual se aplica la flexión.|Global axis along which the bend is applied.
Dirección de flexión (azimut)|Orienta el plano de flexión alrededor del eje longitudinal; tirador verde.|Orient the bending plane around the longitudinal axis; green handle.
Ángulo de flexión|Ángulo firmado del giro; arrastra el tirador amarillo.|Signed bend angle; drag the yellow handle.
Radio de flexión|Radio de la línea neutra; modifica también el ángulo.|Neutral-line radius; also changes the angle.
Invertir extremo fijo|Intercambia el extremo que permanece inmóvil.|Swap the end that remains stationary.
Vista previa sombreada|Muestra la superficie deformada provisional.|Show the provisional deformed surface.
Restablecer flexión|Vuelve a una flexión de cero grados.|Reset bend to zero degrees.
Eje de torsión|Eje global alrededor del cual gira la pieza.|Global axis around which the part twists.
Giro total|Ángulo de giro firmado a lo largo del tramo.|Signed twist angle along the interval.
Giro|Ángulo firmado de la sección seleccionada.|Signed rotation angle of the selected section.
Invertir sentido del eje|Invierte la dirección desde la que se mide el tramo.|Reverse the direction from which the interval is measured.
Tipo de influencia|Elige si el extremo final gira o ambos extremos quedan fijos.|Choose a rotated final end or two fixed ends.
Unidades del tramo|Mide el tramo en porcentaje o distancia desde su extremo de referencia.|Measure the interval as a percentage or distance from its reference end.
Inicio del tramo|Posición del plano azul; arrastra su tirador para ajustarla.|Blue plane position; drag its handle to adjust.
Final del tramo|Posición del plano naranja; arrastra su tirador para ajustarla.|Orange plane position; drag its handle to adjust.
Plano activo|Elige el plano azul o naranja que vas a orientar.|Choose the blue or orange plane to orient.
Azimut de la normal|Giro horizontal de la normal del plano activo.|Horizontal angle of the active plane normal.
Elevación de la normal|Inclinación de la normal respecto al plano XY.|Tilt of the normal relative to the XY plane.
Desplazamiento normal|Distancia a desplazar el plano; positiva hacia el otro plano.|Plane offset distance; positive toward the other plane.
Desplazar|Aplica la distancia normal indicada.|Apply the specified normal offset.
Cara plana|Cara de referencia para alinear el plano activo.|Reference face for aligning the active plane.
Alinear con cara|Alinea el plano con la cara elegida en la lista.|Align the plane with the face chosen in the list.
Usar cara seleccionada|Alinea el plano con una cara plana seleccionada en el visor.|Align the plane with a planar face selected in the view.
Restablecer planos|Recupera las posiciones y orientaciones iniciales de los planos.|Restore the initial plane positions and orientations.
Planos paralelos|Los dos planos son perpendiculares al eje longitudinal.|Both planes are perpendicular to the longitudinal axis.
Planos independientes|Permite posicionar y orientar cada plano por separado.|Position and orient each plane independently.
Vista previa en directo|Actualiza la vista provisional al cambiar los valores.|Update the preview when values change.
Restablecer giro a 0°|Devuelve el ángulo a cero sin cerrar la herramienta.|Reset the angle to zero without closing the tool.
Alcance axial|Longitud desde la sección de referencia sobre la que disminuye el efecto.|Length from the reference section over which the effect fades.
Alcance desde el extremo|Longitud desde la tapa en la que se adapta la geometría.|Length from the cap over which geometry is adapted.
Escala uniforme de tapa|Cambia el tamaño de la tapa alrededor de su centro.|Resize the cap about its center.
Escala radial|Factor de tamaño transversal a la dirección axial.|Size factor transverse to the axial direction.
Mostrar isolíneas de influencia|Muestra curvas que indican la distribución del efecto.|Show curves indicating the distribution of the effect.
Mostrar secciones intermedias|Dibuja las secciones a lo largo del tramo.|Draw sections along the interval.
Eje global|Eje global perpendicular a los planos de corte.|Global axis perpendicular to the cutting planes.
Girar extremo de coordenada menor|Aplica el giro al lado de coordenada menor.|Apply twist to the lower-coordinate side.
Mostrar numeración de vértices|Muestra los identificadores de los vértices en el visor.|Show vertex identifiers in the view.
Mostrar numeración de nuevos vértices|Identifica los vértices creados por la operación.|Identify vertices created by the operation.
Escala uniforme (XYZ)|Mantiene el mismo factor de escala en los tres ejes.|Use the same scale factor on all three axes.
Snap a vértices (eje activo)|Alinea un nodo con una referencia solo en el eje activo, sin fusionarlos.|Align a node to a reference on the active axis only, without welding.
Nodo móvil|Vértice seleccionado que se usará para alinear la coordenada.|Selected vertex used to align the coordinate.
Referencia original|Vértice de destino en la geometría original.|Target vertex in the original geometry.
Eje|Coordenada global que se igualará con la referencia.|Global coordinate to match with the reference.
Activar edición proporcional|Extiende la transformación a los nodos vecinos según distancia.|Extend the transform to nearby nodes based on distance.
Edición proporcional|Extiende el efecto a los elementos vecinos dentro del radio.|Extend the effect to nearby elements within the radius.
Influencia|Elige cómo disminuye la deformación con la distancia.|Choose how the deformation fades with distance.
Radio de influencia|Distancia máxima a la que llega la edición proporcional.|Maximum distance reached by proportional editing.
Curva de influencia|Forma en que disminuye el efecto dentro del radio.|How the effect fades within the radius.
Paso de arrastre|Restringe los tiradores a incrementos del tamaño indicado.|Constrain handles to increments of the specified size.
Restablecer transformación|Recupera los valores iniciales de esta edición.|Restore the initial values for this edit.
Preservar continuidad de superficies|Intenta suavizar la unión con superficies vecinas durante la edición.|Try to keep smooth joins with neighboring surfaces during editing.
Preservar planitud (desplazamiento)|Mantiene planas las caras compatibles al desplazar vértices.|Keep compatible faces planar when moving vertices.
Preservación de planitud|Ajusta nodos vecinos para mantener las caras compatibles planas.|Adjust neighboring nodes to keep compatible faces planar.
Caras a conservar|Elige qué caras inicialmente planas se mantienen.|Choose which initially planar faces are preserved.
Alcance del ajuste|Limita qué caras vecinas pueden adaptarse.|Limit which neighboring faces can adapt.
Reconstrucción de caras|Elige cómo reconstruir las caras deformadas.|Choose how to rebuild deformed faces.
Seleccionar elementos fijos en el visor (pausa manipuladores)|Activa la selección de elementos a bloquear; Ctrl añade a la selección.|Enable selection of elements to lock; Ctrl adds to the selection.
Añadir selección|Añade los elementos seleccionados con los ejes marcados.|Add selected elements with the checked axes.
Aplicar lista|Actualiza las restricciones a partir de los identificadores escritos.|Update restrictions from the entered identifiers.
Liberar todos|Elimina las restricciones de los elementos.|Remove all element restrictions.
Transición suave|Distancia en la que disminuye el efecto de la restricción.|Distance over which the constraint fades.
Seleccionar capa|Selecciona todos los nodos de la capa indicada.|Select every node in the specified layer.
Todos|Selecciona todos los elementos disponibles.|Select all available elements.
Ninguno|Vacía la selección actual.|Clear the current selection.
Tolerancia de deformación (muestreada)|Error objetivo entre la deformación ideal y la triangulación.|Target error between ideal deformation and triangulation.
Guardar diagnóstico de malla|Guarda los datos de validación para revisar incidencias.|Save validation data to investigate issues.
Margen interior|Distancia desde el borde hacia el interior de la cara.|Distance inward from the face boundary.
Escala interior|Tamaño del contorno interior respecto al original.|Size of the inner contour relative to the original.
Ancho conservado|Porcentaje aproximado del ancho de material que se conserva.|Approximate percentage of material width retained.
Escala UV de la meseta|Tamaño de la zona superior del relieve en el espacio UV.|Size of the relief plateau in UV space.
Distancia (+ / −)|Positiva para extruir hacia fuera; negativa para vaciar.|Positive to extrude outward; negative to recess.
Escala de la cara nueva|Factor de tamaño del extremo de la extrusión.|Size factor of the extrusion end.
Desplazamiento U|Desplaza el taladro en la dirección local U.|Move the hole along local U.
Desplazamiento V|Desplaza el taladro en la dirección local V.|Move the hole along local V.
Diámetro nuevo|Diámetro de la sección circular del taladro.|Diameter of the hole's circular section.
Número de cortes por dirección|Número de nuevas divisiones en cada dirección elegida.|Number of new cuts in each selected direction.
Posición (un solo corte)|Ubicación relativa del corte único sobre la arista.|Relative position of a single cut along the edge.
Desplazar distribución (varios)|Reparte los cortes hacia uno u otro extremo.|Bias multiple cuts toward either end.
Invertir sentido de las aristas|Invierte el origen desde el que se miden los cortes.|Reverse the origin from which cuts are measured.
Mostrar numeración de vértices (nuevos en amarillo)|Identifica los vértices creados, en amarillo.|Identify newly created vertices in yellow.
Región de los cortes|Elige las caras a las que se aplican las divisiones UV.|Choose faces to receive UV divisions.
Divisiones U (regiones)|Número de regiones en la dirección paramétrica U.|Number of regions along parameter U.
Divisiones V (regiones)|Número de regiones en la dirección paramétrica V.|Number of regions along parameter V.
Intensidad de suavizado|Cantidad de modificación aplicada por el suavizado.|Amount of modification applied by smoothing.
Proteger aristas pronunciadas|Evita suavizar las uniones con ángulo marcado.|Avoid smoothing sharp joins.
Umbral de protección|Ángulo a partir del cual se protege una arista.|Angle above which an edge is protected.
Tolerancia geométrica|Desviación geométrica objetivo de la reconstrucción.|Target geometric deviation of the reconstruction.
Calcular unificación|Intenta unir las caras seleccionadas y comprueba el resultado.|Try to merge selected faces and verify the result.
Exportar diagnóstico|Guarda los datos técnicos de la operación.|Save technical operation data.
Tipo de elemento|Elige vértices, aristas o caras para seleccionar.|Choose vertices, edges or faces for selection.
Modo de selección|Clic individual: Ctrl añade/quita; marco o pincel para varios elementos.|Single click: Ctrl adds/removes; box or brush for multiple elements.
Atravesar la malla|Incluye elementos ocultos por la superficie visible.|Include elements hidden behind the visible surface.
Radio del pincel|Tamaño del pincel en el visor, en píxeles.|Brush size in the view, in pixels.
Tipo de contorno|Selecciona aristas existentes o una banda próxima al plano de corte.|Select existing edges or a band near the cutting plane.
Ángulo mínimo entre caras|Ángulo mínimo para reconocer una arista característica.|Minimum angle for identifying a feature edge.
Tolerancia del plano|Distancia admisible de las aristas al plano.|Allowed distance of edges from the plane.
Selección simétrica|Incluye elementos equivalentes al otro lado del plano.|Include corresponding elements across the plane.
Plano de simetría|Plano global sobre el que se refleja la selección.|Global plane across which the selection is mirrored.
Coordenada del plano|Posición del plano a lo largo de su eje normal.|Plane position along its normal axis.
Centrar plano en la malla|Sitúa el plano en el centro de los límites de la malla.|Place the plane at the mesh bounds center.
Calcular tolerancia según la malla|Estima una distancia de emparejamiento a partir de la triangulación.|Estimate pairing distance from the triangulation.
Lado de referencia|Lado desde el que se refleja la transformación.|Side from which the transform is mirrored.
Mostrar vértices|Muestra los nodos de la malla en el visor.|Show mesh vertices in the view.
Proteger aristas marcadas|Evita que el suavizado borre las aristas pronunciadas.|Keep smoothing from flattening sharp edges.
Tolerancia de refinamiento|Error objetivo para subdividir localmente la triangulación.|Target error for local triangle refinement.
Plano de sección|Orientación del plano que insertará el contorno real.|Orientation of the plane that inserts the actual contour.
Coordenada del plano (mm)|Ubicación del corte; también puedes arrastrar la flecha.|Cut location; you can also drag the arrow.
Insertar sección|Confirma el nuevo contorno sin separar la malla.|Confirm the new contour without splitting the mesh.
Cancelar sección|Descarta la previsualización del corte.|Discard the cut preview.
Analizar malla|Detecta y clasifica defectos de la malla original.|Detect and classify defects in the original mesh.
Reparar una copia|Intenta corregir los defectos elegidos en una nueva malla.|Try to fix selected defects in a new mesh.
Centrar defectos visibles|Centra la vista en las zonas defectuosas visibles.|Center the view on visible defect regions.
Guardar informe de inspección|Exporta los resultados del análisis y reparación.|Export inspection and repair results.
Reconocer cilindros|Busca superficies cilíndricas a partir de regiones de triángulos.|Detect cylindrical surfaces from triangle regions.
Reconocer conos|Busca regiones que puedan reconstruirse como conos.|Find regions that can be reconstructed as cones.
Reconocer esferas|Busca regiones que puedan reconstruirse como esferas.|Find regions that can be reconstructed as spheres.
Tolerancia orgánica|Desviación objetivo para el ajuste de superficies libres.|Target deviation for freeform surface fitting.
1. Analizar regiones|Detecta regiones candidatas antes de reconstruir.|Detect candidate regions before reconstruction.
2. Generar y comprobar BRep|Reconstruye las regiones y comprueba el sólido.|Rebuild regions and verify the solid.
Colorear regiones · pendientes en rojo|Identifica las regiones y marca en rojo las pendientes.|Identify regions and highlight unresolved ones in red.
Usar tolerancia personalizada|Sustituye la tolerancia automática por el valor indicado.|Use the specified value instead of automatic tolerance.
Reconstruir sólido|Intenta obtener un BRep utilizable desde la malla.|Try to obtain a usable BRep from the mesh.
Guardar diagnóstico|Exporta el diagnóstico técnico y los datos de origen.|Export technical diagnostics and source data.
Dibujar con clic izquierdo en la vista 3D|Añade puntos al plano activo con el ratón.|Add points on the active plane with the mouse.
Plano de dibujo|Automático sigue las vistas principales; manual fija un plano.|Automatic follows principal views; manual fixes a plane.
Plano por el último punto (origen si vacío)|Coloca el plano de dibujo en el último punto añadido.|Place the drawing plane at the last added point.
Cota del plano (mm)|Distancia del plano de dibujo respecto al origen global.|Drawing-plane offset from the global origin.
Ajustar clics a múltiplos globales de|Redondea las coordenadas capturadas al paso indicado.|Snap captured coordinates to the specified increment.
Añadir punto por XYZ|Inserta un punto con las coordenadas indicadas.|Insert a point at the specified coordinates.
Quitar último punto|Elimina el último punto añadido a la trayectoria.|Remove the last point added to the path.
Mostrar manejadores de tangencia|Muestra los tiradores para modificar las tangentes.|Show handles for editing tangents.
Extremo (si coinciden)|Elige qué extremo editar si ambos manejadores coinciden.|Choose which end to edit if both handles overlap.
Arrastre restringido|Limita el movimiento de los manejadores al plano o eje elegido.|Restrict handle movement to the chosen plane or axis.
Restablecer tangencias|Recupera las tangentes iniciales.|Restore initial tangents.
Distancia entre polos|Distancia del extremo al polo adyacente.|Distance from the endpoint to its adjacent pole.
Previsualizar curva y polos|Muestra el efecto antes de confirmar.|Show the effect before confirming.
Referencia|Elige qué extremo permanece fijo al modificar la longitud.|Choose which endpoint stays fixed when changing length.
Valor|Longitud o incremento, según el modo activo.|Length or increment, depending on the active mode.
Perfil|Tipo de sección que se colocará sobre la trayectoria.|Type of section placed on the path.
Posición|Elige si la ubicación se mide en porcentaje o distancia.|Choose percentage or distance for the location.
Porcentaje|Ubicación relativa a la longitud total de la trayectoria.|Position relative to the full path length.
Distancia recorrida|Longitud medida a lo largo de la trayectoria.|Distance measured along the path.
Invertir sentido de recorrido|Mide la posición desde el otro extremo de la trayectoria.|Measure position from the other end of the path.
Arriba del perfil|Dirección de referencia para orientar el perfil.|Reference direction for orienting the profile.
Giro sobre tangente|Rotación del perfil alrededor de la tangente local.|Rotate the profile about the local tangent.
Anchura|Dimensión horizontal de la sección.|Horizontal section dimension.
Altura|Dimensión vertical de la sección.|Vertical section dimension.
Punto de anclaje|Punto del perfil que se sitúa sobre la trayectoria.|Profile point placed on the path.
X local del anclaje|Coordenada horizontal local del anclaje.|Local horizontal anchor coordinate.
Y local del anclaje|Coordenada vertical local del anclaje.|Local vertical anchor coordinate.
Vértice original|Usa un vértice del perfil original como referencia.|Use an original profile vertex as reference.
Desplazamiento ΔX|Separación del perfil en su eje local X.|Profile offset along its local X axis.
Desplazamiento ΔY|Separación del perfil en su eje local Y.|Profile offset along its local Y axis.
Previsualizar perfil y anclaje en la vista 3D|Muestra la posición y orientación antes de aceptar.|Show position and orientation before accepting.
Crear sólido cerrado|Cierra los extremos para obtener un sólido cuando sea posible.|Close the ends to obtain a solid when possible.
Orientación|Elige cómo sigue el perfil la dirección de la trayectoria.|Choose how the profile follows the path direction.
Binormal global|Vector de referencia para la orientación fija.|Reference vector for fixed orientation.
Guía auxiliar|Trayectoria adicional que controla la orientación.|Additional path controlling orientation.
Invertir sentido de la guía|Recorre la guía en sentido inverso.|Follow the guide in reverse.
Ley de giro|Distribución del giro a lo largo de la trayectoria.|Distribution of twist along the path.
Correspondencia de agujeros…|Asocia los agujeros de cada perfil a los canales del barrido.|Match each profile's holes to the sweep channels.
Transición en esquinas|Selecciona cómo se resuelven los cambios bruscos de dirección.|Choose how sharp path direction changes are handled.
Ocultar trayectoria y perfiles al aceptar (se conservan)|Oculta las referencias originales sin eliminarlas.|Hide original references without deleting them.
Calcular y previsualizar barrido|Intenta crear el barrido y comprueba su geometría.|Try to build the sweep and verify its geometry.
Elementos|Tipo de elemento que se seleccionará sobre el sólido.|Type of element to select on the solid.
Método|Elige selección por marco o pincel.|Choose box or brush selection.
Operación|Elige añadir, quitar o sustituir la selección.|Choose to add, remove or replace the selection.
Criterio del marco|Selecciona elementos tocados o completamente contenidos.|Select touched or fully enclosed elements.
Atravesar el sólido (incluye elementos ocultos)|Incluye elementos no visibles desde la vista actual.|Include elements hidden from the current view.
Vaciar selección|Deselecciona todos los elementos.|Deselect all elements.
Mostrar eje central y centros de secciones|Dibuja el eje y los centros de las secciones editables.|Draw the axis and editable section centers.
Autoorientar todas las secciones según los centros|Orienta las secciones a partir de la dirección entre centros.|Orient sections from the direction between centers.
Radio exterior|Radio del contorno exterior de la sección activa.|Outer radius of the active section.
Radio interior|Radio del conducto interior de la sección activa.|Inner radius of the active section.
Girar normal|Aplica la orientación indicada a la sección activa.|Apply the specified orientation to the active section.
Insertar sección a mitad del tramo siguiente|Añade una sección intermedia entre la activa y la siguiente.|Add a section between the active and next sections.
Longitud de prolongación|Distancia que se añadirá al inicio o final.|Distance to add at the start or end.
Prolongar inicio|Añade longitud en el extremo inicial del tubo.|Extend the start of the tube.
Prolongar final|Añade longitud en el extremo final del tubo.|Extend the end of the tube.
"""
_ROWS += """
Grado solicitado|Grado de la B-spline; limitado por el número de polos disponibles.|B-spline degree, limited by the number of available poles.
Nueva transformación|Mantiene la transformación actual y reinicia sus incrementos.|Keep the current transform and reset its increments.
Dirección|Elige una dirección predefinida o un vector XYZ personalizado.|Choose a predefined direction or custom XYZ vector.
Calcular vista CAD y validar|Calcula el resultado provisional y verifica su geometría.|Calculate the provisional result and verify its geometry.
Calcular y validar CAD|Calcula la geometría deformada y comprueba el sólido.|Calculate and check the deformed solid.
Calcular y validar malla|Calcula la triangulación deformada y verifica el resultado.|Calculate and verify the deformed triangulation.
Calcular y validar geometría CAD|Calcula la geometría y comprueba su validez.|Calculate geometry and verify validity.
Calcular y previsualizar geometría CAD|Calcula y muestra el resultado antes de aceptar.|Calculate and preview the result before accepting.
Validar malla deformada|Comprueba el estado de la malla resultante.|Check the resulting mesh.
Radio|Distancia o radio del efecto indicado por la herramienta.|Distance or radius of the effect selected by the tool.
Seleccionar elementos en el visor|Clic izquierdo añade; clic derecho elimina.|Left click adds; right click removes.
Fusionar nodos coincidentes (aristas conectadas)|Fusiona nodos coincidentes unidos por una arista original.|Merge coincident nodes connected by an original edge.
Inspeccionar y reparar malla|Abre la inspección de la malla original.|Open inspection of the original mesh.
Flexión total|Deforma toda la longitud de la pieza.|Bend the whole length of the part.
Flexión con extremos protegidos|Deforma el tramo entre los planos; conserva la geometría de los extremos.|Bend between the planes; preserve the end geometry.
Porcentaje (%)|Mide la posición como porcentaje de la longitud.|Measure position as a percentage of the length.
Distancia (mm)|Mide la posición en milímetros desde el extremo de referencia.|Measure position in millimeters from the reference end.
Escala uniforme|Mantiene las proporciones al cambiar de tamaño.|Keep proportions when resizing.
"""
def _pair(es,en):
    return es if language()=='es' else en

def _label_tips():
    out={}
    for line in _ROWS.strip().splitlines():
        if not line.strip():continue
        label,es,en=line.split('|')
        out[text(label).rstrip(':')]=_pair(es,en)
        out[text(label+':').rstrip(':')]=_pair(es,en)
    return out

# Ambiguous labels are resolved using the actual panel and attribute.
_ATTR = {
 'MovePanel': {
   'radius_field':('Radio de influencia alrededor de los nodos seleccionados.','Influence radius around selected nodes.'),
   'step':('Incremento usado durante el arrastre.','Increment used while dragging.'),
 },
 'GeneralPanel': {
   'smooth_check':('Favorece uniones suaves; puede modificar superficies vecinas.','Favor smooth joins; neighboring surfaces may change.'),
   'planarity_scope':('Ajusta todo el sólido o solo los vecinos por arista.','Adjust the whole solid or only edge neighbors.'),
 },
 'CagePanel': {
   'layer_axis':('Eje perpendicular a la capa de nodos.','Axis perpendicular to the node layer.'),
   'layer':('Índice de la capa que se seleccionará.','Index of the layer to select.'),
 },
 'BendPanel': {
   'plane_type':('Elige planos paralelos o independientes.','Choose parallel or independent planes.'),
   'plane_mode':('Usa planos paralelos o orienta cada plano de forma independiente.','Use parallel planes or orient each plane independently.'),
 },
 'MeshEditPanel': {
   'mode':('Mueve, gira o escala los elementos seleccionados.','Move, rotate or scale selected elements.'),
   'smooth_radius':('Arrastra sobre la superficie visible; cada pasada se puede deshacer.','Drag over the visible surface; each stroke can be undone.'),
   'section_slider':('Desliza para cambiar la ubicación del corte.','Slide to change the cut location.'),
 },
 'CreatePanel': {
   'mode':('Coordenadas absolutas XYZ o incrementos desde el último punto.','Absolute XYZ coordinates or offsets from the last point.'),
   'table':('Lista de puntos de la trayectoria.','Path point list.'),
   'plane':('Automático sigue las vistas principales o elige un plano fijo.','Automatic follows principal views or choose a fixed plane.'),
   'label':('Nombre del objeto que se creará.','Name of the object to create.'),
   'step':('Paso de ajuste de las coordenadas capturadas.','Snap increment for captured coordinates.'),
 },
 'TubePanel': {
   'combo':('Elige la sección circular activa.','Choose the active circular section.'),
   'mode':('Mover centro, girar normal o escalar radios.','Move center, rotate normal or scale radii.'),
   'axis':('Eje alrededor del cual gira la normal.','Axis about which the normal rotates.'),
   'angle':('Ángulo de giro de la normal.','Normal rotation angle.'),
 },
 'SweepDialog': {
   'list':('Marca un perfil inicial o varios perfiles a lo largo de la trayectoria.','Check one initial profile or several profiles along the path.'),
   'guide_combo':('Elige la trayectoria que controla la orientación.','Choose the path controlling orientation.'),
   'sample_count':('Número de secciones muestreadas para el barrido.','Number of sampled sweep sections.'),
 },
 'ScaledInsetPanel': {'mode':('Margen desde los bordes o escala del contorno.','Margin from edges or contour scale.')},
 'TangentDialog': {'mode':('Elige tangencia automática o manual.','Choose automatic or manual tangency.')},
 'PoleTangentDialog': {},
 'CurvedInsetPanel': {
   'mode':('Escala UV, margen UV aproximado o margen adaptativo sobre la superficie.','UV scale, approximate UV margin or adaptive surface margin.'),
 },
 'SurfaceExtrudePanel': {
   'mode':('Paredes convencionales o relieve suave con meseta.','Conventional walls or smooth relief with plateau.'),
 },
 'UVPanel': {
   'mode':('Subdivide exactamente o con suavizado de la retícula.','Exact subdivision or smoothing of the control grid.'),
 },
 'GeneralModifierPanel': {
    'mode':('Define la distribución axial del giro y escala.','Set axial distribution of twist and scale.'),
 },
 'LengthDialog': {
   'mode':('Introduce longitud final o variación de longitud.','Enter final length or change in length.'),
 },
 'ProfileDialog': {
   'radius':('Radio del perfil circular.','Radius of the circular profile.'),
 },
 'PaintPanel': {
   'radius':('Radio del pincel en píxeles.','Brush radius in pixels.'),
 },
}
# Direct form fields with variable axis labels.
_AXIS = {
 'centro':('Coordenada global del centro en este eje.','Global center coordinate on this axis.'),
 'global':('Coordenada global del vértice en este eje.','Global vertex coordinate on this axis.'),
 'Giro':('Ángulo de giro respecto al eje global indicado.','Rotation angle about the specified global axis.'),
 'Factor':('Factor de escala respecto al centro inicial de la selección.','Scale factor relative to the initial selection center.'),
 'Incremento':('Transformación en este eje respecto al inicio de la etapa.','Transform on this axis relative to the beginning of the stage.'),
 'Centro':('Coordenada del centro en este eje.','Center coordinate on this axis.'),
 'Normal':('Componente de la normal de la sección en este eje.','Section normal component on this axis.'),
 'Desplazar':('Desplazamiento de la tapa en este eje.','Cap displacement on this axis.'),
 'Girar':('Giro de la tapa alrededor de este eje.','Cap rotation about this axis.'),
}
def _lookup(label, tips):
    label=label.strip().rstrip(':')
    if label in tips:return tips[label]
    if label==text('Modo') or label==text('Modo:').rstrip(':'):return _pair('Elige el método de esta operación.','Choose the method for this operation.')
    if label in ('X','Y','Z'):
        return _pair('Componente en el eje '+label+'.','Component along the '+label+' axis.')
    if label.startswith('Δ') and label[1:] in 'XYZ':
        return _pair('Desplazamiento desde la posición inicial en este eje.','Displacement from the initial position on this axis.')
    for word,pair in _AXIS.items():
        for axis in 'XYZ':
            source=axis+' '+word if word in ('centro','global') else word+' '+axis
            if label==text(source):return _pair(*pair)
    if label.startswith(text('Bloquear vértices').split(' (')[0]) or label.startswith('Lock vertices'):
        return _pair('Elige los vértices que no deben desplazarse.','Choose vertices that must remain stationary.')
    if label.startswith('Preservar caras inicialmente planas') or label.startswith('Preserve initially planar faces'):
        return tips.get(text('Preservar planitud (desplazamiento)'))
    if label.startswith(text('Calcular y validar')) or label.startswith('Calculate and validate') or label in (text('Calcular vista CAD y validar'),text('Validar malla deformada'),text('Calcular y previsualizar geometría CAD')):
        return _pair('Calcula el resultado provisional y comprueba su geometría.','Calculate the provisional result and check its geometry.')
    return None

def compact_panel(panel):
    """Apply once before displaying a Qt form or dialog. Safe for test doubles."""
    try:
        from PySide import QtWidgets as Q, QtCore
    except ImportError:
        try:from PySide2 import QtWidgets as Q, QtCore
        except ImportError:
            try:from PySide6 import QtWidgets as Q, QtCore
            except ImportError:return
    root=getattr(panel,'form',getattr(panel,'dialog',panel))
    if not isinstance(root,Q.QWidget):return
    tips=_label_tips()
    root.setToolTip('')
    # Container help used to cover every descendant; clear it, not field help.
    for w in root.findChildren(Q.QWidget):
        if type(w) in (Q.QWidget,Q.QGroupBox,Q.QFrame,Q.QScrollArea,Q.QTabWidget):
            w.setToolTip('')
    for cls in reversed(type(panel).__mro__):
        for attr,pair in _ATTR.get(cls.__name__,{}).items():
            w=getattr(panel,attr,None)
            if isinstance(w,Q.QWidget) and (not w.toolTip() or len(w.toolTip())>160):
                w.setToolTip(_pair(*pair))
    # Explicitly handle list/array editors and nested restrictions.
    if any(c.__name__=='CreatePanel' for c in type(panel).__mro__):
        for w in getattr(panel,'fields',[]):w.setToolTip(_pair('Coordenada del punto en este eje, según el modo activo.','Point coordinate on this axis, according to the active mode.'))
    r=getattr(panel,'restrictions',None)
    entry=getattr(r,'entry',None)
    if isinstance(entry,Q.QLineEdit) and not entry.toolTip():
        entry.setToolTip(_pair('Identificadores: Face3:Z fija Z; Edge2:XY fija X e Y.','Identifiers: Face3:Z locks Z; Edge2:XY locks X and Y.'))
    # Form label and actual editor get the same help; composite rows distribute
    # their help only to the contained input fields.
    inputs=(Q.QAbstractButton,Q.QAbstractSpinBox,Q.QComboBox,Q.QLineEdit,Q.QAbstractSlider,Q.QListWidget,Q.QTableWidget)
    for form in root.findChildren(Q.QFormLayout):
        for i in range(form.rowCount()):
            label_item=form.itemAt(i,Q.QFormLayout.LabelRole)
            field_item=form.itemAt(i,Q.QFormLayout.FieldRole)
            if not label_item or not field_item:continue
            label=label_item.widget();field=field_item.widget()
            if not isinstance(label,Q.QLabel) or field is None:continue
            tip=_lookup(label.text(),tips)
            if isinstance(field,inputs):
                if tip and (not field.toolTip() or len(field.toolTip())>180):field.setToolTip(tip)
                if field.toolTip():label.setToolTip(field.toolTip())
            elif tip:
                for w in field.findChildren(Q.QWidget):
                    if isinstance(w,inputs) and not w.toolTip():w.setToolTip(tip)
                label.setToolTip(tip)
    # Nested lock dialogs use dynamic node labels, not fixed field captions.
    title=root.windowTitle()
    is_lock=title in (text('Bloquear vértices'),text('Bloquear vértices durante el ajuste'))
    is_channels=title==text('Correspondencia de canales')
    if is_channels:
        for w in root.findChildren(Q.QLineEdit):
            w.setToolTip(_pair('Orden de los agujeros; 2,1 intercambia dos. Vacío: automático.','Hole order; 2,1 swaps two. Empty: automatic.'))
    for w in root.findChildren(Q.QAbstractButton):
        if is_lock and isinstance(w,Q.QCheckBox):
            w.setToolTip(_pair('Marca este nodo para mantenerlo inmóvil.','Check this node to keep it stationary.'))
        # Do not change labels or command selection semantics.
        tip=_lookup(w.text(),tips)
        if tip and (not w.toolTip() or len(w.toolTip())>180):w.setToolTip(tip)
    for tabs in root.findChildren(Q.QTabWidget):
        for i in range(tabs.count()):
            title=tabs.tabText(i)
            options={'Mover':('Arrastra flechas XYZ o introduce coordenadas.','Drag XYZ arrows or enter coordinates.'),
              'Girar':('Arrastra aros o introduce ángulos.','Drag rings or enter angles.'),
              'Escalar':('Arrastra cubos o introduce factores de escala.','Drag cubes or enter scale factors.'),
              'Selección':('Elige elementos antes de transformar.','Select elements before transforming.'),
              'Transformar':('Mueve, gira o escala la selección.','Move, rotate or scale the selection.'),
              'Suavizado':('Arrastra el pincel sobre la superficie visible.','Drag the brush over the visible surface.')}
            for key,pair in options.items():
                if title==text(key):tabs.setTabToolTip(i,_pair(*pair))
                elif title.startswith(text(key)+' (⇧') and title.endswith(')'):
                    tabs.setTabToolTip(i,_pair(*pair)+' '+text('Atajo con el visor activo: Shift+')+title[-2])
    if type(panel).__name__=='MeshInspectionPanel':
        for w in getattr(panel,'checks',{}).values():
            if not w.toolTip():w.setToolTip(_pair('Muestra u oculta esta categoría de defectos.','Show or hide this defect category.'))
    # Option help is attached to the existing model, never to UserRole.
    role=getattr(getattr(QtCore.Qt,'ItemDataRole',QtCore.Qt),'ToolTipRole')
    for w in root.findChildren(Q.QComboBox):
        for i in range(w.count()):
            tip=_lookup(w.itemText(i),tips)
            if tip and not w.itemData(i,role):w.setItemData(i,tip,role)
