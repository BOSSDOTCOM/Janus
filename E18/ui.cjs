const {chromium}=require('../out/ui12/node_modules/playwright-core')
const assert=require('node:assert/strict')
;(async()=>{
const b=await chromium.launch({channel:'chrome',headless:true})
try{
const p=await b.newPage({offline:true})
let errors=[];p.on('pageerror',e=>errors.push(String(e)))
await p.goto(require('node:url').pathToFileURL(require('node:path').resolve('E18/Explorer.html')).href)
for(let width of [1240,390]){
 await p.setViewportSize({width,height:920})
 for(let j=0;j<4;j++){
    await p.locator('nav button').nth(j).click()
    if(j==0){
      assert.equal(await p.locator('.line').count(),17)
      for(const k of ['screen','bridge','slowMatched','deep15','parent'])await p.selectOption('#game',k)
    }
    if(j==1){await p.selectOption('#pop','repeat');await p.selectOption('#arm','Deep');assert.equal(await p.locator('tr').count(),6)}
    if(j==2){await p.selectOption('#dur','900');assert.equal(await p.locator('progress').count(),2)}
    if(j==3){
      assert.equal(await p.locator('.board div').count(),64)
      await p.selectOption('#id','f01');await p.selectOption('#mode','f')
      assert.equal(await p.locator('.bad').count(),1)
      await p.selectOption('#pop','repeat');await p.selectOption('#root','r12')
      assert.equal(await p.locator('.mark').count(),2)
    }
    assert.ok(await p.evaluate(()=>document.body.scrollWidth<=innerWidth))
    console.log('pass',width,j)
 }
}
assert.deepEqual(errors,[])
}finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
