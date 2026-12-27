# 0.29.80 — Edición CAD encadenada

Base: 0.29.79 de desarrollo, conservando el empaquetado público/desarrollo.
Objetivo: ampliar la edición directa de vértices, aristas y caras de sólidos
orgánicos recortados cuando una operación previa haya dejado un soporte
B-spline difícil de recortar o coser.

## Diseño

El editor emplea la geometría actual del sólido, no la jaula original ni sus
controles. Si se agotan los intentos normales de ajuste y cosido, se ofrece
una segunda ruta al mismo campo de transformación y la misma geometría:
recuperación rectangular UV (solo si el contorno realmente es rectangular),
conversión NURBS no redundante, parches locales con cobertura verificada y
cosido alternativo con comprobación de cobertura. Son las operaciones que ya
utiliza el motor Bend; no hay un segundo algoritmo de ajuste ni reglas
específicas para una pieza. No cambian los límites dimensionales, la validez
BRep, la clasificación de avisos BOP, la topología global, la comprobación
de vértices ni la comprobación independiente de restricciones. Los errores
de entrada no activan esta recuperación. El motor de jaula, flexión, torsión,
relajación UV y los motores de malla quedan intactos.

Si tampoco se obtiene un sólido admisible se informa del fallo; se conserva
el original. Una recuperación puede añadir caras o tardar más que el ajuste
normal. No se garantiza recuperar todo fallo de OCC ni preservar un recorte
que no admita un ajuste coherente. No se han ampliado las tolerancias ni
eliminado las comprobaciones necesarias para la compatibilidad CAD.

## Pruebas ejecutadas

FreeCAD 1.0 / OCCT en Linux, geometría nativa, sin mallas del usuario.
Script: tests/native_edit_recovery_02980.py.

- Ruta ordinaria con caja NURBS: 6→6 caras, recuperación no invocada.
- Fallo de recorte inyectado: recuperación rectangular 6→6 caras; error
  muestreado 0.00004534 mm.
- Fallo inyectado también en soporte rectangular: multiparche 6→10 caras;
  error muestreado 0.00000858 mm.
- Fallo inyectado en ambos cosidos ordinarios: cosido alternativo 6→6 caras.
- Restricción explícita de vértice, con fallo de recorte inyectado:
  recuperación y verificación independiente; desviación del vértice fijo 0.
- Tubo hueco de corte oblicuo, jaula FFD 3×2×2 y ediciones sucesivas de
  arista, vértice y cara mediante el selector de modelo del editor:
  10→10 caras en las tres operaciones, desviaciones muestreadas inferiores
  a 0.002 mm; todas por la ruta normal.
- Flexión de prisma y posterior edición de arista mediante el selector
  normal del editor: 6→6 caras, modelo conformante.
- Comprobadas invariancia de fuente, solidez, cierre, volumen positivo,
  Euler y clasificación BOP en cada resultado de edición, además de
  verificación de vértices en OrganicModel.build.
- Pruebas de regresión nativas de Bend (rectangular, multiparche, cosido)
  y torsión: las cuatro pasan. Paneles de desarrollo .79 ES/EN, incluyendo
  instalación simulada de OpenSCAD: pasan. Suite test_constraints: cuatro
  pruebas pasan, cuatro omitidas por dependencias del banco de pruebas.

La inyección de fallos comprueba que la ruta de recuperación se ejecuta y
se valida de verdad; no demuestra que resuelva todas las causas naturales
de BRep_API. El sombrero y FreeCAD 26.3 de Windows quedan por comprobar.
