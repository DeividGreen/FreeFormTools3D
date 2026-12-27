# BETA 0.29.60 — Política BOP compartida para sólidos CAD

## Motivación

Un sólido cerrado y válido producido por FFD podía llevar avisos de coherencia
curva/superficie y ser utilizable en FreeCAD, pero algunas herramientas de
FreeForm Tools 3D lo rechazaban antes de intentar una operación. La 0.29.59
corrigió el redondeo; esta versión extiende el criterio existente al resto de
las rutas de edición nativas auditadas.

## Criterio

* Se exige un sólido de una sola envolvente cerrada, válido según el núcleo
  CAD, de volumen finito positivo.
* Los avisos BOP conocidos InvalidCurveOnSurface, TooSmallEdge y GeomAbs_C0
  pueden ser informativos si la comprobación básica es satisfactoria y no
  aparecen diagnósticos críticos o desconocidos. No se suprimen ni se altera
  el sólido únicamente para hacer desaparecer un aviso.
* Se comprueba también el resultado de la operación. Las autointersecciones
  detectadas, errores topológicos y diagnósticos no clasificados no se
  convierten en avisos aceptables.
* Las restricciones específicas de cada operación (uniones, contornos,
  topología, etc.) se mantienen. No se introducen nuevos umbrales de precisión,
  volumen, perímetro ni tolerancias dimensionales.
* Los resultados CAD guardados registran avisos en FFT3DGeometryWarnings
  (propiedad de solo lectura); algunos motores ya registraban otros avisos
  propios y estos se conservan. Se distingue el aviso de origen del fallo
  de la operación. No se cambia la geometría fuente.

## Auditoría

| Familia CAD | Cambio |
|---|---|
| Redondeo, Bend, FFD orgánica, torsión orgánica, edición UV orgánica | Conservan la política ya existente; se revisa el guardado de avisos. |
| Edición de caras, extrusión/inset/rebaje, agujeros, tubos | Criterio común en rutas nativas y guardado donde procede. |
| Fusión de vértices, planitud UV, suavizado UV/cilíndrico, subdivisión | Criterio común en validación de sólidos y persistencia de avisos. |
| FFD directa, preparación y rutas generales | Criterio común en rutas auxiliares. |
| Torsiones axial, localizada y de región, rutas anteriores | Criterio común en comprobaciones de sólidos y resultados. |
| Unificación, simplificación, reconstrucción CAD automática | Criterio común; se mantienen sus controles de reconstrucción. |
| Preparación CAD | Se conserva comprobación BOP íntegra del origen para detectar C0 a reparar; un aviso admisible sin C0 no obliga a modificar el sólido. |
| Diagnóstico | Distingue avisos admisibles de fallos críticos. |

Las superficies abiertas, adaptadores externos no orgánicos y la conversión
de malla a BRep mantienen sus políticas propias. El diagnóstico BOP bruto
sigue disponible en los lugares donde el informe sirve para reparar o
diagnosticar. No se alteran los motores de malla ni los controles de
autointersección de las deformaciones de mallas.

## Verificación

Prueba nativa FreeCAD con tubo genérico de bridas deformado por FFD:
20 caras, avisos reales InvalidCurveOnSurface. Redondeo de 0,5 mm:
24 caras; extrusión anular de 0,5 mm: 28 caras; subdivisión: 21 caras.
Otra extrusión del mismo sólido produce SelfIntersect y se rechaza.
Se verifica la persistencia de los avisos, limpieza de avisos obsoletos
al sustituir por resultado limpio, y que el BRep original no se altera.
Pruebas nativas de regresión: FFD con protección y transición alta,
redondeo, máximos de radio, torsión por regiones y recomputación.

Suite Python: 1740 pruebas, 458 omitidas, 6 fallos y 3 errores de importación
preexistentes; no se observan fallos nuevos respecto a la base de referencia.
La prueba práctica en FreeCAD del usuario sigue pendiente. La auditoría de
código no equivale a verificar cada combinación posible de geometría,
herramienta y parámetros.
