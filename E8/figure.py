"""Generate the offline E8 evidence explorer."""
from pathlib import Path
import csv,json
p=Path('analysis')
def read(table):return list(csv.DictReader((p/(table+'.csv')).open()))
def choose(row,fields):return {k:float(row[k]) for k in fields.split()}
rows={};colors=['#334355','#ba4223','#c78104','#7573a6','#188b78','#606086','#a05295','#1f699d','#208383','#154949']
names={0:'Original',1:'Hard exchange',2:'Allow 10',3:'Victim floor',4:'Continuous',5:'Three quiets',6:'Reserve',7:'Recover at 8',8:'Recover at 64',15:'History 1',64:'History 25'}
for r in read('loss'):
    m=int(r['method'])
    if r['base']=='0' and m in names and r['sample'].startswith(('test','replica','balanced')):
        cell=rows.setdefault(r['sample'],{})
        cell[0]=dict(visits=int(r['baseN']),pct=0,cvar=0,severe=0,lossMass=0)
        cell[m]=choose(r,'visits pct cvar severe lossMass wins maxRatio maxLoss')
for r in read('work'):
    m=int(r['method'])
    if r['sample'] in rows and m in rows[r['sample']]:
        rows[r['sample']][m].update(choose(r,'roots firstPct ev gen again alarms'))
points={}
for x in read('cases'):
    points.setdefault(x['arm'],[]).append([x['game']]+[int(x['m'+str(k)]) for k in [0,1,2,5,7,15,64]])
