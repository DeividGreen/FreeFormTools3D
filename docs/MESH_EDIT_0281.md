# Direct mesh vertex editing / Edición directa de vértices de malla — 0.28.1

Experimental local beta. Use a copy of the previous workbench folder when installing. Restart FreeCAD. The public release and FFD 0.27.9 code are unchanged.

## ES

1. Importa un STL cerrado o selecciona una malla generada con FFD. Selecciona **Editar vértices de malla** (icono de malla con nodos amarillos) en la barra o menú FreeForm Tools 3D.
2. Clic en una faceta visible: se selecciona su vértice más próximo en pantalla. Ctrl+clic añade/quita; el marco rectangular selecciona también vértices ocultos. Ctrl+marco añade a la selección. Todos/Ninguno también están disponibles.
3. Usa flechas XYZ, aros de rotación o tiradores de escala. Los incrementos numéricos usan mm, grados o factores según el modo; la escala 1 es neutra. Giro y escala respecto al centro de los vértices seleccionados.
4. Activa Edición proporcional para afectar a los vecinos. El radio es distancia espacial en mm desde el vértice seleccionado más próximo, en la geometría al inicio de cada transformación. Amarillo: selección; naranja: vecinos afectados. Curva suave o lineal. La distancia espacial puede incluir otra pared cercana; aún no hay distancia geodésica.
5. Deshacer último cambio restaura una transformación dentro de la sesión (hasta 12 estados). Restablecer malla recupera el estado inicial. Validar comprueba cierre, orientación, volumen y controles nativos, con contraste exacto automático de las alertas de intersección. Aceptar crea una malla independiente, en coordenadas globales, y oculta el original. Cancelar restaura la visibilidad original.

Limitaciones: solo mallas cerradas válidas, hasta 300.000 triángulos; no modifica conectividad ni remalla automáticamente. Los vértices fuera del radio se conservan en el cálculo (la representación nativa puede redondear coordenadas). La auditoría exacta comprueba las alertas del detector nativo, no todas las parejas. El radio se aplica a todos los vértices seleccionados. Pincel, selección de aristas/facetas, anillos, geodésica y remallado quedan pendientes. Una malla densa puede ralentizar el refresco. La integración GUI debe probarse en FreeCAD real.

## EN

Import or select one closed mesh, including an FFD result. Choose **Edit mesh vertices** in the toolbar/menu. Click a visible facet to select its closest screen-space vertex; Ctrl+click toggles selection. Rectangle selects through the mesh; Ctrl+rectangle adds. Select move/rotate/scale and drag the XYZ handles or enter numeric increments (mm/degrees/factors). Rotation and scaling use the selected centroid. Proportional editing affects vertices within a world-space radius from the closest selected vertex using smooth/linear falloff; yellow denotes selected, orange affected. Undo last change retains up to 12 states. Validate then accept creates an independent mesh, hides the original; Cancel preserves the original. No topology changes, no automatic remeshing or open mesh support, 300k triangle cap. Brush, edge/face and ring selection and geodesic distance are future work. Native GUI integration remains to be verified.
