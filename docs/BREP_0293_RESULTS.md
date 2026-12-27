# BETA 0.29.3 · Informe de pruebas y diagnóstico de la empuñadura

15 de diciembre de 2026. Ejecución local en Windows con FreeCAD 26.3.0, revisión 20261203, OCCT 8.0.2, Python 3.13.18 y NumPy 2.5.3. Los scripts comprueban que se carga el código de desarrollo. [Arquitectura y medición](BREP_0293.md) · [Guía de uso](../GUIA_RAPIDA.md).

## Resultado de la etapa analítica

De 32 casos, 23 produjeron sólidos cerrados con el 100 % del área, tres generaron superficies parciales y seis terminaron sin geometría. De esos seis, cinco evalúan el rechazo deliberado de soportes inadecuados, deshabilitados o fuera de tolerancia. El sexto conserva una alerta de autointersecciones pendiente de aclarar. Hay además dos ensayos de aislamiento de fallos. Los controles se cumplieron en esta ejecución.

El [banco de pruebas](../tests/native_brep_0293.py) genera referencias CAD en memoria con Part y usa MeshPart con desviación lineal absoluta de 0,008 mm y angular de 0,14 rad. La referencia solo interviene en la teselación y la comparación posterior. El sector con vértice usa el abanico explícito descrito más abajo. El ajuste habitual de este banco es 0,02 mm y 1°. El panel conserva su valor inicial de 0,01 mm. El ruido uniforme es de ±0,0001 mm por coordenada y en esos dos ensayos se configuraron 3°. Los refinamientos insertan puntos sobre las facetas existentes.

El total incluye análisis, validación de malla, construcción, cosido cuando corresponde y medición. Excluye la creación de referencias, el arranque y el visor. Son mediciones individuales, sujetas a la carga del equipo. Las tablas usan punto decimal. El área representa la fracción de triángulos recuperada ponderada por su superficie. Las regiones son las detectadas antes de construir el resultado.

