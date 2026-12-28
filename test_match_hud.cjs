const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const html=fs.readFileSync(__dirname+'/scoreboard.html','utf8')
const nodes={}
class Element {
 constructor(tag){this.tagName=tag.toUpperCase();this.style={setProperty(k,v){this[k]=v}};this.children=[];this.classList={add(){},toggle(){}}}
 setAttribute(key,value){this[key]=value}
 append(...children){for(const c of children)c.parent=this;this.children.push(...children)}
 remove(){this.parent.children=this.parent.children.filter(c=>c!==this)}
 replaceChildren(...children){this.children=children}
 querySelector(selector){return nodes[selector]}
}
for(const [,tag,id] of html.matchAll(/<(\w+) [^>]*?id="([^"]+)"/g)) nodes[id]=new Element(tag)
nodes.main=new Element('main')
nodes.em=new Element('em')
const doc={querySelector:s=>nodes[s.replace(/^#/,'')],getElementById:k=>nodes[k],createElement:t=>new Element(t)}
const src=html.split('<script>')[1].split('</script>')[0]
const score={clock:82,labels:['A','B','Final'],blue_kills:1,red_kills:0}
const hud={gold:[null,null],towers:[0,0],dragons:[[],[]],feed:[{kind:'처치',side:0,at:81}],timers:{용:218}}
let packet={score,hud,replay:false}
let onCover
const ctx={document:doc,Image:class{},setTimeout(fn,ms){if(ms===260)onCover=fn},clearTimeout(){},AbortController,fetch:async()=>({ok:!!packet,text:async()=>JSON.stringify(packet)})}
vm.runInNewContext('Object.hasOwn=undefined',ctx)
vm.runInNewContext(src.slice(0,src.lastIndexOf('refresh()')),ctx)
const sample=[[{cs:42,vision:1.5,level:6,role:0,items:[[42,2]]}],[{cs:38,vision:2,level:5,role:0,items:[]}]]
const charts=ctx.statSlides(sample,{42:{gold:{total:450}}})
assert.equal(charts.length,5)
assert.equal(charts[2].roles[0][1],4)
assert.equal(charts[4].totals[0],900)
assert.equal(ctx.statSlides(sample,{}).length,4)
const value=node=>node.children.at(-1).textContent
;(async()=>{
 hud.purchases=[{slot:2,item:3157,at:81},{slot:8,item:3031,at:81}]
 await ctx.refresh()
 assert.equal(nodes.set0.className,'setScore')
 packet.series=[1,0]
 packet.minimap={width:.2,height:.15,bottom:.35}
 hud.trend={counts:[[2,0,1,0],[1,1,0,0]],partial:false}
 await ctx.refresh()
 assert.equal(nodes.set0.className,'setScore firstWin')
 assert.equal(nodes.trend.style.bottom,'35%'); assert.equal(nodes.trend.children.length,2); delete hud.trend
 assert.equal(nodes.set1.className,'setScore')
 packet.series=[0,2]
 await ctx.refresh()
 assert.equal(nodes.set0.className,'setScore')
 assert.equal(nodes.set1.className,'setScore firstWin secondWin')
 assert.equal(nodes.set1['aria-label'],'레드 세트 2승')
 packet.series=[0,0]
 await ctx.refresh()
 assert.equal(nodes.set1.className,'setScore')
 assert.equal(nodes.brand.style.width,undefined)
 assert.equal(nodes.brand.style.height,undefined)
 assert.equal(nodes.brand.style.bottom,undefined)
 delete packet.minimap
 await ctx.refresh()
 assert.equal(nodes.brand.style.width,undefined)
 assert.equal(nodes.brand.style.bottom,undefined)
 const card=nodes.purchases.children[0]
 assert.equal(card.className,'itemRise slot2')
 assert.equal(nodes.purchases.children[1].className,'itemRise slot8')
 assert.equal(card.textContent,'')
 hud.purchases.push({slot:2,item:3089,at:82},{slot:null,item:3157,at:82})
 await ctx.refresh()
 assert.equal(nodes.purchases.children.length,3)
 assert.equal(nodes.purchases.children[0],card)
 assert.equal(nodes.purchases.children[2].style['--stack'],1)
 ctx.paint(score,{...hud,comparison:{teams:[[],[]],points:[],compact:true}},false)
 assert.equal(nodes.purchases.children.length,3)
 delete hud.purchases
 await ctx.refresh()
 assert.equal(nodes.purchases.children.length,0)
 assert.equal(nodes.lineup,undefined)
 assert.equal(nodes.brand.hidden,false)
 assert.match(html,/id="brand" hidden><svg[^>]*viewBox="0 0 283 136"/)
 for(const key of ['Air','Water','Fire','Earth','Hextech','Chemtech']){
  ctx.objectives(1,{dragons:[[],['Fire','Water',key]]},0,false)
  ctx.objectives(1,{dragons:[[],['Fire','Water',key,key]]},0,false)
  const icons=nodes.obj1.children[2].children
  assert.equal(icons.filter(i=>i.className.includes('soul')).length,1)
  assert.equal(icons[3].className,'symbol soul soul-'+key+' earned')
 }
 const holder={side:1,slot:7,champion:'아리',icon:'Ahri'}
 ctx.getComputedStyle=()=>({getPropertyValue:key=>({'--portrait-top':'17.2%','--eye-x':'1px','--portrait-inset':'2.9%','--portrait-size':'2.4rem','--portrait-row-gap':'9.5%'})[key]})
 doc.body=new Element('body')
 ctx.location={search:'?eyeGuide=1'}
 ctx.URLSearchParams=URLSearchParams
 await ctx.refresh()
 assert.equal(doc.body.children.length,10)
 assert.equal(doc.body.children[7].className,'eyeGuide slot7')
 assert.equal(doc.body.children[7].style['--portrait-row-gap'],'9.5%')
 delete ctx.location
 ctx.showHerald(holder)
 assert.equal(nodes.heraldHolder.style['--portrait-inset'],'2.9%')
 assert.equal(nodes.heraldHolder.style['--portrait-top'],'17.2%')
 assert.equal(nodes.heraldHolder.style['--eye-x'],'1px')
 assert.equal(nodes.heraldHolder.style['--portrait-row-gap'],'9.5%')
 assert.equal(nodes.heraldHolder.className,'eyeOutline slot7')
 ctx.paint(score,{herald:holder,comparison:{teams:[[],[]],points:[],compact:true}},false)
 assert.equal(nodes.heraldHolder.hidden,true)
 ctx.paint(score,{herald:holder},false)
 assert.equal(nodes.heraldHolder.hidden,false)
 ctx.showHerald({side:0})
 assert.equal(value(nodes.heraldHolder),'협곡의 전령 처치')
 ctx.paint(score,{herald:{side:0}},true)
 assert.equal(nodes.heraldHolder.hidden,true)
 ctx.paint(score,hud,false)
 ctx.objectives(1,hud,0,false)
 assert.equal(nodes.feed.children.length,1)
 assert.equal(value(nodes.timers.children[0]),'03:38')
 assert.equal(nodes.gold0.textContent,'—')
 hud.timers={}
 await ctx.refresh()
 assert.equal(nodes.timers.hidden,false)
 assert.deepEqual(nodes.timers.children.map(value),['—','—'])
 hud.timers={용:null,바론:59}
 await ctx.refresh()
 assert.deepEqual(nodes.timers.children.map(value),['—','00:59'])
 assert.equal(value(nodes.obj0.children[0]),0)
 assert.equal(nodes.obj0.children[2].children.length,0)
 assert.equal(value(nodes.obj0.children[1]),"—")
 hud.grubs=[2,1]
 await ctx.refresh()
 assert.equal(value(nodes.obj0.children[1]),2)
 assert.equal(value(nodes.obj1.children[1]),1)
 hud.towers=[6,8]
 hud.gold=[72400,75100]
 hud.dragons=[['Fire','Air','Earth','Chemtech'],['Water','Hextech']]
 hud.timers={장로:198,바론:358}
 await ctx.refresh()
 assert.equal(nodes.gold0.textContent,'72.4K')
 assert.equal(value(nodes.obj1.children[0]),8)
 assert.equal(nodes.obj0.children[2].children.length,4)
 assert.match(nodes.obj0.children[2].children[3].className,/soul/)
 hud.elderBuff={at:score.clock+.4,side:1}
 await ctx.refresh()
 assert.equal(value(nodes.obj1.children[2]),'2:30')
 hud.baronAt=score.clock-30; await ctx.refresh(); assert.equal(value(nodes.timers.children[2]),"02:30"); delete hud.baronAt
 hud.baronBuff={at:score.clock,side:1}
 await ctx.refresh()
 assert.equal(value(nodes.obj1.children[3]),'3:00')
 assert.match(nodes.obj1.children[3].className,/stacked/)
 score.clock+=179
 await ctx.refresh()
 assert.equal(value(nodes.obj1.children[2]),'0:01')
 score.clock++
 await ctx.refresh()
 assert.equal(nodes.obj1.children.length,3)
 score.clock-=180
 delete hud.baronBuff
 score.clock+=149
 await ctx.refresh()
 assert.equal(value(nodes.obj1.children[2]),'0:01')
 score.clock++
 await ctx.refresh()
 assert.equal(nodes.obj1.children.length,3)
 score.clock-=150
 delete hud.elderBuff
 await ctx.refresh()
 assert.equal(nodes.timers.children[0].children[1].textContent,'장로')
 assert.equal(value(nodes.timers.children[1]),'05:58')
 for(let i=1;i<=5;i++){
  packet={score,hud,replay:true,cue:{label:'REPLAY',age:5,id:2*i}}
  await ctx.refresh()
  assert.equal(nodes.live.hidden,true)
  assert.equal(nodes.badge.hidden,false)
  assert.equal(nodes.timers.hidden,false)
  assert.equal(value(nodes.timers.children[0]),'03:18')
  assert.equal(value(nodes.obj0.children[0]),6)
  packet={score,hud,replay:false,cue:{label:'LIVE',age:5,id:2*i+1}}
  await ctx.refresh()
  assert.equal(nodes.badge.hidden,false)
  onCover()
  assert.equal(nodes.badge.hidden,true)
  assert.equal(nodes.live.hidden,false)
  assert.equal(nodes.feed.children.length,0)
 }
 hud.feed.push({kind:'용',side:1,at:82})
 hud.partial=['towers']
 await ctx.refresh()
 assert.equal(nodes.feed.children.length,1)
 assert.equal(value(nodes.feed.children[0]),'레드팀 드래곤 처치')
 assert.equal(value(nodes.obj0.children[0]),6)
 assert.equal(nodes.obj0.children[2].children.length,4)
 hud.vision={grubs:90,herald:89,baron:389,dragon:107,kind:'Air'}
 await ctx.refresh()
 assert.deepEqual(nodes.timers.children.map(value),['01:47','01:30'])
 assert.equal(nodes.timers.children[0].children[1].textContent,'바람')
 for(const [kind,label] of Object.entries({Air:'바람',Earth:'대지',Fire:'화염',Water:'바다',Hextech:'마법공학',Chemtech:'화학공학',Elder:'장로'})){
  hud.vision={kind,centered:true,grubs:90,herald:89,baron:389}
  await ctx.refresh()
  assert.equal(nodes.timers.children[0].children[1].textContent,label)
  assert.equal(value(nodes.timers.children[0]),'생성됨')
 }
 hud.vision={grubs:90,herald:89,baron:389,dragon:107,kind:'Air'}
 delete hud.vision.grubs
 delete hud.vision.kind
 await ctx.refresh()
 assert.equal(nodes.timers.children.length,2)
 assert.equal(nodes.timers.children[1].children[1].textContent,'협곡의 전령')
 assert.equal(value(nodes.timers.children[1]),'01:29')
 delete hud.vision.herald
 hud.vision.pit='herald'
 await ctx.refresh()
 assert.equal(value(nodes.timers.children[1]),'—')
 hud.vision.pit='baron'
 await ctx.refresh()
 assert.equal(nodes.timers.children[1].children[1].textContent,'내셔 남작')
 assert.equal(value(nodes.timers.children[1]),'06:29')
 assert.equal(nodes.timers.children[0].children[1].textContent,'용')
 packet={score,hud:null,replay:false}
 await ctx.refresh()
 assert.equal(value(nodes.obj1.children[0]),'—')
 assert.equal(nodes.obj0.children[2].children.length,0)
 packet={score:null,hud:null,replay:true}
 await ctx.refresh()
 assert.equal(nodes.brand.hidden,true)
 assert.equal(nodes.timers.hidden,true)
 assert.equal(nodes.badge.hidden,false)
 packet={score:null,hud:null,replay:false,syncTimers:{}}
 await ctx.refresh()
 assert.equal(nodes.timers.hidden,false)
 assert.deepEqual(nodes.timers.children.map(value),['—','—'])
 packet.syncTimers={'용':15,'바론':915}
 await ctx.refresh()
 assert.deepEqual(nodes.timers.children.map(value),['00:15','15:15'])
 packet={score,hud:{feed:[{at:82,kind:'용',element:'Fire',side:null}]},replay:false}
 await ctx.refresh()
 assert.equal(value(nodes.feed.children[0]),'화염의 드래곤 처치')
 assert.equal(nodes.feed.children[0].className.trim(),'event')
 packet.hud.feed[0].side=0
 packet.hud.feed[0].element='Air'
 await ctx.refresh()
 assert.equal(value(nodes.feed.children[0]),'블루팀 바람의 드래곤 처치')
 assert.equal(nodes.main.hidden,false)
 packet=null
 await ctx.refresh()
 assert.equal(nodes.live.hidden,true)
 assert.equal(nodes.badge.hidden,true)
 const sample={champ:'아리',icon:'Ahri',items:[3157,3089,1001,1002,1003,1004,1005],kda:'7/1/2',cs:180}
 ctx.comparison({teams:[[sample,sample,sample],[sample]],points:[],compact:false})
 assert.equal(nodes.comparePanel.children[0].children[0].children.length,4)
 ctx.comparison({teams:[[],[sample]],points:[],compact:true})
 assert.equal(nodes.comparePanel.children[0].children[1].children.length,2)
 ctx.comparison({teams:[Array(5).fill(sample),Array(5).fill(sample)],points:[],compact:true})
 const grid=nodes.comparePanel.children[0]
 assert.equal(grid.children.length,2)
 assert.equal(grid.children[0].children.length,6)
 assert.equal(grid.children[1].children[5].children[1].textContent,'7/1/2')
 assert.equal(grid.children[0].children[1].children[3].children.length,7)
 ctx.comparison(null)
 assert.equal(nodes.comparePanel.hidden,true)
 ctx.alerts([],true)
 const animations=[]
 ctx.window={matchMedia:()=>({matches:false})}
 Element.prototype.animate=function(frames,options){
  const animation={frames,options}
  animations.push(animation)
  return animation
 }
 const firstKill={at:100,kind:'처치',victim:'A'}
 const secondKill={at:101,kind:'처치',victim:'B'}
 ctx.alerts([firstKill])
 const firstRow=nodes.feed.children[0]
 ctx.alerts([firstKill,secondKill])
 const secondRow=nodes.feed.children[1]
 assert.equal(nodes.feed.children[0],firstRow)
 assert.equal(animations.length,2)
 assert.equal(secondRow.style['--rank'],'0')
 assert.equal(firstRow.style['--rank'],'1')
 assert.equal(animations[1].frames[0].translate,'0 .95rem')
 ctx.alerts([secondKill,firstKill])
 assert.equal(animations.length,2)
 ctx.alerts([secondKill])
 assert.equal(secondRow.style['--rank'],'0')
 assert.equal(animations.length,3)
 const delayed={recentEvents:[{kill:true,at:100,killer:'아리',victim:'A',side:0}]}
 const oldPanel=nodes.trend.children
 ctx.delayed=delayed
 vm.runInNewContext('latestStats=[{clock:105},delayed,null,false];paintLatestStats()',ctx)
 assert.equal(nodes.trend.children,oldPanel)
 animations[2].onfinish()
 assert.equal(nodes.feed.children[0],secondRow)
 assert.equal(nodes.trend.children[1].children[0].children[1].textContent,'아리')
 ctx.alerts([],true)
 assert.equal(nodes.feed.children.length,0)
 delete Element.prototype.animate
 const recent={recentEvents:[{at:0,text:'포탑 파괴'},{at:300,text:'미래'}],
  recentItems:[3078,3004,3078].map(item=>({at:10,side:0,champion:'아리',item}))}
 const slide=t=>ctx.trendSlide(t,recent,[{title:'CS'},{title:'레벨'}])
 assert.equal(slide(29).latest[0].items.length,2)
 assert.equal(slide(30).title,'CS')
 assert.equal(slide(38).latest.length,2)
 assert.equal(slide(32).title,'CS')
 assert.equal(slide(33).latest.length,2)
 assert.equal(slide(60).title,'레벨')
 assert.equal(slide(63).latest.length,2)
 assert.equal(slide(250).latest.length,2)
 assert.equal(slide(305).latest.length,3)
 assert.equal(ctx.trendSlide(0,{},[]).latest.length,0)
 const estimate={estimatedGold:[12000,11500]}
 ctx.drawStats({clock:30},estimate,null,false)
 assert.match(nodes.trend.children[0].textContent,/추정/)
 for(const source of [{manualGold:[80,11000,11000]},{gold:[12000,12000]}]){
  ctx.drawStats({clock:30},{...estimate,...source},null,false)
  assert.match(nodes.trend.children[0].textContent,/팀 골드 차이/)
 }
 ctx.drawStats({clock:30},estimate,null,true)
 assert(nodes.trend.hidden)
 ctx.paintTimers({용:0})
 assert.equal(value(nodes.timers.children[0]),'생성됨')
 ctx.paintTimers({용:null})
 assert.equal(value(nodes.timers.children[0]),'—')
 ctx.paintTimers({장로:1})
 assert.equal(value(nodes.timers.children[0]),'00:01')
 for(const [side,color] of [[0,'blue'],[1,'red'],[null,'']]){
  const row=ctx.recentRow({at:1472,kill:true,side,killer:'아리',victim:'가렌'})
  assert.equal(row.className,'recentRow killRow '+color)
  assert.equal(row.children[0].textContent,'24:32')
  assert.equal(row.children[1].textContent,'아리')
  assert.match(row.children[2].innerHTML,/currentColor/)
  assert.equal(row.children[3].textContent,'가렌')
 }
 for(const [side,label,color] of [[0,'블루 ','blue'],[1,'레드 ','red'],[null,'','']]){
  const text=side===1?'미드 2차 포탑 파괴':'포탑 파괴'
  const row=ctx.recentRow({at:87,turret:true,side,text})
  assert.equal(row.className,'recentRow turretRow '+color)
  assert.equal(row.children[1].textContent,label+text)
 }
 ctx.itemGuide()
 assert.equal(nodes.purchases.children.length,10)
 assert.equal(nodes.purchases.children[2].textContent,'MID')
 assert.equal(nodes.purchases.children[8].textContent,'AD')
 console.log('Match HUD, missing fields and 5 replay cycles OK')
})()
