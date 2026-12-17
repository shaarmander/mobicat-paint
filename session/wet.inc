// Units: a reservoir unit is one native cell x 1 um of paint. Convert using dV.
// Keep linear nine-band K/S inventories independent of the rendered RGB image.
namespace wetfilm {
struct Skin {
    Oil oil;
    float stamp;                 // seconds, mass-weighted time of preparation
    byte8 back[B];               // optical backing of immobilised layers
    bool buried;
};
vector<Skin> skin;
struct Mass {
    double v=0,k[B]={};
    void put(double q,const float* pigment) {
        v+=q;
        for(int j=0;j<B;j++) k[j]+=q*pigment[j];
    }
    void merge(const Mass& b) {
        v+=b.v;
        for(int j=0;j<B;j++) k[j]+=b.k[j];
    }
    void draw(double q,float* pigment) {
        if(v<=0){fill_n(pigment,B,0.f);return;}
        double f=q>=v?0.:max(0.,1-q/v);
        for(int j=0;j<B;j++){pigment[j]=float(k[j]/v);k[j]*=f;}
        v*=f;
    }
};
struct Strip {Mass held; double stamp=0;};
struct Brush {vector<Strip> strip=vector<Strip>(G);};
#ifdef MOBICAT_MODELING
#include "crossflow.inc"
#endif
map<int,Brush> rackState;
Mass supplied,buried,waste;
struct Control {int brush; float wipe,limit,exchange;};
ifstream controls("brush.txt");
ofstream ledger("balance.csv");
void start(){
    if(!controls)throw runtime_error("Run score.py to generate brush.txt");
    skin.resize(N*N);
    ledger<<"index,fresh_ul,pickup_ul,returned_ul,wiped_ul,tool_remaining_ul,all_brushes_ul\n"<<setprecision(12);
}
float mobile(float elapsed){return expf(-max(0.f,elapsed)/14400.f);}
float backing(const Skin &s,int j){return s.buried?refl[s.back[j]]:.53f+.023f*j;}
void lock(Skin &s,float q,Mass &account){
    if(q<=0)return;
    q=min(q,s.oil.h);
    account.put(q,s.oil.k);
    for(int j=0;j<B;j++)
        s.back[j]=bytecase(255*sqrtf(reflect(s.oil.k[j],q,backing(s,j),.12012f)));
    s.buried=true;
    s.oil.h-=q;
}
inline void updateOptics(int id){
    auto &s=skin[id];auto &pt=canvas[id];
    for(int j=0;j<B;j++)
        pt.band[j]=bytecase(255*sqrtf(reflect(s.oil.k[j],s.oil.h,backing(s,j),.12012f)));
}
struct HitSample {int id,slot;float incoming,lift,weight;};
struct Slice {double demand=0,weight=0; int start=0,end=0;};
struct Budget {Mass fresh,locked;double pickup=0,returned=0;};
double inventory(){
    double total=0;
    for(auto &kv:rackState)for(auto &lane:kv.second.strip)total+=lane.held.v;
    return total;
}
int seed;
bool comb=false;
// Gesture tags tune mobility and pickup within the same transport pass.
#ifdef MOBICAT_MODELING
bool turn=false,stain=false,touchdown=false;
#else
bool turn=false,stain=false;
#endif

#ifdef MOBICAT_ATELIER
#include "paintbox.inc"
#endif
#include "physical.inc"
vector<U> colors;
void apply(Mark& m,Control op,bool trial=false){
    auto &h=m.h;
    auto &brush=rackState[op.brush];
    int lanes=G;
    if(h.m>0)lanes=h.m;
    brush.strip.resize(lanes);
    if(double(lanes)*ceil(h.len)>8000000)
        throw runtime_error("Split this long physical stroke into shorter pulls");
    double discarded=0;
    for(auto &lane:brush.strip){
        float k[B];double q=lane.held.v*op.wipe;
        lane.held.draw(q,k);waste.put(q,k);discarded+=q;
        if(op.wipe==1)lane={};
    }
    // One slice per 0.25 mm. Each strip processes its own path in time order.
    int steps=max(1,int(ceil(h.len)));
    float distance=.25f*h.len/steps;
    float force=h.pressure*fluid(88*h.pressure,h.yield,h.body,.74f);
    float dwell=clamp(sqrtf(128/h.speed),.35f,2.f);
    float charged=sat(h.load/45);
    float grab=op.exchange*(h.tool==KNIFE?.75f:.51f)*dwell/(1+2*h.body)*(.98f-.84f*charged);
    if(turn){
        // A lightly loaded brush keeps lifting mobile pigment as it runs out.
        grab=op.exchange*.62f*dwell/(1+1.55f*h.body)*(1-.63f*charged);
    }
    vector<vector<HitSample>> tiles(m.bins.size());
    #pragma omp parallel for schedule(dynamic,16) if(m.bins.size()>150)
    for(int block=0;block<int(m.bins.size());block++){
        auto &bin=m.bins[block];if(bin.empty())continue;
        auto &hits=tiles[block];hits.reserve(T*T);
        int x0=block%m.cols*T,y0=block/m.cols*T;
        for(int y=y0;y<y0+T;y++)for(int x=x0;x<x0+T;x++){
            float lat=0,t=0,width=0;
            float p=contact(m,bin,m.l+x+.5f,m.t+y+.5f,lat,t,width);
            if(p<=0||force<=0)continue;
            int id=(m.t+y)*N+m.l+x;
            Point &pt=canvas[id];Skin &s=skin[id];
#ifdef MOBICAT_MODELING
            if(touchdown){
                // Establish contact over the first fraction of a brush width.
                // Cap this interval on short marks to leave a loaded core.
                float t0=min(.18f,.42f*h.width/max(1.f,h.len));
                float f=sat(t/max(.001f,t0));
                p*=.035f+.965f*f*f*(3-2*f);
            }
#endif
            #ifdef MOBICAT_ATELIER
            p*=m.g.press(t);
#endif
            float pressure=p*force;

            int lane=clamp(int((lat+1)*.5f*G),0,G-1);
            if(h.m){
                lane=m.owner[rodSample(m,lat,t)];
                if(lane<0)continue;
            }
            m.hits[y*m.w+x]={bytecase(255*t),bytecase(125*pressure)};
            int slot=lane*steps+min(int(t*steps),steps-1);
            float charge=h.load*(1.22f-.29f*t)*p*(.67f+.33f*width)*min(1.35f,force*1.37f);
            if(h.tool==KNIFE)charge*=.77f+2.35f*sq(sat((lat-.70f)*3.33f));
            float lay=max(0.f,charge+sat(charge/10)*sat(1-pt.h/24)*(5-pt.tooth*.05f));
            if(seed>=9){
                float fibre=(lat+1)*min(72.f,h.width*1.15f)+1.5f*sinf(9*t+seed);
                int band=floorf(fibre);
                float oil=lerp(noise(band,seed+51),noise(band+1,seed+51),fibre-band);
                float bite=sat(.5f+(pt.tooth-100)*.032f);
                lay*=max(0.f,1.22f+(1-sat((h.load-18)/52.f))*(1.85f*oil+.68f*bite-1.63f-.45f*abs(lat)-.23f*t));
                if(comb && h.width>3)lay*=sat((oil-.29f)*2.4f);
#ifdef MOBICAT_ATELIER
                if(turn && m.g.gain<.7f)lay*=sat(.05f+.53f*bite+oil);
#endif
            }
            if(turn){
                // The outer bundles carry less paint, in uneven tracks. They
                // carry the underlying film across the boundary of the mark.
                float r=(lat+1)*min(46.f,h.width*.49f)+.48f*sinf(8*t+seed);
                int band=floorf(r);
                float bundle=lerp(noise(band,seed+613),noise(band+1,seed+613),r-band);
                float shoulder=sat(1-lat*lat);
                float release=sat((1.07f-t)*2.3f);
#ifdef MOBICAT_MODELING
                // A full modeling brush has fewer bare channels than a rake.
                float delivery=touchdown?.65f+.61f*bundle:.29f+1.23f*bundle;
                lay*=powf(shoulder,1.12f)*delivery*(.14f+.86f*release);
#else
                lay*=powf(shoulder,1.12f)*(.29f+1.23f*bundle)*(.14f+.86f*release);
#endif
            }
            float lift=min(68.f,s.oil.h)*min(.75f,grab*pressure)*mobile(h.clock-s.stamp);
            if(turn)lift*=.67f+.33f*t;
            float weight=min(1.6f,pressure)*(.72f+.56f*noise(lane,88));
            hits.push_back({id,slot,lay,lift,weight});
        }
    }
    // Stable counting sort. No dependence on worker schedule or tile boundaries.
    vector<Slice> slice(lanes*steps);
    for(auto &tile:tiles)for(auto &r:tile){
        auto &v=slice[r.slot];v.end++;v.demand+=r.incoming;v.weight+=r.weight;
    }
    int count=0;double demand=0;
    for(auto &v:slice){int n=v.end;v.start=v.end=count;count+=n;demand+=v.demand;}
    vector<HitSample> hits(count);
    for(auto &tile:tiles)for(auto &r:tile)hits[slice[r.slot].end++]=r;
    tiles.clear();
    // Explicit finite fresh load if requested. Otherwise meter the gesture's dose.
    double available=op.limit<0?demand:min(demand,double(op.limit)/dV);
    vector<Budget> totals(lanes);
    bool record=m.special&&!trial&&h.load==0;
    if(record)colors.assign(lanes*steps,0);
#ifdef MOBICAT_MODELING
    // Synchronize neighboring strips every four slices, outside the pixel loop.
    #ifdef MOBICAT_ATELIER
    if(h.load>0)loadBrush(m,op,slice,steps,available);
    auto &charge=box.charges[op.brush];
#endif
    vector<double> budget(lanes);
    for(int l=0;l<lanes;l++){
        double left=demand>0?available/demand:0;
        for(int i=0;i<steps;i++)budget[l]+=slice[l*steps+i].demand*left;
    }
    double strength=crossflow && !stain && !comb && op.exchange>.1f
        ? .32*sat(force*dwell)*sat(op.exchange)*(1-.6*charged) : 0;
    int batch=strength>0?4:steps;
    #pragma omp parallel if(count>12000)
    {
      for(int start=0;start<steps;start+=batch){
        if(start){
            #pragma omp single
            {
                int first=(start/batch)&1;
                couple(brush,strength,first);
                couple(brush,strength,1-first);
            }
        }
        #pragma omp for schedule(static)
        for(int l=0;l<lanes;l++){
          auto &tank=brush.strip[l];auto &b=totals[l];
          float fresh[B];
          for(int j=0;j<B;j++)fresh[j]=lerp(h.k[j],h.k2[j],(l+.5f)/lanes);
          for(int i=start;i<min(start+batch,steps);i++){
#else
    #pragma omp parallel for schedule(static) if(count>12000)
    for(int l=0;l<lanes;l++){
        auto &tank=brush.strip[l];auto &b=totals[l];
        float fresh[B];
        for(int j=0;j<B;j++)fresh[j]=lerp(h.k[j],h.k2[j],(l+.5f)/lanes);
        double left=demand>0?available/demand:0;
        double budget=0;
        for(int i=0;i<steps;i++)budget+=slice[l*steps+i].demand*left;
        for(int i=0;i<steps;i++){
#endif
            auto &v=slice[l*steps+i];if(v.weight<=0)continue;
            float clock=h.clock+(i+.5f)*distance/h.speed;
            float rate=distance*dwell*min(1.4f,force)*(.27f+.13f*noise(l,19))/(.55f+h.body);
            // A portion of what the brush lifted travels several millimeters.
            if(turn)rate*=.65f;
            // Old paint is discharged before this slice picks up. A very small
            // following stroke cannot empty a broad brush into a single pixel.
            double q=min(tank.held.v*(1-exp(-rate))*mobile(clock-tank.stamp),
                         v.weight*double(turn?29.f-12.f*charged:18.f-14.f*charged));
            float picked[B];double age=tank.stamp;
            tank.held.draw(q,picked);
            b.returned+=q;
            if(record&&q>0){
                Point tint{};
                for(int j=0;j<B;j++)tint.band[j]=bytecase(255*sqrtf(reflect(picked[j],100,0,.12012f)));
                colors[i*lanes+l]=pack(rgb(tint));
            }
#ifdef MOBICAT_MODELING
            double take=min(budget[l],v.demand);
            #ifdef MOBICAT_ATELIER
            if(h.load>0){
                auto &lane=charge[l];
                // A depleted charge transitions into dry brush over the
                // remainder of the path instead of cutting off in a line.
                double fraction=lane.v/max(1e-10,budget[l]);
                take=min({take,lane.v,take*fraction*(1.06-.12*i/steps)});
                lane.draw(take,fresh);
            }
#endif
#ifdef MOBICAT_ATELIER
            budget[l]-=min(budget[l],v.demand);
#else
            budget[l]-=take;
#endif
#else
            double take=min(budget,v.demand);
            budget-=take;
#endif
            double ratio=v.demand>0?take/v.demand:0;
            b.fresh.put(take,fresh);
            Mass pickup;
            double timeSum=0;
            for(int n=v.start;n<v.end;n++){
                const auto &hit=hits[n];
                auto &s=skin[hit.id];auto &pt=canvas[hit.id];
                float lay=hit.incoming*ratio,carry=q*hit.weight/v.weight;
                pickup.put(hit.lift,s.oil.k);
                timeSum+=double(hit.lift)*s.stamp;
                s.oil.h-=hit.lift;
                // Fresh strokes cover lower strata. Unloaded feathering leaves
                // that wet layer accessible. Only the exposed skin can be lifted.
                if(lay>0){
                    float openness=mobile(clock-s.stamp);
                    float active=op.exchange*openness*min(7.f,s.oil.h)*expf(-lay*.13f)*min(1.f,force*dwell);
                    if(turn){
                        // Shallow contact works the exposed skin. A dense load
                        // covers more than a broken one. Never create pigment.
                        float depth=(4.5f+13.f*min(1.5f,force*dwell))*op.exchange;
                        active=min(s.oil.h,depth)*openness/(1+lay*.11f);
                    }
                    lock(s,max(0.f,s.oil.h-active),b.locked);
                }
                double stamp=s.oil.h*double(s.stamp)+lay*double(clock)+carry*age;
                add(s.oil,picked,carry);
                add(s.oil,fresh,lay);
                if(s.oil.h>0)s.stamp=stamp/s.oil.h;
                pt.h+=lay+carry-hit.lift;
                if(stain)lock(s,s.oil.h,b.locked); // set tinted ground

            }
            if(pickup.v>0){
                tank.stamp=(tank.stamp*tank.held.v+timeSum)/(tank.held.v+pickup.v);
                tank.held.merge(pickup);b.pickup+=pickup.v;
            }
#ifdef MOBICAT_MODELING
          }
        }
      }
    }
#else
        }
    }
#endif
    if(h.m && !stain && op.exchange>0)
        liftPatch(m,brush,totals);
    double fed=0,returned=0,lifted=0,held=0;
    for(auto &b:totals){
        supplied.merge(b.fresh);buried.merge(b.locked);
        fed+=b.fresh.v;returned+=b.returned;lifted+=b.pickup;
    }
    for(auto &l:brush.strip)held+=l.held.v;
    m.feed=(fed+returned)*dV;m.sink=lifted*dV;m.cnt=count;
    if(trial)return;
#ifdef MOBICAT_ATELIER
    record18(m,op,fed);
#endif
    if(record){
        ofstream tips("transfer"+to_string(h.idx)+".bin",ios::binary);
        // The macro renderer still expects 64 columns per time sample.
        if(lanes==G)tips.write((char*)colors.data(),colors.size()*sizeof(U));
        else for(int i=0;i<steps;++i){
            U row[G]{};
            for(int l=0;l<G;++l)row[l]=colors[i*lanes+(2*l+1)*lanes/(2*G)];
            tips.write((char*)row,sizeof row);
        }
    }
    ledger<<h.idx<<","<<fed*dV<<","<<lifted*dV<<","<<returned*dV<<","<<discarded*dV<<","<<held*dV<<","<<inventory()*dV<<endl;
}
void audit(double canvasVolume){
    Mass end=buried;
    end.merge(waste);
    for(auto &kv:rackState)for(auto &l:kv.second.strip)end.merge(l.held);
    vector<Mass> rows(N);
    #pragma omp parallel for
    for(int y=0;y<N;y++)for(int x=0;x<N;x++){
       auto &a=skin[y*N+x].oil;
       if(a.h>0)rows[y].put(a.h,a.k);
       if(!(a.h>=0&&canvas[y*N+x].h>=-.001f))abort();
    }
    for(auto &r:rows)end.merge(r);
    double err=0;
    for(int j=0;j<B;j++)err=max(err,abs(end.k[j]-supplied.k[j])/max(1.,supplied.k[j]));
    double balance=(canvasVolume+inventory()+waste.v-supplied.v)*dV;
    cerr<<setprecision(10)<<"fresh_ul "<<supplied.v*dV<<" brush_ul "<<inventory()*dV
        <<" wipe_ul "<<waste.v*dV<<" volume_error_ul "<<balance<<" skin_error_ul "<<(end.v-supplied.v)*dV
        <<" max_band_relative_error "<<err<<endl;
    if(abs(balance)>1.e-5*max(1.,supplied.v*dV)||abs(end.v-supplied.v)>1e-5*max(1.,supplied.v)||err>1.e-5)
        throw runtime_error("Wet-film balance failed");
}
} // wetfilm
namespace wetfilm {
inline void push(int first,int second,float v,float clock){
    Skin &a=skin[first],&b=skin[second];
    float q=min(v,a.oil.h)*mobile(clock-a.stamp);
    if(q<=0)return;
    b.stamp=lerp(b.stamp,a.stamp,q/(b.oil.h+q));
    move(a.oil,b.oil,q);
    canvas[first].h-=q;canvas[second].h+=q;
}
void squeeze(Mark& m){
 auto h=m.h;
 float slip=fluid(110*h.pressure,h.yield,h.body,.62f);
 // Four disjoint face sweeps include the interfaces between CPU tiles.
 for(int pass=0;pass<4;pass++){
  int vert=pass/2,delta=vert?N:1,step=vert?m.w:1;
  #pragma omp parallel for schedule(dynamic,32) if(m.bins.size()>150)
  for(int b=0;b<int(m.bins.size());b++){
   if(m.bins[b].empty())continue;
   int x0=b%m.cols*T,y0=b/m.cols*T;
   for(int y=y0+vert*(pass%2);y<min(y0+T,m.b-m.t-vert);y+=1+vert)
    for(int x=x0+(1-vert)*(pass%2);x<min(x0+T,m.w-1+vert);x+=2-vert){
     int id=y*m.w+x;auto &i=m.hits[id],&j=m.hits[id+step];
     if(!(i.p|j.p))continue;
     Point &a=canvas[(y+m.t)*N+m.l+x],&q=canvas[(y+m.t)*N+m.l+x+delta];
     float drive=(i.p-j.p)*.42f+.051f*(a.top()-q.top());
     if(abs(drive)<.45f)continue;
     Point &src=drive>0?a:q,&dst=drive>0?q:a;
     float v=min(.17f*min(src.h,108.f),abs(drive)*slip*.35f);
     push(&src-canvas.data(),&dst-canvas.data(),v,h.clock);
    }
  }
 }
 // Expand steep wet fronts into six slabs. The underlying paint stays put.
 long long active=0;
 Cmd c={};c.side=c.w=c.h=8;c.quality=4;c.drag=.48f;c.yield=h.yield;c.body=h.body;
 #pragma omp parallel for schedule(dynamic,24) if(m.bins.size()>150) reduction(+:active)
 for(int b=0;b<int(m.bins.size());b++){
  if(m.bins[b].empty())continue;
  int x0=b%m.cols*T,y0=b/m.cols*T;
  for(int y=y0;y<y0+T;y+=8)for(int x=x0;x<x0+T;x+=8){
   int base=y*m.w+x,off=(m.t+y)*N+m.l+x;
   float hi=0,lo=1e6f;int peak=0;
   for(int k=0;k<64;k+=3){
      float z=canvas[off+k/8*N+k%8].h;
      hi=max(hi,z);lo=min(lo,z);peak=max(peak,int(m.hits[base+k/8*m.w+k%8].p));
   }
   if(peak<6 || hi<42)continue;
   Cell cell[64]={};
   for(int k=0;k<64;k++){
    Point &a=canvas[off+k/8*N+k%8];Cell &d=cell[k];
    auto p=m.hits[base+k/8*m.w+k%8];
    d.pressure=p.p/125.f;auto &s=skin[off+k/8*N+k%8];
    d.layer[2]=s.oil;d.skin=1-mobile(h.clock-s.stamp);


    // Cross-cell slip has already been integrated in the global face pass.
    // Solve local pressure equalisation in the translating brush frame.
    d.dx=d.dy=0;
    if(h.m && p.p){
        float t=p.time/255.f;
        auto q=sample(m,t);
        float lat=((off%N+k%8+.5f-q.x)*(-q.uy)+(off/N+k/8+.5f-q.y)*q.ux)/max(.1f,q.w);
        float traction=m.drag[rodSample(m,lat,t)]*d.pressure;
        d.dx=q.ux*traction;
        d.dy=q.uy*traction;
    }
   }
   if(!volume_pass(0,c,cell,0))continue;
   active++;
   for(int k=0;k<64;k++){
    Point &a=canvas[off+k/8*N+k%8];auto &f=cell[k].layer[2];
    auto &s=skin[off+k/8*N+k%8];
    a.h+=f.h-s.oil.h;
    s.oil=f;
   }
  }
 }
 m.bricks=active;
 // Capillary response of the top coat to relief in the paint below.
 // Use all interfaces, including those between transient volume blocks.
 for(int pass=0;pass<8;pass++){
   int stage=pass<4?pass:7-pass;
   int vert=stage/2,delta=vert?N:1,step=vert?m.w:1;
   #pragma omp parallel for schedule(dynamic,32) if(m.bins.size()>150)
   for(int b=0;b<int(m.bins.size());b++){
     if(m.bins[b].empty())continue;
     int x0=b%m.cols*T,y0=b/m.cols*T;
     for(int y=y0+vert*(stage%2);y<min(y0+T,m.b-m.t-vert);y+=1+vert)
      for(int x=x0+(1-vert)*(stage%2);x<min(x0+T,m.w-1+vert);x+=2-vert){
       int id=y*m.w+x;auto &i=m.hits[id],&j=m.hits[id+step];
       if(!i.p||!j.p)continue;
       Point &a=canvas[(y+m.t)*N+m.l+x],&b=canvas[(y+m.t)*N+m.l+x+delta];
       float slope=a.top()-b.top(),yield=.07f*h.yield;
       if(abs(slope)<yield)continue;
       float v=copysignf(min(.12f*min(a.h,b.h),(abs(slope)-yield)*.134f*slip*sat(min(i.p,j.p)*.014f)),slope);
       int A=&a-canvas.data(),D=&b-canvas.data();
       if(v>0)push(A,D,v,h.clock);else push(D,A,-v,h.clock);
      }
   }
 }

 #pragma omp parallel for if(m.bins.size()>150)
 for(int y=m.t;y<m.b;y++)for(int x=m.l;x<m.r;x++)updateOptics(y*N+x);
}
}
