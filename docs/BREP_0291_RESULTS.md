# Resultados nativos y regresiones · 0.29.1

Pruebas locales del 15 de diciembre de 2026 en Windows con FreeCAD 26.3.0, revisión 20261203, OCCT 8.0.2, Python 3.13.18 y NumPy 2.5.3. Las pruebas nativas importaron el código de la carpeta de desarrollo. Se usaron formas sintéticas en memoria.

## Reconstrucciones

Los 28 casos nativos produjeron el resultado esperado. La tabla incluye 27 entradas, incluidas las dos superficies curvas rechazadas. En el caso adicional, dos cubos cerrados que se atravesaban formaban una malla de 24 triángulos. La validación nativa detectó autointersecciones y se rechazó toda la geometría.

| Caso | Vértices | Triángulos | Regiones | Estado | Caras | Pendientes | Área % | Análisis s | Total s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Cubo | 8 | 12 | 6 | Sólido | 6 | 0 | 100.0 | 0.014 | 0.093 |
| Prisma triangular | 6 | 8 | 5 | Sólido | 5 | 0 | 100.0 | 0.001 | 0.039 |
| Caja oblicua | 8 | 12 | 6 | Sólido | 6 | 0 | 100.0 | 0.001 | 0.050 |
| Prisma cóncavo en L | 12 | 20 | 8 | Sólido | 8 | 0 | 100.0 | 0.001 | 0.068 |
| Dos agujeros | 24 | 52 | 14 | Sólido | 14 | 0 | 100.0 | 0.001 | 0.145 |
| Canal superior | 16 | 28 | 10 | Sólido | 10 | 0 | 100.0 | 0.001 | 0.109 |
| Cilindro A | 52 | 100 | 2 | Parcial | 2 | 52 | 33.17091 | 0.001 | 0.084 |
| Cilindro B | 126 | 248 | 2 | Parcial | 2 | 126 | 33.3057 | 0.001 | 0.194 |
| Cilindro C | 504 | 1004 | 2 | Parcial | 2 | 504 | 33.33161 | 0.003 | 0.779 |
| Tubo A | 104 | 208 | 2 | Parcial | 2 | 104 | 16.56528 | 0.001 | 0.192 |
| Tubo B | 252 | 504 | 2 | Parcial | 2 | 252 | 16.6494 | 0.002 | 0.665 |
| Tubo C | 1008 | 2016 | 2 | Parcial | 2 | 1008 | 16.66559 | 0.006 | 2.079 |
| Taladro A | 60 | 120 | 6 | Parcial | 6 | 52 | 82.10369 | 0.001 | 0.151 |
| Taladro B | 134 | 268 | 6 | Parcial | 6 | 126 | 82.06882 | 0.002 | 0.420 |
| Taladro C | 512 | 1024 | 6 | Parcial | 6 | 504 | 82.0621 | 0.005 | 0.818 |
| Oblicua irregular | 412 | 820 | 6 | Sólido | 6 | 0 | 100.0 | 0.003 | 0.089 |
| Dos agujeros, malla irregular | 1710 | 3424 | 14 | Sólido | 14 | 0 | 100.0 | 0.009 | 0.263 |
| Tubo irregular | 6907 | 13814 | 2 | Parcial | 2 | 6462 | 16.56528 | 0.040 | 0.490 |
| Plano abierto | 4 | 2 | 1 | Parcial | 1 | 0 | 100.0 | 0.001 | 0.010 |
| Superficie curva | 6561 | 12800 | 0 | Rechazo | 0 | 12800 | 0.0 | 0.056 | 0.057 |
| Curvatura leve | 2401 | 4608 | 0 | Rechazo | 0 | 4608 | 0.0 | 0.020 | 0.020 |
| Ruido | 386 | 768 | 6 | Sólido | 6 | 0 | 100.0 | 0.003 | 0.101 |
| Fuera de tolerancia | 386 | 768 | 5 | Parcial | 5 | 128 | 83.33289 | 0.004 | 0.091 |
| Cubo 16 | 1538 | 3072 | 6 | Sólido | 6 | 0 | 100.0 | 0.011 | 0.108 |
| Cubo 64 | 24578 | 49152 | 6 | Sólido | 6 | 0 | 100.0 | 0.175 | 0.446 |
| Cubo 128 | 98306 | 196608 | 6 | Sólido | 6 | 0 | 100.0 | 0.982 | 1.914 |
| Cubo 158 | 149786 | 299568 | 6 | Sólido | 6 | 0 | 100.0 | 1.616 | 3.137 |

