// CPU perspective camera for the native spatial replay. Units are board units.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <vector>
#include <string>
#include <stdexcept>
using namespace std;
using byte3=array<unsigned char,3>;
constexpr float pi=3.14159265f;
struct V{
    float x=0,y=0,z=0;
    V operator+(V a)const{return {x+a.x,y+a.y,z+a.z};}
    V operator-(V a)const{return {x-a.x,y-a.y,z-a.z};}
    V operator*(float k)const{return {x*k,y*k,z*k};}
    float dot(V a)const{return x*a.x+y*a.y+z*a.z;}
    float mag()const{return sqrtf(dot(*this));}
    V unit()const{return *this*(1/max(1.e-6f,mag()));}
};
#include "surface.h"
template<class T> T mix(T a,T b,float t){return a+(b-a)*t;}
float sat(float x){return clamp(x,0.f,1.f);}
float sq(float v){return v*v;}
float soft(float x){x=sat(x);return x*x*(3-2*x);}
unsigned char channel(float x){return (unsigned char)clamp(x,0.f,255.f);}
byte3 rgb(V p){return {channel(p.x),channel(p.y),channel(p.z)};}
float hash2(int x,int y){
    unsigned h=unsigned(x)*92837111u+unsigned(y)*689287499u;
    h^=h>>16;h*=0x7feb352du;h^=h>>15;h*=0x846ca68bu;h^=h>>16;
    return float(h)*(2.f/4294967296.f)-1;
}
float noise(float x,float y){
    int i=floorf(x),j=floorf(y);
    return mix(mix(hash2(i,j),hash2(i+1,j),soft(x-i)),mix(hash2(i,j+1),hash2(i+1,j+1),soft(x-i)),soft(y-j));
}
struct Pose{float stroke,phase,active,count,width;V root,axis;float cr,sr,press,cells;};
#ifdef CANVAS_3B
#include "cloth.h"
constexpr int links=24;
constexpr unsigned magic=0x3443504d;
#else
constexpr int links=8;
constexpr unsigned magic=0x3243504d;
#endif
struct Hair{V pt[links+1],color;float load,rootRadius,tipRadius;};
static_assert(sizeof(Pose)==60 && sizeof(Hair)==(links*3+9)*4);
struct Texel{unsigned char r,g,b,wet;float height;};
static_assert(sizeof(Texel)==8);
struct Film{V c;float dx,dy,h,wet;};
struct Vertex{V p,c;};
struct Lens{
    V right,down,back,eye;
    float f,mid;
    void place(float x,float y,float z,float az,float angle,float span,int pixels){
        float a=az*pi/180,b=angle*pi/180;
        right={cosf(a),-sinf(a),0};
        down={sinf(a)*cosf(b),cosf(a)*cosf(b),-sinf(b)};
        back={sinf(a)*sinf(b),cosf(a)*sinf(b),cosf(b)};
        eye=V{x,y,z}+back*(span*1.65f);
        f=pixels*1.65f;mid=pixels*.5f;
    }
    V project(V p)const{
        V q=p-eye;float d=-q.dot(back),s=f/max(1.f,d);
        return {mid+q.dot(right)*s,mid+q.dot(down)*s,d};
    }
};
struct Scene{
    int W,n;
    float scale;
    vector<Texel> canvas;
    vector<Film> film;
    vector<byte3> frame;
    vector<float> depth;
    vector<Hair> hairs;
    Lens cam;
    Pose pose;
    static const int S=600,T=2048;
    vector<float> shadow,tmp;
    vector<byte3> table;
    Scene(int w,int res):W(w),n(res),scale(1000.f/res),canvas(n*n),film(n*n),
        frame(W*W),depth(W*W),shadow(S*S),tmp(S*S),table(T*T){
        // Baked wood, frame contact shadow and a broad shaft of window light.
        #pragma omp parallel for
        for(int j=0;j<T;j++)for(int i=0;i<T;i++){
            float x=(i-T*.5f)*1.55f+500,y=(j-T*.5f)*1.55f+500;
            float q=x*.94f-y*.34f,b=y*.94f+x*.34f;
            int plank=floorf((b+94)/291);
            float g=b+94-plank*291;
            float h=b+14*noise(q*.0019,b*.004)+7*sinf(q*.005f+plank)+3*noise(q*.004,b*.023);
            float grain=9*noise(q*.005,h*.13)+4*noise(q*.015,h*.5)+7*noise(q*.002,h*.023)
                        +8*hash2(plank,21)+2*hash2(i,j)+3*sinf(h*.68);
            float sep=min(g,291-g);
            grain-=33*sat(1-sep*.6f);grain+=6*sat(1-abs(sep-2.f));
            float dx=max({0.f,18-x,x-1018}),dy=max({0.f,29-y,y-1029});
            float ao=1-.73f*expf(-sqrtf(dx*dx+dy*dy)*.052f);
            float light=.76f+.26f*soft((690-x*.47f-y)/260)+.17f*soft((x*.8f+y-1370)/275);
            table[j*T+i]=rgb((V{70,45,33}+V{1,.83,.68}*grain)*(ao*light)+V{3,6,10});
        }
    }
#ifdef CANVAS_3B
    #include "linen.h"
    #include "liquid-light.h"
    #include "reconstruction.h"
#endif
    void ingest(FILE*in){
        auto read=[&](void *p,size_t bytes){
            if(bytes && fread(p,1,bytes,in)!=bytes)throw runtime_error("incomplete spatial stream");
        };
        read(&pose,sizeof(pose));
        if(!(pose.count>=0 && pose.count<=16384))throw runtime_error("bad brush count");
        hairs.resize(int(pose.count));read(hairs.data(),sizeof(Hair)*hairs.size());
        for(auto &h:hairs)for(auto &p:h.pt)p=p*scale;
        pose.root=pose.root*scale;pose.width*=scale;
#ifdef CANVAS_3B
        readCloth(read);return;
#endif
        int a[4];read(a,sizeof(a));int l=a[0],t=a[1],w=a[2],h=a[3];
        if(w==0||h==0)return;
        if(min({w,h,l,t})<0||w>n||h>n||l>n-w||t>n-h)throw runtime_error("bad rectangle");
        for(int j=t;j<t+h;j++)read(canvas.data()+j*n+l,w*sizeof(Texel));
        for(int j=max(0,t-1);j<min(t+h+1,n);j++)for(int i=max(0,l-1);i<min(l+w+1,n);i++){
            int k=j*n+i;
            auto p=canvas[k];
            float dx=.5f/scale*(canvas[i?k-1:k].height-canvas[i==n-1?k:k+1].height);
            float dy=.5f/scale*(canvas[j?k-n:k].height-canvas[j==n-1?k:k+n].height);
            film[k]={{float(p.r),float(p.g),float(p.b)},dx,dy,p.height,p.wet*.00392f};
        }
    }
    // Filtered projection of the brush onto the board from a softbox.
    void cast(V a,V b,float ra,float rb,float opacity){
        auto light=[](V p){return V{p.x+p.z*.57f,p.y+p.z*.38f,0}*.5f+V{50,50,0};};
        V A=light(a),B=light(b),v=B-A;
        float r=max(ra,rb)*.5f+1,inv=1/max(.001f,v.dot(v));
        for(int y=max(0,int(min(A.y,B.y)-r));y<=min(S-1,int(max(A.y,B.y)+r));y++)
        for(int x=max(0,int(min(A.x,B.x)-r));x<=min(S-1,int(max(A.x,B.x)+r));x++){
            V d=V{float(x),float(y),0}-A;
            float u=sat(d.dot(v)*inv);V off=d-v*u;
            float rad=mix(ra,rb,u)*.5f;
            float v0=opacity*sat(rad+.65f-off.mag())/(1.f+.006f*max(0.f,mix(a.z,b.z,u)));
            shadow[y*S+x]=max(shadow[y*S+x],v0);
        }
    }
    void soften(){
        for(int it=0;it<4;it++){
            int r=it<2?2:4;
            for(int j=0;j<S;j++){
                float s=0;
                for(int x=-r;x<S;x++){
                    if(x+r<S)s+=shadow[j*S+x+r];
                    if(x>r)s-=shadow[j*S+x-r-1];
                    if(x>=0)tmp[x*S+j]=s/(2*r+1);
                }
            }
            swap(tmp,shadow);
        }
    }
    V paper(float x,float y,V half)const{
#ifdef CANVAS_3B
        return linen(x,y,half);
#endif
        float u=clamp(x/scale,0.f,n-1.001f),v=clamp(y/scale,0.f,n-1.001f);
        int i=(int)u,j=(int)v;
        float a=u-i,b=v-j;
        const Film *p=&film[j*n+i];
        V color=mix(mix(p->c,p[1].c,a),mix(p[n].c,p[n+1].c,a),b);
        // Specular response from the gradients of actual stored oil thickness.
        float nx=p->dx,ny=p->dy;
        float spec=sat((nx*half.x+ny*half.y+half.z)/sqrtf(1+nx*nx+ny*ny));
        spec*=spec;spec*=spec;spec*=spec;spec*=spec;spec*=spec;spec*=spec;
        float sheen=(.08f+.92f*p->wet)*spec;
        float edge=min(min(x,1000-x),min(y,1000-y));
        float fade=.87f+.13f*sat(edge*.29f);
        float sh=shadow[(int(y*.5f)+50)*S+int(x*.5f)+50];
        float tint=1.034f-.055f*(x+y)*.0005f;
        V result=color*tint+V{1,.98f,.91f}*(sheen*24+clamp(-nx*9-ny*6,-8.f,10.f));
        return result*(fade*(1-.61f*sh));
    }
    // Intersect camera rays with exactly the same triangles as contact.
    // Walk the three grid-line families from above the highest possible
    // deposit. Within each interval the ray-to-triangle gap is linear.
    float rayDepth(V p,V dir)const{
        float inv=1/max(.01f,-dir.z);
#ifndef CANVAS_3B
        constexpr float high=surfaceCeiling,low=-.05f;
        constexpr int resolution=1;
#else
        constexpr int resolution=4;
#endif
        V start=(p-dir*(high*inv))*(resolution/scale);
        V step=dir*(resolution*inv/scale);
        float f[]={start.x,start.y,start.x+start.y};
        float slope[]={step.x,step.y,step.x+step.y};
        float next[3],stride[3];
        for(int i=0;i<3;i++){
            float u=f[i]-floorf(f[i]);
            stride[i]=1/max(1.e-8f,abs(slope[i]));
            next[i]=(slope[i]>0?1-u:u)*stride[i];
        }
        auto gap=[&](float t){
            return high-t-triangleHeight(start.x+t*step.x,start.y+t*step.y,
                                                  n*resolution,[&](int k){
#ifdef CANVAS_3B
                return altitude[k];
#else
                return film[k].h;
#endif
            });
        };
        float a=0,ga=gap(a);
        while(true){
            int i=next[0]<next[1]?0:1;
            if(next[2]<next[i])i=2;
            float b=min(next[i],high-low),gb=gap(b);
            if(gb<=0 || b>=high-low)
                return (high-a-(b-a)*(ga/max(ga-gb,1.e-9f)))*inv;
            next[i]+=stride[i];a=b;ga=gb;
        }
    }
    void ground(){
        V half=(cam.back+V{-.57f,-.38f,1}.unit()).unit();
        #pragma omp parallel for schedule(static)
        for(int y=0;y<W;y++){
            V row=cam.down*((y+.5f-cam.mid)/cam.f)-cam.back;
            for(int x=0;x<W;x++){
                int i=y*W+x;
                V dir=row+cam.right*((x+.5f-cam.mid)/cam.f);
                float z=cam.eye.z/max(.0001f,-dir.z);
                V p=cam.eye+dir*z;
                V col;
#ifdef CANVAS_3B
                if(section(dir,z,col)){}
                else
#endif
                if(p.x>=0&&p.x<1000&&p.y>=0&&p.y<1000){
                    float dz=rayDepth(p,dir);
                    p=p-dir*dz;z-=dz;
                    col=paper(clamp(p.x,0.f,999.99f),clamp(p.y,0.f,999.99f),half);
                }else{
                    // Intersect the four sides of the stretched linen support.
                    float dz=-38/min(-.001f,dir.z);
                    V q=p+dir*dz;
                    float ax=(clamp(p.x,0.f,1000.f)-p.x)/(abs(dir.x)<1.e-6f?1.e-6f:dir.x);
                    float ay=(clamp(p.y,0.f,1000.f)-p.y)/(abs(dir.y)<1.e-6f?1.e-6f:dir.y);
                    float r=max(ax,ay); V side=p+dir*r;
                    if(r>0 && r<=dz && side.x>=-.01f&&side.y>=-.01f&&side.x<=1000.01f&&side.y<=1000.01f){
                        float h=clamp(-side.z,0.f,38.f);z+=r;
                        float tooth=hash2(int(side.x+side.y),int(h));
                        col=V{169,140,110}*(.82f-.2f*h/38+tooth*.055f);
                        if(h<5)col=paper(side.x,side.y,half)*.68f;
                        if(h>31)col=V{69,43,27}*(1+.09f*tooth);
                        if(h>34&&h<36)col={157,98,44};
                    }else{
                        int tx=clamp(int((q.x-500)/1.55f+T*.5f),0,T-1);
                        int ty=clamp(int((q.y-500)/1.55f+T*.5f),0,T-1);
                        auto c=table[ty*T+tx];col={float(c[0]),float(c[1]),float(c[2])};
                        z+=dz;
                    }
                }
                float vignette=1-.066f*(sq((x-cam.mid)/cam.mid)+sq((y-cam.mid)/cam.mid));
                frame[i]=rgb(col*vignette);depth[i]=z;
            }
        }
    }
    void triangle(Vertex a,Vertex b,Vertex c){
        if(min({a.p.z,b.p.z,c.p.z})<2)return;
        int xl=max(0,int(min({a.p.x,b.p.x,c.p.x}))),yl=max(0,int(min({a.p.y,b.p.y,c.p.y})));
        int xr=min(W-1,int(max({a.p.x,b.p.x,c.p.x}))),yr=min(W-1,int(max({a.p.y,b.p.y,c.p.y})));
        V u=b.p-a.p,v=c.p-a.p;
        float det=u.x*v.y-u.y*v.x;
        if(abs(det)<1.e-6f)return;
        float id=1.f/det;
        for(int y=yl;y<=yr;y++)for(int x=xl;x<=xr;x++){
            float dx=x+.5f-a.p.x,dy=y+.5f-a.p.y;
            float r=(dx*v.y-dy*v.x)*id,s=(u.x*dy-u.y*dx)*id;
            if(r<0||s<0||r+s>1)continue;
            float z=a.p.z+u.z*r+v.z*s;
            int i=y*W+x;
            if(z<depth[i]){
                depth[i]=z;
                frame[i]=rgb(a.c+(b.c-a.c)*r+(c.c-a.c)*s);
            }
        }
    }
    // Tapered, depth-tested fiber capsules. Width and highlights are sampled
    // in camera space so a strand stays visible well below one pixel.
    void strand(V a,V b,float ra,float rb,V ca,V cb){
        if(a.z<1||b.z<1)return;
        V v=b-a;
        float inv=1/max(1.e-7f,v.x*v.x+v.y*v.y);
        float size=cam.f*2/(a.z+b.z),r=size*max(ra,rb)+.68f;
        int xl=max(0,int(min(a.x,b.x)-r)),yl=max(0,int(min(a.y,b.y)-r));
        int xr=min(W-1,int(max(a.x,b.x)+r)),yr=min(W-1,int(max(a.y,b.y)+r));
        for(int y=yl;y<=yr;y++)for(int x=xl;x<=xr;x++){
            float dx=x+.5f-a.x,dy=y+.5f-a.y;
            float t=sat((dx*v.x+dy*v.y)*inv);
            float radius=mix(ra,rb,t),rad=size*radius;
            float d=sq(dx-t*v.x)+sq(dy-t*v.y);
            if(d>sq(rad+.68f))continue;
            float z=a.z+t*v.z-sqrtf(max(0.f,radius*radius-d/(size*size)));
            int i=y*W+x;
            if(z>=depth[i])continue;
            float alpha=sat(rad+.68f-sqrtf(d))*min(1.f,rad*2);
            if(alpha>.36f)depth[i]=z;
            V back={float(frame[i][0]),float(frame[i][1]),float(frame[i][2])};
            frame[i]=rgb(mix(back,mix(ca,cb,t)*(1.03f-.34f*d/sq(rad+.68f)),alpha));
        }
    }
    V coat(V n,V view,int mat,float u){
        V light=V{-.57f,-.38f,1}.unit();
        float lam=sat(n.dot(light));
        V refl=n*(2*n.dot(view))-view;
        float spot=soft((refl.x+.76f)*11)*soft((-.24f-refl.x)*16)*soft((refl.z+.27f)*7);
        float glint=powf(sat(1-abs(refl.y-.51f)),35);
        float edge=powf(sat(1-abs(n.dot(view))),3.5f);
        if(mat==0){
            float grain=.5f+.5f*cosf(39*u);
            V lacquer={128+grain*19,37+grain*7,16};
            return lacquer*(.43f+.72f*lam)+V{207,227,235}*(spot*.19f+glint*.51f+edge*.27f);
        }
        V metal=mat==1?V{186,202,211}:V{248,177,79};
        float key=.22f+.50f*sat(.5f+.5f*refl.z)+.12f*lam;
        float band=soft((refl.x-.69f)*10)*soft((.94f-refl.x)*19);
        float dark=1-.59f*soft((refl.z+.21f)*32)*soft((.09f-refl.z)*18);
        return metal*(key*dark+.53f*band+.62f*spot+.23f*edge)+V{255,238,201}*(glint*.53f+.14f*spot);
    }
    void brush(){
        const auto &s=pose;
        fill(shadow.begin(),shadow.end(),0.f);
        if(!s.phase||hairs.empty()){ground();return;}
        V origin=s.root,axis=s.axis*(-1),normal=V{s.axis.y,-s.axis.x,0}.unit();
        V fore={normal.y,-normal.x,0};
        V across=normal*s.cr+fore*s.sr,along=fore*s.cr-normal*s.sr;
        const bool packed=getenv("MOBICAT_PACKED_VIEW")!=nullptr;
        if(packed){
            across=(across-axis*axis.dot(across)).unit();
            along=(along-axis*axis.dot(along)-across*across.dot(along)).unit();
        }
        float rx=0,ry=0;
        int idx=0;
        for(auto &b:hairs){
            V u=b.pt[0]-origin;
            rx=max(rx,abs(across.dot(u)));ry=max(ry,abs(along.dot(u)));
            if(++idx%2==0||hairs.size()<120)
                for(int j=0;j<links;j++)cast(b.pt[j],b.pt[j+1],mix(b.rootRadius,b.tipRadius,float(j)/links),
                     mix(b.rootRadius,b.tipRadius,float(j+1)/links),1);
        }
        rx=max(3.f,rx+1.15f);ry=max(2.5f,ry+1.15f);
        if(packed){
            rx=max(.88f,.50f*s.width+.36f);
            ry=max(.75f,ry-1.15f+.60f);
        }
        float neck=clamp(rx*.61f,packed?3.8f:5.6f,16.f);
        float h=clamp(s.width*.93f+29,44.f,164.f);
        float len=clamp(h*1.85f+272,340.f,535.f);
        cast(origin,origin+axis*h,.57f*(rx+ry),neck,1);
        cast(origin+axis*h,origin+axis*len,neck,neck*.53f,.83f);
        soften();
        ground();
        V light=V{-.57f,-.38f,1}.unit();
        idx=0;
        for(auto &b:hairs){
            V u=b.pt[0]-origin;
            float seed=hash2(++idx,53);
            float lighting=.72f+.17f*seed+.14f*u.dot(light)/rx;
            V body=(V{209,138,66}+V{31,26,17}*seed)*lighting;
            float wet=sat(b.load/max(.01f,2.f/scale));
            if(packed){
                // A 10 micron oil shell on the last link is optically saturated.
                V delta=b.pt[links]-b.pt[links-1];
                float volume=pi*.04f*(2*b.tipRadius+.04f)*sqrtf(delta.dot(delta))/.14f;
                wet=sat(b.load/max(.000001f,volume));
            }
            V tip=b.color*(.85f+.13f*seed)+V{8,8,6};
            V lastColor;
            V lastPt;
            for(int j=0;j<=links;j++){
                V pt=cam.project(b.pt[j]);
                float t=float(j)/links;
                float k=soft((t-.24f-.12f*seed)*1.8f)*(.69f+.31f*wet);
#ifdef CANVAS_3B
                if(oil)k*=wet;
#endif
                V color=mix(body*(.67f+.49f*sinf(t*3.14f)),tip,k);
                if(j){
                    float ra=mix(b.rootRadius,b.tipRadius,t-1.f/links);
                    float rb=mix(b.rootRadius,b.tipRadius,t);
                    strand(lastPt,pt,ra,rb,lastColor,color);
                }
                lastPt=pt;lastColor=color;
            }
        }
#ifdef CANVAS_3B
        for(auto &f:threads)liquid(f);
        if(local)freeSurface(true);
#endif
        // Elliptical clamp fitted to real strand roots. Blend its horizontal
        // section into the tilted shaft without detaching the ferrule.
        V side=(fore*axis.z+V{0,0,1}*sqrtf(max(0.f,1-axis.z*axis.z))).unit();
        V A=normal*s.cr+side*s.sr,B=side*s.cr-normal*s.sr;
        if(packed){A=across;B=along;}
        struct Ring{float dist,x,y;int mat;};
        vector<Ring> rings;
        auto clampRing=[&](float t,float r,int m){
            float k=soft((t-.09f)/.76f);
            rings.push_back({h*t,mix(rx*1.07f,neck,k)*r,mix(ry*1.08f,neck,k)*r,m});
        };
        clampRing(-.012f,.98f,2);clampRing(.004f,1.014f,2);clampRing(.034f,1.012f,2);
        clampRing(.044f,1,1);clampRing(.08f,1,1);clampRing(.1f,.98f,1);clampRing(.128f,1,1);
        for(int j=1;j<=12;j++)clampRing(.13f+j*.056f,1,1);
        for(float t:{.82f,.89f,.96f}){
            clampRing(t,1,1);clampRing(t+.008f,1.043f,2);clampRing(t+.024f,1.04f,2);clampRing(t+.031f,1,1);
        }
        clampRing(1,1,2);clampRing(1,.91f,0);
        auto handle=[&](float d,float r,int m){rings.push_back({d,neck*r,neck*r,m});};
        handle(h+6,.96f,0);handle(h+10,1,0);handle(h+13,1,2);
        handle(h+17,1,0);handle(h+19,1,2);handle(h+37,1.019f,0);
        for(int i=1;i<=10;i++)handle(mix(h+37,len-13,i*.1f),1.02f-.55f*i*.1f,0);
        handle(len-9,.45f,2);handle(len-4,.36f,2);handle(len,.02f,2);
        constexpr int M=96;
        array<Vertex,M> previous,current;
        for(size_t i=0;i<rings.size();i++){
            auto g=rings[i];float k=soft(g.dist/h*1.5f);
            V a=mix(across,A,k),b=mix(along,B,k);
            for(int j=0;j<M;j++){
                float q=2*pi*j/M,c=cosf(q),sn=sinf(q);
                V p=origin+axis*g.dist+a*(g.x*c)+b*(g.y*sn);
                V norm=(a*(c/g.x)+b*(sn/g.y)).unit();
                V e=(cam.eye-p).unit();
                current[j]={cam.project(p),coat(norm,e,g.mat,q)};
            }
            if(i)for(int j=0;j<M;j++){
                int k=(j+1)%M;
                triangle(previous[j],previous[k],current[k]);
                triangle(previous[j],current[j],current[k]);
            }
            swap(previous,current);
        }
    }
};
int main(int argc,char **argv){
    try{
#ifdef CANVAS_3B
        if(argc!=4 && argc!=5)throw runtime_error("canvas-view scene path width [cutY|audit]");
#else
        if(argc!=4)throw runtime_error("view3d capture.scene camera.txt width > frames.rgb");
#endif
        FILE*in=fopen(argv[1],"rb");
        ifstream path(argv[2]);
        unsigned header[3];
        if(!in||!path||fread(header,4,3,in)!=3||(header[0]!=magic
#ifdef CANVAS_3B
            &&header[0]!=0x3543504d&&header[0]!=0x3643504d
#endif
            )||header[1]<128||header[1]>2048)
            throw runtime_error("invalid scene or camera path");
#ifdef CANVAS_3B
        if(header[1]!=1000)throw runtime_error("invalid board size");
#endif
        int w=stoi(argv[3]);
        if(w<128||w>4096)throw runtime_error("bad image size");
        Scene s(w,header[1]);
#ifdef CANVAS_3B
        s.local=header[0]==0x3643504d;
        s.oil=s.local||header[0]==0x3543504d;
        bool audit=argc==5&&string(argv[4])=="audit";
        if(audit){
            if(!s.local)throw runtime_error("mesh audit needs MPC6");
            puts("frame,particles,patches,triangles,inventory_nL,surface_nL,relative_error");
        }else if(argc==5)s.cut=stof(argv[4]);
#endif
        int current=-1,k;float x,y,z,az,angle,span;
#ifdef CANVAS_3B
        float minimumSpan=s.oil?5:35;
#else
        float minimumSpan=35;
#endif
        while(path>>k>>x>>y>>z>>az>>angle>>span){
            if(k<0||k<current||span<minimumSpan||angle>78||angle<0)throw runtime_error("bad camera key");
            while(current<k){s.ingest(in);current++;}
            s.cam.place(x,y,z,az,angle,span,w);
#ifdef CANVAS_3B
            if(audit){
                auto a=s.freeSurface(false);
                printf("%d,%zu,%d,%d,%.12g,%.12g,%.10g\n",k,s.parcels.size(),a.patches,a.faces,
                       a.target*15.625,a.volume*15.625,a.target?abs(a.volume/a.target-1):0.);
                continue;
            }
            s.prepare();
#endif
            s.brush();
            if(fwrite(s.frame.data(),3,w*w,stdout)!=size_t(w*w))throw runtime_error("pipe closed");
        }
        fclose(in);
    }catch(exception&e){fprintf(stderr,"%s\n",e.what());return 1;}
}
