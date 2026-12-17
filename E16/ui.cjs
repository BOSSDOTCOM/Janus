const {chromium}=require('../out/ui12/node_modules/playwright-core')
const assert=require('node:assert/strict')
;(async()=>{
const b=await chromium.launch({channel:'chrome',headless:true})
try{
 const p=await b.newPage({offline:true})
 let errors=[]
 p.on('pageerror',e=>errors.push(String(e)))
 await p.goto(require('node:url').pathToFileURL(require('node:path').resolve('E16/Explorer.html')).href)
 for(let width of [1240,390]){
  await p.setViewportSize({width,height:980})
  for(let i=0;i<4;i++){
   await p.locator('nav button').nth(i).click()
   if(i===0){
    await p.locator('select').first().selectOption('1')
    for(let j=0;j<2;j++)await p.locator('button.go').click()
    await p.getByRole('button',{name:'→',exact:true}).click()
    assert.equal(await p.locator('.board i').count(),64)
    if(width>500)await p.screenshot({path:'out/lesson16.png'})
   }else if(i<3)await p.locator('select').first().selectOption('2')
   assert(await p.evaluate(()=>document.body.scrollWidth<=innerWidth+1))
  }
 }
 console.log(await p.evaluate(()=>{
    for(let i=0;i<db.examples.length;i++){
      choose(i)
      for(let j of [0,1,2]){
        reveal(j)
        if(document.querySelectorAll('.board i').length!==64)throw Error(i)
      }
    }
    return [db.examples.length,Object.keys(db.matches),Array.from(new Set(db.examples.map(v=>v.kind)))]
 }))
 assert.deepEqual(errors,[])
 console.log('Chrome offline pass, two widths, four tabs')
}finally{await b.close()}
})()
