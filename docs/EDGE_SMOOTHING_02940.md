# BETA 0.29.40 — Vista en directo y máximos por cara

Base 0.29.39 SHA256:
`d925a0639be489af666581be04c83b6332038e22e2aead4886c9f9945a33d59a`.

## Vista CAD en directo
Activada por defecto, también al cambiar los valores numéricos. Se genera
un redondeo real en una copia temporal mediante makeFillet y se comprueba
validez básica. Se representa con una triangulación visual sombreada de la
forma CAD; si no cabe en el presupuesto visual, se representa la vista
alámbrica. Nunca se guarda una malla ni se modifica el sólido original.
Se oculta temporalmente el original al mostrar la forma sombreada, se
restaura en fallo, desactivación, cancelación y antes de aceptar. La
confirmación sigue usando el cálculo estricto con BOP y recuperación
explícita de radios, nunca la vista provisional.

El temporizador agrupa cambios (150–1000 ms, según coste observado).
Si una llamada supera aproximadamente 0,65 s durante el arrastre, se
mantiene la vista anterior indicando que se actualizará al soltar.
No se puede interrumpir una llamada nativa ya en ejecución. Disponible
la casilla Vista previa en directo para piezas costosas.

## Radio variable
Se sustituye la búsqueda proporcional por una búsqueda conjunta de extremos:
se busca un radio pequeño válido en un extremo, se mantiene fijo el menor
encontrado y se explora el mayor compatible en el otro. Puede elegirse
qué extremo tendrá el mínimo. No se fuerza el radio a cero y no se cambia
el valor de los campos al terminar salvo pulsar Usar radios comprobados.
Todo par mostrado ha pasado las mismas comprobaciones estrictas de CAD.
Es una búsqueda de candidatos, no una optimización global ni garantía de
monotonía. 36 pruebas / 18 s entre llamadas nativas.

## Varias caras
Buscar radio máximo conserva el radio común: pasa la unión de aristas
compatibles de la selección al kernel. No calcula un valor distinto por cara.
Buscar máximos por cara comprueba cada cara sobre el sólido original,
independientemente, y muestra FaceN y su máximo validado, o que no se
encontró/está pendiente. Los máximos independientes NO se aplican juntos
automáticamente: una arista puede pertenecer a dos caras, y los redondeos
pueden interferir. Conserva el máximo común como operación conjunta.
Presupuesto global 96 pruebas / aprox. 35 s entre llamadas nativas,
hasta 24 por cara; admite detener y muestra las caras no procesadas.

## Pruebas
FreeCAD 1.0 / OCCT 7.8.1 Linux, Qt/Coin reales con proyección simulada.
- Bloque 20 x 10 x 10: radio variable inicial mínimo 0,00001 mm / final
  máximo comprobado 10,21875 mm, también invertido. Reconstrucción y BOP OK.
- Bloque 30 x 20 x 10: Face1 4,98438 mm y Face5 9,96875 mm,
  cada cara validada sobre la fuente.
- Búsqueda reducida a una prueba: las caras restantes se marcan pendientes.
- Vista temporal, cambio válido/inválido, recuperación de visibilidad
  (doble de ViewObject), desactivación, tiradores, aplicación del par
  encontrado y del máximo común, informe por cara y limpieza del panel.
- Pruebas previas de radio constante, variable, cara y arista circular.
Falta comprobar aspecto y rendimiento del arrastre en una vista real de
Windows, no se ha relajado el motor ni la validación BOP.
