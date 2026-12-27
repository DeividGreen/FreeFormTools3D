# 0.29.81 — Navegación del visor durante la edición directa de malla

Base: 0.29.80 validada. Se altera únicamente la gestión del puntero del
editor directo de mallas. No se cambia el estilo de navegación de FreeCAD,
ni se emulan movimientos de cámara, ni se añaden dependencias.

## Causas y cambios

- El filtro Qt de selección de área interceptaba todos los clics izquierdos
  del visor, incluso los pertenecientes al cubo o a una combinación de
  botones. En una prueba con FreeCAD 1.0 y Blender, el desplazamiento
  derecha+izquierda dejó de funcionar en modo marco.
- En otros modos, los callbacks Coin marcaban la pulsación como consumida
  antes de saber si el usuario estaba seleccionando, transformando o
  iniciando un gesto combinado. En FreeCAD 26.3 una pulsación izquierda
  consumida puede transferir el control de la secuencia al grafo de escena.
- Ahora FreeCAD recibe pulsación y liberación originales; el editor solo
  arma una operación si la pulsación llega desde Coin, después del
  arbitraje nativo del visor (incluido el cubo). Una selección individual
  se aplica al liberar, no al pulsar. El marco y el pincel esperan al
  movimiento o a la liberación. Los manejadores siguen actuando durante
  el arrastre.
- Qt observa las secuencias sin consumir eventos, y suspende la edición
  cuando interviene otro botón. Una selección o pasada de pincel en
  curso que se interrumpe por navegación no se confirma. Una
  transformación del manejador que ya se aplicó queda en la vista previa.
  El temporizador recupera liberaciones perdidas; al cerrar el panel se
  retiran los filtros. La rueda y los atajos de vista siguen siendo nativos.

## Pruebas

- 11 pruebas nuevas del observador de eventos: cubo nativo (sin pulsación
  Coin), órbita, combinaciones en ambos órdenes, arrastres, clic al
  liberar, marco, pérdida de liberación y cierre.
- 96 pruebas existentes en ocho suites: contornos, sección, panel,
  selección, pincel, edición y guardia de arrastre. Todas pasan.
- Macro nativa en FreeCAD 1.0 Linux, Qt offscreen sin contexto GL:
  rotación con botón central y desplazamiento Shift+central funcionan en
  los cinco modos (clic, marco, pincel, contorno y suavizado), sin cambiar
  geometría ni selección. Clic, marco y manejador mediante callbacks
  reales del panel también pasan. Al cerrar, estilo Blender conservado.
- El desplazamiento derecha+izquierda reproducía el problema de la .80
  en marco, y se recuperó en la prueba comparativa .81. En simulación
  offscreen la combinación es intermitente incluso fuera del panel;
  no se puede certificar cada gesto de la configuración real de Windows.
- No se puede verificar el clic visual del cubo sin un contexto GL real;
  se verifica que una pulsación no entregada por Coin nunca inicia una
  edición. FreeCAD 26.3 Windows y el dispositivo físico quedan por probar.

Pruebas: tests/test_mesh_navigation_02981.py y
tests/native_mesh_navigation_02981.FCMacro.
