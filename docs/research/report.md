# Investigación exploratoria con bobinas externas

**Fecha del cálculo:** 20-12-2026 (UTC). **Estado:** prototipo de investigación;
no es un diseño de reactor, una demostración de confinamiento de plasma ni un
resultado de ingeniería. Todos los valores están en unidades normalizadas.

## Auditoría anterior y correcciones

La búsqueda histórica seleccionaba entre familias asignando una penalización
arbitraria mayor a la esfera que al campo uniforme. Además, dejaba variar el
radio mientras mantenía fijo el RMS: esto igualaba la intensidad media, pero
no la energía integrada en el volumen, proporcional a RMS² × volumen. Por
consiguiente, su ganador no era una comparación imparcial. Ahora la búsqueda
histórica usa radio 1 y RMS 1 para todas las familias, sin penalización por
nombre. Su antiguo archivo se conserva como dato histórico, **no** como
resultado del código actualizado.

También se detectó que el integrador anterior evaluaba el campo al comienzo
del paso; en un campo no uniforme su error era de primer orden, aunque
conservase energía. Al reducir el paso a la mitad, un ensayo numérico arrojó
factores de mejora aproximadamente 2,00 con el método anterior y 4,00 con el
nuevo. Ahora se evalúa el campo en un punto medio predicho. Una prueba
independiente con Runge-Kutta de cuarto orden comprueba convergencia para un
campo cuadrupolar y otro de bobinas. Cerca del borde, si el punto medio
previsto sale del dominio, se proyecta justo dentro; el cruce se interpola
linealmente. Esta aproximación del evento debe estudiarse con pasos aún más
pequeños y no equivale a una localización exacta de la salida.

En la comprobación del navegador se encontró otro error independiente: la
rotación Boris del visor sumaba una velocidad intermedia equivocada y
alteraba artificialmente la energía. Se corrigió; las trayectorias mostradas
por versiones anteriores del navegador no deben considerarse validadas.
También se corrigió la escala del campo esférico al cambiar de radio y el
registro interpolado del tiempo de salida en pantalla.

La comparación histórica de 38/72 frente a 46/72 se conserva en
`EXPERIMENTS.md`, pero usó la versión anterior del integrador. La nueva
comparación siguiente recalcula esas referencias; la coincidencia de los
conteos no verifica que las trayectorias individuales fueran idénticas.

## Qué explora el prototipo

Cada individuo tiene tres lazos formados por 16 segmentos rectos cerrados.
Cada lazo se describe por orientación tridimensional, distancia del plano al
centro, radio y corriente relativa con signo. Los planos están al menos a
1,15 radios del centro; por tanto, los filamentos no atraviesan la esfera de
estudio de radio 1. Los campos se calculan sumando la ley de Biot-Savart para
segmentos finitos cerrados. En el interior sin corriente, idealmente se
cumplen `div(B)=0` y `curl(B)=0`.

Esto permite orientaciones y campos tridimensionales variados, pero **no**
explora geometrías arbitrarias: solo hay tres lazos planos de centro alineado
con la normal de cada plano. No hay curvas libres, deformaciones no planas,
cambios de topología ni número variable de bobinas. No hay comprobaciones de
separación entre bobinas, espesor, accesibilidad, esfuerzos, refrigeración,
soportes, potencia eléctrica o tolerancias. Incluso una geometría que pasa los
filtros numéricos **no está aprobada como construible**.

La población inicial es aleatoria; las siguientes generaciones combinan lazos
de dos progenitores y mutan uno, conservando el mejor de cada generación
(elitismo). Se registran todos los diseños, progenitores, puntuaciones,
errores de entradas inválidas y pertenencia a la población final. No se asigna
una penalización arbitraria por familia. La puntuación combina retención
(65%) y tiempo de residencia censurado (25%); sirve solo para ordenar este
experimento. Una puntuación alta no es una aprobación física o económica.
La función objetivo **no penaliza tamaño exterior, corriente relativa ni
longitud de filamento**: esas magnitudes se registran, pero esta búsqueda no
optimiza directamente compacidad ni coste.

## Comparación y presupuesto

- Mismo dominio esférico `R=1`, horizonte `T=4`, rapidez `0,35`, `|q/m|=2`,
  energías y cargas equilibradas; mismas posiciones y velocidades por semilla.
- Se normaliza el RMS de `|B|` en la esfera a 1 mediante una malla de ocho
  puntos por eje. Igual volumen y RMS implican igual **energía magnética
  integrada dentro de esa esfera**, no en toda la instalación.
- Para evitar normalizaciones singulares se rechaza RMS inicial casi nulo y
  corriente normalizada mayor que 20 unidades arbitrarias. Es un filtro de
  investigación, **no** un límite tecnológico en amperios.