times=[dict(label=r['sample'],**choose(r,'A B saving gameLo gameHi batchLo batchHi')) for r in read('times') if r['kind']=='AB']
html="""<!doctype html><html lang="en"><meta charset="utf-8"><title>Janus | The cost of being wrong</title>
<meta name="viewport" content="width=device-width,initial-scale=1"><style>
body{margin:0 auto;max-width:1040px;padding:4%;background:#f7f6f0;color:#182f39;font:17px/1.5 system-ui}
h1,h2{font-family:Georgia;line-height:1.1}h1{font-size:clamp(36px,6vw,64px);margin:20px 0}h2{margin-top:46px;font-size:29px}
header{font-weight:650;letter-spacing:2px;color:#177260}select{font:inherit;padding:6px;color:inherit}p{max-width:80ch}
div{overflow-x:auto}svg{width:100%;min-width:660px;background:#fff;border-radius:10px}text{font:14px system-ui;fill:#18313f}
small{display:block;margin-top:10px}table{width:100%;border-collapse:collapse}th,td{font-variant-numeric:tabular-nums;border-bottom:1px solid #d7dfdf;padding:.32em .55em;text-align:right;white-space:nowrap}
td:first-child,th:first-child{text-align:left}strong,a{color:#136653}img{width:100%;background:white}
</style><header>PROJECT JANUS &nbsp; / &nbsp; 3C &nbsp; / &nbsp; E8</header>
<h1>The cost of being wrong</h1>
<p>An exchange can look unprofitable and still end the search. Janus tried letting a quiet move jump ahead of a disputed capture only when it had evidence from earlier cutoffs. Compare that choice with delaying the capture behind every quiet move.</p>
<label>Population <select id="arm"><option value="test">November 2013 · natural</option><option value="replica">November 2014 · replication</option><option value="balanced">December 2013 · balanced</option></select></label>
<h2>How concentrated were the losses?</h2>
<p id="loss"></p><div><svg viewBox="0 0 910 320" id="curve"></svg></div>
<small>Games sorted independently for each strategy from greatest to least excess work. Loss is the positive part of visits above the original policy. Only the most costly quarter of games is shown. Hover over a curve for its strategy.</small>
<h2>Which strategy has the best trade-off?</h2>
<label>Experiment <select id="mode"><option value="4">Depth 4</option><option value="5">Depth 5</option><option value="6">Depth 6 · 12 games</option><option value="pvs">Principal variation search</option><option value="alt">Changed evaluation</option><option value="ray">Equivalent slow evaluation</option></select></label>
<p id="caption"></p><div><svg id="plot" viewBox="0 0 910 310"></svg></div>
<div id="details"></div><small>First cut measures the fraction of move cutoffs on the first move. A severe loss requires twice the original work and at least 5,000 excess visits. The tail mean averages positive excess over the worst 5% of all games, including zeros. Small samples cannot resolve rare rates.</small>
<h2>Complete search time</h2>
<div id="wall"></div><small>Both layouts. One pass through 768 games, in ms. Savings compare B with A. Intervals resample games and batches separately. See the report for qualification. Main compares History 25 against History 1. Bridge compares History 1 against the original.</small>
<h2>The move that looked like a lost queen</h2>
<p>The training example is a causal diagnostic. Its outcome never enters confirmation. <a href="../forensic/Failure.svg">Open full illustration</a></p>
<img src="../forensic/Failure.svg" alt="A mating queen move searched 44th costs tens of thousands of extra visits.">
<script>
const rows=ROWS,points=POINTS,times=TIMES,names=NAMES
const el=x=>document.getElementById(x),fmt=x=>Math.round(x).toLocaleString('en-US'),pc=x=>x.toFixed(2)+'%'
const colors={0:'#5b6468',1:'#b83d29',2:'#ba8106',5:'#6754aa',7:'#147698',15:'#176455',64:'#109f81'}
const line=(a,b,c,d)=>'<line stroke="#d3dede" x1="'+a+'" y1="'+b+'" x2="'+c+'" y2="'+d+'"/>'
const label=(x,y,v)=>'<text x="'+x+'" y="'+y+'">'+v+'</text>'
function table(id,head,body){el(id).innerHTML='<table><tr>'+head.map(k=>'<th>'+k+'</th>').join('')+'</tr>'+body.map(t=>'<tr>'+t.map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')+'</table>'}
function draw(){
let arm=el('arm').value,root=arm+'4',a=points[root],n=a.length,key=el('mode')
key.disabled=arm=='balanced';if(key.disabled)key.value='4'
let b=rows[arm+key.value],r=rows[root]
el('loss').innerHTML='On <strong>'+n+' games</strong>, the hard exchange rule added '+fmt(r[1].lossMass)+' visits on games it made worse. History 25 added '+fmt(r[64].lossMass)+'. The totals below include both gains and losses.'
let svg='',max=Math.max(...[1,2,5,7,15,64].map(k=>r[k].lossMass))
for(let j=0;j<=5;j++)svg+=line(94,255-j*43,874,255-j*43)+label(9,260-j*43,fmt(j*max/5))+label(85+j*156,280,j*5+'%')
;[1,2,5,7,15,64].forEach((k,j)=>{
let loss=a.map(g=>Math.max(0,g[j+2]-g[1])).sort((x,y)=>y-x),s=0,h='M94 255'
loss.slice(0,n/4).forEach((v,i)=>{s+=v;h+=' L'+(94+3120*(i+1)/n)+' '+(255-215*s/max)})
svg+='<path stroke="'+colors[k]+'" stroke-width="3" fill="none" d="'+h+'"><title>'+names[k]+'</title></path><circle fill="'+colors[k]+'" r="5" cx="'+(12+150*j)+'" cy="16"/>'+label(21+150*j,21,names[k])})
el('curve').innerHTML=svg+label(332,306,'Fraction of games, worst first')
let t=Object.entries(b),xs=t.map(z=>z[1].pct),l=Math.min(...xs)-1,h=Math.max(...xs)+1,top=Math.max(1,...t.map(z=>z[1].cvar))
el('caption').textContent=fmt(b[0].roots)+' games. Farther right means fewer visits. Lower means less tail loss. Point numbers refer to the table.'
svg=label(15,20,'Worst 5% mean excess visits')
for(let j=0;j<=4;j++)svg+=line(80,248-j*50,876,248-j*50)+label(6,252-j*50,fmt(top*j/4))+label(60+199*j,268,pc(l+(h-l)*j/4))
t.forEach(([k,z])=>{let x=80+796*(z.pct-l)/(h-l),y=248-200*z.cvar/top;svg+='<circle cx="'+x+'" cy="'+y+'" r="7" fill="'+(colors[k]||'#888')+'" stroke="white"><title>'+names[k]+' · '+pc(z.pct)+'</title></circle>'+label(x+6,y-(k%2?10:-16),k)})
el('plot').innerHTML=svg+label(334,300,'Visit savings against original')
table('details',['Method','Visits','Savings','Tail mean','Severe','First cut','Re-searches'],t.sort((x,y)=>x[1].visits-y[1].visits).map(([k,z])=>[k+' · '+names[k],fmt(z.visits),pc(z.pct),fmt(z.cvar),z.severe,pc(z.firstPct),fmt(z.again)]))
table('wall',['Arm and layout','A ms','B ms','Saved','Game interval','Batch interval'],times.map(t=>[t.label,t.A.toFixed(2),t.B.toFixed(2),pc(t.saving),pc(t.gameLo)+' to '+pc(t.gameHi),pc(t.batchLo)+' to '+pc(t.batchHi)]))}
el('arm').onchange=draw;el('mode').onchange=draw;draw()
</script></html>"""
for key,value in [('ROWS',rows),('POINTS',points),('TIMES',times),('NAMES',names)]:html=html.replace(key,json.dumps(value,separators=(',',':')))
(p/'explore.html').write_text(html,encoding='utf-8')
