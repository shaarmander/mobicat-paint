// Depth-buffered orthographic macro camera, native cell and fibre coordinates.
#include <bits/stdc++.h>
using namespace std;
#include "../tuft/kernel.h"
#include "engine.h"
using namespace studio;
namespace lens13 {
struct V {
    float x,y,z;
    V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
    V operator*(float a)const{return {x*a,y*a,z*a};}
    float dot(V a)const{return x*a.x+y*a.y+z*a.z;}
};
V tint(V a,V b,float t){return a+(b-a)*t;}
V encodeRGB(float r,float g,float b){
    auto f=[](float u){return 255*powf(sat((u-.026f)/.956f),1/1.55f);};
    return {f(r),f(g),f(b)};
}
V pigment(Oil a){
    if(a.h<.001f)return {186,125,66};
    float b[9];
    for(int j=0;j<9;j++)b[j]=reflect(a.k[j],200,0,1);
    return encodeRGB(b[6]*.16f+b[7]*.59f+b[8]*.25f,b[3]*.18f+b[4]*.68f+b[5]*.14f,
                     b[0]*.24f+b[1]*.59f+b[2]*.17f);
}
struct Vertex {V col;float z;};
struct Scene {
    const Cell* board;const Fibre* hair;const Root* roots;
    int n,count,w,h;float dx,X,Y,k,si,co,ux;
    vector<Vertex> v;
    vector<float> shadow,buf,z;
    vector<V> col;
    V project(float x,float y,float height){
        return {w*.5f+k*(y-Y),h*.5f+k*((x-X)*si-height*co), k*((x-X)*co+height*si)};
    }
    void shadowMap(){
        shadow.resize(n*n);buf.resize(n*n);
        for(int j=0;j<count;j++){
            auto& a=hair[j];
            float fade=1/(1+a.z*.0017f);
            int x=int(a.x+.28f*a.z/dx),y=int(a.y+.49f*a.z/dx);
            if(x>=0&&x<n&&y>=0&&y<n)shadow[y*n+x]+=fade*fade*(.33f+.66f*a.contact);
        }
        // Separable penumbra, measured in canvas units.
        for(int pass=0;pass<4;pass++){
            int r=pass<2?4:6;
            for(int line=0;line<n;line++){
                int i=(pass%2?line:line*n),step=pass%2?n:1;
                float sum=0;
                for(int j=0;j<r;j++)sum+=shadow[i+j*step];
                for(int j=0;j<n;j++){
                    if(j+r<n)sum+=shadow[i+(j+r)*step];
                    if(j>r)sum-=shadow[i+(j-r-1)*step];
                    buf[i+j*step]=sum/(2*r+1);
                }
            }
            shadow.swap(buf);
        }
    }
    void canvas(){
        z.assign(w*h,-1.e9f);col.resize(w*h);v.resize(n*n);
        shadowMap();
        vector<Pixel> pixels(n*n);Cmd c={};c.side=c.w=n;c.opacity=.135f;
        int left=max(1,int((Y-w*.5f/k)/dx)-2),right=min(n-2,int((Y+w*.5f/k)/dx)+2);
        #pragma omp parallel for num_threads(4)
        for(int y=left;y<=right;y++)for(int x=1;x<n-1;x++){
            int i=y*n+x;const Cell& a=board[i];Pixel& p=pixels[i];
            optics(i,const_cast<Cell*>(board),pixels.data(),c);
            float height=rise(a);
            float gx=(rise(board[i+1])-rise(board[i-1]))/(2*dx);
            float gy=(rise(board[i+n])-rise(board[i-n]))/(2*dx);
            float nz=1/sqrtf(1+gx*gx+gy*gy);
            float dot=sat(nz*(.78f+.27f*gx+.565f*gy));
            float wet=1-expf(-p.h*.1f);
            // Rectangular studio softbox reflected in the local surface.
            float spec=expf(-sq((gx+.065f)*4)-sq((gy-.39f)*6.5f));
            float rim=expf(-sq((gx-.34f)*8)-sq((gy+.47f)*4));
            float visibility=1/(1+shadow[i]*104);
            V rgb=encodeRGB(p.r,p.g,p.b);
            V base=rgb*(.56f+.56f*dot)+V{.99f,.98f,.91f}*((spec*111+rim*48)*wet);
            v[i]={base*(.38f+.62f*visibility),height};
        }
        #pragma omp parallel for num_threads(4)
        for(int x=0;x<w;x++){
            float t=clampf(((x+.5f)-w*.5f)/k/dx+Y/dx-.5f,1,n-2.01f);
            int y=int(t);t-=y;
            V prev={},last={};
            // Frontmost intersection of each view ray and the height mesh.
            for(int u=1;u<n-1;u++){
                int i=y*n+u;Vertex a=v[i],b=v[i+n];
                V p=project((u+.5f)*dx,Y,lerp(a.z,b.z,t)),rgb=tint(a.col,b.col,t);
                if(u>1){
                    int l=max(0,int(ceilf(min(prev.y,p.y)))),r=min(h-1,int(floorf(max(prev.y,p.y))));
                    for(int j=l;j<=r;j++){
                        float f=(j-prev.y)/(p.y-prev.y+1.e-8f);
                        float d=lerp(prev.z,p.z,f);int id=j*w+x;
                        if(d>z[id]){z[id]=d;col[id]=tint(last,rgb,f);}
                    }
                }
                prev=p;last=rgb;
            }
        }
    }
    void strand(V a,V b,float r,float r1,V color,float varnish,bool cap=true){
        V dir=b-a;float q=dir.x*dir.x+dir.y*dir.y,inv=1/sqrtf(q+.0001f);
        float m=max(r,r1)+1;
        int l=max(0,int(min(a.x,b.x)-m)),right=min(w-1,int(max(a.x,b.x)+m));
        int top=max(0,int(min(a.y,b.y)-m)),bottom=min(h-1,int(max(a.y,b.y)+m));
        for(int y=top;y<=bottom;y++)for(int x=l;x<=right;x++){
            float t=((x-a.x)*dir.x+(y-a.y)*dir.y)/(q+.0001f); if(!cap && (t<-.03f || t>1.03f))continue;t=sat(t);
            V p=a+dir*t;
            float radius=lerp(r,r1,t),rx=x-p.x,ry=y-p.y;
            float d=rx*rx+ry*ry;
            if(d>radius*radius)continue;
            int i=y*w+x;float dz=sqrtf(fmaxf(0,radius*radius-d));
            if(p.z+dz<z[i])continue;
            float normal=(dir.y*rx-dir.x*ry)*inv/radius;
            float lambert=sat(dz/radius*.83f+normal*.53f);
            float spec=powf(sat(1-sq(normal-.41f)),28);
            col[i]=color*(.5f+.52f*lambert)+V{1,.97f,.87f}*(spec*(21+varnish*47));
            z[i]=p.z+dz;
        }
    }
    void brush(){
        for(int j=0;j<count;j++){
            const Fibre& a=hair[j];const Root& r=roots[j];
            int x=clamp(int(a.x),0,n-1),y=clamp(int(a.y),0,n-1);
            float z0=rise(board[y*n+x]);
            float tip=r.tip*1000, Z=z0+a.z+tip*(1-.64f*a.contact);
            float xx=a.x*dx,yy=a.y*dx;
            V wet=pigment(a.tank);
            float damp=sat(a.tank.h*dx*dx/500000.f);
            float length=min(5200.f,r.len*1000);
            V base=V{155,99,48}*(.74f+.4f*noise(j,118));
            V old=project(xx,yy,Z);
            if(a.neck.h>0&&a.z>1){
                float neck=sqrtf(a.neck.h*dx*dx/(3.14159f*(a.z+tip)));
                neck=min(tip*1.2f,neck);
                V foot=project(xx,yy,z0);
                V middle=tint(foot,old,.5f);
                V tint=pigment(a.neck);
                strand(foot,middle,k*1.4f*neck,k*.66f*neck,tint,1);
                strand(middle,old,k*.66f*neck,k*neck,tint,1);
            }
            float last=tip*k;
            // Tapered centreline of each individual solved bending mode.
            for(int u=1;u<=54;u++){
                float e=u/54.f,t=e*e,hairZ=length*t;
                float blend=1-expf(-hairZ/1120);
                V now=project(xx+blend*a.lag*ux+hairZ*.25f,yy-blend*a.splay+hairZ*.76f,
                              Z+hairZ*(1-.36f*a.contact*(1-t)));
                float coat=damp*sat(1.3f-hairZ/(490+noise(j,14)*660));
                float rad=k*(lerp(tip,1000*r.r,hairZ/(1000*r.len))+coat*6);
                strand(old,now,last,rad,tint(base,wet,coat),coat,u==1);
                old=now;last=rad;
                if(now.x>w+rad+45&&now.y<0)break;
            }
        }
    }
    void draw(unsigned char* out){
        canvas();brush();
        for(int i=0;i<w*h;i++){
            V u=col[i];float falloff=1-.09f*(sq(float(i%w)/w-.5f)+sq(float(i/w)/h-.5f));
            for(float f:{u.x,u.y,u.z})*out++=(unsigned char)clampf(.5f+f*falloff,0,255);
        }
    }
};
}
extern "C" void macro13(const Cell* b,const Fibre* f,const Root* r,int n,int hairs,float dx,
                        int w,int h,float x,float y,float width,float angle,float ux,unsigned char* out){
    float theta=angle*.01745329252f;
    lens13::Scene s{b,f,r,n,hairs,w,h,dx,x,y,w/width,sinf(theta),cosf(theta),ux};
    s.draw(out);
}