- El campo uniforme es una referencia matemática; su esfera no es una
  superficie magnética cerrada. La esfera force-free es otra referencia
  matemática y requiere corriente **dentro** del dominio (`curl B = λB`),
  mientras que el modelo de bobinas tiene vacío sin corriente en el interior.
  Por ello sus fuentes y su posible realización no son equivalentes.
- El RMS no limita el campo máximo ni las corrientes o energía fuera del
  dominio. Un filamento de grosor cero tiene energía local singular, por lo
  que no se ha calculado una energía magnética total física comparable.

## Primera búsqueda y comprobación reservada

Los JSON guardados de esta búsqueda y del piloto no registran una versión del
simulador. Por ello, el historial y el visor indican **versión desconocida**;
no atribuyen retrospectivamente la versión actual del código a una ejecución
anterior.

Se evaluaron **100 diseños distintos**: 10 iniciales y 10 generaciones de
9 descendientes cada una. Ninguno falló los filtros implementados; los 90
que no están en la población final no son necesariamente físicamente
inválidos. El cálculo registrado tardó 16,0 s de reloj en este entorno;
no se midió memoria ni consumo energético.

Con 24 partículas y semilla de entrenamiento 2026, el candidato `35`, aparecido
en la generación 3, retuvo 19/24 (79,2%). Su puntuación fue 0,7418; la mejor
inicial era 0,6903. Estos valores se usan para seleccionar, no para demostrar
generalización. Los 100 diseños y sus descartes están en
`results/coil_search.json`; `results/coil_search_pilot.json` conserva el
ensayo preliminar más pequeño, con un protocolo diferente.

Después se usaron las semillas 11, 22 y 33, no usadas para entrenar esta
búsqueda. **Sí se habían usado en experimentos previos del proyecto**, por lo
que no constituyen una prueba completamente ciega. Hay 24 partículas por
semilla. Se compararon dos pasos y dos discretizaciones de bobina:

| Configuración | Paso 0,02 | Paso 0,01 | Residencia media / horizonte, paso 0,01 |
|---|---:|---:|---:|
| Bobinas, 16 segmentos por lazo | 45/72 (62,5%) | 45/72 (62,5%) | 0,8324 |
| Bobinas, 32 segmentos por lazo | 45/72 (62,5%) | 45/72 (62,5%) | 0,8298 |
| Campo uniforme | 38/72 (52,8%) | 38/72 (52,8%) | 0,8183 |
| Esférico force-free | 46/72 (63,9%) | 46/72 (63,9%) | 0,8098 |

Para bobinas de 32 segmentos se obtuvieron 16/24, 16/24 y 13/24 por semilla;
para el uniforme, 15/24, 10/24 y 13/24; para la esfera, 16/24, 17/24 y
13/24. Es una muestra pequeña y emparejada, sin análisis estadístico capaz
de confirmar superioridad. Cambiar el paso conservó los **conteos**, no
demuestra igualdad exacta de trayectorias.

La malla de verificación de 12 puntos/eje dio RMS 0,99435 y 0,99451 para 16
y 32 segmentos, respectivamente. El máximo de las diferencias entre esos
campos en tres puntos fue 0,00333. Para el candidato de 32 segmentos, los
máximos de `|div B|` y `|curl B|` por diferencias finitas en esos tres
puntos fueron 9,1×10⁻¹¹ y 8,9×10⁻¹¹; son pruebas puntuales, no una cota en
todo el volumen. La mayor deriva de energía cinética en las corridas de
validación fue aproximadamente 5,1×10⁻¹⁵; conservar energía no prueba que una
trayectoria sea exacta. La corriente máxima normalizada de entrenamiento fue
0,5563 y la longitud de filamento 18,57 unidades, sin interpretación en SI.
Una prueba de regresión ejecuta el cálculo JavaScript del visor con Node y
comprueba que el campo y cada punto de una órbita coinciden con el motor
Python al redondeo numérico; esto valida consistencia entre implementaciones,
no una solución externa.

## Uso y reproducción

Con Python 3 instalado, desde la raíz:

```sh
python -m unittest discover -s tests -v
python scripts/run_coil_search.py
python scripts/build_coil_viewer.py
python scripts/build_research_archive.py
python scripts/build_evolution_viewer.py
```

La búsqueda vuelve a escribir `results/coil_search.json`; los resultados
numéricos son deterministas con la misma versión y protocolo, pero fecha y
tiempo de ejecución cambian. Abre `docs/research/index.html` para comparar
diseños, ver campos y órbitas de ejemplo, y `docs/research/archive.html` para
consultar el manifiesto histórico. Los datos pueden descargarse desde la página.

