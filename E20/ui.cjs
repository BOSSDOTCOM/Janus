// Isolated local release test. Chrome is an optional verifier. The notebook itself has no dependency.
const {chromium}=require(process.env.JANUS_BROWSER_API||'../out/ui12/node_modules/playwright-core')
const assert=require('node:assert/strict')
const {pathToFileURL}=require('node:url')
const path=require('node:path')
const dir=path.resolve(__dirname,'..')
const trial=process.argv.includes('trial')
const pictures=process.argv.includes('screens')
const file=path.resolve(dir,trial?'out/e20/Explorer-test.html':'E20/Explorer.html')
;(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--no-first-run']})
 let total,meta
 try{
 const p=await browser.newPage({offline:true})
 p.setDefaultTimeout(8000)
 let errors=[],requests=[]
 p.on('pageerror',v=>{errors.push(v.message);console.error(v.message)})
 p.on('request',r=>{if(r.url()!==pathToFileURL(file).href)requests.push(r.url())})
 await p.goto(pathToFileURL(file).href,{waitUntil:'load'})
 assert.deepEqual(errors,[])
 total=await p.evaluate(()=>verifyReplay())
 meta=await p.evaluate(()=>[D.dev,D.cases.length,Object.fromEntries(Object.entries(D.games).map(([k,v])=>[k,Object.keys(v.members).length])),D.ending.length])
 assert.equal(meta[0],trial)
 if(!trial){assert.deepEqual(meta[2],{H:24,Additive:24});assert.equal(meta[3],30);assert.ok(meta[1]>=402)}
 console.log('Local',JSON.stringify(meta),'board reconstructions',total)
 const cmd=async(k,v)=>p.click('[data-var="'+k+'"][data-val="'+v+'"]')
 const choose=async(k,n)=>p.selectOption('#sel-'+k,{index:n})
 for(const width of [1320,390]){
  await p.setViewportSize({width,height:width>600?930:860})
  for(let j=0;j<(trial?5:6);j++){
   await p.locator('nav button').nth(j).click()
   assert.equal(await p.locator('h1').count(),1)
   assert.deepEqual(errors,[])
   if(pictures){await p.evaluate(()=>window.scrollTo(0,0));await p.screenshot({path:path.join(dir,'out/e20/check-'+width+'-'+j+'.png'),fullPage:true})}
   const w=await p.evaluate(()=>[document.documentElement.scrollWidth,window.innerWidth])
   assert.ok(w[0]<=w[1],w+' at '+j)
   if(j!==2){
    assert.equal(await p.locator('#board .sq').count(),64)
    await p.click('#last');assert.equal(await p.isDisabled('#next'),true)
    if(!await p.isDisabled('#back')){await p.click('#back');await p.click('#next')}
    await p.click('#reset');assert.equal(await p.isDisabled('#back'),true)
    await p.click('[data-act="flip"]')
   }
   if(j===0){
     await choose('depth',1);await choose('order',1)
     await p.click('[data-act="nextcase"]');await p.click('[data-act="prevcase"]')
     for(const f of ['H','Neural']){
       await cmd('judge',f);let scores=[]
       for(const a of ['none','Neural','H']){
        await cmd('advice',a)
        assert.equal(await p.locator('td [aria-pressed="true"]').count(),1)
        scores.push(await p.locator('.stat').nth(1).locator('small').innerText())
       }
       assert.equal(new Set(scores).size,1)
     }
     for(const v of ['ns','n','paid'])await cmd('effort',v)
     await choose('order',2);await choose('depth',0)
     await choose('pop',trial?0:2)
   }
   if(j===1){
    await choose('pop',0);await choose('root',1);await cmd('free','MatchedLinear')
    for(const n of [0,1,2,3,4])await choose('budget',n)
    await choose('stratum',6)
    await cmd('free','Neural')
   }
   if(j===2){
    for(const v of ['x64','native'])await cmd('platform',v)
    for(const v of ['4','N','5'])await cmd('costTest',v)
    assert.equal(await p.locator('svg.chart').count(),1)
    if(!trial)await cmd('era','rep')
   }
   if(j===3){
    if(!trial){await cmd('opp','Additive');await cmd('currency','ordinary');await cmd('currency','protected');await cmd('opp','H')}
    await cmd('fit',trial?'pilot1':'f23')
    await p.locator('.matrix button').last().click()
    assert.equal(await p.locator('.matrix .focus').count(),1)
    await choose('ex',1);await p.click('[data-act="book"]')
   }
   if(j===4)await p.click('[data-act="book"]')
   if(j===5){
    await choose('end',3)
    for(const v of ['1','0']){await cmd('context',v);await cmd('channel',v);await p.click('#next')}
   }
   const body=await p.locator('#work').innerText()
   assert.ok(!/undefined|NaN|\[object Object\]|Infinity/.test(body),j+' '+body.slice(0,300))
   assert.deepEqual(errors,[])
   console.log(width,j,'PASS')
  }
 }
 assert.deepEqual(requests,[])
 console.log('PASS',browser.version(),'offline, zero subrequests, all pages, 2 viewports')
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
