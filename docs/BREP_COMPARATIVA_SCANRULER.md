# FreeForm Tools 3D — Comparativa experimental STL–STEP de ScanRuler
**18 de diciembre de 2026 · Complemento al documento BREP_ARQUITECTURA_Y_CRITERIOS.md · referencia FFT3D 0.29.27**

## Alcance
David facilitó tres pares reales: Gomachasis(1).stl / Gomachasis.step (838 triángulos; no confundir con Cilindro cortado 3 de 44.744), Goma endurito(1).stl / Goma  endurito.step, Reposapies con hexágonos.stl / 1.step. Se confirmó por SHA-256 que los dos primeros STL son idénticos a los enviados anteriormente. No se modificó ningún fichero de entrada ni el motor de producción. No se ha inspeccionado el algoritmo no publicado de STL to CAD: solo sus resultados legítimamente exportados y nuestro código.

Entorno independiente: FreeCAD 1.0, OCCT 7.8.1 en Linux, Python 3.13, NumPy 2.2.4, VTK 9.3 y SciPy 1.15.3 para pruebas. Los STEP declaran OCCT 8.0. No se ha repetido BOP en FreeCAD 26.3 de Windows ni se atribuyen automáticamente diferencias de importación al exportador.

## 1. Datos nativos verificados
| Propiedad | Chasis | Endurito | Reposapiés |
|---|---:|---:|---:|
| Triángulos STL | 838 | 73.674 | 103.860 |
| Vértices STL (coordenadas únicas) | 421 | 36.837 | 51.930 |
| Caras BRep | 8 | 39 | 422 |
| Planos | 5 | 14 | 249 |
| Cilindros | 3 | 16 | 94 |
| Conos | 0 | 2 | 5 |
| Esferas | 0 | 0 | 4 |
| Toroides | 0 | 7 | 9 |
| B-spline | 0 | 0 | 61 |
| Área real sobre soportes analíticos | 100 % | 100 % | 74,26 % |
| Aristas BRep | 18 | 121 | 5.908 |
| Vértices BRep | 12 | 84 | 5.522 |
| Euler STL / BRep | 2 / 2 | 0 / 0 | 0 / 0 |
| Sólido cerrado y válido (isValid) | Sí | Sí | Sí |
| BOP avanzado (check(True)) | Pasa | Falla | Falla |
| Volumen STL (mm³) | 46.137,15999 | 16.046,58839 | 155.501,60454 |
| Volumen STEP importado (mm³) | 46.140,45253 | 16.050,65727 | 155.486,75781 |
| Cambio de volumen | +0,007136 % | +0,025357 % | −0,009548 % |
| Cambio de área | +0,013545 % | +0,014000 % | +0,006289 % |
| Incertidumbre declarada STEP (mm) | 0,005 | 0,000002 | 0,002 |
| Tolerancia nativa máxima importada (mm) | 0,00785101 | 0,00000675464 | 0,02840533 |
| Aristas con tolerancia > 2,01e−7 mm | 14 / 18 | 94 / 121 | 5.602 / 5.908 |

Los STL no presentan aristas abiertas, aristas de incidencia superior a dos, orientación inconsistente entre dos caras, triángulos repetidos o degenerados según las pruebas realizadas sobre índices exactos. Esto no es una certificación exhaustiva de ausencia de autointersecciones. Los STEP contienen un único sólido, una única envolvente, volumen positivo y Euler conservado. El rótulo de la interfaz «100 % on simple surfaces» incluye B-spline en el reposapiés: 361 caras analíticas y 61 B-spline; 25,74 % del área STEP es B-spline. La cifra de volumen de ScanRuler para el reposapiés era 155.518,7 mm³; la medida nativa tras importar es la de la tabla. No inferir el motivo de la diferencia (versiones, cálculo de integración o importación).

BOP avanzado: Endurito devuelve 18 avisos de arista y 18 de cara de tipo InvalidCurveOnSurface. Reposapiés devuelve SelfIntersect de cara (1), TooSmallEdge (2) e InvalidCurveOnSurface (2.570 aristas/2.570 caras reportadas; pueden repetirse elementos, no contar como elementos distintos). Son reportes de la versión local, no prueba de que el problema se reproduzca en otra versión. En un corte booleano independiente usando una caja que recorta el 5 % del extremo X de cada malla original, los tres resultados fueron un único sólido cerrado y válido (10, 38 y 398 caras respectivamente); el BOP avanzado pasó para chasis y siguió señalando errores en las otras dos. No equivale a todas las posibles operaciones posteriores.

