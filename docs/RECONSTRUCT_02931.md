# BETA 0.29.31 — Unificar caras CAD: ajuste flexible

## Alcance

Actualización exclusiva del comando ReconstructFaces / Unificar caras CAD (J, W).
El panel mantiene el flujo de 0.29.30, sin modos ni parámetros avanzados nuevos.
Una tolerancia geométrica: 0,1 mm por defecto, de 0,001 a 5 mm. Se muestran
desviación espacial bidireccional muestreada, variación absoluta de volumen,
caras antes/después, estado BOP y detalle bajo un apartado plegable.
La pieza original se conserva y el resultado se guarda como copia independiente.

## Estrategias, en orden de prioridad

1. Unificación nativa de dominio común (OCCT), a precisión de cálculo nativa
   y con márgenes locales si es necesario. Las superficies analíticas
   compatibles siguen siendo prioritarias.
2. Grafo de adyacencia cara-arista y ángulos de normales a lo largo de aristas
   compartidas: regiones conectadas, ventanas de mayor tamaño y alternativas
   progresivamente más pequeñas (hasta 64 celdas por ajuste local). El límite
   no es un límite de la selección ni del sólido.
3. Ajuste B-spline sobre retícula. Si encajan los dominios UV se puede conservar
   el soporte original o usar nudos originales. Para velocidades UV desiguales,
   se reparametrizan los cuatro bordes por longitud de arco física
   normalizada, se interpolan las correspondencias interiores por un mapa
   transfinito y se comprueba que éste no se pliegue. Esta transformación
   modifica el muestreo del parche original, no las geometrías originales.
4. Si la región no puede representarse como retícula completa o irregular
   previamente admitida, se ensaya una carta física local. A partir de
   coordenadas XYZ y normales se construye un sistema de referencia orientado
   con la normal media; se ajusta una B-spline cúbica de producto tensorial
   a las alturas de las muestras CAD, con mínimos cuadrados, ponderación del
   perímetro, y regularización de segundas diferencias. Se recorta el soporte
   usando las curvas de contorno proyectadas en su plano UV. Los agujeros
   se recortan en el mismo soporte mediante operaciones nativas, comprobando
   el número de lazos y el perímetro real. Se exige proyección local adecuada,
   sin orientaciones incompatibles, y se verifica el ajuste, perímetro y
   tangencia antes del cosido.
5. Posible simplificación posterior de polos en B-splines de alta complejidad,
   si aporta mejora y conserva las caras y validaciones.

En etapas relajadas se admite que una B-spline sustituya incluso a una región
de superficies analíticas de distintos tipos. Se indica en la vista previa y
en la propiedad de la copia FFT3DAnalyticSurfacesReplaced (tipos y cantidades
de caras analíticas sustituidas durante los pasos aceptados). No se afirma
que una B-spline con apariencia cilíndrica sea un cilindro CAD nativo.

## Márgenes progresivos

No son controles nuevos en la interfaz. Son etapas internas: si una región
no se resuelve de forma conservadora, se prueban márgenes superiores.

| Fase | Cresta entre caras | Tangencia en perímetro | Correspondencia tangencial de costura | Desviación local de perímetro (T = tolerancia solicitada en mm) | Capacidad de ajuste local |
|---|---:|---:|---:|---|---:|
| 1 | 5° | 1° | 1° | min(0,01; 0,10 T) | 36 |
| 2 | 10° | 3° | 2° | min(0,05; 0,25 T) | 48 |
| 3 | 15° | 5° | 3° | min(0,15; 0,50 T) | 64 |
| 4 | 25° | 10° | 5° | min(0,50; T) | 64 |

Las etapas 3 y 4 permiten sustituir varias caras analíticas no unificables
por dominio común. Las aristas internas, incluidas las que no se usaron
para conectar el grafo, se verifican contra el límite de cresta. La
correspondencia UV usa umbrales adimensionales progresivos, no tolerancias
en milímetros. Las cifras muy pequeñas que permanecen para aritmética,
nudos, comprobación del soporte exacto o reconocimiento de degeneraciones
no se interpretan como tolerancia de fabricación de la pieza.

