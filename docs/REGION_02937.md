# BETA 0.29.37 — Secciones axiales y torsión con extremos protegidos (J, U)

## Objetivo
Se amplía el modo original, que exigía un prisma recto poligonal central y
una única sección simple por corte. La ruta original sigue siendo prioritaria.
La nueva alternativa opera exclusivamente sobre BRep CAD, no sobre triángulos.

## Método
1. Intersecciones nativas del sólido con tres regiones axiales; se comprueba
   volumen y correspondencia de las tapas de corte, incluso secciones con
   agujeros y varias componentes desconectadas.
2. Se eliminan las tapas artificiales de unión. El extremo fijo conserva sus
   soportes CAD originales; el móvil se rota rígidamente. En la ruta general,
   el eje global pasa por el centro transversal de la caja envolvente.
3. Solo las caras exteriores centrales se reconstruyen con el campo de
   rotación axial suave C2 ya usado por la torsión localizada. Se conservan
   los contornos de recorte, con partición de costuras periódicas si se requiere.
4. Unión con márgenes físicos locales existentes, sin incrementar globalmente
   la tolerancia de cosido. Se requiere un único sólido válido y cerrado,
   volumen positivo, Euler de contorno conservado, desviación de volumen
   menor del 0,2 % y comprobación BOP estricta. Se verifica la correspondencia
   de cada cara protegida, su tipo de soporte y cobertura en ambos sentidos.
   El cosido puede ajustar las fronteras comunes dentro de sus márgenes:
   la reconstrucción central es aproximada, no una identidad matemática.
5. Con 0° no se ajustan superficies en la nueva ruta; se exige además
   cobertura bidireccional de la envolvente.
6. La previsualización validada se reutiliza al aceptar si no han cambiado
   la base ni los parámetros. No se guardan cachés en el documento.

## Interfaz
Se mantiene el panel J, U: X/Y/Z globales, cortes interiores ordenados
en porcentaje, giro ±180° e inversión del extremo móvil. No se añaden
controles. Los perfiles centrales pueden variar a lo largo del eje.

## Límites
Las intersecciones deben generar regiones válidas y tapas coincidentes.
El ajuste de superficies muy recortadas, costuras, tangencias, detalles
pequeños y grandes ángulos puede ser costoso o fallar. No se aceptan
resultados con autointersecciones, ni se borra el original. No se modifica
la jaula FFD, torsión total, torsión localizada ni el motor compartido.
La incidencia de agujeros de Goma pequeña en arco queda pendiente de una
mejora independiente; esta versión no presupone que esté resuelta.

## Pruebas
Entorno Linux con FreeCAD 1.0 / OCCT 7.8.1. No equivale a certificar la
interfaz de Windows del usuario. La prueba reproducible está en
`tests/native_region_02937.py`. Base: ZIP 0.29.36, SHA256
`017d09c5187bdbc13cb174b29f5cf109dc159e321de071ad3e2c2f600fce0e3f`.

Resultados de las pruebas nativas con J,U (cortes 25/75 %):
- Prisma 30° por ruta anterior: 6→14 caras.
- Marco con dos componentes centrales, X 30°: 10→24 caras.
- Prisma perforado axialmente, X 25°: 7→20 caras.
- Cono truncado, Z 30°: 3→8 caras.
- Tubo hueco, Z 30°, extremo invertido: 4→14 caras.
- Marco, X 0°: 10→24 caras, volumen sin variación apreciable.
Todos: sólido válido, BOP sin errores, Euler conservado y desviación de
volumen inferior al 0,003 %. Prueba adicional de reutilización del resultado
validado al recomputar: correcta. Suite anterior test_region: 12 pruebas OK.

Junta carburador (PartShape6.brp, 45 caras): se ensayó X y Z a 25°,
cortes 30/70 %. No se consiguió un resultado validado antes del límite
de 150 segundos de las ejecuciones de prueba; queda pendiente.
El límite temporal corresponde al banco de pruebas, no al panel.
