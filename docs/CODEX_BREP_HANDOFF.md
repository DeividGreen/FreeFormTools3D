> **0.29.8 (chat).** The real twice-scaled funnel has 100% recognized area but its saved report rejects three B-splines for volume; source hash matches MeshKernel2.bms. New optional numerical volume contrast in `freeform_tools_brep_volume.py`, used only on native volume discrepancy for organic mixed BRep. `freeform_tools_brep_compound_trim.py` tries a bounded full-cylinder / planar-halfspace solid fallback, with existing topology, BOP and bidirectional validation. The existing exact source-mesh audit is reused. Toolbar last icon and J,Y. Real FreeCAD bridge and GUI require native testing. Preserve 0.29.7 as validated reference.

> **0.29.7 (desarrollo desde el chat, pendiente de validación FreeCAD).** Base 0.29.6 de Codex. Nuevo `freeform_tools_brep_closed.py`: atlas radial de seis parches para malla cerrada, Euler 2, sin regiones analíticas reconocidas y parametrización radial segura. Se prueban bordes compartidos, desviaciones por correspondencia UV y ángulos de costura. `tests/test_brep_closed_0297.py` incluye pruebas OCP independientes; `tests/native_brep_0297.py` debe ejecutarse con FreeCAD local. No se ha modificado la reconstrucción periódica ni el editor. Pendientes: confirmar esfera real y jaula CAD; segmentación general no radial, G1, recortes compuestos y discrepancia de volumen del embudo escalado. No realizar una auditoría global en cada beta.

# FreeForm Tools 3D — Traspaso para Codex: reconstrucción BRep

> **Estado del 16 de diciembre de 2026.** David validó la 0.29.5. Su ZIP es la referencia estable. La 0.29.6 incorpora parametrización adaptable de bandas y un segundo intento explícito para recortes analíticos compatibles. Se mantiene el protocolo experimental.

**Protocolo experimental para las siguientes betas.** Examinar solo lo necesario, ejecutar pruebas nuevas y regresiones directamente relacionadas, reservar la batería completa para la consolidación y aplazar incidencias ajenas. Actualizar versión, traducciones necesarias y changelog breve. Entregar ZIP en el escritorio y resumen conciso con resultados, cobertura, validación, límites y pruebas manuales. Trabajar localmente sin tocar la instalación, las piezas privadas ni GitHub.

En la 0.29.3 David confirmó conos y esferas, sólidos mixtos, jaula FFD CAD y la corrección del constructor nativo de mallas. En el embudo deformado se recuperó el 47,586 % del área. Persisten limitaciones de recorte diagonal de cilindros y conos. El reconocimiento completo de una pieza no garantiza que sus recortes permitan formar el BRep. Algunas variantes de la empuñadura reconocen planos que después no pueden generarse. La esfera deformada carece de una frontera útil para un parche.

La 0.29.2 superó las pruebas manuales de cilindro con FFD CAD posterior, tubo y poliedro con taladros pasantes y ciegos. En el embudo deformado de 121.041 vértices y 242.082 triángulos recuperó tres planos y tres cilindros, un 18,9 % del área. David midió 0,856 s de análisis y 4,825 s de reconstrucción parcial. La empuñadura dio resultados variables según la subdivisión y en algunas versiones falló la creación de malla. La 0.29.3 reproduce y corrige el caso concreto del NPZ. Sigue pendiente comprobar la cadena desde los originales CAD.

La 0.29.1 superó las pruebas manuales de cubo, jaula FFD CAD posterior, recuperación de cinco planos tras deformar una cara, poliedro con agujeros y anillos de un embudo deformado. En la empuñadura orgánica se recuperó un plano y otro aparente quedó pendiente incluso con 2 mm. David aplazó este caso. Conservar la sencillez del panel.

## Hoja de ruta vigente · Fidelidad, continuidad y utilidad

El objetivo es obtener un nuevo BRep válido, razonablemente fiel a la malla y útil para su edición posterior. Recuperar exactamente el CAD original puede ser imposible. El usuario decidirá qué desviación admite según la función de la pieza. Este criterio se aplicará a las futuras etapas de reconocimiento analítico y reconstrucción de superficies libres.

