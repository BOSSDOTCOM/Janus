const {chromium}=require('../out/ui12/node_modules/playwright-core')
const assert=require('node:assert/strict')
;(async()=>{
const b=await chromium.launch({channel:'chrome',headless:true})
try{
 const p=await b.newPage({offline:true})
 let errors=[]
 p.on('pageerror',e=>errors.push(String(e)))
 await p.goto(require('node:url').pathToFileURL(require('node:path').resolve('E17/Explorer.html')).href)
 for(let width of [1240,390]){
  await p.setViewportSize({width,height:980})
  for(let i=0;i<4;i++){
   await p.locator('nav button').nth(i).click()
   if(i===0){
    await p.locator('select').first().selectOption('a')
    await p.locator('input').press('Home')
    assert.equal(await p.locator('b.num').textContent(),'15 s')
    await p.locator('input').press('End')
   }else if(i===1){
    await p.locator('select').first().selectOption('1')
    assert.equal(await p.locator('tbody tr').count(),1)
    await p.getByText('Buy 60k',{exact:true}).click()
    assert(await p.locator('tbody tr').count()>1)
    await p.locator('select').last().selectOption('hi')
    await p.getByRole('button',{name:'→',exact:true}).click()
    assert.equal(await p.locator('.board i').count(),64)
    if(width>500)await p.screenshot({path:'out/lesson17.png'})
   }else if(i===3)await p.locator('select').first().selectOption('repeat')
   assert(await p.evaluate(()=>document.body.scrollWidth<=innerWidth+1))
  }
 }
 console.log(await p.evaluate(()=>{
    for(let i=0;i<db.cases.length;i++){
      pick(i);reveal(0)
      for(let j of ['lo','hi','extra']){
        if(db.cases[i][j].length){
          tier=j;line=1;ply=db.cases[i][j][1].pv.length;lesson()
          if(document.querySelectorAll('.board i').length!==64)throw Error(i)
        }
      }
    }
    return [db.cases.length,Object.keys(db.games),Array.from(new Set(db.cases.map(v=>v.group)))]
 }))
 assert.deepEqual(errors,[])
 console.log('Chrome offline pass, two widths, four tabs')
}finally{await b.close()}
})()
