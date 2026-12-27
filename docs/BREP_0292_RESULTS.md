# BETA 0.29.2 · Resultados de reconstrucción

Pruebas del 15 de diciembre de 2026 en Windows con FreeCAD 26.3.0, revisión 20261203, OCCT 8.0.2, Python 3.13.18 y NumPy 2.5.3. Los scripts verifican que el módulo de análisis se carga desde la carpeta de desarrollo. Las referencias CAD se generaron en memoria con el núcleo nativo y se teselaron mediante MeshPart. El motor recibió las coordenadas y la conectividad de la malla, sin consultar la forma CAD original.

## Resultados de los 31 casos de la etapa cilíndrica

Se obtuvieron 22 sólidos, siete resultados parciales y dos rechazos previstos. Se cumplieron las expectativas de los 31 casos. Los tiempos se midieron en una ejecución local, con el proceso ya cargado y sin el visor. El total incluye el análisis, las verificaciones nativas de malla, la construcción de límites y caras, el cosido cuando corresponde y la medición final. Las cifras usan punto decimal y notación científica.

| Caso | Triángulos | Regiones | Estado | Caras | Pendientes | Área % | Análisis s | Total s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Cilindro | 332 | 3 | Sólido | 3 | 0 | 100 | 0.0234 | 1.4146 |
| Cilindro girado | 332 | 3 | Sólido | 3 | 0 | 100 | 0.004 | 1.3513 |
| Tubo | 672 | 4 | Sólido | 4 | 0 | 100 | 0.0046 | 2.1706 |
| Pared de 0,1 mm | 672 | 4 | Sólido | 4 | 0 | 100 | 0.0062 | 2.0789 |
| Tubo escalonado | 1008 | 6 | Sólido | 6 | 0 | 100 | 0.0067 | 3.1545 |
| Pasante | 352 | 7 | Sólido | 7 | 0 | 100 | 0.0037 | 1.4933 |
| Ciego | 348 | 8 | Sólido | 8 | 0 | 100 | 0.0042 | 1.4233 |
| Tres taladros | 1028 | 10 | Sólido | 10 | 0 | 100 | 0.0099 | 3.1369 |
| Dos ejes | 692 | 8 | Sólido | 8 | 0 | 100 | 0.0079 | 2.9126 |
| Sector 120° | 116 | 5 | Sólido | 5 | 0 | 100 | 0.0038 | 0.8394 |
| Sector girado | 116 | 5 | Sólido | 5 | 0 | 100 | 0.0042 | 0.8459 |
| Sector con corte oblicuo | 102 | 5 | Sólido | 5 | 0 | 100 | 0.0076 | 0.8806 |
| Sector anular 240° | 452 | 6 | Sólido | 6 | 0 | 100 | 0.0046 | 2.0278 |
| Escotadura | 216 | 8 | Sólido | 8 | 0 | 100 | 0.0055 | 1.1978 |
| Corte oblicuo | 342 | 3 | Sólido | 3 | 0 | 100 | 0.0049 | 1.438 |
| Prisma octogonal | 28 | 10 | Sólido | 10 | 0 | 100 | 0.0012 | 0.0975 |
| Malla gruesa estricta | 100 | 2 | Parcial | 2 | 52 | 33.1709 | 0.0017 | 0.1046 |
| Radio compensado | 100 | 3 | Sólido | 3 | 0 | 100 | 0.0041 | 0.7754 |
| Malla gruesa a 0,04 mm | 100 | 3 | Sólido | 3 | 0 | 100 | 0.0042 | 0.7528 |
| Solo planos | 672 | 2 | Parcial | 2 | 336 | 16.657 | 0.0031 | 0.8173 |
| Pared abierta | 168 | 1 | Parcial | 1 | 0 | 100 | 0.0029 | 0.4754 |
| Cono | 932 | 2 | Parcial | 2 | 768 | 31.1837 | 0.006 | 0.407 |
| Conicidad leve | 932 | 2 | Parcial | 2 | 768 | 33.3036 | 0.0066 | 0.4606 |
| Esfera | 5018 | 0 | Rechazo | 0 | 5018 | 0 | 0.0143 | 0.0148 |
| Toro | 19152 | 0 | Rechazo | 0 | 19152 | 0 | 0.0674 | 0.0678 |
| Pared deformada | 332 | 2 | Parcial | 2 | 168 | 33.9811 | 0.0018 | 0.4483 |
| Cilindro y cono | 800 | 3 | Parcial | 3 | 468 | 83.6423 | 0.005 | 1.1935 |
| Ruido pequeño | 332 | 3 | Sólido | 3 | 0 | 100 | 0.0068 | 1.338 |
| Ruido mayor | 332 | 3 | Sólido | 3 | 0 | 100 | 0.0046 | 1.2824 |
| Irregular | 9866 | 3 | Sólido | 3 | 0 | 100 | 0.0428 | 1.5916 |
| Denso | 80384 | 3 | Sólido | 3 | 0 | 100 | 0.3838 | 4.623 |

