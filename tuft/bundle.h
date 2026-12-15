#pragma once
#include <dlfcn.h>
#include "tuft/kernel.h"
#include "tuft/device.h"
namespace tuft {
inline Vec vec(V v){return {v.x,v.y,v.z};}
inline V toV(Vec v){return {v.x,v.y,v.z};}
inline Vec lower(Vec a,Vec b){return {min(a.x,b.x),min(a.y,b.y),min(a.z,b.z)};}
inline Vec upper(Vec a,Vec b){return {max(a.x,b.x),max(a.y,b.y),max(a.z,b.z)};}
struct Bundle {
    static_assert(N==24);
    vector<Link> links;
    vector<Box> boxes;
    vector<Result> results;
    vector<int> order,offset,cursor,index;
    Grid grid{};
    Device gpu;
    long long moves=0,linksSolved=0,wetPairs=0,repulsions=0,crossings=0;
    double moved=0;
    float penetration=0;
    vector<Bend> nodes;
    vector<State> angles;
    // The optional CPU invocation exercises the exact GPU layout and
    // arithmetic against Elastic::evolve without a CUDA driver.
    bool parallelRods()const{return gpu.enabled()||getenv("MOBICAT_TEST_RODS");}
    void bend(vector<Hair>& hairs,const vector<Elastic>& rods,const FiberContacts& contact,float dt,float spin){
        int n=hairs.size();
        nodes.resize(n*N);angles.resize(n*N);
        for(int i=0;i<n;i++){
            auto& b=hairs[i];auto& r=rods[i];
            const auto& forces=contact.forces[i];
            nodes[i].force=vec(forces[N]);
            for(int j=1;j<N;j++){
                int k=j*n+i;
                nodes[k]={vec(b.x[j+1]-b.x[j]),vec(b.friction[j+1]),vec(forces[j]),
                         vec(r.xaxis[j]),vec(r.yaxis[j]),vec(r.tangent[j]),r.compliance[j],b.bend[j],
                         b.paintAt[j].h/(.045f*b.initial+.00001f)};
                angles[k]={vec(b.turn[j]),vec(b.angular[j])};
            }
        }
        if(gpu.enabled())gpu.bend(n,nodes,angles,dt,spin);
        else for(int i=0;i<n;i++)integrate(i,n,nodes.data(),angles.data(),dt,spin);
        for(int i=0;i<n;i++)for(int j=1;j<N;j++){
            auto& s=angles[j*n+i];hairs[i].turn[j]=toV(s.angle);hairs[i].angular[j]=toV(s.velocity);
        }
    }
    void prepare(const vector<Hair>& hairs,float dt,float cohesion){
        int n=int(hairs.size())*N;
        links.resize(n);boxes.resize(n);order.resize(n);results.resize(n);index.resize(n);
        Vec lo={1.e9f,1.e9f,1.e9f},hi={-1.e9f,-1.e9f,-1.e9f},reach={};
        // Subtract the common translation. Relative velocities and pair
        // separations are invariant, and the swept boxes get much smaller.
        V shift=hairs[0].x[0]-hairs[0].old[0];
        for(int i=0;i<n;i++){
            const Hair &h=hairs[i/N];
            int j=i%N+1;
            Vec a=vec(h.x[j-1]),b=vec(h.x[j]);
            Vec p=vec(h.old[j-1]+shift),q=vec(h.old[j]+shift);
            float r=h.radius(j-1,1),end=h.radius(j,1);
            // Inventory -> equivalent liquid annulus at the current link.
            float ring=sqrtf(r*r+h.paintAt[j].h*units::height/(3.14159265f*h.rest))-r;
            float film=min(.064f,ring);
            links[i]={a,sub(b,a),p,sub(q,p),r,end-r,film,sat(film/.049f)};
            auto low=lower(lower(a,b),lower(p,q)),high=upper(upper(a,b),upper(p,q));
            Vec mid=mul(add(high,low),.5f);
            float margin=r+1.25f*film+.0002f;
            Vec extent=add(mul(sub(high,low),.5f),{margin,margin,margin});
            boxes[i]={mid,extent};reach=upper(reach,extent);lo=lower(lo,mid);hi=upper(hi,mid);
        }
        Vec dim=sub(hi,lo);
        float step=1.f/max(.43f,hairs.front().baseRadius*2.7f);
        while((dim.x*step+1)*(dim.y*step+1)*(dim.z*step+1)>max(32768,8*n))step*=.76f;
        grid={lo,reach,step,dt,cohesion,int(dim.x*step)+1,int(dim.y*step)+1,int(dim.z*step)+1,n};
        int total=grid.nx*grid.ny*grid.nz;
        offset.assign(total+1,0);
        for(int i=0;i<n;i++){
            Vec p=mul(sub(boxes[i].mid,lo),step);
            index[i]=(cell(p.z,grid.nz)*grid.ny+cell(p.y,grid.ny))*grid.nx+cell(p.x,grid.nx);
            offset[index[i]+1]++;
        }
        for(int k=0;k<total;k++)offset[k+1]+=offset[k];
        cursor=offset;
        for(int i=0;i<n;i++)order[cursor[index[i]]++]=i;
    }
    void compute(){
        if(gpu.enabled()){
            gpu.run(grid,links,boxes,offset,order,results);
            return;
        }
        #pragma omp parallel for schedule(static) if(grid.count>=2048)
        for(int i=0;i<grid.count;i++)
            results[i]=gather(i,grid,links.data(),boxes.data(),offset.data(),order.data());
    }
    void solve(vector<Hair>& hairs,float dt,float cohesion,FiberContacts& contact){
        prepare(hairs,dt,cohesion);compute();
        linksSolved+=grid.count;
        contact.forces.assign(hairs.size(),{});
        for(int i=0;i<grid.count;i++){
            Result r=results[i];int t=i/N,j=i%N;
            auto &f=contact.forces[t];
            f[j]=f[j]+toV(r.left);f[j+1]=f[j+1]+toV(r.right);
            repulsions+=r.contacts;wetPairs+=r.bridges;crossings+=r.swept;
            penetration=max(penetration,r.largest);
            int k=r.partner;
            // All wet pairs attract. Exchange through each link's strongest
            // pore. A mutual proposal is serviced once, in stable ID order.
            if(k<0||(k<i&&results[k].partner==i))continue;
            auto &u=hairs[t],&v=hairs[k/N];
            Film &a=u.paintAt[j+1],&b=v.paintAt[k%N+1];
            float sa=links[i].radius*u.rest,sb=links[k].radius*v.rest;
            float imbalance=(a.h*sb-b.h*sa)/(sa+sb);
            float rate=-expm1f(-dt*95.f*r.strength/(1+3*(a.state.body+b.state.body)));
            float amount=abs(imbalance)*rate;
            if(amount<1.e-9f)continue;
            auto &from=imbalance>0?a:b,&to=imbalance>0?b:a;
            float flow=min(amount,from.h);
            from.h-=flow;to.receive(from.k,flow,from.state);
            float delta=imbalance>0?flow:-flow;
            u.stock-=delta;v.stock+=delta;
            moves++;moved+=flow;
        }
        contact.pairs=repulsions/2;contact.sweeps=crossings/2;contact.clumps=wetPairs/2;
    }
};
}
