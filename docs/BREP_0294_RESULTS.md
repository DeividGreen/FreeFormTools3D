# BETA 0.29.4 · Pruebas nativas y resultados

Ejecución final del 16 de diciembre de 2026 en Windows con FreeCAD 26.3.0, revisión 20261203, OCCT 8.0.2 y el intérprete Python de esa instalación. Se cargaron los módulos locales de desarrollo. [Arquitectura y medición](BREP_0294.md) · [Guía de uso](../GUIA_RAPIDA.md).

La tabla de cada ensayo procede de una ejecución individual. El tiempo total abarca análisis, control de la malla, construcción, cosido, comprobaciones y muestreo. Excluye la apertura de documentos, generación de mallas de prueba, comprobaciones adicionales del script, intercambio de BRep en memoria y visor. Los tiempos varían según la carga del equipo. Las tablas usan punto decimal. Distancias en mm y volúmenes en mm³. La tolerancia analítica es 0,01 mm y el ángulo planar es 1°.

## Objetivo principal · Cubo editado

Se probó el objeto `FFT3DEditedMesh`, etiquetado «Cubo — Malla FFD — Malla editada», del documento `Cubo_deformado.FCStd`. Tiene 3.074 vértices y 6.144 triángulos. La reconstrucción exclusivamente analítica recupera cinco planos y el 82,8897 % del área. Los otros 1.024 triángulos corresponden a la cara superior deformada.

Las cuatro configuraciones orgánicas produjeron **un único sólido cerrado de seis caras** con 100 % del área y cero triángulos pendientes. Se conservaron los cinco planos y se creó una única B-spline de grado 3 × 3. La prueba verificó que cada una de las cuatro aristas del parche es compartida topológicamente con una cara vecina mediante `isSame`. Las aristas intencionales permanecen en G0. El máximo de tolerancia topológica observado fue 10⁻⁷ mm.

| Tol. orgánica | Red | Polos | Análisis s | Total s | Volumen BRep | Cambio % |
|---|---:|---:|---:|---:|---:|---:|
| 0.05 | 13 × 13 | 169 | 0.152 | 1.8592 | 1007.9857263 | 0.010113 |
| 0.1 | 10 × 10 | 100 | 0.0641 | 1.6076 | 1008.4490991 | 0.056087 |
| 0.25 | 9 × 9 | 81 | 0.0502 | 1.5251 | 1008.7599223 | 0.086927 |
| 0.5 | 9 × 9 | 81 | 0.0503 | 1.5207 | 1008.7599223 | 0.086927 |

**Medidas de la cara B-spline aislada.** M→B es la distancia de muestras de malla al BRep final y B→M la inversa. Se informa del máximo y de la raíz del promedio de los cuadrados de las muestras.

| Tol. orgánica | Muestras M→B | M→B máx. | M→B RMS | Muestras B→M | B→M máx. | B→M RMS |
|---|---:|---:|---:|---:|---:|---:|
| 0.05 | 601 | 0.03856881 | 0.00590204 | 1331 | 0.03774837 | 0.009942646 |
| 0.1 | 601 | 0.07529619 | 0.01770277 | 1121 | 0.07685177 | 0.02818737 |
| 0.25 | 601 | 0.1151605 | 0.0262208 | 1060 | 0.1300618 | 0.04896622 |
| 0.5 | 601 | 0.1151605 | 0.0262208 | 1060 | 0.1300618 | 0.04896622 |

**Medidas de las seis caras juntas.** Los RMS de la pieza incluyen muestras de planos que coinciden con la malla. Por eso conviene consultar también la tabla del parche.

| Caso | M→B máx. | M→B RMS | B→M máx. | B→M RMS | Volumen malla | Volumen BRep | Cambio % |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cubo a 0.05 mm | 0.0385688 | 0.00241117 | 0.0377484 | 0.00882886 | 1007.883804 | 1007.985726 | 0.010113 |
| Cubo a 0.1 mm | 0.0752962 | 0.00723214 | 0.0768518 | 0.0245316 | 1007.883804 | 1008.449099 | 0.056087 |
| Cubo a 0.25 mm | 0.11516 | 0.010712 | 0.130062 | 0.0423511 | 1007.883804 | 1008.759922 | 0.086927 |
| Cubo a 0.5 mm | 0.11516 | 0.010712 | 0.130062 | 0.0423511 | 1007.883804 | 1008.759922 | 0.086927 |

