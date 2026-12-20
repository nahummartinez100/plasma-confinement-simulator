# Benchmark y visor de campo magnético esférico

Proyecto minimo y reproducible para verificar un equilibrio magnetico axisimetrico
en un volumen esferico sin estructura central. Usa solo Python 3.10+ y la
biblioteca estandar: no instala dependencias.

El proyecto no declara una licencia de redistribucion. Antes de publicarlo o
reutilizarlo fuera de la investigacion local, el titular del proyecto debe
seleccionar y aprobar una licencia.

La aplicación web y el modelo no dependen de bibliotecas externas; el
integrador y el visor son código propio del proyecto. No se incorpora
JavaScript/CSS de terceros. Hasta que se apruebe una licencia, el repositorio
público debe considerarse "sin licencia" (no hay permiso implícito para
reutilizar o redistribuir el código fuente).

## Alcance

El caso es una solucion analitica force-free tipo spheromak en una esfera de
radio `a`. La funcion de flujo es

`psi(r, theta) = A r j1(lambda r) sin(theta)^2`

donde `j1` es la funcion de Bessel esferica de orden uno y `lambda a` es su
primer cero positivo (aproximadamente `4.4934094579`). El campo resultante
satisface `curl(B) = lambda B`, `div(B) = 0`, y `B dot n = 0` en la superficie.
Por tanto `J x B = 0`: es un equilibrio force-free. El campo central se
normaliza a `B0`, que por defecto vale una unidad arbitraria.

Este benchmark comprueba una solucion de las ecuaciones, no descubre una
geometria ni resuelve la ecuacion Grad-Shafranov numericamente. Tampoco incluye
presion termica, inercia, resistividad, transporte, estabilidad, calentamiento,
pared, bobinas, neutrones ni ingenieria de reactor. Un campo force-free no
demuestra que un plasma de fusion quede confinado en condiciones realistas.

## Ejecutar

Desde esta carpeta, en Linux, macOS o Windows con Python 3.10 o posterior:

```text
python -m unittest discover -s tests -v
python -m magconfine --output results
```

El segundo comando crea los datos y el visor autónomo `results/index.html`.
Abre ese archivo con doble clic en Firefox, Chrome, Edge o Safari; no hace
falta instalar paquetes ni iniciar un servidor web. También se puede abrir
directamente el visor ya incluido en `results/index.html`.

En Windows, si el comando `python` no se reconoce, prueba `py` en su lugar.
Para regenerar los resultados, abre una ventana de terminal en esta carpeta y
ejecuta los dos comandos anteriores. Se pueden cambiar la escala geométrica y
la amplitud:

```text
python -m magconfine --radius 0.5 --b0 2.0 --output results_small
```

Las escalas no representan un diseño de reactor. `radius` se expresa en una
unidad de longitud elegida por el usuario y `b0` en una unidad de campo.

## Usar el visor

- Arrastra con el botón izquierdo para girar la cámara.
- Usa la rueda del ratón o el gesto de pellizco en una pantalla táctil para
  acercar y alejar; con el botón derecho puedes desplazar la vista.
- Activa o desactiva líneas, flechas de B, superficie y ejes en el panel.
- Pulsa **Guardar PNG** para exportar una imagen de la vista actual.
- **Restablecer vista** devuelve la cámara al encuadre inicial.

La esfera, las líneas y las flechas se derivan de la solución calculada por
`SpheromakField`. Las líneas se integran con Runge-Kutta de orden 4 usando
`B/|B|`; se muestran con muestreo reducido para que el navegador responda con
fluidez. La proyección, el mallado de superficie, los colores y los símbolos
son recursos visuales aproximados. No son trayectorias de partículas ni
simulan el movimiento del plasma.

## Pruebas y criterios

Las pruebas comparan diferencias finitas cartesianas con las ecuaciones
analiticas en puntos interiores:

- divergencia numerica de B compatible con cero;
- rotacional numerico de B compatible con `lambda B`;
- campo normal nulo en la frontera esferica;
- normalizacion del campo en el centro y rechazo de parametros invalidos.

Las derivadas numericas prueban consistencia a precision finita; no equivalen a
validar un codigo MHD, contrastarlo con un experimento o demostrar estabilidad.
Las tolerancias estan en `tests/test_field.py` y usan unidades normalizadas.
Las pruebas también comprueban que las líneas parten de semillas interiores,
permanecen en la esfera dentro de la tolerancia y que las flechas se generan
con la dirección calculada por el modelo.

## OFT: decision para esta etapa