| Caso | Vértices | Triángulos | Regiones | Estado | Caras | Pendientes | Área % | Análisis s | Total s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Cono con vértice | 483 | 962 | 2 | Sólido | 2 | 0 | 100 | 0.0455 | 1.1695 |
| Tronco de cono | 572 | 1140 | 3 | Sólido | 3 | 0 | 100 | 0.0131 | 1.4962 |
| Tronco hueco | 1152 | 2304 | 4 | Sólido | 4 | 0 | 100 | 0.0253 | 2.1274 |
| Tronco girado | 572 | 1140 | 3 | Sólido | 3 | 0 | 100 | 0.0092 | 1.3702 |
| Apertura reducida | 572 | 1140 | 3 | Sólido | 3 | 0 | 100 | 0.0123 | 1.451 |
| Apertura amplia | 545 | 1086 | 3 | Sólido | 3 | 0 | 100 | 0.0131 | 1.5384 |
| Sector de tronco | 190 | 376 | 5 | Sólido | 5 | 0 | 100 | 0.0047 | 0.9939 |
| Escalonado | 640 | 1276 | 5 | Sólido | 5 | 0 | 100 | 0.0222 | 2.4722 |
| Embudo sintético | 1506 | 3012 | 8 | Sólido | 8 | 0 | 100 | 0.0367 | 3.9226 |
| Esfera | 3147 | 6290 | 1 | Sólido | 1 | 0 | 100 | 0.036 | 0.826 |
| Semiesfera con tapa | 1624 | 3244 | 2 | Sólido | 2 | 0 | 100 | 0.0144 | 1.086 |
| Casquete con tapa | 897 | 1790 | 2 | Sólido | 2 | 0 | 100 | 0.0087 | 0.9327 |
| Banda esférica | 1551 | 3098 | 3 | Sólido | 3 | 0 | 100 | 0.0144 | 1.4213 |
| Sector esférico | 465 | 926 | 5 | Sólido | 5 | 0 | 100 | 0.0058 | 1.2226 |
| Cavidad esférica | 1228 | 2452 | 7 | Sólido | 7 | 0 | 100 | 0.014 | 1.1006 |
| Cúpula y cilindro | 1714 | 3424 | 3 | Sólido | 3 | 0 | 100 | 0.043 | 1.6449 |
| Pared cónica abierta | 572 | 964 | 1 | Parcial | 1 | 0 | 100 | 0.0074 | 0.5633 |
| Sector con vértice | 51 | 98 | 4 | Sólido | 4 | 0 | 100 | 0.0026 | 0.5564 |
| Casquete abierto | 1220 | 2348 | 1 | Parcial | 1 | 0 | 100 | 0.0097 | 0.5632 |
| Esfera a 0,001 mm | 3147 | 6290 | 0 | Rechazo | 0 | 6290 | 0 | 0.0244 | 0.0245 |
| Esferas desactivadas | 3147 | 6290 | 0 | Rechazo | 0 | 6290 | 0 | 0.038 | 0.0383 |
| Conos desactivados | 572 | 1140 | 2 | Parcial | 2 | 964 | 28.4023 | 0.0049 | 0.3999 |
| Toro | 11430 | 22860 | 0 | Rechazo | 0 | 22860 | 0 | 0.0964 | 0.0972 |
| Elipsoide | 3147 | 6290 | 0 | Rechazo | 0 | 6290 | 0 | 0.0378 | 0.0381 |
| Deformación libre | 3147 | 6290 | 0 | Rechazo | 0 | 6290 | 0 | 0.0258 | 0.0262 |
| Tronco con ruido | 572 | 1140 | 3 | Sólido | 3 | 0 | 100 | 0.0094 | 1.2813 |
| Tronco irregular | 5163 | 10322 | 3 | Sólido | 3 | 0 | 100 | 0.0677 | 1.5368 |
| Tronco denso | 36482 | 72960 | 3 | Sólido | 3 | 0 | 100 | 0.5861 | 4.4012 |
| Esfera con ruido | 3147 | 6290 | 1 | Sólido | 1 | 0 | 100 | 0.0227 | 0.7894 |
| Esfera irregular | 6566 | 13128 | 1 | Sólido | 1 | 0 | 100 | 0.0921 | 0.9682 |
| Esfera con alerta nativa | 28427 | 56850 | 1 | Rechazo | 0 | 56850 | 0 | 0.405 | 1.1913 |
| Esfera densa | 50322 | 100640 | 1 | Sólido | 1 | 0 | 100 | 0.6664 | 4.8899 |

### Observaciones geométricas

- El cono con vértice tiene una cara cónica y una base. El hueco conserva dos paredes cónicas, una interior, y dos coronas planas. El tronco girado usa dirección (3, 2, 1) y origen (−2, 3, 7) mm. El tronco de apertura reducida cambia de radio 5 a 4,9 mm en 10 mm de altura, con semiángulo aproximado de 0,573°.
- El escalonado tiene dos cilindros, un cono y dos planos. El embudo sintético conserva dos planos, cuatro cilindros y dos conos con pared interior. Es una pieza de revolución de control. El embudo previamente deformado por David se ensayó manualmente en la 0.29.2 y no se aportó en esta entrega.
- La esfera de radio 5 mm forma un sólido de una sola cara periódica. La cavidad invierte la orientación de la esfera y conserva seis planos del bloque. La cúpula se une al cilindro y conserva una tapa plana.
- Las dos paredes abiertas cubren toda la superficie de entrada y se mantienen abiertas. Al desactivar los conos quedan las dos tapas del tronco, con 964 triángulos pendientes.
- La teselación directa del sector con vértice de 120° presentó problemas de degeneración o conectividad en el vértice. Se probó la misma referencia geométrica con un abanico orientado explícito de 48 divisiones, 98 triángulos en total. El motor no repara esa teselación de MeshPart.
- La esfera irregular de 13.128 triángulos y la regular de 100.640 pasaron. Tras tres refinamientos parciales y permutación, en la de 56.850 triángulos FreeCAD marcó cinco facetas por autointersecciones. La auditoría independiente de 116 pares devolvió `clear`. Se mantiene el rechazo nativo, sin afirmar que se trate de un falso positivo.
- Se rechazaron el toro, el elipsoide dilatado un 5 % en X incluso a 0,35 mm y la deformación libre a 0,3 mm. La esfera deshabilitada tampoco se convirtió en franjas cónicas. Estos controles cubren ejemplos concretos y no garantizan la clasificación de cualquier forma orgánica.

