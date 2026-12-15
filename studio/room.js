import {mountHand} from './grip.js';
import * as T from 'three';
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js';
import {RoundedBoxGeometry} from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
const data=JSON.parse(document.getElementById('take').textContent), strokes=data.patches, N=strokes.length;
const $=id=>document.getElementById(id), film=location.search.includes('film');
const V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z),Z=V(0,0,1),Y=V(0,1,0);
const clamp=x=>Math.max(0,Math.min(1,x)),ease=x=>clamp(x)**2*(3-2*clamp(x)),lerp=(a,b,t)=>a+(b-a)*t;
if(data.title){
 document.title=data.title+' · Mobicat Paint';
 document.querySelector('header b').textContent=data.title.replace('-', ' ');
 document.querySelector('header span').textContent='Mobicat Paint  /  12';
}
let seed=67;function rng(){seed=seed*16807%2147483647;return seed/2147483647}
const world=new T.Scene(),cam=new T.PerspectiveCamera(31,1,3,9800);
world.background=new T.Color(0x30221e);
const gl=new T.WebGLRenderer({canvas:$('stage'),antialias:true,preserveDrawingBuffer:film});
gl.outputColorSpace=T.SRGBColorSpace;
gl.shadowMap.enabled=true;gl.shadowMap.type=T.PCFShadowMap;
const orbit=new OrbitControls(cam,gl.domElement);
orbit.minDistance=90;orbit.maxDistance=4400;orbit.maxPolarAngle=2.70;
orbit.target.set(73,0,0);
const sun=new T.DirectionalLight(0xffefd9,2.13);
sun.position.set(-540,630,1250);sun.castShadow=true;
sun.shadow.mapSize.set(film?1024:1536,film?1024:1536);
Object.assign(sun.shadow.camera,{top:910,bottom:-910,left:-1170,right:1170,near:30,far:3100});
sun.shadow.bias=-.00052;sun.shadow.normalBias=.98;sun.shadow.radius=3;
world.add(sun,new T.HemisphereLight(0xfff8ef,0xb8c7df,1.53));
const rim=new T.DirectionalLight(0xbedcff,.77);rim.position.set(1030,550,270);world.add(rim);
function mat(color,extra={}){return new T.MeshPhongMaterial({color,shininess:24,specular:0x161518,...extra})}
const metal=mat(0xa39f92,{shininess:70,specular:0xb9b5b1}),gold=mat(0xb9813a,{shininess:55,specular:0xad8a51}),
  dark=mat(0x232c31),teal=mat(0x165358),ox=mat(0x87342b),cut=mat(0x905431);
function mesh(g,m,p=world,cast=true){
 const o=new T.Mesh(g,m);o.castShadow=cast;o.receiveShadow=true;p.add(o);return o
}
function box(p,pos,size,m,r=0){
 const o=mesh(r?new RoundedBoxGeometry(...size,2,r):new T.BoxGeometry(...size),m,p);o.position.copy(pos);return o
}
const sphere=new T.SphereGeometry(1,22,15);
function oval(p,pos,size,m){let o=mesh(sphere,m,p);o.position.copy(pos);o.scale.set(...size);return o}
function cyl(p,a,b,r,R,m,n=24){
 const d=b.clone().sub(a),o=mesh(new T.CylinderGeometry(R,r,d.length(),n),m,p);
 o.position.lerpVectors(a,b,.5);o.quaternion.setFromUnitVectors(Y,d.normalize());return o
}
function group(p=world){let g=new T.Group();p.add(g);return g}
function canvas(w,h){let c=document.createElement('canvas');c.width=w;c.height=h;return c}
function map(c){
 let t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;t.anisotropy=2;return t
}
function texture(s){return new Promise((ok,no)=>{let i=new Image;i.onload=()=>ok(i);i.onerror=no;i.src='data:image/webp;base64,'+s})}
function surface(p,x,y,z,w,h,m){
 const o=mesh(new T.PlaneGeometry(w,h),m,p,false);o.position.set(x,y,z);return o
}
function wood(base){
 let c=canvas(1500,800),d=c.getContext('2d');
 d.fillStyle=base;d.fillRect(0,0,1500,800);
 for(let j=0;j<3600;j++){
   const y=rng()*812,t=rng();
   d.lineWidth=rng()*1.7;d.strokeStyle=rng()<.52?'rgba(40,19,12,.22)':'rgba(184,137,95,.080)';
   d.beginPath();d.moveTo(-10,y);
   d.bezierCurveTo(330,y+Math.sin(y*.013)*9,940,y+t*8+10*Math.cos(y*.023),1510,y-3+t*8);d.stroke()
 }
 let tex=map(c);tex.wrapS=tex.wrapT=T.RepeatWrapping;return tex
}
const walnut=wood('#53362b');walnut.repeat.set(2,3);
const table=surface(world,0,0,-49,4400,3800,mat(0xffffff,{map:walnut,shininess:7}));
const linen=mat(0xd1be98);
box(world,V(0,0,-26),[1002,1002,43],linen,5);
const tile=canvas(data.side,data.side),ctx=tile.getContext('2d',{willReadFrequently:true});
const pic=map(tile);pic.generateMipmaps=false;pic.minFilter=T.LinearFilter;
const relief=canvas(data.side,data.side),height=relief.getContext('2d',{willReadFrequently:true});
const depthMap=map(relief);depthMap.colorSpace=T.NoColorSpace;
depthMap.generateMipmaps=false;depthMap.minFilter=T.LinearFilter;
const paint=mat(0xfafafa,{map:pic,specular:0x141312,shininess:33,
     displacementMap:depthMap,displacementScale:1.53,bumpMap:depthMap,bumpScale:1.05});
