// Included in wetfilm. Only the trajectory model is shared with LocalOil.
// Nine-band mass, deposition and brush identity stay on the easel.
struct Physics {
    float seconds, tilt, direction, viscosity, yield, sigma, density, pour, lift;
};
ifstream settings("physics.txt");
bool hasFlow(int index){
    static ifstream list("flow.txt");
    int i,flag;
    if(!(list>>i>>flag) || i!=index)throw runtime_error("Missing transport window");
    return flag;
}
ofstream dynamics("physics.csv");
Physics recipe{};
struct Diagnostics {
    int bridges=0, parcels=0, steps=0, limited=0;
    double toBrush=0, toFilm=0, moved=0, dx=0, dy=0;
} diag;
void readPhysics(){
    diag={};
    auto &p=recipe;
    if(!(settings>>p.seconds>>p.tilt>>p.direction>>p.viscosity>>p.yield
                 >>p.sigma>>p.density>>p.pour>>p.lift))
        throw runtime_error("Missing oil settings. Run score.py first.");
    if(dynamics.tellp()==0)
        dynamics<<"index,reservoirs,loaded_hairs,bricks,bridges,parcels,to_brush_ul,to_film_ul,steps,limited_faces,transport_ul,moment_x_ul_mm,moment_y_ul_mm\n";
}
int rodSample(const Mark &m,float lat,float t){
    return clamp(int(t*m.ns+.5f),0,m.ns)*(m.nx+1)
        +clamp(int((.5f+.5f*lat)*m.nx+.5f),0,m.nx);
}
namespace lift3d {
#include "../oil-vector.h"
#include "../oil-units.h"
inline float sq(V a){return dot3(a,a);}
struct Patch {
    static constexpr float spacing=.108f,H=2.22f*spacing;
    struct Parcel {
        V p,v,prev;
        float base=0,volume=0;
        struct { Binder state; } oil;
        float vol() const{return volume;}
    };
    struct Node {V grad,fix;float rho=0,norm2=0,lambda=0;int parent=0;};
    struct Pair {int i,j;};
    vector<Parcel> drops;
    vector<Node> work;
    vector<Pair> pairs;
    vector<int> order;
    #include "../parcel-projection.h"
};
// Advance a short, tensile bridge in the local tangent frame of a tip.
// Particle volumes are in cubic board units. The lower boundary is the film.
float split(float volume,float radius,float lift,float body,float lateral){
    Patch patch;
    int n=clamp(int(roundf(volume/powf(Patch::spacing,3))),4,32);
    patch.drops.resize(n);
    patch.work.resize(n);
    diag.parcels+=n;
    float height=clamp(cbrtf(volume),.11f,.34f);
    for(int i=0;i<n;i++){
        float angle=i*2.399963f;
        auto &d=patch.drops[i];
        d.volume=volume/n;
        d.oil.state.body=sat(body);
        d.p={radius*.56f*cosf(angle),radius*.56f*sinf(angle),height*(i+.5f)/n};
    }
    float dt=.0002f, z=height, x=0;
    for(int j=0;j<24;j++){
        float dz=lift/24,dx=lateral*dz;
        for(auto &d:patch.drops){
            d.prev=d.p;
            float stick=sat((.18f-(d.p-V{x,0,z}).norm())/.10f);
            float free=sat((d.p.z-.03f)/.08f);
            d.v.z-=units::gravity*1000/units::mm*dt;
            d.p=d.p+bound3(d.v*(dt*free*(1-stick))+V{dx,0,dz}*stick,.073f);
        }
        z+=dz;x+=dx;
        patch.neighbors();
        patch.project(dt);
        for(auto &d:patch.drops)
            d.v=(d.p-d.prev)*(expf(-dt*(300+500*body))/dt);
    }
    int onTip=0;
    for(auto &d:patch.drops)
        if(d.p.z>.08f && (d.p-V{x,0,z}).norm()<radius+.115f)++onTip;
    return float(onTip)/n;
}
}
void liftPatch(Mark &m,Brush &brush,vector<Budget>& totals){
    if(recipe.lift<=0)return;
    // Sample separated wet tips at release. A cell is debited at most once.
    set<int> used;
    for(int i=0;i<m.h.m && diag.bridges<48;i++){
        auto &tip=m.tips[i];
        auto &tank=brush.strip[i];
        int x=floorf(tip.x),y=floorf(tip.y);
        if(tip.stress<=0||x<m.l||y<m.t||x>=m.r||y>=m.b)continue;
        int id=y*N+x;
        if(!m.hits[(y-m.t)*m.w+x-m.l].p || used.count(id))continue;
        auto &s=skin[id];
        float clock=m.h.clock+m.h.len*.25f/m.h.speed;
        double a=min(32.,tank.held.v*.38)*mobile(clock-tank.stamp);
        double b=min(32.,s.oil.h*.32)*mobile(clock-s.stamp);
        if(a+b<10 || min(a,b)<.1)continue;
        used.insert(id);
        diag.bridges++;
        float fraction=lift3d::split((a+b)*dV/.015625f,clamp(m.roots[i].tip*4,.04f,.20f),
            recipe.lift*4,m.h.body,clamp(tip.lag*.001f,-.4f,.4f));
        float k[B];
        tank.held.draw(a,k);
        Mass packet;
        packet.put(a,k);packet.put(b,s.oil.k);
        double age=(a*tank.stamp+b*s.stamp)/(a+b);
        s.oil.h-=b;
        double back=(a+b)*fraction,film=a+b-back;
        packet.draw(back,k);
        if(back>0){
            tank.stamp=(tank.stamp*tank.held.v+age*back)/(tank.held.v+back);
            tank.held.put(back,k);
        }
        if(film>0){
            s.stamp=(s.stamp*s.oil.h+age*film)/(s.oil.h+film);
            add(s.oil,k,film);
        }
        canvas[id].h+=film-b;
        // Gross crossings exclude material that returns to its own side.
        double up=b*fraction,down=a*(1-fraction);
        totals[i].pickup+=up;totals[i].returned+=down;
        diag.toBrush+=up*dV;diag.toFilm+=down*dV;
    }
}
#include "transport.inc"
void reportPhysics(Mark &m,int key){
    int loaded=0;
    if(!recipe.pour)
        for(auto &strip:rackState[key].strip)loaded+=strip.held.v>0;
    dynamics<<setprecision(12)<<m.h.idx<<","<<(recipe.pour?0:rackState[key].strip.size())
            <<","<<loaded<<","<<m.bricks<<","<<diag.bridges<<","<<diag.parcels
            <<","<<diag.toBrush<<","<<diag.toFilm<<","<<diag.steps<<","<<diag.limited
            <<","<<diag.moved<<","<<diag.dx<<","<<diag.dy<<endl;
}