## Desviación y tolerancia

Las distancias están en mm. Las primeras dos columnas de error recogen el máximo del ajuste de soportes curvos, incluidos los candidatos rechazados por tolerancia cuando existen. M→B compara la malla con la cara final recortada. B→M mide puntos de la cara final frente a los triángulos de su región. Se dan máximos y RMS independientes y se omiten las regiones pendientes. Un guion indica que no hay medida aplicable. Véase el [método de muestreo](BREP_0293.md). **Estas medidas no son cotas geométricas certificadas.**

| Caso | Tol. | Vértices máx. | Facetas máx. | M→B máx. | M→B RMS | B→M máx. | B→M RMS |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cono con vértice | 0.02 | 3.0778e-7 | 0.00615612 | 0.00615612 | 0.00183447 | 0.00615607 | 0.00223124 |
| Tronco de cono | 0.02 | 2.03334e-7 | 0.00696921 | 0.00696921 | 0.00200752 | 0.00696912 | 0.0022433 |
| Tronco hueco | 0.02 | 2.28335e-7 | 0.00696921 | 0.00696921 | 0.0022152 | 0.00696912 | 0.00230943 |
| Tronco girado | 0.02 | 6.36e-7 | 0.00696937 | 0.00696937 | 0.00203767 | 0.00696928 | 0.00227548 |
| Apertura reducida | 0.02 | 2.47655e-7 | 0.00784591 | 0.00784591 | 0.00285174 | 0.00784584 | 0.00311249 |
| Apertura amplia | 0.02 | 1.0572e-7 | 0.00263472 | 0.00263472 | 0.000679402 | 0.00394746 | 0.00135025 |
| Sector de tronco | 0.02 | 2.43998e-7 | 0.00699147 | 0.00699147 | 0.00243967 | 0.00699011 | 0.00208727 |
| Escalonado | 0.02 | 2.77374e-7 | 0.00681644 | 0.00681644 | 0.00195594 | 0.00681628 | 0.00213442 |
| Embudo sintético | 0.02 | 2.70637e-7 | 0.00579359 | 0.00579359 | 0.00187116 | 0.00579354 | 0.00207284 |
| Esfera | 0.02 | 2.33851e-7 | 0.0161679 | 0.0161679 | 0.00316936 | 0.0159116 | 0.00357725 |
| Semiesfera con tapa | 0.02 | 2.2379e-7 | 0.00730662 | 0.00730662 | 0.00251041 | 0.00730662 | 0.00292151 |
| Casquete con tapa | 0.02 | 2.29693e-7 | 0.00539039 | 0.00539039 | 0.0020074 | 0.00539039 | 0.0022173 |
| Banda esférica | 0.02 | 2.38308e-7 | 0.0063196 | 0.0063196 | 0.002321 | 0.0063196 | 0.00250392 |
| Sector esférico | 0.02 | 2.66764e-7 | 0.00652602 | 0.00652602 | 0.0024939 | 0.00652602 | 0.0021354 |
| Cavidad esférica | 0.02 | 2.1901e-7 | 0.00753659 | 0.00753659 | 0.00227187 | 0.00753242 | 0.00226284 |
| Cúpula y cilindro | 0.02 | 5.07464e-7 | 0.00730661 | 0.00730661 | 0.00236856 | 0.00730661 | 0.00265016 |
| Pared cónica abierta | 0.02 | 2.03334e-7 | 0.00696921 | 0.00696921 | 0.00327549 | 0.00696912 | 0.00334501 |
| Sector con vértice | 0.02 | 7.94411e-16 | 0.00106425 | 0.00106425 | 0.000408471 | 0.00118986 | 0.000494731 |
| Casquete abierto | 0.02 | 2.52908e-7 | 0.00645759 | 0.00645759 | 0.00281469 | 0.00645759 | 0.00309659 |
| Esfera a 0,001 mm | 0.001 | 2.33851e-7 | 0.0161679 | — | — | — | — |
| Esferas desactivadas | 0.025 | — | — | — | — | — | — |
| Conos desactivados | 0.02 | — | — | 7.10543e-15 | 4.7461e-16 | 0 | 0 |
| Toro | 0.02 | — | — | — | — | — | — |
| Elipsoide | 0.35 | — | — | — | — | — | — |
| Deformación libre | 0.3 | — | — | — | — | — | — |
| Tronco con ruido | 0.02 | 0.000148249 | 0.00703661 | 0.00703661 | 0.00200648 | 0.00703654 | 0.00219822 |
| Tronco irregular | 0.02 | 0.00696922 | 0.00696922 | 0.00696922 | 0.0020949 | 0.00696913 | 0.00214716 |
| Tronco denso | 0.02 | 0.00696921 | 0.00696921 | 0.00696921 | 0.001976 | 0.00696912 | 0.00209994 |
| Esfera con ruido | 0.02 | 0.00015239 | 0.0161513 | 0.0161513 | 0.00316978 | 0.015897 | 0.00366959 |
| Esfera irregular | 0.02 | 0.0161679 | 0.0161679 | 0.0161679 | 0.00356121 | 0.0159116 | 0.00353018 |
| Esfera con alerta nativa | 0.02 | 0.0161679 | 0.0161679 | — | — | — | — |
| Esfera densa | 0.02 | 0.0161679 | 0.0161679 | 0.0161679 | 0.00355267 | 0.0159116 | 0.00357725 |

