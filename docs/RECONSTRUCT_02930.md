# BETA 0.29.30 — Unificar caras CAD (ReconstructFaces)

**Alcance:** solo se modifica la herramienta de unificación de caras. La conversión de mallas a sólidos, los motores FFD, edición directa de sólidos, edición de mallas y el resto de herramientas conservan el código binariamente idéntico al ZIP 0.29.29. Los cambios fuera de esta herramienta son de versión, traducción y documentación. Las funciones históricas de ajuste, reconstrucción y simplificación siguen disponibles internamente, sin cambiar sus consumidores ni los criterios de los demás motores.

## Flujo de usuario

1. Seleccionar caras de un único sólido, o el sólido completo en el árbol.
2. J, W (Unificar caras CAD). Una sola tolerancia geométrica: 0,1 mm por defecto, ajustable entre 0,001 y 1 mm.
3. Calcular unificación. Se muestran las caras antes y después, la desviación máxima muestreada y diferencia absoluta de volumen. La vista previa muestra el resultado sombreado y sus aristas en cian; si el renderizado de vista previa no es posible, se usa una superposición alámbrica sobre la fuente.
4. Aceptar crea una copia independiente y oculta el original; Cancelar restablece la visibilidad y no crea objetos. Si hay una advertencia BOP admisible, se pide confirmación explícita. El diagnóstico detallado está plegado e incluye exportación del BRep y selección originales.

## Algoritmo y validación

- Se copia el BRep antes de llamar a OCCT, para aislar también las modificaciones internas del núcleo. No se convierte a malla para construir el sólido (la triangulación de visualización solo sirve para dibujarlo).
- Se crea un grafo de incidencia cara-arista. Se protege cualquier arista que no separe dos caras seleccionadas. **OCCT ShapeUpgrade_UnifySameDomain** prueba primero el dominio común con precisión nativa y, si no reduce caras, un margen local moderado. No se exige reducir toda la selección a una única cara; varias regiones disjuntas pueden unificarse simultáneamente. Si un candidato global falla, se intentan regiones conectadas compatibles por separado.
- Si quedan regiones compatibles, se ajustan B-splines utilizando las retículas, ajuste cúbico compacto, nudos y rutas irregulares existentes. Se admiten grupos de hasta 36 celdas y alternativas por parejas. No se aplica una banda de adaptación a caras no seleccionadas. La puerta de entrada a aproximación conserva crestas mayores de 5° y no transforma automáticamente las uniones entre dos tipos analíticos diferentes. Las comprobaciones de continuidad y parametrización internas todavía limitan la cobertura de regiones arbitrarias.
- Cuando aporta una reducción real, las B-splines densas pueden reducir nudos/polos internamente; hasta 12 intentos por operación. Una cara analítica no se sustituye durante esta fase.
- Se aceptan avances parciales. Se verifica cada paso frente al estado inmediatamente anterior y frente a la selección original, evitando acumulación de errores.
- Sólido cerrado, válido, de volumen positivo, una envolvente y característica de Euler conservada. No debe desaparecer una cara no seleccionada: se verifica identidad topológica o correspondencia uno a uno (mismo tipo superficial, contorno compatible y proximidad bidireccional).
- Fidelidad: muestras sobre aristas y dominios UV recortados, incluidos tramos de nudos al tratar B-splines; distancia a caras, en ambas direcciones. El error tiene que permanecer dentro de la tolerancia geométrica elegida. No es una cota certificada de Hausdorff.
- No se exige igualdad booleana o diferencia de volumen cero. La referencia de contraste volumétrico es max(0,1 mm³, área de la zona modificada × tolerancia geométrica). Se informa siempre de la diferencia absoluta. La referencia puede ser mayor que 0,1 mm³ para superficies grandes.
- El margen de cosido es independiente de la tolerancia de forma: en esta herramienta avanza en intentos hasta un margen local limitado por el 10 % de la tolerancia solicitada, 0,01 mm y la escala de aristas (con un alivio de hasta 0,001 mm para escamas diminutas). No se aumentan artificialmente tolerancias de aristas o vértices. Se comprueba que la tolerancia topológica observada no exceda el máximo original o dos veces el margen local.
- BOP se ejecuta siempre. Solo se puede guardar con aviso cuando el informe consta exclusivamente de códigos explícitos InvalidCurveOnSurface y la comprobación topológica básica pasa; las autointersecciones, mezcla de errores críticos y avisos desconocidos se rechazan. La decisión de aceptar el aviso es del usuario. La copia conserva el estado y las advertencias en propiedades. No se garantiza el funcionamiento de las operaciones posteriores sobre un sólido con este aviso.
- Se elimina el antiguo límite de 100 caras seleccionadas y 500 caras/vértices de entrada **solo de esta herramienta**. Ajustes aproximados y reducción de polos tienen un presupuesto de esfuerzo cooperativo (hasta 16 intentos de regiones y unos 60 s entre operaciones; una operación individual nativa puede durar más). No se promete una solución óptima o una única cara para regiones arbitrarias. El sólido sigue limitado a una única envolvente, sin cavidades cerradas separadas, y a objetos sin contenedor padre transformado.

