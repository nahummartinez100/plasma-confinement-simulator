# Primer modelo colectivo: equilibrio MHD estático 1D

## Conclusión

Se incorporó un benchmark analítico de plasma colectivo: la lámina de
corriente de Harris. A diferencia del modelo de partículas de prueba, contiene
una densidad, una presión y una corriente que se equilibran con el campo
magnético. Es un equilibrio estático unidimensional, no una simulación
dinámica ni un diseño de confinamiento cerrado.

El cálculo es verificable con la biblioteca estándar de Python y no requiere
dependencias. Las dos herramientas científicas externas siguen sin ejecutarse:
DESC no está instalado y la integración SIMSOPT existente no se ha comparado
en runtime con SIMSOPT. No se fabrican resultados para cubrir esa carencia.

## Modelo y resultados

En coordenada transversal `x`, con invariancia en `y` y `z`:

```text
B = (0, B0 tanh(x/a), 0)
p = B0^2/(2 mu0) sech^2(x/a)
J = (0, 0, B0/(mu0 a) sech^2(x/a))
n = p/(kB T), con temperatura constante
```

En unidades normalizadas por defecto, `mu0=1`, `kB*T=1`, `a=1` y `B0=1`.
La ecuación estática de un fluido es `grad(p)=J×B`; Maxwell requiere
`div(B)=0` y `mu0 J=curl(B)`. La suma `p+|B|²/(2 mu0)` es constante. El
campo invierte dirección a través de la lámina, se anula en su plano central
y la densidad y la presión alcanzan allí su máximo. Con temperatura constante,
densidad y presión comparten la misma forma espacial.

La ejecución registrada en `results/collective_harris_sheet.json` usa 161
puntos entre `x/a=-4` y `x/a=4`. En ese conjunto, el residuo analítico máximo
de fuerza es 0, la variación máxima de presión total es
`1.11e-16` y `div(B)` es cero por la forma del campo. Al usar diferencias
finitas centradas, reducir el paso a la mitad disminuye los residuos de la
ley de Ampère y de fuerza aproximadamente por cuatro (segundo orden). El
residuo de fuerza medido pasa de `3.40e-5` a `8.49e-6` en unidades
normalizadas. Estos resultados verifican las ecuaciones del benchmark, no un
solver general ni un plasma experimental.

El visor `docs/collective/index.html` muestra el corte `x-z` coloreado por
densidad y una vista 3D estática del prisma de cálculo. El prisma es solo un
recorte visual finito de la lámina matemáticamente infinita; no es una pared ni
la frontera física de un plasma confinado. Los ejes están definidos con +x a
la derecha y +z hacia arriba; +y entra en la pantalla y −y sale. Así, donde
`B_y>0` se usa ⊗ (entra) y donde `B_y<0` se usa ⊙ (sale). La página compara
dos conjuntos de parámetros del mismo modelo (`a`, `B0`, `kBT`; `mu0` queda
fijo) y actualiza volúmenes y perfiles con las fórmulas analíticas. Esto
compara escalas del caso, no topologías ni diseños distintos. No anima el
plasma ni dibuja bobinas; el modelo no calcula fuentes externas.

## Límite científico del benchmark

El caso de Harris es una lámina plana idealizada e infinita, no una esfera ni
un toro. Carece de superficies magnéticas cerradas que confinen el plasma en
tres dimensiones. No incluye inercia, velocidades, perturbaciones, estabilidad,
transporte, resistividad, colisiones, radiación, calentamiento ni geometría
de bobinas. Por ello no debe emplearse como función objetivo del optimizador
de diseños ni interpretarse como una mejora hacia un reactor.

La fuente histórica es el equilibrio de lámina de plasma descrito por Harris
en 1962; su solución cinética exacta aporta una referencia independiente para
la forma de las distribuciones. Aquí se usa además como benchmark de equilibrio
de fluido ideal con una relación isoterma de momentos.

## DESC: capacidades, entrada y compatibilidad

DESC es una herramienta Python abierta de equilibrio y optimización MHD 3D,
que usa métodos pseudoespectrales y diferenciación automática con JAX.
La documentación actual ofrece flujos de equilibrio de frontera fija,
continuación y frontera libre con campo externo. La frontera fija puede
iniciarse desde un archivo VMEC o desde coeficientes de una superficie de
Fourier para `R(theta,zeta)` y `Z(theta,zeta)`. El equilibrio también necesita
resoluciones radial/poloidal/toroidal, flujo toroidal total, y perfiles como
presión e `iota` (rotacional transformada) o corriente, según el flujo y las
restricciones elegidas. Una solución libre requiere además especificar el
campo externo y condiciones de frontera apropiadas. DESC guarda resultados
en HDF5 y ofrece análisis y comprobaciones de equilibrio.

