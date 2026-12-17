// Decide with the material state just before contact, after the preceding
// stroke's pressure flow. Trials are transactional, with no ledger or rod writes.
namespace wetfilm {
ifstream intent("intent.txt");
ofstream decisions("decisions.csv");
double timeShift=0;
const bool layered=getenv("MOBICAT_STYLE") && string(getenv("MOBICAT_STYLE"))=="layered";

struct Snapshot {
    vector<Point> surface;
    vector<Skin> coat;
    Mass fresh=supplied,locked=buried,rag=waste;
    Brush tool;
    Snapshot(const Mark &m,int key):tool(rackState[key]){
        int cells=m.w*(m.b-m.t);
        surface.resize(cells);coat.resize(cells);
        for(int y=m.t;y<m.b;y++){
            int src=y*N+m.l,dst=(y-m.t)*m.w;
            copy_n(&canvas[src],m.w,&surface[dst]);
            copy_n(&skin[src],m.w,&coat[dst]);
        }
    }
    void restore(Mark &m,int key)const{
        supplied=fresh;buried=locked;waste=rag;rackState[key]=tool;
        for(int y=m.t;y<m.b;y++){
            int dst=y*N+m.l,src=(y-m.t)*m.w;
            copy_n(&surface[src],m.w,&canvas[dst]);
            copy_n(&coat[src],m.w,&skin[dst]);
        }
        fill(m.hits.begin(),m.hits.end(),Contact{});
        m.profile.clear();m.feed=m.sink=0;m.cnt=m.bricks=0;
    }
};
float difference(const Point &a,const Point &b){
    float sum=0;
    for(int j=0;j<B;j++)sum+=abs(int(a.band[j])-int(b.band[j]));
    return sum/B;
}
// Estimate a safe wipe from the actual carried color and incoming wet film.
// Reuse compatible mixtures. Isolate strong accents and opposite hues.
float cleaning(Mark &m,int key,bool dryBrush){
    Mass mass;
    for(auto &lane:rackState[key].strip)mass.merge(lane.held);
    if(mass.v<=0)return 0;
    Point stain{},goal{};
    for(int j=0;j<B;j++){
        stain.band[j]=bytecase(255*sqrtf(reflect(mass.k[j]/mass.v,100,0,.12f)));
        goal.band[j]=bytecase(255*sqrtf(reflect(.5f*(m.h.k[j]+m.h.k2[j]),100,0,.12f)));
    }
    if(dryBrush){
        Knot a=sample(m,.08f);
        goal=canvas[clamp(int(a.y),0,N-1)*N+clamp(int(a.x),0,N-1)];
    }
    float d=difference(stain,goal);
    return d<10?0:d<22?.42f:d<35?.82f:1;
}
struct Choice {float pressure,speed,wipe,exchange;};
void set(Mark& m,Control& op,Choice c){
    m.h.pressure=c.pressure;m.h.speed=c.speed;op.wipe=c.wipe;op.exchange=c.exchange;
}
struct Assessment {double loss,shift,edge;};
Assessment evaluate(Mark &m,const Snapshot &saved,bool blend){
    // Compare the change in contrast along travel at ~0.7 mm scale. Penalize
    // high color drift and any change far from the middle of the bristle fan.
    double old=0,now=0,change=0,fringe=0,total=0,peak=0;
    for(int y=0;y<m.b-m.t;y+=5)for(int x=0;x<m.w;x+=5){
        int k=y*m.w+x;
        if(!m.hits[k].p)continue;
        auto a=m.hits[k];
        Knot u=sample(m,a.time/255.f);
        int dx=lroundf(16*u.ux),dy=lroundf(16*u.uy);
        int z=(y+m.t)*N+x+m.l;
        double d=difference(saved.surface[k],canvas[z]);
        total++;change+=d;peak+=max(0.,d-18);
        if(a.p<20)fringe+=d;
        if(x+dx<0||x+dx>=m.w||y+dy<0||y+dy>=m.b-m.t)continue;
        float base=difference(saved.surface[k],saved.surface[k+dy*m.w+dx]);
        float after=difference(canvas[z],canvas[z+dy*N+dx]);
        old+=base*base;now+=after*after;
    }
    double shift=change/max(1.,total),edge=sqrt((now+1)/(old+1));
    double target=(blend?.88:.95);
    double loss=abs(edge-target)+.016*shift+.10*(fringe+peak)/max(1.,total);
    // Prefer a small measurable transfer when the two colors are similar.
    if(shift<(blend?.65:.22))loss+=.16*(1-shift/(blend?.65:.22));
    return {loss,shift,edge};
}
#ifdef MOBICAT_MODELING
#include "edge-review.inc"
#endif
bool paint(Mark& m){
    auto &h=m.h;
    Control op{};string action;
    if(!(controls>>op.brush>>op.wipe>>op.limit>>op.exchange)||!(intent>>action>>seed))
        throw runtime_error("Missing material or gesture controls");
    if(decisions.tellp()==0)decisions<<"index,origin,action,brush,load,pressure,speed,wipe,exchange,clock,trials,selected,change,edge_ratio\n";
    h.clock+=timeShift;
    readPhysics();
    float requested=h.speed;
#ifdef MOBICAT_MODELING
    touchdown=action=="shape";
    if(touchdown)action="turn";
#endif
    comb=action=="rake"||action=="comb";
    turn=action=="turn"||action=="comb";
    stain=action=="stain";
#ifdef MOBICAT_MODELING
    bool lost=action=="lose"||action=="scrub";
    bool inspect=lost||action=="soften";
    bool blend=action=="blend"||inspect,soft=blend||action=="feather";
#else
    bool blend=action=="blend",soft=blend||action=="feather";
#endif
    int count=0,chosen=-1;
    Assessment best{1e30,0,1};
    if(turn||action=="model"||action=="block"||action=="scumble")
        op.wipe=cleaning(m,op.brush,false);
#ifdef MOBICAT_ATELIER
    if(h.load>0&&turn){
        if(m.g.skip&&!m.special){
            decisions<<-1<<","<<seed<<","<<action<<","<<op.brush<<",0,0,0,0,0,"<<h.clock<<",0,-2,0,1"<<endl;
            timeShift-=h.len*.25/requested+.183;
            return false;
        }
        h.load*=m.g.gain;
        op.wipe*=.75f;
        if(m.g.gain<.85f)op.exchange=min(2.f,1.18f*op.exchange);
    }
#endif
    if(soft){
        if(h.load!=0)throw runtime_error("Softening must not add fresh paint");
        float wipe=cleaning(m,op.brush,true);
        Choice choices[]={{.52f,114,wipe,.81f},{.78f,71,wipe,1.15f},
                          {.95f,49,1,1.52f}};
        bool capture=m.special;
        m.special=false;
        Snapshot saved(m,op.brush);
        for(auto c:choices){
            set(m,op,c);rack(m);apply(m,op,true);squeeze(m);
#ifdef MOBICAT_MODELING
            auto result=inspect?review(m,saved,lost):evaluate(m,saved,blend);
#else
            auto result=evaluate(m,saved,blend);
#endif
            if(result.edge>=(layered?1.:(blend?.95:.99)) || result.shift<.12 || m.sink<=0 || m.feed<=0)result.loss+=1000;
            if(result.loss<best.loss){best=result;chosen=count;}
            saved.restore(m,op.brush);
            count++;
        }
        if(chosen<0)throw runtime_error("No finite candidate loss");
        m.special=capture;
        if(best.loss>=1000){
            // No mark. Neither paint, time nor brush contents are spent.
            decisions<<-1<<","<<seed<<","<<action<<","<<op.brush<<",0,0,0,0,0,"<<h.clock<<","<<count<<",-2,"<<best.shift<<","<<best.edge<<endl;
            timeShift-=h.len*.25/requested+.183;
            return false;
        }
        set(m,op,choices[chosen]);
    }
    timeShift+=h.len*.25*(1./h.speed-1./requested);
    diag={}; // Discard any metrics from softening trials.
    if(recipe.pour>0)pour(m);
    else {rack(m);apply(m,op);squeeze(m);}
    settle(m);
    reportPhysics(m,op.brush);
    timeShift+=recipe.seconds;
    decisions<<h.idx<<","<<seed<<","<<action<<","<<op.brush<<","<<h.load<<","<<h.pressure<<","<<h.speed<<","<<op.wipe<<","<<op.exchange<<","<<h.clock<<","<<count<<","<<chosen<<","<<best.shift<<","<<best.edge<<endl;
    return true;
}
}
