
const pages=["The shared square","Who to trust","The depth reversal"];
const S={page:0,position:"0",depth:"5",route:"0",index:"30",fit:"0",adviser:"Neural",judge:"H",opp:"H",mix:"legal",shift:100,ply:0,flip:false};
function endMarks(p){return p.rank.slice(1).map(n=>n?`White can force mate · up to ${n-1} more plies`:"Draw under perfect play")}
function endCard(){
 source("results / endtrace · endgrain · split · splitcheck · verification / ending / pairs.json · pair 9");
 const y=D.example[(+S.depth-1)+5*+S.position];
 const r=y.paths[+S.route];
 const choice=r.pv[0];
 const alternatives=entries(y.eval).sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0]));
 const opts=alternatives.filter(([k,n])=>n===alternatives[0][1]);
 const q=story("01 / Exact endgame","Why a tie can take 13 centipawns to break","The only drawing move can receive exactly the same score as a losing move. Follow both paths to see how they come back together. Board labels use a verified solution, separate from the network’s score.","Exploratory · f00");
 const top=wrap("strip belt",seg("position","White king",[["0","g2"],["1","c7"]]),seg("depth","Full plies",[1,2,3,4,5]),(y.paths.length>1?seg("route","Follow a tied line",[["0","Kf6 · played"],["1","Kf7 · alternative"]]):note("Showing the recorded line from this search.")));
 const state=board(y.fen,r.pv,S.route==="0"?"Recorded principal variation":"Another optimal line in the model",0,endMarks(r));
 const path=panel("What perfect play says",`<p>${r.san}</p>`+note("Each button is the next position along the same line. A forced win can slip away on a later mistake.")+
   `<div class="trace gap">${r.rank.map((n,j)=>`<button data-ply="${j}" class="${n?"bad":"good"}">${j?r.pv[j-1]:"Start"}<small>${n?"White wins":"Draw"}</small></button>`).join("")}</div>`);
 const correct=y.correct.slice(2);
 const title=choice===y.correct?"The right move survives":"A losing move comes first";
 const p=panel(title,stats(stat("Only draw","K"+correct,"Black to move"),stat("Chosen line","K"+choice.slice(2),cp(y.eval[choice])),stat("Top moves",opts.length,"in the model"))+
    table(["Black move","Perfect result","Janus","Witness"],alternatives.map(([k,n])=>[`<b class="${k===y.correct?"trueGood":"trueBad"}">K${k.slice(2)}${k===choice?" •":""}</b>`,y.outcome[k]?"Loss":"Draw",sign(n),sign(y.witness[k])]))+
    note("Scores are centipawns for Black. The last column shows a mathematical construction after changing some static values. It was never played."));
 const changed=panel("One board, one answer",`<p>How far must we allow any single static score to change before the unique draw can stand alone at the top?</p>`+
   `<div class="bars2">${bars([["Paths",y.independent],["Boards",y.shared]],x=>fmt(x)+" cp","Boards",25)}</div>`+
   box(y.shared>y.independent?`Even arbitrary board-specific changes up to <b>${y.shared-1} cp</b> cannot do it. A witness at <b>${y.shared} cp</b> can. It changes ${fmt(y.count)} of the ${fmt(y.freedom)} distinct inputs.`:
   y.shared?`Here the bound of ${y.shared} cp can already be attained without assigning different scores to identical boards.`:"The correct move already has a strict lead. No change needed.")+
   note(`Lead of the draw over the best alternative, even if negative. Deployed ${sign(y.margin)} cp · floating ${sign(y.float,2)} cp. The paths calculation permits contradictory answers at one board. The boards proof requires a consistent answer wherever it recurs.`));
 return q+wrap("stack",top,wrap("cols",wrap("stack",state,path),wrap("stack",p,changed)),
 box("At g2, depth five, try both lines and step to the end. After either first move the search can reach the same three squares. A draw and a loss get the same score even before integer rounding. Timing and playing strength are separate tests."));
}
function one(){
 const [lab,i,fen,all,teacher]=D.positions[+S.index],row=all[+S.fit];
 const fit=D.contracts[S.fit],k=S.judge+"-"+S.adviser;
 const [first,pv,n,score,ns,prior,initial]=row[k];
 source(`measure / advice-${lab}-${S.fit} · index ${i} · ${fit} · opinions-${lab} · results / utility.json`);
 const intro=story("02 / A controlled disagreement","Whose advice saves the search?","Choose one of the six training runs in the four-ply experiment. The first move comes from a three-ply search. A fresh search is free to reject it. Times include all four plies of that second search.","Post-result comparison");
 const jump=wrap("micros",[["30:0","Knight saves work"],["30:5","Sacrifice adds work"],["284:0","Opposite effects"],["274:0","Both go slower"]].map(([loc,title])=>`<button data-jump="${loc}">${title}</button>`).join(""));
 const ctl=wrap("strip belt",select("index","Ordinary position",D.positions.map(([a,j],ix)=>[ix,(a==="test"?"Later":"Earlier")+" · "+j]),"stretch"),
    seg("fit","Trained fit",D.contracts.map((f,i)=>[i,f])),seg("judge","Final judge",["H","Neural"]));
 const time=t=>ms(t[4]+t[5]);
 const compare=panel("First suggestion",seg("adviser","Adviser",["none","H","Neural"])+
  stats(stat("First",first,cp(initial)),stat("Final",pv[0],cp(score)),stat("Total",time(row[k]),fmt(n)+" final visits"))+
  table(["Fit","Tip","Final","Visits","Iteration","Both"],D.contracts.map((name,j)=>{
      const v=all[j][k];return [`<button data-val="${j}" data-var="fit" aria-pressed="${String(j)===S.fit}">${name}</button>`,v[0],v[1][0],fmt(v[2]),ms(v[4]),time(v)]
  }))+
  note("When H judges, only the suggestion can differ across these six runs. With Neural judging, changing the fit also changes the final scorer."));
 const b=[row[S.judge+"-H"],row[S.judge+"-Neural"]];
 const detail=panel("Worth trying first?",table(["Tip from","First","Its D4 gap","12k outside","120k outside"],b.map(([m,line,num,sc,a,z,ev],j)=>[j?"Neural":"H",m,fmt(sc-ev)+" cp",...["12000","120000"].map(t=>teacher[t]?.[m]==null?"—":sign(teacher[t][m]))]))+
  note("The gap uses the chosen final judge. Outside scores come from reset Stockfish 19 forced searches, in mover centipawns or a mate sentinel. A dash indicates missing evidence.")+
  `<div class="bars2">${bars(b.map((v,i)=>[i?"Neural":"H",v[4]+v[5]]),ms)}</div>`+
  box(`Switch H’s tip to Neural’s with ${S.judge} judging. Final visits change by <b>${sign(b[1][2]-b[0][2])}</b>. Time including advice changes by <b>${sign((b[1][4]+b[1][5]-b[0][4]-b[0][5])/1e6,3)} ms</b>. ${b[1][0]===b[0][0]?"Here identical suggestions give identical search work.":""}`));
 const price=D.price.low;
 const ranges=[["HH-NH","short","Play the proposed move"],["HH-NH","long","Tip only · H judges"],["HN-NN","long","Tip only · Neural judges"],["HH-HN","long","Judge only · H advises"],["NH-NN","long","Judge only · Neural advises"]];
 const footprint=panel("Across all six fits",table(["Switch H to Neural","Known cells","Better","Worse","Change in capped loss"],ranges.map(([k,s,l])=>{
    const t=price[k][s].total;return [l,fmt(t.exactCells),fmt(t.definiteBetter),fmt(t.definiteWorse),t.mean.map(x=>sign(x,2)).join(" to ")]
 }))+
 note("400 positions × six fits. Lower cost in centipawns is better. Ranges bound missing move scores on this fixed sample. They are not confidence intervals. The outside judge shares the teacher’s lineage."));
 return intro+wrap("stack",jump,ctl,wrap("cols",wrap("stack",board(fen,pv,"Chosen line · "+fit),detail),wrap("stack",compare,
 panel("Cost by adviser",table(["Adviser","Advice","Iteration","Both"],["none","H","Neural"].map(w=>{const v=row[S.judge+"-"+w];return [names[w],ms(v[5]),ms(v[4]),time(v)]}))+note("A blank search starts with an ordinary move from the engine’s own ordering. Opposite-order repetitions are averaged. Individual timings include noise.")))),footprint);
}

