# Informe de primera prueba computacional

## Decisión sobre Open FUSION Toolkit

OFT es científicamente relevante para el proyecto, pero no se ha usado en este
primer benchmark. Su código oficial incluye TokaMaker, un solver de equilibrio
Grad-Shafranov axisimétrico con frontera libre, y las herramientas MUG y
Marklin para otros problemas MHD/force-free. Los ejemplos TokaMaker publicados
por el proyecto se centran en casos tokamak. La documentación revisada no
demuestra de manera suficiente que un equilibrio FRC con el perfil y la
topología deseados sea un caso soportado; eso debe comprobarse con una
validación dirigida, no inferirse solo del nombre “free-boundary”.

La instalación fuente en Linux exige herramientas de construcción, GCC
(version 9 o posterior; se recomienda 12+), compiladores C/C++/Fortran, y
dependencias numéricas. La documentación menciona NumPy, Matplotlib y h5py
para Python, y recomienda un solver disperso (UMFPACK o SuperLU) y ARPACK para
TokaMaker. El repositorio también publica binarios para ciertas arquitecturas,
pero no se ha probado su compatibilidad con una máquina concreta.

En el entorno de esta ejecución hay Python 3.12.3, gcc, g++, make; no se
encuentran gfortran, cmake, OFT, NumPy, h5py ni Matplotlib. Por tanto, OFT no
está listo para ejecutarse aquí. No se instaló nada ni se intentó compilarlo.
El proyecto entregado evita esas dependencias para que las pruebas iniciales
se ejecuten en un ordenador convencional. OFT sigue siendo un candidato para
una fase posterior, tras resolver instalación y verificar la representación
del equilibrio objetivo.

## Caso resuelto

Se implementó una solución analítica tipo spheromak en esfera, con
`curl(B) = lambda B`. La frontera es una superficie de flujo (`B dot n = 0`)
y no hay estructura central en el dominio. La amplitud se elige para que el
campo en el centro sea una unidad de campo elegida por el usuario.

Este caso es deliberadamente más sencillo que una FRC con presión: comprueba
las identidades electromagnéticas y una configuración compacta conocida, pero
no integra las ecuaciones dinámicas de plasma ni busca configuraciones nuevas.
La condición force-free implica `J x B = 0`, no que un plasma térmico realista
esté confinado o sea estable.

## Resultado de ejecución

Se ejecutaron los cinco tests automatizados y la CLI con Python 3.12.3; los
cinco tests terminaron correctamente. La CLI generó 130 muestras del campo en
CSV y un resumen JSON. En una comprobación adicional con diferencias centrales
cartesianas en tres puntos interiores, los residuos máximos fueron:

| Paso de diferencias | `max |div B|` | `max |curl B - lambda B|` |
|---:|---:|---:|
| `1e-3` | `1.43e-7` | `7.64e-6` |
| `1e-4` | `1.43e-9` | `7.64e-8` |
| `5e-5` | `3.54e-10` | `1.91e-8` |

El descenso aproximadamente cuadrático del error al reducir el paso es el
comportamiento esperado de las diferencias centrales en una solución suave.
En los ángulos de frontera ensayados, el campo normal fue exactamente cero
con la raíz de Bessel codificada. Estos resultados verifican la implementación
analítica a precisión finita en los puntos y pasos indicados; no constituyen
validación experimental ni un estudio de convergencia de un solver de plasma.

## Dificultades, límites y siguiente paso

- OFT no se ejecutó: faltan compilador Fortran y CMake, aparte de bibliotecas
  Python y dependencias numéricas; no se verificó un paquete binario.
- La adecuación de TokaMaker a un equilibrio FRC no quedó establecida por las
  fuentes consultadas. Se debe seleccionar un caso de referencia, configurar
  perfiles/bordes y comparar el resultado con una solución o solver
  independiente antes de confiar en él para FRC.
- El benchmark fuerza-free tiene presión constante efectiva y omite rotación,
  resistividad, estabilidad, transporte y pérdidas. No predice tiempo de
  confinamiento ni ganancia de fusión.
- El siguiente avance recomendado es reproducir un equilibrio analítico o
  publicado con Grad-Shafranov, medir residuos y convergencia de malla y
  después probar explícitamente la topología FRC en OFT. Si el solver no la
  representa, se documentará esa limitación y se elegirá otro solver.

## Archivos de resultados

La ejecución de referencia está en `results/field_samples.csv` y
`results/summary.json`. Las instrucciones y ecuaciones del benchmark están en
`README.md`.

## Revisión y visualización interactiva

Se revisó el modelo y se corrigió una entrada inválida que antes podía pasar:
`NaN` e infinito ahora se rechazan para parámetros, coordenadas y ángulos. La
prueba cubre esos casos. No se encontró una contradicción en las fórmulas del
campo ni en la normalización central para parámetros finitos positivos.

La función de flujo utilizada es
`psi = A r j1(lambda r) sin(theta)^2`. De ella se calculan:

