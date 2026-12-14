// Included in Studio. Keep wet inventory per segment and a dry residue counter.
struct Tool {
    vector<Hair> bundle;
    vector<PadCell> cells;
    string shape,material;
    float wear=0,reach=0;
    bool pad() const{return !cells.empty();}
    float width=0,last=0,parked=0,heading=0;
    double residue=0;
    bool used=false;
    double wet() const{
        double total=0;
        for(const Hair &b:bundle)for(auto &f:b.paintAt)total+=f.h;
        for(auto &cell:cells)total+=cell.film.h;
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
#ifdef CANVAS_3B
                f.state.cure+=(1-f.state.cure)*fraction;
#endif
            }
            b.stock=0;
            for(auto &f:b.paintAt)b.stock+=f.h;
        }
        for(auto &cell:cells){
            float dry=cell.film.h*fraction;
            residue+=dry;cell.film.h-=dry;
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
#ifdef CANVAS_3B
        cloth.step();detail.step(cloth,medium);
#endif
        if(cinema)airborne(i,n);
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
    string shape,material;
    float wear=0;
    if(name=="off"||!(in>>d)||!(d>=1&&d<=500)||name.size()>40)
        throw runtime_error("invalid named brush");
    if(in>>shape){
        if(!(in>>material)||(!(in>>ws).eof()&&(!(in>>wear)||!(wear>=0&&wear<=1)||in>>tail)))
            throw runtime_error("tool name width shape material [wear]");
    }
    if(!rack.count(name)&&rack.size()>=32)throw runtime_error("brush rack full");
    auto &t=rack[name];
    if(t.width){
        if(t.width!=d || t.shape!=shape || t.material!=material || t.wear!=wear || (!t.pad() && forced && forced!=int(t.bundle.size())))
            throw runtime_error("use another name for a different tool specification");
    }else{
        t.last=clock;t.width=d;
        float span=max(1.f,d*scale);
        int count=forced?forced:clamp(int(2.28f*span)+4,12,2400);
        t.shape=shape;t.material=material;t.wear=wear;
        if(shape=="knife"||shape=="sponge"||shape=="rag"){
            makePad(t,span);tool=&t;return;
        }
        if(!shape.empty()){
            buildBrush(t,span);tool=&t;return;
        }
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
    // Two pigment wells meet at a signed transverse coordinate on the tuft.
    bool split=cmd=="side_dip";
    V other{};
    float seam=0;
    if(split){
        string hex;
        if(t.pad()||!(in>>hex>>seam)||!(seam>=-1&&seam<=1))
            throw runtime_error("side_dip minusColor splitPosition plusColor dose (brush only)");
        other=pigment(rgb(hex));cmd="dip";
    }
    float f=1;
    if(cmd=="dip"&&!(in>>col))throw runtime_error("dip RRGGBB amount");
    if((cmd!="rinse"&&!(in>>f))||in>>tail||!(f>=0&&f<=(cmd=="dip"?3.f:1.f)))
        throw runtime_error("invalid brush service parameter");
    if(t.pad()){servicePad(t,cmd,col,f);return;}
    V k{};
    if(cmd=="dip")k=pigment(rgb(col));
    if(cmd=="rinse"){removed+=t.residue;t.residue=0;}
    Film pool;
    if(cmd=="stir"){
        for(auto &b:t.bundle)for(auto &cell:b.paintAt){
#ifdef CANVAS_3B
            pool.receive(cell.k,cell.h,cell.state);
#else
            pool.receive(cell.k,cell.h);
#endif
        }
        k=pool.k;
    }
    for(auto &b:t.bundle){
        if(cmd=="dip"){
            V charge=split&&b.u<seam?other:k;
            // Add a finite dose, first filling exposed tips. No implicit purge.
            float left=min(b.initial*f,max(0.f,3*b.initial-b.stock));
            input+=left;
            for(int j=N;j>0;j--){
                Film &cell=b.paintAt[j];
                float cap=j==N?6*scale:b.initial*.066f;
                float fill=min(left,max(0.f,cap-cell.h));
                #ifdef CANVAS_3B
                cell.receive(charge,fill,detail.recipe);
#else
                cell.receive(charge,fill);
#endif
                left-=fill;
            }
            #ifdef CANVAS_3B
            b.paintAt[0].receive(charge,left,detail.recipe);
#else
            b.paintAt[0].receive(charge,left);
#endif
        }else for(Film &cell:b.paintAt){
            if(cmd=="stir"){
                cell.k=mix(cell.k,k,f);
#ifdef CANVAS_3B
                cell.state.blend(pool.state,f);
#endif
            }
            else {float out=f*cell.h;cell.h-=out;removed+=out;}
        }
        b.stock=0;
        for(auto &cell:b.paintAt)b.stock+=cell.h;
    }
}

void buildBrush(Tool &t,float span){
    Head head=headSpec(t.shape);
    int count=forced?forced:clamp(int(2.28f*span*head.density)+4,16,3200);
    t.reach=max(5.f,span*head.length+2*scale);
    t.bundle.resize(count);
    for(int i=0;i<count;i++){
        Hair &b=t.bundle[i];
        auto mat=fiberType(t.material=="mixed"?(noise()<0?"hog":"sable"):t.material);
        float u=2*(i+.5f+.42f*noise())/count-1,v=noise();
        if(!head.square){
            // Equal-area disk samples, denser toward the belly in projection.
            float a=i*2.39996323f+.16f*noise(),r=sqrtf(.5f+.5f*u);
            u=r*cosf(a);v=r*sinf(a);
        }
        if(t.shape=="comb")u=roundf(4*u)*.23f+.031f*noise();
        if(t.shape=="fan")u+=(roundf(u*8)/8-u)*(.42f+t.wear*.44f);
        float radial=min(1.f,u*u+v*v);
        float cut=head.square?u*u:radial;
        if(t.shape=="filbert")cut=1-sqrtf(1-radial);
        if(t.shape=="dagger"||t.shape=="deerfoot")cut=(1-u)*.5f;
        float shortening=head.crown*cut+.005f*noise()+t.wear*.092f*abs(noise());
        b.u=u*(t.shape=="fan"?.37f:1);b.v=v*head.depth;
        float across=-head.convergence*span*.5f*u;
        float fore=-max(0.f,head.convergence)*span*.5f*b.v;
        float height=t.reach*(1-shortening);
        b.rest=sqrtf(height*height+across*across+fore*fore)/N;
        b.slant=across/height;b.rake=fore/height;
        float gauge=mat.gauge*(1+.12f*noise());
        b.baseRadius=.55f*gauge;b.tipRatio=mat.tip;
#ifdef CANVAS_3B
        if(detail.sub)b.baseRadius*=.74f;
#endif
        b.stiff=mat.modulus*gauge*gauge*gauge*gauge;
        for(int j=1;j<N;j++){
            float d=1-(1-mat.tip)*j/N;
            b.bend[j]=max(.012f,d*d*d*d);
        }
#ifdef CANVAS_3B
        // Integrate lever arm / EI along the rod to obtain the lowest
        // loaded bending mode. Normalize only the angular shape.
        for(int j=1;j<N;j++)
            b.mode[j]=b.mode[j-1]+(1-float(j)/N)/b.bend[j];
        for(int j=1;j<N;j++)b.mode[j]/=b.mode[N-1];
#endif
        b.curve=(mat.curl+.07f*t.wear)*noise();
        b.split=(noise()+1)*.5f<mat.flags+.23f*t.wear?(.4f+.18f*noise())*gauge:0;
        b.grip=mat.release*(1+.17f*noise());b.wick=mat.wick;
        b.initial=scale*(130+span/scale*.57f)*2.28f*span/count*mat.hold*(1+.15f*noise());
        b.stock=0;
    }
}