Los tiempos son observaciones de una ejecución con el motor ya cargado. Incluyen análisis, comprobación nativa de malla, contornos, ensamblaje y medición. Excluyen el arranque, la creación de mallas de prueba y la visualización. Una medición de cero en las columnas geométricas solo se refiere a las muestras evaluadas.

- Los casos A, B y C usan pares de deflexiones lineal en mm y angular en radianes de (0.1, 0.5), (0.02, 0.2) y (0.002, 0.05). Se comprobaron los agujeros de las tapas y que todos los triángulos pendientes pertenecieran a las paredes.
- El canal deja dos regiones superiores coplanares separadas. Los casos irregulares incluyen cinco pasadas de subdivisión parcial conforme y una permutación de las caras.
- En la caja con ruido se añadió una perturbación uniforme de hasta ±0.001 mm por coordenada. El caso fuera de tolerancia eleva un vértice 0.04 mm. Se fijó un límite angular de 4° en este último para aislar el fallo dimensional. El resto usa 1° y todos usan 0.01 mm.
- La superficie suave es una lámina parabólica. La versión de curvatura leve presenta solo 0.004 mm de variación total de altura. La tendencia espacial coherente evita aceptar toda la lámina como plano.
- Cubo 16, 64, 128 y 158 indican el número de celdas por lado de cada cara. No se asignó una cara CAD por triángulo.

## Medición sobre las regiones recuperadas

M→B representa malla a BRep y B→M el sentido inverso. Máximos y RMS en mm, volúmenes en mm³. El cambio es relativo al volumen de la malla, con signo. Se usa punto decimal y notación científica. Los resultados parciales no tienen volumen BRep informado.

| Caso | Máx. M→B | RMS M→B | Máx. B→M | RMS B→M | V malla | V BRep | Cambio % |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cubo | 0 | 0 | 0 | 0 | 1000 | 1000 | -3.33067e-14 |
| Prisma triangular | 3.55271e-15 | 1.17563e-15 | 3.55271e-15 | 1.10238e-15 | 240 | 240 | -1.11022e-14 |
| Caja oblicua | 7.32269e-07 | 2.84037e-07 | 7.29193e-07 | 2.28376e-07 | 818.999921196 | 818.999921196 | 2.22045e-14 |
| Prisma cóncavo en L | 0 | 0 | 0 | 0 | 540 | 540 | 0 |
| Dos agujeros | 0 | 0 | 0 | 0 | 860 | 860 | -1.11022e-14 |
| Canal superior | 0 | 0 | 0 | 0 | 900 | 900 | 0 |
| Cilindro A | 1.77636e-15 | 1.67023e-16 | 1.38778e-17 | 7.50425e-19 | 777.775895172 | — | — |
| Cilindro B | 5.32907e-15 | 4.23718e-16 | 0 | 0 | 784.096789732 | — | — |
| Cilindro C | 1.77636e-15 | 1.38521e-16 | 0 | 0 | 785.316787536 | — | — |
| Tubo A | 8.88178e-15 | 6.69883e-16 | 5.55112e-17 | 2.13624e-18 | 497.776573184 | — | — |
| Tubo B | 3.55271e-15 | 2.34182e-16 | 0 | 0 | 501.821944846 | — | — |
| Tubo C | 7.99361e-14 | 5.02419e-15 | 0 | 0 | 502.602743439 | — | — |
| Taladro A | 3.55271e-15 | 2.27439e-16 | 0 | 0 | 875.555851716 | — | — |
| Taladro B | 8.88178e-15 | 4.9242e-16 | 0 | 0 | 874.544514481 | — | — |
| Taladro C | 3.19744e-14 | 1.29143e-15 | 0 | 0 | 874.349313919 | — | — |
| Oblicua irregular | 7.68563e-07 | 1.57704e-07 | 7.49414e-07 | 2.30987e-07 | 818.999921196 | 818.999921196 | 2.22045e-14 |
| Dos agujeros, malla irregular | 0 | 0 | 0 | 0 | 860 | 860 | -1.11022e-14 |
| Tubo irregular | 8.88178e-15 | 6.63455e-16 | 0 | 0 | 497.776573184 | — | — |
| Plano abierto | 0 | 0 | 0 | 0 | — | — | — |
| Ruido | 0.00135752 | 0.000416804 | 0.00183743 | 0.000623643 | 1000.01308808 | 1000.01308914 | 1.05682e-07 |
| Fuera de tolerancia | 0 | 0 | 0 | 0 | 1000.0625 | — | — |
| Cubo 16 | 0 | 0 | 0 | 0 | 1000 | 1000 | -3.33067e-14 |
| Cubo 64 | 0 | 0 | 0 | 0 | 1000 | 1000 | -3.33067e-14 |
| Cubo 128 | 0 | 0 | 0 | 0 | 1000 | 1000 | -3.33067e-14 |
| Cubo 158 | 0 | 0 | 0 | 0 | 1000 | 1000 | -2.22045e-14 |

