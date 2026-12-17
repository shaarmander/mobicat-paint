// Project successive complete paint states onto the measured Blender canvas plane.
// This program has no robot geometry, arm poses, or brush drawing functions.
#include <bits/stdc++.h>
using namespace std;
using U=uint32_t;
constexpr int W=1080,H=1920,S=W*H,N=2000,F=S*3/2;
struct Rgb{
 Rgb(float x=0,float y=0,float z=0):r(x),g(y),b(z){}
 float r=0,g=0,b=0;
 Rgb operator+(Rgb a)const{return {r+a.r,g+a.g,b+a.b};}
 Rgb operator-(Rgb a)const{return {r-a.r,g-a.g,b-a.b};}
 Rgb operator*(float a)const{return {r*a,g*a,b*a};}
 float y()const{return .26f*r+.61f*g+.13f*b;}
 U pack()const{
  auto k=[](float v){return U(clamp(v+.5f,0.f,255.f));};
  return (k(r)<<16)|(k(g)<<8)|k(b);
 }
};
inline Rgb rgb(U c){return {float(c>>16&255),float(c>>8&255),float(c&255)};}
inline float sat(float x){return clamp(x,0.f,1.f);}
inline float square(float v){return v*v;}
inline int at(int x,int y){return clamp(y,0,H-1)*W+clamp(x,0,W-1);}
static inline U avg(U a,U b){return (a&b)+(((a^b)&0xfefefe)>>1);}
void yuv(const U* __restrict p,unsigned char* __restrict dst){
 for(int j=0;j<S;j++){
  int r=(p[j]>>16)&255,g=(p[j]>>8)&255,b=p[j]&255;
  dst[j]=16+((47*r+157*g+16*b+128)>>8);
 }
 for(int k=0;k<H;k+=2){
  const U*row=p+k*W;
  auto *u=dst+S+k*W/4,*v=u+S/4;
  for(int x=0;x<W/2;x++){
   U c=avg(avg(row[2*x],row[2*x+1]),avg(row[2*x+W],row[2*x+W+1]));
   int r=(c>>16)&255,g=(c>>8)&255,b=c&255;
   u[x]=128+((-26*r-86*g+112*b+128)>>8);
   v[x]=128+((112*r-102*g-10*b+128)>>8);
  }
 }
}
// A static scene can be filtered once. A small edge-aware filter cleans up
// the low light in the bar and keeps highlights around the brass fittings.
vector<Rgb> blur(const vector<Rgb>&v,int rad){
 vector<Rgb> out(S),tmp(S);
 const float scale=1.f/(rad*2+1);
 #pragma omp parallel for
 for(int y=0;y<H;y++){
  Rgb c;
  for(int x=-rad;x<=rad;x++)c=c+v[at(x,y)];
  for(int x=0;x<W;x++){
   tmp[y*W+x]=c*scale;
   c=c+v[at(x+rad+1,y)]-v[at(x-rad,y)];
  }
 }
 #pragma omp parallel for
 for(int x=0;x<W;x++){
  Rgb c;
  for(int y=-rad;y<=rad;y++)c=c+tmp[at(x,y)];
  for(int y=0;y<H;y++){
   out[y*W+x]=c*scale;
   c=c+tmp[at(x,y+rad+1)]-tmp[at(x,y-rad)];
  }
 }
 return out;
}
#include "lighting.inc"
#include "palette.inc"

struct Texel {int i,src; float x,y,gain,coverage;};
struct View{
 vector<U> bg;
 struct Tray{int i;float u,v;};
 vector<Tray> tray;
 vector<Tray> dial;
 Rgb eye;

