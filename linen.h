// The camera intersects the same 4x mesh as the rods, plus membrane Z.
// Sparse 5-byte pigment samples supply colour, coverage and wet gloss.
struct Ink {unsigned char r,g,b,a,wet;};
struct Page {Ink pixels[1024];};
static constexpr int stride=1024;
int density=0;
vector<int> directory=vector<int>(stride*stride,-1);
vector<Page> pages;
static constexpr int side=4000;
vector<float> altitude=vector<float>(side*side);
vector<float> top=vector<float>(side*side);
float gesso[1000],stats[8];
bool oil=false,local=false;
struct Parcel{V p;float volume;V color;float angle;};
static_assert(sizeof(Parcel)==32);
vector<Parcel> parcels;
struct Filament {V a,b,color;float r;};
vector<Filament> threads;
float low=0,high=surfaceCeiling;
template<class Read>
void readCloth(Read &read){
    Cloth fabric;
    read(fabric.z,sizeof(fabric.z));
    read(stats,sizeof(stats));read(gesso,sizeof(gesso));
    int info[2];read(info,sizeof(info));
    density=info[0];
    if((density!=4&&density!=8&&density!=16&&density!=32)||info[1]<0||info[1]>stride*stride)
        throw runtime_error("invalid tile format");
    for(int i=0;i<info[1];i++){
        int id;read(&id,4);
        if(id<0||id>=stride*stride)throw runtime_error("bad tile index");
        if(directory[id]<0){directory[id]=pages.size();pages.emplace_back();}
        read(&pages[directory[id]],sizeof(Page));
    }
    int patch[4];read(patch,sizeof(patch));
    int x=patch[0],y=patch[1],w=patch[2],h=patch[3];
    if(w||h){
        if(min({x,y,w,h})<0||w>side||h>side||x>side-w||y>side-h)
            throw runtime_error("bad surface rectangle");
        for(int j=y;j<y+h;j++)read(&top[j*side+x],w*4);
    }
    low=*min_element(fabric.z,fabric.z+Cloth::count)-.16f;
    high=*max_element(fabric.z,fabric.z+Cloth::count)+1.f;
    if(oil){
        float values[12];read(values,sizeof(values));high+=values[0]-1;
        int count;read(&count,4);
        if(local){
            if(count<0||count>200000)throw runtime_error("bad parcel count");
            parcels.resize(count);
            if(count)read(parcels.data(),count*sizeof(Parcel));
        }else{
            if(count<0||count>4096*8)throw runtime_error("bad bridges");
            threads.resize(count);
            if(count)read(threads.data(),count*sizeof(Filament));
        }
    }
    if(!isfinite(low)||!isfinite(high)||low< -100||high>100)throw runtime_error("fabric excursion");
    // Only refresh this grid for displayed frames.
    cloth=fabric;
}
Cloth cloth;
void prepare(){
    #pragma omp parallel for
    for(int y=0;y<side;y++){
        for(int x=0;x<side;x+=40){
            int i=y*side+x;
            int j=(y/40)*101+x/40;
            float a=cloth.z[j],b=cloth.z[j+1],c=cloth.z[j+101],d=cloth.z[j+102];
            float v=(y%40)*.025f;
            for(int t=0;t<40;t++){
                float u=t*.025f;
                float h=u+v<=1?(1-u-v)*a+u*b+v*c:(u+v-1)*d+(1-v)*b+(1-u)*c;
                altitude[i+t]=top[i+t]+h;
            }
        }
    }
}
Ink texel(int x,int y)const{
    if(x<0||x>=density*1000||y<0||y>=density*1000)return {};
    int page=directory[(y>>5)*stride+(x>>5)];
    if(page<0)return {};
    return pages[page].pixels[(y&31)*32+(x&31)];
}
V linen(float x,float y,V half)const{
    auto z=[&](float u,float v){return triangleHeight(4*u,4*v,side,[&](int k){return altitude[k];});};
    float lod=sat((W/(cam.eye.z+1)-.6f)*.33f);
    float d=.12f+.22f*(1-lod);
    float nx=(z(x-d,y)-z(x+d,y))/(2*d),ny=(z(x,y-d)-z(x,y+d))/(2*d);
    float u=x*density-.5f,v=y*density-.5f;
    int a=floorf(u),b=floorf(v);
    float fx=u-a,fy=v-b;
    Ink p=texel(a,b),q=texel(a+1,b),r=texel(a,b+1),s=texel(a+1,b+1);
    auto dye=[](Ink c){return V{float(c.r),float(c.g),float(c.b)}*(c.a/255.f);};
    V pigment=mix(mix(dye(p),dye(q),fx),mix(dye(r),dye(s),fx),fy);
    float coverage=mix(mix(float(p.a),float(q.a),fx),mix(float(r.a),float(s.a),fx),fy)/255;
    float fill=gesso[clamp(int(x),0,999)];
    float grain=hash2(int(x*12),int(y*12))*5+hash2(int(x*2),int(y*2))*2;
    V base=mix(V{223,186,133},V{253,246,222},fill)+V{1,.96f,.9f}*grain;
    V color=base*(1-coverage)+pigment;
    float wet=mix(mix(float(p.wet),float(q.wet),fx),mix(float(r.wet),float(s.wet),fx),fy)/255;
    float light=(.98f-.59f*nx-.37f*ny)/sqrtf(1+nx*nx+ny*ny);
    if(oil)light=max(.39f,light);
    float shadowing=shadow[(int(y*.5f)+50)*S+int(x*.5f)+50];
    float spec=sat((nx*half.x+ny*half.y+half.z)/sqrtf(1+nx*nx+ny*ny));
    spec*=spec;spec*=spec;spec*=spec;spec*=spec;spec*=spec;
    float glint=(5*coverage+86*wet)*spec;
    return (color*light+V{.9f,1,1}*glint)*(1-shadowing*.54f);
}
// Section camera. Clip the foreground at a fixed board Y, expose a
// 1.4-unit hem at the cut, and leave all recorded fiber positions intact.
float cut=0;
bool section(V dir,float &z,V &col)const{
    if(!cut||dir.y>=-.01f)return false;
    float depthAtCut=(cut-cam.eye.y)/dir.y;
    V p=cam.eye+dir*depthAtCut;
    float h=triangleHeight(p.x*4,p.y*4,side,[&](int k){return altitude[k];});
    float under=h-p.z;
    if(under<0 && dir.z<-.035f && cam.eye.z/-dir.z<depthAtCut+600)return false;
    if(under>=0 && under<1.45f){
        z=depthAtCut;
        float a=.83f+.065f*cosf(3.6f*p.x)+.045f*hash2(int(9*p.x),int(5*under));
        col=V{228,184,124}*(a-.16f*under);
        if(under<.21f)col=V{255,231,181};
    }else{
        z=1.e6f;
        float t=expf(-.025f*abs(p.z));
        col=V{17,28,36}+V{21,30,30}*t;
    }
    return true;
}