| Modalidad prevista | Prioridad al comparar reconstrucciones válidas |
|---|---|
| Técnica | Maximizar la precisión dimensional y preservar agujeros, espesores, planos, aristas y superficies funcionales. |
| Orgánica | Favorecer la continuidad, la suavidad, la conexión entre superficies y un número razonable de caras. Admitir una desviación mayor dentro del margen autorizado si mejora la reconstrucción de formas libres o mallas deformadas. |
| Híbrida | Proteger las regiones funcionales con tolerancias estrictas y permitir mayor flexibilidad en las orgánicas. Comprobar los límites compartidos para que el suavizado respete las zonas protegidas. |

### Criterios de aceptación y diagnóstico

- **Aproximación geométrica.** El usuario fijará la desviación admisible en milímetros. En modo híbrido se evaluará cada zona según su tolerancia. Un buen promedio global no compensará un exceso local en una superficie funcional.
- **Cosido y validez topológica.** Mantener independientes las tolerancias internas del núcleo CAD. Aumentar el margen de aproximación no autoriza a disimular huecos, cruces ni uniones defectuosas. Un sólido deberá superar las comprobaciones de cierre, orientación, validez y BOP en cualquier modalidad.
- **Elección del resultado.** Entre candidatos que respeten las tolerancias aplicables, valorar la cobertura, la continuidad y la facilidad de edición según la modalidad. En una zona orgánica puede resultar preferible una superficie suave con menos caras aunque otra tenga menor error puntual. Revisar los umbrales dimensionales y de variación de volumen de la etapa planar antes de trasladarlos a otras modalidades.
- **Información al usuario.** Mostrar la tolerancia autorizada y la desviación conseguida, global y por región cuando corresponda. Informar del máximo y RMS en ambos sentidos, cobertura, número de caras y zonas pendientes. Distinguir estimaciones por muestreo de cotas certificadas y explicar cualquier rechazo.

Estas modalidades forman parte de la planificación futura. La 0.29.4 conserva un panel único, la selección de familias de superficies y la compensación opcional del radio cilíndrico. La casilla experimental de ajuste libre se inicia desactivada. Al activarla, la tolerancia orgánica inicial es de 0,1 mm. Distinguir siempre vértices, interior de facetas y muestreo bidireccional final.

### Siguiente etapa propuesta

Partir de los discos proyectables de cuatro lados ya implementados. Estudiar límites curvos compartidos, parches con dos contornos y segmentación en varios dominios compatibles. Medir continuidad en uniones y preservar las zonas analíticas funcionales. Mantener el rechazo de parametrizaciones plegadas y las comprobaciones nativas. La biblioteca local de piezas de prueba debe permanecer fuera del ZIP. Aplazar combinaciones analíticas infrecuentes.

---

**Traspaso original conservado como referencia histórica**

## Contexto y objetivo
Proyecto Python para FreeCAD (usuario prueba en Windows, FreeCAD 26.3.0). MIT, UI ES/EN. La versión pública 0.26.24 beta permanece independiente; esta carpeta experimental 0.28.13 contiene motores CAD y de mallas. Confirmar con David si 0.28.13 ha sido validada antes de iniciar. Si no, usar como referencia estable la 0.28.12 y no cambiar su comportamiento. No tocar el main público, publicar, instalar dependencias globales ni alterar archivos externos sin autorización. Trabajar en una copia local o rama experimental. No suponer que Codex conoce la conversación anterior.

La meta es ingeniería inversa: de una malla STL cerrada o de una malla editada por nuestro workbench a un BRep de superficies continuas, analíticas cuando sea posible y libres cuando sea necesario, con tolerancias medibles. No basta Part.makeShapeFromMesh seguido de makeSolid, porque conserva una cara por triángulo. No prometer recuperar exactamente la información CAD perdida. El original debe conservarse. La salida deberá distinguir claramente sólidos válidos, superficies parciales y casos no reconstruidos; no ocultar fallos mediante una conversión triangulada presentada como reconstrucción.

## Inventario relevante
- freeform_tools_mesh_cad.py: extracción y validación nativa de mallas; freeform_tools_mesh_ffd.py: malla indexada, límite experimental 300k triángulos, comprobaciones de cierre/orientación/volumen; freeform_tools_mesh_exact.py: auditoría de candidatos señalados, no certificado exhaustivo.
- freeform_tools_mesh_edit.py: editor directo, selección, transformaciones, simetría, secciones, suavizado y refinamiento. Mantener intacto salvo integración estrictamente necesaria. Los paneles y selección ya están probados por el usuario en 0.28.12. freeform_tools_mesh_direct_adaptive.py es la adición de 0.28.13.
- freeform_tools_reconstruct.py y reconstruct_core/grid/irregular/neighbors/volume/diagnostic: reconstrucción/unificación del motor CAD existente; inspeccionar antes de reutilizar, no confundir sus hipótesis con las de una malla STL arbitraria. freeform_tools_workbench.py registra comandos. Resources/translations/en.json y docs/LIMITATIONS.md deben mantenerse coherentes.
- tests/test_mesh*.py y tests/test_reconstruct*.py. La 0.28.13 ha superado 239 pruebas de mallas con NumPy/SciPy opcional en el entorno de este chat; las pruebas del panel aquí son dobles, no FreeCAD real. Ejecutar nuevamente las relevantes en el entorno local y comprobar si FreeCAD/FreeCADCmd y sus módulos Part/Mesh están disponibles.