 vector<Texel> map;
 void build(string name){
  ifstream in(name+".rgb",ios::binary),proj(name+".matrix");
  vector<unsigned char> bytes(3*S);in.read((char*)bytes.data(),3*S);assert(in);
  float m[8];for(float &v:m)proj>>v;assert(proj);
  Matrix table,neon,clockFace;table.read(proj);neon.read(proj);clockFace.read(proj);
  float ex,ey,ez;proj>>ex>>ey>>ez;
  eye={ex,ey*.09585f-(ez-125)*.9954f,-ey*.9954f-(ez-125)*.09585f};
  vector<unsigned char> cat(470*470);
  ifstream mask("cat.raw",ios::binary);
  mask.read((char*)cat.data(),470*470);assert(mask);
  vector<Rgb> raw(S),lit(S),lights(S);
  for(int i=0;i<S;i++)raw[i]={float(bytes[i*3]),float(bytes[i*3+1]),float(bytes[i*3+2])};
  auto guide=blur(raw,1);
  #pragma omp parallel for schedule(dynamic,8)
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){
    int i=at(x,y);Rgb center=guide[i],s;
    float total=0;
    int r=y>1280&&y<1650?3:5;
    if(y>620&&y<1270&&x>155&&x<930){lit[i]=raw[i];continue;}
    for(int j=-r;j<=r;j++)for(int k=-r;k<=r;k++){
      int q=at(x+k,y+j);Rgb d=guide[q]-center;
      float wt=1.f/(1+.0015f*(square(d.r)+square(d.g)+square(d.b))+.1f*(j*j+k*k));
      total+=wt;s=s+raw[q]*wt;
    }
    lit[i]=s*(.93f/total)+raw[i]*.07f;
    lights[i]=lit[i]*sat((lit[i].y()-158)*.014f);
  }
  auto near=blur(blur(lights,9),9),far=blur(blur(lights,38),38);
  auto smooth=blur(blur(lit,2),2);
  vector<Rgb> tube(S);
  for(int y=0;y<700;y++)for(int x=0;x<W;x++){
     auto [a,b]=neon(x+.5f,y+.5f);
     if(a<=0||a>=1||b<=0||b>=1)continue;
     float f=0;
     int i=clamp(int(a*470),1,468),j=clamp(int(b*470),1,468);
     for(int r=-1;r<=1;r++)for(int c=-1;c<=1;c++)
        f+=cat[(j+r)*470+i+c]*(r?1:2)*(c?1:2);
     tube[at(x,y)]=Rgb{1,.35f,.64f}*(f/4080.f);
  }
  auto haze=blur(blur(tube,6),6),halo=blur(blur(tube,24),24);
  bg.resize(S);
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){
   int i=at(x,y);
   float k=m[6]*(x+.5f)+m[7]*(y+.5f)+1;
   float u=(m[0]*(x+.5f)+m[1]*(y+.5f)+m[2])/k;
   float v=(m[3]*(x+.5f)+m[4]*(y+.5f)+m[5])/k;
   float edge=min({u,v,1-u,1-v});
   float mix=.53f*sat((-edge-.01f)*13)*sat((1375-y)/110.f);
   float l=1.f-.107f*(square((x-540)/540.f)+square((y-940)/960.f));
   Rgb b=lit[i]*(1-mix)+smooth[i]*mix+near[i]*.16f+far[i]*.25f;
   Rgb emission=tube[i]*102.f+haze[i]*Rgb{109,36,71}+halo[i]*Rgb{160,21,67};
   bg[i]=(b*l+emission+Rgb{.8f,1.3f,2.4f}).pack();
   if(y<1380){
     auto [a,b]=clockFace(x+.5f,y+.5f);
     if(square(a-.5f)+square(b-.5f)<.24f)dial.push_back({i,(a-.5f)*38,(.5f-b)*38});
   }
   if(y>1100){
     auto [a,b]=table(x+.5f,y+.5f);
     if(a>0&&a<1&&b>0&&b<1)tray.push_back({i,a,b});
   }
   float cov=sat(edge*835.f-.31f);
   if(cov<=0)continue;
   float a=clamp(N*u-.5f,.0f,N-1.001f),d=clamp(N*v-.5f,.0f,N-1.001f);
   map.push_back({i,int(d)*N+int(a),a-int(a),d-int(d),1.f-.084f*expf(-max(0.f,edge)*165),cov});
  }
 }
 void render(const vector<OilTexel>&art,vector<U>&screen,int frame,const Palette &palette,bool dump){
  screen=bg;
  float t=frame/24.f;
  float pulse=.95f+.11f*sinf(1.43f*t)+.046f*sinf(4.2f*t);
  float power=.994f+.033f*sinf(.81f*t)+.022f*cosf(2.13f*t);
  Rgb lamp{-84.f+7.f*sinf(.56f*t),-92.f+6.f*cosf(.63f*t),114};
  // The minute and hour hands rotate about the same spindle as the Blender rig.
  const float minutes=8*60+12+frame*(126.f/1345.f);
  float h=minutes*(6.2831853f/720),m=minutes*(6.2831853f/60);
  float hs=sinf(h),hc=cosf(h),ms=sinf(m),mc=cosf(m);
  for(auto [i,u,v]:dial){
    auto hand=[&](float s,float c,float len,float r){
      float a=u*s+v*c,b=u*c-v*s;
      float d=hypotf(a-clamp(a,-2.25f,len),b)-r;
      float t=sat(.5f-d*.36f);
      return t*t*(3-2*t);
    };
    float ink=max(hand(hs,hc,10.8f,1.09f),hand(ms,mc,15.2f,.86f));
    ink=max(ink,sat((2.6f-hypotf(u,v))*.59f));
    Rgb metal=Rgb{44,25,19}+Rgb{100,68,39}*sat(1.05f-hypotf(u,v));
    screen[i]=(rgb(screen[i])*(1-.91f*ink)+metal*(.91f*ink)).pack();
  }
  for(auto p:tray)screen[p.i]=palette.sample(p.u,p.v,rgb(screen[p.i])).pack();
  if(dump){
    ofstream f("room.ppm",ios::binary);f<<"P6\n"<<W<<" "<<H<<"\n255\n";
    for(U q:screen){f.put(q>>16);f.put(q>>8);f.put(q);}
    ofstream g("finish.oil",ios::binary);g.write((char*)art.data(),art.size()*sizeof(OilTexel));
  }
  #pragma omp parallel for
  for(int j=0;j<int(map.size());j++){
    auto p=map[j];
    float x=((p.src%N+p.x+.5f)/N-.5f)*102,y=((p.src/N+p.y+.5f)/N-.5f)*102.45f;
    Rgb c=paintAt(art.data()+p.src,p.x,p.y,x,y,eye,lamp,pulse,power);
    screen[p.i]=(c*(p.gain*p.coverage)+rgb(bg[p.i])*(1-p.coverage)).pack();
  }
 }
};
#include "finish.inc"
#include "optical.h"
int main(int argc,char**argv){
 ios::sync_with_stdio(false);cin.tie(nullptr);
 Operator tripod;
 int frames=1710,closing=1380;
 if(argc==4 && string(argv[1])=="studio"){
   frames=stoi(argv[2]);closing=stoi(argv[3]);
   assert(0<closing && closing<frames && frames<=2160);
 }
 View view[2];view[0].build("hero");view[1].build("detail");
 ifstream steps("exposures.txt");ifstream paint("oil.bin",ios::binary),mixes("palette.txt");Palette palette;
 int n,seen=0,frame=0,lens,target,count,start,read=0;steps>>n;assert(n>0);
 vector<OilTexel> art(N*N);vector<U> screen(S);seen=-1;
 vector<unsigned char> video(F);
 bool proof=argc>1&&string(argv[1])=="proof";
 while(steps>>lens>>target>>count>>start){
  assert(target>=seen&&target<=n&&count>0);
  while(seen<target){
   int box[4];paint.read((char*)box,16);assert(paint);
   int x=box[0],y=box[1],w=box[2],h=box[3];
   assert(x>=0&&y>=0&&x+w<=N&&y+h<=N);
   for(int j=0;j<h;j++)paint.read((char*)&art[(y+j)*N+x],w*sizeof(OilTexel));
   assert(paint);
   if(seen>=0){
     U c,d;float ml,p;mixes>>c>>d>>ml>>p;assert(mixes);
     palette.dab(seen,c,d,ml,p);
   }
   seen++;
  }
  if(lens==2){
   if(!proof){
    assert(start>=read);
    while(read<start+count){
     cin.read((char*)video.data(),F);assert(cin);
     if(read>=start)cout.write((char*)video.data(),F);
     read++;
    }
   }
  }else if(!proof||frame==0||seen==n||frame==211||frame==650||frame==106||frame==840||frame==1170){
   view[lens].render(art,screen,frame,palette,seen==n && lens==0 && frame+count==frames);
   if(proof){
    ofstream f("screen"+to_string(frame)+".ppm",ios::binary);
    f<<"P6\n"<<W<<" "<<H<<"\n255\n";for(U q:screen){f.put(q>>16);f.put(q>>8);f.put(q);}
   }else{
    bool last=seen==n && frame+count==frames;
    int held=last?closing-frame:count;
    for(int q=0;q<held;q++){tripod.expose(screen,video,frame+q,lens);cout.write((char*)video.data(),F);}
    if(last){
     assert(held>0 && lens==0);
     Finish move(view[0],art,screen,frame);
     ifstream path("closing.txt");
     for(int q=closing;q<frames;q++){
      int index;float x,y,zoom;
      path>>index>>x>>y>>zoom;assert(path&&index==q);
      move.render(screen,x,y,zoom);
      tripod.expose(screen,video,q,0);
      cout.write((char*)video.data(),F);
     }
    }
   }
  }
  frame+=count;
 }
 assert(seen==n&&frame==frames);
 if(read)while(cin.read((char*)video.data(),F)){}
 cerr<<seen<<" complete pulls, "<<frame<<" frames, "<<read<<" macro frames read\n";
 return 0;
}
