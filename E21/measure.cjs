'use strict'
const {assert,SF,Process,position,draw,hash,stamp,tick,elapsed}=require('./lib.cjs')
const coord=s=>'abcdefgh'[s&7]+(1+(s>>3))
const move=k=>coord(k>>9)+coord((k>>3)&63)+' nbrq'[k&7].trim()
const square=(u,i)=>u.charCodeAt(i)-97+(+u[i+1]-1)*8
const key=u=>512*square(u,0)+8*square(u,2)+(u.length===5?' nbrq'.indexOf(u[4]):0)
const same=(a,b)=>a.join(' ')==b.join(' ')
const last=r=>r.it.at(-1)
const native=r=>r.sig[1].at(-1)
function frame(data,pv,id){
 // Last completed iteration only. Insert distinct move sequences in first demand order.
 let b=Buffer.from(data,'base64'),at=0,p=pv.length,rows=new Map(),calls=0,total=0
 while(at<b.length){
  const n=b[at++];assert(n>=4&&n<=8);total++
  if(n===p){
   const s=b.toString('hex',at,at+2*n),v=b.readInt16LE(at+2*n)
   if(rows.has(s)){let r=rows.get(s);assert.equal(r.cp,v);r.retries++}
   else rows.set(s,{cp:v,retries:0})
   calls++
  }
  at+=n*2+2
 }
 assert.equal(at,b.length)
 let buf=Buffer.alloc(2*p);pv.forEach((x,i)=>buf.writeUInt16LE(key(x),i*2))
 const principal=rows.get(buf.toString('hex'))||null
 if(principal)rows.delete(buf.toString('hex'))
 let index=principal&&rows.size?draw('R/'+id,rows.size):null
 let path=null,item=null
 if(index!==null){
  const [code,r]=Array.from(rows)[index],block=Buffer.from(code,'hex');item=r
  path=pv.map((_,i)=>move(block.readUInt16LE(i*2)))
  assert(!same(path,pv))
 }
 return {digest:hash(b),total,p,calls,principal,choices:rows.size,index,path,item}
}
async function endpoint(tool,h,pv,score,kind='H'){
 let x=await tool.info(h.concat(pv))
 if(x.end){
  assert.equal(score,x.end==='mate'?(-1)**pv.length*(pv.length-30000):0)
  return {pv,kind:x.end,fen:x.fen}
 }
 assert(pv.length>=4&&pv.length<=8&&(!x.check||pv.length===8))
 let cp=kind==='H'?x.h:x.net
 assert(score===cp*(-1)**pv.length)
 return {pv,kind:pv.length===8?'exhausted':'stand',fen:x.fen,cp,q:8-pv.length,check:x.check}
}
function zero(r){
 assert(r.probes===0&&r.hits===0&&r.writes===0&&r.it.length>0)
 for(let d of r.demands)assert(d.pv.length>=d.d&&d.pv.length<=d.d+4)
 return r
}
function interval(a,b,c,orig,v,p){
 let odd=p%2===1,low=last(odd?c:b).score,high=last(odd?b:c).score
 assert(low<=high)
 const clip=x=>Math.min(high,Math.max(low,(odd?-1:1)*x))
 assert.equal(last(a).score,clip(orig))
 if(v)assert.equal(last(v[0]).score,clip(v[1]))
 return [low,high]
}
function extract(raw,force){
 let end=raw.at(-1).split(' ');assert.equal(end[0],'bestmove')
 let best=end[1],lines=raw.slice(0,-1),bounds=0,pvs=0,answer=null
 for(let s of lines){
  if(!s.includes(' score ')||!s.includes(' pv '))continue
  let a=s.trim().split(/\s+/),pv=a.slice(a.indexOf('pv')+1)
  if(force)assert.equal(pv[0],force)
  pvs++
  if(s.includes('bound ')){bounds++;continue}
  if(pv[0]!==best)continue
  let j=a.indexOf('score'),u=a[j+1],value=+a[j+2]
  assert(['cp','mate'].includes(u)&&Number.isInteger(value))
  let d=+a[a.indexOf('depth')+1],n=+a[a.indexOf('nodes')+1]
  assert(d>0&&n>0)
  answer={cp:u==='cp'?value:Math.sign(value)*(10000-Math.abs(value)),mate:u==='mate'?value:null,d,n,pv}
 }
 if(force)assert.equal(best,force)
 return {best,pvs,bounds,answer}
}
async function analyst(){
 let c=new Process(SF)
 c.hello=await c.ask('uci','uciok')
 assert(c.hello.some(x=>x.startsWith('id name Stockfish 19')))
 c.options='setoption name Threads value 1\nsetoption name Hash value 1\nisready'
 await c.ask(c.options,'readyok')
 return c
}
async function buy(c,tool,h,n=3072,force=null){
 const start=tick(),cmd='ucinewgame\nposition '+position(h)+'\ngo nodes '+n+(force?' searchmoves '+force:'')
 const raw=await c.ask(cmd,'bestmove '),wait=elapsed(start)
 const parsed=extract(raw,force),a=parsed.answer,pv=a?a.pv:[parsed.best]
 const x=await tool.info(h,pv,a?a.cp:0)
 assert(!x.end)
 let reasons=[]
 if(!a)reasons.push('unsupported')
 else {
  if(a.mate!==null)reasons.push('mate')
  if(Math.abs(a.cp)>1500)reasons.push('range')
 }
 if(x.check)reasons.push('check')
 if(x.cap)reasons.push('capture')
 if(x.promo)reasons.push('promotion')
 return {cmd,raw,wait,n,force,...parsed,fen:x.fen,reasons,packed:!force&&!reasons.length?x.packed:null}
}
module.exports={key,move,same,last,native,frame,endpoint,zero,interval,extract,analyst,buy}
