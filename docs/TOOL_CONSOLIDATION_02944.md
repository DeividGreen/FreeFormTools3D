# BETA 0.29.44 — Simplificación de comandos

22/12/2026. David ha validado los tiradores de 0.29.43 y da por cerrada
la evolución de Suavizado de aristas. Con los motores CAD generales
mejorados, propone retirar dos herramientas específicas y consolidar
el acceso duplicado a la reparación de mallas.

## Interfaz
- Retirar del menú, barra de herramientas y registro de comandos:
  Editar secciones circulares de tubo (J,H), Editar taladro cilíndrico
  pasante (J,D), Inspeccionar y reparar malla (incluido el antiguo alias).
  Los comandos restantes mantienen sus identificadores y atajos.
- Los cilindros y tubos ordinarios ya no se desvían automáticamente al
  editor específico al invocar Mover/Girar/Escalar, Extruir o Subdividir.
  Se entregan a las rutas generales de CAD existentes; esto no equivale
  a garantizar que todas las operaciones especiales sean reproducibles.
- Conservar las clases, módulos, iconos y proxies anteriores. En objetos
  paramétricos de tubo creados en betas anteriores se conserva el
  despacho específico por los comandos generales que ya lo soportaban.
  No se modifica la geometría ni los documentos guardados.
- Reconstruir malla a BRep (J,Y): el botón Inspeccionar y reparar malla
  está disponible desde la apertura del panel, sin ejecutar previamente
  la reconstrucción ni esperar al fallo. Abre el mismo inspector, que
  analiza la malla y permite reparar una copia. También se ofrece en
  el panel interno de desarrollo y queda deshabilitado durante el
  cálculo automático. Se mantiene la comprobación de documento y
  sesión al cambiar de panel.

## Evolución futura: Insertar y editar secciones CAD
Nueva herramienta independiente del tipo de sólido, no implementada en
esta beta. Objetivo generalista:
- Plano de sección por eje/posición, ajustable por milímetros o tirador;
  más adelante explorar orientación arbitraria.
- Mostrar el contorno o contornos reales obtenidos al intersectar
  con el sólido, incluyendo cavidades y varios lazos.
- Insertar una división topológica conservando inicialmente la forma;
  después permitir mover, girar y escalar la sección completa y explorar
  su edición local.
- Reconstruir la transición a las zonas vecinas preservando el resto
  del BRep, huecos, continuidad cuando sea viable, y validar sólido
  cerrado y BOP. Si el corte tiene singularidades, cambios topológicos
  o la edición colapsa una zona, no aceptar una reconstrucción inválida.
- Reutilizar experiencia de secciones de tubos, mallas y torsiones
  axiales sin limitar la nueva herramienta a contornos circulares.

## Verificación
- 91 tests: test_shortcuts, test_tube, test_tube_gizmo, test_hole_edit,
  test_mesh_inspect_02919, test_mesh_repair_02920 y test_crease.
- tests/native_consolidation_02944.py: inicialización completa con
  registro GUI simulado, ausencia de comandos retirados, cilindros
  y tubos normales no interceptados, compatibilidad del proxy antiguo.
  Qt real y malla nativa con tres aristas abiertas: acceso al inspector
  desde ambos paneles, conservación de malla, limpieza de sesión.
- No se tocaron los motores geométricos de redondeos, tubos, taladros,
  reparación o reconstrucción BRep. El cambio de despacho de tubos
  nuevos debe comprobarse en FreeCAD Windows con piezas reales.