Open FUSION Toolkit es una opcion razonable para una fase posterior: su
documentacion lista TokaMaker (equilibrio Grad-Shafranov axisimetrico con
frontera libre), MUG (MHD extendida 2D/3D) y Marklin (equilibrio force-free).
La documentacion consultada no demuestra que TokaMaker modele directamente la
topologia FRC concreta; hay que verificar perfiles, topologia y condiciones de
frontera con un caso de referencia antes de adoptarlo. MUG/Marklin tienen
alcances diferentes y no deben tratarse como solvers universales.

La compilacion Linux oficial requiere `make`, CMake, m4, zlib, git y
compiladores C/C++/Fortran (GCC 9+, recomiendan 12+). Para el interfaz Python
se indican NumPy, Matplotlib y h5py; para TokaMaker se recomienda construir o
proveer un solver disperso como UMFPACK/SuperLU y ARPACK. Hay paquetes binarios
para ciertas plataformas, pero sus versiones y arquitecturas deben verificarse
antes de elegir una. En este entorno no hay OFT instalado ni se ha compilado o
ejecutado; por tanto este proyecto no afirma compatibilidad probada con OFT.

Para este primer test elegimos el benchmark analitico porque evita que un fallo
de instalacion o una topologia no admitida se interprete como resultado fisico.
La siguiente ampliacion deberia ser un caso Grad-Shafranov axisimetrico de
referencia y, si un solver lo admite correctamente, el equilibrio FRC. Despues
se puede contrastar el caso con OFT y revisar convergencia de malla y perfiles.

## Fuentes

- OFT, codigo y descripcion oficial de componentes: <https://github.com/OpenFUSIONToolkit/OpenFUSIONToolkit>
- Requisitos Linux de construccion OFT: <https://github.com/OpenFUSIONToolkit/OpenFUSIONToolkit/wiki/Building-OFT-on-Linux>
- Publicacion de referencia del equilibrio force-free en una esfera:
  Chandrasekhar & Kendall, "On force-free magnetic fields", Astrophysical
  Journal 126 (1957), <https://ui.adsabs.harvard.edu/abs/1957ApJ...126..457C/abstract>.
- Jackson, *Classical Electrodynamics*, para las ecuaciones de Maxwell y fuerza
  de Lorentz; la prueba implementada se limita a estas identidades clasicas.

## Estructura

```text
magconfine/       solucion analitica y CLI
tests/            pruebas numericas y de parametros
results/          datos CSV/JSON y visor HTML generado por la CLI
docs/             presentación y versión estática para GitHub Pages
scripts/          herramientas locales de generación del sitio
```

`magconfine/field.py` contiene la física de referencia;
`magconfine/visualization.py` calcula líneas y muestras y genera el HTML;
`magconfine/viewer_template.py` contiene la interfaz del navegador. Esta
separación permite añadir después otros solvers y geometrías sin confundir
resultados físicos con su representación.

## Estado de licencia

El proyecto no declara una licencia de redistribución, por lo que su código no
debe tratarse todavía como software de código abierto reutilizable. Las
dependencias actuales son solo la biblioteca estándar de Python; la licencia
del proyecto debe aprobarse antes de publicarlo o compartir el código.

## Visualizador con partículas

La versión descargable actual se llama
`campo-magnetico-con-particulas.html`. Se abre directamente en Microsoft Edge
sin instalar paquetes ni iniciar un servidor. Conserva el campo magnético,
líneas, flechas, superficie, controles de cámara y exportación PNG.

Los controles nuevos permiten cambiar entre:

- rotación orbital;
- rotación libre tipo trackball;
- rotación restringida a un eje.

En la sección de partículas pueden modificarse velocidad inicial, relación
carga/masa relativa, paso de tiempo y pasos por imagen. Los botones Iniciar,
Pausar y Reiniciar controlan la integración. Las partículas doradas usan carga
positiva; las azules, carga negativa. Cuando una posición atraviesa el radio
exterior, el visor la marca como saliente y deja de integrarla.

La trayectoria se integra con el algoritmo Boris en unidades normalizadas.
Esto es una simulación clásica de partículas individuales en un campo magnético
estático. No incluye colisiones, campos eléctricos externos, presión,
movimiento colectivo, turbulencia, transporte ni estabilidad MHD.

## Sitio público con GitHub Pages

La carpeta `docs/` contiene la página de presentación (`docs/index.html`) y el
simulador de dirección estable (`docs/simulator/index.html`). La publicación
desde rama, carpeta `/docs` no requiere herramientas de compilación ni
servicios externos.

