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
