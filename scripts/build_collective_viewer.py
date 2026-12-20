"""Build a self-contained two-dimensional view of the static MHD benchmark."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from magconfine.collective import benchmark_data


def _heat_color(fraction: float) -> str:
    value = max(0.0, min(1.0, fraction))
    red = round(18 + 52 * value)
    green = round(42 + 156 * value)
    blue = round(74 + 170 * value)
    return f"rgb({red},{green},{blue})"


def _svg_map(data: dict) -> str:
    width, height = 760, 360
    left, top, plot_width, plot_height = 78, 28, 650, 260
    columns, rows = 41, 13
    a = data["parameters"]["half_width"]
    x_min, x_max = -4.0 * a, 4.0 * a
    cell_w, cell_h = plot_width / columns, plot_height / rows
    cells = []
    nmax = data["profile"][len(data["profile"]) // 2]["density"]
    for row in range(rows):
        for column in range(columns):
            x = x_min + (column + 0.5) * (x_max - x_min) / columns
            density = data["profile"][round(
                (x - x_min) / (x_max - x_min) * (len(data["profile"]) - 1)
            )]["density"]
            px = left + column * cell_w
            py = top + row * cell_h
            cells.append(
                f'<rect class="density-layer" x="{px:.2f}" y="{py:.2f}" '
                f'width="{cell_w + 0.2:.2f}" height="{cell_h + 0.2:.2f}" '
                f'fill="{_heat_color(density / nmax)}"/>'
            )
    markers = []
    for x_units, sign in ((-2.0, -1), (-1.0, -1), (1.0, 1), (2.0, 1)):
        cx = left + (x_units + 4.0) / 8.0 * plot_width
        cy = top + plot_height / 2.0
        markers.append(
            f'<g class="field-layer" stroke="#ffe29a" stroke-width="2.2">'
            f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="11" fill="#13243a"/>'
        )
        if sign > 0:
            markers.append(
                f'<circle class="field-layer" cx="{cx:.2f}" cy="{cy:.2f}" '
                f'r="3.2" fill="#ffe29a"/>'
            )
        else:
            markers.extend((
                f'<path class="field-layer" d="M {cx-5:.2f} {cy-5:.2f} '
                f'L {cx+5:.2f} {cy+5:.2f}"/>',
                f'<path class="field-layer" d="M {cx+5:.2f} {cy-5:.2f} '
                f'L {cx-5:.2f} {cy+5:.2f}"/>',
            ))
        markers.append("</g>")
    return (
        f'<svg viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="Corte x-z calculado: densidad y dirección del campo">'
        + "".join(cells)
        + f'<rect x="{left}" y="{top}" width="{plot_width}" height="{plot_height}" '
        f'fill="none" stroke="#b8cadb"/>'
        + "".join(markers)
        + f'<text x="{left + plot_width/2:.0f}" y="{height-18}" text-anchor="middle" '
        f'fill="#eaf3ff">x / a</text>'
        + f'<text x="20" y="{top + plot_height/2:.0f}" transform="rotate(-90 20 '
        f'{top + plot_height/2:.0f})" text-anchor="middle" fill="#eaf3ff">z / a '
        f'(simetría traslacional)</text>'
        + f'<text x="{left}" y="{top-8}" fill="#b9c9dc">densidad normalizada: '
        f'azul = menor, claro = mayor</text></svg>'
    )


def _profile_svg(data: dict) -> str:
    width, height = 760, 240
    left, top, plot_width, plot_height = 70, 18, 660, 165
    profile = data["profile"]
    middle = len(profile) // 2
    nmax = profile[middle]["density"]
    b0 = data["parameters"]["field_scale"]
    coords = []
    for item in profile:
        px = left + (item["x"] / data["parameters"]["half_width"] + 4.0) / 8.0 * plot_width
        coords.append((
            px,
            top + (1.0 - item["b_y"] / b0) * plot_height / 2.0,
            top + (1.0 - item["pressure"] / profile[middle]["pressure"]) * plot_height,
            top + (1.0 - item["density"] / nmax) * plot_height,
        ))
    paths = []
    for index, color, name in (
        (1, "#51d9ef", "B_y/B_0"),
        (2, "#ffbf69", "p/p(0)"),
        (3, "#a9e77d", "n/n(0)"),
    ):
        commands = " ".join(
            ("M" if i == 0 else "L") + f"{point[0]:.1f},{point[index]:.1f}"
            for i, point in enumerate(coords)
        )
        legend_y = top + 20 + len(paths) * 19
        paths.append(
            f'<path d="{commands}" fill="none" stroke="{color}" '
            f'stroke-width="3"/><text x="{left + 14}" y="{legend_y}" '
            f'fill="{color}">{name}</text>'
        )
    return (
        f'<svg viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="Perfiles calculados de campo, presión y densidad">'
        f'<rect x="{left}" y="{top}" width="{plot_width}" height="{plot_height}" '
        f'fill="#0b1728" stroke="#7890a9"/>'
        f'<path d="M {left} {top+plot_height/2} H {left+plot_width}" '
        f'stroke="#445a70" stroke-dasharray="4 5"/>'
        + "".join(paths)
        + f'<text x="{left+plot_width/2}" y="{height-10}" text-anchor="middle" '
        f'fill="#eaf3ff">x / a</text></svg>'
    )


def build() -> Path:
    data_path = ROOT / "results" / "collective_harris_sheet.json"
    data = json.loads(data_path.read_text(encoding="utf-8")) if data_path.exists() else benchmark_data()
    page = f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="Benchmark analítico estático de equilibrio MHD 1D tipo Harris.">
<title>Equilibrio colectivo MHD — benchmark de lámina de corriente</title>
<style>
:root{{color-scheme:dark;--bg:#08111f;--panel:#101d30;--muted:#a9b8cb;--ink:#edf5ff;--cyan:#51d9ef;--gold:#ffbf69;--line:#263851}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 system-ui,sans-serif}}main{{max-width:1050px;margin:auto;padding:20px}}a{{color:var(--cyan)}}h1{{line-height:1.15}}h2{{margin:0 0 10px}}.card{{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:18px;margin:16px 0}}.notice{{border-left:4px solid var(--gold);background:#342818;padding:14px}}.muted{{color:var(--muted)}}svg{{width:100%;height:auto;display:block}}.control{{display:inline-flex;gap:8px;align-items:center;margin-right:18px}}input{{accent-color:var(--cyan)}}pre{{white-space:pre-wrap;overflow-wrap:anywhere;max-height:420px;overflow:auto;background:#08111f;padding:12px;border-radius:8px;font-size:12px}}.metrics{{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px}}.metric{{background:#0b1728;border:1px solid var(--line);border-radius:8px;padding:12px}}footer{{color:var(--muted);padding:16px 0}}@media(max-width:600px){{main{{padding:12px}}.card{{padding:13px}}}}
</style></head>
<body><main>
<p><a href="../">Inicio</a> · <a href="../research/">Investigación evolutiva</a> · <a href="report.md">Informe técnico</a> · <a href="data/collective_harris_sheet.json">Descargar datos JSON</a></p>
<h1>Primer benchmark colectivo: equilibrio estático MHD 1D</h1>
<p class="muted">Caso analítico de lámina de corriente tipo Harris. Calcula un plasma estático con campo, corriente, presión y densidad relacionados por ecuaciones MHD. No es una simulación dinámica ni una configuración de reactor.</p>
<div class="notice"><b>Qué se ha calculado:</b> un corte idealizado infinito y plano. Los colores y perfiles proceden de las ecuaciones indicadas, no de una reconstrucción artística. No hay bobinas, geometría cerrada, movimiento temporal ni transporte.</div>
<section class="card"><h2>Distribución calculada</h2>
<label class="control"><input id="toggleDensity" type="checkbox" checked>Mostrar densidad</label>
<label class="control"><input id="toggleField" type="checkbox" checked>Mostrar dirección del campo</label>
<p class="muted">En este corte x-z, el campo va fuera del plano (+y, ⊙) a la derecha y entra en el plano (−y, ⊗) a la izquierda; se anula en el centro. La densidad y presión alcanzan su máximo en el centro. El patrón se repite en z por simetría del modelo 1D.</p>
<div id="map">{_svg_map(data)}</div>
<p class="muted">No se muestran bobinas: esta solución prescribe un campo/corriente analíticos y no demuestra cómo generarlos desde el exterior.</p></section>
<section class="card"><h2>Campo, presión y densidad</h2>{_profile_svg(data)}
<p class="muted">La temperatura es constante en el cierre isoterma. Por ello, p y n tienen la misma forma; no se está modelando calentamiento ni evolución temporal.</p></section>
<section class="card"><h2>Resultados y validación matemática</h2><div class="metrics">
<div class="metric">Residuos analíticos de fuerza: <b id="forceResidual">...</b></div>
<div class="metric">Variación de presión total: <b id="totalPressure">...</b></div>
<div class="metric">Div(B): <b id="divergence">...</b></div>
<div class="metric">Presión máxima p(0): <b id="pressurePeak">...</b></div>
<div class="metric">Densidad máxima n(0): <b id="densityPeak">...</b></div>
<div class="metric">Energía térmica kBT constante: <b id="temperature">...</b></div>
<div class="metric">Convergencia de diferencias finitas al reducir h a la mitad: <b id="convergence">...</b></div></div>
<p class="muted">Los residuos analíticos son cero salvo redondeo. La derivada por diferencias finitas reduce su error aproximadamente por un factor 4 al dividir el paso entre 2, coherente con un esquema centrado de segundo orden. Es una verificación de este caso analítico, no una prueba de un solver MHD general.</p></section>
<section class="card"><h2>Alcance y limitaciones</h2><ul>
<li>Ecuaciones: div(B)=0; μ₀J=curl(B); equilibrio estático grad(p)=J×B; cierre p=n kBT.</li>
<li>Idealización 1D, cero flujo, simetría traslacional; sin gravedad, resistividad, colisiones, transporte o estabilidad.</li>
<li>Una lámina de corriente no tiene superficies cerradas que confinen un plasma en 3D. No evalúa reactor, compacidad, energía ni bobinas realizables.</li>
<li>La extensión a formas 3D necesita equilibrio numérico y datos de frontera/perfiles compatibles. La selección evolutiva no debe puntuar candidatos con esta métrica como si fuera confinamiento de plasma.</li>
</ul></section>
<details class="card"><summary>Datos reproducibles completos</summary><pre id="raw"></pre></details>
<footer>Investigación exploratoria; unidades normalizadas por defecto (μ₀=1, kBT=1). Resultado estático, no experimento físico ni propuesta de construcción.</footer>
</main><script>
const DATA={json.dumps(data,separators=(",",":"),allow_nan=False)};
document.getElementById("raw").textContent=JSON.stringify(DATA,null,2);
const v=DATA.validation;
const center=DATA.profile[Math.floor(DATA.profile.length/2)];
document.getElementById("forceResidual").textContent=v.max_analytic_force_balance_residual.toExponential(2);
document.getElementById("totalPressure").textContent=v.max_total_pressure_deviation.toExponential(2);
document.getElementById("divergence").textContent=String(v.maxwell_divergence_B);
document.getElementById("pressurePeak").textContent=center.pressure.toPrecision(4)+" (normalizada)";
document.getElementById("densityPeak").textContent=center.density.toPrecision(4)+" (normalizada)";
document.getElementById("temperature").textContent=DATA.parameters.thermal_energy_kbt.toPrecision(4)+" (normalizada)";
const f=v.finite_difference_force_residual_h/v.finite_difference_force_residual_h_over_2;
const a=v.finite_difference_ampere_residual_h/v.finite_difference_ampere_residual_h_over_2;
document.getElementById("convergence").textContent=`fuerza ×${{f.toFixed(2)}}, ley de Ampère ×${{a.toFixed(2)}}`;
document.getElementById("toggleDensity").addEventListener("change",e=>document.querySelectorAll(".density-layer").forEach(n=>n.style.display=e.target.checked?"":"none"));
document.getElementById("toggleField").addEventListener("change",e=>document.querySelectorAll(".field-layer").forEach(n=>n.style.display=e.target.checked?"":"none"));
</script></body></html>"""
    target = ROOT / "docs" / "collective" / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(page, encoding="utf-8")
    target_data = target.parent / "data" / data_path.name
    target_data.parent.mkdir(parents=True, exist_ok=True)
    target_data.write_text(
        json.dumps(data, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    (target.parent / "report.md").write_text(
        (ROOT / "COLLECTIVE_PLASMA.md").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    print(f"Generated {target.relative_to(ROOT)}")
    return target


if __name__ == "__main__":
    build()
