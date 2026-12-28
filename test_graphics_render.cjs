const fs=require('fs'),vm=require('vm'),assert=require('assert');
const script=fs.readFileSync(__dirname+'/graphics.html','utf8').split('<script>')[1].split('</script>')[0];
class Elem{
 constructor(){this.children=[];this.hidden=true;this.classList={add:()=>{}};this.textContent=''}
 append(...children){this.children.push(...children)}
 replaceChildren(...children){this.children=children}
 get text(){return [this.textContent,...this.children.map(c=>c.text)].join(' ')}
}
for(const [screen,expected] of Object.entries({waiting:'TEAM ALPHA',roster:'PLAYER B5',bracket:'TEAM 14',casters:'CASTER B',result:'TEAM ALPHA 승리',mvp:'PLAYER A3',transition:''})){
 const els=new Map(),doc={body:new Elem(),createElement:()=>new Elem(),querySelector:key=>{if(!els.has(key))els.set(key,new Elem());return els.get(key)}};
 vm.runInNewContext(script,{document:doc,location:{search:'?demo=1&screen='+screen},URLSearchParams,Date,setInterval:()=>{},setTimeout:()=>{}});
 if(screen==='transition')assert.equal(els.get('.transition').hidden,false);
 else{assert(els.get('#content').text.includes(expected),screen);assert.equal(els.get('.demo').hidden,false)}
 console.log(screen+' OK');
}
{
 const ctx={document:{querySelector:()=>new Elem()},location:{search:'?screen=waiting'},URLSearchParams,Date}
 vm.runInNewContext(script.slice(0,script.indexOf("if(screen==='transition')")),ctx)
 const countdown={status:'running',server_at:100,target_at:162,visible:true,label:'경기 시작까지'}
 const view=t=>ctx.waitingView({countdown},t)
 assert.equal(view(0)[2],'01:02')
 assert.equal(view(4)[2],'00:58')
 assert.equal(view(4)[3],true)
 assert.equal(view(10)[0],'경기 준비 중입니다')
 countdown.target_at=103
 assert.equal(view(4)[0],'잠시 후 경기가 시작됩니다')
 countdown.status='paused'
 countdown.remaining_seconds=44
 assert.equal(view(5)[2],'00:44')
 countdown.status='delayed'
 assert.equal(view(0)[0],'경기 준비 중입니다')
 countdown.visible=false
 assert.equal(view(0)[2],'')
 console.log('Waiting clock OK')
}
;(async()=>{
 let now=0,online=true,refresh,tick
 const els=new Map()
 const doc={createElement:()=>new Elem(),querySelector:key=>{if(!els.has(key))els.set(key,new Elem());return els.get(key)}}
 const data={teams:[{name:'A'},{name:'B'}],stage:'FINAL',countdown:{
  status:'running',visible:true,server_at:100,target_at:155,label:'경기 시작까지'}}
 const ctx={document:doc,location:{search:'?screen=waiting'},URLSearchParams,Date,AbortSignal,
  performance:{now:()=>now},setInterval:fn=>{tick=fn},setTimeout:fn=>{refresh=fn},
  fetch:async url=>({ok:online&&url==='/waiting-state',json:async()=>data})}
 vm.runInNewContext(script,ctx)
 await new Promise(resolve=>setImmediate(resolve))
 const screen=()=>els.get('#content').text
 assert(screen().includes('00:55'))
 online=false
 await refresh()
 now=2000
 tick()
 assert(screen().includes('00:53'))
 now=10001
 tick()
 assert(screen().includes('경기 준비 중입니다'))
 online=true
 data.countdown.server_at=111
 await refresh()
 assert(screen().includes('00:44'))
 console.log('Offline and reconnect OK')
})().catch(err=>{console.error(err);process.exitCode=1})

{
 const out=new Elem()
 const ctx={document:{querySelector:s=>s==='#content'?out:new Elem(),createElement:()=>new Elem()},
            location:{search:'?screen=result'},URLSearchParams,Date}
 vm.runInNewContext(script.slice(0,script.indexOf("if(screen==='transition')")),ctx)
 const player={name:'아리',kills:1,deaths:1,assists:0,damage:1100,gold:550}
 const result={winner:0,kills:[1,1],clock:100,stats:[[player],[{...player}]]}
 const d={result,teams:[{name:'A'},{name:'B'}]}
 ctx.render(d)
 assert.match(out.text,/팀 골드 550/)
 result.stats[1][0].damage=null
 ctx.render(d)
 assert(!out.text.includes('팀 골드'))
 assert(out.text.includes('A 승리'))
}