En la esfera original, el error de vértices es de 2,34 × 10⁻⁷ mm y el interior de las facetas alcanza 0,016168 mm. Con 0,001 mm se rechaza la recuperación. Con 0,02 mm se obtiene una cara. Subdividir los triángulos sin proyectar los puntos al CAD conserva las cuerdas y sube el residuo en vértices. Para reducir la flecha se puede generar otra teselación más fina desde la superficie original.

## Dimensiones y volumen

Se comparan las caras OCCT del resultado con los soportes del CAD de referencia. Los errores son absolutos, en mm para vértice teórico, radio de sección cónica, centro y radio esféricos. Se dan en grados para eje y semiángulo. Se toma el peor valor de cada tipo en la pieza. En las secciones de cono se evalúa el radio de referencia a la altura recuperada. El volumen de entrada corresponde al poliedro de la malla. Los tres volúmenes se expresan en mm³.

| Caso | Vértice | Eje ° | Semiángulo ° | Radio cono | Centro | Radio esfera | V malla | V BRep | V referencia |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Cono con vértice | 6.988e-7 | 2.416e-8 | 0.000001835 | 5.095e-8 | — | — | 261.3317053 | 261.7994008 | 261.7993878 |
| Tronco de cono | 2.447e-7 | 4.736e-9 | 2.984e-7 | 3.558e-8 | — | — | 407.6494387 | 408.4070443 | 408.407045 |
| Tronco hueco | 4.875e-7 | 1.01e-9 | 6.08e-7 | 1.077e-7 | — | — | 188.2476938 | 188.4955525 | 188.4955592 |
| Tronco girado | 3.607e-7 | 3.845e-7 | 4.084e-7 | 4.906e-8 | — | — | 407.6494407 | 408.4070469 | 408.407045 |
| Apertura reducida | 0.0001843 | 2.158e-9 | 2.125e-7 | 2.583e-8 | — | — | 768.3510939 | 769.7949221 | 769.7949199 |
| Apertura amplia | 6.336e-9 | 7.41e-8 | 7.062e-9 | 8.415e-9 | — | — | 229.0831577 | 229.3362644 | 229.3362637 |
| Sector de tronco | 1.394e-7 | 6.285e-7 | 3.583e-7 | 8.948e-8 | — | — | 135.88968 | 136.1356764 | 136.1356817 |
| Escalonado | 1.213e-7 | 8.064e-9 | 3.225e-7 | 3.312e-8 | — | — | 789.7404129 | 790.6341436 | 790.6341512 |
| Embudo sintético | 2.978e-8 | 2.194e-9 | 2.26e-7 | 3.726e-8 | — | — | 163.2290676 | 163.3628129 | 163.362818 |
| Esfera | — | — | — | — | 6.987e-10 | 9.852e-9 | 522.378692 | 523.5987725 | 523.5987756 |
| Semiesfera con tapa | — | — | — | — | 4.469e-8 | 3.295e-8 | 261.196461 | 261.7993861 | 261.7993878 |
| Casquete con tapa | — | — | — | — | 8.349e-8 | 8.688e-8 | 38.09485821 | 38.24913738 | 38.24913758 |
| Banda esférica | — | — | — | — | 4.316e-9 | 1.21e-9 | 431.1078902 | 431.9422101 | 431.9422067 |
| Sector esférico | — | — | — | — | 2.507e-8 | 1.047e-9 | 108.544605 | 108.7631543 | 108.7631537 |
| Cavidad esférica | — | — | — | — | 6.207e-8 | 3.448e-8 | 3887.223279 | 3886.902664 | 3886.902664 |
| Cúpula y cilindro | — | — | — | — | 3.664e-8 | 3.312e-8 | 1045.956778 | 1047.197533 | 1047.197551 |
| Sector con vértice | 1.065e-16 | 1.203e-15 | 0 | 0 | — | — | 87.23877473 | 87.2664626 | 87.2664626 |
| Tronco con ruido | 0.00002551 | 0.00003898 | 0.00003645 | 0.000004943 | — | — | 407.6487024 | 408.4062292 | 408.407045 |
| Tronco irregular | 2.147e-7 | 8.564e-8 | 2.512e-7 | 3.243e-8 | — | — | 407.6494387 | 408.4070438 | 408.407045 |
| Tronco denso | 2.447e-7 | 4.736e-9 | 2.984e-7 | 3.558e-8 | — | — | 407.6494387 | 408.4070443 | 408.407045 |
| Esfera con ruido | — | — | — | — | 0.000003642 | 4.219e-9 | 522.3787209 | 523.5987769 | 523.5987756 |
| Esfera irregular | — | — | — | — | 2.004e-9 | 1.112e-8 | 522.378692 | 523.5987721 | 523.5987756 |
| Esfera densa | — | — | — | — | 6.987e-10 | 9.852e-9 | 522.378692 | 523.5987725 | 523.5987756 |

