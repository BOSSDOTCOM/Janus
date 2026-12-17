const {chromium}=require('../out/ui12/node_modules/playwright-core')
const assert=require('node:assert/strict')
;(async()=>{
const b=await chromium.launch({channel:'chrome',headless:true})
try{
const p=await b.newPage({offline:true})
let errors=[];p.on('pageerror',e=>errors.push(String(e)))
await p.goto(require('node:url').pathToFileURL(require('node:path').resolve('E19/Explorer.html')).href)
for(let width of [1240,390]){
 await p.setViewportSize({width,height:940})
 for(let j=0;j<4;j++){
    await p.locator('nav button').nth(j).click()
    if(!j){
      assert.equal(await p.locator('.board span').count(),128)
      assert.match(await p.textContent('#status'),/Same observable/)
      await p.click('#back');assert.match(await p.textContent('#status'),/Different/)
      await p.click('#next')
      await p.selectOption('#branch',{label:'D4 · Free defense'})
      assert.match(await p.textContent('#status'),/\+9 cp/)
      await p.selectOption('#branch',{label:'SF · …f5'})
      assert.match(await p.textContent('#status'),/\+60 cp/)
      for(let n=1;n<6;n++)await p.selectOption('#position',{index:n})
      assert.equal(await p.locator('tbody tr').count(),18)
    }
    if(j===3)assert.equal(await p.locator('tbody tr').count(),25)
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
 }
}
assert.deepEqual(errors,[]);console.log('PASS offline desktop and mobile',b.version())
}finally{await b.close()}
})()
