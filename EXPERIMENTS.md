# Experimento: comparación equitativa de campos magnéticos

> **Nota histórica (20-12-2026):** estos datos se calcularon con el integrador anterior, de primer orden en campos no uniformes. La búsqueda también favorecía arbitrariamente al campo uniforme. No interprete la candidata elegida como resultado imparcial; consulte `COIL_RESEARCH.md` para la auditoría posterior y los nuevos resultados.

- **Fecha (UTC):** 2026-12-19T23:29:16+00:00
- **Estado:** simulación numérica exploratoria; no es un descubrimiento ni una demostración de reactor.

## Resumen

La búsqueda corregida seleccionó un campo uniforme al optimizar retención de partículas de prueba. En una comparación de prueba con semillas reservadas e igual volumen y presupuesto magnético, la configuración esférica inicial retuvo más partículas. La candidata seleccionada se convierte, al imponer el mismo dominio, en el mismo campo uniforme de referencia; por tanto, no es una geometría nueva ni mejora la referencia.

La búsqueda anterior había presentado un esférico (`R=1.216`, campo central `1.156`) con 75% de retención en solo cuatro partículas de entrenamiento. Al normalizarlo al mismo radio y RMS que el esférico base, su forma espacial es la misma; en la muestra nueva esa familia dio 46/72 (63,9%), no se reprodujo el 75% previo. La familia esférica sí supera al uniforme en esta muestra pequeña, pero esa diferencia no valida la puntuación antigua ni prueba una mejora física.

## Auditoría y correcciones

La versión anterior podía variar simultáneamente el radio y la intensidad de campo, usar solo cuatro trayectorias de entrenamiento y penalizar débilmente la intensidad mediante una penalización que se saturaba. Además, cuando ninguna partícula salía, el tiempo medio de salida vacío se convertía en cero, castigando retenciones completas.

Se corrigió el protocolo del optimizador: el campo RMS volumétrico queda fijado en 1 unidad normalizada para todas las familias; el optimizador usa 24 partículas de entrenamiento con una semilla fija; el tiempo de residencia de las partículas que no salen se censura al horizonte completo; y el coste magnético se aproxima mediante energía proporcional a `R³` con RMS constante. La búsqueda modifica solo la familia analítica y el radio entre 0,75 y 1,25. No optimiza amplitud ni distribución interna del campo.

La búsqueda reproducible evaluó 108 candidatos con semilla 2026. Mejor candidato: **uniform**, radio de búsqueda 1.2411 (24,1% mayor que la referencia de radio 1), presupuesto RMS 1.0. El resultado no es más compacto. Ese radio se remapea a 1.0 en el experimento comparativo.

## Modelos y protocolo

| Caso | Modelo | Interpretación |
|---|---|---|
| A | Campo uniforme axial | Referencia analítica exacta; la esfera es solo frontera de observación, no una superficie magnética cerrada. |
| B | Esférico force-free inicial | Campo analítico con `div(B)=0`, `curl(B)=λB` y campo normal cero en su frontera. |
| C | Mejor familia del optimizador: uniform | Reescalada al mismo dominio y RMS; en esta ejecución coincide con A. |

Dominio esférico común `R=1.0`; campo RMS volumétrico objetivo 1.0; 24 partículas por semilla, tres semillas (11, 22, 33), cargas balanceadas, rapidez fija 0.35, energía cinética inicial 0.061250, `|q/m|=2.0`. Horizonte `T=4.0` unidades normalizadas; pasos `Δt=[0.004, 0.002]`. Todos los modelos reciben las mismas condiciones iniciales de cada semilla.

El RMS del campo se aproxima por cubatura cartesiana de puntos medios dentro de la misma esfera. Las comprobaciones con resoluciones 24 y 36 difieren menos de 0,3% para los modelos usados.

## Retención

| Configuración | Δt | Retenidas | Porcentaje | IC 95% Wilson | Salida media* | Deriva máxima de energía |
|---|---:|---:|---:|---:|---:|---:|
| Uniforme | 0.004 | 38/72 | 52.8% | 41.4%–63.9% | 2.4605 | 4.76e-15 |
| Uniforme | 0.002 | 38/72 | 52.8% | 41.4%–63.9% | 2.4605 | 9.52e-15 |
| Esférico inicial | 0.004 | 46/72 | 63.9% | 52.4%–74.0% | 1.8906 | 8.61e-15 |
| Esférico inicial | 0.002 | 46/72 | 63.9% | 52.4%–74.0% | 1.8918 | 6.68e-15 |
| Mejor del optimizador (igualado) | 0.004 | 38/72 | 52.8% | 41.4%–63.9% | 2.4605 | 4.76e-15 |
| Mejor del optimizador (igualado) | 0.002 | 38/72 | 52.8% | 41.4%–63.9% | 2.4605 | 9.52e-15 |

*Tiempo medio de salida entre las partículas que sí cruzaron la frontera; las no salidas se tratan como datos censurados y no se promedian como cero. Los intervalos Wilson reflejan solo incertidumbre de muestreo binomial y no errores del modelo.

