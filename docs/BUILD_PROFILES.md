# Development and public packages / Paquetes de desarrollo y publicación

A single source tree is maintained. From the workbench root, run:

```sh
python tools/build_zip.py --profile development
python tools/build_zip.py --profile public
```

The version is read from package.xml. The ZIP is written next to the workbench folder by default; use --output-dir for another destination. Both archives install into the same FreeFormTools3D folder, and must not coexist in Mod. The build does not change the source tree. No additional dependency is required to package.

Development includes the diagnostic exports for Mesh to BRep, Mesh inspection/repair, mesh FFD and face unification. Public hides these four exports and does not activate the legacy developer BRep panel even if an old FreeCAD preference requests it. Modeling, validation and ordinary operation details are unchanged. This is a UI profile, not a security boundary: the open source diagnostic implementation remains available in code.

En ambas ediciones, la instalación opcional de OpenSCAD portátil confirma su carpeta mediante una ventana informativa únicamente al concluir una nueva instalación. No se muestra una ruta fija ni un botón de carpeta en el reparador; una instalación ya existente se reutiliza sin aviso. No se modifica la ubicación de la instalación ni el motor.

Para las pruebas cotidianas basta crear el ZIP de desarrollo. Generar el público solo cuando se prepare una release. No hay dos ramas de código ni duplicación de cambios.
