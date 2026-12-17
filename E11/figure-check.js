const fs=require('fs'),assert=require('assert'),vm=require('vm')
const html=fs.readFileSync("analysis/explore.html","utf8")
const elem=Object.fromEntries([...html.matchAll(/id="([^"]+)"/g)].map(m=>[m[1],{}]))
const ctx=vm.createContext({document:{getElementById:k=>elem[k]}})
let n=0;
for(const arm of ['test','replica'])for(const pair of ['engine','screen','direct','proof'])for(const lay of ['0','1'])for(const cap of ['live','16','32','64','all'])for(const level of ['4','5','6','7']){
 for(const [k,value] of Object.entries({arm,pair,lay,cap,level}))elem[k].value=value
 if(!n)vm.runInContext(html.split('<script>')[1].split('</script>')[0],ctx)
 else elem.cap.onchange()
 assert.equal(elem.roots.innerHTML.split('</tr>').length,50)
 for(const k of ['front','numbers','steps','nodes','budget','depths','prefix','facts','why','bands','roots','spill']){
 const s=elem[k].textContent||elem[k].innerHTML
 assert(s&&!/undefined|NaN|Infinity/.test(s),k)
 }
 n++
}
console.log(n,'views checked')
