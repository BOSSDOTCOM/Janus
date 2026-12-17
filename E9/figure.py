"""Generate a portable, accessible visual explanation from the locked arm ledgers."""
from analysis import rows,save,output
import json
arms=['test','replica']
data={}
for t in rows(output/'work.csv'):
 if t['sample'] in [a+str(d) for a in arms for d in (4,5,6)] and t['m'] in ['0','1','7','8','54','100','101']:
    data.setdefault(t['sample'],{})[t['m']]={k:int(t[k]) for k in ['N','n','outerRetry','retry','used','known','scouts','ev','saved']}
for a in arms:
 for d in (4,5,6):assert len(data[a+str(d)])==(5 if d==6 else 7)
clock=list(rows(output/'timing.csv'))
html=r'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Janus · What did the second question cost?</title>
<style>
*{box-sizing:border-box}body{max-width:1060px;margin:0 auto;background:#f7f5ee;color:#172e35;font:17px/1.48 system-ui;padding:30px}h1,h2,p{margin:.4em 0}h1{font:clamp(34px,5vw,58px)/1.06 Georgia;letter-spacing:-1px;max-width:850px}h2{font:30px Georgia}small,.small{font-size:14px;color:#43555e}.over{font-weight:bold;color:#075e58;letter-spacing:.14em;font-size:13px}article{padding:24px 0;border-bottom:1px solid #abb8b4}
button,select{border-radius:6px;border:1px solid #a6b5b5;padding:9px 16px;color:#172e35;background:white;font:inherit;cursor:pointer}button[aria-pressed=true]{background:#193e45;color:white}nav{display:flex;align-items:center;gap:10px;flex-wrap:wrap;padding:16px 0}section{background:white;padding:24px;border-radius:12px;margin:16px 0}a{color:#075e58}.bars{display:grid;grid-template-columns:190px 1fr 116px;gap:13px;align-items:center;font-size:15px;font-variant-numeric:tabular-nums}.bar{display:flex;gap:0;height:26px;background:#f0f4f3}.bar span{background:#146960}.bar i{background:repeating-linear-gradient(135deg,#ae4818,#ae4818 5px,#c75c26 5px,#c75c26 9px)}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;font-size:15px}td,th{padding:9px;text-align:right;border-bottom:1px solid #ddd}td:first-child,th:first-child{text-align:left}.box{overflow:auto}.facts{display:grid;grid-template-columns:1fr 1fr;gap:1rem}.facts b{font:35px Georgia;display:block}.neg{color:#9b3815}.pos{color:#076755}
@media(max-width:650px){body{padding:16px}section{padding:14px}.bars{grid-template-columns:1fr 100px;gap:5px}.bar{grid-column:1/3;grid-row:auto}.bars strong{grid-column:2}.bars label{grid-column:1/3}.facts{grid-template-columns:1fr}}
</style>
<header><div class="over">JANUS / E9 &nbsp; · &nbsp; THE ECONOMICS OF PROOF</div>
<h1>How much does a second look cost?</h1>
<p>After finding a good move, the engine can ask a cheaper question about the next one. Can it do better? A promising answer can force another search. Sometimes the first search already proved enough.</p></header>
<nav><select id="month" aria-label="Game population"><option value="test">January 2015</option><option value="replica">January 2019</option></select>
<button data-d="4">4 plies</button><button data-d="5">5 plies</button><button data-d="6">6 plies</button></nav>
<div id="panel" aria-live="polite"></div>
<article><h2>What survived the stopwatch?</h2><p>Whole five-ply sweeps of 256 games, in milliseconds. Savings compare the second method to the first. Intervals resample games. Layouts change code alignment.</p><div class="box"><table><thead><tr><th>Change</th><th>Layout</th><th>Before</th><th>After</th><th>Saved</th><th>95% interval</th></tr></thead><tbody id="times"></tbody></table></div>
<p class="small">Times are from the registered shared worker. See the <a href="../Results.md">full analysis</a> for controls, block uncertainty and compact code. These tests measure finite decisions, not playing strength.</p></article>
<article><h2>A different price for the same conclusion</h2><p>One reply refutes the candidate cheaply. Another leaves the search better prepared for the following branches. This controlled training example isolates the difference.</p><img src="../proof/Handoff.svg" style="width:100%" alt="A cheaper local proof creates more work after returning because it leaves different move-ordering evidence."><p><a href="../proof/README.md">How the intervention works</a> · <a href="work.csv">Visit counts</a> · <a href="timing.csv">Timings</a></p></article>
<script>
const data=DATA,clock=CLOCK,fmt=x=>x.toLocaleString("en-US"),pct=(a,b)=>(100*(1-b/a)).toFixed(2),doc=id=>document.getElementById(id);
let depth=5;
function show(){
let arm=doc("month").value,ds=data[arm+depth],mx=Math.max(...Object.values(ds).map(x=>x.n)),methods=[[0,"Guarded alpha-beta"],[1,"Narrow questions"],[7,"Keep exact answers"],[8,"Store bounds"],[54,"Axiom schedule"]];
document.querySelectorAll("button").forEach(b=>b.setAttribute('aria-pressed',Number(b.dataset.d)===depth));
let row=([k,name])=>{let r=ds[k];return '<label>'+name+'</label><div aria-hidden="true" class="bar"><span style="width:'+100*(r.n-r.outerRetry)/mx+'%"></span><i style="width:'+100*r.outerRetry/mx+'%"></i></div><strong>'+fmt(r.n)+'</strong>'};
let change=(x,y)=>'<b class="'+(x>=y?'pos':'neg')+'">'+Math.abs(pct(x,y)).toFixed(2)+'% '+(x>=y?'fewer':'more')+'</b>';
doc('panel').innerHTML='<div class="facts"><div>Plain ordering with narrow questions'+(ds[100]?change(ds[100].n,ds[101].n):'<p>Not sampled at six plies</p>')+'</div><div>Guarded ordering with narrow questions'+change(ds[0].n,ds[1].n)+'</div></div><p class="small">Visits relative to the same ordering with alpha-beta. '+ds[0].N+' games · one tactical ply. '+(depth===6?'Small exploratory sample.':'')+'</p>'+
'<section><h2>Whole searches, counted once</h2><p class="small">Striped orange shows work inside the outermost retries. Green is everything else. Shorter means fewer visits.</p><div class="bars">'+methods.map(row).join('')+'</div></section>'+
'<section><h2>Count the work, not just the retries</h2><p>Carrying exact answers forward cut the retry count by <b>'+pct(ds[1].retry,ds[7].retry)+'%</b>. Total visits fell by <b>'+pct(ds[1].n,ds[7].n)+'%</b>. Caching valid bounds instead saved <b>'+pct(ds[1].n,ds[8].n)+'%</b> of visits.</p><div class="box"><table><thead><tr><th>Method</th><th>Retries</th><th>Inside retries</th><th>Table cuts</th><th>Evaluations</th></tr></thead><tbody>'+methods.map(([k,n])=>'<tr><td>'+n+'</td>'+['retry','outerRetry','used','ev'].map(x=>'<td>'+fmt(ds[k][x])+'</td>').join('')+'</tr>').join('')+'</tbody></table></div><p class="small">A retry can contain useful work. Cutting a retry may change future branches. Visit reductions require a separate timing check.</p></section>';
doc('times').innerHTML=clock.filter(r=>r.name.startsWith(arm)).map(r=>'<tr><td>'+({main:'Table → Axiom',bridge:'Alpha-beta → Table',memory:'Narrow → Table'})[r.name.slice(arm.length,-1)]+'</td><td>'+r.name.slice(-1)+'</td><td>'+Number(r.msA).toFixed(1)+'</td><td>'+Number(r.msB).toFixed(1)+'</td><td>'+Number(r.save).toFixed(2)+'%</td><td>'+Number(r.lo).toFixed(2)+' to '+Number(r.hi).toFixed(2)+'%</td></tr>').join('');
}
doc("month").onchange=show;document.querySelectorAll("button").forEach(b=>b.onclick=()=>{depth=Number(b.dataset.d);show()});show();
</script></html>'''
(output/'explore.html').write_bytes(html.replace('DATA',json.dumps(data)).replace('CLOCK',json.dumps(clock)).encode('utf-8'))
