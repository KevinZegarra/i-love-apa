"""Visor de páginas al estilo de un lector de PDF: miniaturas, desplazamiento y zoom."""
from __future__ import annotations

import base64

_PLANTILLA = """<!doctype html><html><head><meta charset="utf-8"><style>
*{box-sizing:border-box}html,body{margin:0;height:100%;font-family:Inter,system-ui,sans-serif}
#v{display:flex;height:100%;background:#E8ECF3;border:1px solid #E2E8F0;border-radius:12px;overflow:hidden;position:relative}
#th{width:104px;flex:none;overflow-y:auto;background:#F1F4F9;padding:12px 0;border-right:1px solid #E2E8F0;text-align:center}
#th div{margin:0 auto 12px;width:76px;cursor:pointer}
#th img{width:76px;display:block;border:2px solid transparent;border-radius:3px;box-shadow:0 1px 4px #0003;background:#fff}
#th .on img{border-color:#4F46E5}
#th span{font-size:11px;color:#475569}
#pg{flex:1;overflow:auto;padding:16px 16px 72px;text-align:center}
#pg img{display:block;margin:0 auto 14px;background:#fff;box-shadow:0 2px 10px #0003;height:auto}
#bar{position:absolute;left:50%;bottom:14px;transform:translateX(-50%);display:flex;gap:6px;align-items:center;
background:#2B2F3A;color:#fff;padding:6px 10px;border-radius:8px;font-size:13px;box-shadow:0 4px 14px #0005}
#bar button{background:none;border:0;color:#fff;font-size:17px;cursor:pointer;padding:2px 7px;border-radius:5px}
#bar button:hover{background:#ffffff26}
@media(max-width:600px){#th{display:none}#pg{padding:10px 8px 72px}}#bar{white-space:nowrap}#bar input{width:42px;text-align:center;background:#454B5A;color:#fff;border:0;border-radius:4px;padding:4px}
#z{min-width:46px;text-align:center;background:#454B5A;border-radius:4px;padding:4px 6px}
#bar i{width:1px;height:18px;background:#ffffff44;margin:0 4px}
</style></head><body><div id="v"><div id="th">__MINIS__</div><div id="pg">__PAGINAS__</div>
<div id="bar"><button id="up" title="Anterior">&#8963;</button><button id="dn" title="Siguiente">&#8964;</button>
<input id="n" value="1"> <span>/ __TOTAL__</span><i></i>
<button id="zm" title="Alejar">&#8722;</button><button id="zp" title="Acercar">&#43;</button><span id="z">100%</span></div></div>
<script>
const pg=document.getElementById('pg'),ims=[...pg.querySelectorAll('img')],ths=[...document.querySelectorAll('#th div')],
n=document.getElementById('n'),z=document.getElementById('z'),T=__TOTAL__;let zoom=1,cur=1;
function ancho(){return Math.max(120,(pg.clientWidth-32)*zoom)}
function aplicar(){ims.forEach(i=>i.style.width=ancho()+'px');z.textContent=Math.round(zoom*100)+'%'}
function ir(p){p=Math.min(T,Math.max(1,p));ims[p-1].scrollIntoView({block:'start'});marcar(p)}
function marcar(p){cur=p;n.value=p;ths.forEach((t,i)=>t.classList.toggle('on',i==p-1));
 const t=ths[p-1];if(t){const c=t.parentNode;if(t.offsetTop<c.scrollTop||t.offsetTop+t.offsetHeight>c.scrollTop+c.clientHeight)c.scrollTop=t.offsetTop-20}}
pg.addEventListener('scroll',()=>{let b=1;const y=pg.getBoundingClientRect().top+pg.clientHeight/3;
 ims.forEach((i,k)=>{if(i.getBoundingClientRect().top<=y)b=k+1});marcar(b)});
ths.forEach((t,i)=>t.onclick=()=>ir(i+1));
document.getElementById('up').onclick=()=>ir(cur-1);document.getElementById('dn').onclick=()=>ir(cur+1);
document.getElementById('zm').onclick=()=>{zoom=Math.max(.4,zoom-.15);aplicar()};
document.getElementById('zp').onclick=()=>{zoom=Math.min(2.5,zoom+.15);aplicar()};
n.onchange=()=>ir(parseInt(n.value)||1);window.onresize=aplicar;aplicar();marcar(1);
</script></body></html>"""


def visor_html(paginas: list[bytes]) -> str:
    """HTML autocontenido del visor (miniaturas a la izquierda, páginas a la derecha)."""
    uris = ["data:image/png;base64," + base64.b64encode(p).decode() for p in paginas]
    minis = "".join(f'<div><img src="{u}" alt=""><span>{i}</span></div>' for i, u in enumerate(uris, 1))
    hojas = "".join(f'<img src="{u}" alt="Página {i}">' for i, u in enumerate(uris, 1))
    return (_PLANTILLA.replace("__MINIS__", minis).replace("__PAGINAS__", hojas)
            .replace("__TOTAL__", str(len(paginas))))
