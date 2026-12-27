# Inset adaptativo — BETA 0.29.62

## Uso
- J, I sobre una cara curva: elegir **Margen adaptativo (mm)** y ajustar el margen.
- Previsualización del contorno amarillo; calcular CAD y validar antes de aceptar.
- Los dos modos UV anteriores se mantienen, con su partición de nueve
  regiones y su comportamiento previo. No se modifica la herramienta planar.
- En recortes compatibles no rectangulares solo se ofrece el nuevo modo.
- No hay parámetros de densidad, ajuste o precisión para el usuario.

## Motor
Se muestrea el mapa UV y sus contornos reales (pcurvas). Un grafo de
vecindad con cuerdas 3D ponderadas aproxima la distancia de camino mínimo
desde todo el borde sobre la superficie; se extraen niveles por triángulos
del dominio paramétrico. No es el método del calor ni una solución
geodésica exacta. SciPy acelera opcionalmente la misma propagación; si no
está disponible se utiliza una cola de prioridad Python. No hay nueva
dependencia obligatoria ni conversión del objeto a una malla.

El nivel se simplifica y ajusta en UV mediante splines cúbicas acotadas,
con separación en esquinas cuando procede; si el ajuste no resulta
adecuado se intenta un contorno por tramos. Las curvas se construyen
sobre el soporte CAD original. Se recorta una región central y un marco
cuando la topología lo admite. Pueden existir varias regiones en casos
más complejos, sin garantía de reconstrucción para cualquier dominio.

El intervalo mostrado es un muestreo de las curvas reconstruidas en el
campo de distancia aproximado, no una cota certificada del error.
Se conserva el soporte original y se comprueba cierre, sólido y política
BOP compartida. Los avisos clasificados no bloquean por sí mismos. No se
rechaza un resultado solo por desviación del margen ideal. Ante diferencias
de integración numérica en área/volumen se verifica la cobertura del soporte,
en lugar de imponer igualdad matemática.

## Operaciones posteriores
La extrusión convencional de cara curva admite ahora también recortes
compatibles no rectangulares, mediante una normal de un punto interior.
Los controles de solapamiento, cavidades y BOP se conservan; solo en esta
nueva ruta se admiten pequeñas diferencias de integración de volumen tras
la operación booleana. El relieve suave sigue necesitando el parche UV
rectangular. El Inset sucesivo puede usar el nuevo recorte como cara base.

## Pruebas
Pruebas nativas sintéticas (FreeCAD/Open CASCADE):
- Cilindro sectorial, 1 mm: 5→6 caras, distancia independiente obtenida
  desarrollando la superficie 1,00–1,087 mm (modo anterior 1,00–1,00 mm).
- Cono sectorial, 1 mm: 5→6 caras, distancia independiente 0,998–1,091 mm
  (modo anterior 0,754–1,241 mm).
- Superficie B-spline alabeada de anchura variable, 2,3 mm: 6→7 caras,
  intervalo estimado en el campo 2,263–2,318 mm.
- Segundo Inset de 0,5 mm sobre el nuevo recorte: 7→8 caras.
- Extrusión convencional positiva y negativa de 0,5 mm sobre el nuevo
  recorte, ambas cerradas, válidas y con el sentido de volumen esperado.
- Se ha comprobado que la forma fuente no cambia; avisos nativos
  InvalidCurveOnSurface clasificados por la política existente.
- Prueba Qt/Coin con host simulado de los tres modos curvos, modos planos,
  cálculo y cancelación.
- Pruebas matemáticas de plano/cilindro, agujero paramétrico, margen sin
  región interior y equivalencia de propagación opcional y Python.

## Pendiente
La pieza Gorra extraña del usuario no se ha ensayado directamente.
Costuras periódicas completas, polos, recortes estrechos, regiones
múltiples o agujeros curvos complejos pueden requerir subdivisión o
revisión adicional. En un desarrollo cilíndrico regular el método UV
anterior ya puede ser más exacto. No se garantiza el margen exacto ni
la compatibilidad de cada nuevo recorte con todos los motores UV antiguos.
No se modifica Bend, FFD, mallas ni la política general de BOP.
