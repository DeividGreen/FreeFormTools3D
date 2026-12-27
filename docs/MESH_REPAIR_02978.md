# BETA 0.29.78 — Contornos espaciales y preparación de envolventes

Base: 0.29.77. Los motores de reconocimiento/reconstrucción BRep y el resto de herramientas se conservan. No contiene archivos STL del usuario, ni código específico para sus nombres, coordenadas, escalas, densidades o geometrías. No se añade dependencia; OpenSCAD y Manifold siguen siendo alternativas opcionales preexistentes.

## Auditoría de los nuevos casos (sin modificación de los originales)

| Caso | Diagnóstico de la fuente | Resultado comprobado |
|---|---|---|
| Tapón horquilla | 47.020 facetas, una componente, dos contornos espaciales de 167 aristas. Sin autointersecciones detectadas en origen. El cierre nativo no añade nada. | Cierre de ambos contornos, +330 facetas, ninguna retirada, 47.350 finales. Topología independiente limpia; comprobación FreeCAD y segunda opinión exacta de las facetas marcadas; auditoría local de los parches y auditoría exacta global completa de 1.358.265 pares, sin contactos indebidos. |
| Torreta palanca freno dirección 2 | 87.020 facetas, 2 componentes (86.372 + 648), 8 aristas abiertas y penetración entre envolventes. | Se cierra primero la envolvente de 86.372 facetas por soldadura de costura. Ambas envolventes pasan auditoría exacta global. FreeCAD Mesh.unite produce 3 componentes y 104 aristas abiertas (rechazado). OpenSCAD CGAL preexistente: 87.028 facetas, topología limpia, auditoría global completa 651.386 pares, validación FreeCAD. Desviación máxima muestreada 0,000000904 mm, no error máximo certificado. |
| Palanca freno 3 | 121.428 facetas, 2 componentes cerradas. El diagnóstico global muestra intersecciones entre ellas; la auditoría individual de la mayor confirma además un contacto indebido interno. | Pendiente. No basta reparar la unión: hay que obtener una envolvente individual admisible antes de aplicar la booleana. |
| Tubo con logo reparado | 190.739 facetas, 9 componentes, 695 aristas abiertas, 33 grupos de borde. La mayor contiene 190.723 facetas y 667 aristas abiertas; las otras 8 contienen 16 facetas en total. | Pendiente. No se eliminan fragmentos solo por tamaño: pueden pertenecer a la superficie del logo. Es un problema de reconstrucción de costuras y regiones ausentes, no simplemente una unión de volúmenes cerrados. |

## Implementación general

- Para un borde simple no plano que los algoritmos existentes no cierran: programación dinámica sobre el orden cíclico de los vértices, minimización de área triangular acumulada, segunda propuesta con regularización de longitud proporcional al muestreo local. No requiere una proyección plana, no inventa vértices ni mueve los originales. No garantiza que la superficie mínima represente el diseño ausente; se acepta solo con procedencia de borde, conservación de caras, disco topológico, ausencia de contactos indebidos y controles del reparador existente. No se activa en bordes planos; no resuelve bordes ramificados ni superficies desconocidas con agujeros internos. Presupuesto de memoria y tiempo para O(n²) memoria y O(n³) aritmética. Primero se conservan los cierres de la .77.
- Para envolventes múltiples con defectos topológicos: separar por conectividad de arista, preparar cada una por el reparador progresivo y después ejecutar la unión ya existente sobre las envolventes completas. No se modifican los criterios de aceptación de la unión. No se convierte una cavidad negativa en sólido, no se fusionan cuerpos separados ni se elimina un cuerpo que no se pudo cerrar. Si el algoritmo de unión no entrega una malla válida completa, el original se conserva. Los costes de las auditorías y de los motores opcionales permanecen.
- Cancelación cooperativa y estado del panel conservados; no se garantiza interrumpir una operación nativa indivisible.

## Pruebas independientes

Linux, FreeCAD 1.0, NumPy; pruebas nativas headless, no GUI Windows 26.3.0.
- tests/test_mesh_spatial_cap_02978.py: prismas de borde espacial ondulado, 9/32/89 vértices, tres escalas y rotación/traslación; auditoría global completa, conservación de todas las facetas originales; rechazo de colinealidad e intersección y respeto de la ruta planar.
- tests/native_mesh_repair_02978.py: tres prismas espaciales, unión de cuerpos penetrantes con una envolvente abierta a tres escalas, negativa de unión a cuerpos separados.
- tests/native_mesh_repair_02977.py: regresión de 16 casos + 10 variantes de la .77; sin regresiones detectadas en este banco.
- 52 tests unitarios seleccionados entre inspección, reparación, unión, progresivo, cierre espacial y localización. No es validación de toda la suite del workbench.

## Próxima limitación estructural

La reparación de una mezcla de intersecciones internas, fragmentos abiertos y caras coincidentes necesita un motor de reconstrucción de la envolvente exterior o de cosido de costuras con clasificación de material. Una booleana de sólidos cerrados no resuelve esa clase por sí misma. No se incluye remallado volumétrico general ni se promete reconstruir todos los logos. Se preserva el flujo ligero y las restantes capacidades del workbench.