La opción de 0,1 mm conserva el detalle con 100 polos. El salto a 0,25 mm permite reducirlos a 81. A 0,5 mm se vuelve a seleccionar la misma red. Una tolerancia mayor autoriza un margen de aproximación y no obliga a modificar el resultado. Durante el desarrollo se observó una depresión alrededor del abultamiento al ajustar alturas sin restricción de signo. La versión final impide invertir el sentido de una deformación unilateral.

## Otros documentos locales

Se localizaron seis documentos, con siete mallas almacenadas. La tabla incluye también una teselación temporal del cuerpo del cono. Se comprobaron las huellas SHA-256 antes y después de abrir los documentos, sin guardarlos. Las piezas privadas quedan fuera del paquete.

| Documento / objeto | Triángulos | Resultado | Caras | Área % | Pendientes | Análisis s | Total s |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cilindro_cortado/FFT3DDeformedMesh | 132648 | Parcial | 3 | 10.65396 | 127602 | 0.6791 | 4.1703 |
| Cono_cortado/Body (MeshPart) | 5636 | Parcial | 2 | 10.55323 | 5071 | 0.0311 | 0.9861 |
| Cubo_deformado/FFT3DDeformedMesh | 6144 | Sólido | 6 | 100 | 0 | 0.0149 | 0.0911 |
| Embudo/FFT3DDeformedMesh | 242082 | Parcial | 9 | 47.58557 | 197513 | 1.4073 | 6.054 |
| Empuñadura/FFT3DDeformedMesh | 117906 | Sin BRep | 0 | 0 | 117906 | 0.5803 | 1.4878 |
| Esfera_deformada/FFT3DDeformedMesh | 50510 | Sólido | 1 | 100 | 0 | 0.2199 | 3.0781 |
| Esfera_deformada/FFT3DDeformedMesh001 | 79148 | Sin BRep | 0 | 0 | 79148 | 0.3538 | 0.3553 |

- **Cubo.** La primera malla, `FFT3DDeformedMesh`, sigue siendo poliédrica. Es un control independiente de la malla editada.
- **Embudo.** Se mantienen tres planos, cinco cilindros y un cono. Los componentes de 79.606 y 117.907 triángulos pendientes tienen más de un contorno. El ajuste de disco no puede recuperarlos en una sola superficie.
- **Empuñadura.** La malla de 58.955 vértices y 117.906 triángulos es distinta de la del diagnóstico de la 0.29.3. Se reconocen dos planos. FreeCAD comunica autointersecciones al validar la malla en la reconstrucción y se detiene la generación de todas las caras. Queda por determinar si la alerta corresponde a cruces reales. El componente orgánico presenta varios contornos.
- **Esfera.** La malla inicial se recupera como esfera de una cara. La variante deformada `FFT3DDeformedMesh001` queda pendiente por ser una región cerrada sin contorno para un único parche.
- **Cilindro con corte.** Se reconocen dos cilindros y tres planos. El recorte de las paredes no satisface los requisitos actuales de extremos y generatrices. Se conservan tres planos.
- **Cono con corte.** No contiene una malla guardada. Se usó el `Body` con MeshPart en memoria, desviación lineal de 0,008 mm y angular de 0,14 rad. Se reconocieron y construyeron dos planos en esta teselación. Las paredes pendientes presentan varios contornos. No se reprodujo el 100 % de reconocimiento de la teselación manual anterior.

## Ensayos sintéticos

Doce ejecuciones produjeron nueve sólidos y tres resultados parciales previstos. El cubo base mide 10 mm de lado. Se deformó el interior de una cara con una función sinusoidal de amplitud 0,9 mm y aristas fijas. Los demás controles incluyen una onda de signo variable, un segundo parche en la cara opuesta, tres refinamientos irregulares seguidos de giro y permutación, perturbaciones de hasta ±0,015 mm en altura, un taladro lateral de radio 2 mm y un caso denso.

