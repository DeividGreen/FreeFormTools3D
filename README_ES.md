# FreeForm Tools 3D

**Edición directa CAD, deformación libre, edición y reconstrucción de mallas para FreeCAD.**

[English](README.md) · [Demostraciones](DEMOS_ES.md) · [Manual ilustrado (versión anterior)](docs/USER_MANUAL_ES.md) · [Guía de herramientas](GUIA_RAPIDA.md) · [Limitaciones](docs/LIMITATIONS.md) · [Historial de cambios](CHANGELOG.md)

## El workbench en acción

**Modelado directo de mallas** — transforma una esfera en un casco orgánico mediante la jaula de deformación y la edición interactiva de la malla.

![Demostración del modelado directo de mallas en FreeCAD](https://raw.githubusercontent.com/DeividGreen/FreeFormTools3D-Demos/main/media/demos/10-mesh-modeling.gif)

[Abrir MP4](https://github.com/DeividGreen/FreeFormTools3D-Demos/blob/main/media/demos/10-mesh-modeling.mp4) · [Ver las 13 demostraciones](DEMOS_ES.md)

La galería incluye siete demostraciones nuevas de la versión 0.29.82. El manual ilustrado corresponde a la anterior versión pública; para las nuevas herramientas, consulta la [guía de herramientas actualizada](GUIA_RAPIDA.md) y el [historial de cambios](CHANGELOG.md).

## Versión pública 0.29.82

FreeForm Tools 3D complementa el modelado paramétrico con herramientas espaciales interactivas. Las operaciones CAD trabajan con geometría BRep compatible; las de malla lo hacen sobre su triangulación. También es posible intentar recuperar superficies CAD nativas a partir de una malla.

- **Curvas 3D y barridos:** trayectorias, nodos, alineación, redondeos, B-splines, interpolación, tangencias, perfiles y barridos multisección.
- **Edición CAD:** mover, girar y escalar vértices, aristas y caras; influencia proporcional, snap, planitud compatible y restricciones geométricas.
- **Selección:** pincel y marco rectangular, con control de visibilidad.
- **Deformación:** jaula FFD, elementos fijos y grupos rígidos móviles; torsión total y localizada, flexión Bend y regiones con extremos protegidos en CAD y mallas compatibles.
- **Modelado de superficies:** subdivisión, inset, extrusión o hundimiento, suavizado de aristas y unificación de caras.
- **Utilidades CAD:** corte interactivo en el visor, copias de caras y de sólidos, desfase nativo y preparación de geometría.
- **Mallas:** edición directa, selección de contornos y secciones, refinamiento y suavizado; inspección, reparación de una copia y reconstrucción automática malla a BRep.

La barra agrupa herramientas relacionadas. Sus flechas despliegan los comandos; el menú del workbench también los enumera. Los controles incluyen ayuda al posar el cursor.

### Atajos de teclado

Con el foco del teclado en el visor 3D y el panel de tareas correspondiente activo:

- **Mayús+G / R / S:** mover / girar / escalar.
- **Mayús+V / E / F:** vértices / aristas / caras en el selector CAD por pincel o marco.

## Instalación manual

1. Descarga el ZIP público desde [GitHub Releases](https://github.com/DeividGreen/FreeFormTools3D/releases).
2. En la consola Python de FreeCAD, ejecuta `print(App.getUserAppDataDir())`.
3. Cierra FreeCAD. Extrae el ZIP y coloca la carpeta `FreeFormTools3D` en la subcarpeta `Mod` del directorio indicado. Debe quedar `Mod/FreeFormTools3D/InitGui.py`.
4. Si actualizas, sustituye la carpeta anterior completa y guarda una copia fuera de `Mod`. Evita tener dos ediciones instaladas a la vez; retira también versiones antiguas de VertexTools3D.
5. Reinicia FreeCAD y abre FreeForm Tools 3D.

Requiere Part, Draft, Qt/PySide, Pivy y NumPy en el entorno Python de FreeCAD. No necesita instalar otro Python ni un motor externo de reconstrucción. Algunas rutas opcionales pueden aprovechar SciPy/VTK disponibles. El reparador puede ofrecer OpenSCAD portátil bajo demanda en sistemas Windows compatibles, previa autorización.

El desarrollador utiliza FreeCAD 26.3 en Windows; también se han ejecutado pruebas seleccionadas en FreeCAD 1.0/Linux. No están validadas exhaustivamente todas las plataformas y versiones.

## Privacidad, herramientas externas y seguridad

El modelado, reconocimiento, reconstrucción y reparación de mallas se realizan localmente. El workbench no implementa telemetría ni sube documentos CAD o mallas a servicios remotos.

La unión opcional de envolventes puede utilizar una instalación local existente de OpenSCAD. Si no está disponible, en Windows x64 el panel de reparación puede ofrecer la descarga del ZIP portátil oficial de OpenSCAD 2021.01 (aproximadamente 21 MB) desde `https://files.openscad.org/`. Solo se realiza la petición previa confirmación expresa; se transmiten los metadatos habituales de la conexión HTTP al servidor de descarga, no los datos de las piezas. El instalador comprueba el tamaño y SHA-256 del archivo, rechaza rutas ZIP inseguras y verifica el ejecutable local antes de marcar la instalación como lista. Guarda los archivos extraídos bajo el directorio de datos de usuario de FreeCAD, en `FreeFormTools3D/engines/OpenSCAD/`. La descarga es opcional; rechazarla no impide usar las demás herramientas. OpenSCAD procesa archivos STL temporales locales durante la unión.

NumPy es obligatorio. SciPy, Shapely, VTK y Manifold se emplean en determinados algoritmos opcionales cuando están disponibles en el entorno de FreeCAD; el workbench no instala por sí mismo estos paquetes Python. Algunas estrategias avanzadas de reparación no están disponibles sin sus dependencias correspondientes.

Para comunicar una posible vulnerabilidad, consulta [SECURITY.md](SECURITY.md). Para incidencias normales de modelado, utiliza el gestor de incidencias del repositorio.

## Uso, idioma y soporte

La interfaz se muestra en español o inglés según el idioma de FreeCAD (reiniciar tras cambiarlo). Algunos mensajes técnicos permanecen en español.

Mantén copias de los originales y comprueba la geometría antes de exportar o fabricar. El reconocimiento de superficies no garantiza que todas se conserven como caras CAD nativas: pueden quedar zonas facetadas. No todas las mallas pueden repararse. Consulta la [guía de herramientas](GUIA_RAPIDA.md).

Al comunicar un error, indica versiones, comando, selección, pasos, parámetros y, si es posible, captura, texto de Vista de informe y un FCStd o STL de ejemplo que se pueda compartir.

Licencia MIT: [LICENSE](LICENSE). Atribuciones de terceros: [FcSubDModelerWB](LICENSE_FcSubDModelerWB) y [Untessellator](vendor/LICENSE_Untessellator).

[Traducciones](docs/TRANSLATIONS.md) · [Perfiles de empaquetado](docs/BUILD_PROFILES.md)
