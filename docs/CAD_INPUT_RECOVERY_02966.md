# BETA 0.29.66 — Recuperación geométrica de entrada CAD

La BETA 0.29.65 recuperaba determinadas costuras periódicas en la jaula. Esta versión reutiliza esa preparación en otras entradas CAD, sin cambiar las leyes de deformación, sus controles, la política BOP común ni los motores de malla.

- Primero se utiliza la entrada original. Si es válida según la política habitual, no se subdivide.
- Ante el diagnóstico compatible con una anomalía de costura y un BRep básico válido, se prueban particiones exactas del soporte periódico. Se comprueba el candidato de forma independiente, incluida la envolvente cerrada y las comprobaciones geométricas y topológicas existentes. No se convierte a malla ni se exime una autointersección real.
- Las ediciones se realizan sobre una copia preparada; el original se conserva. Los avisos de preparación se mantienen cuando el flujo dispone de metadatos de diagnóstico.
- Las selecciones de caras, aristas y vértices se trasladan mediante correspondencia geométrica, no mediante números de índices. Las costuras nuevas no se interpretan como aristas seleccionadas originales. Si una operación requiere una sola cara y la original queda dividida, se ofrece preparar el CAD y seleccionar una región; no se elige un fragmento arbitrariamente.
- La subdivisión UV conserva el dominio original y las divisiones solicitadas; su resultado se valida independientemente.

## Integración
Flexión total y protegida (paralela e independiente); torsión total, localizada suave y secciones axiales; edición CAD general y orgánica; subdivisión UV; preparación explícita; paneles de Inset, extrusión, tapa/receso, suavizado de aristas y unificación/reconstrucción seleccionada. La jaula conserva su recuperación ya validada. Las rutas alternativas previas se mantienen para diagnósticos ajenos a la recuperación.

## Verificación
FreeCAD nativo Linux: elipsoide original de radios 2, 4 y 4 mm; seis variantes de flexión/torsión, edición de vértice, subdivisión 2×1 y 2×2, correspondencia de cara plana en elipsoide truncado (Face2 → Face3) con Inset válido y selección intacta en caja sana. La prueba comprueba la conservación del BRep original. Los controles Qt de Inset se prueban fuera de la aplicación con geometría nativa.

## Límites
No es una reparación universal de BRep. Una auténtica autointersección o una geometría que el motor no pueda construir siguen siendo problemas posibles; una cara plana representada como BSpline puede no entrar por la ruta de extrusión analítica. La integración de todos los paneles no equivale a validación práctica de todas sus combinaciones. Pendiente comprobar en FreeCAD 26.3 de Windows.

57 pruebas unitarias superadas. Prueba Qt con Inset sobre el elipsoide truncado: selección remapeada correctamente y vista CAD validada; los polos sin longitud no se dibujan como aristas.
