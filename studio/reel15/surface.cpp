// CPU swept-contact path. Input is a robot score and physical racks only.
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
#include "../../tuft/kernel.h"
#include "../engine.h"
using namespace studio;
#include "../linen.h"
using byte8=unsigned char;
using U=uint32_t;
constexpr int N=10000,T=40,R=5,V=N/R;
constexpr float dV=0.000000625f; // 25 x 25 x 1 cubic micrometres in uL
struct Point{
 float h; byte8 band[9],tooth; unsigned short stamp;
 float top() const {return h+tooth/20.f;}
};
static_assert(sizeof(Point)==16);
struct Header{
 int idx,n,tool,m;
 float len,width,load,pressure,pickup,grain,yield,body,speed,clock,scatter,half,gauge,longest,k[9],k2[9];
};
struct Contact {byte8 time,p;};
struct Mark{
#ifdef MOBICAT_EASEL
 // Dominant rod and tangential deflection at each swept pressure sample.
 vector<int> owner;
 vector<float> drag;
 vector<Fibre> tips;
#endif
 Header h;vector<Knot> path;vector<Root> roots;
 int l=N,t=N,r=0,b=0,cols,rows,w,ns,nx;
 vector<vector<int>> bins;
 vector<float> profile;
 vector<Contact> hits;
 bool special=false;
 double feed=0,sink=0;
 long long cnt=0,bricks=0;
};
vector<Point> canvas;
vector<U> screen(V*V);
struct RGB{float r,g,b;
 RGB operator+(const RGB& a)const{return {r+a.r,g+a.g,b+a.b};}
 RGB operator*(float s)const{return {r*s,g*s,b*s};}
};
float invband[256],refl[256];byte8 gam[65537];
inline byte8 bytecase(float x){return int(clamp(x+.5f,0.f,255.f));}
inline byte8 enc(float a){return gam[int(clamp(a,0.f,1.f)*65535.f)];}
inline U pack(RGB a){return (U(enc(a.r))<<16)|(U(enc(a.g))<<8)|enc(a.b);}
inline RGB rgb(const Point& a){
 auto s=a.band;
 return {.16f*refl[s[6]]+.59f*refl[s[7]]+.25f*refl[s[8]],.18f*refl[s[3]]+.68f*refl[s[4]]+.14f*refl[s[5]],
 .24f*refl[s[0]]+.59f*refl[s[1]]+.17f*refl[s[2]]};
}
void setup(){
 for(int i=0;i<256;i++){float v=sq(i/255.f);refl[i]=v;invband[i]=sq(1-v)/(2*max(v,.001f));}
 for(int i=0;i<=65536;i++)gam[i]=bytecase(255*powf(sat((i/65535.f-.026f)/.956f),1/1.55f));
 canvas.resize(N*N);
 linen::Axis warp(N,.1f,379),weft(N,.1f,821);
 #pragma omp parallel for
 for(int y=0;y<N;y++)for(int x=0;x<N;x++){
    float u=(x+.5f)*.1f,v=(y+.5f)*.1f;
    auto ix=[](const linen::Axis& a,int i,float p){int k=a.near[i];return k-(p<.5f*(a.yarn[k-1].center+a.yarn[k].center));};
    float a=warp.height(x,u,v,ix(weft,y,v),0),b=weft.height(y,v,u,ix(warp,x,u),1);
    Point& q=canvas[y*N+x];
    q.tooth=bytecase(100+19.844f*(max(a,b)-3.55f+.53f*(noise(y*N+x,337)-.5f)));
    for(int j=0;j<9;j++)q.band[j]=bytecase(255*sqrtf(.53f+.023f*j));
 }
}
void partition(Mark& m){
 auto& a=m.path;
 for(auto& q:a){
  q.x*=10;q.y*=10;q.w*=5;
  m.l=min(m.l,int(q.x-q.w*1.08f-14));m.r=max(m.r,int(q.x+q.w*1.08f+14));
  m.t=min(m.t,int(q.y-q.w*1.08f-14));m.b=max(m.b,int(q.y+q.w*1.08f+14));
 }
 m.l=clamp(m.l/T*T,0,N-T);m.t=clamp(m.t/T*T,0,N-T);
 m.r=clamp((m.r+T-1)/T*T,m.l+T,N);m.b=clamp((m.b+T-1)/T*T,m.t+T,N);
 m.w=m.r-m.l;m.cols=m.w/T;m.rows=(m.b-m.t)/T;
 m.bins.resize(m.rows*m.cols);m.hits.resize(size_t(m.w)*(m.b-m.t));
 for(int j=0;j<m.rows;j++)for(int i=0;i<m.cols;i++){
  float x=m.l+i*T+T*.5f,y=m.t+j*T+T*.5f;
  auto& candidates=m.bins[j*m.cols+i];
  float best=1e9;
  for(int z=0;z+1<m.h.n;z++){
   auto &p=a[z],&q=a[z+1];float dx=q.x-p.x,dy=q.y-p.y;
   float t=sat(((x-p.x)*dx+(y-p.y)*dy)/(dx*dx+dy*dy+1e-8f));
   float dist=sqrtf(sq(x-p.x-dx*t)+sq(y-p.y-dy*t));
   best=min(best,dist);
   if(dist<max(p.w,q.w)*1.08f+T*.72f+10)candidates.push_back(z);
  }
  if(candidates.size()>4)candidates.erase(remove_if(candidates.begin(),candidates.end(),[&](int z){
   auto &p=a[z],&q=a[z+1];float dx=q.x-p.x,dy=q.y-p.y;
   float t=sat(((x-p.x)*dx+(y-p.y)*dy)/(dx*dx+dy*dy+1e-8f));
   return sq(x-p.x-dx*t)+sq(y-p.y-dy*t)>sq(best+T*1.46f);
  }),candidates.end());
 }
}
Knot sample(Mark& m,float t){
 auto& p=m.path;int i=1;while(i+1<m.h.n&&p[i].t<t)i++;
 auto& a=p[i-1];auto& b=p[i];float f=sat((t-a.t)/max(1.e-7f,b.t-a.t));
 return {lerp(a.x,b.x,f),lerp(a.y,b.y,f),lerp(a.w,b.w,f),t,lerp(a.ux,b.ux,f),lerp(a.uy,b.uy,f)};
}
// Step the 8-joint rods along the curve. Accumulate the nonuniform
// pressure per unit travel on a grid in arclength and brush coordinates.
void rack(Mark& m){
 auto h=m.h; auto& roots=m.roots;
 m.ns=max(8,int(ceil(h.len/1.55f)));m.nx=max(40,int(h.width*10+8));
 m.profile.resize((m.ns+1)*(m.nx+1));
#ifdef MOBICAT_EASEL
 m.owner.assign(m.profile.size(),-1);
 m.drag.assign(m.profile.size(),0);
 vector<float> peak(m.nx+1);
#endif
 Cmd c={};c.half=h.half;c.longest=h.longest;c.gauge=h.gauge;c.pitch=.1f;
 vector<Fibre> a(h.m),b(h.m);
 for(int i=0;i<h.m;i++)a[i].tank.h=h.load*12000.f/h.m*(1+.6f*noise(i,229));
 bool blade=h.tool==KNIFE;
 // Aggregate neighbours around irregular wet bundles. The group radius
 // depends on the exposed fibre gauge and the oil on the brush.
 vector<float> anchors(h.m),affinity(h.m);
 float wetspan=min(h.half*.47f,5.8f*h.gauge*(1+sat(h.load/95)));
 for(int first=0;first<h.m;){
   int end=first+1;
   float span=wetspan*(.46f+1.2f*noise(first,1471)),sum=0,wt=0;
   while(end<h.m && roots[end].x-roots[first].x<span)end++;
   for(int j=first;j<end;j++){
      float w=roots[j].tip*roots[j].len;sum+=w*roots[j].x;wt+=w;
   }
   for(int j=first;j<end;j++){
      anchors[j]=sum/wt;
      affinity[j]=.33f+.42f*noise(first,771);
   }
   first=end;
 }
 float dt=h.len*.25f/(m.ns*h.speed);
 ofstream trace;
 if(m.special)trace.open("rods"+to_string(h.idx)+".bin",ios::binary);
 for(int j=0;j<=m.ns;j++){
  float t=float(j)/m.ns;Knot q=sample(m,t);
  Step s={};s.width=q.w*50;s.dt=dt;
  float* row=&m.profile[j*(m.nx+1)];
#ifdef MOBICAT_EASEL
  fill(peak.begin(),peak.end(),0.f);
#endif
  float force=h.pressure*(.34f+.66f*sat(q.w/(h.width*5)));
  for(int i=0;i<h.m;i++){
    const Root& r=roots[i];
    float u=r.x/h.half;
    float xx=q.x-q.uy*u*q.w,yy=q.y+q.ux*u*q.w;
    int id=clamp(int(yy),0,N-1)*N+clamp(int(xx),0,N-1);
    float film=canvas[id].h,wet=sat(film/105);
    float trim=(h.longest-r.len)*1000;
    float contact=blade?force:clampf(force+(canvas[id].top()-5)*.00088f-trim/(h.longest*120.f),0,1.7f);
    float visc=wet*h.body*powf(h.speed*.018f,.61f);
    float drag=contact*(.55f-.24f*wet+.4f*visc);
    b[i]=a[i];auto& f=b[i];
    if(!blade){
      float lateral=(canvas[min(N*N-1,id+1)].h-canvas[max(0,id-1)].h)*q.uy
       -(canvas[min(N*N-1,id+N)].h-canvas[max(0,id-N)].h)*q.ux;
      rod14(i,c,s,roots.data(),a.data(),f,contact,drag,contact*(u*.21f+.17f*tanhf(lateral*.022f)),visc,wet);
    }
    float bind=blade?0.f:affinity[i]*sat(.24f+.57f*sat(h.load/90)+.24f*wet-.2f*t);
    float cluster=(anchors[i]-r.x)/h.half*bind;
    float flex=clampf(f.splay/(q.w*25+120),-.12f,.12f)+cluster;
    float center=.5f*(1+u+flex)*m.nx;
    float radius=max(1.2f,m.nx*max(r.tip*1000.f*(1.19f+.33f*wet),h.width*335.f/h.m)/(s.width+2.f));
    radius=min(radius,.18f*m.nx);
    float offset=(r.y*1000-.28f*f.lag)/25.f*min(1.f,q.w/(h.half*40+.001f));
    f.x=xx-q.uy*flex*q.w+offset*q.ux;f.y=yy+q.ux*flex*q.w+offset*q.uy;f.z=max(0.f,trim-force*h.longest*120);
    f.stress=contact;f.tank.h*=expf(-.36f*contact/m.ns);
    float strength=contact*(blade?1.f:.52f+.68f*r.tip/r.r+.32f*noise(i,261))*sqrtf(f.tank.h+.01f);
    for(int x=max(0,int(center-radius));x<=min(m.nx,int(center+radius));x++){
      float weight=max(0.f,1-sq((x-center)/radius));
      row[x]+=strength*weight/radius;
#ifdef MOBICAT_EASEL
      float share=strength*weight/radius;
      if(share>peak[x]){
        peak[x]=share;
        int k=j*(m.nx+1)+x;
        m.owner[k]=i;
        m.drag[k]=sat(fabsf(f.lag)/(r.len*1000.f+.001f)*8.f);
      }
#endif
    }
  }
#ifdef MOBICAT_EASEL
  // When an authored flat is stretched well beyond the ferrule width,
  // oil can span the gaps between bundles. Assign these weak pressure
  // samples to the nearer wetted tip. Do not fill fan or dry-brush gaps.
  if(h.tool==FLAT && h.width*.25f>2*h.half && h.load>12){
    int start=j*(m.nx+1),left=-1;
    for(int x=0;x<=m.nx;x++){
      if(m.owner[start+x]<0)continue;
      if(left>=0){
        for(int k=left+1;k<x;k++){
          int near=k-left<x-k?left:x;
          m.owner[start+k]=m.owner[start+near];
          m.drag[start+k]=m.drag[start+near];
        }
      }
      left=x;
    }
  }
#endif
  if(trace && m.special && (j%max(1,m.ns/90)==0||j==m.ns)){
    trace.write((char*)&t,4);
    for(auto &f:b){float z[]={f.x,f.y,f.z,f.lag,f.splay,f.twist,f.stress};trace.write((char*)z,sizeof z);}
  }
  float mean=accumulate(row,row+m.nx+1,0.f)/(m.nx+1);
  for(int i=0;i<=m.nx;i++)row[i]=min(3.2f,row[i]/max(1.e-6f,mean));
  a.swap(b);
 }
#ifdef MOBICAT_EASEL
 m.tips=std::move(a);
#endif
}
// Locate the swept path and project the pressure profile to a native cell.
inline float contact(Mark& m,const vector<int>& bin,float x,float y,float& lateral,float& phase,float& stretch){
 float best=1.e20f,rad=0,along=0;
 for(int z:bin){
  auto &a=m.path[z],&b=m.path[z+1];
  float dx=b.x-a.x,dy=b.y-a.y,v=dx*dx+dy*dy;
  float t=sat(((x-a.x)*dx+(y-a.y)*dy)/(v+1.e-7f));
  float rx=x-a.x-dx*t,ry=y-a.y-dy*t;
  float distance=rx*rx+ry*ry;
  if(distance>=best)continue;
  best=distance;rad=lerp(a.w,b.w,t);
  float inv=1/sqrtf(v+1.e-8f);
  lateral=(ry*dx-rx*dy)*inv;along=(rx*dx+ry*dy)*inv;phase=lerp(a.t,b.t,t);
 }
 if(best>sq(rad*1.08f+4))return 0;
 float cap=m.h.tool==KNIFE?7.f:m.h.tool==FLAT?3.5f:1.4f;
 float ed=sqrtf(max(0.f,best+(cap*cap-1)*along*along));
 stretch=sat(rad/(5*m.h.width));
 lateral=clampf(lateral/(rad+.001f),-1.f,1.f);
 float u=(lateral*.5f+.5f)*m.nx,v=phase*m.ns;
 int a=min(int(u),m.nx-1),b=min(int(v),m.ns-1);
 auto p=&m.profile[b*(m.nx+1)+a];auto q=p+m.nx+1;
 float pressure=lerp(lerp(p[0],p[1],u-a),lerp(q[0],q[1],u-a),v-b);
 float feather=max(2.f,min(34.f,rad*.16f));
 // Tangential cap shape and boundary spread follow the loaded outer hairs.
 float mask=sat((rad-ed)/feather+.39f+.48f*(pressure-1));
 return mask*(.39f+.61f*pressure);
}
// Transport the yielding surface skin. Deep film is an optical backing.
// Force is integrated over the bristle transit, not a stamp at each key.
void deposit(Mark& m){
 auto& h=m.h;
 double load=0,removed=0;long long count=0;
 float mobility=fluid(88*h.pressure,h.yield,h.body,.74f);
 float force=h.pressure*mobility;
 #pragma omp parallel for schedule(dynamic,32) reduction(+:load,removed,count)
 for(int block=0;block<int(m.bins.size());block++){
  auto &bin=m.bins[block];if(bin.empty())continue;
  int x0=block%m.cols*T,y0=block/m.cols*T;
  for(int y=y0;y<y0+T;y++)for(int x=x0;x<x0+T;x++){
    float lat=0,t=0,width=0;
    float p=contact(m,bin,m.l+x+.5f,m.t+y+.5f,lat,t,width);
    if(p<=0 || h.pressure<=0)continue;
    Point& pt=canvas[(m.t+y)*N+m.l+x];
    float thick=pt.h,wet=1/(1+max(0.f,h.clock-.1f*pt.stamp)/14400.f);
    float pressure=p*force;
    m.hits[y*m.w+x]={bytecase(255*t),bytecase(125*pressure)};
    float surface=min(115.f,thick);
    float pickup=(h.tool==KNIFE?.65f:.27f)*h.pickup*wet*min(1.f,pressure)*surface;
    float charge=h.load*(1.22f-.29f*t)*p*(.67f+.33f*width)*min(1.35f,force*1.37f);
    if(h.tool==KNIFE)charge*=.77f+2.35f*sq(sat((lat-.70f)*3.33f));
    float lay=max(0.f,charge+sat(charge/10)*sat(1-thick/24)*(5-pt.tooth*.05f));
    float mixin=wet*pressure*h.pickup*sat(thick*.035f)*.062f;
    float w=.5f+.5f*lat;
    for(int j=0;j<9;j++){
      float old=refl[pt.band[j]],k=lerp(h.k[j],h.k2[j],w);
      k=lerp(k,invband[pt.band[j]],mixin);
      float r=reflect(k,lay,old,.132f*h.scatter);
      pt.band[j]=bytecase(255*sqrtf(r));
    }
    pt.h=thick+lay-pickup;pt.stamp=static_cast<unsigned short>(h.clock*10);
    load+=lay;removed+=pickup;count++;
  }
 }
 m.feed=load*dV;m.sink=removed*dV;m.cnt=count;
}
void squeeze(Mark& m){
 auto h=m.h;
 float slip=fluid(110*h.pressure,h.yield,h.body,.62f);
 // Four disjoint face sweeps include the interfaces between CPU tiles.
 for(int pass=0;pass<4;pass++){
  int vert=pass/2,delta=vert?N:1,step=vert?m.w:1;
  #pragma omp parallel for schedule(dynamic,32)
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
     float share=min(1.f,v/(min(43.f,dst.h)+v+.001f));
     for(int k=0;k<9;k++)dst.band[k]=bytecase(lerp(dst.band[k],src.band[k],share));
     src.h-=v;dst.h+=v;
    }
  }
 }
 // Expand steep wet fronts into six slabs. The underlying paint stays put.
 long long active=0;
 Cmd c={};c.side=c.w=c.h=8;c.quality=4;c.drag=.48f;c.yield=h.yield;c.body=h.body;
 #pragma omp parallel for schedule(dynamic,24) reduction(+:active)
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
   if(hi-lo<72 || peak<94 || hi<155)continue;
   Cell cell[64]={};
   for(int k=0;k<64;k++){
    Point &a=canvas[off+k/8*N+k%8];Cell &d=cell[k];
    auto p=m.hits[base+k/8*m.w+k%8];
    d.pressure=p.p/125.f;d.layer[2].h=min(98.f,a.h);
    for(int j=0;j<9;j++)d.layer[2].k[j]=invband[a.band[j]];

    // Cross-cell slip has already been integrated in the global face pass.
    // Solve local pressure equalisation in the translating brush frame.
    d.dx=d.dy=0;
   }
   active+=volume_pass(0,c,cell,0);
   for(int k=0;k<64;k++){
    Point &a=canvas[off+k/8*N+k%8];auto &f=cell[k].layer[2];
    a.h+=f.h-min(98.f,a.h);
    if(f.h>.01f)for(int j=0;j<9;j++)a.band[j]=bytecase(255*sqrtf(reflect(f.k[j],100,0,1)));
   }
  }
 }
 m.bricks=active;
 // Capillary response of the top coat to relief in the paint below.
 // Use all interfaces, including those between transient volume blocks.
 for(int pass=0;pass<8;pass++){
   int stage=pass<4?pass:7-pass;
   int vert=stage/2,delta=vert?N:1,step=vert?m.w:1;
   #pragma omp parallel for schedule(dynamic,32)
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
       a.h-=v;b.h+=v;
      }
   }
 }
}
// Finite-area key light, GGX distribution, Smith masking, Schlick Fresnel.
// Evaluate on the 25 um relief before reducing to the movie texture.
inline RGB shade(int x,int y,float lx=-.624f,float ly=-.49f,float lz=.609f){
 int id=y*N+x;
 auto &q=canvas[id];
 float z=q.top();
 float west=canvas[id-(x>0)].top(),east=canvas[id+(x<N-1)].top();
 float north=canvas[id-(y>0)*N].top(),south=canvas[id+(y<N-1)*N].top();
 float gx=(west-east)*.02f,gy=(north-south)*.02f;
 float nz=1/sqrtf(1+gx*gx+gy*gy);
 float ndl=sat(nz*(lx*gx+ly*gy+lz)),iv=1/sqrtf(2*(1+lz));
 float nh=sat((ndl+nz)*iv);
 float wet=sat(q.h/37);
 float alpha2=.022f+.081f*(1-wet);
 float dist=alpha2/(3.141593f*sq(1+(alpha2-1)*nh*nh));
 float GN=2*nz/(nz+sqrtf(alpha2+(1-alpha2)*sq(nz)));
 float GL=2*ndl/(ndl+sqrtf(alpha2+(1-alpha2)*sq(ndl)));
 float F=.039f+.961f*sq(sq(1-(1+lz)*iv))*(1-(1+lz)*iv);
 float ambient=1-.26f*sat((.25f*(east+west+north+south)-z)/26);
 float spec=min(.34f,dist*GN*GL*F*.39f/nz)*(.09f+.91f*wet);
 float scatter=.046f*wet;
 RGB col=rgb(q)*(1-scatter)+(rgb(canvas[id-(x>0)])+rgb(canvas[id+(x<N-1)]))*(scatter*.5f);
 return col*((.54f+.755f*ndl)*ambient)+RGB{1,.975f,.91f}*spec;
}
void movie(Mark& m,ofstream& out){
 int W=m.w/R,H=(m.b-m.t)/R;
 int header[]={m.l/R,m.t/R,W,H};
 out.write((char*)header,16);
 vector<U> pixels(W*H);vector<byte8> phase(W*H);
 #pragma omp parallel for schedule(dynamic,4)
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
   int X=m.l+x*R,Y=m.t+y*R;
   U& dst=screen[Y/R*V+X/R];
   if(!m.bins[y*R/T*m.cols+x*R/T].empty()){
    RGB sum={};int at=0,count=0;
    for(int j=0;j<R;j++)for(int i=0;i<R;i++){
     auto a=m.hits[(y*R+j)*m.w+x*R+i];
     if(a.p){at+=a.time;count++;}
     sum=sum+shade(X+i,Y+j);
    }
    phase[y*W+x]=count?at/count:255;
    dst=pack(sum*(1.f/(R*R)));
   }
   pixels[y*W+x]=dst;
 }
 out.write((char*)pixels.data(),W*H*4);out.write((char*)phase.data(),W*H);
}
void still(string file,int step){
 ofstream out(file,ios::binary);int w=N/step;
 out<<"P6\n"<<w<<" "<<w<<"\n255\n";
 vector<byte8> stripe(w*3*100);
 for(int y=0;y<w;y+=100){
  #pragma omp parallel for
  for(int j=0;j<min(100,w-y);j++)for(int x=0;x<w;x++){
    RGB sum={};
    for(int dy=0;dy<step;dy++)for(int dx=0;dx<step;dx++)
     sum=sum+shade(x*step+dx,(y+j)*step+dy);
    U color=pack(sum*(1.f/(step*step)));
    int i=(j*w+x)*3;
    stripe[i]=color>>16;stripe[i+1]=color>>8;stripe[i+2]=color;
  }
  out.write((char*)stripe.data(),min(w-y,100)*w*3);
 }
}
void crop(Mark& m,bool after){
 // Native pre/post fields around each fixed macro camera.
 int a=m.h.idx;
 int cx=a==12?2750:a==317?6060:a==531?1410:5510;
 int cy=a==12?5720:a==317?6980:a==531?2580:5530;
 int w=a==699?2880:1340, h=a==699?4980:2820;
 int x0=max(0,cx-w/2),y0=max(0,cy-h/2);
 ofstream f("patch"+to_string(a)+(after?"b":"a"),ios::binary);
 int dims[]={x0,y0,w,h};f.write((char*)dims,16);
 struct P{U color;float z;};vector<P> buffer(w);
 for(int y=y0;y<y0+h;y++){
  for(int x=x0;x<x0+w;x++){
   auto& p=canvas[y*N+x];int u=x-m.l,v=y-m.t;
   byte8 phase=255;
   if(after&&u>=0&&v>=0&&u<m.w&&v<m.b-m.t){
     auto hit=m.hits[v*m.w+u];phase=hit.p?hit.time:255;
   }
   buffer[x-x0]={U(phase)<<24|pack(rgb(p)),p.top()};
  }
  f.write((char*)buffer.data(),w*sizeof(P));
 }
}
int main(int argc,char**argv){
 int limit=argc>1?atoi(argv[1]):790;
 ifstream in("score.bin",ios::binary);ofstream out("paint.bin",ios::binary),stats("trace.csv");
 stats<<"index,tool,hairs,rod_steps,native_contacts,local_volumes,laid_ul,pickup_ul,elapsed_s"<<endl;
 double t0=omp_get_wtime(),net=0;
 setup();
 #pragma omp parallel for
 for(int y=0;y<V;y++)for(int x=0;x<V;x++)screen[y*V+x]=pack(shade(x*R,y*R));
 for(int i=0;i<limit;i++){
   Mark m;Header &h=m.h;
   in.read((char*)&h,sizeof h);assert(in&&i==h.idx&&h.m<=4096&&h.n>1);
   m.path.resize(h.n);m.roots.resize(h.m);
   in.read((char*)m.path.data(),h.n*sizeof(Knot));in.read((char*)m.roots.data(),h.m*sizeof(Root));assert(in);
   m.special=i==12||i==317||i==531||i==699;
   partition(m);if(m.special)crop(m,false);
   rack(m);deposit(m);squeeze(m);movie(m,out);if(m.special)crop(m,true);
   net+=m.feed-m.sink;
   stats<<setprecision(12)<<i<<","<<h.tool<<","<<h.m<<","<<m.ns+1<<","<<m.cnt<<","<<m.bricks<<","<<m.feed<<","<<m.sink<<","<<omp_get_wtime()-t0<<endl;
   if(i==10||i==99||i==350||i==640||i==limit-1){
     ofstream p("stage"+to_string(i)+".bin",ios::binary);p.write((char*)screen.data(),V*V*4);
   }
 }
 double volume=0;float maxh=0;
 #pragma omp parallel for reduction(+:volume) reduction(max:maxh)
 for(int j=0;j<N*N;j++){volume+=canvas[j].h;maxh=max(maxh,canvas[j].h);}
 cerr<<setprecision(12)<<"wet uL "<<volume*dV<<" error "<<volume*dV-net<<" peak "<<maxh<<" s "<<omp_get_wtime()-t0<<endl;
 out.write((char*)screen.data(),V*V*4);out.close();
 if(limit==790){
  still("native.ppm",1);still("final.ppm",5);
  ofstream f("relief.bin",ios::binary);
  ofstream raw("color.raw",ios::binary);
  vector<byte8> col(N*3);
  for(int y=0;y<N;y++){
   vector<unsigned short> row(N);
   for(int x=0;x<N;x++)row[x]=int(min(65535.f,canvas[y*N+x].top()*32.f));
   for(int x=0;x<N;x++){
     U q=pack(rgb(canvas[y*N+x]));
     col[3*x]=q>>16;col[3*x+1]=q>>8;col[3*x+2]=q;
   }
   raw.write((char*)col.data(),3*N);
   f.write((char*)row.data(),2*N);
  }
 }
 cerr<<"finished "<<omp_get_wtime()-t0<<endl;
}