El cosido se efectúa de verdad con márgenes crecientes hasta el margen
de la etapa; si un cosido cierra pero falla la validación final, se prueba
el siguiente. No se asignan tolerancias artificialmente a aristas o
vértices. Se verifica la tolerancia topológica observada contra el
máximo original o dos veces el margen de la etapa.

## Validaciones que se conservan

- Sólido CAD cerrado de volumen positivo, una envolvente, validez básica,
  característica de Euler conservada.
- Las caras no seleccionadas deben mantener identidad o correspondencia
  geométrica uno a uno y tipo de superficie.
- Desviación muestreada en ambos sentidos, sobre la selección original
  acumulada y sobre el estado inmediatamente anterior, dentro de T.
  No es una distancia de Hausdorff certificada.
- Contraste volumétrico absoluto con referencia max(0,1 mm³, área modificada × T).
  No se exige igualdad de volumen; el límite escala con la zona de trabajo.
- BOP: continúa la política de 0.29.30. Los avisos exclusivamente
  InvalidCurveOnSurface pueden llevarse al documento previa confirmación
  del usuario; los errores críticos o desconocidos no. No garantiza
  operaciones CAD futuras sobre un resultado con aviso.
- Se aceptan resultados parciales. Presupuesto de ajuste cooperativo:
  64 intentos de regiones, unos 180 s entre operaciones (una operación
  nativa puede sobrepasarlos); cuotas por etapas para no consumir todas
  las pruebas en la fase restrictiva. No se promete una única cara en
  cualquier región. El límite de cresta de 25° protege aristas manifiestas
  que no se desean redondear indiscriminadamente.

## Validación reproducible

FreeCAD 1.0.0, OCCT 7.8.1, Linux. Ensayos CAD sintéticos sin referencias a
nombres, ejes globales ni dimensiones de modelos del usuario. La regresión
nativa anterior conserva 13 casos positivos y los rechazos deliberados
(véase logs). Nuevas pruebas:

| Caso | Caras del sólido | Desviación muestreada máx. (mm) | ΔV absoluto (mm³) |
|---|---:|---:|---:|
| Dos B-splines con velocidades UV desiguales, ajuste por arco | 10 → 9 | 0,006708 | 0,020990 |
| Dos planos a 8° | 7 → 6 | 0,040515 | 0,381741 |
| Dos planos a 14°, escala diferente | 7 → 6 | 0,045907 | 0,143040 |
| Dos triángulos no coplanares, carta física | 7 → 6 | 0,015297 | 0,029334 |
| Plano y cilindro, transición compatible | 7 → 6 | 0,004703 | 0,000213 |
| Corona no plana, ocho caras triangulares, agujero conservado, ruta automática | 20 → 13 | 0,052263 | ≈ 0 |

Tolerancia de las pruebas nuevas: 0,5 mm. Todas las geometrías de la tabla
son sólidos con BOP correcto, comprobado por el núcleo nativo. La prueba
de corona también comprueba directamente un único parche de dos lazos
y su cosido. El test de grafo con 100 caras verifica ventanas conectadas
de 48 (no equivale a reconstruir una geometría de 100 caras).
El ensayo Qt/Coin sin escritorio FreeCAD comprueba el panel y sus controles,
previsualización, confirmación BOP, cancelación, el rango de 5 mm y el aviso
y propiedad de pérdida analítica, con documento/vista simulados.
No se ha probado FreeCAD 26.3 en Windows en este entorno.

Ensayos históricos seleccionados de retícula, regiones irregulares y
simplificación: 25 casos, incluido un éxito inesperado del test
test_cylinder_nurbs_3x3 preexistente bajo expectedFailure. Se aporta log
del mismo ensayo en el ZIP 0.29.30 para comparar.

## Límites aún vigentes

No se reconstruyen de una vez cualquier superficie con pliegues, túneles,
solapes de proyección o topología de recorte arbitraria. La ruta de carta
física es local; no es un motor de parametrización global. En conjuntos
grandes no se garantiza que el número de caras sea mínimo. Aumentar la
tolerancia puede borrar detalles de la zona seleccionada: comprobar vista
previa, dimensiones y el aviso si se pierde carácter analítico. La validez
y el BOP no certifican la precisión no muestreada ni todas las operaciones
futuras. Esta beta no cambia las tolerancias de los otros motores ni el
reconocimiento STL a BRep.
