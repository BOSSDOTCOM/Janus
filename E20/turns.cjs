// Companion notebook, disconnected Chrome. The HTML itself needs no harness.
const {chromium}=require(process.env.JANUS_BROWSER_API||'../out/ui12/node_modules/playwright-core')
const assert=require('node:assert/strict'), path=require('node:path'),{pathToFileURL}=require('node:url')
const out=path.resolve(__dirname,'../out/e20')
const file=pathToFileURL(process.argv.includes("review")?path.join(out,'turn-review.html'):path.join(__dirname,'Reversals.html')).href
;(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--no-first-run']})
 try{
 const p=await browser.newPage({offline:true})
 p.setDefaultTimeout(4500)
 const failed=[]
 p.on('request',r=>{if(r.url()!==file)failed.push(r.url())})
 p.on('pageerror',e=>{console.error(e.message);failed.push(e.message)})
 await p.goto(file)
 assert.deepEqual(failed,[])
 const count=await p.evaluate(()=>checkAll())
 assert.equal(count,14411)
 console.log('Verified lines',count)
 const click=(k,v)=>p.locator('[data-var="'+k+'"][data-val="'+v+'"]').first().click()
 const choose=(v)=>p.click('[data-page="'+v+'"]')
 const status=async(width,id)=>{
    const text=await p.locator('#work').innerText()
    assert.ok(!/undefined|NaN|Infinity|\[object Object\]/.test(text))
    assert.deepEqual(failed,[])
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
    if(process.argv.includes('screens')){
        await p.evaluate(()=>scrollTo(0,0))
        await p.screenshot({path:path.join(out,'turns-'+width+'-'+id+'.png'),fullPage:true})
    }
    console.log('PASS',width,id)
 }
 for(const width of [1320,390]){
    await p.setViewportSize({width,height:900})
    await choose(0);await click('position',0);await click('depth',5)
    await status(width,0)
    const endpoint=async(i)=>{
        await click('route',i);await p.click('#last')
        return p.getAttribute('#board','aria-label')
    }
    assert.equal(await endpoint(0),await endpoint(1))
    await p.click('#reset');await p.click('#next')
    assert.match(await p.locator('#move-note').innerText(),/mate/)
    await click('position',1);await click('depth',3)
    assert.match(await p.locator('#work').innerText(),/18 cp/)
    await p.click('[data-act=flip]');await p.click('[data-act=flip]')
    await choose(1)
    await p.locator('[data-jump]').nth(0).click()
    await status(width,1)
    assert.match(await p.locator('#work').innerText(),/26,815/)
    await p.locator('[data-jump]').nth(1).click()
    assert.match(await p.locator('#work').innerText(),/43,664/)
    for(let i=0;i<6;i++)await click('fit',i)
    for(const j of ['H','Neural']){
        await click('judge',j)
        for(const k of ['none','H','Neural']){await click('adviser',k);await p.click('#last')}
    }
    await p.selectOption('#sel-index',{index:399})
    await choose(2)
    for(const k of ['H','Additive']){
        await click('opp',k)
        for(const s of ['checked','remaining','material','funds','legal']){
            await p.selectOption('#sel-mix',s)
            const gap=await p.evaluate(()=>{
                const node=document.querySelector('#shift'),out=[]
                for(let v of [0,50,100]){
                    node.value=v;node.dispatchEvent(new Event('input',{bubbles:true}))
                    let r=shifted()
                    out.push([r.own-r.other,r.x.within+r.x.composition*(100-v)/100])
                }
                return out
            })
            for(const [x,y] of gap)assert.ok(Math.abs(x-y)<1e-7)
            if(s==='legal'){assert.ok(gap[0][0]<0);assert.ok(gap[2][0]>0)}
        }
    }
    await click('opp','H')
    await status(width,2)
 }
 assert.deepEqual(failed,[])
 console.log('PASS no network, companion',browser.version())
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
