// ---------- liike: yhteinen kuntien sivuille ja etusivulle (paivita.py upottaa tämän molempiin pohjiin) ----------
// Kaikki piirretään ensin lopulliseen tilaansa ja vasta sitten liikutetaan, joten sivu on oikein myös ilman liikettä.
// Jos käyttäjä on pyytänyt vähemmän liikettä (prefers-reduced-motion), mitään ei animoida.
const LIIKE={ on:()=>!matchMedia('(prefers-reduced-motion: reduce)').matches, eka:true, muisti:new Map(), kayra:'cubic-bezier(0.16, 1, 0.3, 1)' };
setTimeout(()=>{ LIIKE.eka=false; },900);
function tween(ms,f,loppu){
  if(!LIIKE.on()){ f(1); if(loppu) loppu(); return; }
  const t0=performance.now(), askel=nyt=>{ const p=Math.min(1,Math.max(0,(nyt-t0)/ms)); f(1-Math.pow(1-p,3)); if(p<1) requestAnimationFrame(askel); else if(loppu) loppu(); };
  f(0); requestAnimationFrame(askel);
}
// Pylväät ja palkit: ennen uudelleenpiirtoa otetaan talteen vanhat mitat, piirron jälkeen liu'utaan niistä uusiin (ensimmäisellä kerralla nollasta).
function palkitEnnen(el,sel,omin,avain){ const m=new Map(); el.querySelectorAll(sel).forEach(b=>{ const k=b.closest('['+avain+']'); if(k) m.set(k.getAttribute(avain),b.style[omin]); }); return m; }
function palkitLiikkeelle(el,sel,omin,avain,ennen){
  if(!LIIKE.on()) return;
  const palkit=[...el.querySelectorAll(sel)], kohteet=palkit.map(b=>b.style[omin]), ms=ennen.size?260:650;
  palkit.forEach(b=>{ const k=b.closest('['+avain+']'); b.style.transition='none'; b.style[omin]=(k&&ennen.get(k.getAttribute(avain)))||'0%'; });
  void el.offsetHeight;
  palkit.forEach((b,i)=>{ b.style.transition=`${omin} ${ms}ms ${LIIKE.kayra}`; b.style[omin]=kohteet[i]; });
}
// Luvut: elementillä on data-rk (avain), data-rv (arvo) ja data-rf (muotoilijan nimi). Luku rullaa edellisestä arvosta uuteen.
function rullaa(juuri,muodot){
  juuri.querySelectorAll('[data-rk]').forEach(e=>{
    const k=e.dataset.rk, uusi=+e.dataset.rv, f=muodot[e.dataset.rf], vanha=LIIKE.muisti.has(k)? LIIKE.muisti.get(k) : 0;
    if(!isFinite(uusi)||!f) return; LIIKE.muisti.set(k,uusi);
    if(!LIIKE.on()||vanha===uusi) return;
    const loppu=e.innerHTML; tween(LIIKE.eka?650:400, p=>{ e.textContent=f(vanha+(uusi-vanha)*p); }, ()=>{ e.innerHTML=loppu; });
  });
}
// Viivakaaviot: pisteet (circle[data-s][data-i]) ja viivat (path[data-s]) liukuvat edellisestä muodosta uuteen, ensimmäisellä kerralla perusviivalta.
function viivatLiikkeelle(el){
  const svg=el.querySelector('svg'); if(!svg) return;
  const sarjat=new Map(); svg.querySelectorAll('circle[data-s]').forEach(c=>{ const s=c.dataset.s; if(!sarjat.has(s)) sarjat.set(s,[]); sarjat.get(s).push({c,i:+c.dataset.i,x:+c.getAttribute('cx'),y:+c.getAttribute('cy')}); });
  const nyt=[...sarjat].map(([s,ps])=>({ps,path:svg.querySelector(`path[data-s="${s}"]`)})), pohja=+svg.dataset.pohja;
  const avain='viiva:'+el.id, ennen=LIIKE.muisti.get(avain); LIIKE.muisti.set(avain,nyt.map(o=>o.ps.map(p=>[p.i,p.x,p.y])));
  if(!LIIKE.on()||!nyt.length) return;
  const sopii=!!ennen && ennen.length===nyt.length && nyt.every((o,k)=>o.ps.length===ennen[k].length && o.ps.every((p,j)=>p.i===ennen[k][j][0]));
  const alku=nyt.map((o,k)=>o.ps.map((p,j)=> sopii? [ennen[k][j][1],ennen[k][j][2]] : [p.x,pohja]));
  if(sopii && nyt.every((o,k)=>o.ps.every((p,j)=>Math.abs(p.x-alku[k][j][0])<.2&&Math.abs(p.y-alku[k][j][1])<.2))) return;
  tween(sopii?400:650, q=>nyt.forEach((o,k)=>{ let d='', edel=null;
    o.ps.forEach((p,j)=>{ const x=alku[k][j][0]+(p.x-alku[k][j][0])*q, y=alku[k][j][1]+(p.y-alku[k][j][1])*q; p.c.setAttribute('cx',x.toFixed(1)); p.c.setAttribute('cy',y.toFixed(1)); d+=(edel!==null&&p.i===edel+1?'L':'M')+x.toFixed(1)+' '+y.toFixed(1); edel=p.i; });
    if(o.path) o.path.setAttribute('d',d); }));
}
// Vihjelaatikko ja pystyviiva: hiiren kohdalla näkyy lähin vuosi ja kaikkien sarjojen arvot kerralla.
function naytaVihje(e,html){ const v=document.getElementById('tip'); v.innerHTML=html; v.style.display='block';
  v.style.left=Math.max(8,Math.min(e.clientX+14,innerWidth-v.offsetWidth-8))+'px'; v.style.top=Math.max(8,e.clientY-v.offsetHeight-12)+'px'; }