- `Br = 2 A j1(lambda r) cos(theta) / r`
- `Btheta = -A (lambda j0(lambda r) - j1(lambda r)/r) sin(theta)`
- `Bphi = A lambda j1(lambda r) sin(theta)`

Aquí `j0` y `j1` son funciones de Bessel esféricas. La raíz escogida de `j1`
impone `Br=0` en el radio exterior; `A = 3 B0/(2 lambda)` da el campo central
`B0`. La solución analítica es force-free con
`curl(B)=lambda B` y, por tanto, con `J x B=0` bajo la ley de Ampère
magnetostática. Se midieron de nuevo las identidades de divergencia y
rotacional mediante diferencias centrales; los valores de la tabla anterior
corresponden a la misma solución analítica y siguen siendo válidos.

El visor se genera con la propia solución, en un archivo HTML autónomo de
aproximadamente 1 MB, sin peticiones externas ni paquetes Python adicionales.
Contiene 24 líneas de campo integradas numéricamente en ambas direcciones con
RK4 y 80 muestras vectoriales de `B`. Las posiciones de visualización están
normalizadas por el radio; los vértices se reducen a cada segundo paso de
integración. Por ello, la curva dibujada es una aproximación visual de la
integración, no una trayectoria de partícula. Las flechas muestran el sentido
del campo calculado. El render usa una proyección 3D de canvas, una superficie
de referencia y símbolos de dirección, no una malla física de plasma.

## Comprobaciones de esta fase

- **9 pruebas automatizadas pasaron** con Python 3.12.3: identidades de campo,
  flujo normal nulo en frontera, centro y eje, rechazo de valores no finitos,
  integración desde interior y frontera, orientación de la línea, coherencia
  entre flechas y campo, y generación HTML local.
- El conjunto generado se revisó: 24 líneas, 16 648 vértices dibujados, 80
  vectores y radio máximo normalizado `0.9571` (ninguna muestra sale de la
  esfera).
- Se abrió `results/index.html` mediante `file://` en un navegador. Se
  comprobaron renderizado del canvas, giro, zoom, ocultación de componentes y
  generación de una descarga PNG. No se inició un servidor local ni se publicó
  el visor en internet.
- Estas pruebas comprueban consistencia matemática del caso y funcionamiento
  de la interfaz. No verifican un solver MHD independiente, datos
  experimentales, estabilidad, transporte, rendimiento de fusión ni
  viabilidad económica.

## Siguientes mejoras sugeridas

1. Reproducir un equilibrio Grad-Shafranov publicado y comparar residuos y
   convergencia con un solver independiente antes de extender el modelo.
2. Evaluar de forma explícita si OFT admite el equilibrio FRC concreto y qué
   perfiles/fronteras soporta; documentar incompatibilidades en vez de
   extrapolar capacidades.
3. Añadir una capa de datos común para campos 3D, con unidad, topología,
   procedencia del solver, malla y tolerancias; mantener separada la interfaz.
4. Después, incorporar campos temporales y partículas cargadas como módulos
   nuevos, sin representar órbitas hasta simularlas realmente.

El proyecto local aún no tiene una licencia de redistribución aprobada. Aunque
no depende de bibliotecas adicionales, el código propio no debe anunciarse
como software de código abierto reutilizable hasta que el titular elija y
autorice una licencia.

## Simulación de partículas individuales

Se añadió el integrador Boris para la ecuación de Lorentz clásica
`dv/dt=(q/m)(v×B)` sin campo eléctrico externo. El módulo Python registra
posición, velocidad, carga sobre masa, salida del dominio y energía cinética
inicial/final con fines de comprobación. El HTML ejecuta la misma regla
clásicamente en el navegador, con unidades normalizadas y sin dependencias.

La prueba analítica usa un campo uniforme constante. Para carga positiva
inicial con velocidad perpendicular al campo se verifica movimiento circular,
conservación aproximada de velocidad/energía y sentido contrario para cargas
opuestas. Se verificó también la detección de salida al cruzar una esfera
de radio unitario.

La integración en la esfera analítica no usa perfil colectivo ni dimensiones
físicas establecidas. Por ello no permite inferir radio de giro real, tiempo
de confinamiento físico, transporte ni estabilidad. Las partículas azules
indican carga negativa relativa y las doradas carga positiva relativa.

El borde exterior se trata como frontera de observación: marcar “salió” no
es una prueba de pérdida física de un dispositivo real. Tampoco demuestra
confinamiento del plasma colectivo, que exigiría distribuciones de muchas
partículas, colisiones, campos auto-consistentes y estabilidad MHD.

La interfaz conserva los controles anteriores y añade tres modos de cámara:
orbital, trackball libre y eje fijo. Los controles de partículas permiten
iniciar, pausar, reiniciar, cambiar velocidad inicial, carga/masa relativa,
paso Δt y número de pasos por imagen.

### Validación disponible