La pared abierta conserva todos sus triángulos reconocidos, pero no se añadieron tapas. El cilindro con extremo cónico recuperó las dos caras planas y el tramo cilíndrico. La interfaz abierta entre pared y cono conservó un borde circular. La zona cónica siguió pendiente. El prisma octogonal mantuvo sus ocho caras laterales y ambas tapas planas.

## Desviaciones en milímetros

La columna de vértices compara los vértices con el radio elegido. La de facetas incluye el interior de las cuerdas del soporte cilíndrico antes de recortarlo. En el caso estricto son las medidas del candidato rechazado. M→B y B→M corresponden a muestras dirigidas sobre las **zonas finalmente recuperadas**. Los valores máximos y RMS se agregan sobre esas zonas. El [método de muestreo](BREP_0292.md) no certifica el error máximo continuo.

| Caso | Límite | Vértices máx. | Facetas máx. | Máx. M→B | RMS M→B | Máx. B→M | RMS B→M |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cilindro | 0.01 | 2.07938e-7 | 0.00349657 | 0.00349657 | 0.00145395 | 0.00349654 | 0.00229315 |
| Cilindro girado | 0.01 | 4.81004e-7 | 0.0034968 | 0.0034968 | 0.00144679 | 0.00349649 | 0.0022565 |
| Tubo | 0.01 | 2.05022e-7 | 0.00349656 | 0.00349656 | 0.00141243 | 0.00349653 | 0.00174289 |
| Pared de 0,1 mm | 0.01 | 2.88846e-7 | 0.00349656 | 0.00349656 | 0.00175524 | 0.00349653 | 0.00200717 |
| Tubo escalonado | 0.01 | 2.03853e-7 | 0.00349656 | 0.00349656 | 0.0013374 | 0.00349653 | 0.00162386 |
| Pasante | 0.01 | 4.1477e-7 | 0.00209822 | 0.00209822 | 0.0010271 | 0.00209797 | 0.000909855 |
| Ciego | 0.01 | 4.1477e-7 | 0.00209822 | 0.00209822 | 0.000941945 | 0.00209797 | 0.00111885 |
| Tres taladros | 0.01 | 8.93119e-7 | 0.00209822 | 0.00209822 | 0.000796316 | 0.00209797 | 0.000787497 |
| Dos ejes | 0.01 | 8.17973e-7 | 0.00209822 | 0.00209822 | 0.000824136 | 0.00209797 | 0.00072796 |
| Sector 120° | 0.01 | 2.03624e-7 | 0.00349657 | 0.00349657 | 0.00174948 | 0.00349657 | 0.00196137 |
| Sector girado | 0.01 | 4.45075e-7 | 0.00349678 | 0.00349678 | 0.00174948 | 0.00349672 | 0.00195535 |
| Sector con corte oblicuo | 0.01 | 2.77887e-7 | 0.00330516 | 0.00330516 | 0.00136214 | 0.00330503 | 0.00168879 |
| Sector anular 240° | 0.01 | 2.06404e-7 | 0.00349656 | 0.00349656 | 0.00144941 | 0.00349656 | 0.00168678 |
| Escotadura | 0.01 | 4.29851e-7 | 0.00272235 | 0.00272235 | 0.0013679 | 0.00272205 | 0.00113682 |
| Corte oblicuo | 0.01 | 2.43036e-7 | 0.00349655 | 0.00349655 | 0.00114705 | 0.00349652 | 0.00194394 |
| Prisma octogonal | 0.01 | — | — | 3.35503e-15 | 8.3791e-16 | 3.31256e-15 | 6.31012e-16 |
| Malla gruesa estricta | 0.01 | 1.51131e-7 | 0.0364557 | 1.77636e-15 | 1.67023e-16 | 1.38778e-17 | 7.50425e-19 |
| Radio compensado | 0.025 | 0.0114558 | 0.025 | 0.025 | 0.0130038 | 0.0249999 | 0.0148396 |
| Malla gruesa a 0,04 mm | 0.04 | 1.51131e-7 | 0.0364557 | 0.0364557 | 0.0190163 | 0.0364556 | 0.0230922 |
| Solo planos | 0.01 | — | — | 7.10543e-15 | 3.72755e-16 | 2.77556e-17 | 8.53837e-19 |
| Pared abierta | 0.01 | 2.07938e-7 | 0.00349657 | 0.00349657 | 0.0023544 | 0.00349654 | 0.00253124 |
| Cono | 0.01 | — | — | 2.30926e-14 | 1.50139e-15 | 2.77556e-17 | 8.77221e-19 |
| Conicidad leve | 0.1 | — | — | 7.10543e-15 | 2.62972e-16 | 2.77556e-17 | 8.76359e-19 |
| Esfera | 0.01 | — | — | — | — | — | — |
| Toro | 0.01 | — | — | — | — | — | — |
| Pared deformada | 0.25 | — | — | 1.06581e-14 | 7.86346e-16 | 4.41602e-16 | 4.04833e-17 |
| Cilindro y cono | 0.01 | 2.07938e-7 | 0.00349657 | 0.00349657 | 0.00144585 | 0.00349654 | 0.00204392 |
| Ruido pequeño | 0.01 | 0.00014684 | 0.00359449 | 0.0035835 | 0.00145796 | 0.00359134 | 0.00223422 |
| Ruido mayor | 0.01 | 0.00146796 | 0.00448058 | 0.00436676 | 0.00155517 | 0.00448051 | 0.00232117 |
| Irregular | 0.01 | 0.00349658 | 0.00349658 | 0.00349654 | 0.00138962 | 0.00349655 | 0.00224307 |
| Denso | 0.01 | 0.000248832 | 0.000248832 | 0.000248819 | 0.000105054 | 0.000248769 | 0.000138263 |