La mayor diferencia relativa de volumen frente al CAD fue del 0,000200 % en el tronco con ruido. Frente a la malla fue del 0,405 % en el casquete con tapa. La comparación con el CAD se emplea solo en las pruebas. Para cada sólido se comprueba que es una pieza cerrada, con volumen positivo, cobertura completa, tipos y número de caras esperados, conservación de agujeros, tolerancia topológica ≤ 2,01 × 10⁻⁷ mm, validez, orientación y BOP. Las caras parciales también pasan controles de validez y BOP y carecen de volumen de sólido.

### Aislamiento de fallos

1. Dos láminas abiertas de igual área. Se provoca una excepción durante el muestreo de una de ellas. La otra se conserva con 50 % de cobertura. Quedan pendientes los triángulos 2 y 3.
2. En la pieza escalonada se provoca un fallo de muestreo solo en el cono. Se recuperan dos planos y dos cilindros, con el 72,5765 % del área. Quedan pendientes exactamente los 740 triángulos cónicos. En ambas pruebas el fallo es simulado y la construcción, el cosido y las validaciones del resultado conservado son nativos.

## Investigación de FFT3D_mesh_diagnostic.npz

El [reproductor](../tests/native_mesh_diagnostic_0293.py) carga únicamente matrices numéricas con `allow_pickle=False`. El fichero del usuario queda fuera del ZIP. Su SHA-256 es `3c0548e715a11ac7f700ffc17bc637ecf9074d5102f068891920f6964d6a5ccd`.

