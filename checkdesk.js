const fs=require('fs'),assert=require('assert');
const doc=fs.readFileSync('desk.html','utf8').split('<script>')[1].split('</script>')[0],elm={};
const context={createImageData:(n,m)=>({data:new Uint8Array(n*m*4)}),putImageData(){},beginPath(){},moveTo(){},lineTo(){},stroke(){}};
function el(){return {value:'',style:{},getContext:()=>context,width:900,append(){},classList:{add(){},remove(){}},setPointerCapture(){},hasPointerCapture:()=>true,getBoundingClientRect:()=>({left:0,top:0,width:900}),selectedIndex:0}}
const document={getElementById:id=>elm[id]??=(el()),createElement:el,querySelectorAll:()=>[]};
for(let [k,v] of Object.entries({water:1,paint:'oil',left:'#c84921',right:'#ffe6ab',blend:20})) document.getElementById(k).value=v;
const url='http://127.0.0.1:8220',fetch=(path,opts={})=>global.fetch(url+path,{...opts,headers:{...opts.headers,origin:url}});
const confirm=()=>true;
eval(doc.replace("draw('sample');","")+ `
(async()=>{
await draw('sample');console.log($('status').textContent);assert.equal($('status').textContent,'9 strokes');
await draw('new');assert.equal($('status').textContent,'0 strokes');
async function settle(){while(busy)await new Promise(r=>setTimeout(r,50));console.log($('status').textContent)}
function stroke(y){const e={clientX:130,clientY:y,button:0};cv.onpointerdown(e);cv.onpointermove({...e,clientX:710});cv.onpointerup(e)}
stroke(200);await settle();assert.equal($('status').textContent,'1 strokes');const saved=pixels.data.slice();assert(recipe().includes("medium 0.64 0.12 0.58 0.78"));
$('preset').selectedIndex=3;$('preset').onchange();stroke(212);await settle();assert.notDeepEqual(saved,pixels.data);
$('undo').onclick();await settle();assert.deepEqual(saved,pixels.data);
$('redo').onclick();await settle();assert.equal($('status').textContent,'2 strokes');
$('dry').onclick();await settle();assert(recipe().endsWith('rest 400\\n'));
await draw('cat');assert.equal($('status').textContent,'637 strokes');console.log('Oil cat loaded');
$('paint').value='watercolor';await $('paint').onchange();await settle();
assert(recipe().includes('Last light'));assert(recipe().startsWith('paint watercolor'));
await draw('sample');
for(const name of ['acrylic','gouache','watercolor','oil']){
 $('paint').value=name;await $('paint').onchange();await settle();
 assert.equal($('status').textContent,'9 strokes');
 assert(recipe().startsWith('paint '+name))
}
console.log('Four media loaded')
})()`)
