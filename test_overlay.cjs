const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs')
const script=fs.readFileSync(__dirname+'/scoreboard.html','utf8').split('<script>')[1].split('</script>')[0]
const label={},curtain={querySelector:()=>label},badge={},board={}
const timers=[]
const ctx={document:{querySelector:s=>({'#curtain':curtain,'#badge':badge,'main':board})[s]},
 setTimeout:(fn,ms)=>{timers.push({fn,ms});return timers.length},clearTimeout:()=>{}}
vm.runInNewContext(script.slice(0,script.indexOf('async function refresh')),ctx)
ctx.effect({id:1,age:40,label:'SEEK'},false)
assert.equal(curtain.className,'show')
assert.equal(label.textContent,'E-SPORTS')
ctx.effect({id:1,age:800,label:'REPLAY'},true)
assert.equal(timers.length,1)
assert.equal(label.textContent,'REPLAY')
assert.equal(badge.hidden,false)
timers[0].fn()
assert.equal(curtain.className,'')
ctx.effect(null,true)
assert.equal(badge.hidden,false)
ctx.effect({id:2,age:20,label:'LIVE'},false)
assert.equal(badge.hidden,true)
assert.equal(label.textContent,'LIVE')
assert.equal(curtain.className,'show live')
ctx.effect(null,false)
ctx.effect({id:3,age:500,label:'REPLAY'},true)
assert.equal(curtain.className,'')
console.log('Overlay cue, badge, timeout and late cue checks OK')
