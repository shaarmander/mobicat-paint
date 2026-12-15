#pragma once
#include "separation.h"
namespace tuft {
// Corrections are applied to the simulated rods, before pigment exchange
// with the support. Rods retain independent taper, twist and stiffness.
struct Network {
    struct Joint {
        int a,b;
        float u,v,radius;
        V normal;
    };
    #include "adaptive.h"
    using Nodes=array<V,N+1>;
    vector<Nodes> freeShape;
    vector<Segment> segments;
    vector<vector<Joint>> rows;
    Neighbors bins;
    vector<float> mobility;
    long long constraints=0,dragged=0,relaxations=0;
    float worst=0;
    vector<unsigned char> active,next;
    bool local=false;
    double shearDistance=0;
    bool enabled=true;
    static constexpr int sweeps=20;
    bool audit=getenv("MOBICAT_AUDIT_CONTACTS")!=nullptr;
    float paintPeak=0,finalPeak=0;
    int samples=0;
    vector<unsigned char> touched;
    // Rebuild after projection and after transport. This optional diagnostic
    // reads geometry only and never reuses the solve's active contact set.
    float measure(const vector<Hair>& hair,V axis){
        int n=int(hair.size())*N;
        segments.resize(n);
        for(int i=0;i<n;i++)segments[i]=segment(hair[i/N],i%N);
        bins.build(segments,vec(axis),0);
        float peak=0;
        #pragma omp parallel for schedule(static) reduction(max:peak) if(n>=2200)
        for(int i=0;i<n;i++){
            float localMaximum=0;
            bins.pairs(i,[&](int a,int b){
                localMaximum=max(localMaximum,-gap(segments[a],segments[b]).gap);
            });
            peak=max(peak,localMaximum);
        }
        return peak;
    }
    void begin(const vector<Hair>& hair){
        int n=int(hair.size());
        freeShape.resize(n);touched.assign(n,0);
        mobility.resize(n);
        for(int i=0;i<n;i++){
            auto &b=hair[i];
            copy(b.x,b.x+N+1,freeShape[i].begin());
            mobility[i]=1.f/sqrtf(max(.16f,b.stiff));
        }
    }
    static Segment segment(const Hair& b,int j){
        float r=b.radius(j,1);
        return {vec(b.x[j]),vec(b.x[j+1]-b.x[j]),r,b.radius(j+1,1)-r};
    }
    static V sample(const V *x,int j,float u){
        return x[j]+(x[j+1]-x[j])*u;
    }
    void assemble(const vector<Hair>& hair,V axis,bool first,bool history){
        int n=int(hair.size())*N;
        segments.resize(n);
        rows.resize(hair.size());
        float skin=first?.13f:.038f;
        for(int i=0;i<n;i++)segments[i]=segment(hair[i/N],i%N);
        bins.build(segments,vec(axis),skin);
        #pragma omp parallel for schedule(static) if(n>2200)
        for(int k=0;k<n/N;k++){
            auto &row=rows[k];row.clear();
            for(int i=k*N;i<(k+1)*N;i++){
                bins.pairs(i,[&](int a,int b){
                    if(a%N==0&&b%N==0)return; // Both links are clamped.
                    auto &l=segments[a],&m=segments[b];
                    Hit h=gap(l,m);
                    if(h.gap>skin)return;
                    // The ferrule can obstruct a free shaft even if its
                    // hair has the lower index. Only add this fixed-edge
                    // constraint for actual penetration.
                    if(a%N==0 && h.gap>=0)return;
                    V dir=toV(h.normal);
                    float d=l.r+l.dr*h.t+m.r+m.dr*h.u;
                    if((history&&h.gap<-.1f*d)||sq(dir)<.5f){
                        V old=sample(freeShape[a/N].data(),a%N,h.t)-
                              sample(freeShape[b/N].data(),b%N,h.u);
                        V t=unit3(toV(l.d)+toV(m.d));
                        old=old-t*dot3(t,old);
                        if(sq(old)>.00001f&&dot3(dir,old)<.45f*old.norm())dir=unit3(old);
                        if(sq(dir)<.5f)dir=unit3(hair[a/N].x[0]-hair[b/N].x[0]);
                    }
                    row.push_back({a,b,h.t,h.u,d,dir});
                });
            }
        }
    }
    // Spread a point displacement over the neighboring hinges. Bending
    // mobility vanishes at the clamped first edge. A local compact kernel
    // keeps a contact from moving a whole strand as a rigid translation.
    float basis(float t)const{
        float u=min(1.f,fabsf(t)/(local?3.8f:8.f)),v=1-u;
        return v*v*v*v*(1+4*u); // positive definite Wendland C2
    }
    static float clampWeight(int j){float a=clamp((j-1)*.2f,0.f,1.f);return a*a*(3-2*a);}
    void shift(Hair& b,int j,float x,V d)const{
        float s=j+x;
        for(int k=max(2,j-7);k<=min(N,j+8);k++){
            float w=basis(k-s)*clampWeight(k);
            b.x[k]=b.x[k]+d*w;
        }
    }
    float response(int j,float u)const{
        return (1-u)*basis(u)*clampWeight(j)+u*basis(1-u)*clampWeight(j+1);
    }
    void project(vector<Hair>& hair,const Joint &e,float cohesion,bool slip,float dt){
        int ia=e.a/N,ib=e.b/N,j=e.a%N,k=e.b%N;
        Hair &a=hair[ia],&b=hair[ib];
        V delta=sample(a.x,j,e.u)-sample(b.x,k,e.v);
        float depth=e.radius-dot3(delta,e.normal);
        V push=e.normal*max(0.f,depth);
        if(slip){
            // The predicted free shape already includes handle rotation.
            // Penalise only relative motion across a wetted contact.
            float wa=a.paintAt[j+1].h,wb=b.paintAt[k+1].h;
            float wet=sat(wa/(.045f*a.initial+.00001f))*sat(wb/(.045f*b.initial+.00001f));
            V old=sample(freeShape[ia].data(),j,e.u)-sample(freeShape[ib].data(),k,e.v);
            V rel=delta-old;
            float speed=dot3(e.normal,rel);
            float coupling=wet*cohesion*sat(1+depth/.13f);
            if(coupling>0){
                V shear=rel-e.normal*min(0.f,speed);
                V drag=bound3(shear*(coupling*dt/(dt+.004f)),.017f*coupling);
                push=push-drag;dragged++;shearDistance+=drag.norm();
            }
        }
        if(sq(push)<(adaptive&&local?2.5e-7f:2.5e-9f))return;
        worst=max(worst,depth);
        V t=unit3((a.x[j+1]-a.x[j])+(b.x[k+1]-b.x[k]));
        push=push-t*dot3(push,t);
        float ma=mobility[ia],mb=mobility[ib];
        float w=ma*response(j,e.u)+mb*response(k,e.v);
        if(w<.005f)return;
        V corr=bound3(push*(.96f/w),.18f/max(ma,mb));
        if(j)shift(a,j,e.u,corr*ma);
        if(k)shift(b,k,e.v,corr*(-mb));
        touched[ia]=touched[ib]=1;
        if(local)next[ia]=next[ib]=1;
        constraints++;
    }
    template<class Settle>
    void solve(vector<Hair>& hair,V axis,float dt,float cohesion,int tick,Settle settle,bool finish=false){
        int n=int(hair.size());
        local=false;
        for(int pass=finish?sweeps-6:0;pass<(finish?sweeps:sweeps-6);pass++){
            if(pass==0||pass==5||pass==10||pass==sweeps-6||pass==sweeps-2)assemble(hair,axis,pass==0,tick>0);
            if(adaptive&&pass==0&&tick)memory(hair,cohesion,dt);
            worst=0;
            for(int r=0;r<n;r++){
                auto &v=rows[pass%2?n-r-1:r];
                for(int k=0;k<int(v.size());k++)
                    project(hair,v[pass%2?v.size()-k-1:k],cohesion,tick&&pass==0,dt);
            }
            #pragma omp parallel for schedule(static) if(n>96)
            for(int i=0;i<n;i++)settle(hair[i]);
        }
        // Resolve persistent pockets with shorter-range corrections.
        // Only revisit touching neighborhoods. Refresh normals when the
        // closest points move off an endpoint and onto the shaft.
        if(worst<.003f&&!adaptive)return;
        active.assign(n,1);next.resize(n);
        local=true;
        for(int pass=0;pass<(finish?72:48);pass++){
            if(pass==9||pass==27||pass==51){
                assemble(hair,axis,false,false);
                active.assign(n,1);
            }
            fill(next.begin(),next.end(),0);
            worst=0;
            for(int r=0;r<n;r++){
                auto &v=rows[pass%2?n-r-1:r];
                for(int k=0;k<int(v.size());k++){
                    auto &e=v[pass%2?v.size()-k-1:k];
                    int i=e.a/N,j=e.b/N;
                    if(!active[i]&&!active[j])continue;
                    if(pass%3==0){
                        auto a=segment(hair[i],e.a%N),b=segment(hair[j],e.b%N);
                        auto hit=gap(a,b);
                        if(dot(hit.normal,hit.normal)>.5f)e.normal=toV(hit.normal);
                        e.u=hit.t;e.v=hit.u;
                        e.radius=a.r+a.dr*e.u+b.r+b.dr*e.v;
                    }
                    project(hair,e,0,false,dt);
                }
            }
            for(int i=0;i<n;i++)if(next[i])settle(hair[i]);
            active.swap(next);
            relaxations++;
            if(worst<.002f)break;
        }
        local=false;
        if(adaptive)refine(hair,axis,settle,finish);
    }
    // Recompute strain from the solved centerline before paint transfer.
    static void load(Hair& b,Elastic& rod){
        rod.strain=0;
        V t=rod.T;
        for(int j=1;j<N;j++){
            V q=unit3(b.x[j+1]-b.x[j]);
            rod.strain+=sq(q-t)/rod.compliance[j];t=q;
        }
    }
    // Invert the Cayley rotation, preserve twist, and diffuse high curvature
    // from the positional solve before carrying bend into the next step.
    static void commit(Hair& b,Elastic& rod,float dt){
        V t=rod.T,u=rod.U;
        rod.strain=0;
        for(int j=1;j<N;j++){
            V v=cross3(t,u),n=unit3(b.x[j+1]-b.x[j]);
            V r=(cross3(t,n)*2+(t+n)*b.turn[j].z)/max(.01f,1+dot3(t,n));
            V a={dot3(r,u)-2*b.curve/N,dot3(r,v),b.turn[j].z};
            V angle=bound3(a,.33f);
            V delta=angle-b.turn[j];
            b.angular[j]=bound3(b.angular[j]+delta*(.025f/dt),18);
            b.turn[j]=angle;

            auto spin=[&](V p){V q=cross3(r,p);return p+(q+cross3(r,q)*.5f)*(1.f/(1+.25f*sq(r)));};
            t=n;u=unit3(spin(u));
        }
        V prev=b.turn[1];
        for(int j=1;j<N;j++){
            V next=b.turn[min(j+1,N-1)];
            V now=b.turn[j];
            b.turn[j]=now*.62f+(prev+next)*.19f;
            b.angular[j]=b.angular[j]*.92f;
            prev=now;
            rod.strain+=sq(b.turn[j])/rod.compliance[j];
        }
    }
};
}
