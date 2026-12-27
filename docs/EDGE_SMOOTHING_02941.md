# BETA 0.29.41 — Guía ligera y combinación de radios
Base .29.40 ZIP SHA256 bd23c05af657cc8cbc8cf88b9db2ab5042fc75a3a0b2ed971576e3255d33dca1.

## Interacción
La vista en directo dibuja dos guías tangentes y secciones circulares locales
(de color violeta) calculadas a partir de las caras vecinas. Mantiene el
original visible, no llama a makeFillet, BOP ni teselación durante el
arrastre. Las muestras y direcciones se cachean por selección. Es una
aproximación local: no recorta la guía cuando rebasa una cara, no predice
encuentros de varios redondeos y puede omitir secciones difíciles.
Calcular vista CAD y validar conserva la visualización sombreada estricta.
La casilla permite desactivar la guía. Se eliminan del panel los controles
de reducción automática manual y sus extensiones; las funciones internas
anteriores permanecen para compatibilidad y regresión.

## Radios extremos
Busca un extremo práctico pequeño (hasta 0,01 mm, o un valor inferior si
el usuario lo pidió o la escala lo precisa), comprueba candidatos limitados
y maximiza el extremo opuesto sin bisección minuciosa del mínimo.
No es garantía de mínimo o máximo absoluto. Par validado conjuntamente.
 
## Combinar radios por cara
Tras buscar máximos independientes de varias caras, se habilita el botón
Combinar radios por cara cuando todas tienen radio comprobado y solo se
seleccionaron caras. Se asigna a una arista compartida el menor de los
máximos de sus caras. Se intenta aplicar simultáneamente todo el mapa en
un objeto Part::Fillet de un documento nuevo oculto, temporal, no guardable;
se copia el resultado y se cierra el documento en cada ensayo restaurando
el documento activo. No se toca el sólido original ni se usa su historial.
Si falla, se prueba una fracción común menor, luego se busca recuperar
margen por cara y por arista respetando los máximos ya encontrados.
Límite 48 ensayos / 25 s entre llamadas nativas, cancelable. Si hay una
combinación validada, se conserva aunque se detenga la búsqueda. Si no,
no se omiten caras silenciosamente. Se informa de radios solicitados en
la combinación validada por cara y por arista; OK guarda ese resultado
independiente, no vuelve a efectuar el radio común. Si se edita un campo,
se invalida la combinación. Se guarda mapa FFT3DEdgeRadii en el resultado.
No certifica una solución global óptima ni evita que OCCT extienda
redondeos a lo largo de cadenas tangentes.

## Diagnóstico
Mensajes breves nombran la selección de origen; si fallan varias aristas,
se hacen hasta cuatro pruebas aisladas (3 s comprobados entre llamadas)
para distinguir un fallo aislado a un radio concreto de un fallo conjunto.
No se atribuye el fallo a una arista no comprobada. Si la entrada falla BOP
se indica su condición. El detalle técnico permanece en el registro.

## Ensayos
Linux FreeCAD 1.0 / OCCT 7.8.1 con Qt/Coin y vista simulada.
- 16 pruebas previas OCP de regresión superadas.
- Radios variables ambos sentidos 0,01 / 10,21875 mm, BOP limpio.
- Bloque 30 x 20 x 10, Face1/Face5: máximos 4,98438 / 9,96875 mm.
  Combinación de 7 aristas en 18 intentos: 4,98438; 3,98750; 4,98438;
  4,98438; 9,96875; 5,98125; 5,98125 mm. Sólido válido, BOP limpio.
- Pieza trapezoidal_02.FCStd: lectura del Body.Shape.brp guardado sin
  recomputar historial (la versión del documento es más reciente).
  10 caras, 24 aristas, 1 sólido. Caras 1,2,5,6 con máximos encontrados
  0,23828 / 0,24414 / 0,24023 / 0,23828 mm (último limitado).
  Combinación de las cuatro: 10 aristas, radios solicitados 0,19062–0,24414 mm
  en 5 intentos, sólido válido y BOP limpio. Otra ejecución concurrente
  obtuvo un máximo limitado menor en Face6 por presupuesto temporal.
- Guía no invoca fillet, ambos tiradores, cancelación, resultado cacheado,
  restauración documental, invalidación al editar y limpieza de capas.
- Pendiente fluidez y presentación de la guía en FreeCAD Windows 26.3.
