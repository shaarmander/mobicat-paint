// Sparse deposition pages accompany each spatial pose. Mechanics uses the
// mean paint height at each board sample, optics resolves the individual marks.
struct Ink {unsigned char r,g,b,a;};
struct Page {Ink pixels[1024];};
static constexpr int stride=1024;
int density=0;
vector<int> directory=vector<int>(stride*stride,-1);
vector<Page> pages;
vector<float> altitude=vector<float>(1000000);
vector<float> bendZ=vector<float>(1000000);
float low=0,high=surfaceCeiling;
template<class Read>
void readCloth(Read &read){
    Cloth fabric;
    read(fabric.z,sizeof(fabric.z));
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
    low=*min_element(fabric.z,fabric.z+Cloth::count)-.05f;
    high=*max_element(fabric.z,fabric.z+Cloth::count)+surfaceCeiling;
    if(!isfinite(low)||!isfinite(high)||low< -100||high>100)throw runtime_error("fabric excursion");
    // Only refresh this grid for displayed frames.
    cloth=fabric;
}
Cloth cloth;
void prepare(){
    #pragma omp parallel for
    for(int y=0;y<n;y++)for(int x=0;x<n;x++){
        int i=y*n+x;
        bendZ[i]=cloth.at(x,y);
        altitude[i]=bendZ[i]+film[i].h;
    }
}
Ink texel(int x,int y)const{
    if(x<0||x>=density*1000||y<0||y>=density*1000)return {};
    int page=directory[(y>>5)*stride+(x>>5)];
    if(page<0)return {};
    return pages[page].pixels[(y&31)*32+(x&31)];
}
V linen(float x,float y,V half)const{
    int i=clamp(int(x),1,998),j=clamp(int(y),1,998),k=i+j*n;
    float nx=(bendZ[k-1]-bendZ[k+1])*.5f,ny=(bendZ[k-n]-bendZ[k+n])*.5f;
    float u=x*density-.5f,v=y*density-.5f;
    int a=floorf(u),b=floorf(v);
    float fx=u-a,fy=v-b;
    Ink p=texel(a,b),q=texel(a+1,b),r=texel(a,b+1),s=texel(a+1,b+1);
    auto dye=[](Ink c){return V{float(c.r),float(c.g),float(c.b)}*(c.a/255.f);};
    V pigment=mix(mix(dye(p),dye(q),fx),mix(dye(r),dye(s),fx),fy);
    float coverage=mix(mix(float(p.a),float(q.a),fx),mix(float(r.a),float(s.a),fx),fy)/255;
    // Interlaced thread crowns with a slight irregularity in pitch. Fade
    // the weave to its area average when individual threads are subpixel.
    float lod=sat((W/(cam.eye.z+1)-.95f)*.45f);
    float tx=4.75f*x+.25f*sinf(y*.8f)+.12f*sinf(x*3.1f);
    float ty=5.5f*y+.16f*sinf(x*.66f)+.22f*cosf(y*2.1f);
    float over=sinf(tx)*sinf(ty);
    float weave=(.45f+.55f*over)*cosf(2*tx)+(.45f-.55f*over)*sinf(2*ty);
    float grain=hash2(int(x*9),int(y*9));
    float clothShade=lod*(12*weave+5*over+4*grain)+4*hash2(i,j);
    V color=(V{240,218,177}+V{1,.94f,.83f}*clothShade)*(1-coverage)+pigment;
    float light=(.95f-.66f*nx-.46f*ny)/sqrtf(1+nx*nx+ny*ny);
    float shadowing=shadow[(int(y*.5f)+50)*S+int(x*.5f)+50];
    float gx=lod*(p.a-q.a+r.a-s.a)*.0017f,gy=lod*(p.a+q.a-r.a-s.a)*.0017f;
    nx+=gx+.15f*weave;ny+=gy+.12f*over;
    float spec=sat((nx*half.x+ny*half.y+half.z)/sqrtf(1+nx*nx+ny*ny));
    spec*=spec;spec*=spec;spec*=spec;spec*=spec;
    float glint=coverage*(7*lod*weave+42*spec-14*gx-18*gy);
    return (color*light+V{.9f,1,1}*glint)*(1-shadowing*.54f);
}
// Section camera. Clip the foreground at a fixed board Y, expose a
// 1.4-unit hem at the cut, and leave all recorded fiber positions intact.
float cut=0;
bool section(V dir,float &z,V &col)const{
    if(!cut||dir.y>=-.01f)return false;
    float depthAtCut=(cut-cam.eye.y)/dir.y;
    V p=cam.eye+dir*depthAtCut;
    float h=triangleHeight(p.x,p.y,n,[&](int k){return altitude[k];});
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
