// Shared CPU / CUDA oil contact. Distances in micrometres except pixel
// positions, time in seconds. Tank units are um of film over one cell.
namespace studio {
#ifdef __CUDACC__
#define CF __device__ __forceinline__
CF void accum(float& x,float v){atomicAdd(&x,v);}
#else
#define CF inline
CF void accum(float& x,float v){x+=v;}
#endif
struct Fibre {
    Oil tank,neck;
    float x,y,z,lag,splay,stress,radius,contact,suck,weight,drag,wet;
    float rod[24],throat,adhesion,twist,extension;
};
struct Push {
    float p,vx,vy,lay,k[B],sink,dent,head,free;
};
struct Step {
    int x,y,w,h;
    float x0,y0,ux,uy,width,phase,dt,travel,load,lift,compliance,finish;
};
CF float clampf(float x,float a,float b){return fminf(fmaxf(x,a),b);}
CF int cellid(int i,Step s,Cmd c){return (i/s.w+s.y)*c.side+s.x+i%s.w;}
CF int pixid(int i,Step s,Cmd c){return (i/s.w+s.y-c.y)*c.w+i%s.w+s.x-c.x;}
CF float rise(const Cell& a){return depth(a)+a.tooth-a.dent;}
CF float soften(const Cell& a){return (1-a.cure)*(1-a.skin);}
#include "rods14.h"
// Implicit first bending mode with a transverse neighbour projection.
// A wet mound increases compression, while the yielding cloth unloads it.
CF void bend13(int i,Cmd c,Step s,const Root* roots,const Fibre* prev,Fibre* next,const Cell* grid){
    Fibre q=prev[i];Root r=roots[i];
    float dx=c.pitch*250, u=r.x/c.half;
    float across=u*.5f*s.width,along=r.y*1000;
    float baseX=s.x0+(s.ux*along-s.uy*across)/dx;
    float baseY=s.y0+(s.uy*along+s.ux*across)/dx;
    int x=int(baseX-(s.ux*q.lag+s.uy*q.splay)/dx);
    int y=int(baseY-(s.uy*q.lag-s.ux*q.splay)/dx);
    const Cell& a=grid[int(clampf(y,0,c.side-1))*c.side+int(clampf(x,0,c.side-1))];
    float film=depth(a),wet=sat(film/100)*soften(a);
    float stiffness=clampf(sq(sq(r.r/c.gauge))*sq(c.longest/r.len)*c.longest/r.len,.18f,3);
    float trim=(c.longest-r.len)*1000;
    float compression=s.load*(c.longest*66.f)-trim+.76f*(rise(a)-5)-s.lift
                     +across*sinf(c.turn*.0174532925f);
    float normal=s.load>0?clampf(compression/(c.longest*55.f),0,2)*stiffness:0;
    float speed=s.travel/fmaxf(s.dt,1.e-8f)*.001f;
    float visc=wet*(.22f+1.7f*a.stiffness)*powf(speed*.018f,.61f);
    float drag=normal*((1-.48f*wet)*.62f+visc*.49f);
    if(c.quality==4 && c.tool==KNIFE){
        // Rigid edge samples across one continuous steel blade.
        q.x=baseX;q.y=baseY;q.lag=q.splay=0;
        q.stress=normal*2.6f;
        q.drag=normal*1.75f;
        q.contact=1-expf(-normal*2.f);
        q.z=fmaxf(0,-compression);
        q.radius=fmaxf(1.6f,1.14f*s.width/(dx*c.hairs));
        q.wet=wet;next[i]=q;return;
    }
    float target=c.longest*93.f*tanhf((.44f*normal+.52f*drag)/stiffness);
    float lateral=normal*u*175.f/stiffness;
    float ox=0,oy=0;
    for(int k=0;k<8;k++){
        int j=r.near[k];const Fibre& b=prev[j];const Root& t=roots[j];
        float da=across-.5f*s.width*t.x/c.half+q.splay-b.splay;
        float dl=(r.y-t.y)*1000-q.lag+b.lag;
        float d=sqrtf(da*da+dl*dl+.001f);
        float push=fmaxf(0,1000*(r.tip+t.tip)-d)/d;
        ox+=da*push;oy+=dl*push;
    }
    float f=1-expf(-s.dt*stiffness/(.0028f+.002f*wet));
    q.lag=clampf(lerp(q.lag,target,f)-.24f*oy,-200,c.longest*130);
    q.splay=clampf(lerp(q.splay,lateral,f)+.24f*ox,-400,400);
    if(c.quality==4){
        float transverse=0;
        if(x>0 && y>0 && x<c.side-1 && y<c.side-1){
            int id=y*c.side+x;
            float gx=rise(grid[id+1])-rise(grid[id-1]);
            float gy=rise(grid[id+c.side])-rise(grid[id-c.side]);
            transverse=wet*.12f*tanhf((gy*s.ux-gx*s.uy)/(2*dx));
        }
        rod14(i,c,s,roots,prev,q,normal,drag,normal*(u*.21f-transverse),visc,wet);
        q.lag=clampf(q.lag-.18f*oy,-200,c.longest*130);
        q.splay=clampf(q.splay+.18f*ox,-400,400);
    }
    q.x=baseX-(s.ux*q.lag+s.uy*q.splay)/dx;
    q.y=baseY-(s.uy*q.lag-s.ux*q.splay)/dx;
    q.stress=normal;q.drag=drag;q.wet=wet;
    q.z=fmaxf(0,-compression);
    q.radius=fmaxf(1.05f,1000*r.tip*(1.08f+.39f*sqrtf(normal))/dx);
    // The wet contact patch includes the fluid wrapping the shaft.
    if(c.quality==4)q.radius*=1+.22f*wet+.18f*q.adhesion;
    q.contact=1-expf(-1.55f*normal);
    next[i]=q;
}
CF float weight13(const Fibre& q,int x,int y){
    float d=sq(x+.5f-q.x)+sq(y+.5f-q.y);
    return sq(sat(1-d/sq(q.radius)));
}
CF float exposure(const Cell& a,const Push& u){
    return soften(a)*(1-expf(-u.sink))/fmaxf(1.e-12f,u.sink);
}
// Each hair drains its own finite reservoir into a meniscus. Drawdown
// time depends on viscosity. A stretching neck ruptures at finite aspect.
CF void exchange13(int i,Step s,Cmd c,Fibre* hair,const Cell* grid,Push* field,bool gather){
    Fibre& q=hair[i];float dx=250*c.pitch;
    if(q.contact<=0 && q.neck.h<=0 && (!gather || q.suck<=0)){q.suck=0;return;}
    int l=int(fmaxf(s.x,q.x-q.radius)),r=int(fminf(s.x+s.w-1,q.x+q.radius));
    int t=int(fmaxf(s.y,q.y-q.radius)),b=int(fminf(s.y+s.h-1,q.y+q.radius));
    float offer=0;bool rupture=false;
    if(!gather){
        q.weight=0;q.suck=0;
        for(int y=t;y<=b;y++)for(int x=l;x<=r;x++)q.weight+=weight13(q,x,y);
        if(q.weight<=1.e-8f){move(q.neck,q.tank,q.neck.h);return;}
        float rate=(4+12*q.contact)/(.38f+1.1f*c.body);
        float feed=q.tank.h*(1-expf(-q.contact*s.dt*rate));
        move(q.tank,q.neck,feed);
        float length=cbrtf(fmaxf(0,q.neck.h*dx*dx));
        rupture=s.finish>0 || q.z>2.9f*length;
        float split=.51f;
        if(c.quality==4 && q.neck.h>0){
            // Extensional thinning of an axisymmetric bridge. Volume is
            // held explicitly until the ligament splits or drains.
            float span=fmaxf(5,q.z+dx*.35f);
            float radius=sqrtf(q.neck.h*dx*dx/(3.141593f*span));
            float thinning=31000*s.dt/(6*(2+19*c.body));
            q.throat=q.z>0 && q.throat>0 ?
                fmaxf(0,fminf(radius,q.throat*sqrtf(fmaxf(5,q.extension)/span))-thinning):radius;
            q.extension=span;
            rupture=s.finish>0 || (q.z>0 && (q.throat<1.f || span>6.28f*q.throat));
            split=clampf(.5f+.18f*q.wet-.16f*q.adhesion,.2f,.8f);
        }
        offer=q.neck.h*(rupture?split:1-expf(-s.dt*q.contact*1150/(.35f+c.body)));
        q.suck=c.grab*q.contact*(s.dt*54+s.travel/(dx*q.radius)*.22f);
    }
    if(q.weight<=1.e-8f)return;
    for(int y=t;y<=b;y++)for(int x=l;x<=r;x++){
        float w=weight13(q,x,y);
        if(!w)continue;
        Push& u=field[(y-s.y)*s.w+x-s.x];
        if(gather){
            if(q.suck>0){
                const Cell& a=grid[y*c.side+x];
                const Oil& src=a.layer[2];
                add(q.tank,src.k,src.h*exposure(a,u)*q.suck*w);
            }
        }else{
            float h=offer*w/q.weight;
            accum(u.p,q.stress*w);accum(u.vx,s.ux*q.drag*w);accum(u.vy,s.uy*q.drag*w);
            accum(u.sink,w*q.suck);accum(u.lay,h);
            for(int j=0;j<B;j++)accum(u.k[j],q.neck.k[j]*h);
        }
    }
    if(!gather){
        q.neck.h-=offer;
        if(rupture){move(q.neck,q.tank,q.neck.h);q.throat=0;q.extension=0;}
    }
}
CF void transfer13(int i,Step s,Cmd c,Cell* grid,Push* field,Pixel* out){
    int k=cellid(i,s,c);Cell& a=grid[k];Push& u=field[i];
    Pixel& o=out[pixid(i,s,c)];
    if(u.p>0||u.lay>0||u.sink>0){
        o.phase=fminf(o.phase,s.phase);
        Oil& top=a.layer[2];float take=top.h*exposure(a,u)*u.sink;
        o.taken+=take;
        for(int j=0;j<B;j++)o.recovered[j]+=take*top.k[j];
        top.h-=take;
        if(u.lay>0){
            float f=u.lay/(depth(a)+u.lay);
            float k9[B];for(int j=0;j<B;j++)k9[j]=u.k[j]/u.lay;
            move(a.layer[1],a.layer[0],a.layer[1].h*(1-expf(-u.lay/110)));
            move(top,a.layer[1],top.h*(1-expf(-u.lay/54)));
            add(top,k9,u.lay);o.laid+=u.lay;
            a.stiffness=lerp(a.stiffness,c.body,f);a.threshold=lerp(a.threshold,c.yield,f);
            a.drytime=lerp(a.drytime,c.drytime,f);a.binder=lerp(a.binder,c.binder,f);
            a.scattering=lerp(a.scattering,c.scattering,f);a.cure*=1-f;a.skin*=1-f;
        }
        a.structure*=expf(-24*s.dt*u.p);
    }
    // Damped tensioned sheet on a compliant backing. Jacobi update reads
    // only the old displacement, including across the edge of the window.
    float avg=a.dent;
    if(k>=c.side&&k<c.side*(c.side-1)&&k%c.side&&k%c.side!=c.side-1)
        avg=.25f*(grid[k+1].dent+grid[k-1].dent+grid[k+c.side].dent+grid[k-c.side].dent);
    float dt=s.dt/.003f;
    float tension=2.4f*sq(25/(250*c.pitch));
    u.dent=(a.dent+dt*(s.compliance*145.f*u.p+tension*avg))/(1+dt*(1+tension));
    o.bow=fminf(o.bow,-u.dent);
}
CF void head13(int i,Step s,Cmd c,Cell* g,Push* field){
    Cell& a=g[cellid(i,s,c)];Push& u=field[i];
    float dx=c.pitch*250;
    int k=cellid(i,s,c);
    float z=rise(a),lap=0;
    if(i>=s.w && i<s.w*(s.h-1) && i%s.w && i%s.w!=s.w-1)
        lap=4*z-rise(g[k-1])-rise(g[k+1])-rise(g[k-c.side])-rise(g[k+c.side]);
    // Capillary pressure in Pa, limited curvature near the contact line.
    float cap=31000/dx*clampf(lap/dx,-.8f,.8f);
    u.head=2700*u.p+cap;
    u.free=soften(a);
}
// Disjoint conservative finite-volume faces. Each layer has its own
// velocity, with substrate drag at the bottom and tip shear at the top.
CF void flux13(int i,Step s,Cmd c,Cell* grid,Push* f,int phase){
    bool vert=phase>=2;
    int x=i%s.w,y=i/s.w;
    if(((vert?y+s.y:x+s.x)&1)!=(phase&1)||x+(!vert)>=s.w||y+vert>=s.h)return;
    int j=i+(vert?s.w:1);
    Push &u=f[i],&v=f[j];
    if(u.p+v.p<.00001f && fabsf(u.head-v.head)<5)return;
    int k=cellid(i,s,c);
    Cell &a=grid[k],&b=grid[k+(vert?c.side:1)];
    float h=depth(a)+depth(b);if(h<.001f)return;
    float dx=250*c.pitch,dh=u.head-v.head;
    float squeeze=2700*(u.p-v.p);
    float shear=vert?u.vy+v.vy:u.vx+v.vx;
    float wet=fminf(u.free,v.free);
    float viscosity=.5f*(a.stiffness+b.stiffness);
    float yield=.5f*(a.threshold+b.threshold)*(.3f+.35f*(a.structure+b.structure));
    float stress=fabsf(dh)*fminf(.5f*h/dx,2)+fabsf(shear)*240;
    if(stress<=yield||wet<=0)return;
    float visc=(.18f+viscosity)*(1+yield/fmaxf(1,stress-yield));
    float rate=sqrtf(1+stress*.003f)/visc;
    // The curvature force contains a fourth spatial derivative after
    // divergence. Bound its mobility by the 2-D explicit stability limit
    // (largest discrete eigenvalue 64) even at large film depths.
    float mobility=s.dt*rate*.078f*fminf(2,sq(.45f*h/dx));
    float limit=.010f*dx*dx/(31000*fmaxf(1,h*.5f));
    // Back-pressure across the film and a monotone thin-film
    // correction for under-resolved curvature at a step in thickness.
    float slope=rise(a)-rise(b);
    float back=.12f*(1-expf(-mobility*5*h))*slope/fmaxf(1,h*.5f);
    float drive=squeeze*mobility+back+(dh-squeeze)*limit*(1-expf(-mobility/limit));
    float sweep=clampf(shear,-1.5f,1.5f)*s.travel/dx*.21f/(.5f+viscosity);
    float overburden=0;
    for(int slice=0;slice<3;slice++){
        int n=c.quality==4?2-slice:slice;
        float z=(n+.5f)/3.f;
        float amount=wet*(drive*z*(2-z)+sweep*z*z);
        if(c.quality==4){
            // Contact stress decays below a localized load. Integrate an
            // exponential response over each finite layer. Do not damp
            // surface restoration with this contact-only depth factor.
            float influence=c.tool==KNIFE?180.f:fmaxf(dx,c.gauge*1500.f);
            float thickness=.5f*(a.layer[n].h+b.layer[n].h);
            float r=thickness/influence;
            float fraction=expf(-overburden/influence)*(r<.001f?1.f:(1-expf(-r))/r);
            float normal=drive-squeeze*mobility;
            amount=wet*((normal+fraction*squeeze*mobility)*z*(2-z)+fraction*sweep*z*z);
            overburden+=thickness;
        }
        Oil &src=amount>0?a.layer[n]:b.layer[n],&dst=amount>0?b.layer[n]:a.layer[n];
        float transfer=fminf(src.h*.18f,src.h*fabsf(amount));
        if(transfer>0)move(src,dst,transfer);
    }
}
CF void relax13(int i,Step s,Cmd c,Cell* grid,Push* f){
    Cell& a=grid[cellid(i,s,c)];
    if(c.quality==4){
        a.pressure=f[i].p;a.dx=f[i].vx;a.dy=f[i].vy;
    }
    float activity=f[i].p*(1-expf(-s.dt*95))*f[i].free;
    for(int j=2;j>0;j--){
        Oil& top=a.layer[j];Oil& under=a.layer[j-1];
        if(under.h>0){
            move(under,top,fminf(.15f*under.h,fmaxf(0.f,24-top.h))*(1-expf(-s.dt*230))*f[i].free);
            mix(top,under,activity*.42f*fminf(top.h,under.h));
        }
    }
}
CF void do13(int pass,int i,Cmd c,Step s,Cell* g,Pixel* o,const Root* roots,Fibre* a,Fibre* b,Push* f){
    if(pass==11 || pass==12){
        Cell& a=g[(i/c.w+c.y)*c.side+c.x+i%c.w];
        if(pass==11){
            prepare(a,c.clock);if(s.load==0)a.dent=0;
            o[i]={};o[i].phase=1;
        }else{
            if(s.finish)a.dent=0;
            optics(i,g,o,c);
        }
        return;
    }
    if(c.force==0 && pass>0)return;
    if(pass==0)bend13(i,c,s,roots,a,b,g);
    else if(pass==1)exchange13(i,s,c,b,g,f,false);
    else if(pass==2)exchange13(i,s,c,b,g,f,true);
    else if(pass==3)transfer13(i,s,c,g,f,o);
    else if(pass==4)g[cellid(i,s,c)].dent=f[i].dent;
    else if(pass==5)head13(i,s,c,g,f);
    else if(pass<10)flux13(i,s,c,g,f,pass-6);
    else relax13(i,s,c,g,f);
}
#ifdef __CUDACC__
extern "C" __global__ void couple13(int pass,int count,Cmd c,Step s,Cell* g,Pixel* o,Root* roots,Fibre* a,Fibre* b,Push* f){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i<count)do13(pass,i,c,s,g,o,roots,a,b,f);
}
#endif
#undef CF
}