function piilotaVihje(){ document.getElementById('tip').style.display='none'; }
function ristikko(el,o){   // o: {xs:[x], ylä, ala, otsikot:[teksti], sarjat:[{nimi,vari,vals}], muoto}
  const svg=el.querySelector('svg'); if(!svg||!o.xs.length) return;
  const NS='http://www.w3.org/2000/svg', vb=svg.viewBox.baseVal, viiva=document.createElementNS(NS,'line'), alue=document.createElementNS(NS,'rect');
  viiva.setAttribute('class','risti'); viiva.setAttribute('y1',o.yla); viiva.setAttribute('y2',o.ala); viiva.setAttribute('x1',0); viiva.setAttribute('x2',0); viiva.style.opacity=0;
  for(const [k,v] of Object.entries({x:0,y:0,width:vb.width,height:vb.height,fill:'transparent'})) alue.setAttribute(k,v);
  svg.appendChild(viiva); svg.appendChild(alue);
  const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  alue.addEventListener('pointermove',e=>{ const r=svg.getBoundingClientRect(), x=(e.clientX-r.left)/r.width*vb.width;
    let i=0; o.xs.forEach((v,j)=>{ if(Math.abs(v-x)<Math.abs(o.xs[i]-x)) i=j; });
    viiva.style.transform=`translateX(${o.xs[i]}px)`; viiva.style.opacity=1;
    naytaVihje(e,`<b>${esc(o.otsikot[i])}</b>`+o.sarjat.filter(s=>s.vals[i]!==null&&s.vals[i]!==undefined).map(s=>`<br><i style="background:${s.vari}"></i>${esc(s.nimi)}: ${o.muoto(s.vals[i])}`).join('')); });
  alue.addEventListener('pointerleave',()=>{ viiva.style.opacity=0; piilotaVihje(); });
}
// Sivun avautuessa kortit nousevat paikalleen porrastetusti (CSS: .alku .kpi, .alku .card).
function kortitSisaan(){
  if(!LIIKE.on()) return;
  let j=0; document.querySelectorAll('.kpi, .card').forEach(k=>{ if(k.offsetParent===null) return; k.style.setProperty('--j',Math.min(j++,7)); });
  document.body.classList.add('alku'); setTimeout(()=>document.body.classList.remove('alku'),1100);
}
