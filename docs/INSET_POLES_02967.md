# Inset adaptativo en superficies con polos — BETA 0.29.67

## Causa y corrección

Una arista degenerada en el espacio 3D puede representar un lado completo del dominio UV. La versión anterior la ignoraba por su longitud espacial y, adicionalmente, rechazaba rectángulos UV con esquinas geométricamente coincidentes.

Ahora se lee su pcurva original antes de decidir si aporta información al contorno. El cierre UV continúa verificándose con los criterios existentes; no se inventan aristas para cerrar contornos incompletos. En dominios rectangulares, se admite un lado colapsado en un polo y se distingue de un lado que vuelve a su origen sin estar colapsado. Los dominios periódicos completos y costuras ambiguas conservan el rechazo anterior. La comprobación de singularidad es topológica, no una exigencia de precisión del resultado.

La interfaz existente activa Margen adaptativo (mm) en estas caras y mantiene deshabilitados los otros dos modos si requieren un parche sin polos. No se convierte el soporte a malla. Se conserva el cálculo de distancia aproximada, la reconstrucción, el cosido y la política BOP de 0.29.66. No se modifican los motores de deformación, subdivisión, extrusión ni recuperación CAD.

## Pruebas

FreeCAD nativo Linux:
- Tres elipsoides de radios (2,4,4), (20,13,9) y (8,15,12) mm, subdivididos 2×2; dos caras por elipsoide, seis Inset válidos (4→5 caras).
- Sector cónico con vértice y sector esférico con polo, ambos con margen 0,75 mm y sólido cerrado válido.
- Segundo Inset de 0,5 mm sobre el nuevo recorte y extrusiones independientes +0,3 y −0,3 mm sobre la cara interior del primer Inset: válidos.
- Guardas de costura periódica completa (cilindro y toroide).
- Panel Qt de Inset de elipsoide subdividido: selección original, activación automática del margen adaptativo, previsualización, validación y cancelación limpias.
- 38 pruebas unitarias, paneles Inset previos y pruebas nativas del margen adaptativo anterior, incluidas las extrusiones posteriores.
- El código fuente del sólido original no varía en las pruebas de Inset.

Persisten avisos BOP clasificados (GeomAbs_C0 e InvalidCurveOnSurface) en los casos polares. Se conserva la validación básica de sólido cerrado y la política de avisos ya establecida. No se garantiza el comportamiento en cualquier singularidad, costura completa, margen que consume la cara ni autointersección real. Pendiente validación práctica en FreeCAD Windows.
