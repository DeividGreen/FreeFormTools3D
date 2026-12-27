# Experimental mesh FFD — 0.27.1 / Jaula FFD de mallas

## Español

1. Selecciona un sólido CAD o una malla STL cerrada en el árbol.
2. Ejecuta la misma jaula FFD (J, K). Para CAD, elige **Malla poligonal (experimental)**; la opción **Sólido CAD (BRep)** conserva el flujo anterior. Para STL se selecciona automáticamente el modo malla.
3. Para CAD, acepta inicialmente 0,05 mm de deflexión lineal. La longitud máxima objetivo de arista propuesta es la diagonal de la caja / 24; controla la resolución del campo de deformación, no recupera curvatura perdida al triangular. 0 desactiva la subdivisión. Aumenta la longitud si se supera el límite de 300 000 triángulos.
4. Mueve, gira o escala nodos o capas. La previsualización sombreada es temporal; puedes mostrar el original desactivándola. Valida la malla y acepta para crear un objeto Mesh::Feature independiente. El original se oculta pero no se elimina. Cancelar restaura la visibilidad.
5. Selecciona el nuevo objeto y repite J, K para encadenar otra jaula. Exporta el objeto seleccionado a STL con Archivo > Exportar.

Controles: cierre, orientación, degeneraciones y volumen; cribado numérico del Jacobiano de la jaula y comprobaciones nativas FreeCAD de no-manifold y autointersección al aceptar. No son garantía de imprimibilidad. No rellena agujeros, no remalla ni suaviza automáticamente. Solo elimina facetas numéricamente colapsadas si la malla restante pasa las comprobaciones. No se conservan superficies matemáticas en modo malla; tampoco se reeditan los nodos de una etapa ya aceptada ni se admiten restricciones CAD por subelementos. Las mallas abiertas, muy densas o con errores pueden rechazarse. El límite es experimental. La rama pública no ha sido modificada.

## English

Select a CAD solid or a closed STL mesh and run the existing FFD cage (J, K). For CAD select **Polygon mesh (experimental)** and initially use the 0.05 mm linear deflection and suggested maximum edge length. Mesh input skips CAD tessellation. Move, rotate or scale cage nodes or layers; validate the shaded mesh preview and accept to create an independent Mesh::Feature. The source remains in the document. Repeat J, K on the result for successive cages; export it as STL through File > Export.

Subdivision splits shared long edges without smoothing. The maximum edge target controls deformation resolution, not the original tessellation approximation. A value of 0 disables subdivision. Experimental ceiling: 300,000 triangles. Closed, consistently oriented meshes are required; native checks and a sampled Jacobian screen are performed at acceptance, but printability is not guaranteed. No automatic hole filling, CAD reconstruction, persistent editable cage history or CAD subelement restrictions in mesh mode. The public 0.26.24 release is unchanged. FreeCAD GUI integration needs validation on a real installation.

## 0.27.2 — Validación / Validation

Tras un rechazo nativo se identifica cada comprobación y se verifica la malla de referencia sin deformar. Si la casilla de reintento está activa (por defecto), se intenta subdividir de forma conforme o volver a triangular el CAD con otros parámetros. La caja FFD y sus nodos no cambian. Incluso con longitud 0 el reintento puede aumentar la resolución; desmarca la casilla para impedirlo. Solo se acepta un candidato que supere los controles matemáticos y nativos tanto antes como después de deformar. Consulta Vista de informe para los detalles de cada intento. No se reparan ni se omiten autointersecciones.

After a native rejection, each failed check and the unmodified reference mesh are diagnosed separately. With retry enabled (default), conforming refinement or alternative CAD tessellation is attempted with the same reference cage and controls. This may increase resolution even with edge length 0; disable the checkbox to keep the chosen resolution. Every candidate must pass mathematical and native checks before and after deformation. See Report View for details. No self-intersection check is bypassed.

## 0.27.3 — Diagnóstico localizado / Local diagnostics

Las triangulaciones CAD se generan desde una copia limpia de la teselación previa. Si FreeCAD detecta autointersecciones, se registran los índices de facetas y, cuando se pueden identificar por sus coordenadas, la región XYZ. Si la referencia es válida, se subdividen localmente las facetas afectadas y se recalcula la misma jaula. En la 0.27.3 se probaban también los malladores alternativos Mefisto/Netgen; desde la 0.27.5 no se invocan automáticamente. No se garantiza la reparación ni se omite el validador nativo. Si el fallo persiste, usa **Guardar diagnóstico de malla** antes de cancelar: el archivo NPZ contiene coordenadas de la referencia y el resultado, triángulos, jaula e índices de facetas, no crea un objeto inválido. Comparte únicamente si puedes compartir la geometría.

CAD tessellation starts from a cleaned shape copy. Intersection facet IDs and mapped XYZ regions are logged when available. If the reference passes, localized conforming refinement can retry the same deformation. Alternative native mesh generators were attempted in 0.27.3; since 0.27.5 they are no longer called automatically. No native validation is bypassed. If a failure persists, use **Save mesh diagnostic** before cancelling; the NPZ contains the geometry and cage data, so share only if permitted. No invalid document object is created.

## 0.27.5 — experimental second opinion

The optional exact-audit checkbox is off by default. If enabled, a native self-intersection warning alone may be resolved by exact checks on the actual native mesh coordinates: every reported facet is checked against every triangle with an overlapping AABB. Shared topological contacts are allowed, additional contact is rejected. This relies on the native report to identify suspect facets and is not an independent exhaustive audit of the entire mesh. Incomplete reports, budget exhaustion and any other native validation failure remain blocking. The report and FFT3DValidation property preserve the discrepancy.