## Geometría y volumen

Los radios proceden de las caras cilíndricas del BRep final. Los errores de eje indicados se midieron en casos con referencia explícita, emparejando cilindros por radio. Se calculó el ángulo sin signo entre ejes y la distancia del punto del eje reconstruido a la recta original. Los volúmenes se expresan en mm³. El cambio porcentual usa el volumen de malla. La malla facetada y el CAD ideal suelen tener volúmenes diferentes. Un guion indica que el valor no aplica o que no se midió en esa prueba.

| Caso | Radios mm | Error eje ° | Posición eje mm | V malla | V BRep | V CAD ref. | Cambio % |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cilindro | 5.000000027 | 7.98049e-8 | 4.62839e-11 | 784.6659912 | 785.398172 | 785.3981634 | 0.0933111 |
| Cilindro girado | 4.999999994 | 6.3569e-8 | 2.73001e-8 | 784.6659849 | 785.398164 | 785.3981634 | 0.0933109 |
| Tubo | 3.000000003 / 5.000000027 | 3.99024e-8 | 2.31421e-11 | 502.1862369 | 502.6548326 | 502.6548246 | 0.0933111 |
| Pared de 0,1 mm | 4.900000042 / 5.000000027 | 4.66747e-8 | 7.99705e-11 | 31.07277937 | 31.101763 | 31.10176727 | 0.0932766 |
| Tubo escalonado | 1.99999999 / 3.999999981 / 5.000000027 | 2.33233e-8 | 2.22886e-11 | 847.4392692 | 848.2300244 | 848.2300165 | 0.0933111 |
| Pasante | 2.999999973 | 2.56294e-13 | 4.03063e-8 | 6917.520252 | 6917.256666 | 6917.256661 | -0.0038104 |
| Ciego | 2.999999973 | 4.26578e-13 | 4.03063e-8 | 7030.512151 | 7030.354 | 7030.353997 | -0.0022495 |
| Tres taladros | 0.9999999414 / 1.999999997 / 2.999999973 | 9.91709e-13 | 4.73998e-8 | 6776.28038 | 6775.884999 | 6775.884992 | -0.00583478 |
| Dos ejes | 1.500000007 / 2.999999973 | 1.39176e-8 | 6.65029e-8 | 6705.660436 | 6705.19916 | 6705.199157 | -0.00687891 |
| Sector 120° | 5.000000072 | 3.82035e-8 | 5.25271e-8 | 261.555328 | 261.7993881 | 261.7993878 | 0.0933111 |
| Sector girado | 5.000000034 | 2.41587e-7 | 5.92843e-8 | 261.5553299 | 261.7993898 | 261.7993878 | 0.093311 |
| Sector con corte oblicuo | 5.000000021 | 0.00000105478 | 1.07906e-7 | 200.8315861 | 200.9658594 | 200.9658588 | 0.0668586 |
| Sector anular 240° | 3.000000008 / 5.000000019 | 1.92419e-8 | 1.25354e-8 | 334.7908247 | 335.1032214 | 335.1032164 | 0.093311 |
| Escotadura | 4.000000018 | 3.70441e-8 | 8.71894e-8 | 6869.773705 | 6869.513917 | 6869.513913 | -0.00378161 |
| Corte oblicuo | 5.000000016 | 1.66687e-7 | 1.41536e-8 | 784.8205009 | 785.3981679 | 785.3981634 | 0.073605 |
| Prisma octogonal | — | — | — | 707.106781 | 707.106781 | 707.1067812 | 2.22045e-14 |
| Malla gruesa estricta | — | — | — | 777.7758952 | — | — | — |
| Radio compensado | 4.988544254 | — | — | 777.7758952 | 781.8033575 | — | 0.517818 |
| Malla gruesa a 0,04 mm | 4.999999956 | — | — | 777.7758952 | 785.3981495 | — | 0.980006 |
| Solo planos | — | — | — | 502.1862369 | — | — | — |
| Pared abierta | 5.000000027 | — | — | — | — | — | — |
| Cono | — | — | — | 637.321036 | — | — | — |
| Conicidad leve | — | — | — | 782.0236622 | — | — | — |
| Esfera | — | — | — | 522.0740227 | — | — | — |
| Toro | — | — | — | 1773.974174 | — | — | — |
| Pared deformada | — | — | — | 839.6216677 | — | — | — |
| Cilindro y cono | 5.000000027 | — | — | 866.1827319 | — | — | — |
| Ruido pequeño | 5.000004838 | — | — | 784.669869 | 785.4023412 | — | 0.0933478 |
| Ruido mayor | 5.000048299 | — | — | 784.7047761 | 785.4399123 | — | 0.0936832 |
| Irregular | 5.000000025 | — | — | 784.6659912 | 785.3981714 | 785.3981634 | 0.0933111 |
| Denso | 5 | — | — | 785.3460836 | 785.3981633 | 785.3981634 | 0.00663144 |

