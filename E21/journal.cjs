'use strict'
const {E,fs,now,sha,read,save,base,git,memory,mandate}=require('./lib.cjs')
function record(state,next,command,remaining,checks,counts={},jobs=[],route='screen pending',campaign=0){
 const file=E+'ledger.json',old=fs.existsSync(file)?read(file).history:[],time=now()
 const locks=Object.fromEntries(['screen-lock.json','campaign-lock.json','evidence.json'].filter(x=>fs.existsSync(E+x)).map(x=>[x,sha(E+x)]))
 const current={state,route,time,revision:git('rev-parse','HEAD'),locks,counts,jobs,remaining,next,command,checks,headroom:memory(),campaignSeconds:campaign,screenElapsedSinceResume:(Date.parse(time)-Date.parse('2026-12-17T22:50:31Z'))/1000-campaign}
 save(file,{current,mandate,base,prior:read(E+'baseline/receipt.json'),history:[...old,current]},true)
 const {disk,memory:free}=current.headroom
 save(E+'Progress.md',['# '+state,'',time+' Â· '+route+' Â· starting revision '+current.revision,'',next,'','~~~powershell','# Run from the Janus project root',command,'~~~','','Remaining '+remaining+'. Screen wall since resumption '+current.screenElapsedSinceResume.toFixed(1)+' s. Prior handoff verification 121.742 s. Campaign '+campaign+' s. Free '+(disk/2**30).toFixed(2)+' GiB disk and '+(free/2**30).toFixed(2)+' GiB RAM.','', 'Counts and throughput '+JSON.stringify(counts)+'. Active or unresolved jobs '+JSON.stringify(jobs)+'.','', 'Mandate '+mandate+'. Locked designs '+JSON.stringify(locks)+'. [Ledger](ledger.json) Â· [plan](Plan.md)','',...checks.map(x=>'- [ ] '+x),''].join('\n'),true)
}
module.exports=record
if(require.main===module)record(...JSON.parse(process.argv[2]))