## Pruebas ejecutadas

FreeCAD 1.0.0, OCCT 7.8.1, Linux. Ensayos CAD sintéticos, sin códigos específicos por nombre de pieza. El script `tests/native_reconstruct_02930.py` reproduce la batería con la misma clase CAD y el núcleo de producción, sin FreeCADGui.

| Caso | Caras del sólido antes → después | Resultado |
|---|---:|---|
| Dos caras planas contiguas | 16 → 15 | Dominio común |
| Región plana cóncava en L | 16 → 14 | Dominio común |
| Cuatro parches coplanares | 16 → 13 | Dominio común |
| Dos conjuntos planos disjuntos | 16 → 10 | Ambos grupos |
| Selección mixta con cara sobre otro plano | 16 → 13 | Parcial, se conserva la quinta cara |
| Cubo subdividido | 54 → 6 | Dominio común, sin desviación apreciable |
| Bloque anisótropo, rotado y trasladado | 54 → 6 | Dominio común |
| Caras coplanares NURBS | 16 → 13 | Dominio común |
| Anillo plano con agujero | 16 → 13 | Agujero conservado |
| Anillo completo con cilindros internos y externos | 16 → 4 | Dos caras cilíndricas y dos planas |
| Sólido que supera el límite antiguo de 500 caras | 522 → 521 | Selección local de dos caras |
| B-splines independientes de transición suave | 10 → 9 | Error muestreado 0,007188 mm, ΔV 0,005969 mm³ |
| Variante de B-splines escalada | 10 → 9 | Error 0,006855 mm, ΔV 0,002917 mm³, reducción adicional de polos |

Todos los resultados geométricos de esta tabla son sólidos válidos y pasaron BOP nativo. Se comprobó que la serialización del original permaneciera idéntica. Se rechazaron correctamente la selección diagonal desconectada sin unión, una única cara plana simple, una cresta de 90°, un desplazamiento de 0,15 mm con tolerancia de 0,1 mm y la eliminación de un agujero. Se ensayó la clasificación de avisos BOP con códigos inyectados: se permite solo el aviso previsto y se rechazan mezclas con errores graves o desconocidos. No se ha generado en esta batería una pieza real con dicha advertencia; no se atribuye al ensayo inyectado una validación de interoperabilidad.

`tests/ui_reconstruct_02930.py`: ensayo Qt/Pivy sin escritorio FreeCAD, con el panel real, controles Qt reales, cálculo y geometría de vista previa nativos; documento/vista/diálogo de confirmación simulados. Comprueba control único, ausencia de selector de métodos, selección de sólido completo, invalidación al cambiar tolerancia, restauración de visibilidad al cancelar, y confirmación de advertencia antes de guardar. La integración con FreeCAD 26.3 en Windows debe probarse en el equipo del usuario.

## Límites deliberados

Esta beta no resuelve la conversión STL/BRep, el reconocimiento global de superficies desconocidas, ni la edición paramétrica de cualquier sólido. No altera las herramientas de malla ni otras tolerancias del workbench. El objetivo es que un usuario obtenga, en una sola acción, una unificación útil de las regiones compatibles sin exigir un ajuste perfecto de todo el conjunto.

Regresión de los módulos históricos (OCP en el Python de pruebas): 73 ensayos de reconstrucción, 67 correctos, 5 omitidos por disponibilidad y 1 éxito inesperado bajo un decorador `expectedFailure` en `test_cylinder_nurbs_3x3`. Se repitió ese ensayo sobre el ZIP anterior 0.29.29 y se obtuvo exactamente el mismo éxito inesperado; no es una regresión de esta beta. Otros 11 ensayos históricos de simplificación terminaron correctamente. Los registros de la nueva batería, el ensayo Qt y las regresiones acompañan este documento.
