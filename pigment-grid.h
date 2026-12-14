#pragma once
#include "weave.h"
#include "traction.h"
constexpr int tileSide=32;
struct OilCell {
    Film film,bound;
    float body=0,cure=0;
    int last=0,relaxed=0;
    float pressure=0,tx=0,ty=0;
    float depth()const{return film.h+bound.h;}
    void age(int now){
        if(now==last||!film.h){last=now;return;}
        float f=-expm1f(-paint.drying*.001f*(now-last));
        last=now;
        cure+=(1-cure)*f;
        film.state.cure=cure;
        float set=cure>.999f?film.h:f*film.h;
        bound.receive(film.k,set,film.state);film.h-=set;
    }
    void add(V k,float h,float thick,float age,Binder oil={}){
        oil.body=thick;oil.cure=age;
        if(h<=0)return;
        film.receive(k,h,oil);
        body+=(thick-body)*(h/film.h);
        cure+=(age-cure)*(h/film.h);
    }
};
struct OilTile {
    // Start underpainting tiles at four samples per board unit. Split on
    // first contact or yielding flux. Prolongation preserves column volume.
    vector<OilCell> cells;
    int skip=1;
    int address(int k)const{return skip==1?k:((k/32)/skip)*(32/skip)+(k%32)/skip;}
    OilCell &at(int k){return cells[address(k)];}
    const OilCell &at(int k)const{return cells[address(k)];}
    void split(){
        if(skip==1)return;
        vector<OilCell> fine(1024);
        for(int k=0;k<1024;k++)fine[k]=at(k);
        cells.swap(fine);skip=1;
    }
    bool dirty=false;
};
struct PigmentGrid {
    int density=16,ms=0,sub=0,refined=0;
    Binder recipe;
    bool coating=false;
    double impulse=0,tangentImpulse=0;
    float minStructure=1,dt=.001f;
    long long quadrature=0;
    Weave mesh;
    map<int,OilTile> tiles;
    vector<OilTile*> lookup=vector<OilTile*>(1024*1024);
    vector<int> changed;
    Box loaded;
    float gripDrag=0,normal=0,drag=0,contactX=0,slide=0;
    double flow=0,drift=0;
    double inventory()const{
        double sum=0;
        for(auto &t:tiles)for(auto &p:t.second.cells)sum+=p.depth()*t.second.skip*t.second.skip;
        return sum/(density*density);
    }
    static int page(int x,int y){return (y>>5)*1024+(x>>5);}
    static int offset(int x,int y){return (y&31)*32+(x&31);}
    OilCell* find(int x,int y){
        if(min(x,y)<0||max(x,y)>=1000*density)return nullptr;
        auto t=lookup[page(x,y)];
        return t?&t->at(offset(x,y)):nullptr;
    }
    OilCell& write(int x,int y){
        int id=page(x,y);
        auto &t=lookup[id];
        if(!t){
            t=&tiles[id];t->skip=coating?density/4:1;
            t->cells.resize(1024/(t->skip*t->skip));
        }
        if(!coating&&t->skip!=1){t->split();refined++;}
        if(!t->dirty){changed.push_back(id);t->dirty=true;}
        return t->at(offset(x,y));
    }
    void relief(int x,int y,float dh){
        int d=density/4,i=(y/d)*Weave::n+x/d;
        auto &v=mesh.nodes[i];
        v.film=max(0.f,v.film+dh/(d*d));
        mesh.update(i);
    }
    void prepare(string cmd,stringstream &ss,double &input){
        string tail;
        if(cmd=="prime"){
            int l,r;float fill;
            if(mesh.ready||!(ss>>l>>r>>fill)||ss>>tail||l<0||r>1000||l>=r||fill<0||fill>1)
                throw runtime_error("prime left right fill before underpainting");
            std::fill(mesh.gesso+l,mesh.gesso+r,fill);return;
        }
        int l,r,t,b;float thickness,body,cure,ridge;string rgb6;
        if(!(ss>>l>>t>>r>>b>>rgb6>>thickness>>body>>cure>>ridge)||ss>>tail||
           l<0||t<0||r>1000||b>1000||l>=r||t>=b||thickness<=0||thickness>30||
           min({body,cure,ridge})<0||max({body,cure,ridge})>1)
            throw runtime_error("coat left top right bottom hex thickness body cure ridge");
        V k=pigment(rgb(rgb6));
        mesh.prepare();
        coating=sub>0;
        int d=coating?4:density,spacing=density/d;
        for(int y=t*d;y<b*d;y++)for(int x=l*d;x<r*d;x++){
            auto &p=write(x*spacing,y*spacing);
            float u=(x+.5f)/d,v=(y+.5f)/d;
            float wave=1.53f*u+.39f*v+.49f*sinf(v*.36f)+.38f*cosf(u*.49f+v*.12f);
            float h=thickness*(1+ridge*(.73f*cosf(wave)+.27f*sinf(2.1f*wave+.13f*v)));
            p.bound.receive(k,h*cure);p.add(k,h*(1-cure),body,cure,{body,cure,.23f+.4f*body,1});
            relief(x*spacing,y*spacing,h*spacing*spacing);input+=double(h)/(d*d);
        }
        coating=false;
    }
    SurfaceState sample(V p){
        SurfaceState s;
        s.primer=mesh.primer(p.x);
        float dx=mesh.at(p+V{.125f,0,0})-mesh.at(p-V{.125f,0,0});
        float dy=mesh.at(p+V{0,.125f,0})-mesh.at(p-V{0,.125f,0});
        s.slope=4*sqrtf(dx*dx+dy*dy);
        if(auto c=find(floorf(p.x*density),floorf(p.y*density))){
            c->age(ms);
            s.wet=c->film.h;s.dry=c->bound.h;s.body=c->body;s.cure=c->cure;
        }
        return s;
    }
    void transfer(V pos,float radius,float dose,Film &ink,float grab,
                  V reaction,float force,double &spent,double &taken){
        int d=density;
        float cx=pos.x*d-.5f,cy=pos.y*d-.5f;
        // Resolve a finite contact patch even for a hair narrower than one texel.
        float r=max(.30f,radius)*d,ir=1/(r*r),norm=0;
        int l=ceilf(cx-r),u=ceilf(cy-r),right=floorf(cx+r),bottom=floorf(cy+r);
        float center=mesh.at(pos);
        auto weight=[&](int x,int y){
            float w=max(0.f,1-((x-cx)*(x-cx)+(y-cy)*(y-cy))*ir);
            if(!w)return 0.f;
            float h=mesh.at({(x+.5f)/d,(y+.5f)/d,0});
            return w*sat(1+(h-center)*10);
        };
        for(int y=u;y<=bottom;y++)for(int x=l;x<=right;x++)norm+=weight(x,y);
        if(norm<=0)return;
        float area=1.f/(d*d),out=min(ink.h,dose),used=0;
        Film recovered;
        // Cache weights before raising the film so both passes normalize identically.
        weights.clear();
        l=max(l,0);u=max(u,0);right=min(right,1000*d-1);bottom=min(bottom,1000*d-1);
        for(int y=u;y<=bottom;y++)for(int x=l;x<=right;x++)weights.push_back(weight(x,y)/norm);
        int index=0;
        for(int y=u;y<=bottom;y++)for(int x=l;x<=right;x++){
            float f=weights[index++];
            if(f<=0)continue;
            auto &p=write(x,y);
            p.age(ms);
            float pull=p.film.h*min(.27f,grab*dose*f/area/(1+p.body));
            recovered.receive(p.film.k,pull*area);p.film.h-=pull;
            float h=out*f/area;
            p.add(ink.k,h,.28f,0);used+=h*area;
            relief(x,y,h-pull);
            p.pressure+=force*f/area;
            p.tx-=reaction.x*f/area;p.ty-=reaction.y*f/area;
            loaded.add(x,y);
        }
        ink.h=max(0.f,ink.h-used);ink.receive(recovered.k,recovered.h);
        spent+=used;taken+=recovered.h;
    }
    vector<float> weights;
    #include "oil-film.h"
    #include "flow.h"
    // Coarse still export averages the same tile colours as the spatial replay.
    V color(OilCell p,float &a,float &b)const{
        p.age(ms);
        a=1-expf(-paint.opacity*p.film.h);
        b=(1-a)*(1-expf(-paint.opacity*p.bound.h));
        return visible(p.film.k)*a+visible(p.bound.k)*b;
    }
    void still(vector<unsigned char> &bytes)const{
        vector<V> pixels(1000000);
        for(int i=0;i<1000000;i++)pixels[i]=mix(V{223,186,133},V{253,246,222},mesh.gesso[i%1000]);
        int d=density;
        for(auto &entry:tiles){
            int id=entry.first;
            for(int k=0;k<1024;k++){
                int x=((id%1024)*32+k%32)/d,y=((id/1024)*32+k/32)/d;
                if(x>=1000||y>=1000)continue;
                auto &p=entry.second.at(k);
                if(!p.depth())continue;
                float a,b;V col=color(p,a,b);
                V base=mix(V{223,186,133},V{253,246,222},mesh.gesso[x]);
                auto &out=pixels[1000*y+x];
                out=out+(col-base*(a+b))/(d*d);
            }
        }
        int j=0;
        for(auto p:pixels)for(float v:{p.x,p.y,p.z})bytes[j++]=clamp(v,0.f,255.f);
    }
    void emit(double taken,double spent){
        float data[]={normal,drag,normal?contactX/normal:0,slide,float(flow),float(drift),float(taken),float(spent)};
        fwrite(data,4,8,stdout);
        fwrite(mesh.gesso,4,1000,stdout);
        int meta[]={density,int(changed.size())};fwrite(meta,4,2,stdout);
        for(int id:changed){
            auto &t=*lookup[id];
            fwrite(&id,4,1,stdout);
            unsigned char rgba[1024*5];
            int k=0;
            for(int j=0;j<1024;j++){
                OilCell copy=t.at(j);copy.age(ms);
                float a,b;
                V premul=color(copy,a,b);
                V col=premul/max(.000001f,a+b);
                for(float c:{col.x,col.y,col.z})rgba[k++]=clamp(c,0.f,255.f);
                rgba[k++]=255*sat(a+b);rgba[k++]=255*sat(a*(1-copy.cure));
            }
            fwrite(rgba,1,sizeof(rgba),stdout);
            t.dirty=false;
        }
        changed.clear();mesh.emit();
    }
};
