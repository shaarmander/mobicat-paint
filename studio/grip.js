// Articulated painting end effector. Anatomical coordinates are in mm.
// The wrist is the origin. +Y goes to the knuckles, +Z out of the back plate.
import * as T from 'three';
const v=(...a)=>new T.Vector3(...a), unit=(...a)=>v(...a).normalize();
const X=v(1,0,0),Y=v(0,1,0),Z=v(0,0,1);
const U=2.32, grip=v(-33,108,-55);
const along=unit(-.41,-.69,.60),over=along.clone().cross(X).normalize();
const side=over.clone().cross(along);
const handLocal=new T.Matrix4().makeBasis(side,over,along).transpose();
const rad=Math.PI/180;
const shapes=[
  {root:[-27,26,-10],bones:[45,33,24],r:[10,9.2,8.3],angle:210,at:13,end:[.29,.95,-.14],pole:[-.6,0,-1]},
  {root:[-29,88,0],bones:[41,24,17],r:[8,7.4,6.6],angle:90,at:0,end:[-.14,-.93,-.42],pole:[0,1,0]},
  {root:[-9,94,0],bones:[46,27,19],r:[8.4,7.6,6.9],angle:-16,at:-9,end:[-.61,-.77,.18],pole:[.05,1,0]},
  {root:[11,89,0],bones:[42,26,18],r:[7.7,7.1,6.4],rest:[4,89,-53],end:[-.25,-.94,.17],pole:[0,1,0]},
  {root:[30,79,-3],bones:[34,19,16],r:[7,6.3,5.5],rest:[24,79,-44],end:[-.12,-.96,.2],pole:[0,1,0]}
];

function projectNormal(normal,direction){
  return normal.clone().addScaledVector(direction,-normal.dot(direction)).normalize()
}
function orient(node,forward,back){
  const y=forward.clone().normalize(),z=projectNormal(back,y);
  node.quaternion.setFromRotationMatrix(new T.Matrix4().makeBasis(y.clone().cross(z),y,z));
}
export function pose(tool,load,lift=0,state=null){
  const force=Math.min(1,Math.max(0,load)),fine=tool==='liner'||tool==='round';
  const height=(fine?174:tool==='knife'?222:202)+force*3+(state?state[2]*U:0);
  const bend=force*.07+(tool==='knife'?.065:0);
  const fold=new T.Quaternion().setFromAxisAngle(Y,bend);
  const pivot=v(1,26,0);
  const chains=shapes.map((q,i)=>{
    const [a,b,c]=q.bones;
    const start=v(...q.root),axis=v(...q.end).normalize();
    let pad,end;
    if(q.rest){
      start.sub(pivot).applyQuaternion(fold).add(pivot);
      // The free fingers curl back away from the bristle end on lift.
      end=v(...q.rest).add(v(1,-2,3).multiplyScalar(force+lift*.07)).sub(pivot).applyQuaternion(fold).add(pivot);
      pad=unit(0,.45,1);
      axis.applyQuaternion(fold);
    }else{
      // Solve the three contact positions on the tapered handle. Rotate the
      // distal bones around their targets as the palm closes.
      const angle=rad*(q.angle+(i===0?-1.1:1.15)*force);
      const radius=(16-6*(height+q.at*U-58)/417)/U;
      const normal=side.clone().multiplyScalar(Math.cos(angle)).addScaledVector(over,Math.sin(angle));
      end=grip.clone().addScaledVector(along,q.at).addScaledVector(normal,radius+q.r[2]-(state?Math.min(.21,state[5+i]/22):.07*force));
      pad=normal.multiplyScalar(-1);
      axis.applyAxisAngle(X,(force-.45)*(i===0?.07:.045));
    }
    // Intersect two link spheres in a pole-defined plane, keeping the three
    // lengths fixed while the fingertips maintain their seats.
    const distal=end.clone().addScaledVector(axis,-c);
    const ray=distal.clone().sub(start),d=ray.length();ray.normalize();
    if(d>a+b+1e-5||d<Math.abs(a-b))throw Error('Grip outside joint reach');
    const s=(d*d+a*a-b*b)/(2*d);
    const middle=start.clone().addScaledVector(ray,s)
      .addScaledVector(projectNormal(v(...q.pole),ray),Math.sqrt(Math.max(0,a*a-s*s)));
    return {points:[start,middle,distal,end],pad,r:q.r};
  });
  return {height,fold,pivot,chains}
}