## Herramientas existentes y física siguiente

Se consultaron los proyectos y documentación oficial. Las licencias se
comprobaron en GitHub. Para SIMSOPT se preparó `magconfine/simsopt_bridge.py`:
convierte cada círculo plano en una curva `CurveXYZFourier` de orden 1,
construye `Coil`, `Current` y `BiotSavart` y compara campos normalizados en
puntos comunes. `python scripts/run_simsopt_comparison.py` usa SIMSOPT
exclusivamente; no sustituye sus resultados por los del motor local.

**No se pudo ejecutar ni comparar en este entorno:** `import simsopt` falla
porque no está instalado y NumPy tampoco está disponible. Se observó Python
3.12.3 y un compilador C++, pero CMake no está instalado. El proyecto oficial
lista dependencias como NumPy, JAX/JAXlib, SciPy y módulos C++ compilados
(Pybind11 / scikit-build). No se instaló nada ni se fabricó una comparación.
El test real es condicional y no ejecutado; otro test verifica que la ausencia
se informa explícitamente. La API del puente sigue sin validación de runtime
hasta superar la comparación con SIMSOPT.

| Herramienta | Uso posible | Alcance y cautela |
|---|---|---|
| [SIMSOPT](https://simsopt.readthedocs.io/) ([código MIT](https://github.com/hiddenSymmetries/simsopt)) | Curvas 3D parametrizadas, Biot–Savart filamentario y optimización de bobinas. | Documentación centrada principalmente en stellarators. Verificar supuestos de cada flujo. El puente local no se ejecutó. |
| [DESC](https://desc-docs.readthedocs.io/) ([código MIT](https://github.com/PlasmaControl/DESC)) | Equilibrio MHD 3D fijo o libre de frontera; optimización de equilibrio y flujos de diseño de bobinas. | Las superficies y condiciones límite deben ser compatibles; no convierte automáticamente cualquier juego de bobinas en equilibrio. No instalado. |
| [Open FUSION Toolkit](https://openfusiontoolkit.github.io/OpenFUSIONToolkit/) ([código LGPL-3.0](https://github.com/OpenFUSIONToolkit/OpenFUSIONToolkit)) | Marklin: estados force-free 3D; ThinCurr: estructuras conductoras delgadas 3D; MUG: modelos MHD; TokaMaker: Grad–Shafranov axisimétrico. | Cada módulo resuelve ecuaciones y geometrías distintas; TokaMaker no es un solver general 3D y Marklin no incorpora presión arbitraria. Revisar requisitos y licencias antes de integrarlos. |

SIMSOPT y DESC declaran MIT; OFT declara LGPL-3.0 en sus repositorios. El
proyecto actual no tiene archivo `LICENSE`; publicar en GitHub no concede por
sí mismo permisos de reutilización. No se copió ni distribuyó código externo.

### Integración posterior de DESC

La documentación oficial describe métodos pseudoespectrales y diferenciación
automática para equilibrios MHD 3D, con casos fijo/libre de frontera y flujos
de diseño de bobinas para equilibrios de vacío o presión finita. Su paquete
Python utiliza JAX; los requisitos concretos dependen de la versión y la
plataforma. Empezar con CPU y un caso documentado es razonable; una GPU no es
requisito conceptual. No instalamos DESC porque faltan NumPy/JAX y no se
resolvieron las dependencias.

La integración futura debería ser un validador aparte: exportar curvas y
corrientes, calcular campo de vacío y pasar una superficie y perfiles de
presión/corriente solo si DESC admite esa topología y condiciones límite.
Las tres curvas actuales no especifican una superficie cerrada de flujo ni
equilibrio autoconsistente. Un fallo de equilibrio se registra como rechazo,
no se sustituye por puntuación de partículas.

Siguiente etapa: validar por separado Biot-Savart y órbitas contra SIMSOPT o
otro código independiente, usar semillas nuevas realmente reservadas y
comparar incertidumbres emparejadas; incluir separación y espesor de bobinas,
límites de campo y corriente en unidades físicas, y un presupuesto común de
energía y geometría externo. Solo después tendría sentido acoplar un solver
de equilibrio MHD con presión y corriente y comprobar estabilidad.

Para investigar un plasma real también faltan distribución y movimiento
colectivos, colisiones y campos autoconsistentes, transporte y confinamiento
energético, rotación diferencial, ondas y absorción para calentamiento por
microondas, campos variables y respuesta resistiva para calentamiento
inductivo, radiación, modelos de materiales y componentes y balance global
de potencia. Cualquiera de estos efectos puede invalidar el orden de
retención de partículas de prueba; no hay base aquí para inferir tamaño,
rentabilidad ni potencia neta de un reactor.