| Caso | Tol. orgánica | Triángulos | Estado | Caras | Redes de polos | Área % | Análisis s | Total s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Opción desactivada | — | 3888 | Parcial | 5 | — | 83.0607 | 0.0122 | 0.071 |
| Cubo | 0.05 | 3888 | Sólido | 6 | 5 × 5 | 100 | 0.0175 | 1.2043 |
| Cubo | 0.1 | 3888 | Sólido | 6 | 4 × 4 | 100 | 0.0152 | 1.2392 |
| Cubo | 0.25 | 3888 | Sólido | 6 | 4 × 4 | 100 | 0.0146 | 1.2248 |
| Cubo | 0.5 | 3888 | Sólido | 6 | 4 × 4 | 100 | 0.016 | 1.2229 |
| Tolerancia estricta | 0.00001 | 3888 | Parcial | 5 | — | 83.0607 | 0.0779 | 0.1405 |
| Ondulada abierta | 0.05 | 968 | Parcial | 1 | 6 × 6 | 100 | 0.0162 | 0.707 |
| Dos parches | 0.05 | 6912 | Sólido | 6 | 5 × 5 + 6 × 6 | 100 | 0.0434 | 2.0766 |
| Girada irregular | 0.05 | 34938 | Sólido | 6 | 5 × 5 | 100 | 0.1581 | 1.5401 |
| Ruido | 0.05 | 6912 | Sólido | 6 | 5 × 5 | 100 | 0.0284 | 1.2235 |
| Bloque con taladro | 0.1 | 1006 | Sólido | 7 | 4 × 4 | 100 | 0.0115 | 1.9409 |
| Cubo denso | 0.05 | 92928 | Sólido | 6 | 5 × 5 | 100 | 0.4567 | 2.1034 |

| Caso | M→B máx. | M→B RMS | B→M máx. | B→M RMS | Volumen malla | Volumen BRep | Cambio % |
|---|---:|---:|---:|---:|---:|---:|---:|
| Opción desactivada | 8.88178e-16 | 7.30399e-17 | 0 | 0 | 1036.290582 | — | — |
| Cubo 0.05 mm | 0.0183311 | 0.00284837 | 0.01832 | 0.0039478 | 1036.290582 | 1036.531173 | 0.023217 |
| Cubo 0.1 mm | 0.0930166 | 0.0117561 | 0.0929603 | 0.0168805 | 1036.290582 | 1035.86593 | -0.040978 |
| Cubo 0.25 mm | 0.0930166 | 0.0117561 | 0.0929603 | 0.0168805 | 1036.290582 | 1035.86593 | -0.040978 |
| Cubo 0.5 mm | 0.0930166 | 0.0117561 | 0.0929603 | 0.0168805 | 1036.290582 | 1035.86593 | -0.040978 |
| Tolerancia estricta | 8.88178e-16 | 7.30399e-17 | 0 | 0 | 1036.290582 | — | — |
| Ondulada abierta | 0.0256228 | 0.00879245 | 0.0256187 | 0.00627063 | — | — | — |
| Dos parches | 0.0260037 | 0.00455775 | 0.0249325 | 0.00490948 | 1036.371504 | 1036.585165 | 0.020616 |
| Girada irregular | 0.0194063 | 0.00292061 | 0.0193945 | 0.0038545 | 1036.290582 | 1036.491329 | 0.019372 |
| Ruido | 0.0319469 | 0.003575 | 0.0317607 | 0.0048034 | 1036.368019 | 1036.56557 | 0.019062 |
| Bloque con taladro | 0.0937378 | 0.0133977 | 0.0936661 | 0.0105337 | 910.6527518 | 910.1701659 | -0.052993 |
| Cubo denso | 0.015469 | 0.00288685 | 0.0154686 | 0.00390982 | 1036.467878 | 1036.64946 | 0.017519 |

La pieza de dos parches conserva cuatro planos y dos B-splines independientes, con 61 polos en total. El taladro conserva la cara cilíndrica y sus límites circulares. El parche se conecta a los cuatro planos laterales. El control de tolerancia estricta conserva los cinco planos aunque el ajuste libre falle. La onda abierta alcanza el 100 % de cobertura y sigue siendo una cara abierta, sin volumen.

## Comprobaciones adicionales

