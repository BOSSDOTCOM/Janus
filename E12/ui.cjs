// Run from repository root after installing playwright-core under out/ui12.
const {chromium}=require('../out/ui12/node_modules/playwright-core')
const assert=require('node:assert')
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true})
 try{
 const p=await b.newPage({viewport:{width:1320,height:960},offline:true})
 let errs=[]
 p.on('pageerror',e=>errs.push(String(e)))
 await p.goto(require('node:url').pathToFileURL(require('node:path').resolve('E12/Janus.html')).href)
 const n=await p.evaluate(()=>{
   let n=0;
   for(const k in title){
     $('series').value=k;match()
     for(const j of [...$('which').options]){
       $('which').value=j.value;choose();jump(999);jump(-1)
       if($('board').children.length!==64)throw Error('squares')
       n++
     }
   }
   search()
   for(let s of $('mode').options){
     $('mode').value=s.value;cost()
     for(let m of $('method').options){
       $('method').value=m.value
       for(let i=170;i<192;i++){$('root').value=i;root();n++}
     }
   }
   return n
 })
 for(let width of [1320,390]){
    await p.setViewportSize({width,height:960})
    for(let x of await p.locator('nav button').all()){
        await x.click()
        assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1))
    }
 }
 assert.deepEqual(errs,[])
 console.log('offline render pass',n,'selections and five tabs at two widths')
 }finally{await b.close()}
})()
