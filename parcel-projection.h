// Shared by LocalOil and the nine-band easel lift patch. Include inside the parcel system.
    void neighbors(){
        int n=drops.size();order.resize(n);
        for(int i=0;i<n;i++)order[i]=i;
        // Sort on the long axis of the wet patch for a deterministic sweep.
        V mn=drops[0].p,mx=mn;
        for(auto &d:drops){
            mn.x=min(mn.x,d.p.x);mn.y=min(mn.y,d.p.y);
            mx.x=max(mx.x,d.p.x);mx.y=max(mx.y,d.p.y);
        }
        bool alongX=mx.x-mn.x>mx.y-mn.y;
        auto project=[&](int i){return alongX?drops[i].p.x:drops[i].p.y;};
        sort(order.begin(),order.end(),[&](int a,int b){
            return project(a)==project(b)?a<b:project(a)<project(b);
        });
        pairs.clear();
        constexpr float reach=H+.045f;
        for(int a=0;a<n;a++)for(int b=a+1;b<n;b++){
            int i=order[a],j=order[b];
            if(project(j)-project(i)>reach)break;
            if(sq(drops[j].p-drops[i].p)<reach*reach)pairs.push_back({i,j});
        }
    }
    int find(int i){
        while(work[i].parent!=i){work[i].parent=work[work[i].parent].parent;i=work[i].parent;}
        return i;
    }
    void join(int a,int b){
        int i=find(a),j=find(b);
        if(i!=j)work[max(i,j)].parent=min(i,j);
    }
    // Poly6 density projection. Only compression is constrained at the
    // free boundary. Cohesion supplies tensile stress without negative pressure.
    void project(float dt){
        constexpr float k=315.f/(64.f*3.14159265f*H*H*H);
        for(int iter=0;iter<3;iter++){
            for(size_t i=0;i<drops.size();i++){
                auto &w=work[i];w.rho=k*drops[i].vol();w.norm2=0;w.grad=w.fix={};
            }
            for(auto e:pairs){
                auto &a=drops[e.i],&b=drops[e.j];V diff=a.p-b.p;
                float q=1-sq(diff)/(H*H);if(q<=0)continue;
                float weight=k*q*q*q;
                V G=diff*(-6*k*q*q/(H*H));
                auto &u=work[e.i],&v=work[e.j];
                u.rho+=weight*b.vol();v.rho+=weight*a.vol();
                V gi=G*b.vol(),gj=G*a.vol();
                u.grad=u.grad+gi;v.grad=v.grad-gj;
                u.norm2+=sq(gi);v.norm2+=sq(gj);
            }
            for(auto &w:work)
                w.lambda=-max(0.f,w.rho-1)/(sq(w.grad)+w.norm2+.01f);
            for(auto e:pairs){
                auto &a=drops[e.i],&b=drops[e.j];V diff=a.p-b.p;
                float q=1-sq(diff)/(H*H);if(q<=0)continue;
                auto &u=work[e.i],&v=work[e.j];
                float r=sqrtf(max(sq(diff),1.e-12f));
                V corr=diff*(-6*k*q*q/(H*H)*(u.lambda+v.lambda));
                // Pairwise capillary attraction and short range exclusion.
                float m=.5f*(a.vol()+b.vol());
                float cap=units::sigma/(units::mm*.001f*H);
                float rate=min(115.f,.5f*(a.oil.state.rate(cap)+b.oil.state.rate(cap)));
                // Implicit extensional resistance over one step. The
                // rest length is updated every step (no permanent springs).
                // Loose neighbors lose tensile coupling as the neck opens.
                float prev=sqrtf(sq(a.prev-b.prev));
                float link=sat((1.74f*spacing-prev)/(.51f*spacing));
                float strain=max(0.f,(r-prev)/(spacing*dt));
                float eta=(a.oil.state.consistency()+b.oil.state.consistency())*.5f/sqrtf(1+strain);
                float drag=link*min(.019f,max(0.f,r-prev))*(.094f*eta/(eta+.08f));
                float shift=(max(.84f*spacing-r,0.f)*.31f-drag
                    -max(0.f,r-spacing)*q*rate*dt/3);
                corr=corr+diff*(shift/(r*max(1.e-8f,m)));
                u.fix=u.fix+corr*b.vol();v.fix=v.fix-corr*a.vol();
            }
            for(int i=0;i<int(drops.size());i++){
                auto &p=drops[i];auto &w=work[i];
                p.p=p.p+bound3(w.fix,.023f);
                if(p.prev.z-p.base<.056f)
                    p.p.z=min(p.p.z,max(p.base+.05f,p.prev.z)+dt*18);
                p.p.z=max(p.p.z,p.base+.025f);
            }
        }
    }