La casilla de contraste exacto está desactivada por defecto. Si se activa, solo se permite resolver un aviso de autointersección aislado tras contrastar todas las facetas señaladas con sus vecinas por caja envolvente, en las coordenadas reales de la malla nativa. No constituye una auditoría independiente exhaustiva de toda la malla. El informe y la propiedad FFT3DValidation conservan la discrepancia.

Automatic Mefisto/Netgen retries are disabled in this build. Up to four retry candidates are attempted, subject to a soft 25-second budget between attempts; a native operation can still block. For fine CAD inputs, retry may use 0.05 mm deflection, explicitly reported.

### 0.27.5
If a CAD reference mesh fails validation, automatic recovery first tests a finer chordal approximation (0.01 mm / 0.5 rad, if the original was coarser). Diagnostics include native coordinates/topology for rejected meshes, exact audit results and whether the secondary audit and retries were enabled. An exact audit of reported facets is not a full independent global intersection check.

### 0.27.6

La triangulación CAD permite elegir también la deflexión angular (0,25 rad por defecto). Prueba 0,02 mm / 0,50 rad si la referencia tiene cruces; una longitud objetivo de 0 desactiva la subdivisión adicional. El reintento automático puede ensayar la triangulación CAD sin subdividir si solo la subdivisión supera el límite; lo indica en el resultado. No se aumenta el límite de 300.000 triángulos ni se omite la validación.

CAD setup also allows angular deflection (default 0.25 rad). Try 0.02 mm / 0.50 rad for reference intersections; target edge 0 disables additional subdivision. Automatic recovery may retry the base CAD mesh without subdivision when only subdivision exceeds the budget, with explicit reporting. The 300,000 triangle limit and validation checks remain unchanged.


### 0.27.7 — Adaptive refinement / Refinamiento adaptativo

Enable **Adaptive deformation refinement (experimental)** in the mesh cage panel before Validate/OK. Default tolerance is 0.02 mm; this is a sampled deviation from the continuous FFD, not a guaranteed global geometric error. Refinement occurs at validation, not during dragging. All shared edges are split conformingly, without smoothing the reference surface. If the triangle limit or pass limit is reached, the operation is rejected; increase tolerance or reduce initial density. Native and optional exact validation remain unchanged. This option cannot repair an intersecting source triangulation.

Activa **Refinamiento adaptativo según deformación (experimental)** antes de Validar/Aceptar. Tolerancia inicial 0,02 mm; es un error muestreado respecto al campo FFD, no una cota global garantizada. Se subdivide al validar, no durante el arrastre. No se suaviza la superficie de partida. Si se alcanza el límite de triángulos o iteraciones, aumenta la tolerancia o reduce la densidad inicial. No repara autointersecciones de partida.

### 0.27.8 — Progressive local recovery / Recuperación localizada progresiva

With automatic recovery enabled and a validated reference, up to three successive local refinements use the newly reported intersection facets after each attempt. Both reference and output are checked again. The existing limit of four total retry candidates and soft time budget apply. Native operations cannot be interrupted. If adaptive refinement is enabled, the optional **Prioritize detail within the budget (experimental)** checkbox permits an unmet target tolerance, prioritizing the largest sampled errors without exceeding 300,000 triangles. The actual error is reported; geometric validation remains mandatory. This option is off by default. Diagnostics also record the adaptive tolerance, best-effort option and last validation error.

Con recuperación automática activada y referencia validada, se prueban hasta tres refinamientos locales sucesivos utilizando las nuevas facetas señaladas en cada intento. Se valida de nuevo la referencia y el resultado. Se conserva el máximo de cuatro reintentos totales y el presupuesto temporal no estricto; no se interrumpen llamadas nativas. Con refinamiento adaptativo, **Priorizar detalle dentro del presupuesto (experimental)** permite que no se alcance la tolerancia objetivo, priorizando los mayores errores muestreados sin superar 300.000 triángulos. Se informa del error real muestreado y se mantiene la validación geométrica obligatoria. Está desactivada por defecto. Los diagnósticos incluyen la tolerancia adaptativa, esta opción y el último error de validación.

### 0.27.9 — Validación automática / Automatic validation

Los tres parámetros iniciales de mallado CAD permanecen configurables. Por defecto la jaula prueba primero la resolución solicitada, contrasta avisos nativos de autointersección y, si detecta cruces, prioriza el refinamiento de las parejas realmente intersectadas. El refinamiento adaptativo (objetivo muestreado 0,02 mm, limitado por presupuesto) se reserva para recuperación. El motor puede ensayar otra triangulación CAD si falla la referencia; registra sus parámetros y no acepta cruces confirmados. La casilla **Ajustes manuales de validación (avanzados)** muestra los controles anteriores. La auditoría exacta se limita a facetas señaladas y sus vecinos por caja envolvente; no constituye una certificación exhaustiva independiente. El límite de 300.000 triángulos y el presupuesto temporal no estricto se conservan.

The three initial CAD meshing parameters remain configurable. The default automatic policy tries the requested resolution first, contrasts native intersection warnings, prioritizes confirmed intersection pairs and reserves adaptive refinement (sampled 0.02 mm target, best effort within budget) for recovery. A CAD reference failure may trigger another tessellation. **Manual validation settings (advanced)** exposes the previous controls. Exact auditing covers reported facets and their overlapping AABB neighbors, not an exhaustive independent global certificate. The 300,000 triangle limit and soft time budget remain.
