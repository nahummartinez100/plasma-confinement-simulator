"""Self-contained, dependency-free 3D browser viewer."""

HTML_TEMPLATE = r"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Campo magnético esférico — visor científico</title>
<style>
:root{color-scheme:dark;--bg:#08111f;--panel:#101d30;--muted:#a9b8cb;--ink:#edf5ff;--cyan:#51d9ef;--gold:#ffbf69}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,-apple-system,Segoe UI,sans-serif}
header{padding:18px 24px;border-bottom:1px solid #263851;display:flex;justify-content:space-between;align-items:center;gap:14px}
h1{font-size:clamp(20px,3vw,28px);margin:0}header p{margin:3px 0 0;color:var(--muted)}
main{display:grid;grid-template-columns:minmax(0,1fr) 300px;gap:16px;padding:16px;max-width:1600px;margin:auto}
.stage{position:relative;min-height:570px;background:radial-gradient(ellipse at 50% 45%,#132743,#08111f 70%);border:1px solid #263851;border-radius:12px;overflow:hidden}
canvas{display:block;width:100%;height:100%;min-height:570px;touch-action:none;cursor:grab}canvas:active{cursor:grabbing}
.hint{position:absolute;left:14px;bottom:10px;color:#a9b8cb;font-size:12px;pointer-events:none}
aside{background:var(--panel);border:1px solid #263851;border-radius:12px;padding:17px}
h2{font-size:17px;margin:0 0 10px}p{margin:8px 0}.section{border-top:1px solid #2b3c54;margin-top:15px;padding-top:13px}
label{display:flex;gap:9px;align-items:center;margin:8px 0;color:#d9e5f4;cursor:pointer}input{accent-color:var(--cyan)}
button{background:#16314a;color:var(--ink);border:1px solid #385877;border-radius:7px;padding:9px 12px;font:inherit;cursor:pointer}
button:hover{background:#204463}.actions{display:flex;gap:8px;flex-wrap:wrap}
.badge{display:inline-block;padding:3px 8px;border-radius:99px;background:#16314a;color:var(--cyan);font-size:12px;margin:2px 3px 5px 0}
.warning{color:#ffd59c;background:#3a2a19;border-left:3px solid var(--gold);padding:9px 11px;border-radius:4px}
.legend{font-size:13px;color:var(--muted)}.legend b{color:var(--ink)}footer{grid-column:1/-1;color:var(--muted);font-size:13px;padding:4px 2px}
@media(max-width:900px){main{grid-template-columns:1fr}.stage,canvas{min-height:62vh}footer{grid-column:auto}}
</style>
</head>
<body>
<header><div><h1>Campo magnético esférico</h1><p>Benchmark analítico force-free · visualización interactiva 3D</p></div><div><span class="badge">Datos del modelo</span><span class="badge">Sin dependencias externas</span></div></header>
<main>
<section class="stage" aria-label="Visualización tridimensional del campo magnético">
<canvas id="scene" aria-label="Campo magnético: arrastra para girar, rueda para acercar"></canvas>
<div class="hint">Arrastra para girar · rueda o pellizco para zoom · botón derecho para desplazar</div>
</section>
<aside>
<h2>Controles de visualización</h2>
<label><input id="showLines" type="checkbox" checked> Líneas del campo</label>
<label><input id="showArrows" type="checkbox" checked> Flechas de dirección B</label>
<label><input id="showSphere" type="checkbox" checked> Superficie esférica</label>
<label><input id="showAxes" type="checkbox" checked> Ejes de referencia</label>
<div class="section"><h2>Exportar imagen</h2><div class="actions"><button id="saveImage">Guardar PNG</button><button id="resetView">Restablecer vista</button></div><p class="legend">La imagen incluye el gráfico tal como se muestra.</p></div>
<div class="section"><h2>Qué representa</h2>
<p>La esfera contiene el campo magnético estático del modelo analítico. Los colores de las líneas avanzan del azul al amarillo siguiendo el sentido de <b>B</b>; las puntas de flecha también indican ese sentido.</p>
<p class="legend">La superficie exterior es una superficie de flujo: en el modelo, el campo no la atraviesa. El tamaño y la intensidad están normalizados para visualizarse, no corresponden a un dispositivo real.</p>
<p class="warning"><b>Importante:</b> las líneas son integraciones numéricas del campo calculado, no órbitas de partículas ni movimiento del plasma. No se simulan presión, rotación, estabilidad, transporte ni pérdidas.</p></div>
<div class="section legend"><b>Modelo:</b> ∇·B = 0; ∇×B = λB; J×B = 0.<br><b>Magnitud central:</b> <span id="b0"></span> (unidad arbitraria)<br><b>Radio:</b> <span id="radius"></span> (unidad arbitraria)<br><b>λ:</b> <span id="lambda"></span> (inversa de la unidad de longitud)</div>
</aside>
<footer><b>Interpretación:</b> comprobación visual de un campo force-free estático en una esfera. Una solución que satisface estas ecuaciones no demuestra confinamiento de un plasma de fusión ni viabilidad de un reactor.</footer>
</main>
<script>
const DATA=__FIELD_DATA__;
const canvas=document.getElementById("scene"),ctx=canvas.getContext("2d");
document.getElementById("b0").textContent=Number(DATA.central_field).toPrecision(3);
document.getElementById("radius").textContent=Number(DATA.radius).toPrecision(3);
document.getElementById("lambda").textContent=Number(DATA.lambda).toPrecision(5);
let yaw=-0.65,pitch=0.3,zoom=1.0,panX=0,panY=0,drag=null;const pointers=new Map();let pinchDistance=0;
function resize(){const dpr=Math.min(window.devicePixelRatio||1,2),r=canvas.getBoundingClientRect();canvas.width=Math.round(r.width*dpr);canvas.height=Math.round(r.height*dpr);ctx.setTransform(dpr,0,0,dpr,0,0);draw()}
function rotate(p){let [x,y,z]=p,c=Math.cos(yaw),s=Math.sin(yaw),x1=c*x+s*z,z1=-s*x+c*z,cp=Math.cos(pitch),sp=Math.sin(pitch);return [x1,cp*y-sp*z1,sp*y+cp*z1]}
function project(p){const [x,y,z]=rotate(p),r=canvas.getBoundingClientRect(),scale=Math.min(r.width,r.height)*0.37*zoom,depth=3.6-z;return {x:r.width/2+panX+x*scale*3.6/depth,y:r.height/2+panY-y*scale*3.6/depth,z,scale:scale*3.6/depth}}
function line(a,b,color,width=1,alpha=1){const p=project(a),q=project(b);ctx.globalAlpha=alpha;ctx.strokeStyle=color;ctx.lineWidth=width;ctx.beginPath();ctx.moveTo(p.x,p.y);ctx.lineTo(q.x,q.y);ctx.stroke();ctx.globalAlpha=1}
function drawSphere(){const n=72;for(let j=1;j<8;j++){const theta=Math.PI*j/8;for(let i=0;i<n;i++){const a=2*Math.PI*i/n,b=2*Math.PI*(i+1)/n;line([Math.sin(theta)*Math.cos(a),Math.sin(theta)*Math.sin(a),Math.cos(theta)],[Math.sin(theta)*Math.cos(b),Math.sin(theta)*Math.sin(b),Math.cos(theta)],"#8fb4d5",0.7,0.28)}}for(let j=0;j<12;j++){const phi=2*Math.PI*j/12;for(let i=0;i<n;i++){const a=Math.PI*i/n,b=Math.PI*(i+1)/n;line([Math.sin(a)*Math.cos(phi),Math.sin(a)*Math.sin(phi),Math.cos(a)],[Math.sin(b)*Math.cos(phi),Math.sin(b)*Math.sin(phi),Math.cos(b)],"#8fb4d5",0.7,0.28)}}}
function drawAxes(){const axes=[[[0,0,0],[1.22,0,0],"#ff7b82","x"],[[0,0,0],[0,1.22,0],"#83e28a","y"],[[0,0,0],[0,0,1.22],"#75baff","z"]];for(const [a,b,c,t] of axes){line(a,b,c,1.3,0.75);const p=project(b);ctx.fillStyle=c;ctx.font="12px system-ui";ctx.fillText(t,p.x+4,p.y-4)}}
function colorAt(t){const hue=205-170*t;return `hsl(${hue} 88% 64%)`}
function drawLines(){const all=[];for(const points of DATA.lines){for(let i=1;i<points.length;i++){all.push({a:points[i-1],b:points[i],t:i/(points.length-1),depth:(rotate(points[i-1])[2]+rotate(points[i])[2])/2})}}all.sort((a,b)=>a.depth-b.depth);for(const s of all)line(s.a,s.b,colorAt(s.t),1.7,0.82)}
function drawArrows(){for(const v of DATA.vectors){const p=v.position,d=v.direction,q=[p[0]+0.12*d[0],p[1]+0.12*d[1],p[2]+0.12*d[2]],a=project(p),b=project(q),dx=b.x-a.x,dy=b.y-a.y,len=Math.hypot(dx,dy);if(len<2)continue;const ux=dx/len,uy=dy/len,size=5;ctx.strokeStyle="#fff1bc";ctx.fillStyle="#fff1bc";ctx.globalAlpha=0.86;ctx.lineWidth=1.2;ctx.beginPath();ctx.moveTo(a.x,a.y);ctx.lineTo(b.x,b.y);ctx.stroke();ctx.beginPath();ctx.moveTo(b.x,b.y);ctx.lineTo(b.x-size*ux-size*.65*uy,b.y-size*uy+size*.65*ux);ctx.lineTo(b.x-size*ux+size*.65*uy,b.y-size*uy-size*.65*ux);ctx.closePath();ctx.fill();ctx.globalAlpha=1}}
function draw(){const r=canvas.getBoundingClientRect();if(!r.width||!r.height)return;ctx.clearRect(0,0,r.width,r.height);if(document.getElementById("showSphere").checked)drawSphere();if(document.getElementById("showAxes").checked)drawAxes();if(document.getElementById("showLines").checked)drawLines();if(document.getElementById("showArrows").checked)drawArrows()}
for(const id of ["showSphere","showAxes","showLines","showArrows"])document.getElementById(id).addEventListener("change",draw);
canvas.addEventListener("pointerdown",e=>{pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});canvas.setPointerCapture(e.pointerId);if(pointers.size===1)drag={x:e.clientX,y:e.clientY,button:e.button};if(pointers.size===2){const ps=[...pointers.values()];pinchDistance=Math.hypot(ps[0].x-ps[1].x,ps[0].y-ps[1].y);drag=null}});
canvas.addEventListener("pointermove",e=>{if(!pointers.has(e.pointerId))return;pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});if(pointers.size===2){const ps=[...pointers.values()],distance=Math.hypot(ps[0].x-ps[1].x,ps[0].y-ps[1].y);if(pinchDistance>0)zoom=Math.max(0.55,Math.min(2.5,zoom*distance/pinchDistance));pinchDistance=distance;draw();return}if(!drag)return;const dx=e.clientX-drag.x,dy=e.clientY-drag.y;if(drag.button===2){panX+=dx;panY+=dy}else{yaw+=dx*0.009;pitch=Math.max(-1.45,Math.min(1.45,pitch+dy*0.009))}drag.x=e.clientX;drag.y=e.clientY;draw()});
canvas.addEventListener("pointerup",e=>{pointers.delete(e.pointerId);if(pointers.size===1){const p=[...pointers.values()][0];drag={x:p.x,y:p.y,button:0}}else drag=null;pinchDistance=0});canvas.addEventListener("pointercancel",e=>{pointers.delete(e.pointerId);drag=null;pinchDistance=0});canvas.addEventListener("contextmenu",e=>e.preventDefault());
canvas.addEventListener("wheel",e=>{e.preventDefault();zoom=Math.max(0.55,Math.min(2.5,zoom*Math.exp(-e.deltaY*0.001)));draw()},{passive:false});
document.getElementById("resetView").addEventListener("click",()=>{yaw=-0.65;pitch=0.3;zoom=1;panX=panY=0;draw()});
document.getElementById("saveImage").addEventListener("click",()=>{const a=document.createElement("a");a.download="campo-magnetico-esferico.png";a.href=canvas.toDataURL("image/png");a.click()});
new ResizeObserver(resize).observe(canvas);resize();
</script>
</body>
</html>
"""
