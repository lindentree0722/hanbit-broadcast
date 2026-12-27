const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const nodes={}
class Element {
 constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.classList={add(){},toggle(){}}}
 set id(v){nodes[v]=this}
 append(...children){this.children.push(...children)}
 replaceChildren(...children){this.children=children}
 querySelectorAll(){return []}
}
const doc={querySelector:s=>nodes[s]??=new Element('div'),getElementById:k=>nodes[k]??=new Element('div'),createElement:t=>new Element(t)}
const src=fs.readFileSync(__dirname+'/scoreboard.html','utf8').split('<script>')[1].split('</script>')[0]
const score={clock:82,labels:['A','B','Final'],blue_kills:1,red_kills:0}
const hud={gold:[null,null],towers:[0,0],dragons:[[],[]],feed:[{kind:'처치',side:0,at:81}],timers:{용:218}}
let packet={score,hud,replay:false}
const ctx={document:doc,Image:class{},setTimeout(){},clearTimeout(){},AbortController,fetch:async()=>({ok:true,text:async()=>JSON.stringify(packet)})}
vm.runInNewContext(src.slice(0,src.lastIndexOf('refresh()')),ctx)
;(async()=>{
 await ctx.refresh()
 assert.equal(nodes.lineup,undefined)
 assert.equal(nodes.brand.hidden,false)
 assert.equal(nodes.feed.children.length,1)
 assert.equal(nodes.timers.children[0].textContent,'용  03:38')
 packet={score,hud:null,replay:true}
 await ctx.refresh()
 assert.equal(nodes.live.hidden,true)
 packet={score,hud,replay:false}
 await ctx.refresh()
 assert.equal(nodes.live.hidden,false)
 assert.equal(nodes.feed.children.length,0)
 packet={score:null,hud:null,replay:false}
 await ctx.refresh()
 assert.equal(nodes.brand.hidden,true)
 assert.equal(nodes.live.hidden,true)
 console.log('Match HUD OK')
})()
