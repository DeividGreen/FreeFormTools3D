# Auditoría de extrusión CAD — BETA 0.29.63

## Diagnóstico
La 0.29.62 permitía recortes adaptativos en Inset y su extrusión, pero
la ruta curva convencional seguía comparando el volumen integrado de
la unión/corte con la suma/resta aritmética. El límite general era
1e-5 relativo; en el recorte nuevo, max(0,2 % del sólido, 1 % de la
herramienta). Que el mensaje fuera «Balance de volumen incorrecto»
localiza la prueba, no demuestra por sí solo si había una discrepancia
numérica o un defecto real de la booleana.

Se han revisado además la extensión planar de contornos y agujeros,
el vaciado ciego, el frustum sobre sólidos BRep con caras curvas, la
ruta poligonal editable, el relieve suave y el despacho de tubos antiguos.

## Cambios nativos
- Validar el sólido fuente y el sólido barrido con la política BOP común.
- Extensión: comprobar que la intersección no contiene sólidos.
- Vaciado: comprobar que la diferencia herramienta menos fuente no
  contiene sólidos, que hay material común, y que no alcanza otra cara
  fuera de los bordes de entrada. Contactar una cara ajena o atravesar
  realmente una pared sigue siendo un error.
- Sobre caras curvas, conservar la booleana cuando es válida y el balance
  coincide. Ante discrepancia, intentar la envolvente explícita con las
  caras fuente conservadas y las caras reales del prisma, excluyendo la
  base común (identificada por topología). El balance pasa a diagnóstico.
- Si no cierra, comprobar la cobertura geométrica del resultado booleano
  respecto a esa envolvente en ambos sentidos; último recurso: cosido
  adaptativo de las mismas caras y contraste de cobertura.
- Planas con contornos rectos/curvos o agujeros, y vaciado ciego: misma
  validación nativa, priorizando la envolvente explícita y sus anillos.
- Frustum de cara plana en BRep curvo: validar la extensión independiente
  y su intersección siempre, aunque el volumen coincida. Las caras se
  construyen desde los mismos anillos explícitos; el balance es informativo.
- Relieve suave: se conservan ajuste, borde, tangencia, topología y BOP.
  Si el signo del volumen discrepa, verificar el cambio de presencia de
  material en puntos intermedios entre ambas superficies antes de aceptar.

No se tocan las estrategias Inset, FFD, Bend ni mallas. Se conserva el
balance exacto de la representación poligonal/bilineal editable,
que es una integral algebraica del mismo modelo y no una discrepancia
de cuadratura BRep. Los adaptadores externos no nativos conservan su
contrato histórico (incluidos controles de volumen), al no disponer
necesariamente de los operadores de geometría FreeCAD. La ruta de tubo
paramétrico antiguo conserva sus requisitos de identificación de sección
constante. No se convierte un sólido CAD en una malla.

## Pruebas
- B-spline alabeada de anchura variable y espesor finito: Inset adaptativo,
  extrusión positiva/negativa, otro Inset en la cara trasladada y ambas
  extrusiones de nuevo. Sólidos cerrados, válidos y fuente sin modificar.
- Inset UV clásico de 9 regiones sobre B-spline: extrusiones positivas
  y negativas de 0,1 y 0,55 mm.
- Extensión de cara plana anular, frustum de cara plana escalada,
  vaciado ciego después de Inset planar.
- Rechazo de extrusión invasiva, vaciado a través de pared y vaciado de
  cara completa que alcanza caras vecinas.
- Reproducción del fallo exacto de la 0.29.62 en B-spline sintética de
  espesor 0,04 mm, dos Inset y una extrusión intermedia: sobre la segunda
  cara, para ±0,015 mm, discrepancias de 0,02219 y 0,02151 mm³ frente al
  límite antiguo de 0,01267 mm³. La versión anterior devuelve «Balance de
  volumen incorrecto» en ambos sentidos; la 0.29.63 obtiene 16 caras y
  sólidos válidos en ambos sentidos.
- 101 pruebas automatizadas seleccionadas de extrusión, Inset, edición
  poligonal y relieve suave superadas.
- Inconsistencia de volumen simulada: el diagnóstico no se convierte
  en veto tras la comprobación geométrica.
- La pieza Gorra extraña no se ha ensayado: las pruebas son generales,
  no un ajuste a la geometría de esa pieza.

## Límites
Las booleanas que no se pueden verificar, los sólidos abiertos o
inválidos y los errores BOP no clasificados no se aceptan. La cobertura
alternativa es muestreada, no una prueba formal de todas las posibles
intersecciones. Una cara que gira sobre la dirección de barrido o un
recorte complejo puede seguir necesitando subdivisión. El relieve suave
sigue limitado a un parche UV rectangular compatible, sin rediseñar su
motor en esta beta.