El fallo se reprodujo en las matrices de referencia y deformada. Sus coordenadas coinciden exactamente. Se comprobó que la conversión a precisión nativa conserva 52.604 posiciones distintas. El volumen firmado inicial era 317,4994173322 mm³.

| Medida | Constructor por coordenadas repetidas | Construcción indexada verificada |
|---|---:|---:|
| Puntos de FreeCAD | 52.613 | 52.604 |
| Posiciones distintas | 52.604 | 52.604 |
| Facetas | 105.204 | 105.204 |
| Aristas con una incidencia | 30 | 0 |
| Aristas con dos incidencias | 157.791 | 157.806 |
| Malla cerrada según FreeCAD | No | Sí |

**Qué cambió.** Al sustituir cada índice nativo por el índice original de su coordenada en float32, todos los triángulos originales coinciden en orden y orientación. El constructor por coordenadas repetidas creó nueve índices adicionales para posiciones ya existentes. No se detectaron fusiones de posiciones distintas ni eliminación de facetas. Los índices separados abrieron aristas que debían compartirse.

**Causa probable.** La asociación de vértices al construir `Mesh.Mesh` desde una lista plana de coordenadas depende del orden de inserción en este caso. Al invertir las facetas se obtuvieron 52.610 puntos y con una permutación de semilla 433 se obtuvieron 52.607. Preconvertir a float32 seguía dando 52.613. Eliminar duplicados después todavía dejaba 52.607 y la malla abierta. Estas observaciones localizan el cambio en la construcción nativa sin demostrar el detalle interno que lo causa.

**Corrección limitada.** En [native_mesh](../freeform_tools_mesh_cad.py), solo si sobran puntos y se conserva la cantidad de facetas se intenta de nuevo con una malla vacía y `addFacets` con vectores e índices explícitos. Se exigen coordenadas finitas y únicas a precisión nativa, validación geométrica a esa precisión, igualdad exacta de todas las coordenadas e igualdad exacta de la matriz de triángulos, con orden y orientación. Permanecen las comprobaciones de recuento, cierre, elementos no manifold, orientación y autointersecciones. Cualquier discrepancia en el reintento detiene la operación. Las rutas CAD, FFD y de edición directa mantienen sus algoritmos.

**Repetición real.** Ambas matrices generaron la malla cerrada de 52.604 puntos, 105.204 facetas y volumen 317,4994173258 mm³ a precisión nativa. No hubo elementos no manifold, facetas con orientación incoherente ni autointersecciones señaladas. Una ejecución cronometrada tardó 1,023 s en construir y comprobar la malla. Sobre los datos almacenados en FreeCAD, con 0,01 mm y 1°, se obtuvieron dos caras planas de 856 y 876 triángulos, el 7,0772 % del área. Quedaron pendientes 103.472 triángulos. El análisis tardó 0,751 s y la construcción 1,672 s. El conjunto parcial pasó BOP.

| Dirección | Muestras | Máximo mm | RMS mm |
|---|---:|---:|---:|
| Malla → BRep | 1.214 | 4,619 × 10⁻¹⁴ | 2,964 × 10⁻¹⁵ |
| BRep → malla | 1.277 | 9,726 × 10⁻¹⁶ | 4,310 × 10⁻¹⁷ |

