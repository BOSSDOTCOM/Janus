'use strict'
const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),crypto=require('node:crypto'),z=require('node:zlib'),sp=require('node:child_process'),assert=require('node:assert/strict')
process.chdir(path.resolve(__dirname,'..'))
const out='out/e21/', E='E21/', base='a1ca158f0f17e3a5ad31db6f099bcb8d0253bfb2', mandate='59a3874bf2b1976b4a068824e0b4fd23fe9f69d38ac81188b6799e0257f2bdbe'
fs.mkdirSync(out,{recursive:true})
process.env.TEMP=process.env.TMP=path.resolve(out)
const H='E14/bin/new.exe', N='E20/players/Neural-native.exe', model='E20/fits/f00/Neural/model.jn', SF='out/sf/stockfish/stockfish-windows-x86-64-universal.exe'
const bytes=f=>fs.readFileSync(f), txt=f=>bytes(f).toString(), read=f=>JSON.parse(f.endsWith('.z')?z.inflateSync(bytes(f)):txt(f))
const hash=b=>crypto.createHash('sha256').update(b).digest('hex'),sha=f=>hash(bytes(f)),stamp=o=>hash(JSON.stringify(o)),seed=s=>hash('Janus E21 | '+s)
const now=()=>new Date().toISOString(),tick=()=>Number(process.hrtime.bigint()),elapsed=t=>(tick()-t)/1e9
function save(f,x,replace=false){
 const b=Buffer.isBuffer(x)?x:typeof x==='string'?Buffer.from(x):f.endsWith('.z')?z.deflateSync(JSON.stringify(x)):Buffer.from(JSON.stringify(x,null,2)+'\n')
 fs.mkdirSync(path.dirname(f),{recursive:true})
 if(fs.existsSync(f)&&!replace){assert(bytes(f).equals(b),'immutable '+f);return hash(b)}
 const tmp=f+'.writing', fd=fs.openSync(tmp,'wx')
 try{fs.writeFileSync(fd,b);fs.fsyncSync(fd)}finally{fs.closeSync(fd)}
 if(replace)fs.renameSync(tmp,f)
 else {fs.linkSync(tmp,f);fs.unlinkSync(tmp)}
 return hash(b)
}
const git=(...a)=>sp.execFileSync('git',['-c','core.excludesFile=.gitignore',...a],{encoding:'utf8',windowsHide:true,maxBuffer:32e6}).trim()
function memory(){let f=fs.statfsSync('.');return {disk:f.bsize*f.bavail,memory:os.freemem(),physical:os.totalmem(),logical:os.cpus().length}}
function verify(map){for(let [f,v] of Object.entries(map))assert.equal(sha(f),v,f)}
function controls(live=false){
 const r=read(E+'baseline/receipt.json')
 assert.equal(r.revision,base);assert.equal(r.exit,0)
 assert.equal(txt(E+'Mandate.sha256').trim(),mandate)
 verify({[E+'baseline/close.log']:r.stdout,[E+'baseline/close.err']:r.stderr,[E+'Mandate.md']:mandate,[E+'baseline/Mandate.md']:mandate})
 assert(txt(E+'baseline/close.log').includes('PASS local handoff '+base+' complete'))
 const pins=read('E20/anchor.json').pins
 verify(Object.fromEntries(Object.entries(pins).filter(([k])=>live||!k.startsWith('out'))))
 const m=read('E20/manifest.json')
 for(let f of [N,model,'E20/anchor.json','E20/contract.json','E20/verification/path-f00.json','E20/fits/f00/Neural/done.json'])assert.equal(sha(f),m[f.slice(4)],f)
 const id=hash(bytes(model).subarray(0,-64))
 assert.equal(id,bytes(model).subarray(-64).toString());assert.equal(id,read('E20/fits/f00/Neural/done.json').id)
 return id
}
function draw(tag,n){
 assert(Number.isSafeInteger(n)&&n>0)
 const size=2**48,top=size-size%n
 for(let j=0;;++j){const u=parseInt(seed(tag+'|'+j).slice(0,12),16);if(u<top)return u%n}
}
function shuffled(list,tag){const r=list.slice();for(let i=r.length-1;i;i--){let j=draw(tag+'/'+i,i+1);[r[i],r[j]]=[r[j],r[i]]}return r}
class Process {
 constructor(file,args=[]){
  this.child=sp.spawn(file,args,{windowsHide:true,stdio:['pipe','pipe','inherit']})
  this.exit=new Promise((res,rej)=>{this.child.once('error',rej);this.child.once('exit',res)})
  this.lines=require('node:readline').createInterface({input:this.child.stdout,crlfDelay:Infinity})[Symbol.asyncIterator]()
 }
 async ask(s,end=''){
  this.child.stdin.write(s+'\n')
  let lines=[]
  for(;;){let {value,done}=await this.lines.next();assert(!done,'premature exit '+lines.slice(-1));lines.push(value);if(value.startsWith(end))return lines}
 }
 async stop(msg=''){this.child.stdin.end(msg);assert.equal(await this.exit,0)}
}
async function engine(f,id,entries=4092){
 const p=new Process(f,id?[model,id]:[])
 p.hello=await p.ask('uci','uciok')
 if(id)assert(p.hello.some(x=>x.includes(id)))
 await p.ask((id?'':'setoption name Model value 15\n')+'setoption name Entries value '+entries+'\nsetoption name Diagnostics value true\nisready','readyok')
 return p
}
const position=a=>'startpos'+(a.length?' moves '+a.join(' '):'')
async function query(p,a,go='depth 4'){
 let raw=await p.ask('ucinewgame\nposition '+position(a)+'\ngo '+go,'bestmove ')
 let it=raw.filter(x=>x.startsWith('info depth ')).map(x=>{let u=x.split(' ');return [+u[2],u[4],+u[5],+u[7],u.includes('pv')?u.slice(u.indexOf('pv')+1):[]]})
 let t=raw.find(x=>x.startsWith('info string report ')).split(' ').slice(3)
 let counters=Object.fromEntries(t.flatMap((x,i)=>i%2?[]:[[x,+t[i+1]]]))
 return {sig:[raw.at(-1).split(' ')[1],it],counters}
}
module.exports={fs,path,os,crypto,z,sp,assert,out,E,base,mandate,H,N,model,SF,bytes,txt,read,hash,sha,stamp,seed,now,tick,elapsed,save,git,memory,verify,controls,draw,shuffled,Process,engine,position,query}