const ground=surface(world,0,0,0,1000,1000,paint);
const stamp={value:V(-2000,-2000,0)};
// Penetration-scale bow under the animated contact. Physics output is
// recorded in scene units; the painting lives on a real subdivided mesh.
ground.geometry.dispose();ground.geometry=new T.PlaneGeometry(1000,1000,172,172);
paint.onBeforeCompile=s=>{
 s.uniforms.contact=stamp;
 s.vertexShader='uniform vec3 contact;\n'+s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n vec2 d=position.xy-contact.xy; transformed.z-=contact.z*exp(-dot(d,d)/max(20.,contact.z*3200.));')
};
const palettes=group();palettes.position.set(776,-124,-43);palettes.rotation.z=-.16;
const traywood=mat(0xffffff,{map:wood('#ad7546')});
box(palettes,V(0,0,8),[431,742,27],traywood,14);
const porcelain=mat(0xece1c4);
box(palettes,V(0,34,25),[376,623,16],porcelain,8);
const slab=canvas(384,384),sl=slab.getContext('2d'),stone=map(slab);
function clearSlab(){sl.fillStyle='#cabbad';sl.fillRect(0,0,384,384)}
clearSlab();
surface(palettes,0,-4,33.5,352,352,mat(0xffffff,{map:stone}));
const tools=[],wells=[];
let piles=[0x132f53,0x356689,0x9c3630,0xf18522,0xfac76f,0xffedbd];
if(data.wells)piles=data.wells.map(c=>parseInt(c,16));
piles.forEach((col,i)=>{
 const g=group(palettes);wells.push(g);g.position.set(-133+134*(i%3),i<3?253:-225,34);
 let m=mat(col,{shininess:23,specular:0x5c5350});
 for(let k=0;k<5;k++){
    let o=oval(g,V(k*6-9,13*Math.cos(k*2),5),[29+rng()*12,20,5+rng()*10],m);
    o.rotation.z=rng()*3;
 }
});
let cup=group();cup.position.set(681,405,-48);
cyl(cup,V(),V(0,0,132),69,87,metal,50);
cyl(cup,V(0,0,131),V(0,0,134),82,82,mat(0x312719),48);
for(let j=0;j<3;j++){
 let o=mesh(new T.TorusGeometry(86-j*2,3.1,8,48),gold,cup);o.position.z=132-j*11;
}
for(let j=0;j<5;j++){
 let g=group(cup);tools.push(g);g.position.z=135;g.rotation.x=-.42+j*.21;g.rotation.y=-.26+j*.17;
 cyl(g,V(0,0,-70),V(0,0,201),9,15,[dark,teal,ox][j%3]);
 cyl(g,V(0,0,201),V(0,0,270),16,14,gold);
 cyl(g,V(0,0,270),V(0,0,335),14,3,cut);
}
const clothBoard=group();clothBoard.position.set(710,-661,-40);clothBoard.rotation.z=.08;
for(let j=0;j<3;j++)box(clothBoard,V(0,j-3,j*8),[346-j*8,294-j*6,15],mat(0xd3c1a5),7);
const swab=canvas(384,384),wipe=swab.getContext('2d'),ragMap=map(swab);
surface(clothBoard,0,0,24,279,279,mat(0xffffff,{map:ragMap,shininess:3}));
for(let x of [-149,147,154])box(clothBoard,V(x,0,24),[3,275,1.2],mat(0x91452c));
let stain;
function wipeKnife(t){
    wipe.fillStyle='#cabcad';wipe.fillRect(0,0,384,384);
    const pts=data.wipe.path,u=t<.5?2*t:2*t-1,j=t<.5?0:1,a=pts[j],b=pts[j+1];
    const x=lerp(a[0],b[0],u),y=lerp(a[1],b[1],u);
    if(t>0){
        const r=t<1?Math.ceil(x*384/140):384;
        wipe.drawImage(stain,0,0,r,384,0,0,r,384)
    }
    ragMap.needsUpdate=true;
    const d=V(b[0]-a[0],a[1]-b[1],0).normalize().applyQuaternion(clothBoard.quaternion);
    const point=clothBoard.localToWorld(V((x-70)*279/140,(70-y)*279/140,25));
    return [point,d,lerp(a[2],b[2],u)*1.99]
}
const towel=group();towel.position.set(-721,36,-38);towel.rotation.z=.12;
for(let k=0;k<4;k++)box(towel,V(k*5,k*4,k*14),[282,723,22],mat(0xb5a186),10);
for(let x of [-99,93,105])box(towel,V(x,10,55),[5,700,1.5],mat(0x544335));
for(let j=0;j<3;j++){
 const g=group(towel);tools.push(g);g.position.set(-63+j*75,-250,71);
 g.rotation.z=.07*(j-1);
 cyl(g,V(),V(0,470,0),6,12,[teal,ox,dark][j]);
 cyl(g,V(0,470,0),V(0,535,0),14,15+j*2,metal);
 cyl(g,V(0,535,0),V(0,594,0),15+j*2,j*5,cut);
}
const rig=group(),handle=group(rig),hand=group(rig);
function hoop(z,r,h,m){return cyl(handle,V(0,0,z),V(0,0,z+h),r,r,m)}
const stick=cyl(handle,V(0,0,58),V(0,0,475),16,10,teal,32);
oval(handle,V(0,0,475),[10,10,11],gold);
for(let z of [81,89,224,229,408,443,447])hoop(z,16.1-z*.012,3,gold);
const socket=cyl(handle,V(),V(0,0,78),23,16,metal,32);
hoop(78,17,5,cut);
const blade=group(rig);let steel=box(blade,V(0,0,-45),[53,4,92],metal,2);
const pad=box(rig,V(0,0,-34),[65,45,56],mat(0xbfaf9d),17);
const articulate=mountHand(hand,{group,mat,cyl,box,oval});
// One dynamic tube mesh. Each guide carries several fine display filaments.
const strands=150,links=9,sides=5,NV=strands*(links+1)*sides;
const geom=new T.BufferGeometry(),pts=new Float32Array(NV*3),col=new Float32Array(NV*3),nor=new Float32Array(NV*3),faces=[];
const roots=[];
for(let j=0;j<strands;j++){
 const r=Math.sqrt((j+.3)/strands),a=j*2.399963;
 roots.push([Math.sin(a)*r,Math.cos(a)*r,rng()-.5,rng()-.5]);
 for(let k=0;k<links;k++)for(let t=0;t<sides;t++){
    let a=(j*(links+1)+k)*sides,b=a+(t+1)%sides;
    a+=t;faces.push(a,a+sides,b,b,a+sides,b+sides)
 }
}
for(const [key,a] of [['position',pts],['normal',nor],['color',col]])geom.setAttribute(key,new T.BufferAttribute(a,3));
geom.setIndex(faces);
const hairs=mesh(geom,mat(0xffffff,{vertexColors:true,side:T.DoubleSide,shininess:27}));
hairs.frustumCulled=false;
function positionBrush(evt,tip,dir,width,lift,load,drag,t,base=0,lanes=null){
 const kind=evt.tool,knife=kind==='knife',rag=kind==='cloth',big=kind==='flat'||knife;
 const wmax=Math.max(...evt.p.map(k=>k[2]));
 let size=Math.max(4.5,Math.min(118,wmax)),sw=(big?.45:.34)*size;
 let bend=(14+.14*size)*load+drag;
 const state=evt.dynamics;
 const shaft=V(.78+.12*Math.sin(t)+(state?state[4]:0),-.46+.14*dir.y,1.05+.28*load).normalize();
 if(state)shaft.applyAxisAngle(Z,state[3]*.23);
 const focus=tip.clone().add(V(0,0,lift));
 let axisX=V(-dir.y,dir.x,0);
 if(axisX.y<0)axisX.negate();
 const across=axisX.clone().addScaledVector(shaft,-axisX.dot(shaft)).normalize();
 const v=V().crossVectors(shaft,across).normalize();
 const root=focus.clone().addScaledVector(shaft,(rag?62:knife?92:78+size*.41)*(1-.19*load))
              .addScaledVector(dir,bend);
 root.z=Math.max(base+sw*.69+21,root.z);
 rig.visible=true;handle.visible=true;rig.position.copy(root);rig.quaternion.setFromUnitVectors(Z,shaft);
 handle.rotation.z=Math.atan2(across.clone().applyQuaternion(rig.quaternion.clone().invert()).y,
                               across.clone().applyQuaternion(rig.quaternion.clone().invert()).x);
 socket.scale.set(Math.max(.73,sw/22),1,big?.56:.87);
 stick.material=kind==='liner'?ox:kind==='round'?dark:teal;
 blade.visible=knife;pad.visible=rag;hairs.visible=!knife&&!rag;
 articulate(kind,load,lift,evt.roll,t,state);
 if(knife||rag){
    const obj=knife?blade:pad;
    const local=rig.worldToLocal(focus.clone()),len=local.length();
    if(knife){
       steel.position.z=-len*.5;steel.scale.set(Math.max(.47,width/53),1,len/92);
       blade.quaternion.setFromUnitVectors(V(0,0,-1),local.normalize());
    }else{pad.position.copy(local.multiplyScalar(.5));pad.scale.set(Math.max(.3,width/65),.85,len/56)}
    return;
 }
 const ink=new T.Color('#'+evt.ink),horn=new T.Color('#b66c35'),baseInk=new T.Color('#d6a569');
 const radial=kind==='liner'?.39:big?.11:.26;
 const radius=Math.max(.52,Math.min(5,(big?.031:.047)*size));
 let n=0;
 for(const [x,y,z,jitter] of roots){
    let r=Math.sqrt(x*x+y*y);
    const j=Math.min(63,Math.floor(32*(x+1)));
    const [spread,force,delay]=lanes?lanes[j]:[0,1,drag];
    const end=focus.clone().addScaledVector(axisX,(x+spread)*.5*width)
                        .addScaledVector(dir,y*radial*width-delay+drag);
    const start=root.clone().addScaledVector(across,sw*x).addScaledVector(v,y*radial*size);
    const trim=(kind==='liner'?22:big?2:13)*r*r;
    end.z+=radius+.09+Math.max(0,trim-17*load*Math.sqrt(force)+2*z);
    const c1=start.clone().addScaledVector(shaft,-.44*root.distanceTo(focus));
    const c2=end.clone().addScaledVector(dir,bend*.78+.55*(delay-drag)).addScaledVector(shaft,21*(1-load)+5);
    const paintStart=.46+.3*z;
    for(let k=0;k<=links;k++){
        const f=k/links,g=1-f;
        let x0=start.x*g**3+3*c1.x*f*g*g+3*c2.x*f*f*g+end.x*f**3;
        let y0=start.y*g**3+3*c1.y*f*g*g+3*c2.y*f*f*g+end.y*f**3;
        let r0=radius*(1-.35*f+.17*jitter);
        let z0=Math.max(base+r0,start.z*g**3+3*c1.z*f*g*g+3*c2.z*f*f*g+end.z*f**3);
        const tint=baseInk.clone().lerp(horn,.4+.48*jitter).lerp(ink,ease((f-paintStart)*4)).multiplyScalar(.86+.4*z);
        for(let s=0;s<sides;s++){
            const a=6.283185*s/sides,C=Math.cos(a),D=Math.sin(a);
            const nx=C*across.x+D*v.x,ny=C*across.y+D*v.y,nz=C*across.z+D*v.z;
            pts[n]=x0+r0*nx;nor[n]=nx;col[n++]=tint.r;
            pts[n]=y0+r0*ny;nor[n]=ny;col[n++]=tint.g;
            pts[n]=z0+r0*nz;nor[n]=nz;col[n++]=tint.b;
        }
    }
 }
 for(let key in geom.attributes)geom.attributes[key].needsUpdate=true;
}
let stored=-1,finish=null,heights=null,palette=null;
const cache=new Map();
async function crop(i){
 if(!cache.has(i))cache.set(i,texture(strokes[i].film));
 if(cache.size>32)cache.delete(cache.keys().next().value);
 return cache.get(i)
}
function reset(){
 ctx.fillStyle='#cabcad';ctx.fillRect(0,0,data.side,data.side);stored=-1;
 height.fillStyle='#000';height.fillRect(0,0,data.side,data.side);depthMap.needsUpdate=true
}
reset();
// Timing within a replay mark. Flights include explicit park, wipe,
// pickup and palette contacts. Fast-forward still commits every crop.
function interpolate(rows,t){
 let j=1;while(j<rows.length-1&&rows[j][0]<t)j++;
 const a=rows[j-1],b=rows[j],u=clamp((t-a[0])/Math.max(.00001,b[0]-a[0]));
 return a.map((x,k)=>typeof x==='number'?lerp(x,b[k],u):x)
}
// Station occupancy follows the same travel event as the hand. The
// first three tools are stored flat, the remaining four in the pot.
const slots={liner:5,round:6,filbert:7,flat:0,fan:1,knife:2,cloth:3};
function station(tool,ink=null,loading=0){
 if(!data.title)return;
 const selected=slots[tool];
 tools.forEach((obj,n)=>obj.visible=n!==selected);
 wells.forEach(g=>g.scale.z=1);
 if(ink&&loading>0){
   let well=wells.reduce((a,b)=>a.position.distanceTo(ink)<b.position.distanceTo(ink)?a:b);
   well.scale.z=1-.26*loading
 }
}
function elapsed(at,seconds){
 if(at>=N)return N;
 const i=Math.floor(at),f=at-i,ev=strokes[i];
 const travel=ev.robot.travel.at(-1)[0],d=Math.max(.04,ev.t);
 const time=(f<.24?f*travel/.24:travel+(f-.24)*d/.76)+seconds;
 if(time>=travel+d)return elapsed(i+1,time-travel-d);
 return i+(time<travel?.24*time/travel:.24+.76*(time-travel)/d)
}
function travel(e,i,t){
 const route=e.robot.travel,end=route[route.length-1][0],time=t*end;
 const sample=interpolate(route,time);
 const prev=i?strokes[i-1]:e;
 const take=route.find(row=>row[4]==='take');
 const park=route.find(row=>row[4]==='park');
 const empty=park&&take&&time>park[0]&&time<take[0];
 const evt=take&&time<take[0]?prev:e;
 const [,x,y,z]=sample;
 const load=route.find(r=>r[4]==='load');
 const near=load?clamp(1-Math.abs(load[0]-time)*5):0;
 const wipe=route.filter(r=>r[4]==='wipe');
 const wiping=wipe.length===2&&time>=wipe[0][0]&&time<=wipe[1][0];
 const tip=V(x,y,z);
 station(empty?null:evt.tool,palettes.worldToLocal(tip.clone()),near);
 if(wiping)wipeKnife((time-wipe[0][0])/(wipe[1][0]-wipe[0][0]));
 const width=Math.max(...evt.p.map(k=>k[2]));
 let dir=V(1,.07,0).normalize();
 const from=prev.p,to=e.p;
 const orientation=(p,q)=>V(q[0]-p[0],p[1]-q[1],0).normalize();
 if(t<.24)dir=orientation(from[from.length-2],from[from.length-1]).lerp(dir,ease(t/.24)).normalize();
 if(t>.76)dir.lerp(orientation(to[0],to[1]),ease((t-.76)/.24)).normalize();
 let w=.52*width;
 if(t<.25)w=lerp(from[from.length-1][2],w,ease(t*4));
 if(t>.75)w=lerp(w,to[0][2],ease((t-.75)*4));
 stamp.value.set(0,0,0);
 const lift=12*(1-Math.max(near,wiping?1:0));
 positionBrush(evt,tip,dir,w,lift,wiping?.54:near*.72,0,i+t*.24,tip.z);
 if(empty){handle.visible=blade.visible=pad.visible=hairs.visible=false}
}
let preview=null;
async function replay(at){
 let i=Math.min(N-1,Math.floor(at)),f=at-i;
 if(preview){ctx.putImageData(preview.raw,preview.x,preview.y);height.putImageData(preview.hmap,preview.x,preview.y);preview=null}
 if(at>=N){
    station(null);
    height.drawImage(heights,0,0);depthMap.needsUpdate=true;ctx.drawImage(finish,0,0);pic.needsUpdate=true;stored=N;rig.visible=false;hairs.visible=false;
    stamp.value.set(0,0,0);return
 }
 if(i<=stored)reset();
 for(let j=stored+1;j<i;j++){
    const im=await crop(j),[x,y,w,h]=strokes[j].b;
    height.drawImage(im,0,h*2,w,h,x,y,w,h);ctx.drawImage(im,0,0,w,h,x,y,w,h);stored=j
 }
 let e=strokes[i],p=e.p,im=await crop(i),[x,y,w,h]=e.b;
 if(e.robot){
    if(f<.24){
        pic.needsUpdate=true;depthMap.needsUpdate=true;
        travel(e,i,f/.24);return
    }
    station(e.tool);
    f=(f-.24)/.76;
    e={...e,dynamics:interpolate(e.robot.force,f)};
 }
 const raw=ctx.getImageData(x,y,w,h);
 const hmap=height.getImageData(x,y,w,h);
 preview={x,y,raw,hmap};
 height.drawImage(im,0,h*2,w,h,x,y,w,h);
 const reliefNow=height.getImageData(x,y,w,h);
 ctx.drawImage(im,0,h,w,h,x,y,w,h);
 let mask=ctx.getImageData(x,y,w,h);
 ctx.drawImage(im,0,0,w,h,x,y,w,h);
 let now=ctx.getImageData(x,y,w,h);
 for(let n=0;n<mask.data.length;n+=4)if(mask.data[n]>f*255){
    reliefNow.data[n]=reliefNow.data[n+1]=reliefNow.data[n+2]=hmap.data[n];
    now.data[n]=raw.data[n];now.data[n+1]=raw.data[n+1];now.data[n+2]=raw.data[n+2]
 }
 ctx.putImageData(now,x,y);pic.needsUpdate=true;
 height.putImageData(reliefNow,x,y);depthMap.needsUpdate=true;
 let j=1;while(j<p.length-1&&p[j][6]<f)j++;
 let a=p[j-1],b=p[j],t=clamp((f-a[6])/(b[6]-a[6]));
 let k=a.map((n,q)=>lerp(n,b[q],t));
 const tip=V(k[0]-500,500-k[1],.15),dir=V(b[0]-a[0],a[1]-b[1],0).normalize();
 let push=clamp(k[2]/Math.max(...p.map(z=>z[2]))*e.force);
 if(e.dynamics)push=clamp(e.dynamics[1]/.696);
 if(e.dynamics)push*=ease(f/.045)*ease((1-f)/.05);
 // 64 actual guide histories. The small fan of 3D filaments within
 // each lane is decorative. Each follows its own transverse guide.
 const memory=e.memory??=atob(e.lanes);
 const lanes=Array.from({length:64},(_,n)=>{
     const i=((j-1)*64+n)*3;
     const get=d=>lerp(memory.charCodeAt(i+d),memory.charCodeAt(i+192+d),t);
     return [(get(0)-128)/700,get(1)/128,(get(2)-64)/18];
 });
 const ix=Math.floor(k[0]*data.side/1000)-x,iy=Math.floor(k[1]*data.side/1000)-y;
 const under=ix>=0&&ix<w&&iy>=0&&iy<h?reliefNow.data[(iy*w+ix)*4]*paint.displacementScale/255:0;
 const peak=e.bow*clamp(push/Math.max(.001,e.force));
 stamp.value.set(tip.x,tip.y,peak);
 const lift=12*(1-ease(f/.047)+ease((f-.951)/.049));
 tip.z=under-peak+.15;
 positionBrush(e,tip,dir,k[2],lift,push,k[5],i+f,under-peak,lanes);
}
function camera(x,y,size,az,tilt,hidden=0,z=0){
 const a=az*Math.PI/180,b=tilt*Math.PI/180;
 orbit.target.set(x,y,z);
 const d=size/(2*Math.tan(cam.fov*Math.PI/360));
 cam.up.set(0,1,0);
 cam.position.set(x+d*Math.sin(a)*Math.sin(b),y-d*Math.cos(a)*Math.sin(b),z+d*Math.cos(b));
 cam.lookAt(orbit.target)
}
function resize(){
 let w=film?window.innerWidth:gl.domElement.clientWidth,h=film?window.innerHeight:gl.domElement.clientHeight;
 gl.setPixelRatio(film?1:Math.min(window.devicePixelRatio,1.6));gl.setSize(w,h,false);
 cam.aspect=w/h;cam.updateProjectionMatrix()
}
let slabs=[],inMix=false;
function stagePalette(t){
 if(!inMix){reset();pic.needsUpdate=true;preview=null;stamp.value.set(0,0,0);inMix=true}
 rig.visible=true;hairs.visible=false;
 const [at,d,width]=wipeKnife(clamp(t-3));
 if(t>=3&&t<4){
    sl.drawImage(slabs[2],0,0);stone.needsUpdate=true;
    positionBrush({p:data.wipe.path,roll:0,tool:'knife',ink:data.wipe.tint},
                  at,d,width,0,.8,0,t,at.z);return
 }
 if(t>=4)t--;
 const n=Math.min(4,Math.floor(t)),f=t-n,e=data.steps[n];
 let pts=e.path;
 let a=pts[f<.5?0:1],b=pts[f<.5?1:2],u=f<.5?f*2:f*2-1;
 const x=lerp(a[0],b[0],u),y=lerp(a[1],b[1],u);
 if(n>0)sl.drawImage(slabs[n-1],0,0);
 else {sl.fillStyle='#cabbad';sl.fillRect(0,0,384,384)}
 sl.save();sl.beginPath();
 for(let i=0;i<=48;i++){
    const v=i/48*f*2,j=Math.min(1,Math.floor(v));
    const x=lerp(pts[j][0],pts[j+1][0],v-j)*384/140;
    const y=lerp(pts[j][1],pts[j+1][1],v-j)*384/140;
    sl.moveTo(x+60,y);sl.arc(x,y,60,0,Math.PI*2)
 }
 sl.clip();sl.drawImage(slabs[n],0,0);sl.restore();stone.needsUpdate=true;
 const point=palettes.localToWorld(V((x-70)*352/140,-(y-70)*352/140-4,34));
 const dir=V(b[0]-a[0],a[1]-b[1],0).normalize().applyQuaternion(palettes.quaternion);
 positionBrush({p:pts,roll:0,tool:e.tool,ink:e.tint},point,dir,lerp(a[2],b[2],u)*2.5,0,.68,0,t,point.z);
}
// Track a point between the ferrule and the knuckles in world space.
function track(size,az,tilt){
 const p=hand.localToWorld(V(42,4,-15));
 camera(p.x,p.y,size,az,tilt,0,p.z-53)
}
let gripView=false,lockView=false;
function closeUp(value){
 gripView=value;lockView=value;
 $('grip').setAttribute('aria-pressed',value);
 if(!value)camera(190,-56,Math.max(1680,1880/cam.aspect),-10,27);
 dirty=true
}
const status=$('count'),slide=$('seek');let pos=0,busy=false,play=false,dirty=false;
async function render(at,c=null,pal=null){
 if(at<0)pal=at+6;
 if(pal!==null){stagePalette(pal)}
 else {
    if(inMix){wipeKnife(1);sl.drawImage(palette,0,0);stone.needsUpdate=true;inMix=false}
    await replay(at)
 }
 if(c){if(c[0]===null)track(...c.slice(2));else camera(...c);if(c[5]){stamp.value.z=0;rig.visible=false;hairs.visible=false}}
 if(!film && gripView){
    if(at>=N)closeUp(false);
    else if(lockView){
        track(Math.max(715,700/cam.aspect),-9,25);lockView=false;
    }else{
        // Follow the three-point hold while preserving the user's orbit.
        const p=hand.localToWorld(V(42,4,-15));p.z-=53;
        cam.position.add(p.clone().sub(orbit.target));orbit.target.copy(p)
    }
 }
 gl.render(world,cam);
 if(!film){
    status.textContent=at<0?'Palette':Math.min(N,1+Math.floor(at))+' / '+N;
    slide.value=at;$('label').textContent=at<0?(at< -3?'knife':at< -2?'wipe':'filbert'):at>=N?'Finished oil':data.title&&at%1<.24?'Travel':strokes[Math.floor(at)].tool;
 }
}
function toggle(){play=!play;$('run').textContent=play?'Pause':'Play';if(play&&pos>=N)pos=data.title?0:-6;dirty=true}
async function init(){
 resize();stain=await texture(data.cloth);wipeKnife(1);heights=await texture(data.relief);slabs=await Promise.all(data.slabs.map(texture));finish=await texture(data.finish);palette=await texture(data.palette);
 sl.drawImage(palette,0,0,384,384);stone.needsUpdate=true;
 window.shoot=async(at,c,pal)=>{await render(at,c,pal);return gl.domElement.toDataURL('image/jpeg',.962).split(',')[1]};
 let enhanced=false;
 $('texture').onclick=()=>{
     enhanced=!enhanced;
     paint.displacementScale=1.53*(enhanced?7:1);
     paint.bumpScale=enhanced?5.4:1.05;
     sun.position.set(enhanced?-1100:-540,630,enhanced?458:1250);
     sun.shadow.camera.updateProjectionMatrix();
     $('texture').textContent=enhanced?'Relief ×7':'Relief ×1';
     $('texture').setAttribute('aria-pressed',enhanced);
     dirty=true;
 };
 window.relight=on=>{if(Boolean(on)!==enhanced)$('texture').onclick()};
 if(film){window.ready=true;return}
 slide.min=data.title?0:-6;slide.max=N;pos=N;
 slide.oninput=()=>{if(play)toggle();pos=+slide.value;dirty=true};
 if(data.title)$('speed').add(new Option('Clock','clock'));
 $('run').onclick=toggle;
 $('back').onclick=()=>{pos=data.title?0:-6;dirty=true};
 $('home').onclick=()=>closeUp(false);
 $('grip').onclick=()=>{
     if(play)toggle();
     if(!gripView&&pos>=N)pos=Math.max(0,N-18+.46);
     closeUp(!gripView)
 };
 $('home').onclick();
 orbit.addEventListener('change',()=>dirty=true);
 window.onresize=()=>{resize();dirty=true};
 let last=0;
 async function frame(t){
    let dt=Math.min(.095,(t-last)*.001);last=t;
    if(play){pos=$('speed').value==='clock'?elapsed(pos,dt):Math.min(N,pos+dt*(gripView?Math.min(.45,Number($('speed').value)):pos<0?Math.min(1,Number($('speed').value)):Number($('speed').value)));if(pos>=N)toggle();dirty=true}
    if(dirty&&!busy){dirty=false;busy=true;await render(pos);busy=false}
    requestAnimationFrame(frame)
 }
 requestAnimationFrame(frame);window.ready=true
}
init().catch(e=>{console.error(e);$('label').textContent=e.message});
