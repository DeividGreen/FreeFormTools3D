# FreeForm Tools 3D

**Edición directa avanzada, deformación libre y modelado orgánico CAD para FreeCAD.**

[English](README.md) · [Demostraciones](DEMOS_ES.md) · [Guía rápida detallada](GUIA_RAPIDA.md) · [Manual de usuario](docs/USER_MANUAL_ES.md)

Complemento experimental de modelado directo sobre geometría BRep, sin convertir los sólidos en mallas. Complementa el diseño paramétrico tradicional.

## El workbench en acción

**Jaula de deformación libre (FFD)** — transforma una esfera CAD desplazando, girando y escalando nodos de la jaula.

![Demostración de la jaula de deformación en FreeCAD](media/demos/01-ffd-cage.gif)

[Abrir MP4](media/demos/01-ffd-cage.mp4) · [Ver las seis demostraciones](DEMOS_ES.md)

## Herramientas

- Edición de vértices, aristas y caras: movimiento, giro, escala, planitud y edición proporcional.
- Selección por pincel y marco, snapping por ejes y fusión opcional de vértices en poliedros compatibles.
- Jaula FFD de 2 a 4 nodos por eje: desplazamiento, giro y escala de grupos o capas; jaulas sucesivas.
- Torsiones totales y localizadas, regiones protegidas, edición de secciones circulares y taladros compatibles.
- Subdivisión, inset, extrusión curva, suavizado de crestas, reconstrucción y unificación de caras.
- Copia de caras, desfase 3D nativo y preparación CAD.
- Trayectorias 3D, B-splines, interpolación, tangencias, perfiles y barridos complejos.

## Instalación manual

En la consola Python de FreeCAD, ejecuta `print(App.getUserAppDataDir())`. Cierra FreeCAD, extrae el ZIP y coloca la carpeta `FreeFormTools3D` dentro de `Mod`. Debe quedar `Mod/FreeFormTools3D/InitGui.py`. Retira la antigua carpeta `VertexTools3D` de `Mod`. Reinicia FreeCAD y elige FreeForm Tools 3D.

Requiere Part, Draft, Qt/PySide, Pivy y NumPy en el entorno Python de FreeCAD. Probado por el desarrollador en Windows con FreeCAD 26.3.0; otras versiones y plataformas pendientes de validación. Interfaz en español o inglés según el idioma de FreeCAD; reinicia FreeCAD al cambiarlo. Algunos diagnósticos técnicos aún pueden aparecer en español.

## Estado y limitaciones

Versión **0.26.24**, candidata a primera beta pública. No todas las geometrías son compatibles. Guarda copias de seguridad. Las operaciones CAD suelen crear copias independientes; ciertas operaciones de trayectorias vinculadas pueden editar el objeto base. Consulta la guía para requisitos y límites de cada herramienta.

Comunica errores indicando versiones, comando, selección, pasos, parámetros y salida de Vista de informe, junto con un FCStd de ejemplo que se pueda compartir. El motor generalista y el modificador Bend son objetivos futuros.

Licencia MIT: [LICENSE](LICENSE).

Para contribuir a las traducciones: [guía de traducciones](docs/TRANSLATIONS.md).
