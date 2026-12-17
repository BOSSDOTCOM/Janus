const {chromium}=require('../out/ui12/node_modules/playwright-core')
const assert=require('node:assert')
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true})
 try{
 const p=await b.newPage({viewport:{width:1250,height:880},offline:true})
 let errors=[]
 p.on('pageerror',e=>errors.push(String(e)))
 await p.goto(require('node:url').pathToFileURL(require('node:path').resolve('E14/Explorer.html')).href)
 console.log(await p.evaluate(()=>{
   for(let n of Object.keys(labels)){pick(n,0);ply=3000;page(0);if(document.querySelectorAll('.sq').length!=64)throw Error(n)}
   for(let k of Object.keys(db.positions)){position(k);for(let w of Object.keys(db.positions[k].tests)){who=w;page(1)}}
   for(arm of ['main','second'])for(mode of ['t','d','n','more','twice','deep']){page(2);page(3)}
   pick('DC',0);position('june')
   return [Object.keys(db.positions).length,Object.keys(labels).length]
 }))
 for(let width of [1250,390]){
  await p.setViewportSize({width,height:920})
  for(let i=0;i<4;i++){
   await p.evaluate(j=>page(j),i)
   assert(await p.evaluate(()=>document.body.scrollWidth<=innerWidth+1))
   if(i===1&&width>500)await p.screenshot({path:'out/explorer14.png'})
  }
 }
 assert.deepEqual(errors,[])
 console.log('offline pass, two widths and four tabs')
 }finally{await b.close()}
})()