1. **Continuidad tangencial.** Se suministró la partición de una lámina en un plano y una región suavemente deformada. El ajuste de 6 × 6 polos y el plano se unieron en un resultado abierto de dos caras. En 25 muestras sobre la arista común, la diferencia angular máxima devuelta por FreeCAD fue de 0°. Este ensayo aísla el ajuste G1 con una frontera conocida. La detección automática de esa frontera sigue siendo una cuestión aparte.
2. **Fallo local.** En el ensayo de dos parches se provocó una excepción en la construcción del primero. El segundo y los cuatro planos se conservaron. Se verificaron los índices originales de los 1.152 triángulos pendientes y la cobertura del 82,7295 %. El resultado parcial pasó validez y BOP y carecía de sólidos.
3. **Persistencia.** Para cada resultado con parches del banco principal se exportó e importó el BRep en memoria. Tras el intercambio se verificaron la validez, BOP, cierre, tipos de cara, dimensiones de la red de polos y volumen cuando correspondía. No se guardó ni sustituyó ningún documento.
4. **Control dimensional.** El ajuste revisa vértices, centroides y puntos medios. El resultado final se mide en ambos sentidos sobre caras recortadas. Son desviaciones estimadas mediante [muestreo](BREP_0294.md), sin cota de Hausdorff certificada. En resultados parciales solo se miden las caras recuperadas.

## Regresiones

- 1.081 pruebas automatizadas únicas superadas y cero fallos. Las 453 omitidas de 1.534 requieren OCP y coinciden por identificador con la [lista histórica](BREP_0291_OCP.md). El resumen bruto de unittest marca 1.525 ejecuciones y 445 omisiones. El ejecutor cuenta identificadores únicos y expande las clases omitidas.
- 28 controles planares, 31 cilíndricos y 32 de la etapa de conos y esferas superaron las expectativas, incluidos controles de rechazo y recuperación parcial. También pasaron los dos ensayos de aislamiento de la 0.29.3. Se mantienen los ajustes históricos para las geometrías que cada etapa debía dejar pendientes.
- El panel ES/EN pasó con Qt sin pantalla, Coin y documentos de FreeCAD. Se comprobaron la opción experimental, el cambio de tolerancia, el color, el diagnóstico de G0, la generación del sólido y sus propiedades, así como la conservación de la entrada. El anfitrión gráfico se simula. Falta validar el visor interactivo y el uso de la jaula FFD sobre los nuevos resultados.

## Reproducción en Windows

Ejecutar desde la raíz local del workbench. La última orden es opcional y requiere los documentos privados en la carpeta indicada.

```powershell
$python = 'C:\Program Files\FreeCAD 26.3\bin\python.exe'
& $python -I -B -X utf8 tests\regressions_0291.py --list-skips
& $python -I -B -X utf8 tests\native_brep_0291.py --dense
& $python -I -B -X utf8 tests\native_brep_0292.py
& $python -I -B -X utf8 tests\native_brep_0293.py
& $python -I -B -X utf8 tests\native_brep_panel_0291.py
& $python -I -B -X utf8 tests\native_brep_0294.py
& $python -I -B -X utf8 tests\native_brep_0294.py ..\Piezas_de_prueba
```

[Pruebas numéricas](../tests/test_brep_freeform_0294.py) · [Pruebas nativas](../tests/native_brep_0294.py) · [Prueba del panel](../tests/native_brep_panel_0291.py)

## Validación manual propuesta

1. En una copia del cubo seleccionar «Cubo — Malla FFD — Malla editada». Conservar 0,01 mm para la geometría analítica. Comparar primero sin ajuste libre y después con **Superficies libres B-spline (experimental)** en **Parámetros avanzados**.
2. Probar 0,1 mm y revisar la cara amarilla, las cuatro aristas del contorno, el sombreado junto al abultamiento y los polos registrados. Repetir con 0,05 y 0,25 mm. Comprobar el resultado en Part con BOP.
3. Verificar que Cancelar recupera la visibilidad y que Aceptar crea un objeto separado. Guardar una copia, volver a abrirla y comprobar el comportamiento de la jaula FFD CAD sobre el nuevo sólido.
4. Repetir el embudo y la esfera deformada. Comprobar que los sectores sin parametrización permanecen pendientes y que ningún resultado parcial se etiqueta como sólido.
