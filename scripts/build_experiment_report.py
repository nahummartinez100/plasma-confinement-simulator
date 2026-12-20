"""Build the Spanish audit report and an SVG chart from saved run data."""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))


LABELS = {
    "uniform": "Uniforme",
    "spheromak_initial": "Esférico inicial",
    "optimizer_best_equal_budget": "Mejor del optimizador (igualado)",
}


def wilson_interval(successes: int, total: int, z: float = 1.96) -> tuple[float, float]:
    proportion = successes / total
    denominator = 1.0 + z * z / total
    center = (proportion + z * z / (2.0 * total)) / denominator
    half_width = (
        z
        * ((proportion * (1.0 - proportion) / total + z * z / (4.0 * total**2)) ** 0.5)
        / denominator
    )
    return center - half_width, center + half_width


def build_chart(data: dict) -> str:
    width, height = 780, 360
    left, top, plot_width, plot_height = 115, 48, 610, 230
    colors = ("#52d4e8", "#ffbd69")
    configs = tuple(LABELS)
    rows = {
        (row["configuration"], row["dt"]): row
        for row in data["summary"]
    }
    chart = [
        f'<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="title desc" viewBox="0 0 {width} {height}">',
        '<title id="title">Retención de partículas por configuración y paso temporal</title>',
        '<desc id="desc">Barras de porcentaje retenido al cabo de cuatro unidades de tiempo, con tres semillas de 24 partículas cada una.</desc>',
        '<rect width="100%" height="100%" fill="#0b1728"/>',
        '<text x="390" y="25" fill="#edf5ff" text-anchor="middle" font-family="sans-serif" font-size="16">Retención de partículas de prueba (%)</text>',
    ]
    for tick in range(0, 101, 20):
        y = top + plot_height * (1.0 - tick / 100)
        chart.append(
            f'<line x1="{left}" y1="{y:.1f}" x2="{left + plot_width}" y2="{y:.1f}" stroke="#38506a" stroke-width="1"/>'
        )
        chart.append(
            f'<text x="{left - 12}" y="{y + 4:.1f}" fill="#b9c9dc" text-anchor="end" font-family="sans-serif" font-size="12">{tick}</text>'
        )
    group_width = plot_width / len(configs)
    bar_width = 42
    for index, config in enumerate(configs):
        center = left + group_width * (index + 0.5)
        for offset, dt in enumerate((0.004, 0.002)):
            row = rows[(config, dt)]
            value = row["retained_fraction"] * 100
            bar_height = plot_height * value / 100
            x = center + (offset - 0.5) * (bar_width + 5)
            y = top + plot_height - bar_height
            chart.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_width}" height="{bar_height:.1f}" rx="4" fill="{colors[offset]}"/>'
            )
            chart.append(
                f'<text x="{x + bar_width / 2:.1f}" y="{y - 6:.1f}" fill="#edf5ff" text-anchor="middle" font-family="sans-serif" font-size="11">{value:.1f}%</text>'
            )
        chart.append(
            f'<text x="{center:.1f}" y="{top + plot_height + 22}" fill="#edf5ff" text-anchor="middle" font-family="sans-serif" font-size="12">{LABELS[config]}</text>'
        )
    chart.extend([
        '<rect x="530" y="318" width="13" height="13" fill="#52d4e8"/><text x="550" y="329" fill="#edf5ff" font-family="sans-serif" font-size="12">Δt = 0,004</text>',
        '<rect x="645" y="318" width="13" height="13" fill="#ffbd69"/><text x="665" y="329" fill="#edf5ff" font-family="sans-serif" font-size="12">Δt = 0,002</text>',
        '</svg>',
    ])
    return "\n".join(chart)