const slices={legal:["Legal moves",["1","2–4","5–9","10–19","20–29","30–39","40–49","50+"]],
 checked:["King",["Safe from check","In check"]],funds:["Time left (ms)",["≤30","31–120","121–300",">300"]],
 remaining:["Pieces including kings",["≤6","7–12","13–18","19–24","25+"]],
 material:["Mover’s material (cp)",["≤−301","−300 to −100","−99 to 99","100 to 300","301+"]]};
function shifted(){
 const m=D.matches[S.opp],x=m.tables[S.mix],p=Number(S.shift)/100;
 const row=x.rows.map(t=>{
   const a=t.nShare+p*(t.xShare-t.nShare)/2,b=t.xShare+p*(t.nShare-t.xShare)/2;
   return [slices[S.mix][1][+t.cell],a,b,t.nDepth,t.xDepth,t.N,t.X]
 });
 const own=row.reduce((a,r)=>a+r[1]*r[3],0),other=row.reduce((a,r)=>a+r[2]*r[4],0);
 return {own,other,row,m,x};
}
function toon(){
 const {own,other,row,m,x}=shifted();
 $("#sliderprice").textContent=S.shift+"%";
 $("#depths").innerHTML=stats(stat("Neural",fmt(own,3),"mean depth"),stat(S.opp,fmt(other,3),"mean depth"),
  stat("Difference",sign(own-other,3),"plies · Neural first",grade(own-other)))+
  `<div class="foot">${table([slices[S.mix][0],"Neural %",S.opp+" %","Weights","Neural D",S.opp+" D"],row.map(([k,a,b,n,o])=>[k,pct(a,2),pct(b,2),
   `<div class="trackpair"><i style="width:${a*100}%"></i><i style="width:${b*100}%"></i></div>`,fmt(n,3),fmt(o,3)]))}</div>`;
}
function comp(){
 source("results / composition.json · all played moves including flags · results / after.json");
 const {m,x,row}=shifted();
 const [n,o]=m.balance,[a,b]=m.commonStart;
 const intro=story("03 / Matched and unmatched turns","Who searched deeper?","The first decision in two reversed games has the same position and clock. As soon as the players make different choices, they can face very different numbers of legal moves.","Post-result arithmetic");
 const ctl=wrap("strip belt",seg("opp","Opponent",["H","Additive"]),select("mix","Group the turns by",entries(slices).map(([k,v])=>[k,v[0]])));
 const active=panel("Change the mix",`<p>Move from each side’s actual frequencies to a common distribution. Keep the measured depth within each group unchanged.</p>
 <div class="spread gap"><label for="shift">Actual</label><b id="sliderprice"></b><label for="shift">Same mix</label></div>
 <input id="shift" type="range" min="0" max="100" value="${S.shift}" class="advance" aria-label="Weight toward the same distribution">
 <div id="depths" aria-live="polite"></div>`+
 note("Teal shows Neural. Blue shows "+S.opp+". At 100% the weights are the average of the two empirical shares.")+
 help("See actual turn counts",table([slices[S.mix][0],"Neural",S.opp],row.map(t=>[t[0],fmt(t[5]),fmt(t[6])]))));
 const observed=panel("At the same start",stats(stat("Neural",fmt(a.depth,3),"first depth"),stat(S.opp,fmt(b.depth,3),"first depth"),stat("Gap",sign(a.depth-b.depth,3),fmt(a.n)+" pairs"))+
   note("All 4,800 supplied starts had White to move. Both players faced the same history as White. Differences are calculated before rounding."));
 const across=panel("Over the full games",table(["Mean per turn","Neural",S.opp],
  [["Count","n",0],["Depth","depth",3],["Legal moves","legal",2],["Time spent (ms)","time",2],["Available (ms)","funds",2]].map(([l,k,g])=>[l,fmt(n[k],g),fmt(o[k],g)]))+
  stats(stat("Raw difference",sign(n.depth-o.depth,3),"actual turns"),stat("From mix",sign(x.composition,3),"this grouping"),stat("Within groups",sign(x.within,3),"common mix"))+
  box("The accounting is exact for each grouping. Different groupings answer different questions. They cannot tell us what would happen if we forced a player into the other’s positions."));
 return intro+wrap("stack",ctl,wrap("two",wrap("stack",observed,across),active));
}
function render(){
 replay=null;
 $("nav").innerHTML=pages.map((name,j)=>`<button data-page="${j}" ${j===S.page?'aria-current="page"':""}><span>0${j+1}</span>${name}</button>`).join("");
 $("#work").innerHTML=[endCard,one,comp][S.page]();
 if(S.page===2)toon();else draw();
}
function focusOn(q){$(q)?.focus({preventScroll:true})}
function swap(k,v){
 S[k]=v;S.ply=0;if(k==="position"||k==="depth")S.route="0";
 render();
}
document.addEventListener("click",e=>{
 const b=e.target.closest("button");if(!b)return;
 const v=b.dataset;
 if(v.page!=null){swap("page",+v.page);focusOn('[aria-current]');return}
 if(v.jump){[S.index,S.fit]=v.jump.split(":");S.adviser="Neural";S.judge="H";S.ply=0;render();focusOn(`[data-jump="${v.jump}"]`);return}
 if(v.var){swap(v.var,v.val);focusOn(`[data-var="${v.var}"][data-val="${v.val}"]`);return}
 if(!replay)return;
 if(v.act==="flip")S.flip=!S.flip;
 if(v.act==="next")S.ply++;if(v.act==="back")S.ply--;
 if(v.act==="reset")S.ply=0;if(v.act==="last")S.ply=replay.pv.length;
 if(v.ply!=null)S.ply=+v.ply;
 draw();
});
document.addEventListener("input",e=>{
 if(e.target.id==="ply"){S.ply=+e.target.value;draw()}
 if(e.target.id==="shift"){S.shift=+e.target.value;toon()}
});
document.addEventListener("change",e=>{const k=e.target.dataset.select;if(k){swap(k,e.target.value);focusOn("#sel-"+k)}});
document.addEventListener("keydown",e=>{
 if(!replay||e.altKey||e.ctrlKey||e.shiftKey||e.metaKey||["SELECT","INPUT","BUTTON","SUMMARY"].includes(e.target.tagName))return;
 if(e.key==="ArrowLeft"||e.key==="ArrowRight"){e.preventDefault();S.ply+=e.key==="ArrowRight"?1:-1;draw()}
});
function checkAll(){
 let n=0;
 for(const t of D.example)for(const p of t.paths){checkLine(t.fen,p.pv,p.end);n++}
 for(const [a,i,fen,g] of D.positions)for(const row of g)for(const [first,pv,nodes,score,ns,prior,initial,end] of values(row)){
    checkLine(fen,pv,end);n++;
    if(initial>score)throw Error("first beats optimum");
 }
 return n
}
render()