export function mountHand(hand,{group,mat,cyl,box,oval}){
  const porcelain=mat(0xe5ebf5,{shininess:56,specular:0x596071});
  const frost=mat(0xb5c0ce,{shininess:34,specular:0x465869});
  const core=mat(0x202732,{shininess:23,specular:0x283138});
  const rubber=mat(0x191d23,{shininess:5,specular:0x07090b});
  const hinge=mat(0x495462,{shininess:31,specular:0x485263});
  const steel=mat(0x8793a0,{shininess:60,specular:0x9297a1});
  const ice=mat(0xbdeaff,{emissive:0x4387aa});
  const plates=group(hand);
  plates.scale.setScalar(U);plates.quaternion.setFromRotationMatrix(handLocal);
  const palm=group(plates);palm.position.copy(grip).negate();
  function stud(g,at,r){
    const head=cyl(g,at,at.clone().addScaledVector(Z,.48),r,r,steel,12);
    cyl(g,at.clone().addScaledVector(Z,.48),at.clone().addScaledVector(Z,.54),.47*r,.47*r,core,6);
    return head
  }
  function spindle(g,r,h){
    const pin=(a,b,w,m)=>cyl(g,v(a,0,0),v(b,0,0),w,w,m,20);
    pin(-h,h,r,hinge);
    for(const sign of [-1,1]){
      pin(sign*h,sign*(h+.43),r*.75,core);
      pin(sign*(h+.43),sign*(h+.9),r*.56,steel);
      pin(sign*(h+.9),sign*(h+.96),r*.24,rubber);
    }
  }
  // Narrow hinged wing follows the last two fingers.
  const pivot=group(palm),wing=group(pivot);
  const dorsal=(p,x,w,length)=>{
    box(p,v(x,50,-3),[w,length,24],core,9);
    box(p,v(x,42,9.4),[w-2,42,10.4],porcelain,4.6);
    box(p,v(x,72,9.9),[w-2,15,9.2],porcelain,3.6);
    box(p,v(x,83,6),[w-1,5.5,10],frost,2.1);
    for(const y of [27,57,72])stud(p,v(x+Math.sign(x)*(w/2-7.5),y,14.65),1.65);
    box(p,v(x,59,-15),[w-8,31,5],rubber,2.3);
  };
  dorsal(palm,-18.5,39,80);dorsal(wing,20,36,72);
  cyl(palm,v(1.5,18,7),v(1.5,83,7),2.3,2.3,steel);
  for(let j=0;j<3;j++)cyl(palm,v(1.5,26+j*19,7),v(1.5,35+j*19,7),3,3,hinge);
  box(palm,v(0,16,6.8),[44,10,10],frost,3.5);
  oval(palm,v(-22,36,-9),[16,24,13],hinge);
  oval(palm,v(0,0,0),[23,22,20],core);
  const wrist=group(palm);spindle(wrist,16,21);
  const arm=group(palm);
  const drum=(s,t,a,b,m)=>cyl(arm,v(0,s,0),v(0,t,0),a,b,m,36);
  drum(-56,-9,23,18,core);
  drum(-28,-16,25,25,hinge);drum(-31,-28,27,27,steel);
  drum(-40,-33,27,27,rubber);
  drum(-250,-39,42,25,core);
  // Paired curved shells over a continuous dark forearm. The gaps expose
  // the long seam, wrist seals and service channel.
  for(const sign of [-1,1]){
    for(const [s,t,a,b,m] of [[-211,-42,43,29,porcelain],[-231,-214,44,43,frost]]){
      const shell=new T.CylinderGeometry(b,a,t-s,30,1,false,sign>0?-1.49:Math.PI-1.49,2.98);
      const part=new T.Mesh(shell,m);part.castShadow=part.receiveShadow=true;
      part.position.y=(s+t)/2;part.scale.z=.93;arm.add(part);
    }
  }
  for(let j=0;j<3;j++)drum(-246+j*4,-244+j*4,42,42,hinge);
  drum(-282,-245,35,38,core);drum(-940,-282,48,38,porcelain);
  const strip=group(arm);strip.position.set(0,-120,33);strip.rotation.x=-.077;
  box(strip,v(),[12,54,3],core,1.45);
  box(strip,v(0,12,1.5),[4,18,1.2],ice,.57);
  for(let i=0;i<3;i++)box(strip,v(0,-i*6-4,1.5),[4,2.4,1.2],i===0?ice:hinge,.48);
  for(const x of [-1,1])for(const y of [-59,-196]){
    const r=29+(-42-y)*14/169;
    stud(arm,v(x*r*.56,y,r*.77),2.2);
  }
  const joints=shapes.map((q,d)=>q.r.map((r,i)=>{
    const link=group(palm),L=q.bones[i];
    if(!i)oval(link,v(),[r*1.1,r*1.14,r*1.08],hinge);
    else spindle(link,r*.95,r*.92);
    const edge=i<2?q.r[i+1]*.86:0;
    const start=r*.91,end=L-edge;
    cyl(link,v(),v(0,L,0),r*.79,r*.74,core,16);
    if(i===2){
      // Cap and pad share a contact center, with a rounded toe at the end.
      box(link,v(0,(start+L)*.5,r*.33),[r*1.84,L-start+r*.55,r*1.36],porcelain,r*.64);
      oval(link,v(0,L-.16*r,r*.32),[r*.92,r*.78,r*.70],porcelain);
      oval(link,v(0,L,-r*.08),[r*.94,r,r*.92],rubber);
    }else{
      box(link,v(0,(start+end)/2,r*.17),[r*2,end-start,r*1.82],porcelain,Math.min(r*.69,(end-start)/2-.02));
      box(link,v(0,(start+end)/2,-r*.79),[r*1.32,(end-start)*.87,r*.48],rubber,r*.21);
      if(!i)stud(link,v(0,(start+end)/2,r*1.08),r*.195);
    }
    return link;
  }));
  return function articulate(kind,load,lift,roll,phase,state=null){
    const {height,fold,pivot:center,chains}=pose(kind,load,lift,state);
    hand.position.z=height;
    hand.rotation.z=.49+.07*Math.sin(phase*.8)+.002*roll;
    pivot.position.copy(center);pivot.quaternion.copy(fold);wing.position.copy(center).negate();
    for(let d=0;d<chains.length;d++){
      const {points,pad}=chains[d];
      for(let i=0;i<3;i++){
        const child=joints[d][i],toward=points[i+1].clone().sub(points[i]);
        child.position.copy(points[i]);
        const back=pad.clone().negate();
        if(i<2){
          const next=points[i+2].clone().sub(points[i+1]);
          back.copy(next).negate();
        }
        orient(child,toward,back)
      }
    }
    const local=palm.getWorldQuaternion(new T.Quaternion()).invert();
    const dir=unit(-1,.29-.09*Math.cos(phase*.42),-.24-.08*load).applyQuaternion(local);
    orient(arm,dir,Z);wrist.quaternion.copy(arm.quaternion);
  }
}

// Coordinates of joint centers in the tool frame for offline checks.
export function axes(tool,load,lift,state=null){
  const {chains,height}=pose(tool,load,lift,state);
  return chains.map(({points,r})=>({
    points:points.map(p=>{
      const q=p.clone().sub(grip).applyMatrix4(handLocal).multiplyScalar(U);
      q.z+=height;
      return q
    }),
    radii:r.map(x=>U*x)
  }));
}