Las cifras solo describen esos dos planos. El NPZ permite investigar la construcción nativa a partir de la malla almacenada. Para reproducir la teselación inicial y los fallos de otras versiones de la empuñadura se necesitan los documentos CAD correspondientes.

## Regresiones y reproducción

- 1.068 pruebas automatizadas únicas superadas, sin errores ni fallos. Se omitieron 453 de 1.521 por ausencia de OCP. Sus identificadores coinciden con la [lista histórica de OCP](BREP_0291_OCP.md). El [ejecutor](../tests/regressions_0291.py) expande omisiones de clase y deduplica identificadores. El resumen bruto de unittest marca 1.512 ejecuciones y 445 omisiones.
- La [serie planar](../tests/native_brep_0291.py) pasó sus 28 controles, incluidas las superficies que debían quedar pendientes en ese alcance. El cubo de 299.568 triángulos produjo seis caras en 3,095 s.
- La [serie cilíndrica](../tests/native_brep_0292.py) pasó sus 31 controles con alcance histórico. Se repitió con los nuevos modelos disponibles en 27 casos. Los cuatro controles históricos de cono, conicidad mínima, esfera y pieza mixta requieren deshabilitarlos para probar las expectativas anteriores. El cilindro de 80.384 triángulos dio tres caras en 4,225 s en la repetición. Se conservaron los agujeros, el tubo de pared de 0,1 mm y el prisma octogonal.
- El [panel ES/EN](../tests/native_brep_panel_0291.py) pasó con Qt sin pantalla, Coin y documentos nativos. Se simula el anfitrión de la interfaz. Se probaron vistas de regiones, ajustes, cancelación, creación independiente y cambio de malla, incluidos cono y esfera. La comprobación visual en el visor interactivo sigue pendiente.

Desde la carpeta del workbench en PowerShell, con el Python de la instalación utilizada, se puede repetir la serie. La última orden necesita el NPZ original en el escritorio.

```powershell
$python = 'C:\Program Files\FreeCAD 26.3\bin\python.exe'
& $python -I -B -X utf8 tests\regressions_0291.py --list-skips
& $python -I -B -X utf8 tests\native_brep_0291.py --dense
& $python -I -B -X utf8 tests\native_brep_0292.py --legacy
& $python -I -B -X utf8 tests\native_brep_0292.py
& $python -I -B -X utf8 tests\native_brep_0293.py
& $python -I -B -X utf8 tests\native_brep_panel_0291.py
& $python -I -B -X utf8 tests\native_mesh_diagnostic_0293.py "$HOME\Desktop\FFT3D_mesh_diagnostic.npz"
```

## Validación manual propuesta

1. Probar un cono con vértice, un tronco hueco inclinado y un escalonado. Comprobar el color rosa, los radios, los espesores, el eje y el vértice. Ocultar las líneas de teselación para inspeccionar las costuras.
2. Probar una esfera completa de radio 5 mm, una semiesfera y una cavidad. Comparar el diagnóstico a 0,001 y 0,02 mm con una teselación equivalente. Comprobar que la cara interior conserva la orientación y que el fondo del bloque sigue cerrado.
3. Repetir el embudo deformado de la 0.29.2 con idénticos parámetros y comparar con su 18,9 % de área. Desactivar conos y esferas en el apartado plegable para contrastar ambas clasificaciones.
4. Generar malla desde las versiones CAD originales de la empuñadura y repetir con y sin subdivisión. Comparar el número de puntos y facetas, el área reconocida y las caras realmente creadas. Guardar otro diagnóstico si falla una variante.
5. Probar Cancelar y Aceptar, alternar ES/EN, verificar que la malla se conserva, revisar la geometría con BOP en Part y aplicar la jaula FFD CAD a una copia de un sólido compatible. Conservar la 0.29.2 para comparación.
