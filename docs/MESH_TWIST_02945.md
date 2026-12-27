# BETA 0.29.45 — Torsión total de mallas

22/12/2026. Se amplía la torsión total (J,P) para mallas cerradas, sin
crear otro botón. Las rutas CAD, incluido el editor de prismas antiguo,
no cambian. El nuevo panel utiliza los mismos ejes globales X/Y/Z,
ángulo entre -720° y +720°, inversión del extremo fijo y restablecimiento.

## Uso
Seleccionar un objeto Mesh y pulsar J,P o el icono existente.
Ajustar eje y ángulo; la vista previa sombreada es provisional y puede
desactivarse. "Calcular y validar malla" comprueba el resultado real.
Aceptar crea una malla independiente y oculta la original; Cancelar
restaura la visibilidad inicial. Giro cero no crea objeto ni subdivide.

## Motor
- Se aplica directamente GlobalTwistField, el mismo campo axial lineal
  utilizado para CAD. La posición axial y distancia radial de cada
  punto se conservan en el campo continuo.
- La referencia está en coordenadas globales, incluida la colocación.
- El refinamiento se hace en los triángulos originales antes del giro,
  con puntos medios compartidos y sin suavizar, desplazar ni eliminar
  caras. Se comparan muestras de los lados e interior con su interpolante.
  Se impide el alias de giros completos mediante un máximo de 15° de
  avance angular por arista refinada durante la torsión lineal.
- Objetivo automático de desviación muestreada: 0.1% de la diagonal,
  con mínimo de 0.005 mm. No es tolerancia de cosido ni un límite
  matemático exacto de Hausdorff. La vista provisional usa cuatro veces
  ese objetivo, con retardo de 140 ms para evitar recalcular cada paso.
- Se conserva la resolución cuando ya es suficiente; se utiliza el
  presupuesto existente de 300.000 triángulos, sin superar el límite
  ni relajar silenciosamente el objetivo final. Un giro muy grande,
  geometría fina/densa o malla defectuosa puede no ser viable.
- Se valida conectividad, caras degeneradas y duplicadas, cierre,
  orientación, volumen positivo, y autointersecciones nativas tanto de
  entrada como de salida. Se permite solo la segunda opinión exacta
  ya existente para alertas nativas de intersección, con aviso explícito.
  No se reparan automáticamente fallos de la pieza original. La
  diferencia de volumen de la superficie triangulada se informa, no se
  fuerza un umbral de volumen arbitrario.
- La base es reutilizable para torsión localizada y extremos protegidos;
  habrá que adaptar el criterio de avance angular para una ley no lineal
  y seccionar realmente los triángulos cruzados por planos protegidos.
  No se han implementado esas dos herramientas todavía.

## Pruebas
58 tests (test_mesh_axial_02945, test_global_twist_02935, test_shortcuts,
test_mesh_ffd_0271, test_mesh_adaptive_0277, test_crease). Todos superados.
La malla densa con giro leve mantuvo el número de triángulos. La malla
abierta y el presupuesto insuficiente se rechazan.

Native FreeCAD/Qt/Coin: tests/native_mesh_twist_02945.py.
| Caso | Entrada | Salida | Giro | Error muestreado mm |
|---|---:|---:|---:|---:|
| Caja 10x8x25 | 12 | 8444 | 180° | 0.013781 |
| Caja | 12 | 30540 | 360° | 0.028054 |
| Caja | 12 | 92396 | 720° | 0.028085 |
| Tubo hueco | 336 | 28896 | 90° | 0.022904 |
| Caja con agujero excéntrico | 184 | 3964 | -45° | 0.036768 |

Todos cerrados, orientados, sin no-manifold ni autointersecciones
detectadas por FreeCAD; sin uso de la segunda opinión en estas pruebas.
Prueba de panel nativo con vista simulada: selección, colocación global,
vista previa, validación, invalidación de caché, cancelación, creación
independiente y giro cero. Pendiente comprobar la interacción y tiempos
en FreeCAD Windows y piezas de usuario.
