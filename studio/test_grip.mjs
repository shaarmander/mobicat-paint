import assert from 'node:assert/strict';
import {axes} from './grip.js';

// Work in quarter-millimeter drawing units. Use round pad envelopes and
// straight center lines. This checks joint motion and the grip, not mesh SDFs.
const names=['flat','filbert','round','liner','fan','knife','cloth'];
const reference=axes('liner',0,0);
const distances=(p)=>p.slice(1).map((q,i)=>q.distanceTo(p[i]));
const shaft=z=>16-6*(z-58)/417;
let worstGap=0,deepest=0,minSpan=Infinity,count=0;
for(const tool of names){
  for(let k=0;k<=40;k++){
    for(const lift of [0,6,12]){
      const fingers=axes(tool,k/40,lift);
      for(let i=0;i<fingers.length;i++){
        const {points,radii}=fingers[i];
        const lengths=distances(points);
        const expected=distances(reference[i].points);
        for(let j=0;j<3;j++)assert(Math.abs(lengths[j]-expected[j])<1e-7);
        const tip=points[3];
        const gap=Math.hypot(tip.x,tip.y)-shaft(tip.z)-radii[2];
        if(i<3){
          assert(Math.abs(gap+.07*2.32*k/40)<1e-6);
          worstGap=Math.max(worstGap,gap);
        }
        for(let j=i+1;j<fingers.length;j++){
          const {points:p,radii:r}=fingers[j];
          minSpan=Math.min(minSpan,p[3].distanceTo(tip)-r[2]-radii[2]);
        }
        for(let j=0;j<3;j++){
          for(let n=0;n<=20;n++){
            const p=points[j].clone().lerp(points[j+1],n/20);
            deepest=Math.max(deepest,shaft(p.z)+radii[j]-Math.hypot(p.x,p.y))
          }
        }
      }
      count++
    }
  }
}
console.log({count,worstGap,deepest,minSpan});
assert(minSpan>0);
assert(deepest<.5);
// Recorded grip samples use mm of axial slip and independent pad forces.
let motorCases=0;
for(const tool of names)for(const slip of [0,.75,4])for(const f of [.2,1.4,3.8]){
  const state=[0,.6,slip,0,.01,f,f*.82,f*1.12];
  const fingers=axes(tool,.85,0,state);
  for(let i=0;i<3;i++){
    const {points,radii}=fingers[i],p=points[3];
    const gap=Math.hypot(p.x,p.y)-shaft(p.z)-radii[2];
    assert(Math.abs(gap+Math.min(.21,state[5+i]/22)*2.32)<1e-6)
  }
  motorCases++
}
console.log({motorCases})
