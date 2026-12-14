#pragma once
// A tapered capsule per link. The broad phase uses the union of old and
// predicted bounds. Conservative advancement uses the relative endpoint
// speed bound on each linear sweep, including non-corresponding links.
struct LinkPair { float u=0,v=0,gap=0; V normal; };
inline LinkPair segments(V a,V b,V c,V d,float ra,float rb,float rc,float rd){
    V e=b-a,f=d-c,w=a-c;
    float A=max(1.e-9f,sq(e)),B=dot3(e,f),C=max(1.e-9f,sq(f)),D=dot3(e,w),E=dot3(f,w);
    float det=A*C-B*B;
    float t=det>1.e-7f?sat((B*E-C*D)/det):0;
    float u=sat((B*t+E)/C);
    t=sat((B*u-D)/A);
    u=sat((B*t+E)/C);
    V n=w+e*t-f*u;
    float l=n.norm();
    V axis=cross3(e,f);
    return {t,u,l-(ra+(rb-ra)*t+rc+(rd-rc)*u),
        l>1.e-6f?n/l:(sq(axis)>1.e-9f?unit3(axis):V{1,0,0})};
}
struct FiberContacts {
    struct Edge {float l,r,y,Y,z,Z; int hair,j;};
    vector<Edge> edges;
    long long pairs=0,sweeps=0,clumps=0;
    float peak=0;
    using Forces=array<V,N+1>;
    vector<Forces> forces;
    static LinkPair swept(const Hair &a,int j,const Hair &b,int k,bool &crossed){
        V p=a.old[j-1],q=a.old[j],r=b.old[k-1],s=b.old[k];
        V dp=a.x[j-1]-p,dq=a.x[j]-q,dr=b.x[k-1]-r,ds=b.x[k]-s;
        auto test=[&](float t){return segments(p+dp*t,q+dq*t,r+dr*t,s+ds*t,
            a.radius(j-1,1),a.radius(j,1),b.radius(k-1,1),b.radius(k,1));};
        LinkPair end=test(1);
        float speed=sqrtf(max({sq(dp-dr),sq(dp-ds),sq(dq-dr),sq(dq-ds)}));
        if(end.gap>speed||speed<1.e-5f)return end;
        LinkPair start=test(0);
        if(start.gap<=0)return end;
        float t=0;
        for(int pass=0;pass<10;pass++){
            if(start.gap<1.e-4f){
                V rel=mix(dp,dq,start.u)-mix(dr,ds,start.v);
                float pen=dot3(rel,start.normal)*(1-t);
                if(pen<end.gap){crossed=true;start.gap=pen;return start;}
                break;
            }
            t+=start.gap/speed;
            if(t>=1)break;
            start=test(t);
        }
        return end;
    }
    void solve(vector<Hair> &hairs,float dt,float cohesion){
        edges.clear();forces.assign(hairs.size(),{});
        for(int i=0;i<int(hairs.size());i++){
            Hair &a=hairs[i];
            for(int j=1;j<=N;j++){
                V u=a.old[j-1],v=a.old[j],w=a.x[j-1],p=a.x[j];
                float r=a.radius(j-1,1)+.17f;
                edges.push_back({min({u.x,v.x,w.x,p.x})-r,max({u.x,v.x,w.x,p.x})+r,
                    min({u.y,v.y,w.y,p.y})-r,max({u.y,v.y,w.y,p.y})+r,
                    min({u.z,v.z,w.z,p.z})-r,max({u.z,v.z,w.z,p.z})+r,i,j});
            }
        }
        sort(edges.begin(),edges.end(),[](const Edge &a,const Edge &b){return a.l<b.l;});
        for(int i=0;i<int(edges.size());i++){
            auto e=edges[i];
            for(int h=i+1;h<int(edges.size());h++){
                auto g=edges[h];
                if(g.l>e.r)break;
                if(e.hair==g.hair||e.y>g.Y||g.y>e.Y||e.z>g.Z||g.z>e.Z)continue;
                auto &a=hairs[e.hair],&b=hairs[g.hair];
                int j=e.j,k=g.j;
                bool crossed=false;
                LinkPair hit=swept(a,j,b,k,crossed);
                if(hit.gap>.33f)continue;
                sweeps+=crossed;
                float wet=sat(min(a.paintAt[j].h,b.paintAt[k].h)/.7f);
                V da=mix(a.x[j-1]-a.old[j-1],a.x[j]-a.old[j],hit.u);
                V db=mix(b.x[k-1]-b.old[k-1],b.x[k]-b.old[k],hit.v);
                V velocity=(da-db)/dt,n=hit.normal;
                float approach=dot3(velocity,n);
                float load=hit.gap<0?min(.22f,-.31f*hit.gap+.00015f*max(0.f,-approach)):0;
                float attraction=.037f*wet*cohesion*sat(1-hit.gap/.33f);
                if(load<=0&&attraction<=0)continue;
                if(load>0)pairs++;
                if(attraction>0)clumps++;
                peak=max(peak,-hit.gap);
                V friction=bound3((velocity-n*approach)*(-.00053f),load*(.45f-.27f*wet)+.28f*attraction);
                V f=n*(load-attraction)+friction;
                auto &fa=forces[e.hair],&fb=forces[g.hair];
                fa[j-1]=fa[j-1]+f*(1-hit.u);fa[j]=fa[j]+f*hit.u;
                fb[k-1]=fb[k-1]-f*(1-hit.v);fb[k]=fb[k]-f*hit.v;
            }
        }
    }
};
