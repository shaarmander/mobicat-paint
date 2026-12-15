// One source for the CPU reference and the sm_120 studio kernels. The studio
// board supports both guide columns and a reduced packed contact model.
// World lengths in drawing units (one unit = 0.25 mm), film heights in um.
#pragma once
#ifdef __CUDACC__
#define F __device__ __forceinline__
#else
#define F inline
#endif
namespace studio {
constexpr int B=9, L=3, G=64, S=16;
enum Tool { LINER, ROUND, FILBERT, FLAT, FAN, KNIFE, CLOTH };
struct Oil {float h,k[B];};
struct Cell {
    Oil layer[L];
    float tooth,dent,structure,cure,stamp,pressure,dx,dy;
    float skin,binder,drytime,scattering,stiffness,threshold;
};
struct Knot {float x,y,w,t,ux,uy;};
struct Guide {float off,pressure,drag,speed;};
struct Pixel {float r,g,b,h,phase,bow,laid,taken,recovered[B];};
struct Cmd {
    int side,x,y,w,h,count,tool,seed;
    float pitch,clock,load,force,grain,grab,body,yield,drag,set,turn,width,cap,opacity;
    float k[B],other[B],profile[G];
    int hairs,quality;
    float half,gauge,longest,binder,drytime,scattering;
};
struct Bin {int lo,hi;};
F float sat(float a){return fminf(1.f,fmaxf(0.f,a));}
F float sq(float a){return a*a;}
F float lerp(float a,float b,float t){return a+t*(b-a);}
F float noise(int i,int seed){
    unsigned x=unsigned(i)*747796405u+unsigned(seed)*2891336453u;
    x^=x>>16;x*=0x7feb352du;x^=x>>15;x*=0x846ca68bu;x^=x>>16;
    return (x>>8)*(1.f/16777216.f);
}
F float depth(const Cell& c){return c.layer[0].h+c.layer[1].h+c.layer[2].h;}
F void add(Oil &a,const float* k,float h){
    if(h<=0)return;
    float part=h/(a.h+h);
    for(int b=0;b<B;b++)a.k[b]=lerp(a.k[b],k[b],part);
    a.h+=h;
}
F void move(Oil& from,Oil& to,float v){
    v=fminf(fmaxf(0,v),from.h);
    add(to,from.k,v);
    from.h-=v;
}
F void mix(Oil& a,Oil& b,float v){
    v=fminf(fminf(a.h,b.h)*.44f,v);
    if(v<=0)return;
    for(int k=0;k<B;k++){
        float d=(a.k[k]-b.k[k])*v;
        a.k[k]-=d/a.h;b.k[k]+=d/b.h;
    }
}
// Effective stress response. Yield Pa, rate 1/s, n < 1. Structure breaks
// down under the applied shear and rebuilds while the mark rests.
F float fluid(float stress,float yield,float body,float lambda){
    float u=fmaxf(0.f,stress-yield*(.3f+.7f*lambda));
    float rate=powf(u/(2+11*body),1.f/.61f);
    return rate/(rate+22);
}
F void prepare(Cell &a,float clock){
    float dt=fmaxf(0,clock-a.stamp);
    a.structure=1-(1-a.structure)*expf(-dt/3.2f);
    if(a.drytime>0){
        a.skin=1-(1-a.skin)*expf(-dt/a.drytime);
        a.cure=1-(1-a.cure)*expf(-dt/(9*a.drytime));
    }else a.cure=1-(1-a.cure)*expf(-dt/14400.f);
    a.stamp=clock;
}
// A damped generalized bend per guide, with a moving rest shape.
// All commands receive a fresh guide array; set is the slow residual bend.
F void predict(int i,Cmd c,const Knot* p,Guide* q){
    int j=i%G;
    float u=(2*j+1.f)/G-1,edge=fabsf(u),v=noise(j,c.seed)-.5f;
    float a=p->ux,b=p->uy,dx=0,speed=0,drag=c.set;
    float crown=c.tool==ROUND||c.tool==LINER?.61f:(c.tool==FILBERT?.34f:.07f);
    float cut=c.tool==FAN?(.21f+.83f*sq(sinf(15*u))):1;
    float stiff=c.tool>=KNIFE?1.f:.82f+.3f*noise(j+59,c.seed);
    for(int t=0;t<c.count;t++){
        Knot h=p[t];
        float bend=h.ux*b-h.uy*a;
        float press=sat(c.force*(.25f+.85f*h.w/c.width));
        float target=c.tool>=KNIFE?0.f:.21f*bend+.015f*v*press;
        speed=(speed+(target-dx)*.31f)*.60f;
        dx+=speed;
        float wanted=c.tool>=KNIFE?0.f:h.w*.034f*press/stiff;
        drag+=.42f*(wanted-drag);
        float trim=1-crown*sq(edge)+v*c.grain*.46f;
        float force=fmaxf(.025f,trim*cut*stiff)*(.72f+.28f*c.profile[j]);
        q[t*G+j]={u+dx,force,drag,speed};
        a=h.ux;b=h.uy;
    }
}
// Uniform ferrule bins. Alternating disjoint projections avoid atomic
// position writes. Wet velocity drag and an elastic minimum spacing.
F void constrain(int t,Guide* q,Cmd c){
    Guide* g=q+G*t;
    if(c.tool>=KNIFE)return;
    for(int it=0;it<8;it++)for(int j=it%2;j<G-1;j+=2){
        float delta=g[j+1].off-g[j].off;
        float correction=fmaxf(.0f,1.5f/G-delta)+.1f*c.body*(2.f/G-delta);
        float w=g[j].pressure/(g[j].pressure+g[j+1].pressure);
        g[j].off-=correction*(1-w);g[j+1].off+=correction*w;
        float slip=(g[j+1].drag-g[j].drag)*(.06f+.17f*c.body);
        g[j].drag+=slip;g[j+1].drag-=slip;
    }
}
F void bins(int id,const Knot* p,Bin* z,Cmd c){
    int cols=(c.w+S-1)/S;
    float x=(c.x+id%cols*S+S*.5f)*c.pitch,y=(c.y+id/cols*S+S*.5f)*c.pitch;
    int lo=c.count,hi=-1;
    for(int i=0;i<c.count-1;i++){
        Knot a=p[i],b=p[i+1];
        float r=.71f*fmaxf(a.w,b.w)+c.pitch*(S*.5f+2)+fabsf(c.set);
        if(fabsf((a.x+b.x)*.5f-x)>r+.5f*fabsf(a.x-b.x)||
           fabsf((a.y+b.y)*.5f-y)>r+.5f*fabsf(a.y-b.y))continue;
        if(i<lo)lo=i;
        hi=i;
    }
    z[id]={lo,hi};
}
#include "dense.h"
#include "volume.h"
F void put(int id,const Knot* p,const Guide* q,const Bin* z,Cell* grid,Pixel* out,Cmd c,const Line* lines){
    int x=id%c.w+c.x,y=id/c.w+c.y,idx=y*c.side+x;
    auto& a=grid[idx];
    Pixel& o=out[id];
    o={};o.phase=1;
    a.dx=a.dy=a.pressure=0;
    if(!a.tooth){
        float tooth=1.8f*sinf(.97f*x+.23f*cosf(.97f*y))+1.9f*cosf(.98f*y);
        a.tooth=5.f+tooth+1.5f*noise(idx,337);
        a.structure=1;
    }
    if(c.count<2)return;
    Bin tile=z[id%c.w/S+(id/c.w/S)*((c.w+S-1)/S)];
    if(tile.hi<tile.lo)return;
    float X=(x+.5f)*c.pitch,Y=(y+.5f)*c.pitch;
    float best=1e30f,lateral=0,f=0,rad=0;
    int i=-1;
    for(int k=tile.lo;k<=tile.hi;k++){
        Knot l=p[k],r=p[k+1];
        float u=r.x-l.x,v=r.y-l.y,ox=X-l.x,oy=Y-l.y;
        float len=sq(u)+sq(v)+1e-8f,t=sat((u*ox+v*oy)/len);
        float R=fmaxf(.45f*c.pitch,.5f*lerp(l.w,r.w,t));
        float d=(sq(ox-u*t)+sq(oy-v*t))/(R*R);
        if(d<best){i=k;best=d;lateral=(u*oy-v*ox)/sqrtf(len)/R;f=t;rad=R;}
    }
    if(i<0||best>1.5f)return;
    int lane=0;
    for(int n=G/2;n;n>>=1)if(lane+n<G&&q[i*G+lane+n].off<lateral)lane+=n;
    Guide a0=q[i*G+lane],b0=q[i*G+(lane+1<G?lane+1:lane)];
    float u=sat((lateral-a0.off)/fmaxf(1e-5f,b0.off-a0.off));
    float t=lerp(p[i].t,p[i+1].t,f);
    float shear=lerp(a0.drag,b0.drag,u);
    float pressure=lerp(a0.pressure,b0.pressure,u);
    if(c.hairs){
        float x1=sat(.5f+.5f*lateral)*(D-1.001f);
        int j=int(x1);
        const Line* v=lines+i*D+j;
        pressure=lerp(lerp(v->force,v[1].force,x1-j),lerp(v[D].force,v[D+1].force,x1-j),f);
        shear=lerp(lerp(v->lag,v[1].lag,x1-j),lerp(v[D].lag,v[D+1].lag,x1-j),f);
    }
    float shift=lerp(q[i*G].off,q[i*G+G-1].off,.5f);
    shift+=.20f*tanhf(c.set/rad)*cosf(c.turn*.01745329f)*(1-t);
    float rounded=sinf(c.turn*.01745329f);
    if(c.tool==FLAT||c.tool==KNIFE)best*=1+.55f*sq(rounded);
    float edge=sqrtf(fmaxf(0,best-2*shift*lateral+sq(shift)));
    float theta=lerp(p[i].ux,p[i+1].ux,f),phi=lerp(p[i].uy,p[i+1].uy,f);
    if((i==0&&f<.001f)||(i==c.count-2&&f>.999f)){
        float normal=(X-p[i+(f>.5f)].x)*theta+(Y-p[i+(f>.5f)].y)*phi+shear;
        float aspect=c.tool==KNIFE?8:(c.tool==FLAT?3.7f:1.34f);
        edge=sqrtf(sq(normal*aspect/rad)+sq(lateral-shift));
    }
    float lanePos=lane+u;
    float striation=lanePos*(.66f+.015f*c.width)+.73f*sinf(t*6+3*lateral)+.32f*c.seed;
    float flicker=lerp(noise(lane,c.seed),noise(lane+1,c.seed),u)-.5f;
    float filament=sinf(striation)+.6f*cosf(striation*2.435f);
    float grain=c.grain*(.15f*filament+.011f*(a.tooth-5)+.55f*flicker+.06f*(noise(idx,c.seed)-.5f));
    if(c.hairs)grain=c.grain*(.23f*(pressure-.8f)+.034f*(a.tooth-5)+.12f*flicker+.08f*(noise(idx,c.seed)-.5f));
    float mask=sat((1.f-edge+.13f*grain)*fminf(10.f,rad/c.pitch+1.1f));
    if(mask<=0)return;
    prepare(a,c.clock);
    float P=c.force*mask*pressure;
    float stress=24+101*P+47*c.grab;
    float old=c.quality?.62f*sat(depth(a)/26.f):0;
    float mobile=fluid(stress,lerp(c.yield,a.threshold,old),lerp(c.body,a.stiffness,old),a.structure)
               *(1-a.cure)*(1-a.skin);
    float drive=P*mobile;
    a.structure*=expf(-.72f*drive);
    a.dent=lerp(a.dent,.75f*c.force*mask,.28f);
    o.bow=-130*c.force*mask*(1.f-.64f*edge);
    o.phase=t;
    a.pressure=P;a.dx=theta*drive;a.dy=phi*drive;
    float h=depth(a);
    float amount=mask*c.load*(.98f-.27f*t)*fmaxf(0.f,1+grain)*(.32f+.68f*pressure);
    if(c.tool==KNIFE)amount*=.75f+3*sq(sat((lateral-.68f)*4));
    if(c.tool==CLOTH)amount=0;
    amount=fminf(c.cap,amount);
    // Remove the old surface in descending order, then bury the displaced
    // interface. All accumulators track actual volume before display.
    float remove=(c.tool==CLOTH?.65f:c.tool==KNIFE?.45f:.19f)*c.grab*mobile*mask*h;
    for(int j=2;j>=0&&remove>0;j--){
        float v=fminf(remove,a.layer[j].h);
        for(int b=0;b<B;b++)o.recovered[b]+=v*a.layer[j].k[b];
        o.taken+=v;a.layer[j].h-=v;remove-=v;
    }
    auto& top=a.layer[2];auto& mid=a.layer[1];
    float burial=1-expf(-amount/10.f);
    move(mid,a.layer[0],mid.h*burial);
    move(top,mid,top.h*burial);
    float k[B];
    float stripe=sat(.5f+.52f*lateral+.05f*filament);
    float variation=.74f*grain+c.grain*.105f*sinf(.58f*lanePos+2*t);
    for(int b=0;b<B;b++)k[b]=lerp(c.k[b],c.other[b],stripe)*expf(variation);
    add(top,k,amount);o.laid=amount;
    if(c.quality&&amount>0){
        float f=amount/(fmaxf(0,h-o.taken)+amount);
        a.binder=lerp(a.binder,c.binder,f);
        a.drytime=lerp(a.drytime,c.drytime,f);
        a.stiffness=lerp(a.stiffness,c.body,f);
        a.threshold=lerp(a.threshold,c.yield,f);
        a.scattering=lerp(a.scattering,c.scattering,f);
        a.skin*=expf(-amount/7);
        a.cure*=1-f;
    }else a.cure*=h/(h+amount+1.e-9f);
    mix(top,mid,(c.quality?.079f:.37f)*c.grab*mobile*fminf(top.h,mid.h));
    mix(mid,a.layer[0],(c.quality?.017f:.083f)*c.grab*mobile*fminf(mid.h,a.layer[0].h));
}
// Disjoint finite-volume faces with limited flux. Shear differs by layer.
// Alternating horizontal/vertical pairs keep pigment and volume conservative.
F void flux(int id,Cell* grid,Cmd c,int phase){
    int x=id%c.w,y=id/c.w;
    int vert=phase>>1;
    if(((vert?y:x)&1)!=(phase&1)||x+(!vert)>=c.w||y+vert>=c.h)return;
    Cell& a=grid[(y+c.y)*c.side+x+c.x];Cell& b=grid[(&a-grid)+(vert?c.side:1)];
    if(a.pressure+b.pressure<.0001f)return;
    float v=vert?a.dy+b.dy:a.dx+b.dx;
    float dh=depth(a)-depth(b)+a.tooth-b.tooth;
    float stress=(a.pressure-b.pressure)*95+dh*.57f;
    float m=fluid(fabsf(stress)+fabsf(v)*80,c.yield,c.body,.5f*(a.structure+b.structure));
    if(c.quality){
        // Capillary transport of mobile binder, expressed as a fraction
        // of column volume. Exchange binder for solids at fixed fill.
        float ha=depth(a),hb=depth(b);
        if(ha>0&&hb>0){
            float oil=.045f*(a.binder-b.binder)*fminf(ha,hb)*(1-fmaxf(a.skin,b.skin));
            a.binder-=oil/ha;b.binder+=oil/hb;
            m*=.6f+.8f*(a.binder+b.binder);
        }
    }
    for(int j=0;j<L;j++){
        float dz=(j+1.f)/L;
        float f=m*(.034f*stress+.57f*v*(1+4*c.grab))*dz;
        auto& src=f>0?a:b;auto& dst=f>0?b:a;
        auto& donor=src.layer[j];
        move(donor,dst.layer[j],fminf(donor.h*.24f,fabsf(f))*(1-src.cure)*(1-src.skin));
    }
}
// Finite-layer two-flux Kubelka-Munk solution over a reflecting substrate.
// k stores per-band K/S. Wavelengths 420 .. 660 nm at 30 nm intervals.
F float reflect(float k,float film,float back,float strength){
    float a=1+fmaxf(.00001f,k),b=sqrtf(a*a-1);
    float z=tanhf(b*film*strength)/b;
    return sat((back+(1-a*back)*z)/(1+(a-back)*z));
}
F void optics(int id,Cell* grid,Pixel* out,Cmd c){
    Cell& a=grid[(id/c.w+c.y)*c.side+id%c.w+c.x];
    Pixel& p=out[id];
    float band[B];
    for(int i=0;i<B;i++){
        float r=.53f+.023f*i;
        for(int j=0;j<L;j++)if(a.layer[j].h>1e-6f)
            r=reflect(a.layer[j].k[i],a.layer[j].h,r,c.opacity*(a.scattering>0?a.scattering:1.f));
        band[i]=r;
    }
    p.r=.16f*band[6]+.59f*band[7]+.25f*band[8];
    p.g=.18f*band[3]+.68f*band[4]+.14f*band[5];
    p.b=.24f*band[0]+.59f*band[1]+.17f*band[2];
    p.h=depth(a);
}
}
#ifdef __CUDACC__
extern "C" __global__ void studio_pass(int stage,studio::Cmd c,studio::Cell* a,studio::Knot* p,
                                       studio::Guide* g,studio::Bin* b,studio::Pixel* o,int count,studio::Root* r,studio::Tip* t,
                                       studio::Tip* u,studio::Line* lines){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i>=count)return;
    if(stage==0)studio::predict(i,c,p,g);
    else if(stage==1)studio::constrain(i,g,c);
    else if(stage==2)studio::bins(i,p,b,c);
    else if(stage==3)studio::put(i,p,g,b,a,o,c,lines);
    else if(stage<8)studio::flux(i,a,c,stage-4);
    else if(stage==8)studio::optics(i,a,o,c);
    else if(stage==9)studio::flex(i,c,p,r,a,t);
    else if(stage==10)studio::contact(i,c,r,t,u);
    else if(stage==11)studio::contact(i,c,r,u,t);
    else if(stage==12)studio::line(i,c,r,t,lines);
    else studio::history(i,g,lines);
}
#endif
#undef F