La esfera retuvo 46/72 (63,9%) en ambas resoluciones, frente a 38/72 (52,8%) para el uniforme. C y A coinciden exactamente, porque la mejor familia seleccionada fue también uniforme. La diferencia es de 8 partículas (11,1 puntos porcentuales) en esta muestra; el intervalo de confianza de A se solapa con el de B, por lo que la muestra no permite afirmar una diferencia generalizable.

Resultados por semilla (Δt=0,004):

| Semilla | Uniforme | Esférico | Diferencia (esférico−uniforme) |
|---:|---:|---:|---:|
| 11 | 15/24 | 16/24 | +1 |
| 22 | 10/24 | 17/24 | +7 |
| 33 | 13/24 | 13/24 | +0 |

La ventaja observada del esférico aparece en dos semillas y empata en una; esto es una señal exploratoria, no evidencia suficiente para generalizar. Las mismas semillas se usan como bloques emparejados, aunque el Wilson presentado arriba resume partículas y no sustituye un análisis estadístico con muchas semillas.

## Convergencia y leyes electromagnéticas

Al reducir `Δt` de 0,004 a 0,002, el conteo retenido permaneció idéntico. La salida media cambió menos de 0,0011 unidades de tiempo. La deriva relativa máxima de energía cinética fue del orden de `10⁻¹⁴`, coherente con la rotación magnética que no realiza trabajo y la precisión de coma flotante del empujador Boris.

Para la candidata del optimizador también se usaron 24 partículas nuevas (semilla 909), en el radio propio optimizado 1.2411, manteniendo el campo RMS fijado. El conteo fue:

| Δt | Retenidas | Tiempo medio de salida | Deriva máxima energía |
|---:|---:|---:|---:|
| 0.002 | 14/24 (58.3%) | 3.1491 | 6.00e-15 |
| 0.001 | 14/24 (58.3%) | 3.1491 | 1.74e-14 |

Los dos pasos dan el mismo porcentaje y salidas medias próximas. Esta prueba retiene el radio de búsqueda del ganador y no es una comparación a volumen común; sirve como comprobación de resolución/semilla, no como prueba de compactación.

| Campo | RMS (malla 24) | RMS (malla 36) | max `|div B|` | max residuo de `curl B` |
|---|---:|---:|---:|---:|
| quadrupole | 0.998620 | 1.000469 | 1.39e-12 | 0.00e+00 |
| spheromak | 1.002601 | 1.000730 | 4.44e-11 | 1.69e-09 |
| uniform | 1.000000 | 1.000000 | 0.00e+00 | 0.00e+00 |

Las identidades del campo esférico se comprobaron por diferencias finitas con `curl(B)=λB`; el uniforme y cuadrupolo local cumplen `curl(B)=0`. El cuadrupolo es una solución local de vacío con fuentes fuera del dominio; no es una propuesta de bobinas ni se incluyó como ganador del optimizador.

## Qué muestra y qué no muestra

- **Comprobado:** ejecución reproducible en el modelo de partículas de prueba; condiciones idénticas; energía inicial idéntica; presupuestos RMS equivalentes; conteos estables al reducir `Δt`; residuos de Maxwell pequeños en puntos interiores.
- **Resultado del modelo, no descubrimiento:** la esfera inicial superó al campo uniforme en esta muestra concreta de partículas individuales.
- **No comprobado:** retención de un plasma colectivo, confinamiento energético, estabilidad MHD, calentamiento, radiación, pérdidas, materiales, potencia neta, construcción de bobinas o compacidad de un reactor.
- Las partículas son no relativistas en unidades normalizadas, no interactúan entre sí y no modifican el campo. Las fronteras se consideran superficies de escape. No hay campos eléctricos ni colisiones.
- La aproximación cúbica de energía magnética usa `B_RMS²·R³`; no incluye geometría de bobinas ni corrientes. El modelo esférico estático no incorpora presión finita.

## Recomendación

No afirmar que el optimizador halló una configuración superior ni más compacta. El ganador tiene radio de búsqueda mayor que la referencia y su familia, al normalizar a volumen común, coincide exactamente con el campo uniforme base: no es una geometría nueva ni mejora la referencia. La esfera inicial tuvo mayor retención en esta muestra reservada, pero con tres semillas no basta para una conclusión general. El siguiente experimento útil es ampliar las semillas y verificar órbitas con un integrador independiente; antes de una conclusión de reactor hay que resolver equilibrio MHD con presión y estabilidad en un solver validado, e incluir transporte y pérdidas energéticas.

Los datos completos, semillas, cada corrida, presupuesto y chequeos numéricos están en `results/equal_budget_comparison.json`; el historial de búsqueda y sus límites están en `results/optimization.json`.

Para evaluar una máquina real aún faltan: distribución y respuesta colectiva del plasma; equilibrio con presión y corriente; estabilidad MHD; transporte y tiempo de confinamiento energético; radiación y pérdidas; calentamiento; corrientes y geometría de bobinas; esfuerzos y límites de materiales; y balance de potencia completo.
