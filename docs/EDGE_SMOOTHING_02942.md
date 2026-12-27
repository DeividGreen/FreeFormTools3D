# BETA 0.29.42 — Optimización de aristas y previsualización parcial
Base .29.41 ZIP SHA256 1554d9ad3db632027af3f837b8085c4389803ceba49a8d73604d989cad8d98b5.

## Referencia upstream e implementación
Se consultó el código público de FreeCAD (LGPL-2.1-or-later), rama main:
- https://github.com/FreeCAD/FreeCAD/blob/main/src/Mod/PartDesign/Gui/TaskFilletParameters.cpp
  blob e70e190abaf12590b4ed7787d6f9669280e4cd48: al cambiar el radio, recomputa el feature.
- https://github.com/FreeCAD/FreeCAD/blob/main/src/Mod/PartDesign/App/FeatureDressUp.cpp
  blob b510e1828329d80e22651492845e6932a7f4dd5b: updatePreviewShape construye la superposición con las caras generadas.
- https://github.com/FreeCAD/FreeCAD/blob/main/src/Mod/PartDesign/Gui/ViewProviderDressUp.cpp
  blob 74ff982bae9ce9f0993759af189e6747819f5a9f: setErrorState establece color/opacidad de error.
- https://github.com/FreeCAD/FreeCAD/blob/main/src/Mod/PartDesign/App/FeatureFillet.cpp
  blob a0e3c291c3ecb31be9bc2abbcd0468d62fa5e5e5: operación CAD mediante makeElementFillet.

No se copia código C++ ni iconos de FreeCAD. Se desarrolla una implementación
Python propia, inspirada en esa arquitectura, utilizando API pública de Part.
No depende del historial de un Body, de clases privadas ni de la versión de
Part Design. Se mantiene la guía inmediata .41 y se ejecuta una prueba CAD
temporizada sin BOP, sobre copia. Se buscan las superficies generadas mediante
comparación geométrica muestreada con los soportes originales (heurística,
no historial OCC). Se dibujan únicamente esos parches con transparencia y
contornos. Si el cálculo básico falla, la guía se colorea en rojo y se intenta
recortar localmente a las caras vecinas. Si no puede dibujarse recortada se
mantiene la guía aproximada. No se convierte una estimación en rechazo CAD.
El original sigue visible. Si una llamada tarda >0,35 s o hay >16 aristas,
se difiere durante arrastre a soltar; ninguna llamada nativa ya iniciada
se puede interrumpir. El resultado final sigue siendo CAD + validación BOP.

## Optimizar por arista
Seleccionar un sólido entero (sin subelementos), una cara o varias
caras/aristas. Se detectan aristas compatibles y se omiten las uniones casi
lisas según umbral existente. Buscar máximos por arista prueba cada arista
sobre el sólido original y conserva el mayor radio validado encontrado.
192 ensayos / 55 s globales; 20 ensayos como máximo por arista y reparto
del presupuesto, comprobado entre llamadas. Continuar búsqueda por arista
conserva resultados de las aristas ya comprobadas y retoma pendientes.
Si no se obtuvo un radio para alguna, no se permite presentar silenciosamente
la selección incompleta como válida. Puede repetirse con una selección menor.
Optimizar redondeos por arista combina límites individuales en un mapa único;
prueba conjuntamente, reduce globalmente y recupera margen local sin bajar
radios ya validados. 64 intentos / 35 s entre llamadas. Si hay un resultado
válido cuando se interrumpe, se mantiene. OK guarda el mapa de radios
solicitados y el resultado validado, no vuelve a calcular un radio común.
No garantiza máximo global ni independencia entre cadenas tangentes OCCT.

## Ensayos
Linux FreeCAD 1.0 / OCCT 7.8.1 con Qt/Coin y vista simulada.
- 16 regresiones OCP previas superadas; búsqueda común/variable/por caras y
  combinación anterior probadas, incluidos tiradores y limpieza de capas.
- Bloque 30 x 20 x 10: 12 aristas, máximos individuales 9,96875 o 19,9375 mm;
  mapa conjunto en 28 ensayos: 4,98438 o 9,96875 mm, un sólido válido y BOP limpio.
- Pieza trapezoidal_02.FCStd, geometría Pocket.Shape.brp (sin redondeos
  posteriores): 5 caras, 9 aristas; máximos individuales 0,42773–7,65625 mm;
  combinación de las 9 aristas, radios solicitados 0,04321–4,06738 mm,
  26 intentos y BOP limpio.
- Body.Shape.brp (con redondeos previos): 14 aristas candidatas y 10 omitidas;
  en prueba de 40 s se obtuvieron 10 máximos y 4 quedaron pendientes.
- Guía inicial sin llamada nativa, prueba diferida válida y fallida,
  original visible, desactivación, cache y panel de optimización completo.
Falta comprobar representación real de transparencia, fluidez y rendimiento
en Windows/FreeCAD 26.3. No se modifican los otros motores ni el original.
- Caso de las capturas: Pocket Edge4, 2,90 mm genera una superficie cilíndrica;
  7,80 mm falla en la prueba CAD nativa. Se obtienen cuatro líneas de guía
  recortada para ese radio fallido.
- Reanudación verificada con presupuesto de un ensayo: conserva el radio
  de Edge1 y obtiene Edge2 sin repetir Edge1. En Body.Shape.brp se reanudó
  la búsqueda de las cuatro pendientes conservando los diez radios previos;
  se obtuvieron los catorce máximos comprobados.
  Combinación de las catorce aristas en 19 intentos: radios solicitados
  0,19218–0,24414 mm, un sólido válido y BOP limpio (se omiten las diez
  uniones previamente lisas conforme al umbral).