### Desviación bidireccional medida
| Caso | STL → CAD máximo / RMS (mm) | CAD → STL máximo / RMS (mm) | Muestras |
|---|---:|---:|---:|
| Chasis | 0,01410 / 0,00472 | 0,00964 / 0,00397 | 11.097 / 2.133 |
| Endurito | 0,01332 / 0,00231 | 0,01338 / 0,00220 | 54.000 / 4.758 |
| Reposapiés | 0,05254 / 0,00800 | 0,01620 / 0,00213 | 39.000 / 30.000 |

Método: distancia al triángulo más próximo mediante vtkStaticCellLocator, no al vértice más próximo. STL→CAD sobre teselación del BRep importado (deflexión solicitada 0,01 mm en chasis y endurito; 0,03 mm en reposapiés), con vértices, centroides y muestras aleatorias distribuidas por área; además puntos medios de aristas en los dos primeros. CAD→STL usa nodos de teselado y puntos interiores proyectados a la cara nativa en chasis y endurito; en reposapiés solo nodos del teselado, por coste elevado de las proyecciones en algunas superficies. En los dos primeros se verificaron distancias OCCT al candidato de cara más cercano del teselado en 1.071 y 1.079 puntos: máximos 0,014074 y 0,012920 mm. No son distancias exactas globales ni cotas certificadas de Hausdorff. Distintas densidades y métodos impiden una comparación estricta de RMS. La caja delimitadora de la teselación del reposapiés coincide con la original (la caja conservadora nativa sin teselar se extiende por los soportes B-spline, no interpretar esa caja como material real añadido).

## 2. El dato que explica muchos de nuestros fallos: reconocimiento previo
Ejecutada **solo la fase de reconocimiento de 0.29.27** con tolerancia automática de 0,5 mm, freeform, balance_radius y uv_freeform activados, como en la ruta analítica de la reconstrucción automática. No es una nueva ejecución completa del pipeline. No se usaron datos STEP en el reconocimiento de FFT3D.

| Caso | Regiones FFT3D (planos/cilindros/conos/toroides/B-spline) | Área reconocida | Triángulos pendientes |
|---|---|---:|---:|
| Chasis | 5 / 2 / 0 / 0 / 0 | 100 % | 0 |
| Endurito | 5 / 2 / 0 / 0 / 1 | 55,00 % | 42.593 |
| Reposapiés | 190 / 10 / 0 / 0 / 1 | 49,70 % | 101.014 |

Chasis: las áreas correspondientes a planos y cilindros coinciden con los tipos de ScanRuler en todas las facetas de la asignación por centroide; dos soportes cilíndricos se han dividido en tres caras en el STEP (dos radios exteriores casi idénticos). No es un fallo de reconocimiento en nuestra ruta: la dificultad está en fronteras/ensamblaje. El ensayo anterior documentado en BREP_02927 consiguió 7 caras en Linux por la ruta de celdas, que merece mantenerse y comprobarse en Windows.

Endurito: por correspondencia de centroides al teselado STEP (diagnóstico aproximado), los 66.470 triángulos asignados a toroides son el 90,22 % de la cantidad de triángulos y el 25,4 % de la superficie. FFT3D atribuye aproximadamente el 42,87 % de esa área a B-spline y deja pendiente el 57,13 %. También deja pendiente el 50,54 % del área cilíndrica y el 51,11 % del área cónica; el resto de esta última se atribuye a B-spline. No basta con añadir un toroide: nuestros grupos suaves pueden mezclar soportes diferentes. El selector actual agrupa mediante umbrales de ángulos (gentle 35° y alternativas 15°, 8°, 4° más algunas particiones direccionales), lo que no representa necesariamente una frontera tangencial entre dos primitivas.

Reposapiés: según la misma correspondencia aproximada se identificó correctamente un 73,18 % del área de referencia planar y 29,80 % del área cilíndrica; todos los toroides, conos, esferas y regiones STEP B-spline quedan pendientes (la B-spline producida por nuestro reconocimiento cubre parte de regiones asignadas a cilindros). Las etiquetas de referencia no son verdad geométrica certificada localmente, pero permiten aislar los problemas principales.

### Prueba de viabilidad independiente con regiones conocidas: toroides
Los 7 toroides de Endurito comparten esencialmente el eje Z, con radios menores de 0,91111 a 4,26916 mm y mayores de 25,3 a 27,76916 mm. Se evaluó el radio de la sección meridiana sobre los puntos de los triángulos asignados a cada toroide: el residuo máximo sobre vértices es inferior a 0,000002 mm. Además, se realizó un ajuste independiente a los vértices del STL de cada región asignada, inicialmente por PCA, círculo de la proyección transversal y círculo en el plano radio-altura, seguido de mínimos cuadrados sobre distancia al toroide con centro, dirección y dos radios libres. **No se utilizaron como entrada sus parámetros STEP**, solo la asignación previa de regiones obtenida de la referencia. Los siete ajustes convergieron en 3–5 evaluaciones, con errores máximos de 0,00000119 a 0,00000186 mm. Esto demuestra capacidad de recuperar sus soportes cuando la segmentación es conocida; NO demuestra segmentación automática, reconstrucción de los recortes, ni generalización a toroides parciales o arbitrariamente orientados. La prueba es independiente del motor de producción y usa SciPy solo para experimentar.

