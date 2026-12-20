"""Build a self-contained viewer of saved filament-coil search results."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
data = (ROOT / "results" / "coil_search.json").read_text(encoding="utf-8")
template = r"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Bobinas exploratorias — Confinamiento Magnético</title>
<style>
*{box-sizing:border-box}body{font-family:system-ui,sans-serif;background:#0b1728;color:#edf5ff;margin:0}main{max-width:1100px;margin:auto;padding:20px}a{color:#74d8ef}h1{font-size:1.6rem}p{line-height:1.5}.layout{display:grid;grid-template-columns: minmax(0,2fr) minmax(240px,1fr);gap:18px}canvas{width:100%;height:420px;touch-action:none;background:#101f33;border:1px solid #38506a;border-radius:8px}select,button{padding:9px;max-width:100%;font-size:1rem;margin:4px 0;background:#eaf4fb;color:#10243a;border:0;border-radius:5px}label{display:block;margin:10px 0}section,.warning{background:#15263a;padding:15px;border-radius:8px;margin:12px 0}.warning{border-left:4px solid #ffbd69}table{border-collapse:collapse;width:100%}td,th{padding:6px;border-bottom:1px solid #38506a;text-align:left}details{margin-top:12px}@media(max-width:700px){.layout{grid-template-columns:1fr}canvas{height:320px}}
</style></head><body><main>
<p><a href="../">Inicio</a> · <a href="../simulator/">Simulador de partículas</a> · <a href="../experiments/">Experimento anterior</a> · <a href="report.md">Informe completo (texto)</a></p>
<h1>Diseños exploratorios de bobinas</h1>
<div class="warning"><b>No es un diseño de reactor.</b> Se muestran filamentos ideales externos, no bobinas fabricables. No se han comprobado fuerzas, soportes, potencia, estabilidad ni plasma colectivo. La retención describe solo partículas de prueba en un campo estático.</div>
<p>Arrastra el dibujo para girarlo; usa la rueda para acercar o alejar. La esfera es el límite del estudio. Los lazos son los segmentos del cálculo; los colores distinguen el signo de la corriente relativa, no representan temperaturas ni trayectorias.</p>
<div class="layout"><div><canvas id="scene" role="img" aria-label="Representación tridimensional de los filamentos y la frontera esférica"></canvas><p><button id="zoomIn">Acercar</button> <button id="zoomOut">Alejar</button></p><p>Azul: corriente positiva. Naranja: negativa. Las formas son segmentos rectos ideales del cálculo de entrenamiento.</p></div>
<section><label>Generación <select id="generation"></select></label><label>Diseño <select id="design"></select></label><button id="best">Ver candidato seleccionado</button><button id="export">Descargar datos JSON</button><p id="details" aria-live="polite"></p><p id="validation"></p></section></div>
<section><h2>Evolución de la puntuación</h2><p>La puntuación evalúa únicamente retención y tiempo de residencia en 24 partículas de entrenamiento. No califica viabilidad constructiva.</p><div style="overflow-x:auto"><table><thead><tr><th>Generación</th><th>Diseño</th><th>Puntuación</th></tr></thead><tbody id="history"></tbody></table></div></section>
<p>Los diseños no seleccionados también se conservan en el archivo JSON. El campo RMS es comparable <b>dentro de la esfera</b>, no la energía magnética total ni el coste de las bobinas.</p>
<script>
const DATA=__RESULTS__;
const generation=document.getElementById("generation"),design=document.getElementById("design"),canvas=document.getElementById("scene"),ctx=canvas.getContext("2d");
let yaw=-0.65,pitch=0.35,zoom=1,drag=null;
for(const g of [...new Set(DATA.evaluations.map(x=>x.generation))]){let o=document.createElement("option");o.value=g;o.textContent="Generación "+g;generation.append(o)}
function fillDesign(preferred){let rows=DATA.evaluations.filter(x=>x.generation===Number(generation.value));design.replaceChildren();for(const r of rows){let o=document.createElement("option");o.value=r.id;o.textContent=`Diseño ${r.id}${r.id===DATA.best_id?" — seleccionado":""}${r.status!=="evaluated"?" — inválido":""}`;design.append(o)}if(preferred!==undefined)design.value=String(preferred);show()}
function selected(){return DATA.evaluations.find(x=>x.id===Number(design.value))}
function show(){let r=selected();if(!r)return;document.getElementById("details").textContent=r.status==="evaluated"?`Diseño ${r.id}, generación ${r.generation}. Entrenamiento: ${r.retained}/24 retenidas, puntuación ${r.score.toFixed(3)}. Corriente máxima relativa ${r.max_abs_current.toFixed(3)}; longitud de filamentos ${r.total_filament_length.toFixed(2)} unidades. Estos valores no son especificaciones de ingeniería.`:`Diseño inválido: ${r.error}`;let rows=DATA.validation.filter(v=>v.configuration==="coil_32"&&v.dt===0.01);document.getElementById("validation").textContent=r.id===DATA.best_id?`Evaluación independiente del entrenamiento: ${rows.reduce((s,v)=>s+v.retained,0)}/${rows.length*24} partículas con 32 segmentos y paso 0,01. Son semillas ya usadas en estudios anteriores y no demuestran plasma confinado.`:"Sin evaluación independiente individual.";draw()}
function project(p){let c=Math.cos(yaw),s=Math.sin(yaw),x=c*p[0]+s*p[2],z=-s*p[0]+c*p[2],y=Math.cos(pitch)*p[1]-Math.sin(pitch)*z;let w=canvas.clientWidth,h=canvas.clientHeight,k=Math.min(w,h)*0.20*zoom;return[w/2+k*x,h/2-k*y]}
function path(points,color,width){ctx.beginPath();points.forEach((v,i)=>{let p=project(v);i?ctx.lineTo(...p):ctx.moveTo(...p)});ctx.closePath();ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke()}
function coil(c){let st=Math.sin(c.theta),ct=Math.cos(c.theta),sp=Math.sin(c.phi),cp=Math.cos(c.phi),n=[st*cp,st*sp,ct],u=[ct*cp,ct*sp,-st],v=[-sp,cp,0];return Array.from({length:DATA.protocol.segments_training},(_,i)=>{let a=2*Math.PI*i/DATA.protocol.segments_training;return n.map((q,j)=>c.distance*q+c.radius*(Math.cos(a)*u[j]+Math.sin(a)*v[j]))})}
function draw(){let w=canvas.clientWidth,h=canvas.clientHeight,dpr=Math.min(devicePixelRatio||1,2);canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,w,h);for(let axis=0;axis<3;axis++){let circle=Array.from({length:80},(_,i)=>{let t=2*Math.PI*i/80;return axis===0?[0,Math.cos(t),Math.sin(t)]:axis===1?[Math.cos(t),0,Math.sin(t)]:[Math.cos(t),Math.sin(t),0]});path(circle,"#526b86",1)}let row=selected();if(row)for(const c of row.coils)path(coil(c),c.current>=0?"#51d9ef":"#ffbd69",3)}
generation.addEventListener("change",()=>fillDesign());design.addEventListener("change",show);
document.getElementById("best").addEventListener("click",()=>{let b=DATA.evaluations.find(x=>x.id===DATA.best_id);generation.value=String(b.generation);fillDesign(b.id)});
document.getElementById("export").addEventListener("click",()=>{let url=URL.createObjectURL(new Blob([JSON.stringify(DATA,null,2)],{type:"application/json"})),a=document.createElement("a");a.href=url;a.download="busqueda-bobinas.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)});
canvas.addEventListener("pointerdown",e=>{drag=[e.clientX,e.clientY];canvas.setPointerCapture(e.pointerId)});
canvas.addEventListener("pointermove",e=>{if(!drag)return;yaw+=(e.clientX-drag[0])*0.01;pitch+=(e.clientY-drag[1])*0.01;drag=[e.clientX,e.clientY];draw()});
canvas.addEventListener("pointerup",()=>drag=null);canvas.addEventListener("pointercancel",()=>drag=null);
canvas.addEventListener("wheel",e=>{e.preventDefault();zoom=Math.max(0.5,Math.min(3,zoom*Math.exp(-e.deltaY*0.001)));draw()},{passive:false});
document.getElementById("zoomIn").addEventListener("click",()=>{zoom=Math.min(3,zoom*1.2);draw()});
document.getElementById("zoomOut").addEventListener("click",()=>{zoom=Math.max(0.5,zoom/1.2);draw()});
window.addEventListener("resize",draw);
for(const h of DATA.history){let tr=document.createElement("tr");for(const v of [h.generation,h.best_id,h.best_score.toFixed(3)]){let td=document.createElement("td");td.textContent=v;tr.append(td)}document.getElementById("history").append(tr)}
let best=DATA.evaluations.find(x=>x.id===DATA.best_id);generation.value=String(best.generation);fillDesign(best.id);
</script></main></body></html>"""
target = ROOT / "docs" / "coil-designs" / "index.html"
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(template.replace("__RESULTS__", data), encoding="utf-8")
(target.parent / "report.md").write_text((ROOT / "COIL_RESEARCH.md").read_text(encoding="utf-8"), encoding="utf-8")
target.write_text(
    '<!doctype html><html lang="es"><meta charset="utf-8">'
    '<meta http-equiv="refresh" content="0;url=../research/">'
    '<title>Investigación evolutiva</title><p>El visor actualizado está en '
    '<a href="../research/">Investigación evolutiva</a>.</p></html>',
    encoding="utf-8",
)
print("Generated", target.relative_to(ROOT))
