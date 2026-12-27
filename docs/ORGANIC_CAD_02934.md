# Beta 0.29.34 — Recuperación UV y cosido orgánico alternativo
21/12/2026. Base congelada 0.29.33. No modifica la ruta STL/BRep, malla, unificación, UI, motor directo ni la política de avisos BOP. Los cuatro FCStd del usuario quedan fuera del paquete.

## Diagnóstico y solución
- Contornos: se conserva la reconstrucción ordinaria y la reparación nativa anterior. Si falla, se convierten las curvas paramétricas recortadas en B-spline 2D y se reconcilian extremos adyacentes antes de desplegarlas sobre la superficie de destino. Límite físico de 0,005 mm, comprobación de longitud por arista y cobertura bidireccional; sin puentes. Si una cara recortada es inválida, se ensaya reparación nativa de una copia y se comprueba número de hilos/aristas y cobertura individual de hilos. Sigue la validación del ajuste al campo de la beta anterior.
- Cosido: la regla conservadora global del motor anterior queda intacta. Solo si fracasa el cosido orgánico, se ensayan márgenes limitados (hasta 0,005 mm), verificando validez básica, BOP, recuento de caras/aristas/vértices y Euler respecto a la preparación exacta, cobertura bidireccional de la envolvente y correspondencia muestreada uno a uno de las aristas con el campo (incluidas las muy cortas). Esta es una comprobación geométrica y topológica conservadora, no una prueba formal de todas las incidencias. Se informa el margen y la desviación medida, sin imponer tolerancias almacenadas. Se conserva el original si no supera controles.
- Patín: tres caras del BRep original tienen discrepancias de pcurves de 1,23690 mm y cuatro vértices tolerancias de 1,24927 mm. No se aumenta el límite para forzarlo. Investigar fronteras 3D compartidas/reconstrucción local de soporte y recorte.

## Pruebas sobre BRep guardado (sin recalcular historiales)
FreeCAD 1.0, OCCT 7.8.1 Linux. No equivale a FreeCAD 26.3 de Windows. Jaula 3×3×3; cada ensayo mueve un nodo desde la jaula original, en mm. En corazón es una referencia de un nodo, no reproducción de la edición proporcional o de todos los movimientos previos.
| Caso/objeto | Nodo / delta | 0.29.33 | 0.29.34 | Error de ajuste muestreado mm | Margen de cosido mm |
|---|---|---|---|---:|---:|
| Trapezoidal / VT3DLocalFace006 | 7 / (-3.669,0,0) | falla Face8 Plane | válido 13→13 | 0.00655895 | 0.005 |
| Pipa Montesa / Fillet004 | 4 / (0,0,-11.9678) | falla Face1 Cylinder | válido 15→33 | 0.01247851 | 0.005 |
| Corazón / Pocket003 | 1 / (-11.8354,0,0) | válido 13→22 | válido 13→22 | 0.00155053 | 0.001 |
| Patín / Chamfer | 19 / (0,0,-9.5045) | falla Face14 Cylinder | bloqueo de recorte grande no resuelto; no ejecución completa nueva | — | — |

Trapezoidal: 16 vértices y 28 aristas antes/después, arista mínima 5,87424e-6→5,87396e-6 mm. Desviación del cosido 0,000663783 mm. Montesa: 33 regiones tras abrir costuras; 47 vértices, 86 aristas; desviación del cosido 0,000956896 mm. En ambos Euler y recuentos se mantienen respecto a preparación exacta. Avisos BOP InvalidCurveOnSurface en los tres resultados, no BOP limpio. Reabiertos como BRep, todos superaron un corte de una pequeña franja con caja, sólido válido único y volumen reducido; no garantiza otras booleanas ni STEP. La entrada no fue modificada. Selección de la cara anular de Montesa funcionó en el adaptador Linux original; no reproducido el segundo aviso de Windows, por tanto no se afirma corregido.

## Regresión
- tests/native_organic_02933.py completado con éxito (reparación de hilo, rechazo de separación grande, fallback, fillet, loft, esfera recortada, cono perforado, BOP C0 y edición individual).
- tests/native_organic_02934.py: dos separaciones UV sintéticas de 0,0002 y 0,004 mm y rechazo de 1,2 mm.
- test_organic_02933, test_cage, test_cage_general, test_general_edit: 50 tests, 26 aprobados, 24 omitidos por entorno GUI/dependencias.
- No se ejecutó toda la batería de malla ni se ensayó la interfaz Windows. Los nuevos cambios solo se invocan como recuperación orgánica CAD. Queda por investigar correspondencia de incidencias más exhaustiva sin bloquear casos válidos, el patín y la prueba real en escritorio.

## Prioridad siguiente
Confirmar manualmente las cuatro piezas, encadenamiento y herramientas de edición proporcional. No avanzar a publicación estable hasta verificar. No cambiar el motor de reconstrucción de mallas por estos casos CAD.
