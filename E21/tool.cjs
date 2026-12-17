'use strict'
const {fs,sp,model,E,out,sha,assert,stamp,Process,controls}=require('./lib.cjs')
const csc='C:/Windows/Microsoft.NET/Framework64/v4.0.30319/csc.exe',exe=out+'trace.exe'
function build(){
 const src=fs.readdirSync(E).filter(f=>f.endsWith('.cs')).sort().map(f=>E+f)
 const args=['/nologo','/optimize+','/platform:x64','/r:System.Web.Extensions.dll','/out:'+require('path').normalize(exe),...src.map(f=>require('path').normalize(f))]
 let info={csc,sha:sha(csc),args,source:Object.fromEntries(src.map(f=>[f,sha(f)]))}
 sp.execFileSync(csc,args,{stdio:'inherit',windowsHide:true})
 return {...info,build:stamp(info),file:sha(exe)}
}
class Tool extends Process{
 constructor(){super(exe,[model,controls()])}
 async call(...args){return JSON.parse((await this.ask(args.join('|')))[0])}
 solve(h,kind='H',{reuse=false,trace=false,path=[],set='',all=false,force='',single=false}={}){
  return this.call('solve',h.join(' '),kind,+reuse,+trace,path.join(' '),set,+all,force,+single)
 }
 info(h,pv=[],cp=0,walk=false){return this.call(walk?'walk':'info',h.join(' '),pv.join(' '),cp)}
}
function compare(a,b){
 assert.deepEqual(a.it.map(({d,score:s,nodes,pv})=>[d,Math.abs(s)>29000?'mate':'cp',Math.abs(s)>29000?Math.sign(s)*Math.floor((30000-Math.abs(s)+1)/2):s,nodes,pv]),b.sig[1])
 assert.equal(a.it.at(-1).pv[0],b.sig[0])
 for(let k of ['evals','probes','writes','hits','retries','qnodes'])assert.equal(a[k],b.counters[k],k)
}
module.exports={Tool,build,compare,exe}
if(require.main===module)console.log(build())
