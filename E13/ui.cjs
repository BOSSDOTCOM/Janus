const {chromium}=require('../out/ui12/node_modules/playwright-core')
const assert=require('node:assert')
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true})
 try{
 const p=await b.newPage({viewport:{width:1320,height:960},offline:true})
 let errs=[]
 p.on('pageerror',e=>errs.push(String(e)))
 await p.goto(require('node:url').pathToFileURL(require('node:path').resolve('E13/Explorer.html')).href)
 const counts=await p.evaluate(()=>{
   for(const k of Object.keys(db.positions)){key=k;page(0);if(document.querySelectorAll('.sq').length!=64)throw Error(k)}
   for(const i of Object.keys(db.back)){caseid=i;page(1)}
   for(family=0;family<4;family++)page(2)
   family=0
   for(arm of ['test','rep'])page(3)
   for(game=0;game<db.games.length;game++)page(4)
   game=0;key='test 6';page(0)
   return [Object.keys(db.positions).length,Object.keys(db.back).length,db.games.length]
 })
 for(let width of [1320,390]){
  await p.setViewportSize({width,height:915})
  for(let i=0;i<5;i++){
   await p.evaluate(j=>page(j),i)
   assert(await p.evaluate(()=>document.body.scrollWidth<=innerWidth+1))
   if(i===0&&width>500)await p.screenshot({path:'out/ui13.png'})
  }
 }
 assert.deepEqual(errs,[])
 console.log('offline pass',counts,'two widths, five tabs')
 }finally{await b.close()}
})()
