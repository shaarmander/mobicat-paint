// Build against the exact studio types used by the canvas capture.
#define main studio_main
#include "mobicat-paint.cpp"
#undef main
#include <cassert>

int main(){
    selectPaint("oil");
    Medium medium;
    PigmentGrid g;
    g.density=8;
    Cloth cloth;
    double input=0;
    auto score=[&](string cmd,string args){
        stringstream ss(args);g.prepare(cmd,ss,input);
    };
    score("prime","425 1000 1");
    score("coat","475 497 480 503 138c91 .62 .04 0 0");
    score("coat","525 497 530 503 28478c 4.6 .97 0 0");
    score("coat","575 497 580 503 924259 2.8 .64 1 0");
    auto relief=[&](int start){
        float lo=1,hi=-1;
        for(int j=0;j<30;j++)for(int i=0;i<30;i++){
            float h=g.mesh.at({start+i*.25f,495+j*.25f,0});
            lo=min(lo,h);hi=max(hi,h);
        }
        return hi-lo;
    };
    assert(relief(400)>.12f && relief(450)<.24f*relief(400));
    V p={400,500,0};
    float h=g.mesh.at(p);
    g.mesh.compress(p,.6f);assert(g.mesh.at(p)<h);
    for(int i=0;i<120;i++)g.mesh.recover();
    assert(g.mesh.at(p)==h);
    auto resist=[&](SurfaceState s){
        V spring;
        return -s.react({.25f,0,0},spring,.5f,medium).x/.5f;
    };
    auto bare=g.sample(p),primer=g.sample({450,500,0});
    auto thin=g.sample({477,500,0}),heavy=g.sample({527,500,0}),dry=g.sample({577,500,0});
    assert(resist(bare)>resist(primer)&&resist(primer)>resist(thin));
    assert(resist(heavy)>resist(thin)&&resist(dry)>resist(thin));
    auto tack=thin;tack.cure=.5;
    assert(resist(tack)>resist(thin));
    V spring;
    auto first=bare.react({.01f,0,0},spring,.5f,medium);
    assert(first.x<0 && bare.react({},spring,.5f,medium).x==first.x);
    assert(bare.react({-.01f,0,0},spring,.5f,medium).length()<1.e-6f);
    Rheology r(.4f,.2f,medium);
    assert(r.rate(.99f*r.yield)==0);
    assert(r.stress(10)/10<r.stress(1));
    assert(abs(r.rate(r.stress(.7f))-.7f)<1.e-5f);
    // Drive individual faces at constant stress and no change in brush pose.
    auto volume=[&](int x,float drive,bool pressure=false){
        auto &a=g.write(x*8,4000);
        auto &b=g.write(x*8+1,4000);
        double before=g.flow;
        float h=a.depth()+b.depth();
        V pigment0=a.film.k*a.film.h+b.film.k*b.film.h;
        a.tx=pressure?0:drive;a.pressure=pressure?drive:0;
        g.face(x*8,4000,1,0,cloth,medium,false);
        a.tx=a.pressure=0;
        assert(a.film.h>=0&&b.film.h>=0);
        assert(abs(a.depth()+b.depth()-h)<1.e-5f);
        assert((a.film.k*a.film.h+b.film.k*b.film.h-pigment0).norm()<1.e-5f);
        return g.flow-before;
    };
    assert(volume(577,1000)==0);
    assert(volume(477,.01f)==0);
    assert(volume(527,.9f)==0);
    assert(volume(477,.9f)>0);
    assert(volume(477,10,true)>0);
    assert(volume(527,10)>0);
    assert(g.drift>0);
    // Local relief reacts to transport. A dry stratum cannot be stripped.
    float frozen=g.mesh.at({577,500,0});
    double out=0,in=0;
    Film brush;
    g.transfer({577,500,0},.25f,1,brush,1,{-1,0,0},1,out,in);
    g.transport(cloth,medium);
    assert(in==0 && out==0 && g.mesh.at({577,500,0})==frozen);
    float prior=g.mesh.at({477,500,0});
    g.transfer({477,500,0},.25f,.1f,brush,1,{-1,0,0},1,out,in);
    g.transport(cloth,medium);
    assert(in>0&&g.mesh.at({477,500,0})!=prior);
    assert(abs(g.inventory()+brush.h-input)/input<1.e-6);
    auto oil=*g.find(478*8,4000);
    float total=oil.depth();
    oil.age(500000);
    assert(!oil.film.h&&abs(oil.depth()-total)<1.e-6);
    cout<<"Controlled drag / load: "<<resist(bare)<<" "<<resist(primer)<<" "
        <<resist(thin)<<" "<<resist(heavy)<<" "<<resist(dry)<<"\n";
    cout<<"Material response, volume, pigment and yield checks passed\n";
}