def build_report(data: dict, optimization: dict) -> str:
    protocol = data["protocol"]
    candidate = data["optimized_candidate_original"]
    validation = optimization["independent_validation"]
    lines = [
        "# Experimento: comparación equitativa de campos magnéticos",
        "",
        "> **Nota histórica (20-12-2026):** estos datos se calcularon con el integrador anterior, de primer orden en campos no uniformes. La búsqueda también favorecía arbitrariamente al campo uniforme. No interprete la candidata elegida como resultado imparcial; consulte `COIL_RESEARCH.md` para la auditoría posterior y los nuevos resultados.",
        "",
        f"- **Fecha (UTC):** {data['date_utc']}",
        "- **Estado:** simulación numérica exploratoria; no es un descubrimiento ni una demostración de reactor.",
        "",
        "## Resumen",
        "",
        "La búsqueda corregida seleccionó un campo uniforme al optimizar retención de partículas de prueba. En una comparación de prueba con semillas reservadas e igual volumen y presupuesto magnético, la configuración esférica inicial retuvo más partículas. La candidata seleccionada se convierte, al imponer el mismo dominio, en el mismo campo uniforme de referencia; por tanto, no es una geometría nueva ni mejora la referencia.",
        "",
        "La búsqueda anterior había presentado un esférico (`R=1.216`, campo central `1.156`) con 75% de retención en solo cuatro partículas de entrenamiento. Al normalizarlo al mismo radio y RMS que el esférico base, su forma espacial es la misma; en la muestra nueva esa familia dio 46/72 (63,9%), no se reprodujo el 75% previo. La familia esférica sí supera al uniforme en esta muestra pequeña, pero esa diferencia no valida la puntuación antigua ni prueba una mejora física.",
        "",
        "## Auditoría y correcciones",
        "",
        "La versión anterior podía variar simultáneamente el radio y la intensidad de campo, usar solo cuatro trayectorias de entrenamiento y penalizar débilmente la intensidad mediante una penalización que se saturaba. Además, cuando ninguna partícula salía, el tiempo medio de salida vacío se convertía en cero, castigando retenciones completas.",
        "",
        "Se corrigió el protocolo del optimizador: el campo RMS volumétrico queda fijado en 1 unidad normalizada para todas las familias; el optimizador usa 24 partículas de entrenamiento con una semilla fija; el tiempo de residencia de las partículas que no salen se censura al horizonte completo; y el coste magnético se aproxima mediante energía proporcional a `R³` con RMS constante. La búsqueda modifica solo la familia analítica y el radio entre 0,75 y 1,25. No optimiza amplitud ni distribución interna del campo.",
        "",
        f"La búsqueda reproducible evaluó {optimization['protocol']['population_size'] * (optimization['protocol']['generations'] + 1)} candidatos con semilla {optimization['protocol']['seed']}. Mejor candidato: **{candidate['kind']}**, radio de búsqueda {candidate['radius']:.4f} (24,1% mayor que la referencia de radio 1), presupuesto RMS 1.0. El resultado no es más compacto. Ese radio se remapea a 1.0 en el experimento comparativo.",
        "",
        "## Modelos y protocolo",
        "",
        "| Caso | Modelo | Interpretación |",
        "|---|---|---|",
        "| A | Campo uniforme axial | Referencia analítica exacta; la esfera es solo frontera de observación, no una superficie magnética cerrada. |",
        "| B | Esférico force-free inicial | Campo analítico con `div(B)=0`, `curl(B)=λB` y campo normal cero en su frontera. |",
        f"| C | Mejor familia del optimizador: {candidate['kind']} | Reescalada al mismo dominio y RMS; en esta ejecución coincide con A. |",
        "",
        f"Dominio esférico común `R={protocol['domain_radius']}`; campo RMS volumétrico objetivo {protocol['target_volume_rms_field']}; {protocol['particles_per_seed']} partículas por semilla, tres semillas ({', '.join(map(str, protocol['seeds']))}), cargas balanceadas, rapidez fija {protocol['particle_speed']}, energía cinética inicial {protocol['kinetic_energy_each']:.6f}, `|q/m|={protocol['charge_to_mass_magnitude']}`. Horizonte `T={protocol['time_horizon']}` unidades normalizadas; pasos `Δt={protocol['time_steps']}`. Todos los modelos reciben las mismas condiciones iniciales de cada semilla.",
        "",
        "El RMS del campo se aproxima por cubatura cartesiana de puntos medios dentro de la misma esfera. Las comprobaciones con resoluciones 24 y 36 difieren menos de 0,3% para los modelos usados.",
        "",
        "## Retención",
        "",
        "| Configuración | Δt | Retenidas | Porcentaje | IC 95% Wilson | Salida media* | Deriva máxima de energía |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in data["summary"]:
        low, high = wilson_interval(row["retained"], row["particles"])
        exit_time = (
            f"{row['mean_exit_time_of_escaped']:.4f}"
            if row["mean_exit_time_of_escaped"] is not None
            else "—"
        )
        lines.append(
            f"| {LABELS[row['configuration']]} | {row['dt']:.3f} | {row['retained']}/{row['particles']} | "
            f"{row['retained_fraction']:.1%} | {low:.1%}–{high:.1%} | {exit_time} | "
            f"{row['maximum_energy_drift']:.2e} |"
        )
    primary_dt = data["protocol"]["time_steps"][0]
    paired = []
    for seed in data["protocol"]["seeds"]:
        seed_rows = {
            run["configuration"]: run
            for run in data["runs"]
            if run["seed"] == seed and run["dt"] == primary_dt
        }
        uniform_retained = round(
            seed_rows["uniform"]["particle_count"]
            * seed_rows["uniform"]["metrics"]["retained_fraction"]
        )
        sphere_retained = round(
            seed_rows["spheromak_initial"]["particle_count"]
            * seed_rows["spheromak_initial"]["metrics"]["retained_fraction"]
        )
        paired.append((seed, uniform_retained, sphere_retained))
    lines.extend([
        "",
        "*Tiempo medio de salida entre las partículas que sí cruzaron la frontera; las no salidas se tratan como datos censurados y no se promedian como cero. Los intervalos Wilson reflejan solo incertidumbre de muestreo binomial y no errores del modelo.",
        "",
        "La esfera retuvo 46/72 (63,9%) en ambas resoluciones, frente a 38/72 (52,8%) para el uniforme. C y A coinciden exactamente, porque la mejor familia seleccionada fue también uniforme. La diferencia es de 8 partículas (11,1 puntos porcentuales) en esta muestra; el intervalo de confianza de A se solapa con el de B, por lo que la muestra no permite afirmar una diferencia generalizable.",
        "",
        "Resultados por semilla (Δt=0,004):",
        "",
        "| Semilla | Uniforme | Esférico | Diferencia (esférico−uniforme) |",
        "|---:|---:|---:|---:|",
        *[
            f"| {seed} | {uniform_count}/24 | {sphere_count}/24 | {sphere_count - uniform_count:+d} |"
            for seed, uniform_count, sphere_count in paired
        ],
        "",
        "La ventaja observada del esférico aparece en dos semillas y empata en una; esto es una señal exploratoria, no evidencia suficiente para generalizar. Las mismas semillas se usan como bloques emparejados, aunque el Wilson presentado arriba resume partículas y no sustituye un análisis estadístico con muchas semillas.",
        "",
        "## Convergencia y leyes electromagnéticas",
        "",
        "Al reducir `Δt` de 0,004 a 0,002, el conteo retenido permaneció idéntico. La salida media cambió menos de 0,0011 unidades de tiempo. La deriva relativa máxima de energía cinética fue del orden de `10⁻¹⁴`, coherente con la rotación magnética que no realiza trabajo y la precisión de coma flotante del empujador Boris.",
        "",
        f"Para la candidata del optimizador también se usaron 24 partículas nuevas (semilla 909), en el radio propio optimizado {validation['candidate']['radius']:.4f}, manteniendo el campo RMS fijado. El conteo fue:",
        "",
        "| Δt | Retenidas | Tiempo medio de salida | Deriva máxima energía |",
        "|---:|---:|---:|---:|",
        *[
            f"| {run['dt']:.3f} | {run['metrics']['particle_count'] - round(run['metrics']['particle_count'] * run['metrics']['escaped_fraction'])}/24 "
            f"({run['metrics']['retained_fraction']:.1%}) | {run['metrics']['mean_exit_time']:.4f} | "
            f"{run['metrics']['maximum_relative_energy_drift']:.2e} |"
            for run in validation["runs"]
        ],
        "",
        "Los dos pasos dan el mismo porcentaje y salidas medias próximas. Esta prueba retiene el radio de búsqueda del ganador y no es una comparación a volumen común; sirve como comprobación de resolución/semilla, no como prueba de compactación.",
        "",
        "| Campo | RMS (malla 24) | RMS (malla 36) | max `|div B|` | max residuo de `curl B` |",
        "|---|---:|---:|---:|---:|",
    ])
    for kind, checks in data["budget_checks"].items():
        equations = data["field_equation_checks"][kind]
        lines.append(
            f"| {kind} | {checks['rms_resolution_24']:.6f} | {checks['rms_resolution_36']:.6f} | "
            f"{equations['max_abs_divergence']:.2e} | {equations['max_curl_relation_residual']:.2e} |"
        )
    lines.extend([
        "",
        "Las identidades del campo esférico se comprobaron por diferencias finitas con `curl(B)=λB`; el uniforme y cuadrupolo local cumplen `curl(B)=0`. El cuadrupolo es una solución local de vacío con fuentes fuera del dominio; no es una propuesta de bobinas ni se incluyó como ganador del optimizador.",
        "",
        "## Qué muestra y qué no muestra",
        "",
        "- **Comprobado:** ejecución reproducible en el modelo de partículas de prueba; condiciones idénticas; energía inicial idéntica; presupuestos RMS equivalentes; conteos estables al reducir `Δt`; residuos de Maxwell pequeños en puntos interiores.",
        "- **Resultado del modelo, no descubrimiento:** la esfera inicial superó al campo uniforme en esta muestra concreta de partículas individuales.",
        "- **No comprobado:** retención de un plasma colectivo, confinamiento energético, estabilidad MHD, calentamiento, radiación, pérdidas, materiales, potencia neta, construcción de bobinas o compacidad de un reactor.",
        "- Las partículas son no relativistas en unidades normalizadas, no interactúan entre sí y no modifican el campo. Las fronteras se consideran superficies de escape. No hay campos eléctricos ni colisiones.",
        "- La aproximación cúbica de energía magnética usa `B_RMS²·R³`; no incluye geometría de bobinas ni corrientes. El modelo esférico estático no incorpora presión finita.",
        "",
        "## Recomendación",
        "",
        "No afirmar que el optimizador halló una configuración superior ni más compacta. El ganador tiene radio de búsqueda mayor que la referencia y su familia, al normalizar a volumen común, coincide exactamente con el campo uniforme base: no es una geometría nueva ni mejora la referencia. La esfera inicial tuvo mayor retención en esta muestra reservada, pero con tres semillas no basta para una conclusión general. El siguiente experimento útil es ampliar las semillas y verificar órbitas con un integrador independiente; antes de una conclusión de reactor hay que resolver equilibrio MHD con presión y estabilidad en un solver validado, e incluir transporte y pérdidas energéticas.",
        "",
        "Los datos completos, semillas, cada corrida, presupuesto y chequeos numéricos están en `results/equal_budget_comparison.json`; el historial de búsqueda y sus límites están en `results/optimization.json`.",
        "",
        "Para evaluar una máquina real aún faltan: distribución y respuesta colectiva del plasma; equilibrio con presión y corriente; estabilidad MHD; transporte y tiempo de confinamiento energético; radiación y pérdidas; calentamiento; corrientes y geometría de bobinas; esfuerzos y límites de materiales; y balance de potencia completo.",
        "",
    ])
    return "\n".join(lines)


def build_web_report(data: dict, optimization: dict) -> str:
    protocol = data["protocol"]
    candidate = data["optimized_candidate_original"]
    validation = optimization["independent_validation"]
    rows = []
    for row in data["summary"]:
        rows.append(
            "<tr>"
            f"<td>{LABELS[row['configuration']]}</td>"
            f"<td>{row['dt']:.3f}</td>"
            f"<td>{row['retained']}/{row['particles']}</td>"
            f"<td>{row['retained_fraction']:.1%}</td>"
            f"<td>{row['mean_exit_time_of_escaped']:.4f}</td>"
            f"<td>{row['maximum_energy_drift']:.2e}</td>"
            "</tr>"
            if row["mean_exit_time_of_escaped"] is not None
            else (
                "<tr>"
                f"<td>{LABELS[row['configuration']]}</td>"
                f"<td>{row['dt']:.3f}</td>"
                f"<td>{row['retained']}/{row['particles']}</td>"
                f"<td>{row['retained_fraction']:.1%}</td>"
                "<td>—</td>"
                f"<td>{row['maximum_energy_drift']:.2e}</td>"
                "</tr>"
            )
        )
    field_rows = []
    for kind, budget in data["budget_checks"].items():
        equations = data["field_equation_checks"][kind]
        field_rows.append(
            "<tr>"
            f"<td>{kind}</td>"
            f"<td>{budget['rms_resolution_24']:.6f}</td>"
            f"<td>{budget['rms_resolution_36']:.6f}</td>"
            f"<td>{equations['max_abs_divergence']:.2e}</td>"
            f"<td>{equations['max_curl_relation_residual']:.2e}</td>"
            f"<td>{equations['expected_curl_relation']}</td>"
            "</tr>"
        )
    seed_rows = []
    primary_dt = data["protocol"]["time_steps"][0]
    for seed in data["protocol"]["seeds"]:
        seed_runs = {
            run["configuration"]: run
            for run in data["runs"]
            if run["seed"] == seed and run["dt"] == primary_dt
        }
        uniform_count = round(
            seed_runs["uniform"]["particle_count"]
            * seed_runs["uniform"]["metrics"]["retained_fraction"]
        )
        sphere_count = round(
            seed_runs["spheromak_initial"]["particle_count"]
            * seed_runs["spheromak_initial"]["metrics"]["retained_fraction"]
        )
        seed_rows.append(
            f"<tr><td>{seed}</td><td>{uniform_count}/24</td>"
            f"<td>{sphere_count}/24</td><td>{sphere_count-uniform_count:+d}</td></tr>"
        )
    return f"""<!doctype html>
<html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Experimentos científicos — Confinamiento Magnético</title>
<style>
body{{margin:0;background:#08111f;color:#edf5ff;font:16px/1.6 system-ui,sans-serif}}main{{max-width:1000px;margin:auto;padding:24px}}a{{color:#51d9ef}}h1,h2{{line-height:1.2}}.note{{padding:14px;background:#332818;border-left:3px solid #ffbf69}}table{{border-collapse:collapse;width:100%;margin:16px 0;display:block;overflow-x:auto}}th,td{{border:1px solid #38506a;padding:8px;text-align:left;white-space:nowrap}}th{{background:#13243a}}img{{max-width:100%;height:auto}}code{{background:#13243a;padding:2px 4px}}footer{{border-top:1px solid #263851;margin-top:30px;padding:18px 0;color:#a9b8cb}}
</style><main>
<a href="../">← Volver al simulador</a><h1>Experimentos científicos</h1>
<p>Comparación reproducible de campos magnéticos mediante partículas de prueba. Fecha: {data['date_utc']}.</p>
<p class="note"><b>Resultado preliminar:</b> el optimizador no halló mejora sobre el campo uniforme de referencia bajo la comparación justa ni una solución más compacta. La esfera inicial retuvo más partículas en esta muestra reservada, pero eso no demuestra confinamiento de plasma ni viabilidad de reactor.</p>
<h2>Qué se comparó</h2><ul>
<li>Campo uniforme axial, usado como referencia analítica.</li>
<li>Campo esférico force-free inicial, solución analítica con frontera magnética cerrada.</li>
<li>Candidata seleccionada: {candidate['kind']} (radio de búsqueda {candidate['radius']:.4f}, mayor que la referencia), reescalada al mismo dominio y presupuesto RMS. Por ser uniforme, coincide con la referencia A y no representa una geometría nueva.</li>
</ul>
<p>La búsqueda anterior había elegido un esférico (R=1.216, campo central 1.156) con 75% en cuatro partículas. Al igualar radio y campo RMS, es la misma forma espacial que el esférico base; en esta nueva muestra obtuvo 46/72 (63.9%), por lo que el 75% anterior no se reprodujo.</p>
<h2>Condiciones comunes</h2>
<p>Radio de dominio {protocol['domain_radius']}; campo RMS objetivo {protocol['target_volume_rms_field']}; {protocol['particles_per_seed']} partículas por semilla y semillas {', '.join(map(str, protocol['seeds']))}; rapidez {protocol['particle_speed']}, energía cinética inicial {protocol['kinetic_energy_each']:.6f}, |q/m| {protocol['charge_to_mass_magnitude']}; tiempo {protocol['time_horizon']}; Δt {', '.join(map(str, protocol['time_steps']))}. Campo RMS volumétrico igualado por cubatura en la misma esfera.</p>
<h2>Resultados cuantitativos</h2><img src="../experiments-retention.svg" alt="Gráfico de retención por configuración y paso temporal">
<table><thead><tr><th>Configuración</th><th>Δt</th><th>Retenidas</th><th>Porcentaje</th><th>Salida media*</th><th>Deriva máxima energía</th></tr></thead><tbody>{''.join(rows)}</tbody></table>
<p>*Media entre las partículas que salieron; las que no salieron están censuradas hasta el horizonte de simulación.</p>
<h3>Repetición por semilla (Δt={primary_dt})</h3><table><thead><tr><th>Semilla</th><th>Uniforme</th><th>Esférico</th><th>Diferencia B−A</th></tr></thead><tbody>{''.join(seed_rows)}</tbody></table>
<h2>Comprobaciones del campo</h2><table><thead><tr><th>Familia</th><th>RMS malla 24</th><th>RMS malla 36</th><th>max |div B|</th><th>Residuo rotacional</th><th>Relación comprobada</th></tr></thead><tbody>{''.join(field_rows)}</tbody></table>
<p>La retención se mantuvo al reducir Δt a la mitad; la deriva máxima de energía fue de orden 10⁻¹⁴. Esto verifica consistencia numérica en el protocolo, no un modelo colectivo.</p>
<h3>Validación del ganador con semilla nueva 909 (radio propio {validation['candidate']['radius']:.3f})</h3><table><thead><tr><th>Δt</th><th>Retenidas</th><th>Salida media</th><th>Deriva máxima</th></tr></thead><tbody>{''.join(f"<tr><td>{run['dt']:.3f}</td><td>{run['metrics']['particle_count']-round(run['metrics']['particle_count']*run['metrics']['escaped_fraction'])}/24 ({run['metrics']['retained_fraction']:.1%})</td><td>{run['metrics']['mean_exit_time']:.4f}</td><td>{run['metrics']['maximum_relative_energy_drift']:.2e}</td></tr>" for run in validation['runs'])}</tbody></table>
<p>Esta repetición conserva el radio que eligió el optimizador, así que no compara tamaños iguales; es una prueba de sensibilidad a semillas y paso temporal.</p>
<h2>Auditoría del optimizador</h2><p><strong>Nota histórica:</strong> estos datos usaron un integrador anterior de primer orden en campos variables y una penalización que favorecía arbitrariamente al campo uniforme. La búsqueda no fue imparcial. Consulte los resultados posteriores de bobinas. La versión anterior variaba intensidad y radio con solo cuatro trayectorias y puntuaba el tiempo de retención perfecta como cero. La búsqueda posterior fijó el campo RMS en 1, usó 24 partículas, incluyó tiempo censurado y penalizó energía proporcional a R³. Solo varió familia analítica y radio; el resultado uniforme no demuestra una mejora.</p>
<h2>Limitaciones y siguiente paso</h2><p>Los campos son estáticos, las partículas no interactúan y no generan el campo. El cuadrupolo es una solución local de vacío, no una geometría de reactor ni un diseño de bobinas. No hay presión, colisiones, plasma colectivo, estabilidad MHD, tiempo de confinamiento energético, calentamiento, radiación, pérdidas energéticas, materiales ni balance de potencia. Para estudiar reactores se requiere equilibrio MHD con presión, estabilidad, transporte, ingeniería de bobinas, límites de materiales y balance energético validados.</p>
<p><a href="../equal_budget_comparison.json">Descargar datos del experimento (JSON)</a> · <a href="../optimization.json">Descargar optimización (JSON)</a> · <a href="https://github.com/nahummartinez100/plasma-confinement-simulator/blob/main/EXPERIMENTS.md">Informe técnico completo</a></p>
<footer>Investigación computacional exploratoria. No constituye una propuesta de construcción ni demuestra viabilidad de fusión.</footer>
</main></html>
"""


def build_home_section(data: dict) -> str:
    protocol = data["protocol"]
    candidate = data["optimized_candidate_original"]
    rows = []
    for row in data["summary"]:
        if row["dt"] != protocol["time_steps"][0]:
            continue
        low, high = wilson_interval(row["retained"], row["particles"])
        rows.append(
            "<tr>"
            f"<td>{LABELS[row['configuration']]}</td>"
            f"<td>{row['retained']}/{row['particles']}</td>"
            f"<td>{row['retained_fraction']:.1%}</td>"
            f"<td>{low:.1%}–{high:.1%}</td>"
            "</tr>"
        )
    return f"""<section id="experimentos-cientificos"><h2>Experimentos científicos</h2>
<p>Comparación reproducible del {data['date_utc'][:10]}: misma esfera de radio {protocol['domain_radius']}, campo RMS {protocol['target_volume_rms_field']}, energía y velocidad iniciales iguales, 72 partículas y horizonte {protocol['time_horizon']}.</p>
<div class="notice"><b>Resultado preliminar:</b> el optimizador eligió {candidate['kind']} (radio {candidate['radius']:.3f}, mayor que la referencia), pero al llevarla al volumen y presupuesto comunes coincide con el campo uniforme de referencia. No se encontró una mejora ni una configuración más compacta; la esfera inicial retuvo más partículas en esta muestra.</div>
<div style="overflow-x:auto"><table style="border-collapse:collapse;width:100%;margin:16px 0"><thead><tr><th style="padding:8px;border:1px solid #38506a">Configuración</th><th style="padding:8px;border:1px solid #38506a">Retenidas</th><th style="padding:8px;border:1px solid #38506a">Porcentaje</th><th style="padding:8px;border:1px solid #38506a">IC 95% Wilson</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>
<img src="experiments-retention.svg" alt="Retención por campo y resolución temporal" style="max-width:100%;height:auto">
<p class="muted">Reducir el paso temporal a la mitad mantuvo los conteos; deriva máxima de energía del orden de 10⁻¹⁴. Esto solo mide partículas de prueba en campos estáticos: no equivale a confinamiento colectivo ni a viabilidad de reactor.</p>
<p><a class="button" href="experiments/">Ver informe, método, validación y limitaciones</a> <a href="equal_budget_comparison.json">Datos JSON reproducibles</a></p></section>"""


def main() -> None:
    experiment_path = PROJECT_ROOT / "results" / "equal_budget_comparison.json"
    optimizer_path = PROJECT_ROOT / "results" / "optimization.json"
    data = json.loads(experiment_path.read_text(encoding="utf-8"))
    optimization = json.loads(optimizer_path.read_text(encoding="utf-8"))
    (PROJECT_ROOT / "EXPERIMENTS.md").write_text(
        build_report(data, optimization),
        encoding="utf-8",
    )
    (PROJECT_ROOT / "docs" / "experiments-retention.svg").write_text(
        build_chart(data),
        encoding="utf-8",
    )
    web_report = PROJECT_ROOT / "docs" / "experiments" / "index.html"
    web_report.parent.mkdir(parents=True, exist_ok=True)
    web_report.write_text(build_web_report(data, optimization), encoding="utf-8")
    landing = PROJECT_ROOT / "docs" / "index.html"
    landing_html = landing.read_text(encoding="utf-8")
    start = "<!-- EXPERIMENTS_SECTION_START -->"
    end = "<!-- EXPERIMENTS_SECTION_END -->"
    if start not in landing_html or end not in landing_html:
        raise ValueError("experiment section markers are missing from docs/index.html")
    before, remainder = landing_html.split(start, 1)
    _, after = remainder.split(end, 1)
    landing.write_text(
        before + start + "\n" + build_home_section(data) + "\n" + end + after,
        encoding="utf-8",
    )
    print("Generated EXPERIMENTS.md, chart and web experiment report")


if __name__ == "__main__":
    main()
