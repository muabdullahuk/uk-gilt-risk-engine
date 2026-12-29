'use strict';
const el=id=>document.getElementById(id), tabs=['Overview','Instrument inspector','Curve explorer','Scenario laboratory','Portfolio comparison','Validation'];
let active=tabs[0], result, study, audit, applied='', pending=0;
const esc=x=>String(x??'—').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const gb=x=>new Intl.NumberFormat('en-GB',{style:'currency',currency:'GBP'}).format(x);
const dec=(x,d=4)=>Number(x).toFixed(d);
function table(headers,rows){return '<div class="scroll"><table><thead><tr>'+headers.map(h=>'<th>'+esc(h)+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map(c=>'<td>'+esc(c)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';}
function details(title,content){return '<details><summary>'+esc(title)+'</summary>'+content+'</details>';}
function card(label,value){return '<div class="card">'+esc(label)+'<strong>'+esc(value)+'</strong></div>';}
function chart(pairs,unit,label){
 const w=760,h=205,left=88,right=730,top=25,btm=154;
 const xx=pairs.map(p=>p[0]),yy=pairs.map(p=>p[1]),min=Math.min(...yy,0),max=Math.max(...yy,0);
 const x=t=>left+(right-left)*(t-xx[0])/(xx.at(-1)-xx[0]||1), y=v=>btm-(btm-top)*(v-min)/(max-min||1);
 const pts=pairs.map(([t,v])=>x(t)+','+y(v)).join(' ');
 return '<svg viewBox="0 0 '+w+' '+h+'" role="img" aria-label="'+esc(label)+'"><title>'+esc(label)+'</title><g font-family="system-ui" font-size="12" fill="#264947"><text x="8" y="15">'+esc(unit)+'</text><text x="9" y="38">'+dec(max,2)+'</text><text x="9" y="154">'+dec(min,2)+'</text><path stroke="#aabeb6" fill="none" d="M88 25V154H730 M88 '+y(0)+'H730"/><polyline fill="none" stroke="#117272" stroke-width="3" points="'+pts+'"/>'+[xx[0],10,20,xx.at(-1)].filter((v,i,a)=>a.indexOf(v)===i&&v>=xx[0]&&v<=xx.at(-1)).map(t=>'<text x="'+x(t)+'" y="174" text-anchor="middle">'+t+'</text>').join('')+'<text x="404" y="196" text-anchor="middle">Maturity (years)</text></g></svg>';
}
function draw(){
 document.querySelectorAll('nav button').forEach(b=>b.setAttribute('aria-current',b.textContent===active));
 const staticView=active==='Portfolio comparison'||active==='Validation';
 if(!result&&!staticView){el('page').textContent='Calculation unavailable for these inputs.';return;}
 const r=result,t=r?.total,hs=r?.holdings,k='curve_dv01_gbp_per_bp';
 let html=r?'<h1>'+active+'</h1><p class="meta">Historical curve '+esc(r.as_of)+' · Buyer settlement '+esc(r.settlement)+' · '+esc(r.portfolio)+'</p>':'<h1>'+active+'</h1>';
 if(r?.errors.length)html+='<p>Coverage '+r.coverage+'. Complete portfolio total unavailable.</p>'+table(['ISIN','Reason'],r.errors.map(e=>[e.isin,e.reason]));
 if(active==='Overview'){
 html+='<div class="cards">'+card('Model dirty value',t?gb(t.dirty_gbp):'Unavailable')+card('Parallel DV01 · loss / bp',t?gb(t[k]):'Unavailable')+card('Holdings priced',r.coverage)+'</div><h2>Where is rate risk concentrated?</h2>'+table(['ISIN','Maturity range','Nominal GBP','Model dirty','Value weight','Curve DV01 £/bp'],[...hs].sort((a,b)=>b[k]-a[k]).map(h=>[h.isin,h.bucket,gb(h.nominal_gbp),gb(h.dirty_gbp),t?dec(h.value_weight_pct,2)+'%':'Unavailable',gb(h[k])]));
 if(t)html+=details('Reconcile settlement value',table(['Clean','Accrued','Dirty','Valuation-date PV'],[[t.clean_gbp,t.accrued_gbp,t.dirty_gbp,t.valuation_pv_gbp].map(gb)]));
 html+='<p><button data-view="Instrument inspector">Inspect discounted payments</button> <button data-view="Curve explorer">Inspect source curve</button></p><p>Observed market prices are unavailable.</p>';
 }else if(active==='Instrument inspector'){
 for(const [id,i] of Object.entries(r.inspections)){
 const h=hs.find(v=>v.isin===id),b=i.terms;
 html+='<h2>'+esc(b.name)+'</h2><p>'+esc(id)+' · First issued '+esc(b.issue)+' · Matures '+esc(b.maturity)+' · <a href="'+esc(b.source)+'">Original prospectus</a></p>';
 html+=table(['Dirty / £100','Accrued / £100','Model redemption yield','Modified duration (yr)','Convexity (yr²)'],[[dec(h.dirty_per100,6),dec(i.accrued_per100,6),dec(h.yield_metrics.model_yield_decimal*100)+'%',dec(h.yield_metrics.modified_years),dec(h.yield_metrics.convexity_years2)]]);
 html+=details('Issue terms and conventions',table(['Field','Terms'],[['Annual coupon',b.coupon+'%'],['Frequency','Semiannual'],['Currency','GBP'],['Redemption','£100 per £100 nominal'],['First contractual coupon',b.first],['Published first coupon',dec(b.first_amount,6)+' per £100'],['Last actual payment',i.schedule.at(-1).payment],['Accrual','Actual/Actual on contractual quasi dates'],['Record date','7 London business days before payment; inclusive']]));
 html+=details('Coupon schedule and settlement discount factors',table(['Accrual start','Contractual end','Paid','Last entitled','Coupon / £100','Principal / £100','Buyer earns','DF ratio','PV / £100'],i.schedule.map(x=>[x.start,x.contractual,x.payment,x.last_entitled,x.coupon,x.principal,x.entitled?'Yes':'No',x.entitled?dec(x.settlement_df_ratio,8):'—',dec(x.pv_per100,6)])));
 }
 }else if(active==='Curve explorer'){
 const c=r.curve;
 html+='<p>Bank of England · Daily UK nominal government spot estimates · Continuous annual rates. Linear zero interpolation; flat zero below the first tenor.</p>'+chart(r.interpolated,'Rate (%)','Estimated spot rate by tenor')+details('Published nodes',table(['Tenor (years)','Source rate (%)'],c.nodes.map(([x,y])=>[x,y])))+details('Snapshot provenance',table(['Property','Value'],Object.entries({Observation:c.observation,Sheet:c.sheet,Member:c.member,Snapshot:c.snapshot,Parser:c.parser})))+'<p><a href="'+esc(c.source)+'">Bank of England archive</a></p>';
 }else if(active==='Scenario laboratory'){
 html+='<p>Frozen-date curve shock · '+esc(applied)+' · Change inputs below. Twist pivot 10 years for steepener/flattener.</p>'+chart(r.shocks,'Shock (bp)','Scenario shock by tenor')+details('Exact scenario definition',table(['Maturity (yr)','Shock (bp)'],r.shocks));
 html+=table(['ISIN','Base','Repriced','Signed P&L','P&L %','Key-rate estimate','Residual'],[...hs,...(t?[{isin:'Portfolio',...t}]:[])].map(h=>[h.isin,gb(h.dirty_gbp),gb(h.repriced_gbp),gb(h.pnl_gbp),dec(h.pnl_pct,3),gb(h.approx_gbp),gb(h.residual_gbp)]));
 html+=details('Scenario source snapshots',table(['Observation','Snapshot SHA-256'],Object.entries(r.curve_snapshots)));
 html+=details('Separate scalar redemption-yield experiment',table(['ISIN','Shock (bp)','Exact / £100','Duration only','Duration + convexity'],hs.map(h=>{const y=h.yield_metrics;return [h.isin,y.yield_shock_bp,dec(y.exact_per100),dec(y.duration_per100),dec(y.duration_convexity_per100)];})));
 }else if(active==='Portfolio comparison'){
 const cs=study.cases,base=cs.steepener.map(x=>x.total);
 html='<h1>Portfolio comparison</h1><p class="meta">Pinned study · 22 September 2022 · Hypothetical portfolios</p><h2>Same parallel sensitivity, different twist exposure</h2>'+table(['Measure','Intermediate','Barbell'],[['Model value',...base.map(x=>gb(x.dirty_gbp))],['Curve DV01 £/bp',...base.map(x=>gb(x[k]))],...Object.entries(cs).map(([n,ps])=>[n+' P&L',...ps.map(p=>gb(p.total.pnl_gbp))])]);
 html+=details('Key-rate profiles',table(['Tenor','Intermediate £/bp','Barbell £/bp'],Object.keys(base[0].key_rate_gbp_per_bp).sort((a,b)=>a-b).map(t=>[t,...base.map(i=>gb(i.key_rate_gbp_per_bp[t]))])));
 html+=details('Holdings and matching constraints', '<p>Target £1 on value and £0.01/bp on parallel DV01. Positive nominal, rounded to pennies.</p>'+study.holdings.map(h=>'<pre>'+esc(h)+'</pre>').join(''));
 }else{
 html+=(r?'<p>Historical observation age '+r.curve.age_calendar_days+' calendar days.</p>':'<p>No active valuation. Saved release checks are shown below.</p>')+table(['Check','Recorded release result'],Object.entries(audit).map(([k,v])=>[k,typeof v==='object'?JSON.stringify(v):v]))+'<p><a href="/sources">Source register CSV</a> · <a href="/support">Instrument support matrix</a> · <a href="/manifest">Run manifest</a></p>';
 }
 el('page').innerHTML=html;
 el('page').querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>{active=b.dataset.view;draw();});
}
async function apply(e){
 if(e)e.preventDefault();
 const request=++pending;
 try{
 const q=Object.fromEntries(['csv','date','settle','scenario','bp','later'].map(i=>[i,el(i).value]));
 if(q.scenario==='custom')q.pairs=JSON.parse(el('pairs').value);
 const resp=await fetch('/calculate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(q)});const data=await resp.json();if(request!==pending)return;if(!resp.ok)throw Error(data.error||resp.statusText);
 result=data;applied=q.scenario;el('error').textContent='';draw();
 }catch(err){if(request!==pending)return;result=null;el('error').textContent=err.message;draw();}
}
for(const t of tabs){const b=document.createElement('button');b.textContent=t;b.onclick=()=>{active=t;draw();};document.querySelector('nav').appendChild(b);}
document.querySelector('form').onsubmit=apply;
el('file').onchange=async()=>{const f=el('file').files[0];if(f&&f.size<=128000)el('csv').value=await f.text();else el('error').textContent='Choose a CSV smaller than 128 KB.';};
el('export').onclick=()=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([el('csv').value],{type:'text/csv'}));a.download='holdings.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);};
(async()=>{try{[study,audit,el('csv').value]=await Promise.all([fetch('/study').then(x=>x.json()),fetch('/validation').then(x=>x.json()),fetch('/sample').then(x=>x.text())]);await apply();}catch(e){el('error').textContent=e.message;}})();
