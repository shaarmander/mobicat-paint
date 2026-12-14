#pragma once
// Position-based incompressible particles in the narrow region where the
// oil can overturn. The 2.5D solver owns the rest of the painting. A parcel
// belongs to exactly one representation throughout exchange.
struct LocalOil {
    bool enabled=false;
    static constexpr float spacing=.108f,H=2.22f*spacing;
    struct Drop {
        V p,v,prev;
        Film oil;
        int hair=0,link=0,batch=0;
        float angle=.65f,base=0,stick=0;
        bool onHair=false,onFilm=false;
        float vol()const{return oil.h*units::height;}
    };
    struct Pair {int i,j;};
    struct Node {
        V grad,fix,visc;
        float rho=0,norm2=0,lambda=0,sum=0;
        int parent=0,ends=0;
    };
    vector<Drop> drops;
    vector<Node> work;
    vector<Pair> pairs;
    vector<int> order;
    int formed=0,spanLoss=0,peak=0,spanning=0,substeps=0;
    long long crossPairs=0;
    double returned=0,deposited=0,withdrawn=0;
    float maxGap=0,loAngle=180,hiAngle=0;
    double volume()const{
        double sum=0;
        for(auto &d:drops)sum+=d.oil.h;
        return sum;
    }
    static float ground(V p,const PigmentGrid &g,const Cloth &cloth){
        return g.mesh.at(p)+cloth.at(p.x,p.y);
    }
    void begin(int id,Hair &b,PigmentGrid &grid,const Cloth &cloth,double &taken){
        int j=b.nearLink,d=grid.density;
        if(j<2||b.nearLoad<.001f||b.x[j].z<=b.old[j].z)return;
        V pos=b.old[j];
        int x=floorf(pos.x*d),y=floorf(pos.y*d);
        auto *cell=grid.find(x,y);
        if(!cell||cell->film.h<.12f||b.paintAt[j].h<.08f)return;
        for(auto &p:drops)if(p.hair==id&&p.onHair)return;
        Film &ink=b.paintAt[j];
        float body=.5f*(cell->body+ink.state.body);
        float h=min(ink.h*.36f,(.075f+.7f*body)*min(1.f,cell->film.h));
        if(h<.025f)return;
        Film material;
        material.receive(ink.k,h,ink.state);
        ink.h-=h;b.stock-=h;
        int l=ceilf(.32f*d);
        for(int v=y-l;v<=y+l;v++)for(int u=x-l;u<=x+l;u++){
            if(!grid.find(u,v))continue;
            float dx=(u+.5f)/d-pos.x,dy=(v+.5f)/d-pos.y;
            float w=max(0.f,1-(dx*dx+dy*dy)/.1024f);
            if(!w)continue;
            auto &c=grid.write(u,v);grid.condition(c);
            float amount=w*.34f*c.film.h;
            c.film.h-=amount;
            material.receive(c.film.k,amount/(d*d),c.film.state);
            grid.relief(u,v,-amount);taken+=amount/(d*d);
        }
        ++formed;withdrawn+=material.h;
        float volume=units::height*material.h;
        int n=max(8,int(roundf(volume/(spacing*spacing*spacing))));
        // Stratify a finite initial patch between the two wet boundaries.
        // Its dimensions derive from the parcel volume, even at zero gap.
        float R=cbrtf(volume*.55f),width=1.26f*R;
        float wetHeight=volume/(3.14159265f*width*width);
        V tip=b.x[j];tip.z-=b.radius(j,1);
        pos.z=ground(pos,grid,cloth);
        float depth=max(wetHeight,tip.z-pos.z);
        int layers=clamp(int(roundf(depth/spacing)),2,6);
        for(int i=0;i<n;i++){
            int layer=i%layers,k=i/layers,count=(n+layers-1-layer)/layers;
            float s=(layer+.5f)/layers;
            float phi=2.39996323f*k+1.8f*layer+.81f*id;
            float r=sqrtf((k+.5f)/count)*width*(1.16f-.34f*s);
            V p=mix(pos,tip,s)+V{r*cosf(phi),r*sinf(phi),0};
            p.z=ground(p,grid,cloth)+s*depth;
            Drop a;
            a.p=p;a.hair=id;a.link=j;a.batch=formed;
            a.oil=material;a.oil.h=material.h/n;
            a.onHair=layer==layers-1;a.onFilm=!layer;
            a.stick=a.onHair?1.f:0.f;
            drops.push_back(a);
        }
        peak=max(peak,int(drops.size()));
    }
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
    static V closest(V p,V a,V b){
        V d=b-a;return a+d*sat(dot3(p-a,d)/max(sq(d),1.e-9f));
    }
    void step(vector<Hair>& hairs,PigmentGrid &grid,const Cloth &cloth,
              float dt,float frac,float fullDt,double &spent,double &taken,bool finish){
        substeps++;int n=drops.size();
        work.assign(n,{});
        auto at=[&](const Hair &h,int j){return mix(h.old[j],h.x[j],frac);};
        for(int i=0;i<n;i++){
            Drop &d=drops[i];work[i].parent=i;
            auto &hair=hairs[d.hair];
            V end=at(hair,d.link),a=at(hair,d.link-1);
            V delta=d.p-closest(d.p,a,end);
            float dist=delta.norm(),r=hair.radius(d.link,1),gap=dist-r;
            float adhesion=sat((.134f-gap)/.104f);
            d.stick=max(adhesion,d.stick*expf(-dt*395));
            V velocity=(hair.x[d.link]-hair.old[d.link])/fullDt;
            d.prev=d.p;
            d.base=ground(d.p,grid,cloth);
            float above=d.p.z-d.base;
            V gravity={0,0,-units::gravity*1000/units::mm};
            d.v=d.v*expf(-dt*90)+gravity*dt;
            if(d.stick>.02f){
                d.v=mix(d.v,velocity,(1-expf(-dt*4800))*d.stick);
                // Pull toward a wetting layer on the moving hair.
                d.v=d.v-unit3(delta)*(d.stick*clamp(gap-.04f,-.09f,.16f)*1250);
            }
            if(above<.14f){
                float contact=sat(1-above/.14f);
                d.v=d.v*expf(-dt*contact*3300);
                d.v.z-=min(.11f,above)*contact*(1-expf(-dt*1400))*400;
            }
            d.p=d.p+bound3(d.v*dt,.074f);
            d.p.z=max(d.base+.02f,d.p.z);
        }
        neighbors();project(dt);
        // XSPH viscous momentum exchange across all local parcels, including
        // different release sites. Connected components decide pinch-off.
        for(auto e:pairs){
            auto &a=drops[e.i],&b=drops[e.j];V diff=a.p-b.p;
            float q=1-sq(diff)/(H*H);if(q<=0)continue;
            auto &u=work[e.i],&w=work[e.j];
            float r=max(.0001f,diff.norm()),rate=(a.v-b.v).norm()/max(.06f,r);
            float viscosity=(a.oil.state.consistency()+b.oil.state.consistency())*.5f/sqrtf(1+rate);
            float weight=q*q*sat(viscosity*.35f);
            u.visc=u.visc+(b.v-a.v)*weight;w.visc=w.visc+(a.v-b.v)*weight;
            u.sum+=weight;w.sum+=weight;
            if(r<1.62f*spacing){
                join(e.i,e.j);
                if(a.batch!=b.batch)crossPairs++;
            }
        }
        for(int i=0;i<n;i++){
            Drop &d=drops[i];auto &w=work[i];auto &hair=hairs[d.hair];
            V end=at(hair,d.link),a=at(hair,d.link-1);
            float r=hair.radius(d.link,1);
            V offset=d.p-closest(d.p,a,end);
            float l=offset.norm();
            if(l<r+.012f)d.p=d.p+unit3(offset)*min(.04f,r+.012f-l);
            d.base=ground(d.p,grid,cloth);
            d.p.z=max(d.base+.018f,d.p.z);
            d.onFilm=d.p.z-d.base<.113f;
            d.onHair=l<r+.10f;
            d.v=(d.p-d.prev)/dt+w.visc*((1-expf(-dt*1750))/max(1.f,w.sum));
            d.oil.state.shear(min(6000.f,w.visc.norm()/(H*max(1.f,w.sum))),dt);
            // Dynamic contact angle. The outward direction comes from the
            // particle colour-field gradient, not the old brush trajectory.
            if(d.onFilm){
                auto *cell=grid.find(int(d.p.x*grid.density),int(d.p.y*grid.density));
                float wet=cell?sat(cell->film.h*2):0;
                V outward=unit3(w.grad*-1);
                V planar=unit3({outward.x,outward.y,0});
                float speed=dot3(d.v,planar)*units::mm*.001f;
                float theta=clamp(1.07f-.58f*wet+.32f*tanhf(speed*105),.23f,1.45f);
                d.angle=theta;
                loAngle=min(loAngle,theta*57.29578f);hiAngle=max(hiAngle,theta*57.29578f);
                float drive=cosf(theta)-outward.z;
                d.v=d.v+planar*(drive*min(1.f,dt*2200)*18);
                d.v.z=max(0.f,d.v.z);
            }
            if(d.onHair){
                // Estimate the capillary reaction on the loaded link.
                float force=units::sigma*units::mm*spacing*sat(d.stick);
                hair.friction[d.link]=hair.friction[d.link]+unit3(offset)*(force*dt/fullDt);
            }
            work[find(i)].ends|=(d.onFilm?1:0)|(d.onHair?2:0);
        }
        int now=0;
        for(int i=0;i<n;i++)if(work[i].parent==i&&work[i].ends==3)now++;
        if(spanning>now)spanLoss+=spanning-now;
        spanning=now;
        for(int i=0;i<n;i++){
            auto &d=drops[i];
            auto &hair=hairs[d.hair];
            int ends=work[find(i)].ends;
            if(ends==3)maxGap=max(maxGap,d.p.z-d.base);
            // When a fragment is no longer connected to both ends, feed
            // back only at a boundary. There is no prescribed split ratio.
            bool toFilm=d.onFilm&&ends!=3;
            bool toHair=d.onHair&&ends!=3;
            if(finish){
                toHair=ends==2||(ends==3&&d.p.z-d.base>.14f);
                toFilm=!toHair;
            }
            if(!toHair&&!toFilm)continue;
            float fraction=finish?1.f:-expm1f(-dt*(toHair?146:126));
            float h=d.oil.h*fraction;
            if(d.oil.h-h<.00032f)h=d.oil.h;
            if(toHair){
                hair.paintAt[d.link].receive(d.oil.k,h,d.oil.state);
                hair.stock+=h;d.oil.h-=h;returned+=h;
            }else{
                // Fluid reaching the substrate spreads over a finite patch.
                float before=d.oil.h;
                grid.paintPatch(d.p,.45f,h,d.oil,0,{},0,spent,taken);
                deposited+=before-d.oil.h;
                if((finish||d.oil.h<1.e-6f)&&d.oil.h>0){
                    hair.paintAt[d.link].receive(d.oil.k,d.oil.h,d.oil.state);
                    hair.stock+=d.oil.h;returned+=d.oil.h;d.oil.h=0;
                }
            }
        }
        drops.erase(remove_if(drops.begin(),drops.end(),[](auto &d){return d.oil.h<=0;}),drops.end());
        if(drops.empty())spanning=0;
    }
    void advance(vector<Hair>& hairs,PigmentGrid &g,const Cloth &cloth,float dt,
                 double &spent,double &taken,bool finish){
        int count=2;
        for(auto &d:drops){
            auto &h=hairs[d.hair];
            count=max(count,min(8,int(ceilf((h.x[d.link]-h.old[d.link]).norm()/.051f))));
        }
        for(int j=1;j<=count&&!drops.empty();j++)
            step(hairs,g,cloth,dt/count,float(j)/count,dt,spent,taken,finish&&j==count);
    }
    void emit()const{
        int n=drops.size();fwrite(&n,4,1,stdout);
        for(auto &d:drops){
            V color=visible(d.oil.k);
            float data[]={d.p.x,d.p.y,d.p.z,d.vol(),color.x,color.y,color.z,d.angle};
            fwrite(data,4,8,stdout);
        }
    }
};
