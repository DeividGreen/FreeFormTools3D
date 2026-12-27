# BETA 0.29.65 — Preparación CAD de costuras periódicas

## Diagnóstico

La primitiva nativa Part::Ellipsoid (radios 2, 4 y 4 mm) reproduce en
FreeCAD 1.0 / Linux el mismo diagnóstico BOP de la captura del usuario,
aunque el sólido es válido, cerrado y de volumen positivo. Su única cara
B-spline racional presenta una periodicidad completa y polos degenerados.
BOP informa SelfIntersect y GeomAbs_C0 antes de que se abra la jaula.
Esto no demuestra que todos los diagnósticos de autointersección sean falsos.

## Estrategia

- Ruta normal intacta. Solo se intenta la preparación si el diagnóstico
  contiene SelfIntersect y no contiene errores desconocidos o distintos
  de los avisos orgánicos ya clasificados; se exige validez básica.
- Detección por propiedades de periodicidad y extensión paramétrica,
  sin identificar primitivas por nombre o dimensiones.
- En una cara rectangular sin agujeros que cubra el periodo entero,
  subdividir sobre el soporte CAD original. Probar 2, 3 y 4 intervalos
  por eje periódico, en orden; se mantienen las demás caras.
- Usar las rutinas existentes de construcción y cosido. Exigir un sólido
  cerrado válido, BOP conforme a la política anterior, característica
  de Euler inalterada y cobertura bidireccional muestreada mediante
  verify_split. No se fuerza la igualdad de volumen ni de perímetro.
- La jaula deforma la copia preparada; el BaseBRep y los identificadores
  de la selección siguen siendo los originales. Al aceptar sin mover la
  jaula, si se precisó preparación, se devuelve la partición validada.
  El original permanece intacto y es posible reeditar la jaula.
- Los candidatos que no superen la validación se descartan con diagnóstico;
  no se convierte a malla ni se desactivan las comprobaciones de BOP.

## Alcance

Aplicado solamente a la jaula CAD. El módulo de preparación puede ser
reutilizado por otras herramientas si se comprueba la correspondencia
de sus elementos. No cubre recortes periódicos no rectangulares, auténticas
autointersecciones ni otras causas de rechazo. La subdivisión añade aristas
CAD; puede quedar aviso C0 no bloqueante. No se modifica la interfaz ni
el motor de deformación propiamente dicho de las otras herramientas.

## Pruebas

Scripts reproducibles en tests/native_cage_input_recovery_02965.py y
tests/test_cad_input_recovery_02965.py. Pruebas nativas en FreeCAD 1.0
sobre Linux, no en la compilación Windows 26.3.0 del usuario.

Resultados:
- Cuatro juegos de radios: (2,4,4), (4,2,4), (4,3,2) con Placement
  girado y trasladado, (4,4,4). Los tres rechazados por BOP se recuperan
  con dos parches; el restante ya pasa la validación orgánica y no se modifica
  en la preparación. Todos admiten desplazamiento no uniforme de una capa
  de nodos y producen sólidos cerrados con BOP conforme a la política.
- El caso original conserva su BaseBRep y admite recomputación del proxy.
- Cubo, cilindro, esfera, toro y tubo válidos: sin preparación adicional.
- 25 tests unitarios específicos y de regresión (protección, perfil,
  política BOP y atajos): OK.
