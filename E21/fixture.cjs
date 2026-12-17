'use strict'
const {E,out,H,N,bytes,sha,stamp,fs,z,read,engine,query,assert,now,tick,elapsed,save,controls,git,sp}=require('./lib.cjs')
const {Tool,compare,exe}=require('./tool.cjs')
const {last,interval,zero,endpoint,frame,analyst,buy,extract}=require('./measure.cjs')
const start='rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1'
async function test(live){
 const t=tick(),utc=now(),id=controls(live),tool=new Tool(),engines=[]
 const old=read('E20/results/pvcheck.z'),paths=z.inflateSync(bytes('E20/corpora/test.z')).toString().trim().split('\n').map(x=>{let f=x.split(' ');return f.slice(8,8+parseInt(f[7]))})
 let details=[],orders=[],signs=[],questions=[]
 try{
 const host=await tool.call('affinity')
 if(live)assert.equal(host.mask,4)
 let check=await tool.call('perft',start,4);assert.equal(check,197281)
 assert.equal(await tool.call('perft','r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1',3),97862)
 for(let [fen,u,cap,pr] of [['4k3/8/8/8/8/8/8/R3K2R w KQ - 0 1','e1g1',false,false],['7k/8/8/3pP3/8/8/8/4K3 w - d6 0 1','e5d6',true,false],['7k/P7/8/8/8/8/8/4K3 w - - 0 1','a7a8n',false,true],['1r5k/P7/8/8/8/8/8/4K3 w - - 0 1','a7b8q',true,true]]){
    let x=await tool.call('fen',fen,u,0);assert.deepEqual([x.cap,x.promo],[cap,pr]);orders.push(x)
 }
 for(let [fen,s] of [['7k/6Q1/6K1/8/8/8/8/8 b - - 0 1','mate'],['7k/5Q2/6K1/8/8/8/8/8 b - - 0 1','stalemate'],['7k/8/8/8/8/8/8/K7 w - - 0 1','dead'],['7k/8/8/8/8/8/8/KR6 w - - 100 1','fifty']])assert.equal((await tool.call('fen',fen,'',0)).end,s)
 assert.equal((await tool.info('g1f3 g8f6 f3g1 f6g8 g1f3 g8f6 f3g1 f6g8'.split(' '))).end,'threefold')
 let q=read('E20/verification/path-f00.json'),f=await tool.info(q.source.path,q.source.teacher.pv,q.source.teacher.cp)
 assert.equal(f.net,q.score);assert.equal(require('./lib.cjs').hash(Buffer.from(f.packed,'base64')),q.source.rowSHA)
 for(let kind of ['H','N']){
  const orig=await engine(kind==='H'?H:N,kind==='H'?null:id),off=await engine(kind==='H'?H:N,kind==='H'?null:id,0)
  engines.push(orig,off)
  for(let i of kind==='H'?[103,66,94]:[183,95,106]){
   let h=paths[i],r=old.find(y=>y.i===i&&y.k===(kind==='H'?'H':'Neural')&&y.a==='test')
   let a=await tool.solve(h,kind,{reuse:true,trace:true}),on=await query(orig,h)
   compare(a,on)
   let {pv,score}=last(a),ep=await endpoint(tool,h,pv,score,kind),m=frame(a.tape,pv,i)
   assert.equal(ep.cp,m.principal.cp)
   const base=zero(await tool.solve(h,kind,{path:pv})),native=await query(off,h)
   compare(base,native);assert.equal(last(base).score,score)
   const same=zero(await tool.solve(h,kind,{path:pv,set:ep.cp}))
   assert.deepEqual(same.it,base.it)
   let results=[]
   for(let set of [r.orig,-26000,26000,r.alternate]){
    let y=zero(await tool.solve(h,kind,{path:r.pv,set,single:true})),v=last(y)
    assert.deepEqual([v.score,y.demands.filter(d=>d.exact).length,v.nodes,v.pv],r.answers[results.length])
    results.push(y)
   }
   const [b,l,u,w]=results,range=interval(b,l,u,r.orig,[w,r.alternate],r.pv.length)
   assert.deepEqual(range,[r.low,r.high])
   details.push({kind,i,h,ep,m,range,root:last(base),native:{...native.counters,us:undefined},prior:stamp(results)})
  }
 }
 if(live){
  let c=await analyst();engines.push(c)
  for(let d of details.slice(0,2)){
   let h=d.h.concat(d.ep.pv)
   const y=await buy(c,tool,h)
   signs.push({d:d.ep.pv.length,cp:y.answer.cp,root:y.answer.cp*((-1)**d.ep.pv.length)})
   questions.push(y)
  }
  let test=await buy(c,tool,q.source.path);assert.deepEqual(test.answer,q.source.teacher);questions.push(test)
  questions.push(await buy(c,tool,details[0].h,120000,details[0].root.pv[0]))
  questions.push(await buy(c,tool,details[0].h.concat(details[0].ep.pv)))
  assert.deepEqual(questions[0].answer,questions.at(-1).answer)
  assert.deepEqual(signs.map(x=>x.d%2),[0,1])
  assert(questions.every(x=>x.wait>0))
  console.log('fixture sign',signs)
 }else{
  const r=read(E+'checks/fixture.z')
  questions=r.questions;signs=r.signs
  for(let x of questions)assert.deepEqual(extract(x.raw,x.force).answer,x.answer)
  assert.deepEqual(questions[2].answer,q.source.teacher)
  assert.deepEqual(questions[0].answer,questions.at(-1).answer)
 }
 const result={details,orders,signs,questions,check,packed:f.packed}
 if(live){
  let receipt={job:'fixture',utc,pid:process.pid,host,exe:sha(exe),revision:git('rev-parse','HEAD'),input:stamp(paths),sha:save(E+'checks/fixture.z',result),seconds:elapsed(t)}
  save(E+'checks/fixture.json',receipt)
 }else assert.deepEqual(JSON.parse(JSON.stringify(result)),read(E+'checks/fixture.z'))
 console.log('PASS perft, specials, row, 12 native signatures, 24 E20 solves, reset, odd/even, restriction',elapsed(t))
 }finally{await tool.stop();for(let c of engines)await c.stop('quit\n')}
}
if(require.main===module)test(!process.argv.includes('--offline'))
module.exports=test