Pasaron 18 pruebas automatizadas al completar el comparador y el esquema de
experimentación:
equilibrio magnético, divergencia y rotacional numéricos, generación HTML,
líneas dentro del dominio, carga positiva/negativa, conservación de energía
en el caso uniforme, convergencia temporal de segundo orden, detección de
salida con cruce interpolado de la frontera y rechazo de parámetros inválidos.

## Preparación de publicación con GitHub Pages

Se preparó `docs/` como carpeta de publicación desde la rama principal,
compatible con la fuente de despliegue por rama/carpeta de GitHub Pages. `docs/`
contiene una página de presentación, un enlace relativo estable
`simulator/`, y `.nojekyll`. `scripts/build_site.py` vuelve a generar
`docs/simulator/index.html` directamente desde el modelo y la plantilla.
Esto evita depender de un servicio de pago o paquetes web externos.

La licencia del código aún no está aprobada. Se documentó la ausencia de
dependencias de terceros en el visor; no se añadió licencia ni se describe el
código como de reutilización abierta. Antes de que otros reutilicen el código,
el titular deberá escoger y autorizar una licencia.

La configuración de Pages requiere privilegios administrativos y debe
seleccionarse una vez en **Settings → Pages → Deploy from a branch**, rama
`main`, carpeta `/docs`. Los cambios publicados en esa carpeta conservan la
misma dirección del sitio y del simulador. La disponibilidad pública en una
cuenta gratuita exige que el repositorio sea público. No se creó todavía un
repositorio ni se publicó información.

## Comparador de configuraciones y métricas

Se ampliaron la interfaz y el modelo con dos configuraciones compatibles:

- El campo esférico force-free ya validado por divergencia y rotacional.
- Un campo uniforme constante, alineado con el eje z, usado como referencia
  analítica y como caso simple de contraste.

El visitante puede elegir el modelo, ajustar intensidad relativa, radio
normalizado y parámetros iniciales de partículas. El visor registra
porcentaje retenido y salido, paso máximo, tiempo normalizado, salida media
y deriva máxima aproximada de energía cinética.

La retención se define dentro de una esfera de radio normalizado elegido por
el usuario. Un punto se considera salido al cruzar ese límite. La comparación
no mide confinamiento colectivo, estabilidad, pérdidas térmicas, transporte
ni ganancia neta. Las métricas permiten solo comparar trayectorias individuales
en condiciones declaradas.

La arquitectura preparatoria incorpora configuraciones y métricas en módulos
Python (`FieldConfiguration`, `ParticleConfiguration`,
`ExperimentMetrics`, `summarize_experiment`). Un evaluador futuro podrá
proponer parámetros y geometrías, ejecutar simulaciones reproducibles,
rechazar entradas inválidas y comparar resultados normalizados. La optimización
debe conservar validadores independientes y no debe identificar una
configuración como prometedora solo por una tasa de retención.

## Primera búsqueda automática

Se implementó una evolución diferencial reproducible con semilla fija 2026,
12 individuos y 8 generaciones. Se evaluaron 108 configuraciones bajo el mismo
protocolo de cuatro partículas, velocidad 0.35, carga/masa relativa ±2,
dt 0.004 y 1000 pasos. Las familias permitidas son:

- campo esférico force-free;
- campo uniforme axial, usado como referencia;
- cuadrupolo lineal de vacío, usado como modelo local de campo con div(B)=0
  y curl(B)=0.

En la búsqueda publicada, la mejor candidata fue el esférico con radio
1.2160 y campo central 1.1564. Retuvo 75% de las partículas, frente al 50%
del esférico base y 25% del cuadrupolo base. El campo uniforme base retuvo
100% bajo su semilla original, así que el esférico no domina la búsqueda
prueba-por-prueba.

Se repitió la mejor candidata con condiciones iniciales nuevas y pasos
0.002 y 0.001 durante el mismo tiempo normalizado 4.0. Las dos repeticiones
retuvieron 100% de las partículas nuevas. Esto es consistencia numérica de
partículas individuales, no prueba independiente de un plasma colectivo.

El score penaliza intensidad magnética, complejidad de la geometría y deriva
numérica aproximada. No convierte una mejor tasa de retención en viabilidad
de reactor. La búsqueda no incluye presión térmica, colisiones, campos
auto-consistentes, estabilidad MHD, radiación, materiales, bobinas o balance
energético. Los resultados deben repetir el hallazgo antes de considerarse
prometedores.

## Siguiente integración científica

Antes de ampliar la búsqueda conviene:

1. ejecutar más semillas independientes y condiciones iniciales nuevas;
2. comparar las mismas partículas con integración RK de menor escala;
3. añadir una familia de equilibrio Grad-Shafranov verificable;
4. validar campos contra solver independiente y mediciones electromagnéticas;
5. incorporar distribución de velocidades, colisiones y campo eléctrico;
6. medir estabilidad MHD y confinamiento energético antes de optimizar
   estructura o intensidad.
