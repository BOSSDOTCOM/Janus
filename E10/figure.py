from trial import *
data={}
for a in ['test','replica']:
 w={str(i):{r['id']:int(r['n']) for r in rows('analysis/work.csv') if r['sample']==a+str(i)} for i in range(4,8)}
 t=[r for r in rows('analysis/timing.csv') if r['name'].startswith(a+'engine')]
 g=defaultdict(list)
 for r in rows('analysis/grid.csv'):
    if r['sample']==a+'cap':g[r['id']].append(float(r['ms']))
 data[a]=[w,t,{m:sum(s)/len(s) for m,s in g.items()}]
Path('analysis/memory.html').write_bytes(('''<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1">
<title>Janus • The price of remembering</title>
<style>
*{box-sizing:border-box}body{max-width:1060px;margin:auto;padding:5vw 4vw;background:#f4f1e8;color:#122d33;font:17px/1.48 system-ui}h1,h2{font-family:Georgia,serif;line-height:1.09;letter-spacing:-.035em}h1{font-size:clamp(40px,6.8vw,78px);margin:.4em 0}h2{font-size:32px;margin:0 0 .6em}section{background:#fffcf6;padding:clamp(16px,4vw,42px);margin:24px 0;border:1px solid #dad7cc;border-radius:16px}small,.meta{font-size:13px;color:#415965}.meta{text-transform:uppercase;letter-spacing:2px;font-weight:bold}button,select{font:inherit;padding:.45em .8em;border-radius:7px;background:white;color:#143640;border:1px solid #9aacae;margin:3px}button[aria-pressed=true]{background:#103840;color:white}.bar{background:#e3e7e5;border-radius:5px;height:26px;margin:6px 0 16px;overflow:hidden}.bar i{display:block;height:100%;background:#147a6f}.bar .ochre{background:#b55127}.line{display:flex;justify-content:space-between;gap:12px;font-variant-numeric:tabular-nums}.tape{display:grid;grid-template-columns:repeat(8,1fr);gap:3px;margin:1em 0}.tape b{font-size:clamp(9px,2vw,15px);background:#143f4a;padding:18px 0;text-align:center;border-radius:5px;color:white}.tape b:nth-child(6){background:#af5028}.tape b:nth-child(n+7){background:#147a6f}.pull{font:italic 25px/1.3 Georgia;color:#88411e}img{width:100%}a{color:#006557}table{border-collapse:collapse;width:100%;text-align:right;font-size:15px}td,th{padding:.55em .1em;border-bottom:1px solid #dedbd4}td:first-child,th:first-child{text-align:left}
</style><main><div class=meta>Janus &nbsp; / &nbsp; Experiment 10 &nbsp; / &nbsp; Memory</div>
<h1>A board in sixteen bytes?</h1>
<p>Keep the starting board once. For each later conclusion, remember how the search got there. Most lookups never need to replay a single move.</p>
<section><h2>What one record buys</h2>
<div class=line>Earlier record <b>184 bytes</b></div><div class=bar><i class=ochre></i></div>
<div class=line>Relative record <b>16 bytes</b></div><div class=bar><i style="width:8.696%"></i></div>
<div class=tape><b>Move 1</b><b>2</b><b>3</b><b>4</b><b>5</b><b id=slot>Tag</b><b>Min</b><b>Max</b></div>
<label>Distance from root <input id=ply type=range min=1 max=6 value=4> <strong id=distance></strong></label><p id=explain></p>
<small>Each box is two bytes. This layout assumes at most seven full plies. Total retained evidence including worker changes falls by 91.18%.</small></section>
<label>Game population <select id=arm><option value=test>April 2017</option><option value=replica>July 2020</option></select></label>
<section><h2>Recognizing a different route matters</h2>
<div id=buttons>Full plies <button>4</button><button>5</button><button>6</button><button>7</button></div><p id=sample></p><div id=bars></div>
<p class=pull id=caption></p><small>Share of visits saved by the full two-bound table. Values over 100% are possible because a changed lookup changes later search. The deeper samples are small.</small></section>
<section><h2>Do fewer bytes save time?</h2><p>Five plies, 128 games. Complete search time in milliseconds. Positive savings favor the compact record. Intervals resample paired games.</p>
<table><thead><tr><th>Layout</th><th>184 B</th><th>16 B</th><th>Savings</th><th>95% interval</th></tr></thead><tbody id=clock></tbody></table>
<p>Every matched test met the 2% slowdown limit. The data leave uncertainty about a small speed gain. The generated alternative had no replicated lead.</p>
<h2>How much space helps?</h2><div id=grid></div><small>Exploratory 16-game prefix. Average time across layouts for the generated dual format. More space can avoid work and also increase initialization costs. These short runs are noisy.</small></section>
<section><h2>When remembering costs more</h2><p>In this selected example, using a correct answer deprived later moves of a helpful ordering clue. Eight of 439 selected hits raised total work.</p><a href="../inherit/Proof.svg"><img alt="One immediate visit saved, 323 extra visits later" src="../inherit/Proof.svg"></a></section>
<a href="../Results.md">Technical report</a> · <a href="timing.csv">Raw summary</a> · <a href="../Reproduce.md">Reproduction</a></main>
<script>const records='''+json.dumps(data)+''';
const el=s=>document.getElementById(s), buttons=[...document.querySelectorAll("button")];let d=5;
const bar=(name,value,fraction,accent)=>'<div class=line>'+name+'<b>'+value+'</b></div><div class=bar><i class="'+(accent?'ochre':'')+'" style="width:'+Math.min(100,fraction)+'%"></i></div>';
function show(){
 const p=+el("ply").value;el("distance").textContent=p;el("slot").textContent=p==6?"Move 6":"Tag";
 document.querySelectorAll(".tape b").forEach((b,i)=>b.style.opacity=i<5&&i>=p?.24:1);
 el("explain").textContent=p==6?"Six moves leave exactly one full ply. The last box now holds a move with a marker.":"The spare sixth lane holds the search context and a quick rejection tag. A tag match alone never proves identity.";
 const [all,t,g]=records[el("arm").value],z=all[d],base=z[0]-z[1],rate=m=>100*(z[0]-z[m])/base;
 buttons.forEach(b=>b.setAttribute("aria-pressed",+b.textContent===d));el("sample").textContent=({4:128,5:128,6:32,7:6})[d]+" games • "+base.toLocaleString("en")+" visits avoided by the full table";
 el("bars").innerHTML=[[3,"Same path only"],[2,"Latest compatible result"],[1,"Both compatible limits"]].map(([m,n])=>bar(n,rate(m).toFixed(2)+"%",rate(m),m==3)).join("");
 el("caption").textContent="Recognizing other paths saved "+(z[3]-z[2]).toLocaleString("en")+" extra visits with the same latest-result rule.";
 const f=x=>(+x).toFixed(2);el("clock").innerHTML=t.map(r=>"<tr><td>"+r.name.slice(-1)+"</td><td>"+f(r.msA)+"</td><td>"+f(r.msB)+"</td><td>"+f(r.sweep)+"%</td><td>"+f(r.lo)+" to "+f(r.hi)+"%</td></tr>").join("");
 let sizes=[4,16,32,64,128,184,256,512,1024];let price=s=>g[s===16?"6":"6:"+s*64];let max=Math.max(...sizes.map(price));el("grid").innerHTML=sizes.map(s=>bar(s+" KiB",f(price(s))+" ms",100*price(s)/max,false)).join("");
}
buttons.forEach(b=>b.onclick=()=>{d=+b.textContent;show()});el("arm").onchange=el("ply").oninput=show;show();</script></html>''').encode())
