# Jaula CAD: grupos rígidos móviles — 0.29.57

La BETA 0.29.56 queda validada en prueba breve de David: no reaparecen
los errores UTF-8. Bend queda congelada; el estudio de autointersecciones
de mallas sigue pendiente.

## Uso

1. Abrir la jaula FFD en modo Sólido CAD (BRep).
2. Elegir Grupos rígidos móviles en el selector de protección.
3. Activar la selección de elementos en el visor y seleccionar con Ctrl
   las caras/aristas/vértices de una región. Pulsar Añadir grupo.
4. Repetir para cada región independiente. Para una brida, incluir
   cara frontal, trasera y lateral que se quieran conservar como unidad.
   La lista admite grupos separados por punto y coma:
   Face1 Face2; Face3 Face4. Aplicar lista si se edita manualmente.
5. Ajustar Transición suave si es necesario y deformar la jaula como
   siempre. Los contornos de los grupos tienen colores propios y siguen
   el campo en la vista previa.
6. Calcular vista CAD y validar; aceptar el resultado.

La modalidad Elementos fijos (XYZ) conserva el comportamiento anterior.
Por ahora no se mezclan las dos modalidades en una misma jaula; al
cambiar entre ellas se conserva la configuración escrita en la sesión
y al guardar se persiste la modalidad activa. En una jaula reeditada se
usan los identificadores del BRep base; las jaulas nuevas permiten
seleccionar directamente en el visor como antes.

## Geometría

Se usa el campo Bernstein vigente. Cada grupo posee una envolvente
conservadora en coordenadas globales que incluye sus elementos. Se
obtiene la traslación en el centro y la rotación propia del gradiente
local del campo por descomposición polar; no se transfiere el
estiramiento. Una transición C2 pondera el campo original y el rígido.
Las envolventes que se tocan o se intersectan se unen automáticamente;
en el resto, incluso con bandas de transición solapadas, cada núcleo
conserva su transformación. Una envolvente puede proteger más zona de
la deseada, especialmente con geometría inclinada o cóncava: preferir
grupos espacialmente compactos. Es una primera aproximación general,
no una segmentación exacta del volumen ni una simulación física.

Se reutiliza el ajuste orgánico CAD. Para las caras dentro de una
envolvente se intenta conservar el soporte y recorte nativos mediante
una transformación rígida de la cara; el resto se ajusta al campo común.
La recuperación opcional aprovecha las estrategias locales de Bend sin
alterar ese motor ni el camino habitual de FFD. Si la reconstrucción
orgánica falla se mantiene el fallback reticular. El resultado debe
superar la validación habitual de sólidos. El error muestreado de las
zonas rígidas se muestra como diagnóstico; no se exige igualdad exacta
de volumen, perímetro, área ni una nueva tolerancia nanométrica.

## Pruebas

- 66 pruebas unitarias: 40 ejecutadas correctamente, 26 omitidas por
  ausencia de OCP. Incluyen rigidez, rotaciones independientes, bandas
  superpuestas, unión de envolventes, campo lejano y pruebas previas.
- FreeCAD nativo Linux: prisma, tubo hueco y tubo con dos bridas.
  Tres resultados cerrados y válidos, con desviaciones muestreadas
  despreciables en las zonas rígidas para estos casos. Los dos tubos
  muestran avisos BOP de curvas sobre superficies; no se silencian.
  Se comprobó recomputación de un objeto CageProxy con dos grupos.
- Qt offscreen: selección de grupos, alternancia de modalidades,
  rechazo de elemento inexistente y limpieza. Prueba anterior de
  manipuladores CAD y mallas correcta.
- Pendiente validar en FreeCAD Windows, geometrías previamente
  flexionadas, transformaciones acusadas y guardar/reabrir documentos.

Mallas, Bend, edición UV y reconstrucción malla a BRep no se modifican.
