# 0.29.82 — Atajos locales para los paneles CAD

Base: 0.29.81 validada por el usuario en Windows.

| Panel | Atajo (visibilidad del foco en visor 3D) | Acción |
|---|---|---|
| Edición CAD y trayectorias (MovePanel) | Mayús+G/R/S | Mover/girar/escalar |
| Selección CAD por arrastre | Mayús+V/E/F | Vértices/aristas/caras |

Se mantienen los controles originales, los valores de transformación y los
estados permitidos por cada editor. Cambiar de tipo de selección vacía
la selección anterior tal como hacía el desplegable; pulsar el atajo del
tipo ya activo no la vacía. No se acepta ni se cierra ninguna operación.

Se utilizan combinaciones con Mayús en vez de letras o números solos para
no ocupar atajos simples ni las vistas del teclado numérico. Durante estas
dos sesiones las seis combinaciones locales tienen prioridad en su panel.
El filtro Qt solo recibe eventos de teclado del visor propietario, en el
documento original, sin botones de ratón presionados, sin arrastre,
selección de restricciones, captura de snap, diálogo modal ni menú
emergente. No intercepta campos de edición ni modifica preferencias.
Se instala al activar y se retira al cerrar.

## Validación

- 9 pruebas nuevas de despacho, visibilidad, estado y ciclo de vida;
  75 pruebas de regresión (atajos globales, selector CAD, guardia de
  arrastre, navegación de malla e internacionalización): 84 pasan en total.
- Macro nativa en FreeCAD 1.0 Linux offscreen: cambia las pestañas de un
  SolidPanel real con eventos de teclado Qt, conserva desplazamiento,
  ángulo y escala sin modificar la forma del documento, respeta una
  pestaña bloqueada y no actúa en un campo numérico. Cambia los tres tipos
  en PaintPanel real y conserva/vacía selección conforme al control.
  Retirada de filtros comprobada en ambos paneles.
- FreeCAD 26.3 en Windows y foco con un teclado físico: pendientes de
  prueba del usuario. No se extiende aún el atajo al resto de paneles.

No se modifica el tratamiento de clic derecho, la confirmación de
operaciones, el motor CAD, el editor de mallas ni los perfiles de
empaquetado.
