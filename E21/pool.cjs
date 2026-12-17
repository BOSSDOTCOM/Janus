'use strict'
const {E,out,fs,now,tick,elapsed,read,sha,hash,save,txt,bytes,git,assert,z,seed,stamp,memory}=require('./lib.cjs')
const dir=E+'source/'
function pool(){
 let file=dir+'pool.json'
 if(fs.existsSync(file)){const q=read(file);for(let [k,h] of Object.entries(q.outputs))assert.equal(sha(dir+k),h);return}
 const start=now(),t=tick(),rev=git('rev-parse','HEAD'),a=read('E20/data/months.json'),sets={A:[],B:[]},census=[],outputs={}
 assert.equal(a.length,58)
 for(let m of a){
  const f='out/e20/pool/'+m.month,raw=bytes(f);assert.equal(hash(raw),m.raw)
  let at=0,count=0,n=0,half=m.month<'2022'?'A':'B'
  while(at<raw.length){
   let end=raw.indexOf(10,at);assert(end>=0);n++
   if(raw[at+65]===100){
    const s=raw.toString('ascii',at,end),id=s.slice(0,64),bin=parseInt(id.slice(0,8),16)%1000
    assert(s.startsWith(id+' diagnostic '+m.month+' ')&&bin>=45&&bin<65)
    sets[half].push([seed('sample/'+half+'/'+id),s]);count++
   }
   at=end+1
  }
  assert.equal(count,m.parts.diagnostic);assert.equal(n,m.n)
  census.push({month:m.month,n,count,raw:m.raw})
 }
 for(let [half,set] of Object.entries(sets)){
  set.sort((a,b)=>a[0]<b[0]?-1:a[0]>b[0]?1:a[1]<b[1]?-1:a[1]>b[1]?1:0)
  let f=half+'.z';outputs[f]=save(dir+f,set.slice(0,20000).map(x=>x[1]))
  console.log(half,set.length,outputs[f])
 }
 const book='out/e20/picks/games.txt'
 assert.equal(sha(book),read('E20/data/reservoir.json').outputs['games.txt'])
 outputs['games.z']=save(dir+'games.z',z.deflateSync(bytes(book)))
 const q={job:'pool',start,pid:process.pid,rev,code:sha(E+'pool.cjs'),source:sha('E20/data/months.json'),spec:sha(E+'Source.md'),seeds:['sample/A/','sample/B/'],census,outputs,seconds:elapsed(t),resources:memory()}
 save(file,q);console.log('PASS warm source',q.seconds)
}
module.exports=pool
if(require.main===module)pool()
