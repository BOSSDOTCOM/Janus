const {chromium}=require('../out/ui12/node_modules/playwright-core')
const assert=require('node:assert')
;(async()=>{
const b=await chromium.launch({channel:'chrome',headless:true})
try{
 const p=await b.newPage({offline:true})
 let errors=[]
 p.on('pageerror',e=>errors.push(String(e)))
 await p.goto(require('node:url').pathToFileURL(require('node:path').resolve('E15/Explorer.html')).href)
 for(let width of [1260,390]){
  await p.setViewportSize({width,height:960})
  for(let i=0;i<4;i++){
   await p.locator('nav button').nth(i).click()
   if(i===1||i===2){
    await p.locator('#screen select').first().selectOption(i===1?'recovers':'predicted')
    await p.locator('td button').first().click()
    await p.getByRole('button',{name:'→',exact:true}).click()
    assert.equal(await p.locator('.square').count(),64)
    await p.locator('.ref button').first().click()
    if(width>500)await p.screenshot({path:'out/explorer15-'+i+'.png'})
   }
   assert(await p.evaluate(()=>document.body.scrollWidth<=innerWidth+1))
  }
 }
 console.log(await p.evaluate(()=>{
   for(match of Object.keys(labels))page(0)
   for(cohort of Object.keys(db.means))page(3)
   filter='all'
   for(let i of [1,2]){
    const list=i==1?db.mechanism:db.learning
    for(cur=0;cur<list.length;cur++){
      page(i)
      if(document.querySelectorAll('.square').length!==64)throw Error(cur)
    }
   }
   return [Object.keys(labels).length,db.mechanism.length,db.learning.length]
 }))
 assert.deepEqual(errors,[])
 console.log('Chrome offline pass, two widths, four tabs')
}finally{await b.close()}
})()
