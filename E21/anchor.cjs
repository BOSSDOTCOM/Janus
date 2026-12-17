'use strict'
const {E,fs,bytes,txt,assert,z,base,mandate,hash,sha,stamp,read,git,H,N,model,engine,query,controls,save,now,tick,elapsed,memory}=require('./lib.cjs')
async function anchor(live){
 const start=now(),t=tick(),id=controls(live)
 if(live){
  git('merge-base','--is-ancestor',base,'HEAD')
  assert.equal(git('diff','--name-only',base,'--','.',':!E21'),'')
 }
 const a=read('E20/anchor.json'),p=read('E20/verification/path-f00.json'),m=read('E20/manifest.json')
 const known=f=>{assert.equal(sha('E20/'+f),m[f]);return read('E20/'+f)}
 const done=known('fits/f00/Neural/done.json'),q=p.source
 assert.equal(sha(model),done.sha);assert.equal(done.sha,p.model);assert.equal(id,p.payload)
 assert.equal(done.input,p.stream);assert.equal(sha('E20/fits/f00/Neural/done.json'),p.training);assert.equal(done.examples,682401);assert.equal(done.steps,12)
 let file='E20/paid/f00/0001/records.z'
 assert.equal(q.labelBlock,sha(file));assert.equal(known('paid/f00/0001/done.json').sha,q.labelBlock)
 let b=z.inflateSync(bytes(file)),j=0
 for(let i=0;i<q.offset;i++)j+=2+b.readUInt16LE(j)
 const k=x=>'abcdefgh'[x%8]+(1+(x>>3)),to=u=>k(u>>9)+k((u>>3)%64)+(' nbrq'[u%8].trim())
 const teacher={cp:b.readInt16LE(j+2),mate:b.readInt32LE(j+4)||null,d:b[j+8],n:b.readUInt32LE(j+9),pv:Array.from({length:b[j+17]},(_,i)=>to(b.readUInt16LE(j+18+2*i)))}
 assert.deepEqual(teacher,q.teacher)
 const corp='E20/corpora/f00.z'
 assert.equal(sha(corp),q.source)
 let left=q.question,found=false
 for(let line of z.inflateSync(bytes(corp)).toString().split('\n')){
  let [g,,,,,,,idx,...moves]=line.split(' '),at=idx.split(',').slice(0,-1)
  if(left>=at.length){left-=at.length;continue}
  assert.equal(g,q.id);assert.deepEqual(moves.slice(0,+at[left]),q.path);found=true;break
 }
 assert(found)
 const events=known('results/projection.json').both.all,pv=known('results/pvcheck.json').all
 assert.deepEqual([events.n,events.alive,events.labels,events.tip,pv.static,pv.active,pv.action],[3570,29,3493,4,1197,1177,216])
 const games=Object.values(known('results/games.json')).map(g=>{let [w,d,l]=g.wdl;assert.equal(w+d+l,9600);assert(Math.abs((w+d/2)/(w+d+l)-g.protected.mean)<=Number.EPSILON);return g.wdl})
 const inv=Array.from({length:24},(_,i)=>'f'+String(i).padStart(2,'0'))
 const mean=f=>inv.reduce((s,x)=>s+f(x),0)/24
 const purchase=mean(x=>known('verification/invoices/'+x+'.json').debit),fit=mean(x=>known('fits/'+x+'/Neural/done.json').fitSeconds)
 const examples=[]
 for(let [f,w] of [[H,null],[N,id],['E20/players/Neural-x64.exe',id]]){
  const client=await engine(f,w)
  try{
   for(let [path,go,ref] of w?[[q.path,'depth 4',p.witness]]:a.queries.filter(x=>x[1]==='depth 3').slice(0,4)){
    let r=await query(client,path,go);assert.deepEqual(r.sig,ref.slice(0,2))
    examples.push({f,sha:sha(f),path,go,...r})
   }
  }finally{await client.stop('quit\n')}
 }
 assert.equal(examples.length,6)
 const result={base,mandate,id,teacher,games,purchase,fit,examples,pins:a.pins}
 if(live&&!fs.existsSync(E+'baseline/anchor.json'))save(E+'baseline/anchor.json',{job:'anchor',pid:process.pid,start,seconds:elapsed(t),resources:memory(),result})
 else assert.deepEqual(result,read(E+'baseline/anchor.json').result)
 console.log('PASS anchor',examples.length,stamp(result),purchase,fit,memory())
}
if(require.main===module)anchor(!process.argv.includes('--offline'))
module.exports=anchor
