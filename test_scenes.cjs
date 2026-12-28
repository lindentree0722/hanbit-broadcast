const vm=require('node:vm'), fs=require('node:fs'), assert=require('node:assert/strict')
const source=name=>fs.readFileSync(__dirname+'/'+name+'.html','utf8').split('<script>')[1].split('</script>')[0]
class Element {
 constructor(){this.children=[];this.classList={toggle(){}};this.textContent=''}
 append(...items){this.children.push(...items)}
 replaceChildren(...items){this.children=items}
 get text(){return [this.textContent,...this.children.map(c=>c.text)].join(' ')}
}
async function run(){
 const full=new Element(), bar=new Element(), content=new Element(), stage=new Element()
 bar.firstElementChild=new Element()
 bar.lastElementChild=new Element()
 bar.querySelectorAll=()=>[bar.firstElementChild,bar.lastElementChild]
 const doc={createElement:()=>new Element(),querySelector:s=>({'#full':full,'#content':content,'#stage':stage,main:bar})[s]}
 const data={stage:'결승',teams:[{name:'Blue'},{name:'Red'}],result:null}
 let next,url
 const env={document:doc,location:{search:'?screen=result'},URLSearchParams,AbortSignal,
   fetch:async path=>{url=path;return {ok:true,json:async()=>data}},
   setTimeout:f=>{next=f}}
 await vm.runInNewContext(source('draft'),env)
 assert.equal(url,'/scene-state')
 assert.equal(bar.firstElementChild.textContent,'Blue')
 data.teams[1].name='B2'
 await next()
 assert.equal(bar.lastElementChild.textContent,'B2')
 data.draft=['아리']
 await next()
 assert.equal(full.src,'/draft-full')
 assert.equal(full.hidden,false)
 assert.equal(bar.hidden,true)
 data.draft=[]
 await next()
 assert.equal(full.hidden,true)
 assert.equal(bar.hidden,false)
 await vm.runInNewContext(source('graphics'),{...env})
 assert.match(content.text,/확정 대기/)
 data.result={winner:1,kills:[21,12],clock:1791}
 await next()
 assert.match(content.text,/B2 승리/)
 assert.match(content.text,/29:51/)
 assert.match(content.text,/21.*12/)
 data.result=null
 await next()
 assert.doesNotMatch(content.text,/승리/)
 console.log('Draft labels and pending → red win → pending OK')
}
run().catch(e=>{console.error(e);process.exitCode=1})

const ui={}
const doc={getElementById:k=>ui[k]??=new Element(),createElement:t=>new Element()}
const ctx={document:doc}
vm.runInNewContext(source('draft_full').split('\nloadCatalog()')[0],ctx)
const d={teams:[{name:'A'},{name:'B'}],stage:'결승',draft:Array(20).fill('')}
ctx.draw(d)
assert.equal(ui.slots.children.length,6)
assert.equal(ui.slots.children[5].children.length,11)
assert.match(ui.slots.text,/선택 대기/)
vm.runInNewContext("catalog.set('아리',{name:'아리',id:'Ahri'})",ctx)
d.draft=Array.from({length:20},(_,i)=>'챔피언'+i)
d.draft[0]='아리'
d.draft[10]='-'
ctx.draw(d)
const splash=ui.slots.children[0].children[0].children[0]
assert.match(splash.src,/Ahri_0.jpg$/)
splash.onerror()
assert.match(splash.src,/Ahri.png$/)
assert.match(ui.slots.children[0].text,/아리.*챔피언5/)
assert.match(ui.slots.children[5].text,/PASS.*BANS.*챔피언19/)
assert.equal(ui.status.textContent,'픽 완료')
console.log('Full draft 10 picks, 10 bans, pass, portrait and text fallback OK')
const priorRow=ui.slots.children[0]
ctx.draw({...d,draftMs:8100})
assert.equal(ui.mode.textContent,'9초')
assert.equal(ui.slots.children[0],priorRow)
ctx.draw({...d,draftMs:null})
assert.equal(ui.mode.textContent,'DRAFT')
vm.runInNewContext("catalog.set('103',{name:'아리',id:'Ahri'})",ctx)
const empty=Array(20).fill('')
ctx.draw({...d,draft:empty,draftHover:['103']})
assert.match(ui.slots.text,/아리 선택 중/)
ctx.draw({...d,draft:empty,draftHover:null})
assert.doesNotMatch(ui.slots.text,/선택 중/)
ctx.draw({...d,draft:empty,draftHover:['103']})
ctx.draw(d)
assert.match(ui.slots.children[0].children[0].className,/locked/)
assert.doesNotMatch(ui.slots.text,/선택 중/)

ctx.draw({...d,series:[1,0]})
assert.match(ui.blue.textContent,/● ○/)
assert.match(ui.red.textContent,/○ ○/)
