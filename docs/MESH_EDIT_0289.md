# Edición de mallas / Mesh editing — 0.28.9

## ES

### Insertar una sección real
1. Abre **Editar elementos de malla**, selecciona Vértices o Aristas y el modo **Anillo / contorno**.
2. Pulsa **Insertar sección real…**. Elige YZ (coordenada X), XZ (Y) o XY (Z). Introduce una coordenada absoluta en mm, dentro de los límites de la malla en ese eje. Si hay una selección, su coordenada media se sugiere inicialmente; si no, se sugiere el centro de la caja de la pieza.
3. Se insertan los vértices en las aristas atravesadas y se retriangulan los triángulos afectados. Las dos partes de la malla siguen unidas. Se seleccionan todos los anillos reales del plano, incluso los interiores. Si ya hay anillos exactos, se reutilizan. Para operar sobre uno solo, pulsa Ninguno y selecciónalo en modo Anillo plano o Sección geométrica del mismo eje. La simetría activa puede ampliar la selección; para un primer ensayo conviene desactivarla.
4. Mueve o escala los contornos con los manipuladores o campos XYZ. Para un tubo de eje Z escala X/Y y deja Z en 1. Para varias secciones, repite la inserción y después acumula los contornos existentes; al cambiar topología se limpia la selección anterior.
5. Ctrl+Z deshace también la inserción; Restablecer malla recupera coordenadas y triangulación de entrada. Cancelar descarta la sesión. Al aceptar se crea la nueva malla independiente.

La selección **Sección geométrica** anterior sigue siendo una operación sin cambios topológicos; insertar una sección real sí crea aristas. No se crean tapas, no se divide la pieza, no se suaviza ni se reconstruye la superficie CAD. El plano completo afecta a todos sus contornos. No se ajusta un círculo perfecto ni se admite un plano oblicuo en esta primera versión. Si el plano pasa demasiado cerca de un vértice, existen bifurcaciones, se supera el límite de 300.000 triángulos o falla la validación nativa, se rechaza la inserción. En ese caso prueba otra coordenada. Validación nativa y manejo gráfico pendientes de ensayo en FreeCAD.

## EN

Open Edit mesh elements, use Vertex or Edge mode and Ring / contour. Click **Insert actual section…**, choose YZ (X), XZ (Y) or XY (Z), and enter the absolute plane coordinate in mm. Each crossed indexed edge receives a shared vertex; affected triangles are subdivided on both sides, keeping the mesh connected. Every closed loop in the plane is selected, including inner loops. Existing exact rings are reused. Clear selection and use planar ring or geometric section to isolate a loop. Active symmetric selection may add reflected elements. Each topology change resets the previous selection; insert several planes, then accumulate their rings. Ctrl+Z and Restore mesh restore topology as well as coordinates. No cutting into separate shells, caps, smoothing, circle fitting or oblique planes. Near-vertex collapse, ambiguous/open contours, native validation failure and budget overflow are rejected. Native FreeCAD GUI testing pending. CAD/FFD unchanged.
