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
        if sign < 0:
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


def build() -> Path:
    data_path = ROOT / "results" / "collective_harris_sheet.json"
    data = json.loads(data_path.read_text(encoding="utf-8")) if data_path.exists() else benchmark_data()
    page = f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="Benchmark analítico estático de equilibrio MHD 1D tipo Harris.">
<title>Equilibrio colectivo MHD — benchmark de lámina de corriente</title>
<style>
:root{{color-scheme:dark;--bg:#08111f;--panel:#101d30;--muted:#a9b8cb;--ink:#edf5ff;--cyan:#51d9ef;--gold:#ffbf69;--line:#263851}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 system-ui,sans-serif}}main{{max-width:1050px;margin:auto;padding:20px}}a{{color:var(--cyan)}}h1{{line-height:1.15}}h2{{margin:0 0 10px}}.card{{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:18px;margin:16px 0}}.notice{{border-left:4px solid var(--gold);background:#342818;padding:14px}}.muted{{color:var(--muted)}}svg{{width:100%;height:auto;display:block}}.control{{display:inline-flex;gap:8px;align-items:center;margin-right:18px}}input{{accent-color:var(--cyan)}}input[type=number]{{width:100%;background:#08111f;color:var(--ink);border:1px solid #48627e;padding:8px;border-radius:5px}}fieldset{{border:1px solid var(--line);border-radius:8px;min-width:0}}legend{{color:var(--cyan);font-weight:700}}.parameters{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}}.views{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}}.viewbox{{background:#0b1728;border:1px solid var(--line);padding:8px;border-radius:8px;min-width:0}}.viewbox h3{{margin:2px 6px}}.viewbox p{{font-size:.9rem;color:var(--muted);margin:4px 6px}}.view3d{{width:100%;height:auto;display:block}}pre{{white-space:pre-wrap;overflow-wrap:anywhere;max-height:420px;overflow:auto;background:#08111f;padding:12px;border-radius:8px;font-size:12px}}.metrics{{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px}}.metric{{background:#0b1728;border:1px solid var(--line);border-radius:8px;padding:12px}}footer{{color:var(--muted);padding:16px 0}}@media(max-width:650px){{main{{padding:12px}}.card{{padding:13px}}.views{{grid-template-columns:1fr}}.parameters{{grid-template-columns:1fr}}}}
</style></head>
<body><main>
<p><a href="../">Inicio</a> · <a href="../research/">Investigación evolutiva</a> · <a href="report.md">Informe técnico</a> · <a href="data/collective_harris_sheet.json">Descargar datos JSON</a></p>
<h1>Primer benchmark colectivo: equilibrio estático MHD 1D</h1>
<p class="muted">Caso analítico de lámina de corriente tipo Harris. Calcula un plasma estático con campo, corriente, presión y densidad relacionados por ecuaciones MHD. No es una simulación dinámica ni una configuración de reactor.</p>
<div class="notice"><b>Qué se ha calculado:</b> un corte idealizado infinito y plano. Los colores y perfiles proceden de las ecuaciones indicadas, no de una reconstrucción artística. No hay bobinas, geometría cerrada, movimiento temporal ni transporte.</div>
<section class="card"><h2>Distribución calculada</h2>
<label class="control"><input id="toggleDensity" type="checkbox" checked>Mostrar densidad</label>
<label class="control"><input id="toggleField" type="checkbox" checked>Mostrar dirección del campo</label>
<p class="muted">Ejes del corte: +x hacia la derecha y +z hacia arriba. El campo +y entra en la pantalla (⊗) a la derecha; −y sale (⊙) a la izquierda. Se anula en el centro. La densidad y la presión alcanzan su máximo allí; el patrón se repite en z por la simetría del modelo 1D.</p>
<div id="map">{_svg_map(data)}</div>
<p class="muted">No se muestran bobinas: esta solución prescribe un campo/corriente analíticos y no demuestra cómo generarlos desde el exterior.</p></section>
<section class="card"><h2>Vista 3D estática y comparación de parámetros</h2>
<p>El prisma es un <b>recorte visual finito</b> de una lámina que el modelo supone infinita en y y z. No representa una pared ni una frontera física de plasma. La forma/colores son datos calculados del equilibrio analítico y permanecen estáticos.</p>
<div class="parameters">
<fieldset><legend>Configuración A</legend><label>Anchura a (normalizada)<input id="aA" type="number" min="0.5" max="2" step="0.1" value="1"></label><label>Campo B₀<input id="bA" type="number" min="0.2" max="2" step="0.1" value="1"></label><label>Energía térmica kBT<input id="tA" type="number" min="0.2" max="2" step="0.1" value="1"></label></fieldset>
<fieldset><legend>Configuración B</legend><label>Anchura a (normalizada)<input id="aB" type="number" min="0.5" max="2" step="0.1" value="0.6"></label><label>Campo B₀<input id="bB" type="number" min="0.2" max="2" step="0.1" value="1.2"></label><label>Energía térmica kBT<input id="tB" type="number" min="0.2" max="2" step="0.1" value="1.2"></label></fieldset>
</div><p class="muted">μ₀ se mantiene fijo en 1 (unidades normalizadas). Cambiar a, B₀ o kBT actualiza los campos, escalas y perfiles según las mismas ecuaciones; no son diseños de bobinas distintos.</p>
<p id="parameterError" role="status" aria-live="polite"></p>
<div class="views"><div class="viewbox"><h3>A</h3><svg id="volumeA" class="view3d" viewBox="0 0 430 280" role="img" aria-label="Volumen 3D estático de la configuración A"></svg><p id="metricsA"></p></div>
<div class="viewbox"><h3>B</h3><svg id="volumeB" class="view3d" viewBox="0 0 430 280" role="img" aria-label="Volumen 3D estático de la configuración B"></svg><p id="metricsB"></p></div></div></section>
<section class="card"><h2>Comparación de perfiles</h2><h3>Campo magnético Bᵧ/B₀</h3><svg id="fieldCompare" viewBox="0 0 760 240" role="img" aria-label="Comparación de perfiles de campo"></svg>
<h3>Presión p/p(0) y densidad n/n(0)</h3><svg id="pressureCompare" viewBox="0 0 760 240" role="img" aria-label="Comparación de perfiles de presión y densidad"></svg>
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
    comparison_script = r"""
const MU0=1;
function params(suffix){
  return {a:Number(document.getElementById("a"+suffix).value),
          b:Number(document.getElementById("b"+suffix).value),
          t:Number(document.getElementById("t"+suffix).value)};
}
function valid(p){
  return Number.isFinite(p.a)&&p.a>=0.5&&p.a<=2&&
         Number.isFinite(p.b)&&p.b>=0.2&&p.b<=2&&
         Number.isFinite(p.t)&&p.t>=0.2&&p.t<=2;
}
function sech2(u){
  const e=Math.exp(-Math.abs(u)), q=2*e/(1+e*e);
  return q*q;
}
function pressure0(p){return p.b*p.b/(2*MU0);}
function density0(p){return pressure0(p)/p.t;}
function project(x,y,z,scale){
  return [215+scale*(x+0.52*y),140+scale*(-z-0.32*y)];
}
function point(x,y,z,scale){
  const p=project(x,y,z,scale); return p[0].toFixed(1)+","+p[1].toFixed(1);
}
function poly(points,fill,opacity,stroke,layer){
  return '<polygon points="'+points.map(p=>point(p[0],p[1],p[2],17)).join(" ")+
    '" class="'+(layer||"")+'" fill="'+fill+'" fill-opacity="'+opacity+'" stroke="'+stroke+'"/>';
}
function renderVolume(id,p,globalNmax,maxA){
  const svg=document.getElementById(id), X=4*maxA,Y=2*maxA,Z=2*maxA,scale=17;
  const corner=(ix,iy,iz)=>[ix?X:-X,iy?Y:-Y,iz?Z:-Z];
  let html='<defs><marker id="arrow'+id+'" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto" markerUnits="strokeWidth"><path d="M0,0 L0,6 L7,3 z" fill="#ffe29a"/></marker></defs>';
  html+=poly([corner(0,0,0),corner(0,1,0),corner(0,1,1),corner(0,0,1)],"#1b3048",0.55,"#7890a9");
  html+=poly([corner(1,0,0),corner(1,1,0),corner(1,1,1),corner(1,0,1)],"#13243a",0.20,"#7890a9");
  for(let i=0;i<=16;i++){
    const x=-X+2*X*i/16, ratio=density0(p)*sech2(x/p.a)/globalNmax;
    const v=Math.max(0,Math.min(1,ratio));
    const color="rgb("+Math.round(18+52*v)+","+Math.round(42+156*v)+","+Math.round(74+170*v)+")";
    html+=poly([[x,-Y,-Z],[x,Y,-Z],[x,Y,Z],[x,-Y,Z]],color,0.42,"#78a0bf","density-layer");
  }
  for(let i=0;i<8;i++){
    for(const bit of [1,2,4]){
      if(!(i&bit)){
        const q=project(...corner(i&4?1:0,i&2?1:0,i&1?1:0),scale);
        const r=project(...corner((i|bit)&4?1:0,(i|bit)&2?1:0,(i|bit)&1?1:0),scale);
        html+='<line x1="'+q[0]+'" y1="'+q[1]+'" x2="'+r[0]+'" y2="'+r[1]+'" stroke="#b8cadb" stroke-width="1.4"/>';
      }
    }
  }
  for(const xUnits of [-1.4,1.4]){
    const x=xUnits*p.a,sign=Math.tanh(x/p.a)>=0?1:-1;
    const start=project(x,0,0,scale),end=project(x,sign*0.68*p.a,0,scale);
    html+='<line class="field-layer" x1="'+start[0]+'" y1="'+start[1]+'" x2="'+end[0]+'" y2="'+end[1]+'" stroke="#ffe29a" stroke-width="3" marker-end="url(#arrow'+id+')"/>';
  }
  const origin=[42,237],axisScale=20;
  const axis=(dx,dy,label)=>'<line x1="'+origin[0]+'" y1="'+origin[1]+'" x2="'+(origin[0]+dx)+'" y2="'+(origin[1]+dy)+'" stroke="#edf5ff" marker-end="url(#axisArrow'+id+')"/><text x="'+(origin[0]+dx+3)+'" y="'+(origin[1]+dy)+'" fill="#edf5ff" font-size="12">'+label+'</text>';
  html+='<defs><marker id="axisArrow'+id+'" markerWidth="7" markerHeight="7" refX="5" refY="2.5" orient="auto"><path d="M0,0 L0,5 L6,2.5 z" fill="#edf5ff"/></marker></defs>';
  html+=axis(axisScale,0,"+x");
  html+=axis(0,-axisScale,"+z");
  html+=axis(axisScale*0.52,-axisScale*0.32,"+y (entra)");
  html+='<text x="155" y="270" text-anchor="middle" fill="#c6d5e5" font-size="12">recorte común, no frontera física</text>';
  svg.innerHTML=html;
  const p0=pressure0(p),n0=density0(p);
  document.getElementById(id==="volumeA"?"metricsA":"metricsB").textContent=
    "p(0)="+p0.toPrecision(3)+"; n(0)="+n0.toPrecision(3)+
    "; B₀="+p.b.toPrecision(3)+"; a="+p.a.toPrecision(3)+
    "; kBT="+p.t.toPrecision(3)+" (normalizado)";
}
function renderProfile(id,pA,pB,maxA,quantity){
  const svg=document.getElementById(id),left=64,top=22,w=660,h=158;
  const field=quantity==="field", min=field?-1:0,max=1;
  let out='<rect x="'+left+'" y="'+top+'" width="'+w+'" height="'+h+'" fill="#0b1728" stroke="#7890a9"/>';
  const midY=top+(max-0)/(max-min)*h;
  if(field)out+='<path d="M '+left+" "+midY+" H "+(left+w)+'" stroke="#566a80" stroke-dasharray="4 4"/>';
  for(const [p,color,dash] of [[pA,"#51d9ef",""],[pB,"#ffbf69",' stroke-dasharray="7 5"']]){
    const commands=[];
    for(let i=0;i<=120;i++){
      const x=-4*maxA+8*maxA*i/120;
      const u=x/p.a;
      const value=field?Math.tanh(u):sech2(u);
      const px=left+i*w/120,py=top+(max-value)/(max-min)*h;
      commands.push((i?"L":"M")+px.toFixed(1)+","+py.toFixed(1));
    }
    out+='<path d="'+commands.join(" ")+'" fill="none" stroke="'+color+'" stroke-width="3"'+dash+'/>';
  }
  out+='<text x="'+(left+8)+'" y="'+(top+16)+'" fill="#51d9ef">A</text><text x="'+(left+28)+'" y="'+(top+16)+'" fill="#ffbf69">B (discontinua)</text>';
  out+='<text x="'+(left+w/2)+'" y="218" text-anchor="middle" fill="#edf5ff">x normalizado; mismo dominio físico para A y B</text>';
  svg.innerHTML=out;
}
function updateComparison(){
  const a=params("A"),b=params("B"),error=document.getElementById("parameterError");
  if(!valid(a)||!valid(b)){error.textContent="Usa valores positivos dentro de los rangos indicados.";return;}
  error.textContent="";
  const maxA=Math.max(a.a,b.a),globalNmax=Math.max(density0(a),density0(b));
  renderVolume("volumeA",a,globalNmax,maxA);
  renderVolume("volumeB",b,globalNmax,maxA);
  renderProfile("fieldCompare",a,b,maxA,"field");
  renderProfile("pressureCompare",a,b,maxA,"pressure");
  document.getElementById("pressurePeak").textContent=pressure0(a).toPrecision(4)+" (normalizada)";
  document.getElementById("densityPeak").textContent=density0(a).toPrecision(4)+" (normalizada)";
  document.getElementById("temperature").textContent=a.t.toPrecision(4)+" (normalizada)";
}
for(const id of ["aA","bA","tA","aB","bB","tB"])
  document.getElementById(id).addEventListener("input",updateComparison);
updateComparison();
"""
    page = page.replace("</body>", f"<script>{comparison_script}</script></body>")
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