### Casos de control

- La pared de 0,1 mm recuperó radios de 5,000000027 y 4,900000042 mm. La diferencia es 0,099999986 mm. En el tubo escalonado se recuperaron radios 2, 4 y 5 mm. Se verificaron tres agujeros en el conjunto de caras planas de este último.
- El bloque multitaladro tiene dos pasos y un taladro ciego. El bloque de dos ejes tiene un paso vertical y otro horizontal separados. Las pruebas comprobaron agujeros, dirección radial interior o exterior, aristas circulares o elípticas, generatrices, cierre y reutilización de la costura.
- El cilindro grueso tiene 26 divisiones circunferenciales y 100 triángulos en total. Con 0,01 mm quedaron pendientes sus 52 triángulos laterales. Solo la prueba de 0,025 mm permitió compensar el radio. El caso de 0,04 mm conservó el ajuste original.
- La conicidad leve varía de radio 5 a 4,99 mm en 10 mm de altura. Se rechazó el ajuste cilíndrico incluso con 0,1 mm autorizados. En la pared deformada se alteró simultáneamente la forma de la sección y su posición. Se recuperaron los planos y se dejó pendiente la pared.
- El ruido fue uniforme por coordenada, con semiamplitudes de 0,0001 y 0,001 mm. Para el segundo caso se usaron 8° de tolerancia angular de planos para admitir los triángulos estrechos de las tapas. En los demás se usó 1°. La tolerancia geométrica predeterminada es 0,01 mm.
- La prueba irregular subdividió localmente una cuarta parte de los triángulos en cuatro pasadas con semilla fija y permutó las caras. En la densa se partió de una teselación más fina y se hicieron tres pasadas de subdivisión conforme. Las subdivisiones introducen puntos sobre las cuerdas, de modo que el residuo en vértices también puede reflejar la flecha.
- Toda forma aceptada superó la validación BRep y BOP. Para los sólidos se verificaron orientación, conectividad, una única envolvente cerrada, Euler y volumen. El límite de cosido se mantuvo separado del margen de aproximación.