## Estrategia incremental propuesta
1. Auditoría del código y prueba de referencia: inventariar capacidades OCCT/FreeCAD reales. Diseñar un núcleo de segmentación independiente de GUI, con regiones conectadas, ajuste robusto y tolerancia explícita en mm. Evitar clasificar regiones solo por normal local: impedir propagación sobre curvaturas o entre superficies próximas. Analizar una malla de cubo, prisma, cilindro y tubo; mostrar cobertura, tipos de región, errores de ajuste, límites y tiempos. Primera beta: planos y contornos, incluidos agujeros. Generar un sólido solo cuando sea posible cerrar/coser con validez y tolerancia verificadas. Si no, entregar diagnóstico o superficies parciales con etiquetado claro. No inventar resultados de FreeCAD.
2. Ajuste de cilindros, conos, esferas; evaluación de regiones con cobertura parcial, periodicidad, costuras y degeneraciones. Priorizar piezas funcionales, cilindros huecos, agujeros pasantes y uniones entre superficies. Comparar candidatos analíticos según residual y cobertura, no solo el menor error de los puntos.
3. Superficies libres: experimentar con aproximación B-spline/NURBS por regiones, parametrización robusta y resolución adaptativa; evitar convertir cada triángulo en una cara. Límites compartidos y curvas de recorte, continuidad de posición y tangencial cuando proceda.
4. Topología/cosido: compartir límites, construir wires y agujeros, coser caras, orientar, validar BRep con Part/OCCT; comprobar sólido cerrado válido y tolerancia. Medir desviación bidireccional mediante muestreo de caras y aristas (diferenciar error de ajuste de vértices, error muestreado de superficie y cota rigurosa), volumen y número de caras. Rechazar desviaciones excesivas, cruces, huecos o sólidos falsos. Mantener un informe de regiones no recuperadas.
5. Consolidar UI simple, previsualización/diagnóstico, opciones esenciales (tolerancia, tipo de reconstrucción si necesario), conservar original, resultado independiente, ES/EN. Añadir regresiones y documentación; optimizar después de demostrar robustez. No abrir simultáneamente otros desarrollos (Bend, simplificación, secciones oblicuas).

## Casos de prueba
Primero sintéticos conocidos con referencia CAD y teselaciones de densidades distintas: cubo, prisma, bloque con agujero, cilindro macizo y tubo hueco; esfera y cono para etapas siguientes. Después empuñadura, guardapolvos, goma de carburador y STL orgánicos que David puede aportar. El actual Tubo conexión.FCStd tiene un caso conocido de autointersecciones introducidas por su teselación; no asumir que es referencia válida ni dedicar toda la arquitectura a repararlo. Usar geometrías válidas para reconstrucción y diagnosticar las inválidas aparte. Separar tests de núcleo matemático, OCCT real y GUI.

## Primera tarea concreta para Codex
Lee el repositorio y este documento. Ejecuta las pruebas de referencia que puedas. A continuación implementa una primera beta experimental pequeña (propuesta 0.29.1) centrada en reconocimiento de regiones planas y reconstrucción BRep planar con contornos y agujeros, con diagnóstico honesto de las zonas no reconstruibles. Si hay cilindros u otras regiones curvas, no las presentes como planos ni como reconstrucción completa. Prepara la arquitectura para superficies analíticas y orgánicas, sin reescribir los motores existentes. No intentes completar toda la hoja de ruta de una sola vez. Entrega cambios, pruebas reproducibles con resultados reales, limitaciones, instrucciones para probar en FreeCAD y un ZIP instalable completo cuando proceda. No publiques ni cambies main. Si no existe FreeCAD/OCCT en el entorno local, separa las pruebas matemáticas de las que quedan pendientes y no afirmes haber probado la aplicación.
