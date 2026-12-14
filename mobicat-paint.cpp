// Mobicat Paint Engine - a thin, mobile surface layer over a dry painting.
#include <array>
// Coordinates use a 1000-unit board. Film thickness and time use studio units.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>
#include <random>
#include <map>
using namespace std;

struct V {
    float x=0,y=0,z=0;
    V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
    V operator*(float t)const{return {x*t,y*t,z*t};}
    V operator/(float t)const{return *this*(1/t);}
    float norm()const{return sqrtf(x*x+y*y+z*z);}
    float length()const{return sqrtf(x*x+y*y);}
};
float sat(float x){return clamp(x,0.f,1.f);}
V mix(V a,V b,float t){return a+(b-a)*t;}
// Three-channel K/S proxy. Each channel stands for a broad reflectance band.
// A toe limits over-darkening from nearly black digital swatches.
float ks(float s){
    float r=(clamp(s,0.f,255.f)+35)/290;
    return (1-r)*(1-r)/(2*r);
}
float refl(float k){return 290/(1+k+sqrtf(k*(k+2)))-35;}
V pigment(V s){return {ks(s.x),ks(s.y),ks(s.z)};}
V visible(V k){return {refl(k.x),refl(k.y),refl(k.z)};}
V rgb(string s){
    if(s.size()!=6||s.find_first_not_of("0123456789abcdefABCDEF")!=string::npos)
        throw runtime_error("expected six hex digits");
    int n=stoi(s,nullptr,16);
    return {float(n>>16),float((n>>8)&255),float(n&255)};
}
#ifdef CANVAS_3B
#include "oil-units.h"
#endif
struct Film {
    V k; float h=0;
#ifdef CANVAS_3B
    Binder state;
    void receive(V color,float amount,Binder source={}){
        if(amount>0)state.blend(source,amount/(h+amount));
#else
    void receive(V color,float amount){
#endif
        if(amount<=0)return;
        h+=amount;
        k=mix(k,color,amount/h);
    }
};
#include "materials.h"
struct Medium {
    // Mobility after yielding, stress threshold, tuft cohesion and lift length.
    float fluid=.64f,yield=.12f,cohesion=.58f,lift=.78f;
};
struct Settings {
    float load=1,pickup=.32,flex=1,roll=0,tilt=.25,spread=.17,pressure=1;
};
#include "toolkit.h"
#include "fibers.h"
#include "surface.h"
#include "gesture.h"
#include "motor.h"
struct Box{
    int l=10000,u=10000,r=-1,d=-1;
    void add(int x,int y){
        l=min(l,x-2); r=max(r,x+2); u=min(u,y-2); d=max(d,y+2);
    }
};
#ifdef CANVAS_3B
#include "cloth.h"

#include "fiber-contact.h"
#include "elastic.h"
#include "pigment-grid.h"
#include "filaments.h"
#include "local-oil.h"
#endif
struct Studio {
#ifdef CANVAS_3B
    Cloth cloth;
    PigmentGrid detail;
    void idle(int ms){
        for(int k=0;k<ms;k++){cloth.step();detail.step(cloth,medium);advanceVideo(1);}
    }
#endif
    Medium medium;
    Gesture gesture;
    #include "rack.h"
    #include "reel.h"
    bool meter=false;
    void finishGesture(Settings s){
        if(gesture.keys.size()<2 || gesture.keys.back().t!=100)
            throw runtime_error("gesture needs keys from 0 to 100 percent");
        ++number;
        dab=Box{};
        if(gesture.carry!=bool(tool) || (tool && tool->width!=gesture.diameter))
            throw runtime_error("use carry and the selected diameter for a named tool");
        if(tool && tool->pad() && (trace||record))
            throw runtime_error("fiber trace is only available for brushes");
        if(arm.mode && arm.ready){
            auto &k=gesture.keys.front();
            float gap=(V{k.x,k.y,0}-arm.goal).length();
            approach(112+int(.49f*gap));
        }
        if(tool)tool->ageTo(clock);
        simulate({},gesture.diameter*scale,0,s,gesture.color,gesture.alpha);
        settle();
        shot={};
        gesture.ms=0;
    }
    void advanceVideo(int ms){
        elapsed+=ms*.024*tempo;
        int n=int(elapsed+1e-9);
        if(n>0){show(n);elapsed-=n;}
    }
    int maxFibers=0,steps=0,collisions=0,hashLinks=0;
    float maxDepth=0, maxStrain=0;
    double lifted=0;
    int forced=0;
    struct Pose{V root;float yaw,tilt,roll;};
    vector<Pose> poses;
    bool trace=false,record=false;
    void poseStroke(stringstream &ss, Settings s){
        string name;float width,strength;
        if(!(ss>>name>>strength>>width)||width<1||width>500||strength<0||strength>100)
            throw runtime_error("handle color strength diameter");
        vector<V> proxy;
        Pose p;
        poses.clear();
        while(ss>>p.root.x){
            if(!(ss>>p.root.y>>p.root.z>>p.yaw>>p.tilt>>p.roll)||
                abs(p.root.x)>3000||abs(p.root.y)>3000||p.root.z<0||p.root.z>3000||
                abs(p.tilt)>65||abs(p.yaw)>720||abs(p.roll)>360)
                throw runtime_error("handle expects X Y Z yaw tilt roll");
            p.root=p.root*scale;
            float len=max(6.f,.75f*width*scale+3.5f);
            if(p.root.z<len*.32f)throw runtime_error("ferrule too low");
            poses.push_back(p);
            proxy.push_back({p.root.x,p.root.y,width*scale});
        }
        if(poses.size()<2)throw runtime_error("at least two poses");
        ++number;dab=Box{};
        simulate(proxy,width*scale,100.f,s,rgb(name),strength/100.f);
        settle();clock+=1;poses.clear();
    }
    float waterDose=1;
    void choose(string name){
        if(number)throw runtime_error("choose the paint before the first stroke");
        V before=paint.ground;
        selectPaint(name);
        for(auto &p:board)p.ground=p.ground+(paint.ground-before);
        box.add(0,0);box.add(w-1,w-1);
    }
    Box dab;
    double levelled=0,exchanged=0;
    int w,number=0,frames=0;
    float scale,clock=0,tempo=1;
    double elapsed=0;
    bool video;
    vector<Pixel> board;
    vector<unsigned char> bytes;
    Box box;
    mt19937 rng{142857};
    float noise(){return float(rng())*4.656612873e-10f-1;}
    double input=0,spent=0,taken=0,pushed=0,remaining=0;
    Studio(int n,bool vid):w(n),scale(n/1000.f),video(vid),board(w*w),bytes(w*w*3){
        box.add(0,0);box.add(w-1,w-1);
        for(int y=0;y<w;y++)for(int x=0;x<w;x++){
            Pixel &p=board[y*w+x];
            float a=x/scale,b=y/scale;
            p.tooth=.63f*noise()+.35f*sinf(2.15f*a+.6f*sinf(b*.18f))+
                .32f*sinf(b*2.2f+.26f*sinf(a*.72f))+.2f*cosf((a+b)*.83f);
            float v=4*sinf(.011f*a+.005f*b)+2*noise();
            p.ground=paint.ground+V{v,v,v};
        }
    }
    void age(Pixel &p){
        float dt=clock-p.last;
        if(dt>0){
            float dry=dt*paint.drying;
            p.bind(p.surface.h*(1-expf(-dry*(1+.25f*p.tooth*paint.water))));
            p.water*=expf(-1.25f*dry);
            p.last=clock;
        }
    }
    void render(){
        auto height=[&](int i){
            const Pixel &p=board[i];
            return .83f*p.top()+.11f*p.tooth;
        };
        for(int y=max(0,box.u);y<=min(w-1,box.d);y++)
        for(int x=max(0,box.l);x<=min(w-1,box.r);x++){
            int i=y*w+x;
            Pixel &p=board[i];
            float dx=(height(x==0?i:i-1)-height(x==w-1?i:i+1));
            float dy=(height(y==0?i:i-w)-height(y==w-1?i:i+w));
            float slope=(dx*.56f+dy*.83f)/sqrtf(1+.7f*(dx*dx+dy*dy));
            float light=clamp(-slope*13,-16.f,17.f)+p.tooth*3.8f;
            float shine=sat(-slope-.20f);
            light+=shine*shine*18*paint.gloss*sat(p.surface.h*1.7f);
            V c=p.view();
            bytes[3*i]=clamp(c.x+light,0.f,255.f);
            bytes[3*i+1]=clamp(c.y+light,0.f,255.f);
            bytes[3*i+2]=clamp(c.z+light,0.f,255.f);
        }
        box=Box{};
    }
    void show(int n=1){
        if(!video)return;
        Box patch=box;
        render();
        while(n-->0){
            if(cinema)emitShot();
            if(spatial){emitPatch(patch);patch=Box{};}
            else if(fwrite(bytes.data(),1,bytes.size(),stdout)!=bytes.size())throw runtime_error("video pipe closed");
            frames++;
        }
    }
    void save(string filename){
#ifdef CANVAS_3B
        if(filename=="/dev/null")return;
        detail.still(bytes);
#else
        box.add(0,0);box.add(w-1,w-1);render();
#endif
        FILE *out=fopen(filename.c_str(),"wb");
        if(!out)throw runtime_error("cannot write PPM");
        fprintf(out,"P6\n%d %d\n255\n",w,w);
        fwrite(bytes.data(),1,bytes.size(),out);fclose(out);
    }
    // Edge-split thin film step. A and B are updated together. Equal-volume
    // pigment exchange is separate from the net down-gradient volume flux.
    void edge(Pixel &a,Pixel &b){
        if(a.mark!=number && b.mark!=number && (!wash()||a.water+b.water<.35f))return;
        if(wash() && a.water+b.water<.003f)return;
        age(a);age(b);
        auto &x=a.surface,&y=b.surface;
        if(x.h+y.h<.0001f)return;
        if(wash()){
            // Water moves down its concentration gradient. Pigment follows a
            // fraction of the flux, with more retained in rough paper.
            Pixel &src=a.water>b.water?a:b, &dst=a.water>b.water?b:a;
            float flux=(src.water-dst.water)*.19f*clamp(1+.27f*dst.tooth,.4f,1.5f);
            float stain=src.surface.h*flux/(.04f+src.water)*(.8f+.12f*src.tooth);
            dst.surface.receive(src.surface.k,stain);
            src.surface.h-=stain;
            src.water-=flux;dst.water+=flux;
            levelled+=stain;
        }
        float shear=.5f*((a.mark==number?a.contact:0)+(b.mark==number?b.contact:0));
        float dh=(x.h-y.h)+.18f*(a.relief-b.relief)+.095f*(a.tooth-b.tooth);
        float stress=fabsf(dh)+.42f*shear;
        if(stress<=medium.yield*paint.yield)return;
        float q=stress-medium.yield*paint.yield;
        // Effective viscosity falls with shear. Limit flux at steep steps.
        float mobility=medium.fluid*paint.mobility*(wash()?sat(a.water+b.water+.05f):1.f)*(q/(.28f+q));
        Film &high=dh>0?x:y,&low=dh>0?y:x;
        float out=min(high.h*.23f,.18f*mobility*fabsf(dh)*sat(high.h*2));
        high.h-=out;
        low.receive(high.k,out);
        levelled+=out;
        float shared=.14f*mobility*min(x.h,y.h)*sat(shear*1.5f);
        if(shared>0){
            V delta=(y.k-x.k)*shared;
            x.k=x.k+delta/x.h;
            y.k=y.k-delta/y.h;
            exchanged+=shared;
        }
    }
    void settle(){
        if(dab.r<0||medium.fluid==0)return;
        int pad=wash()?14:0;
        int x0=max(0,dab.l-pad),y0=max(0,dab.u-pad);
        int x1=min(w-1,dab.r+pad),y1=min(w-1,dab.d+pad);
        for(int pass=0;pass<(wash()?5:2);pass++){
            for(int axis=0;axis<2;axis++){
                bool vert=axis^(pass&1);
                for(int phase=0;phase<2;phase++){
                    int parity=phase^(pass&1);
                    for(int y=y0+(vert?parity:0);y<=y1-int(vert);y+=vert?2:1)
                    for(int x=x0+(vert?0:parity);x<=x1-int(!vert);x+=vert?1:2){
                        int i=y*w+x;
                        edge(board[i],board[i+(vert?w:1)]);
                    }
                }
            }
        }
        box.add(x0,y0);box.add(x1,y1);
    }
    // A contact transfers finite volume. Picked-up material enters a small
    // mixing zone at the tip. Fresh paint feeds that zone from the ferrule.
    void contact(Film &tip,float saturation,int x,int y,float weight,int sx,int sy,const Settings &s){
        if(weight<=.001f||x<0||y<0||x>=w||y>=w)return;
        Pixel &p=board[y*w+x];
        if(gesture.ms && p.mark==number)age(p);
        if(p.mark!=number){
            age(p);p.mark=number;p.contact=0;
        }
        float f=weight*(1+paint.grain*p.tooth);
        if(paint.water>0){
            float dose=paint.water*waterDose*f;
            p.water=min(2.f,p.water+dose);
            lifted+=p.lift(dose*1.45f);
        }
        dab.add(x,y);
        float exposed=f/(1+1.32f*p.contact);
        p.contact+=f;
        box.add(x,y);
        float stress=f*2.5f+.62f*p.contact;
        float excess=max(0.f,stress-medium.yield*paint.yield);
        float flow=medium.fluid*paint.mobility*excess/(.21f+excess);
        float grab=p.surface.h*min(.52f,exposed*s.pickup*paint.pickup*(.33f+1.8f*flow));
        if(grab>0){
            p.surface.h-=grab;
            tip.receive(p.surface.k,grab);
            taken+=grab;
        }
        // Push mobile paint sideways along the projected outward normal.
        float shove=p.surface.h*min(.38f,s.spread*exposed*flow*2);
        int X=x+sx,Y=y+sy;
        if(shove>0&&X>=0&&Y>=0&&X<w&&Y<w){
            Pixel &q=board[Y*w+X];
            age(q);
            q.surface.receive(p.surface.k,shove);
            p.surface.h-=shove;
            pushed+=shove;
        }

        float release=min(tip.h,f*(.10f+.90f*saturation)+
            (.15f+.22f*flow)*grab+min(.35f*tip.h,f*.33f)*(1-saturation));
        if(release<=0)return;
        // Excess film stays on the canvas beneath the moving surface.
        float cap=wash()?4.f:.94f;
        if(p.surface.h+release>cap)p.bind(p.surface.h+release-cap);
        p.surface.receive(tip.k,release);
        spent+=release;
        tip.h-=release;
    }
    #include "pads.h"
    #include "solve.h"
    void stroke(V color,float alpha,const vector<V>& pts,Settings s){
        ++number;dab=Box{};
        float length=0,width=0;
        vector<V> path{pts.front()};
        auto get=[&](int n){return pts[clamp(n,0,int(pts.size())-1)];};
        for(int k=0;k+1<int(pts.size());k++){
            V a=get(k-1),b=get(k),c=get(k+1),d=get(k+2);
            width=max({width,b.z,c.z});
            int n=1+int(((c-b).length()+abs(c.z-b.z)*.5f)/.79f);
            for(int i=1;i<=n;i++){
                float t=float(i)/n,q=t*t,f=q*t;
                V p=a*(-.5f*t+q-.5f*f)+b*(1-2.5f*q+1.5f*f)+
                    c*(.5f*t+2*q-1.5f*f)+d*(.5f*f-.5f*q);
                length+=(p-path.back()).length();
                path.push_back(p);
            }
        }
        if(length<.01f||width<=0)throw runtime_error("empty path");
        simulate(path,width,length,s,color,alpha);
        settle();

        clock+=.19f+.002f*length/scale;
    }
    void audit(){
        double mass=0;
        for(auto &p:board)mass+=p.surface.h+p.soluble.h+p.relief;
#ifdef CANVAS_3B
        mass=detail.inventory()+bridges.volume()+liquid.volume();pushed=detail.flow;
        if(detail.sub)oilReport();
#endif
        double stored=0;
        for(auto &it:rack)stored+=it.second.wet()+it.second.residue;
        double err=abs(mass+stored+removed+remaining-input)/max(1.,input);
        cerr<<paint.name<<" peak-fibers "<<maxFibers<<" steps "<<steps<<" contacts "<<collisions
            <<" neighbors "<<hashLinks<<" lifted "<<lifted<<" peak-relative-stretch "<<maxStrain<<"\n";
        cerr<<number<<" strokes, "<<frames<<" frames. Film "<<mass<<" loaded "<<input
            <<" stored "<<stored<<" removed "<<removed<<" discarded "<<remaining<<" pickup "<<taken<<" displaced "<<pushed
            <<" levelled "<<levelled<<" exchanged "<<exchanged<<" relative mass error "<<err<<'\n';
        if(!isfinite(err)||err>1.e-4)throw runtime_error("volume balance");
    }
};
#ifdef OIL_STATION
#include "practice/station.h"
#include "atelier/session.h"
#endif
int main(int argc,char**argv){
    int line=0;
    try{
        if(argc<3)throw runtime_error("mobicat-paint width output.ppm [video] < painting");
        int w=stoi(argv[1]);
        if(w<128||w>4096)throw runtime_error("width must be 128..4096");
        Studio a(w,argc>3&&string(argv[3])=="video");
        a.spatial=argc>3&&string(argv[3])=="spatial";
        a.cinema=a.spatial||(argc>3&&string(argv[3])=="cinema");
        a.video|=a.cinema;
        a.trace=argc>3&&string(argv[3])=="trace";
        a.meter=argc>3&&string(argv[3])=="meter";
        if(a.meter)cout<<"stroke,label,ms,x,y,pressure,yaw,tilt,roll,contact,fibers,net_paint,speed\n";
        a.record=argc>3&&string(argv[3])=="record";
        if(argc>4)a.choose(argv[4]);
#ifdef CANVAS_3B
        bool study=false;
#ifdef OIL_STATION
        study=argc>3&&string(argv[3])=="study";
        Session session;
        istringstream trial;
        if(study&&!next_trial(a,trial))return 0;
#endif
        if(w!=1000||string(paint.name)!="oil"||!(study||a.spatial||a.trace||a.meter))
            throw runtime_error("canvas-paint requires 1000, oil and spatial|meter|trace");
#endif
        if(argc>5){
            a.motion=fopen(argv[5],"wx");
            if(!a.motion)throw runtime_error("motion CSV must be a new file");
            fputs("frame,stroke,air,ms,step,goal_x,goal_y,elbow_x,elbow_y,shoulder_rad,wrist_x,wrist_y,elbow_rad,pinch_x,pinch_y,wrist_rad,grip_x,grip_y,finger_rad,tip_x,tip_y,lag,active,count,flex,wet\n",a.motion);
        }
        bool started=false;
        Settings brush;
        string row;
#ifdef OIL_STATION
        istream &source=study?static_cast<istream&>(trial):cin;
#else
        istream &source=cin;
#endif
        while(getline(source,row)){
            line++;
            stringstream ss(row);
            string cmd;
            if(!(ss>>cmd)||cmd[0]=='#')continue;
            if(a.gesture.ms){
                if(cmd=="at")a.gesture.append(ss);
                else if(cmd=="end" && (ss>>ws).eof())a.finishGesture(brush);
                else throw runtime_error("expected at or end");
                continue;
            }
#ifdef CANVAS_3B
#ifdef OIL_STATION
            if(!study&&cmd=="preview"){session.branch(a,source);continue;}
            if(!study&&cmd=="look"){session.look(a,ss);continue;}
            if(study&&cmd=="observe"){sample_window(a);continue;}
#endif
            if(cmd=="oil_solver"){
                int hz;string extra;
                if(started||a.detail.mesh.ready||!a.rack.empty()||!(ss>>hz)||ss>>extra||
                   (hz!=1000&&hz!=2000&&hz!=4000))
                    throw runtime_error("oil_solver 1000|2000|4000 before ground preparation");
                a.detail.sub=hz/1000;
                a.detail.mesh.physical=true;
                continue;
            }
            if(cmd=="surface3d"){
                string extra;
                if(!a.detail.sub||started||ss>>extra)
                    throw runtime_error("surface3d requires oil_solver before the first action");
                a.liquid.enabled=true;continue;
            }
            if(cmd=="lift_mm"){
                string extra;
                if(!a.detail.sub||!(ss>>a.liftMM)||ss>>extra||a.liftMM<0||a.liftMM>30)
                    throw runtime_error("lift_mm 0..30");
                continue;
            }
            if(cmd=="recipe"){
                string extra;Binder b;
                if(!a.detail.sub||!(ss>>b.body>>b.solid>>b.structure)||ss>>extra||
                   min({b.body,b.solid,b.structure})<0||max({b.body,b.solid,b.structure})>1)
                    throw runtime_error("recipe body pigment_fraction structure (0..1)");
                a.detail.recipe=b;continue;
            }
            if(cmd=="prime"||cmd=="coat"){
                if(started)throw runtime_error("prepare canvas before painting");
                a.detail.prepare(cmd,ss,a.input);continue;
            }
            if(cmd=="support"){
                string kind,tail;int density;
                if(started||a.detail.mesh.ready||!(ss>>kind>>density)||ss>>tail||
                   (density!=4&&density!=8&&density!=16&&density!=32))
                   throw runtime_error("begin with support rigid|tight|loose 4|8|16|32");
                a.cloth.set(kind);a.detail.density=density;continue;
            }
            if(cmd=="handle"||cmd=="paint"||cmd=="rest"||cmd=="@"||
               (cmd=="gesture"&&(!a.tool||a.tool->pad()||a.tool->shape.empty())))
                throw runtime_error("use named fiber brushes, timed gestures and wait_ms");
#endif
            if(cmd=="motor"){
                string mode,tail;
                if(!(ss>>mode)||ss>>tail)throw runtime_error("motor off|normal|loose|firm");
                int id=mode=="normal"?1:mode=="loose"?2:mode=="firm"?3:mode=="off"?0:-1;
                if(id<0)throw runtime_error("unknown motor mode");
                if(!id)a.arm=Arm{};
                a.arm.mode=id;continue;
            }
            if(cmd=="tool"){a.selectTool(ss);continue;}
            if(cmd=="side_dip"||cmd=="wipe"||cmd=="rinse"||cmd=="dip"||cmd=="stir"){
                a.service(cmd,ss);continue;
            }
            if(cmd=="paint"){string name;ss>>name;a.choose(name);continue;}
            if(cmd=="handle"&&a.tool)throw runtime_error("use tool off first");
            if(cmd=="handle"){a.poseStroke(ss,brush);continue;}
            if(cmd=="water"){if(!(ss>>a.waterDose)||a.waterDose<0||a.waterDose>2)throw runtime_error("water 0..2");continue;}
            if(cmd=="fibers"){if(!(ss>>a.forced)||a.forced<0||a.forced>4096)throw runtime_error("fibers 0..4096");continue;}
            if(!started){
#ifdef CANVAS_3B
                a.detail.mesh.prepare();
#endif
                a.show(10);started=true;
            }
            if(cmd=="status"&&argc>3&&string(argv[3])=="pipe"){a.describe();continue;}
            if(cmd=="snapshot"&&argc>3&&string(argv[3])=="pipe"){
                a.render();fwrite(a.bytes.data(),1,a.bytes.size(),stdout);fflush(stdout);continue;
            }
            if(cmd=="gesture"){a.gesture.begin(ss);continue;}
            if(cmd=="wait_ms"){
                int ms;
                string tail;
                if(!(ss>>ms)||ss>>tail||ms<0||ms>30000)throw runtime_error("invalid wait_ms");
                a.clock+=ms*.001f;
#ifdef CANVAS_3B
                a.idle(ms);
#else
                a.advanceVideo(ms);
#endif
                continue;
            }
            if(cmd[0]=='!'){
                a.tempo=stof(cmd.substr(1));
                if(!(a.tempo>0 && a.tempo<=100))throw runtime_error("invalid tempo");
                continue;
            }
            if(cmd[0]=='@'){a.show(stoi(cmd.substr(1)));continue;}
            if(cmd=="rest"){float t;if(!(ss>>t)||t<0)throw runtime_error("invalid rest");a.clock+=t;continue;}
            if(cmd=="medium"){
                auto &m=a.medium;
                if(!(ss>>m.fluid>>m.yield>>m.cohesion>>m.lift)||
                    min({m.fluid,m.yield,m.cohesion,m.lift})<0||
                    max({m.fluid,m.yield,m.cohesion,m.lift})>1)
                    throw runtime_error("medium parameters must be in [0,1]");
                continue;
            }
            if(cmd=="brush"){
                if(!(ss>>brush.load>>brush.pickup>>brush.flex>>brush.roll>>brush.tilt>>brush.spread>>brush.pressure)
                    ||min({brush.load,brush.pickup,brush.flex,brush.tilt,brush.spread,brush.pressure})<0)
                    throw runtime_error("invalid brush");
                continue;
            }
#ifdef CANVAS_3B
            throw runtime_error("expected a timed gesture on the canvas");
#endif
            if(a.tool)throw runtime_error("use tool off before legacy strokes");
            V c;
            if(cmd=="mix"){
                string left,right;float f;
                if(!(ss>>left>>right>>f))throw runtime_error("bad mix");
                c=visible(mix(pigment(rgb(left)),pigment(rgb(right)),sat(f)));
            }else c=rgb(cmd);
            float opacity;
            if(!(ss>>opacity)||opacity<0||opacity>100)throw runtime_error("bad strength");
            vector<V> pts;
            float x,y,z;
            while(ss>>x){
                if(!(ss>>y>>z)||z<0||z>500||abs(x)>3000||abs(y)>3000)throw runtime_error("bad control point");
                pts.push_back(V{x,y,z}*a.scale);
            }
            if(pts.size()<2)throw runtime_error("missing control points");
            a.stroke(c,opacity/100,pts,brush);
        }
#ifdef OIL_STATION
        if(session.preview)_exit(1);
#endif
        if(a.gesture.ms)throw runtime_error("unterminated gesture");
        if(a.motion && fclose(a.motion))throw runtime_error("motion CSV write failed");
        a.show(60);a.save(argv[2]);a.audit();
        return 0;
    }catch(exception &e){cerr<<"Line "<<line<<" - "<<e.what()<<'\n';return 1;}
}
