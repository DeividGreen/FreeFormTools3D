# BETA 0.29.64 — Auditoría de presentación

Base: 0.29.63, validada por el usuario para la extrusión CAD.

## Alcance
- Transformación de vértices, aristas y caras (MovePanel, SolidPanel, GeneralPanel, CurvedPanel); planitud, continuidad, restricciones y snap.
- Jaula FFD CAD/malla, protección de elementos, edición directa y suavizado de malla, inspección/reparación.
- Flexión CAD/malla, torsiones totales/localizadas/con extremos protegidos, planos libres y controles axiales comunes.
- Inset plano/curvo, extrusión plana/curva, tapa, taladro, tubos, subdivisiones, unificación, suavizado de aristas.
- Dibujo de trayectorias y curvas, tangencias, selección por arrastre, longitud, perfiles y barridos.
- Reconstrucción BRep normal y avanzada.

El módulo de presentación contextual se invoca antes de abrir los paneles y diálogos de parámetros. Conserva las ayudas breves existentes, evita herencia desde contenedores y asocia ayudas a etiquetas de formulario, controles y opciones relevantes. Conserva las advertencias dinámicas, los resultados y referencias útiles. Las leyendas estáticas redundantes se ocultan sin cambiar los índices de inserción usados por las subclases.

No se modifican motores geométricos, tolerancias, valores predeterminados, conexiones de señales, identificadores persistentes ni la clasificación de validación. La denominación experimental se retira de los controles visibles; ello no convierte una función en una garantía de éxito geométrico. Las notas históricas se conservan.

## Verificación
- Sintaxis Python y catálogo JSON.
- Pruebas Qt nativas sin ventana, con verificación de ayuda contextual en ES/EN, valores, señales, selección de opciones y estados.
- GeneralPanel real sobre cilindro hueco: ayuda en todos los campos numéricos de transformación, sin alterar los valores.
- Atajos, traducciones y despacho UV: 20 pruebas unitarias correctas.
- Inset: tres geometrías en Qt (caja, anillo, cara curva), cálculo y validación.
- Bend: despacho del comando, tiradores, ángulo/radio, inversión, previsualización, cache, cancelar y guardar.
- Edición/FFD: reconstrucción y guardado nativos en prueba existente.
- La revisión visual final en FreeCAD Windows queda pendiente de prueba práctica. No se afirma una inspección visual manual de cada variante de panel.
