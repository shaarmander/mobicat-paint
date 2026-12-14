// Included in Studio. Keep wet inventory per segment and a dry residue counter.
struct Tool {
    vector<Hair> bundle;
    float width=0,last=0,parked=0,heading=0;
    double residue=0;
    bool used=false;
    double wet() const{
        double total=0;
        for(const Hair &b:bundle)for(auto &f:b.paintAt)total+=f.h;
        return total;
    }
    void ageTo(float now){
        float dt=now-last;
        if(dt<=0)return;
        float fraction=1-expf(-dt*paint.drying*.32f);
        for(auto &b:bundle){
            for(auto &f:b.paintAt){
                float dry=f.h*fraction;
                residue+=dry; f.h-=dry;
            }
            b.stock=0;
            for(auto &f:b.paintAt)b.stock+=f.h;
        }
        last=now;
    }
};
map<string,Tool> rack;
Tool *tool=nullptr;
Arm arm;
FILE *motion=nullptr;
int motionTick=0;
double removed=0;
void logMotion(bool flying,int tick,int active,int count){
    if(!motion)return;
    if(motionTick++%4 && tick!=0 && tick!=gesture.ms)return;
    fprintf(motion,"%d,%d,%d,%d,%d,%.3f,%.3f",frames,number,flying,tick,motionTick-1,arm.goal.x,arm.goal.y);
    for(int i=0;i<4;i++)fprintf(motion,",%.3f,%.3f,%.5f",arm.joint[i].x,arm.joint[i].y,arm.q[i]);
    fprintf(motion,",%.3f,%.3f,%.3f,%d,%d,%.3f,%.3f\n",arm.tip().x,arm.tip().y,arm.lag,
            active,count,arm.deflection.length(),tool?tool->wet():0.);
}
void approach(int n){
    auto first=gesture.keys.front();
    V begin=arm.goal,end={first.x,first.y,0};
    // Allow a folded elbow to settle before lowering the brush.
    int elapsedMs=0;
    for(int i=1;i<=n+750;i++){
        elapsedMs=i;
        arm.drive(mix(begin,end,Arm::ease(sat(i/(n*.82f)))),gesture.diameter,0,true);
        auto orientation=first;
        arm.orient(orientation,false);
        advanceVideo(1);
        logMotion(true,i,0,0);
        if(i>=n && arm.lag<1)break;
    }
    clock+=elapsedMs*.001f;
}
void selectTool(stringstream &in){
    string name,tail;
    float d;
    if(!(in>>name))throw runtime_error("tool name diameter or tool off");
    if(name=="off" && (in>>ws).eof()){tool=nullptr;return;}
    if(name=="off"||!(in>>d)||in>>tail||!(d>=1&&d<=500)||name.size()>40)
        throw runtime_error("invalid named brush");
    if(!rack.count(name)&&rack.size()>=32)throw runtime_error("brush rack full");
    auto &t=rack[name];
    if(!t.bundle.empty()){
        if(t.width!=d || (forced && forced!=int(t.bundle.size())))
            throw runtime_error("use another name for a different brush size or fiber count");
    }else{
        t.last=clock;t.width=d;
        float span=max(1.f,d*scale);
        int count=forced?forced:clamp(int(2.28f*span)+4,12,2400);
        t.bundle.resize(count);
        for(int i=0;i<count;i++){
            Hair &b=t.bundle[i];
            b.u=2*(i+.5f+.36f*noise())/count-1;
            b.v=noise()*sqrtf(max(0.f,1-b.u*b.u));
            b.rest=max(6.f,.75f*span+3.5f)*(1-.123f*(.79f*b.u*b.u+.13f*b.v*b.v+.047f*noise()))/N;
            b.stiff=1+.28f*noise();b.grip=(1+.21f*noise())*(noise()>.91f?.5f:1);
            b.initial=scale*(130+span/scale*.57f)*2.28f*span/count*(1+.25f*noise());
            b.stock=0;
        }
    }
    tool=&t;
    t.ageTo(clock);
}
void service(string cmd,stringstream &in){
    if(!tool)throw runtime_error("select a tool first");
    Tool &t=*tool;
    t.ageTo(clock);
    string col,tail;
    float f=1;
    if(cmd=="dip"&&!(in>>col))throw runtime_error("dip RRGGBB amount");
    if((cmd!="rinse"&&!(in>>f))||in>>tail||!(f>=0&&f<=(cmd=="dip"?3.f:1.f)))
        throw runtime_error("invalid brush service parameter");
    V k{};
    if(cmd=="dip")k=pigment(rgb(col));
    if(cmd=="rinse"){removed+=t.residue;t.residue=0;}
    if(cmd=="stir"){
        Film pool;
        for(auto &b:t.bundle)for(auto &cell:b.paintAt)pool.receive(cell.k,cell.h);
        k=pool.k;
    }
    for(auto &b:t.bundle){
        if(cmd=="dip"){
            // Add a finite dose, first filling exposed tips. No implicit purge.
            float left=min(b.initial*f,max(0.f,3*b.initial-b.stock));
            input+=left;
            for(int j=N;j>0;j--){
                Film &cell=b.paintAt[j];
                float cap=j==N?6*scale:b.initial*.066f;
                float fill=min(left,max(0.f,cap-cell.h));
                cell.receive(k,fill);
                left-=fill;
            }
            b.paintAt[0].receive(k,left);
        }else for(Film &cell:b.paintAt){
            if(cmd=="stir")cell.k=mix(cell.k,k,f);
            else {float out=f*cell.h;cell.h-=out;removed+=out;}
        }
        b.stock=0;
        for(auto &cell:b.paintAt)b.stock+=cell.h;
    }
}