Sus supuestos geométricos importan: la formulación estándar usa superficies
de flujo anidadas en coordenadas de flujo toroidal, con una superficie de
frontera parametrizada. Es adecuada para familias toroidales tipo tokamak y
stellarator dentro de ese supuesto; no es un lector universal de campos ni
acepta automáticamente una frontera esférica y el campo force-free del
proyecto. Las configuraciones con topología de flujo distinta, separatrices
o superficies no anidadas pueden quedar fuera de la representación. Antes de
pasar un diseño del optimizador a DESC hay que construir una superficie
compatible y validar perfiles, frontera y convergencia. Una ejecución que
converge numéricamente tampoco demuestra estabilidad.

La importación comprobó Python 3.12.3 y que no están instalados `desc`, JAX,
NumPy, SciPy ni HDF5. DESC 0.17.4 declara Python >=3.10, por lo que la versión
de Python satisface el mínimo publicado. La documentación indica que puede
instalarse con `pip install desc-opt`; el CLI acepta un archivo de entrada y
escribe una salida HDF5. La solicitud de instalación aislada fue bloqueada
por la autorización de este entorno: no se instaló ningún paquete y no se
ejecutó un ejemplo DESC. La prueba de referencia y cualquier comparación con
DESC quedan pendientes. La comprobación sin instalación
`python -m desc --help` también terminó con `No module named desc`. No se
cambió ningún manifiesto de dependencias del proyecto.

## SIMSOPT: estado

SIMSOPT sigue siendo el comparador adecuado para el campo de bobinas:
representa curvas y corrientes, y calcula el campo mediante Biot–Savart.
El puente local mapea cada lazo circular a una `CurveXYZFourier` de orden 1
y compara los campos en los mismos puntos tras normalizarlos. En esta sesión
no están instalados `simsopt`, NumPy, JAX ni SciPy. Por ello el test condicional
de comparación real no corrió y no se reporta ningún error ni precisión
numérica SIMSOPT. La búsqueda de paquetes encontró SIMSOPT 1.11.1; la
documentación oficial requiere Python >=3.10, que coincide con Python 3.12.3
del entorno, pero también sus dependencias científicas y componentes
compilados. La compatibilidad de Python o que el paquete exista en PyPI no
valida la instalación ni el adaptador. El siguiente contraste debe comprobar
curvas, signo de corriente, unidades, normalización y convergencia en
resolución de filamento/cuadratura con una tolerancia predefinida.

## Arquitectura recomendada

1. Conservar generadores de geometría y optimización como capa independiente.
2. Exportar geometría de bobinas y unidades explícitas a validadores
   independientes (primero Biot–Savart con SIMSOPT).
3. Enviar solo candidatos con una superficie de flujo admisible a un backend
   de equilibrio, como DESC para topología toroidal; registrar un rechazo
   explícito si no existe mapeo compatible.
4. Guardar para cada candidato versión exacta del solver, perfiles, frontera,
   unidades, tolerancias, resolución, residuos, balances y archivos de entrada
   y salida con hash.
5. Añadir estabilidad MHD como fase separada: un equilibrio estático no es
   prueba de estabilidad. Añadir transporte/energía solo cuando haya modelos
   y referencias verificados.
6. La selección evolutiva debe usar solamente métricas con validación y
   restricciones calculables. No reutilizar la retención de partículas como
   sustituto de confinamiento de energía o estabilidad colectiva.

Para configuraciones esféricas o FRC, una herramienta axisimétrica que resuelva
el equilibrio Grad–Shafranov con perfiles y frontera compatibles puede ser un
paso más pertinente que forzar el diseño a una coordenada toroidal. DESC no
se descarta: se propone primero reproducir uno de sus casos toroidales
documentados y medir qué familia de superficies admite, antes de conectarlo al
optimizador.

## Reproducir

Desde la raíz del proyecto:

```sh
python scripts/run_collective_benchmark.py
python scripts/build_collective_viewer.py
python -m unittest discover -s tests -v
```

El primer comando genera el JSON de perfiles y validación. El segundo crea
una página HTML autónoma y una copia descargable del JSON bajo `docs/`.

## Fuentes

- DESC, documentación oficial y tutoriales de equilibrio:
  <https://desc-docs.readthedocs.io/>
- DESC, repositorio, instalación y pruebas:
  <https://github.com/PlasmaControl/DESC>
- DESC, tutorial de equilibrio básico y superficies de Fourier:
  <https://unalmis.github.io/DESC/notebooks/tutorials/basic_equilibrium.html>
- Conlin et al., “DESC: A stellarator equilibrium solver”, *Journal of Plasma
  Physics* 2023; preprint/registro:
  <https://www.osti.gov/pages/servlets/purl/1815375>
- SIMSOPT, documentación de campos:
  <https://simsopt.readthedocs.io/latest/fields.html>
- SIMSOPT, instalación oficial:
  <https://simsopt.readthedocs.io/latest/installation.html>
- Harris, E. G. (1962), “On a plasma sheath separating regions of oppositely
  directed magnetic field”, *Il Nuovo Cimento* 23, 115–121:
  <https://www.osti.gov/biblio/4782949>
- PlasmaPy, definición de Harris sheet como equilibrio MHD 1D y perfiles:
  <https://docs.plasmapy.org/en/stable/api/plasmapy.plasma.equilibria1d.HarrisSheet.html>
