# 0.28.10 — Sección real con previsualización / Live section preview

## Español

1. Seleccionar una malla cerrada y abrir **Editar elementos de malla**.
2. En modo **Aristas** o **Vértices**, elegir **Anillo / contorno** y **Insertar sección real…**.
3. Elegir el plano XY, XZ o YZ. El valor inicial es la coordenada media de la selección existente, o el punto medio de los límites de la malla en ese eje si no hay selección. No es una altura relativa a la mitad de la pieza: es la coordenada absoluta del plano en el sistema de trabajo de la malla. El panel indica también la distancia desde el mínimo.
4. El marco azul claro representa el plano; las líneas amarillas representan los contornos reales de la intersección. Desplazar el plano con el deslizador, el tirador de color situado en una esquina del marco o el campo numérico. Si el tirador está alineado con la vista, girar la cámara o usar el deslizador. No se modifica la malla durante la previsualización. El panel de edición normal se oculta temporalmente.
5. **Insertar sección** crea los anillos reales, si pasan los controles; **Cancelar sección** o Ctrl+Z durante la previsualización la cierran sin insertar. El OK general del editor exige primero insertar o cancelar. Tras insertar, Ctrl+Z recupera la topología previa. La inserción conserva la forma y no separa la pieza.
6. Se informa del número de segmentos, nuevos vértices y triángulos. La previsualización no equivale a certificar la malla final: se conserva la validación nativa al insertar. Si el plano pasa demasiado cerca de un vértice, no produce contornos cerrados inequívocos o excede el presupuesto, desplazarlo ligeramente. Solo planos paralelos a los ejes globales, como en 0.28.9.

## English

Open direct mesh edit on a closed mesh, choose Ring / contour and Insert actual section. The temporary panel shows the actual plane intersections (yellow) and plane frame (light blue). Change axis and absolute coordinate using the numeric field, slider or viewport normal handle. The initial coordinate is the selected vertices' mean, or the midpoint of the mesh bounds. The displayed distance from the minimum helps locate the section. Orbit the view or use the slider if the handle is parallel to the view direction. Insert explicitly to apply the validated topology change, or cancel to leave the mesh untouched. Ctrl+Z while previewing cancels the preview; after insertion it restores the prior topology. Final native validation remains required.

The preview engine, matching inserted sections, and mocked viewport event dispatch have automated tests. Real FreeCAD GUI validation is pending.