## 3. Descubrimiento sobre el recorte: se conserva la topología de entrada
El STEP importado del reposapiés tiene 5.908 aristas: 5.719 rectas, 163 círculos y 26 B-spline. Se compararon los extremos de cada recta con vértices STL usando KD-tree y sus pares de índices con el conjunto de aristas originales. **5.696 de 5.719 rectas (99,60 %) corresponden a aristas del STL original** con extremos a menos de 0,001 mm de vértices originales; de hecho, todos los extremos rectos están a menos de 1e−11 mm de algún vértice original. De 5.046 rectas adyacentes a B-spline, 5.035 corresponden a aristas originales. En Endurito las 42 rectas corresponden a aristas originales; en Chasis 10 de 11. En reposapiés la mediana de longitud de rectas es 0,253 mm y hay 13 aristas (de cualquier tipo) de menos de 0,05 mm.

Todas las B-spline del reposapiés son bicúbicas (grados 3×3). La cara B-spline de mayor área cubre aproximadamente 6.949 mm², emplea una red 15×4 de polos y tiene 280 aristas de contorno; la mediana para las 61 caras B-spline es 141 aristas. Esto ilustra la diferencia entre complejidad de superficies y complejidad de fronteras. El propio STEP incluye 5.908 EDGE_CURVE y 11.816 PCURVE. En chasis, aunque los soportes son todos analíticos, 7 de 18 aristas son B-spline (no hay aristas circulares en la forma importada).

La evidencia es compatible con reutilizar tramos de los contornos de la malla, construyendo caras nuevas sobre soportes continuos con contornos compartidos, y utilizar curvas analíticas/ajustadas cuando corresponde. No demuestra el procedimiento interno de ScanRuler ni cómo sus regiones se detectan. Tampoco significa que debamos conservar miles de microaristas innecesarias: la consolidación de tramos compatibles y la comprobación BOP deben ser objetivos del diseño.

## 4. Decisiones de implementación derivadas, conforme a la arquitectura ya definida
1. Reconocimiento primero: incorporar soportes toroidales nativos a la familia de candidatos; evaluar propuesta y crecimiento regional por evidencia geométrica de vértices, residuo, normales/curvatura y coherencia de vecindad, incluso en uniones tangentes. Clasificar primero la geometría, después los contornos y el BRep. No convertir una banda suave mixta en una única B-spline por defecto. Comparar resultados en familias sintéticas variadas y conjuntos no utilizados para ajustar.
2. Mantener el grafo de fronteras original como evidencia topológica, construir la arista común una vez cuando pueda compartirse; construir curvas 3D y pcurvas compatibles en los soportes sin exigir siempre intersección canónica exacta. Admitir contornos complejos, varios bucles, superficies recortadas y varias caras en el mismo soporte. Consolidar fragmentos cuando sea seguro.
3. Separar recogida de tolerancia geométrica, unión y validación. Las incertidumbres STEP declaradas son distintas entre piezas y los máximos observados tras importar son aproximadamente 39.060, 34 y 141.320 veces nuestro límite actual. No adoptar esos valores como umbrales universales ni relajar BOP; el chasis demuestra que un sólido con tolerancia local inferior a una centésima de milímetro puede ser funcional, y los otros muestran los riesgos de aristas y pcurvas incompatibles. Establecer presupuesto local y medir incertidumbre real, no falsear tolerancias.
4. Banco de evaluación: añadir estos pares como referencia geométrica/regresión, junto con sólidos generados en CAD conocidos y piezas reservadas. Evaluar reconocimiento por tipo y área, desviación, tolerancias, recortes/fronteras, BOP y operaciones booleanas. Medir pasos por separado. No ajustar al nombre de las tres piezas ni exigir 422 caras exactas; preferir una geometría equivalente con topología más operativa.
5. Conservar código y licencia MIT de FFT3D. Aprovechar los métodos establecidos y el SDK de FreeCAD/OCCT; no extraer, copiar o traducir el módulo no público de ScanRuler. Si su autor quiere compartir información o colaboración, consultar por vías autorizadas. No se conoce su motivo para no publicar ese módulo.

**Conclusión:** no es una nueva estrategia ad hoc; las pruebas hacen medibles las prioridades del documento de arquitectura. Antes de declarar una nueva beta, validar reconocimiento y ensamblaje con independencia, y repetir los controles en geometrías no vistas. Los resultados aquí documentados son ensayos de diagnóstico y viabilidad, no funcionalidades implementadas en FFT3D.