Para actualizar el simulador antes de publicar:

```text
python scripts/build_site.py
python -m unittest discover -s tests -v
```

En GitHub, habilita **Settings → Pages → Build and deployment → Deploy from a
branch**, elige `main` y `/docs` y pulsa **Save**. Los cambios en `docs/` se
publicarán automáticamente en la misma URL. GitHub Pages está disponible
gratuitamente para repositorios públicos bajo GitHub Free; la configuración
inicial de Pages necesita permisos de administración del repositorio.

## Primera búsqueda automática

Ejecuta una evolución diferencial reproducible desde la raíz del proyecto:

```text
python scripts/run_optimizer.py --seed 2026 --population 12 --generations 8
python scripts/build_site.py
python -m unittest discover -s tests -v
```

El resultado detallado queda en `results/optimization.json` y
`docs/optimization.json`. La búsqueda admite campos esférico force-free,
uniforme axial y cuadrupolo lineal de vacío. El cuadrupolo es una
aproximación local analítica, no un diseño de bobinas. Los parámetros,
límites, métrica y semillas quedan registrados en el JSON.

No confundir el resultado de partículas con confinamiento colectivo ni con
viabilidad de un reactor. Los candidatos se pueden cargar o exportar desde el
visualizador web, pero esa función muestra datos calculados y no ejecuta una
optimización compleja dentro del navegador.

## Comparación científica controlada

Para repetir el primer ensayo comparativo y regenerar su informe:

```text
python scripts/run_comparison.py
python scripts/build_experiment_report.py
python -m unittest discover -s tests -v
```

La comparación histórica usa tres semillas, 24 partículas por semilla, volumen
esférico común, energía cinética inicial común, `|q/m|` común, campo RMS
volumétrico normalizado y dos pasos temporales. Los datos se guardan en
`results/equal_budget_comparison.json`; el informe está en `EXPERIMENTS.md`
y en `docs/experiments/`. Esos archivos conservan la versión anterior del
integrador y una búsqueda cuya penalización favorecía al campo uniforme. No
son una clasificación imparcial; véase la auditoría posterior.

## Investigación con bobinas externas

El informe [COIL_RESEARCH.md](COIL_RESEARCH.md) explica las correcciones,
la búsqueda de 100 diseños de filamentos ideales, su comparación independiente
y sus límites. Para reproducirla y abrir el visor local:

```sh
python -m unittest discover -s tests -v
python scripts/run_coil_search.py
python scripts/build_coil_viewer.py
```

Abra `docs/coil-designs/index.html`. La búsqueda usa un dominio y RMS comunes,
pero no comprueba la energía total exterior ni la constructibilidad de las
bobinas. No simula plasma colectivo ni demuestra viabilidad de un reactor.

## Investigación evolutiva e historial

Genera el panel público y el historial de experimentos con:

```sh
python scripts/build_research_archive.py
python scripts/build_evolution_viewer.py
```

Consulta y compara las generaciones en `docs/research/`; allí se archivan
copias descargables de los datos con hashes SHA-256 y su estado de validación.

### SIMSOPT opcional

El adaptador `magconfine/simsopt_bridge.py` convierte los lazos planos en
curvas de Fourier y ofrece comparación de Biot–Savart con SIMSOPT. La
dependencia no está instalada aquí, así que no hay resultados comparativos.
En un entorno con los requisitos oficiales puedes ejecutar:

```sh
python scripts/run_simsopt_comparison.py
```

Si la importación falla, el comando informa el error y no sustituye el
cálculo de SIMSOPT por el motor local. DESC no está integrado ni ejecutado;
sus capacidades y restricciones están descritas en `COIL_RESEARCH.md` y
`COLLECTIVE_PLASMA.md`.

## Primer benchmark colectivo MHD

El caso de Harris incorpora presión, densidad y corriente en equilibrio
estático con un campo que invierte dirección en una lámina plana. Es un
benchmark analítico, no una geometría cerrada ni una simulación dinámica.
Consulte [COLLECTIVE_PLASMA.md](COLLECTIVE_PLASMA.md) para sus ecuaciones,
validación, límites y estado de instalación de DESC/SIMSOPT.

Para regenerar los perfiles y el visor autónomo:

```sh
python scripts/run_collective_benchmark.py
python scripts/build_collective_viewer.py
python -m unittest discover -s tests -v
```

Los datos están en `results/collective_harris_sheet.json` y
`docs/collective/data/`; la visualización está en `docs/collective/`.
