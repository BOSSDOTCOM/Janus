"""Generate a portable offline view of visit distributions. No external dependencies."""
from pathlib import Path
import csv,sys,json
folder=Path(sys.argv[1] if len(sys.argv)>1 else 'analysis')
def read(table):return list(csv.DictReader((folder/(table+'.csv')).open()))
data={}
for sample in ('test4','natural4','replica4'):
    data[sample]=[dict(game=r['game'],**{k:int(r[k]) for k in ('skip','gain','gross','acquisition','action')}) for r in read('labels') if r['sample']==sample]
budgets=[{k:r[k] for k in ('sample','score','k','pct','net')} for r in read('budgets') if r['sample'] in data]
s="""<!DOCTYPE html><html lang="en"><meta charset="utf-8"><title>Janus · The price of an extra iteration</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{margin:auto;padding:3vw;max-width:1000px;font:17px/1.48 system-ui;color:#183345;background:#f7f6f1}
h1{font: bold clamp(32px,5vw,60px)/1.08 Georgia;margin:16px 0}h2{font: bold 25px Georgia;margin:24px 0 6px}
header{letter-spacing:2px;font-size:13px;font-weight:bold;color:#07796f}p{max-width:82ch}
svg{display:block;width:100%;background:white;border:1px solid #d9dedd;border-radius:12px}text{font:14px system-ui;fill:#183345}
select{font:inherit;padding:5px;color:inherit}td,th{text-align:right;padding:.3em .7em;border-bottom:1px solid #ccd6d6}td:first-child,th:first-child{text-align:left}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}div{overflow:auto}
small{display:block;margin:10px 0;color:#46606c}input{width:45%;vertical-align:middle}strong{color:#006b63}output{font-weight:bold}
</style>
<header>JANUS &nbsp; / &nbsp; E7 &nbsp; / &nbsp; D4 + Q1</header>
<h1>Who benefits from one more iteration?</h1>
<p>Each point represents a different game. A positive gain means fewer visits to reach an equally good decision, including the extra iteration. These graphs show work, independent of timing.</p>
<label>Population <select id="pop"><option value="test4">June · balanced</option><option value="natural4">July · natural</option><option value="replica4">August · replication</option></select></label>
<h2>Opportunity is concentrated</h2>
<p id="summary"></p><svg viewBox="0 0 850 285" id="curve" role="img" aria-label="Cumulative positive gain by fraction of all roots"></svg>
<small>Green ranks all gains from largest to smallest, clipping losses to zero. Dashed line distributes the same positive gain equally among the winners. The gray diagonal distributes it among all games. Hover over points to see the counts.</small>
<h2>Hard searches can be poor purchases</h2>
<svg viewBox="0 0 850 300" id="scatter" role="img" aria-label="Baseline work and gain"></svg>
<p><label>Illustrative fraction of acquisition cost charged <input type="range" min="0" max="100" value="100" id="price"> <output id="pct">100%</output></label></p>
<p id="what"></p><small>The outlined points are the frozen gate's choices. At 100% the plotted costs are actual visits. Other prices are accounting scenarios assuming the same ordering effects. No cheaper implementation has been demonstrated.</small>
<h2>What if a quota must be spent?</h2>
<p>Net visits saved in a batch, including adverse purchases. The oracle sees the future. Random is an expectation. All rows use fixed scores learned before the test or analytical comparators.</p>
<div id="table"></div><small>Quotas round up to a whole game. Ranking the entire cohort requires information across games and has no live dispatch timing here. The unconstrained rule can decline to spend.</small>
<script>
const data=DATA,budgets=BUDGETS,el=id=>document.getElementById(id),num=x=>Math.round(x).toLocaleString('en-US')
const line=(a,b,c,d,extra='')=>'<line x1="'+a+'" y1="'+b+'" x2="'+c+'" y2="'+d+'" stroke="#c8d3d4" '+extra+'/>'
const text=(x,y,v)=>'<text x="'+x+'" y="'+y+'">'+v+'</text>'
const point=(x,y,r,c,h,z='none')=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+c+'" stroke="'+z+'" stroke-width="2"><title>'+h+'</title></circle>'
function update(){
let arm=el('pop').value, rows=data[arm].slice().sort((a,b)=>b.gain-a.gain), n=rows.length, sum=f=>rows.reduce((s,r)=>s+f(r),0),
total=sum(r=>Math.max(0,r.gain)),p=sum(r=>r.gain>0),s=0,k=Math.ceil(n/10),x=i=>75+740*i/n
let a=line(75,230,815,20)+'<path d="M75 230 L'+x(p)+' 20 H815" stroke="#be6938" stroke-dasharray="6 4" fill="none"/>',path='M75 230'
for(let i=0;i<=4;i++)a+=line(75,230-52.5*i,815,230-52.5*i)+text(22,235-52.5*i,i*25+'%')+text(68+i*185,252,i*25+'%')
rows.forEach((r,j)=>{s+=Math.max(r.gain,0);let i=j+1,y=230-210*s/total;path+=' L'+x(i)+' '+y;a+=point(x(i),y,3,'#087b70',i+' games · '+num(s)+' visits')
if(i==k)el('summary').innerHTML='<strong>'+k+' of '+n+' games account for '+(100*s/total).toFixed(1)+'% of available savings.</strong> '+p+' games benefited. A perfect gate could save '+num(total)+' of '+num(sum(r=>r.skip))+' visits.'})
el('curve').innerHTML=a+'<path d="'+path+'" fill="none" stroke="#087b70" stroke-width="2"/>'+text(310,277,'Fraction of all games, best first')
let price=+el('price').value/100,g=r=>r.gross-price*r.acquisition, ylimit=Math.ceil(Math.max(...rows.map(r=>Math.abs(g(r))))/2000)*2000, limit=Math.ceil(rows.reduce((z,r)=>Math.max(z,r.skip),0)/5000)*5000
let b=text(80,23,'Gain in visits')+text(340,291,'Baseline visits')
for(let i=0;i<=4;i++)b+=line(75,40+50*i,815,40+50*i)+text(9,45+50*i,num(ylimit*(2-i)/2))+text(67+185*i,263,num(limit*i/4))
rows.forEach(r=>b+=point(75+740*r.skip/limit,140-100*g(r)/ylimit,5,g(r)>0?'#087b70':'#ce673a',r.game+' · cost '+num(r.skip)+' · gain '+num(g(r)),r.action?'#102e49':'none'))
el('scatter').innerHTML=b;el('pct').value=num(price*100)+'%'
el('what').textContent='Games benefiting '+sum(r=>g(r)>0)+' of '+n+'. Visits saved if always purchased '+num(sum(g))+'. Frozen rule '+num(sum(r=>g(r)*r.action))+'.'
let t='<table><tr><th>Visits saved</th>'
for(const pct of [1,5,10,25,50,100])t+='<th>'+pct+'%</th>'
for(const [key,name] of Object.entries({gain:'Gain prediction',effort:'Cost prediction',incidence:'Win probability',gross:'Gross fraction',fraction:'Net fraction',random:'Random',oracle:'Hindsight'})){
t+='</tr><tr><td>'+name+'</td>';for(const r of budgets.filter(r=>r.sample==arm&&r.score==key))t+='<td>'+num(r.net)+'</td>'}
el('table').innerHTML=t+'</tr></table>'}
el('pop').onchange=update;el('price').oninput=update;update()
</script></html>"""
(folder/'opportunity.html').write_text(s.replace('DATA',json.dumps(data)).replace('BUDGETS',json.dumps(budgets)),encoding='utf-8')