## Regresiones

- **1.045 pruebas únicas superadas**, cero errores y cero fallos. Se incluyeron los 16 nuevos casos matemáticos y de integración de cilindros.
- Se omitieron 453 identificadores únicos por ausencia de OCP. Se contrastaron uno por uno con la [lista de la 0.29.1](BREP_0291_OCP.md) y coinciden. El resumen bruto de unittest marca 1.489 ejecuciones y 445 omisiones porque cuenta una clase de 13 métodos como una sola omisión de preparación y descubre cuatro pruebas omitidas dos veces.
- Los 28 casos de [regresión planar](BREP_0291_RESULTS.md) produjeron el resultado esperado. Se desactivó el reconocimiento de cilindros para reproducir los casos de la etapa anterior. El cubo de 299.568 triángulos volvió a dar seis caras en 2,877 s.
- El ensayo del panel usó Qt sin pantalla, nodos Coin y documentos reales de FreeCAD con un alojamiento de ventana simulado. Se comprobaron español e inglés, color, cancelación, cambio de tolerancia, invalidación de resultados, colocación, visibilidad original y propiedades persistentes del sólido, de las tapas parciales y del cilindro compensado. La prueba interactiva de la 0.29.2 queda pendiente.

## Reproducción en PowerShell

Desde la carpeta del workbench extraído, sin instalar dependencias globales, ejecuta las órdenes siguientes. El ensayo cilíndrico emite una línea JSON por caso y el tiempo incluye el análisis. No utilices la opción de Python que elimina las aserciones.

```powershell
$python = 'C:\Program Files\FreeCAD 26.3\bin\python.exe'
& $python -I -B -X utf8 tests\regressions_0291.py --list-skips
& $python -I -B -X utf8 tests\native_brep_0291.py --dense
& $python -I -B -X utf8 tests\native_brep_0292.py
& $python -I -B -X utf8 tests\native_brep_panel_0291.py
```

## Validación manual sugerida

1. Conserva la carpeta validada fuera de `Mod`. Con FreeCAD cerrado instala la carpeta completa del ZIP en el perfil 26.3. Comprueba que `FreeFormTools3D/InitGui.py` no esté anidado dos veces.
2. Prueba un cilindro de radio 5 mm y altura 10 mm, con mallas fina y gruesa. Compara 0,01 mm, 0,025 mm con compensación y 0,04 mm sin compensación. La respuesta exacta dependerá de la teselación. Inspecciona el radio final, los dos tipos de error y la costura.
3. Comprueba un tubo fino, otro escalonado y una pieza con varios taladros. Mide diámetros y espesores, especialmente con compensación. Comprueba que los fondos ciegos se conservan y que los agujeros pasantes siguen abiertos.
4. Prueba un sector, un corte oblicuo y una escotadura. Inspecciona arcos, elipses y uniones al ampliar el visor. Ejecuta la comprobación de geometría con BOP en Part.
5. Repite el embudo deformado y la empuñadura. Las zonas libres deben poder quedar pendientes. Alterna la detección de cilindros para comparar con la primera etapa. Verifica que la malla se restaura al cancelar.
6. Comprueba Deshacer/Rehacer, guardar y reabrir, y una edición posterior mediante jaula FFD CAD sobre un resultado compatible. Repite el panel en inglés.
