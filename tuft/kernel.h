// Single source for native C++ and NVRTC. Float32 ABI. Each worker owns a
// complete link result. No reductions by atomics or race-dependent truncation.
#pragma once
#ifdef __CUDACC__
#define TK __device__ __forceinline__
#else
#define TK inline
#endif
namespace tuft {
struct Vec {float x,y,z;};
TK Vec add(Vec a,Vec b){return {a.x+b.x,a.y+b.y,a.z+b.z};}
TK Vec sub(Vec a,Vec b){return {a.x-b.x,a.y-b.y,a.z-b.z};}
TK Vec mul(Vec a,float t){return {a.x*t,a.y*t,a.z*t};}
TK float dot(Vec a,Vec b){return a.x*b.x+a.y*b.y+a.z*b.z;}
TK float clip(float v){return fmaxf(0.f,fminf(1.f,v));}
TK Vec unit(Vec v){return mul(v,1.f/sqrtf(fmaxf(1.e-12f,dot(v,v))));}
// One worker walks the torque chain of one bristle. Store hinge j for
// all hairs contiguously so simultaneous reads along a warp coalesce.
struct Bend {
    Vec edge,contact,force,xaxis,yaxis,tangent;
    float compliance,bend,wet;
};
struct State {Vec angle,velocity;};
TK Vec crossv(Vec a,Vec b){
    return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};
}
TK Vec limit(Vec v,float cap){
    return mul(v,fminf(1.f,cap/fmaxf(sqrtf(dot(v,v)),1.e-9f)));
}
TK void integrate(int i,int n,const Bend* nodes,State* angles,float dt,float roll){
    Vec moment={},force=nodes[i].force;
    for(int j=23;j>=1;j--){
        int id=j*n+i;
        const auto& a=nodes[id];
        State& s=angles[id];
        force=add(force,a.contact);
        moment=add(moment,crossv(a.edge,force));
        Vec target=mul({dot(moment,a.xaxis),dot(moment,a.yaxis),dot(moment,a.tangent)},a.compliance);
        target.z=target.z*1.6f-roll*.00014f;
        float hz=88.f+79.f*a.bend,damp=4.f+6.f*clip(a.wet);
        Vec v=add(s.velocity,mul(sub(limit(target,.27f),s.angle),dt*hz*hz));
        s.velocity=limit(mul(v,1.f/(1+dt*hz*damp+dt*dt*hz*hz)),18);
        s.angle=limit(add(s.angle,mul(s.velocity,dt)),.31f);
        force=add(force,a.force);
    }
}
#ifdef __CUDACC__
extern "C" __global__ void rods(int n,const Bend* nodes,State* angles,float dt,float roll){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i<n)integrate(i,n,nodes,angles,dt,roll);
}
#endif
struct Link {
    Vec start,edge,prev,oldEdge;
    float radius,dr,film,wet;
};
struct Box {Vec mid,extent;};
struct Grid {Vec low,reach;float step,dt,cohesion;int nx,ny,nz,count;};
struct Result {
    Vec left,right;
    int partner,contacts,bridges,swept;
    float strength,largest;
};
TK int cell(float x,int n){return x<=0?0:(x>=float(n-1)?n-1:int(x));}
TK Vec at(Vec p,Vec q,float t){return add(p,mul(sub(q,p),t));}
struct Hit {float t,u,gap;Vec normal;};
TK Hit closest(const Link& a,const Link& b,float phase){
    Vec p=at(a.prev,a.start,phase),q=at(b.prev,b.start,phase);
    Vec r=at(a.oldEdge,a.edge,phase),s=at(b.oldEdge,b.edge,phase);
    Vec w=sub(p,q);
    float A=fmaxf(dot(r,r),1.e-10f),B=dot(r,s),C=fmaxf(dot(s,s),1.e-10f);
    float D=dot(r,w),E=dot(s,w),det=A*C-B*B;
    float t=det>1.e-8f?clip((B*E-C*D)/det):.5f;
    float u=clip((B*t+E)/C);
    t=clip((B*u-D)/A);u=clip((B*t+E)/C);
    Vec n=add(w,sub(mul(r,t),mul(s,u)));
    float length=sqrtf(dot(n,n));
    return {t,u,length-a.radius-a.dr*t-b.radius-b.dr*u,
            length>1.e-6f?mul(n,1.f/length):Vec{1,0,0}};
}
TK Vec displacement(const Link &a,float t){
    return add(sub(a.start,a.prev),mul(sub(a.edge,a.oldEdge),t));
}
// Canonical pair order makes equal and opposite reactions reproducible.
TK void interact(const Link& a,const Link& b,float sign,int other,const Grid& g,Result& out){
    float wet=sqrtf(a.wet*b.wet);
    float reach=fminf(.16f,(a.film+b.film)*1.25f);
    Hit h=closest(a,b,1.f);
    float overlap=fmaxf(0.f,-h.gap);
    Vec rel=sub(displacement(a,h.t),displacement(b,h.u));
    // Bound relative movement even when the current closest pair is stationary.
    float speed=0;
    for(int i=0;i<2;i++)for(int j=0;j<2;j++){
        Vec v=sub(displacement(a,float(i)),displacement(b,float(j)));
        speed=fmaxf(speed,dot(v,v));
    }
    speed=sqrtf(speed);
    if(h.gap>reach&&h.gap>speed+.002f)return;
    if(speed>fminf(.10f,.65f*fminf(a.radius+a.dr,b.radius+b.dr))){
        Hit before=closest(a,b,0.f);
        if(before.gap>0.f){
            float t=0.f;
            for(int k=0;k<8;k++){
                if(before.gap<.0001f){
                    Vec slip=sub(displacement(a,before.t),displacement(b,before.u));
                    float penetration=dot(slip,before.normal)*(1-t);
                    if(penetration<h.gap){h=before;h.gap=penetration;rel=slip;out.swept++;}
                    break;
                }
                t+=before.gap/fmaxf(speed,1.e-7f);
                if(t>=1.f)break;
                before=closest(a,b,t);
            }
        }
    }
    if(h.gap>reach)return;
    float approach=dot(rel,h.normal);
    float load=h.gap<0?fminf(.15f,-.092f*h.gap+.000032f*fmaxf(0.f,-approach)/g.dt):0;
    float cap=clip(1.f-fmaxf(0.f,h.gap)/fmaxf(.00001f,reach))*wet*g.cohesion;
    if(load<=0&&cap<=0)return;
    // Approximate liquid bridge line force 2 pi r gamma with gamma=.032 N/m.
    float pull=(.05026548f/24.f)*fminf(a.radius+h.t*a.dr,b.radius+h.u*b.dr)*cap;
    Vec tangent=sub(rel,mul(h.normal,approach));
    float viscous=fminf((.00006f+.00022f*wet)/g.dt,
         (load*(.46f-.29f*wet)+.37f*pull)/sqrtf(1.e-12f+dot(tangent,tangent)));
    Vec force=mul(sub(mul(h.normal,load-pull),mul(tangent,viscous)),sign);
    float x=sign>0?h.t:h.u;
    out.left=add(out.left,mul(force,1.f-x));out.right=add(out.right,mul(force,x));
    out.contacts+=load>0;out.bridges+=pull>0;
    out.largest=fmaxf(out.largest,overlap);
    float conductance=clip(1.f-fmaxf(0.f,h.gap)/fmaxf(.00001f,reach))*
                       fmaxf(a.wet,b.wet)*g.cohesion;
    if(conductance>out.strength){out.strength=conductance;out.partner=other;}
}
TK Result gather(int i,Grid g,const Link* links,const Box* boxes,const int *offset,const int *order){
    Result out={};out.partner=-1;
    Box a=boxes[i];
    Vec p=mul(sub(a.mid,g.low),g.step),e=mul(add(g.reach,a.extent),g.step);
    int x0=cell(p.x-e.x,g.nx),x1=cell(p.x+e.x,g.nx);
    int y0=cell(p.y-e.y,g.ny),y1=cell(p.y+e.y,g.ny);
    int z0=cell(p.z-e.z,g.nz),z1=cell(p.z+e.z,g.nz);
    for(int z=z0;z<=z1;++z)for(int y=y0;y<=y1;++y){
        int row=(z*g.ny+y)*g.nx;
        for(int j=offset[row+x0];j<offset[row+x1+1];++j){
            int k=order[j];
            if(k/24==i/24)continue;
            Box b=boxes[k];
            Vec sep=sub(a.mid,b.mid),r=add(a.extent,b.extent);
            if(fabsf(sep.x)>r.x||fabsf(sep.y)>r.y||fabsf(sep.z)>r.z)continue;
            if(i<k)interact(links[i],links[k],1,k,g,out);
            else interact(links[k],links[i],-1,k,g,out);
        }
    }
    return out;
}
#ifdef __CUDACC__
extern "C" __global__ void contacts(Grid g,const Link* nodes,const Box* bounds,
                                    const int* offset,const int* order,Result* out){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i<g.count)out[i]=gather(i,g,nodes,bounds,offset,order);
}
#endif
}
#undef TK
