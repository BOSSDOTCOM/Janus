"use strict";
const D=JSON.parse(document.getElementById("archive").textContent);
const $=s=>document.querySelector(s),all=s=>Array.from(document.querySelectorAll(s));
const esc=s=>String(s).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
const keys=Object.keys,values=Object.values,entries=Object.entries;
const fmt=(v,n=0)=>v==null?"—":v.toLocaleString("en-US",{minimumFractionDigits:n,maximumFractionDigits:n});
const sign=(v,n=0)=>(v>0?"+":"")+fmt(v,n);
const avg=a=>a.reduce((s,t)=>s+t,0)/a.length;
const pct=(x,n=1)=>x==null?"—":fmt(100*x,n)+"%";
const delta=x=>x==null?"—":sign(100*x,1)+"%";
const grade=x=>x>0?"pos":x<0?"neg":"";
const cp=v=>Math.abs(v)>=29000?`${v<0?"−":""}mate · ${30000-Math.abs(v)} ply`:sign(v)+" cp";
const ms=v=>fmt(v/1e6,v>=1e7?2:3)+" ms";
const story=(kind,title,blurb,label="Explanatory")=>`<div class="top"><div><div class="eyebrow">${kind}</div><h1>${title}</h1><p>${blurb}</p></div><span class="tag">${D.dev?"Development only":label}</span></div>`;
const panel=(title,inner,style="")=>`<section class="card ${style}">${title?`<h2>${title}</h2>`:""}${inner}</section>`;
const note=t=>`<p class="note half">${t}</p>`;
const box=t=>`<div class="call">${t}</div>`;
const stat=(name,value,hint="",color="")=>`<div class="stat"><div class="label">${name}</div><b class="${color}">${value}</b>${hint?`<small>${hint}</small>`:""}</div>`;
const wrap=(kind,...nodes)=>`<div class="${kind}">${nodes.join("")}</div>`;
const stats=(...x)=>wrap("lineup",...x);
const table=(header,rows)=>`<div class="scroll"><table><thead><tr>${header.map(n=>`<th scope="col">${n}</th>`).join("")}</tr></thead><tbody>${rows.map(r=>`<tr class="${r.active?"chosen":""}">${r.map(v=>`<td>${v}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
const help=(label,text)=>`<details class="gap"><summary>${label}</summary>${text}</details>`;
const act=(id,text)=>`<button data-act="${id}">${text}</button>`;
const select=(k,label,opts,s="")=>`<label class="${s}">${label}<select data-select="${k}" id="sel-${k}">${opts.map(([i,v])=>`<option value="${esc(i)}" ${String(S[k])===String(i)?"selected":""}>${esc(v)}</option>`).join("")}</select></label>`;
const names={Neural:"Neural",Additive:"Additive",H:"H",MatchedLinear:"Linear",none:"None"};
const populations={choice:"Development",test:"Later games",rep:"Earlier games",panel:"Switch cases",exposed:"E19 examples"};
const budgets={3:"Depth 3",4:"Depth 4",5:"Depth 5",T:"20 ms",N:"30k visits"};
const roles=["H","Additive","Neural","MatchedLinear"];
const seg=(k,label,list)=>`<div><div class="label">${label}</div><div class="segs" role="group" aria-label="${esc(label)}">${list.map(a=>{let [val,t]=Array.isArray(a)?a:[a,names[a]||a];return `<button data-var="${k}" data-val="${esc(val)}" aria-pressed="${String(S[k])===String(val)}">${esc(t)}</button>`}).join("")}</div></div>`;
const bars=(pairs,format,main="Neural",max=null)=>{max=max||Math.max(...pairs.map(q=>q[1]))||1;
return pairs.map(([k,v])=>`<div class="barline"><span>${k}</span><span class="track"><i class="${k===main?"":"alt"}" style="width:${100*Math.max(0,v)/max}%"></i></span><span class="v">${format(v)}</span></div>`).join("")};
const pages=["First move","Judgment","CPU cost","Matches","Training",...(D.ending.length?["Endgames"]:[])];
const startFen="rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
const S={page:0,pop:keys(D.groups)[0],root:"0",depth:"4",advice:"Neural",judge:"H",effort:"paid",angle:"base",order:"source",branch:"PV",era:keys(D.groups)[0],budget:"T",free:"Neural",proof:"12000",currency:"protected",opp:"H",fit:D.fit,ex:"0",spot:"0",platform:"native",costTest:"4",stratum:"leaf",end:"0",context:"0",channel:"0",ply:0,flip:false};
function array(fen){
 const a=fen.split(" ")[0].replace(/\//g,"").replace(/[1-8]/g,x=>".".repeat(+x)).split("");
 if(a.length!==64)throw Error("invalid starting position");return a;
}
const num=s=>s.charCodeAt(0)-97+8*(8-Number(s[1]));
const sqname=i=>"abcdefgh"[i%8]+(8-Math.floor(i/8));
function move(a,m){
 const i=num(m),j=num(m.slice(2)),u=a[i],v=u.toLowerCase(),w=u!==v;
 if(u===".")throw Error("empty square "+m);
 if(v==="p"&&a[j]==="."&&i%8!==j%8)a[i-i%8+j%8]=".";
 if(v==="k"&&Math.abs(i-j)===2){
   const r=i+(j>i?3:-4);a[(i+j)/2]=a[r];a[r]=".";
 }
 a[j]=m.length===5?(w?m[4].toUpperCase():m[4]):u;
 a[i]=".";
}
function checkLine(fen,pv,end){
 const a=array(fen);
 for(let m of pv)move(a,m);
 if(a.join("")!==array(end).join(""))throw Error("board mismatch after "+pv.join(" "));
}
let replay=null;
function board(fen,pv,title,offset=0,marks=null){
 replay={fen,pv,title,offset,marks};
 return `<section class="card board-card">
 <div class="spread"><h3>${title}</h3><button class="note" data-act="flip" aria-label="Rotate board">Rotate ↻</button></div>
 <div class="board" role="img" id="board"></div>
 <div class="actions" aria-label="Replay controls"><button id="reset" data-act="reset" aria-label="Start of line">|‹</button><button id="back" data-act="back" aria-label="Previous move">‹</button>
 <input type="range" id="ply" min="0" max="${pv.length}" value="0" aria-label="Half-move index">
 <button id="next" data-act="next" aria-label="Next move">›</button><button id="last" data-act="last" aria-label="Last move">›|</button></div>
 <div class="spread half"><b class="note" id="status" aria-live="polite"></b><span class="note" id="counter"></span></div>
 <div class="trail half" id="trail"></div><div class="code half" id="move-note"></div></section>`;
}
function draw(){
 if(!replay)return;
 const {fen,pv,offset,marks}=replay;
 const a=array(fen);
 S.ply=Math.min(Math.max(0,S.ply),pv.length);
 let src=-1,dst=-1;
 for(let t=0;t<S.ply;t++){
   let m=pv[t];src=num(m);dst=num(m.slice(2));move(a,m);
 }
 const fromEnd=S.ply===pv.length;
 const white=(fen.split(" ")[1]==="w")!==(S.ply%2===1);
 let html="";
 for(let k=0;k<64;k++){
   const i=S.flip?63-k:k;
   const p=a[i],q=sqname(i);
   html+=`<div class="sq ${i===src?"from":i===dst?"to":""}">${k%8===0?"<b>"+q[1]+"</b>":""}${k>=56?"<i>"+q[0]+"</i>":""}${p==="."?"":`<svg viewBox="0 0 64 64" aria-hidden="true" class="${p===p.toLowerCase()?"black":""}"><use href="#${p.toUpperCase()}"/></svg>`}</div>`
 }
 $("#board").innerHTML=html;
 $("#board").setAttribute("aria-label",(white?"White":"Black")+" to move. "+a.map((p,i)=>p==="."?"":p+sqname(i)).filter(Boolean).join(" "));
 $("#status").textContent=(S.ply?pv[S.ply-1]+" · ":"")+(white?"White":"Black")+" to move";
 $("#counter").textContent=`Ply ${S.ply} / ${pv.length}`;
 $("#reset").disabled=$("#back").disabled=!S.ply;
 $("#last").disabled=$("#next").disabled=fromEnd;
 $("#ply").value=S.ply;
 const moves=pv.map((m,i)=>`<button data-ply="${i+1}" aria-pressed="${i+1===S.ply}" title="Ply ${i+1}">${m}</button>`).join("");
 const trail=$("#trail");trail.innerHTML=moves;
 const on=trail.querySelector("[aria-pressed=true]");
 if(on)trail.scrollTop=on.offsetTop-trail.offsetTop-32;
 $("#move-note").textContent=marks?(S.ply?marks[S.ply-1]:"Start position"):"";
}
function price(x,who,hint,mode){
 const final=x.arms[who+"-"+hint],extra=x.hints[hint];
 if(mode==="n")return final.n;
 return avg(final.cost)+(mode==="paid"&&extra?avg(extra.cost):0);
}
function change(x,mode=S.effort,f=S.judge){
 return 1-price(x,f,"Neural",mode)/price(x,f,"H",mode);
}
const priceString=(v,m=S.effort)=>m==="n"?fmt(v):ms(v);
function source(t){$("#source").textContent=t}
function relevant(){
 let r=D.cases.map((x,i)=>[i,x]).filter(([i,x])=>x.a===S.pop&&x.cells[S.depth]);
 const sign=S.order==="help"?-1:1;
 if(S.order!=="source")r.sort((a,b)=>sign*(change(a[1].cells[S.depth])-change(b[1].cells[S.depth]))||a[0]-b[0]);
 return r;
}
function chooseRoot(r){
 if(!r.some(x=>String(x[0])===S.root))S.root=String(r[0][0]);
 return D.cases[+S.root];
}
function archiveNote(x){return help("Source history and scope",`<p class="note">${populations[x.a]} · sample ${x.i} · source index ${x.sourceIndex} · ${x.month||x.group} · fit ${D.fit}. Zero-based indices. Full legal starts preserved. A position entered by an engine move is still a hypothetical line.</p><p class="code">${x.path.join(" ")}</p><p class="code">${x.fen}</p><p class="code">Game key ${x.source}</p><p class="note">Read measure/advice-${x.a}-0, free-${x.a} and opinions-${x.a}. All timings are observations on this machine. Losses and visits cannot be translated into Elo.</p>`)}

function filters(search){
 let available=[...new Set(D.cases.map(x=>x.a))];
 const era=select("pop","Positions",available.map(k=>[k,populations[k]]));
 let access=D.cases.filter(x=>x.a===S.pop);
 const depths=["3","4","5"].filter(d=>access.some(x=>x.cells[d]));
 if(!depths.includes(S.depth))S.depth="4";
 if(!search){S.depth=S.budget==="5"?"5":"4";S.order="source"}
 const test=search?select("depth","Final depth",depths.map(d=>[d,d+" plies"])):select("budget","UCI budget",entries(budgets).filter(([d])=>d!=="5"||depths.includes("5")));
 const r=relevant();let cur=chooseRoot(r);
 let opts=r.map(([j,x])=>[j,"#"+x.i+" · "+(x.fen.split(" ")[1]==="w"?"White":"Black")+(x.group?" · "+x.group:"")+(search?" · "+delta(change(x.cells[S.depth])):" · "+x.free.Neural[S.budget].move)]);
 let section=select("root",search?"Position · Neural vs H advice":"Position · Neural's move",opts,"stretch");
 const order=search?select("order","Show first",[["source","Source order"],["help","Largest savings"],["hurt","Largest overruns"]]):"";
 return [wrap("flex belt toolbar",era,test,order,section,act("prevcase","Previous"),act("nextcase","Next")),cur];
}
function search(){
 const [filter,r]=filters(true),v=r.cells[S.depth],a=v.arms[S.judge+"-"+S.advice],h=v.hints[S.advice];
 const rows=["none","H","Neural"].map(k=>{
 const inner=v.arms[S.judge+"-"+k];
 let row=[`<button data-var="advice" data-val="${k}" aria-pressed="${k===S.advice}">${names[k]}</button>`,inner.first,ms(avg(inner.cost)),k==="none"?"—":ms(avg(v.hints[k].cost)),ms(price(v,S.judge,k,"paid")),fmt(inner.n)];
 row.active=k===S.advice;return row});
 const xx=change(v),rep=a.cost.length;
 let base=price(v,S.judge,"H",S.effort),alt=price(v,S.judge,"Neural",S.effort);
 const blurb=`The advisor searches one ply less. A clean search receives only the first move. Hold the final evaluator fixed to isolate the effect of trying a different move first.`;
 const first=wrap("stack",board(r.fen,a.pv,"Chosen line · "+names[S.judge]),
 panel("Why the first move matters",`<p>${a.firstScore===a.score?`<strong>${a.first}</strong> is optimal at this horizon.${a.pv[0]!==a.first?" The returned move ties it.":""}`:`Trying <strong>${a.first}</strong> first produced ${cp(a.firstScore)} when forced. The final best move is <strong>${a.pv[0]}</strong>.`}</p>${note(`${v.all?"All legal root moves checked":"Among checked root moves"}, optimal at ${cp(a.score)} for ${S.judge} · ${a.ties.join(", ")}. The final value is identical for all three advice settings.`)}${archiveNote(r)}`));
 const right=wrap("stack",
 panel("",wrap("spread",seg("advice","Suggest first",["none","H","Neural"]),seg("judge","Evaluate every leaf",["H","Neural"]))+
 stats(stat("Tried first",a.first,h?fmt(h.n)+" earlier visits":"Local order"),stat("Chosen",a.pv[0],cp(a.score)),stat("Final visits",fmt(a.n),fmt(a.evals)+" evaluations"))+
 table(["Advisor","First","Final","Advice","Total","Visits"],rows)+
 note(`Each row starts from scratch. Both the suggestion and the final search pay for the same chess rules. ${rep>1?"Mean of opposite-order repeats.":"One timed pass per cell."} The board shows the chosen line. It can differ from the first suggestion.`)+
 help("Inspect the counters and raw times",table(["Cutoffs","Tactical","Retries","Cache hits","Stand pat"],[[a.cut,a.tactical,a.retries,a.hits,a.stand].map(x=>fmt(x))])+note("Final nanoseconds · "+a.cost.map(x=>fmt(x)).join(" / ")+(h?"   ·   Advice nanoseconds · "+h.cost.map(x=>fmt(x)).join(" / "):""))+note("Cutoffs here count full-search beta cutoffs. Tactical counts visits inside quiescence. Counter passes are separate from the timers."))),
 panel("What did the hint buy?",`<div class="half">${seg("effort","Measure",[['paid','Total time'],['ns','Final time'],['n','Final visits']])}</div>`+
 bars([["H",base],["Neural",alt]],u=>priceString(u))+
 box(`Using Neural’s first move ${xx===0?"cost the same as":xx>0?"saved <strong>"+pct(xx)+"</strong> relative to":"cost <strong>"+pct(-xx)+"</strong> more than"} H’s${S.effort==="paid"?", including both players’ advice costs":""}. ${v.hints.H.move===v.hints.Neural.move?"Both suggested the same move. Final time differences here measure variation.":""}`)+note("Sorting uses this comparison for the selected judge and measure. Extremes illustrate mechanisms and timer noise. They do not estimate a population effect.")));
 source("E20 / measure / advice-"+r.a+"-0 · "+r.i+" · D"+S.depth);
 let summary="";
 const group=D.groups[S.pop];
 if(group){
    const g=group.advice[S.depth]?.[S.judge];
    if(g&&g.savings[S.effort]){
      const price=g.savings[S.effort],hints=g.hints;
      const labels={n:"final visits",ns:"final time",paid:"combined time"};
      summary=panel("Across "+populations[S.pop].toLowerCase(),
        stats(stat("Positions",fmt(hints.H.arms),"one selected fit"),stat("H first correct",pct(hints.H.correct),"for "+S.judge),stat("Neural first correct",pct(hints.Neural.correct),"for "+S.judge),stat("Savings",delta(price.mean),labels[S.effort],grade(price.mean)))+
        note("Ratio of sums, Neural advice relative to H. Positive saves work. "+(price.interval?"Approximate root-level 95% interval "+price.interval.map(x=>delta(x)).join(" to ")+". ":"")+"Repeated readings are averaged within position. Final values must agree for a fixed judge. See advice.json for additional fits at depth 4."));
    }
 }
 return story("01   /   Controlled search","Who should suggest the first move?",blurb)+wrap("stack",filter,wrap("cols",first,right),summary);
}
function judgment(){
 const [filter,r]=filters(false);
 let efforts=keys(r.teacher);
 if(!efforts.includes(S.proof))S.proof=efforts[0];
 const t=r.teacher[S.proof],rank=t.rank,q=r.free[S.free][S.budget];
 const valid=values(rank).every(Boolean);
 const best=valid?Math.max(...values(rank).map(a=>a.cp)):null;
 const deficit=m=>valid?Math.min(300,best-rank[m].cp):null;
 const rows=roles.map(k=>{
    const z=r.free[k][S.budget];
    let row=[`<button data-var="free" data-val="${k}" aria-pressed="${S.free===k}">${names[k]}</button>`,z.move,z.d,z.kind==="mate"?"M"+z.score:z.score==null?"—":sign(z.score),fmt(z.n),rank[z.move]?sign(rank[z.move].cp):"—",fmt(deficit(z.move))];
    row.active=S.free===k;return row;
 });
 const table0=table(["Player","Move","Depth","Own","Visits¹","Analyst²","Loss"],rows);
 const a=wrap("stack",board(r.fen,q.pv,"Unrestricted · "+names[S.free]),
 panel("Before any search",table(["Static","H","Additive","Neural","Linear"],[["Mover cp",...roles.map(k=>sign(r.static[k]))]])+
 note("Each player scores the identical position. Linear shares the network’s input facts. Additive gets extra engineered terms.")+archiveNote(r)));
 const b=wrap("stack",panel("What would each player do?",wrap("flex half",seg("proof","Analyst nodes",efforts.map(v=>[v,fmt(+v)])))+table0+
 note("¹ At 20 ms, visits through the last completed iteration only. Otherwise total visits. ² Stockfish opinion when forced to try the chosen move. Mate scores use a distance code. All scores are for the mover.")+
 box(`${valid?`${t.m} was the analyst’s unrestricted choice. The best forced score in the union was ${sign(best)}. The last column caps the deficit at 300 cp.`:"A forced score is unavailable. This comparison stays out of the loss metric."} ${q.repeats?.length?"Repeat choices for "+S.free+" · "+q.repeats.join(", "):""}`)+
 help("All nominated moves",table(["Move","Forced cp","Mate","Depth","Reported nodes"],entries(rank).map(([m,v])=>[m,v?sign(v.cp):"—",v?.mate??"—",v?.d??"—",fmt(v?.n)])))+
 (r.pair?note("Original quiet pair · "+r.pair.join(" or ")+". A third move is allowed."):'')),
 panel("Prediction on the same boards",wrap("flex half",seg("era","Ordinary population",keys(D.groups).map(x=>[x,populations[x]])),select("stratum","Producer or stage",[["root","Root position"],["leaf","Balanced leaf sample"],["H","H leaves"],["Neural","Neural leaves"],["Additive","Additive leaves"],["0","First tactical node"],["1","Later stand pat"],["2","Tactical limit"]]))+staticChart()));
 const control=D.groups[S.era].demand[S.budget];
 source("E20 / measure / free-"+r.a+" & opinions-"+r.a+" · "+r.i);
 const pop=control?panel("From predictions to choices",note(`${populations[S.era]} · ${budgets[S.budget]} · ${control.n} complete roots · ${control.fits} fits · analyst at 12,000 requested nodes`)+
 table(["Player","Capped loss","Severe","Best set","Avg depth","Analyst move"],entries(control.roles).map(([k,z])=>[names[k]||k,fmt(z.loss,2)+" cp",pct(z.severe),pct(z.best),fmt(z.d,2),pct(z.agree)]))+
 note("Severe means at least 100 cp behind the best forced move. The best set can include ties. Analyst agreement is with its unrestricted move. Linear is shown separately on the demonstration fit when it lacks the full fit panel. No diagnostic awards match points.")):"";
 return story("02   /   Independent opinion","A better score or a better move?","Compare the full iterative searches at the same budget. These players can choose any legal move. The analyst is a fallible witness.")+
 wrap("stack",filter,wrap("cols",a,b),pop);
}
function staticChart(){
 let t=D.groups[S.era].fixed[S.stratum];
 if(!t?.arms)return note("No complete common observations.");
 return note(fmt(t.n)+" observations across "+fmt(t.roots)+" roots · lower mean squared error is better")+
 bars(roles.map(k=>[names[k],t.arms[k].mse]),x=>fmt(x,5))+
 note("Scores transformed by a sigmoid with a 200 cp scale. Common leaf cells include all three producers. The analyst used 3,072 requested nodes at leaves and 12,000 at ordinary roots. These measure imitation. No game probabilities were calibrated here.");
}

function costCurve(t){
 const labels=keys(t).map(Number).sort((a,b)=>a-b);
 const maximum=Math.max(...labels.flatMap(x=>[2,3,4].map(p=>t[x][p])))/1e6;
 const scale=Math.ceil(maximum*10)/10||1;
 const xx=n=>49+53*n,yy=v=>209-v/1e6/scale*181;
 const colors={2:"#066f60",3:"#a14529",4:"#265d8a"};
 let inside="";
 for(let i=0;i<=4;i++){
    const y=209-181*i/4;
    inside+=`<path stroke="#cfdbd3" d="M49 ${y}H473"/><text x="41" y="${y+4}" text-anchor="end">${fmt(scale*i/4,2)}</text>`;
 }
 for(let k of labels)inside+=`<text text-anchor="middle" x="${xx(k)}" y="230">${100*k/8}%</text>`;
 for(let p of [3,2,4]){
    const pts=labels.map(k=>[xx(k),yy(t[k][p])]);
    inside+=`<polyline points="${pts.map(pt=>pt.join(",")).join(" ")}" stroke="${colors[p]}" fill="none" stroke-width="2.5" ${p===4?'stroke-dasharray="6 4"':''}/>`;
    pts.forEach(([x,y],i)=>{inside+=`<circle cx="${x}" cy="${y}" r="4" fill="${colors[p]}"><title>${ms(t[labels[i]][p])}</title></circle>`});
 }
 return `<div class="label gap">Milliseconds per replay</div><svg class="chart" viewBox="0 0 502 250" role="img" aria-label="Duration by fraction of real evaluation requests retained">${inside}</svg><div class="spread note">${[["Update on move",2],["Recompute",3],["Deferred",4]].map(([name,p])=>`<span><b class="dot" style="background:${colors[p]}"></b>${name}</span>`).join("")}</div>`+
 help("Values by sampling fraction",table(["Calls kept","Update","Rebuild","Deferred"],labels.map(i=>[pct(i/8),ms(t[i][2]),ms(t[i][3]),ms(t[i][4])])));
}
function hardware(){
 const f=D.groups[S.era],a=f.hardware[S.platform],ee=a.events;
 const settings=wrap("spread belt",seg("era","Ordinary population",keys(D.groups).map(x=>[x,populations[x]])),seg("platform","Build",[["native","Native"],["x64","Portable"]]),seg("costTest","Work requested",keys(a.whole).map(k=>[k,budgets[k]])));
 const t=a.whole[S.costTest],names0={H:"H",Hbuild:"H twin",FreshSum:"Rebuild",Lazy:"Deferred",Neural:"Neural",Additive:"Additive",Auto:"Auto head",MatchedLinear:"Linear",Repeat:"Repeat"};
 const live=panel("Complete searches",note("Mean elapsed from UCI go to bestmove. Same model weights for Neural, Rebuild and Deferred.")+
 bars(entries(t).sort((x,y)=>x[1]-y[1]).map(([k,x])=>[names0[k]||k,x]),x=>fmt(x,3)+" ms")+
 stats(stat("Update vs rebuild",delta(1-t.Neural/t.FreshSum),"time saved",grade(t.FreshSum-t.Neural)),stat("A/A drift",delta(1-t.Neural/t.Repeat),"same program"))+
 note("Only equal-score implementations preserve deterministic trees. Different judgements can change both work and cost per visit. The repeat estimates timing variation. H twin uses the diagnostic integration with the original mathematics. Auto head leaves vectorization to the compiler."));
 const curve=panel("When is an update worth it?",note("D4 Neural traversal held fixed. Thin only its actual evaluation requests, from none to all. Each retained score must agree.")+
 costCurve(a.thin)+stats(stat("No direct read",pct(ee.unread),"of played transitions"),stat("Calls per visit",fmt(ee.queriesPerVisit,3),"before thinning"))+
 note("Replay retains moves and frame changes. No alpha–beta loop runs inside this plot. Its costs cannot be subtracted from the live times to isolate the evaluator."));
 const kernels=["Read board","Extract features","Sum indices","Full refresh","Apply edit","Readout","Play move","Restore pointer","Copy state"];
 const pays=panel("What is inside the price?",stats(stat("One frame",fmt(a.bytes[1])+" B","per ply"),stat("Weights",fmt(a.bytes[0])+" B","aligned object"),stat("Update share",pct(ee.editFraction),"of update + readout"))+
 note("Share from paired differences in full-demand trace passes. The warm operations below are separate estimates. They do not add up to search time.")+
 table(["Operation","Mean ns","Median ns","90th %"],entries(a.kernels).map(([i,t])=>[kernels[+i],fmt(t.mean,2),fmt(t.median,2),fmt(t.p90,2)])));
 const replayed=panel("Which tree costs more?",note("Extra diagnostic, native build only. Force the recorded evaluator’s answer at each query. Change which evaluator also does the work. Read along a row for the same searched tree, down a column for the same arithmetic.")+
 table(["D4 tree","H work","Additive","Neural"],["H","Additive","Neural"].map(k=>[k,...["H","Additive","Neural"].map(y=>fmt(f.tape[k][y][0]/1000,3)+" ms")]))+
 box("Each cell includes a score lookup and a dependency on the auxiliary computation. All nodes, scores and moves match the recorded source. This operation was never used in a game.")+
 note("This last table measures the clean final iteration with no advice. The complete searches above include earlier iterations. Compare within each display."));
 source("E20 / results / cpu.json · tape.json");
 return story("03   /   Cost of computation","Update or start again?","The very same trained network can add and remove facts after a move, wait until a score is needed, or read the board from scratch.")+wrap("stack",settings,wrap("two",wrap("stack",live,replayed),wrap("stack",curve,pays)));
}
function interval(t){
 const left=Math.max(0,Math.min(.425,t.lower-.02)),right=Math.min(1,Math.max(.575,t.upper+.02));
 const axis=u=>26+(u-left)/(right-left)*398;
 const x=axis(t.mean);
 return `<svg viewBox="0 0 450 92" class="chart" role="img" aria-label="Score interval ${pct(t.lower,2)} to ${pct(t.upper,2)}"><path d="M26 45H424" stroke="#c3d5cd" stroke-width="2"/>
 <path d="M${axis(.5)} 8v54" stroke="#785646" stroke-width="2" stroke-dasharray="4 4"/>
 <path d="M${axis(t.lower)} 45H${axis(t.upper)}" stroke="#086f5f" stroke-width="7" stroke-linecap="round"/>
 <circle cx="${x}" cy="45" r="8" stroke="white" stroke-width="2" fill="#153c3e"/>
 <text x="${x}" y="20" font-weight="700" font-size="15" text-anchor="middle">${pct(t.mean,2)}</text>
 ${[left,.5,right].map(q=>`<text x="${axis(q)}" y="80" text-anchor="middle">${pct(q,1)}</text>`).join("")}</svg>`;
}
function matches(){
 const list=D.games[S.opp],members=list.members,user=members[S.fit],scores=values(members);
 const wdl=[0,1,2].map(i=>scores.reduce((s,t)=>s+t.wdl[i],0));
 const bins=[0,1,2,3,4].map(i=>scores.reduce((s,t)=>s+t.bins[i],0));
 const flags=scores.reduce((s,x)=>s+x.flags,0);
 const summary=list.stats,measure=summary[S.currency],mean=avg(scores.map(q=>q.score));
 const boxes=entries(members).map(([key,m])=>`<button data-var="fit" data-val="${key}" aria-pressed="${key===S.fit}"><span class="tiny">${key}</span>${pct(m.score,2)}</button>`).join("");
 const matrix=user.points.map(([k,w,b],i)=>`<button class="p${w+b} ${i===+S.spot?"focus":""}" data-spot="${i}" title="Opening ${k} · ${w/2} as White · ${b/2} as Black" aria-label="Opening ${k}, ${(w+b)/2} out of two"></button>`).join("");
 const overview=panel("Neural against "+(S.opp==="H"?"frozen H":"retrained Additive"),
 stats(stat("Score",pct(mean,2),fmt(wdl.reduce((a,b)=>a+b))+" games"),stat("Win · draw · loss",wdl.map(x=>fmt(x)).join(" · "),"Neural’s colors combined"))+
 (D.dev?box("Only the development selection games are visible in this rehearsal."):interval(measure)+
 stats(stat("Score limits",pct(measure.lower,2)+" – "+pct(measure.upper,2),pct(measure.level)+" fit interval"),stat("Relative Elo",sign(measure.elo,1),measure.bounds.map(v=>sign(v,1)).join(" to ")))+
 box(`The protected interval says <strong>${esc(summary.effect[0])}</strong> for Neural. At the 10 relative Elo practical threshold the result is <strong>${esc(summary.effect[1])}</strong>. A threshold missed in either comparison limits the recommendation.`))+
 note(`${flags} clock ${flags===1?'loss':'losses'} across both sides included. ${D.dev?"Selection games overlap across families.":`Without affected opening pairs the score would be ${pct(summary.withoutFlagPairs,2)}. Each fitted player has equal weight. Common hardware and opening families remain possible sources of dependence.`}`)+
 help("Paired outcomes",table(["Points per two games","Openings"],bins.map((q,i)=>[fmt(i/2,1),fmt(q)]))+note("One opening is played both ways. An opening score of one can come from two draws or opposite wins.")));
 const perfit=panel("Every fitted player",note("Select a fit, then a reversed opening. Both contrasts share the starts within fit.")+
 `<div class="fits gap">${boxes}</div>`+
 `<div class="spread gap"><h3>${S.fit} · ${user.points.length} pairs</h3><span class="note">${user.wdl[0]} wins · ${user.wdl[1]} draws · ${user.wdl[2]} losses</span></div>
 <div class="matrix">${matrix}</div><div class="flex note">${bins.map((c,i)=>`<span><i class="dot p${i}"></i>${i/2} / 2</span>`).join("")}</div><p class="half" id="pairStatus" aria-live="polite"></p>`+
 help("Selected neural identity",`<p class="code">${esc(user.file)}</p><p class="code">${esc(user.payload)}</p>`));
 const g=list.examples[+S.ex];
 const flight=panel("Actual play",select("ex","First example of each outcome",list.examples.map((v,i)=>[i,(v.point===1?"Neural win":v.point===0?"Neural loss":"Draw")+" · "+v.fit+" · opening "+v.index]),"stretch")+
 stats(stat("Neural",g.white?"White":"Black",g.fit),stat("Book",g.start+" ply","fixed history"),stat("Total",g.line.length+" ply","including book"))+
 `<p>${esc(g.reason)}</p>`+
 note("Examples use the first instance of each result ordered by fit, index and Neural as White first. This is a separate illustration from the fit selector.")+
 wrap("actions half",act("book","End of opening"),act("finish","Final position"))+
 note("Move text comes directly from the manager. A clock loss is a game result even when the final board is playable.")+
 `<p class="code">${esc(g.path)} · game ${g.number}</p>`);
 source("E20 / "+(D.dev?"checks / qualification-ledger.json":"results / games.json · checks / protected-ledger.json"));
 return story("04   /   Direct comparisons","Who earned more game points?","One single-threaded game per physical lane. Each side starts with half a second and receives six milliseconds per move. No absolute rating is implied.","Protected matches")+
 wrap("stack",wrap("spread belt",seg("opp","Opponent",keys(D.games)),D.dev?"":seg("currency","Interval displayed",[["protected","97.5% protected"],["ordinary","95% nominal"]])),
 wrap("two",overview,perfit),D.dev?"":box("The promotion rule uses both protected lower limits. Both must exceed 50%. The nominal interval is a sensitivity view. Uncertainty uses the independent training fits. Games within one fit share a player."),
 wrap("cols",board(startFen,g.line,"Game replay",g.start,g.marks),flight));
}
function pairStatus(){
 const t=D.games[S.opp].members[S.fit].points[+S.spot];
 $("#pairStatus").textContent=`Opening ${t[0]} · Neural as White ${t[1]/2} · as Black ${t[2]/2} · ${(t[1]+t[2])/2} / 2`;
}

function trail(){
 const a=D.journey,b=a.source,c=a.step,m=D.model,e=c.init;
 const moves=b.path.concat(a.witness[1].at(-1)[4]);
 const trained=panel("One lesson in context",`<p class="note">${b.month} · paid question ${fmt(b.question)} · admitted row ${fmt(b.row)} · first batch slot ${c.slot}. Indices start at zero.</p>`+
 stats(stat("Teacher",sign(b.teacher.cp)+" cp",fmt(b.teacher.n)+" nodes"),stat("Initial",sign(e.initialCP,1)+" cp","before training"),stat("Trained",sign(a.score)+" cp","deployed integer"))+
 `<p>The teacher suggested <b>${b.teacher.pv[0]}</b>. With four full plies and its usual tactical continuation the trained player chose <b>${a.witness[0]}</b>. The recorded human game ${b.result===0?"ended in a draw":"was won by "+(b.result===1?"White":"Black")}.</p>`+
 note("This is an example of computation on a training board. It contributes no competitive evidence.")+
 wrap("actions gap",act("book","Labelled position"),act("finish","End of player line"))+
 help("Input, label and receipts",`<p class="code">${b.fen}</p><p class="code">${b.teacher.pv.join(" ")}</p><p class="code">Game key · ${b.id}</p><p class="code">Label frame · block ${b.part}, record ${b.offset}</p><p class="code">Model file SHA256 · ${a.model}</p><p class="code">UCI identity · ${m.id}</p>`));
 const single=panel("How a weight moved",`<p>Feature ${c.feature} · channel ${c.unit}. Among input weights, this had the largest absolute derivative from the lowest-index example in the first shuffled batch.</p>`+
 table(["Quantity","Value"],[["Row’s contribution",c.contribution.toExponential(4)],["Total gradient",c.gradient.toExponential(4)],["Initial weight",sign(c.before,7)],["After one step",sign(c.after,7)],["After 12 passes",sign(c.final,7)],["Published integer",sign(c.fixed)+" / 1,024"]])+
 note("The optimizer acts on all 512 rows together. A single derivative cannot tell us which example made the player choose a move.")+
 help("Reconstruction error",note("Largest absolute first gradient difference · "+c.maxGradient.toExponential(2)+". First parameter step · "+c.maxUpdate.step.toExponential(2)+". A separate computation in double precision is compared with the actual single-precision update.")));
 const x=m.records;
 const curve=panel("A finite learning budget",stats(stat("Rows",fmt(m.examples),"unit weights"),stat("Passes",m.steps,"independent shuffle"),stat("File",fmt(m.bytes)+" B","incl. digest"))+
 note("Fitting log, fit "+D.fit+". The first column tracks minibatches as the parameters move. "+(D.dev?"The monitor is the selection stream.":"The monitor reuses an 8,192-example training prefix. It cannot measure generalization."))+
 table(["Pass","Training loss","Monitor","MAE cp","At zero","At ceiling"],x.map(q=>[q.epoch,fmt(q.loss,5),fmt(q.valid,5),fmt(q.mae,1),pct(q.low),pct(q.high,2)])));
 const contest=panel("Choosing before confirmation",note("Pilot scores against H in development games. The players use the same model families later, with independent training. No interval from this chart is used for a decision.")+
 bars(entries(D.selection).sort((a,b)=>b[1]-a[1]),v=>pct(v,2),"N64",1)+
 note("N64 uses 64 hidden channels in each perspective. N64K conditions inputs on the king’s region. Joint adds inherited Janus information to a linear piece-square model."));
 source("E20 / verification / path-"+D.fit+".json · qualification / winners.json");
 return story("05   /   Audit trail","From a game to a weight","Follow a single position through sparse features, the first gradient, export and the depth-four search. The board initially shows the position sent for analysis.")+
 wrap("stack",wrap("cols",board(startFen,moves,"Recorded history + search",b.path.length),wrap("stack",trained,single)),wrap("two",curve,contest));
}
function endgame(){
 const e=D.ending[+S.end],q=e.contexts[+S.context];
 const chosen=e.pair[+S.channel];
 const optimal=q.best;
 const role=q.fen.split(" ")[1]==="w"?"White":"Black";
 const cells=roles.map(k=>[names[k],...e.contexts.map(t=>sign(t.gap[k])),...q.searched[k]]);
 const keep=wrap("spread belt",select("end","Family",D.ending.map((t,i)=>[i,`#${i} · ${t.pair[0]} / ${t.pair[1]}`])),seg("context","King placement",[["0","First"],["1","Second"]]),seg("channel","Try a move",e.pair.map((m,i)=>[i,m])));
 const c=panel("Only one move holds",`<p>With ${role} to move, only <strong>${optimal}</strong> ${role==="White"?"wins":"draws"}. Switch contexts. The other king’s placement changes the answer. Both candidate moves remain legal.</p>`+
 table(["Move","Best possible result for White"],entries(q.choices).map(([m,v])=>[m,v?"Mate in "+(v-1)+" more plies":"Draw"]))+
 box(`${chosen===optimal?"This move preserves the best attainable result.":"This move gives the opponent a better result with perfect play."} No player had access to the proof during search.`));
 const model=panel("Can a player distinguish them?",table(["Mover","Δ first","Δ second","D3","D4","D5"],cells)+
 note(`Static Δ in cp, ${e.pair[0]} minus ${e.pair[1]}. Solving both by score requires a positive number then a negative number. Ties fail this strict test. D3–D5 show unrestricted choices for the selected context only, including third moves.`)+
 note("A sum of piece-square values gets the same underlying move difference in both contexts. Rounding can create ties, never a strict reversal. Extra relationships can change the preference. Search can solve positions that static ranking misses.")+
 help("What is proved?",note("Each synthetic position starts from a fresh history. Mate distances were verified over the entire local state graph for a pawn, rook or queen against a bare king. Underpromotion and draws are included. These deliberately difficult pairs are not a prevalence sample.")));
 source("E20 / verification / ending / pairs.json · measurement / ending.json");
 return story("06   /   Exact outcomes","Two legal moves, opposite answers","These pairs test a precise relational question using proved outcomes. They were chosen without consulting any fitted player.","Synthetic diagnostic")+
 wrap("stack",keep,wrap("cols",board(q.fen,[chosen],"One move · "+role),wrap("stack",c,model)));
}
function render(){
 const focused=document.activeElement.id;
 replay=null;
 const fn=[search,judgment,hardware,matches,trail,endgame][S.page];
 $("nav").innerHTML=pages.map((v,i)=>`<button data-page="${i}" ${i===S.page?'aria-current="page"':""}><span>0${i+1}</span>${v}</button>`).join("");
 $("#work").innerHTML=fn();
 if(focused&&document.getElementById(focused))document.getElementById(focused).focus({preventScroll:true});
 if(S.page===3)pairStatus();
 draw();
}
function set(k,v){
 S[k]=v;
 if(k==="opp")S.ex="0";
 if(k==="fit"||k==="opp")S.spot="0";
 if(["order","pop"].includes(k))S.root="-1";
 if(k==="depth"&&S.order!=="source")S.root="-1";
 if(k==="pop"&&D.groups[v])S.era=v;
 if(k==="pop"&&S.page===1&&S.budget==="5"&&!D.cases.some(c=>c.a===S.pop&&c.cells[5]))S.budget="4";
 if(["root","pop","depth","advice","judge","budget","free","ex","end","context","channel","order"].includes(k))S.ply=0;
 if(S.page===3&&(k==="opp"||k==="ex"))S.ply=D.games[S.opp].examples[+S.ex].start;
 render();
}
function action(k){
 if(k==="nextcase"||k==="prevcase"){
    const r=relevant(),j=r.findIndex(x=>x[0]===+S.root);
    return set("root",String(r[(j+r.length+(k==="nextcase"?1:-1))%r.length][0]));
 }
 if(!replay)return;
 if(k==="flip")S.flip=!S.flip;
 if(k==="next")S.ply++;
 if(k==="back")S.ply--;
 if(k==="reset")S.ply=0;
 if(k==="last"||k==="finish")S.ply=replay.pv.length;
 if(k==="book")S.ply=replay.offset;
 draw();
}
document.addEventListener("click",e=>{
 const button=e.target.closest("button");if(!button)return;
 const v=button.dataset;
 if(v.page!=null){
    S.page=+v.page;S.ply=0;S.order="source";
    if(S.page===3)S.ply=D.games[S.opp].examples[+S.ex].start;
    if(S.page===4)S.ply=D.journey.source.ply;
    render();
    document.querySelector('[aria-current="page"]').focus({preventScroll:true});
 }else if(v.var){set(v.var,v.val);
    document.querySelector(`[data-var="${v.var}"][data-val="${v.val}"]`)?.focus({preventScroll:true})}
 else if(v.act)action(v.act);
 else if(v.spot!=null){S.spot=v.spot;all(".matrix button").forEach(t=>t.classList.toggle("focus",t===button));pairStatus()}
 else if(v.ply!=null){S.ply=+v.ply;draw()}
});
document.addEventListener("input",e=>{if(e.target.id==="ply"){S.ply=+e.target.value;draw()}});
document.addEventListener("change",e=>{if(e.target.dataset.select)set(e.target.dataset.select,e.target.value)});
document.addEventListener("keydown",e=>{
 if(!replay||e.altKey||e.ctrlKey||e.shiftKey||e.metaKey||["SELECT","INPUT","BUTTON","SUMMARY"].includes(e.target.tagName))return;
 if(e.key==="ArrowRight"||e.key==="ArrowLeft"){e.preventDefault();action(e.key==="ArrowRight"?"next":"back")}
});
function verifyReplay(){
 let n=0;
 for(const x of D.cases){
    for(const d of values(x.cells))for(const a of values(d.arms)){checkLine(x.fen,a.pv,a.end);n++}
    for(const arm of values(x.free))for(const v of values(arm)){checkLine(x.fen,v.pv,v.end);n++}
    checkLine(startFen,x.path,x.fen);
 }
 for(const y of values(D.games))for(const v of y.examples){checkLine(startFen,v.line,v.end);n++}
 return n;
}
$("#network").textContent=D.dev?"Rehearsal · pilot0":"CPU · NNUE / 64";
render();
