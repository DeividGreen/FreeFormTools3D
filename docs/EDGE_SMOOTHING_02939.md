# BETA 0.29.39 — Suavizado de aristas CAD (J, Q)

Base exacta 0.29.38: SHA256
`da98893924ed18d1a9b9ac3e01e990c6df0da3d362df24d2676fa9230a9420b1`.

## Panel
Nuevo nombre, mismo ID y atajo. Radio constante o variable, radio inicial/final
solo cuando corresponde, intercambio de extremos, búsqueda de máximo y un
ajuste opcional de radios menores. El umbral angular anterior (5° por defecto)
omite uniones casi lisas; se conserva en Opciones avanzadas con la búsqueda
extendida y la autorización previa para aumentar el radio menor.
Cada campo tiene ayuda breve propia; se elimina el tooltip general heredado.

## Tiradores
Flecha azul en el modo constante, común a todas las aristas incluidas en la
selección (situada sobre una arista representativa). Dos flechas en modo
variable, azul/naranja, próximas a los extremos del parámetro de la arista.
El desplazamiento en la dirección del tirador incrementa/disminuye el radio
en milímetros, con sincronización numérica. Son indicadores, no curvas de
redondeo: no se ejecuta el costoso fillet en cada movimiento. Se calcula
la vista CAD cuando se solicita y se reutiliza el resultado. Si la cámara
mira a lo largo del tirador, girarla ligeramente o usar los campos. El motor
nativo puede prolongar el fillet por contornos tangentes y su orientación
se comprueba en la vista CAD; se mantiene Intercambiar radios.

## Mayor radio comprobado
La búsqueda es voluntaria: prepara y valida la fuente una vez, prueba la
selección completa mediante el mismo makeFillet y los mismos controles
estrictos de validez y BOP. Si falla el radio inicial, intenta menores;
si funciona, amplía y refina el intervalo entre éxito y fallo. En variable
mantiene aproximadamente la proporción de los dos radios (redondeo de
entrada a 5 decimales). Límite 24 pruebas/15 s entre llamadas nativas,
resolución de búsqueda 0,5 % o 0,00002 mm; ningún límite interrumpe una
llamada OCCT ya en curso. El usuario puede detener entre llamadas.
El máximo mostrado es **el mayor candidato realmente validado**, no
un máximo matemático ni una garantía de monotonía. Puede haber soluciones
mayores (o menores) no probadas; no restringe el campo de radio.
El botón Usar máximo comprobado carga los radios y la geometría ya validada,
con el original intacto. Los cambios de selección, modo o umbral no reutilizan
resultados incompatibles; en modo variable también depende de la proporción.

## Pruebas
FreeCAD 1.0 / OCCT 7.8.1 en Linux, Qt/Coin reales con proyección simulada.
- Bloque 20 x 10 x 10 mm: una arista 9,96875 mm; dos 9,96875 mm;
  cara completa 4,98438 mm; búsqueda empezando en 40 mm 9,96094 mm.
- Radio variable en una arista: 10,03125 / 5,01562 mm.
- Arista circular en cilindro: 5 mm.
Todos fueron construidos y validados por el motor CAD; no implican garantía
para otras piezas. Cancelación conserva solo el candidato validado.
Tiradores en ambos modos, campos, búsqueda, caché y limpieza probados.
16 pruebas de regresión de test_crease OK.
Falta comprobar interacción del ratón y cortes reales de usuario en Windows.

Sin cambios en otros motores ni en la política BOP/recuperación del redondeo.

## Pendiente, acordado con el usuario
Edición orgánica CAD mediante secciones múltiples y revisión de usabilidad
del editor de mallas: no forman parte de esta beta.
