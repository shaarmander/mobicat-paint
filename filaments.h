#pragma once
// Locally leave the height-field representation on separation. A liquid
// bridge consists of eight moving control volumes along a free 3D curve.
// It exchanges mass only on formation and return, never in the renderer.
struct Menisci {
    static constexpr int n=8;
    struct Thread {
        int hair=0,link=N;
        Film oil;
        V p[n+1],v[n+1];
        float radius[n]={},rest=0,time=0,neck=1,rate=0,broken=0;
    };
    vector<Thread> live;
    int formed=0,torn=0,peak=0;
    float maxLength=0;
    double volume()const{
        double total=0;
        for(auto &b:live)total+=b.oil.h;
        return total;
    }
    static float radius(float volume,float length){
        return sqrtf(units::height*volume/(3.14159265f*max(length,.001f)));
    }
    void begin(int id,Hair &b,PigmentGrid &grid,const Cloth &cloth,double &taken){
        int j=b.nearLink;
        if(j<2||b.nearLoad<.001f)return;
        V pos=b.old[j];
        int d=grid.density;
        int x=floorf(pos.x*d),y=floorf(pos.y*d);
        auto *cell=grid.find(x,y);
        if(!cell||cell->film.h<.12f||b.paintAt[j].h<.08f)return;
        for(auto &t:live)if(t.hair==id||(pos-t.p[0]).length()<.76f)return;
        auto &ink=b.paintAt[j];
        float body=.5f*(cell->body+ink.state.body);
        float h=min(ink.h*.36f,(.075f+.7f*body)*min(1.f,cell->film.h));
        if(h<.025f)return;
        Thread t;t.hair=id;t.link=j;
        t.oil.receive(ink.k,h,ink.state);
        ink.h-=h;b.stock-=h;
        // Entraining the local film also conserves the pigment composition.
        int l=ceilf(.32f*d);
        for(int v=y-l;v<=y+l;v++)for(int u=x-l;u<=x+l;u++){
            if(!grid.find(u,v))continue;
            float dx=(u+.5f)/d-pos.x,dy=(v+.5f)/d-pos.y;
            float w=max(0.f,1-(dx*dx+dy*dy)/.1024f);
            if(!w)continue;
            auto &c=grid.write(u,v);grid.condition(c);
            float amount=w*.34f*c.film.h;
            c.film.h-=amount;
            t.oil.receive(c.film.k,amount/(d*d),c.film.state);
            grid.relief(u,v,-amount);taken+=amount/(d*d);
        }
        pos.z=grid.mesh.at(pos)+cloth.at(pos.x,pos.y);
        V end=b.x[j];
        t.rate=t.rest=max(.08f,(end-pos).norm());
        for(int i=0;i<=n;i++)t.p[i]=mix(pos,end,float(i)/n);
        live.push_back(t);formed++;peak=max(peak,int(live.size()));
    }
    void release(Thread &t,Hair &b,PigmentGrid &grid,double &spent,double &taken){
        auto &ink=b.paintAt[t.link];
        Film parcel=t.oil;
        float amount=parcel.h*(.51f+.15f*parcel.state.body);
        grid.paintPatch(t.p[0],.38f,amount,parcel,0,{},0,spent,taken);
        ink.receive(parcel.k,parcel.h,parcel.state);b.stock+=parcel.h;
        t.oil.h=0;
    }
    void advance(vector<Hair>& hairs,PigmentGrid &g,const Cloth &cloth,float dt,
                 double &spent,double &taken,bool finish=false){
        for(auto &t:live){
            Hair &b=hairs[t.hair];
            t.time+=dt;
            t.p[0].z=g.mesh.at(t.p[0])+cloth.at(t.p[0].x,t.p[0].y);
            t.p[n]=b.x[t.link];
            V delta=t.p[n]-t.p[0];float length=max(.001f,delta.norm());
            float r=radius(t.oil.h,length);
            auto &state=t.oil.state;
            if(!t.broken){
                maxLength=max(maxLength,length);
                float stretch=max(0.f,(length-t.rest)/length);
                float growth=max(0.f,(length-t.rate)/dt);
                t.rate=length;
                float gamma=growth/length;
                state.shear(min(5000.f,gamma),dt);
                float stress=units::sigma/(r*units::mm*.001f);
                float eta=state.consistency()/sqrtf(1+gamma);
                float thinning=.36f*max(0.f,stress-state.yieldPa())/max(.8f,eta)
                              +.38f*gamma*stretch;
                if(length>max(.22f,3.5f*r))t.neck*=expf(-dt*thinning);
                if(t.neck<.16f||length>21*r||t.time>.15f){t.broken=dt;torn++;}
                // Tensile reaction on the material hinge, in mN.
                float tension=6.283185f*units::sigma*r*units::mm;
                b.friction[t.link]=b.friction[t.link]-delta*(tension/length);
            }else t.broken+=dt;
            if(finish||t.broken>.014f||delta.z<-.04f||t.time>.18f){
                release(t,b,g,spent,taken);continue;
            }
            // Overdamped string with extensional viscosity, gravity and
            // surface tension. The severed halves retract to their own ends.
            V next[n+1];
            float relax=1-expf(-dt*(550+1250/(1+state.body*3)));
            for(int i=1;i<n;i++){
                float u=float(i)/n;
                V lateral=(t.p[i-1]+t.p[i+1])*.5f-t.p[i];
                V target=mix(t.p[0],t.p[n],u);
                if(t.broken)target=i<=n/2?t.p[0]:t.p[n];
                V acc=(target-t.p[i])*(t.broken?310000:62000)+lateral*93000;
                acc.z-=units::gravity*1000/units::mm;
                t.v[i]=mix(t.v[i],acc/(230+210*state.body),relax);
                next[i]=t.p[i]+t.v[i]*dt;
                next[i].z=max(next[i].z,g.mesh.at(next[i])+cloth.at(next[i].x,next[i].y));
            }
            for(int i=1;i<n;i++)t.p[i]=next[i];
            // Redistribute liquid from the neck into the end bulbs.
            float shape[n],sum=0;
            for(int i=0;i<n;i++){
                float u=(i+.5f)/n;
                shape[i]=t.broken&&i==n/2?0:t.neck*t.neck+4*(u-.5f)*(u-.5f);
                sum+=shape[i];
            }
            for(int i=0;i<n;i++){
                float h=t.oil.h*shape[i]/sum;
                t.radius[i]=radius(h,max(.04f,(t.p[i+1]-t.p[i]).norm()));
            }
        }
        live.erase(remove_if(live.begin(),live.end(),[](auto &t){return t.oil.h<=0;}),live.end());
    }
    void emit()const{
        int count=live.size()*n;fwrite(&count,4,1,stdout);
        for(auto &t:live)for(int i=0;i<n;i++){
            V c=visible(t.oil.k);
            fwrite(&t.p[i],sizeof(V),2,stdout);
            fwrite(&c,sizeof(V),1,stdout);fwrite(&t.radius[i],4,1,stdout);
        }
    }
};