El [método de muestreo](BREP_0291.md) evalúa zonas recuperadas y sus límites. Los resultados no certifican una cota continua. Se verificaron cierre, orientación positiva, incidencia, Euler, volumen, validez, tolerancia topológica y BOP de los sólidos.

## Regresiones y panel

- 1.482 identificadores de prueba únicos, 1.029 superados y [453 omitidos por falta de OCP](BREP_0291_OCP.md). Cero fallos y cero errores. Entre los superados están los 239 casos de mallas de la versión anterior y los 22 nuevos casos de núcleo e integración. En las pruebas de reconstrucción CAD anteriores se ejecutaron 21 y quedaron 52 pendientes de OCP.
- La salida bruta de unittest muestra 1.473 y 445 omisiones. Cuenta la clase de 13 métodos `HollowOCC` como una única omisión de preparación fuera del recuento de ejecuciones y encuentra cuatro métodos omitidos dos veces por importación. El recuento único expande la clase y elimina duplicados.
- La referencia 0.28.13 presentó cinco fallos y un error de descubrimiento. Se actualizaron tres recuentos antiguos de comandos, la versión activa, la comparación de ruta resuelta en Windows y la importación condicional del adaptador opcional de tubos. El conjunto ejecutable ahora incluye los controles de tubos sin OCP.
- El ensayo del panel usó Qt 6.11.3 sin pantalla, nodos Coin y documentos reales de FreeCAD. Se simuló el alojamiento de la ventana principal, selección y control de diálogos. Se verificaron español, inglés, análisis, color, cancelación, cambio de tolerancia, invalidación por cambios en la malla, colocación, creación de sólidos y superficies, conservación del original e índices pendientes. No se inspeccionó visualmente el visor real.

## Reproducir en PowerShell

Desde la raíz de la carpeta descomprimida, en una sesión normal de Windows con la versión indicada instalada, ejecuta los comandos siguientes. Los scripts usan los módulos locales, sin instalar el complemento.

```powershell
$python = 'C:\Program Files\FreeCAD 26.3\bin\python.exe'
& $python -I -B -X utf8 tests\regressions_0291.py --list-skips
& $python -I -B -X utf8 tests\native_brep_0291.py --dense
& $python -I -B -X utf8 tests\native_brep_panel_0291.py
```

La primera orden aísla los módulos de la aplicación para las pruebas unitarias. Las dos siguientes cargan FreeCAD real. El ensayo del panel requiere la extensión Qt de plataforma `offscreen` incluida en esta instalación. La opción `--dense` añade los tres mayores cubos. No se han usado archivos de usuario como geometrías de prueba.
