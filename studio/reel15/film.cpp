#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
using U=uint32_t;
const int W=1080,H=1920,S=W*H, F=75551, D=2, T=W*D;
template<class X>vector<X> bytes(const char* name){
 ifstream f(name,ios::binary|ios::ate);assert(f.good());size_t n=f.tellg();vector<X> b(n/sizeof(X));f.seekg(0);f.read((char*)b.data(),n);return b;}
struct V{
 float x,y,z;
 V operator*(float k)const{return{x*k,y*k,z*k};}
 V operator+(V b)const{return{x+b.x,y+b.y,z+b.z};}
 V operator-(V b)const{return{x-b.x,y-b.y,z-b.z};}
};
struct M{
 float a[3][4];
 V rotate(V v)const{return{v.x*a[0][0]+v.y*a[0][1]+v.z*a[0][2],v.x*a[1][0]+v.y*a[1][1]+v.z*a[1][2],v.x*a[2][0]+v.y*a[2][1]+v.z*a[2][2]};}
 V pos(V v)const{return rotate(v)+V{a[0][3],a[1][3],a[2][3]};}
};
struct Geom{int b,mask,col,n,k;V*p,*norm;vector<int>inds;};
vector<Geom> gs;
struct P{float x,y,z,l;};
struct Frame {
 float i,f,tool,mode,ink,grip,x,y;M bones[23];float radius,base;V strands[112][4];
};
vector<Frame>frames;vector<U> bg,tops;
struct Patch{int x,y,w,h;U* data;unsigned char* phase;};
vector<Patch> patch;
struct Board{
 U pix[2000*2000];
 void put(int i,int frac=255){
  auto p=patch[i];
  for(int y=0;y<p.h;y++){
    U*dst=pix+(p.y+y)*2000+p.x;int a=y*p.w;
    if(frac==255)memcpy(dst,p.data+a,p.w*4);
    else for(int j=0;j<p.w;j++)if(p.phase[a+j]<=frac)dst[j]=p.data[a+j];
  }
 }
};
static inline U tint(U c,float k){
 int r=min(255,int((c>>16)*k)),g=min(255,int(((c>>8)&255)*k)),b=min(255,int((c&255)*k));return r*65536+g*256+b;
}
static inline U avg(U a,U b){return (a&b)+(((a^b)&0xfefefe)>>1);}

struct Cam{
 float m[16];U bg[S];
 V project(V p)const{
  float d=m[3]*p.x+m[7]*p.y+m[11]*p.z+m[15];d=max(10.f,d);
  return {W-.5f+W*(m[0]*p.x+m[4]*p.y+m[8]*p.z+m[12])/d,H-.5f-H*(m[1]*p.x+m[5]*p.y+m[9]*p.z+m[13])/d,1000000.f/d};
 }
 V local(float x,float y,float z=0)const{
  float X=x*2/W-1,Y=1-y*2/H;
  float a=m[0]-X*m[3],b=m[4]-X*m[7],c=X*(m[15]+z*m[11])-m[12]-z*m[8];
  float d=m[1]-Y*m[3],e=m[5]-Y*m[7],f=Y*(m[15]+z*m[11])-m[13]-z*m[9];
  float k=1.f/(a*e-b*d);
  return {(c*e-b*f)*k,(a*f-c*d)*k,z};
 }
};
struct UV{int off;unsigned short wx,wy,gain;};
static UV uv[6][S];
inline U blend(U a,U b,U w){
 U c=256-w;
 return (((a&0xff00ff)*c+(b&0xff00ff)*w+0x800080)>>8&0xff00ff)|(((a&0xff00)*c+(b&0xff00)*w+0x8000)>>8&0xff00);
}
// Project the actual geometry towards the receiver. Three penumbra radii
// interpolate as objects lift from the linen towards the rectangular key.
struct SoftKey {
 static constexpr int div=4, pad=48, nx=W/div+2*pad, ny=H/div+2*pad, size=nx*ny;
 float z[size],mask[size],sum[size],temp[size];
 int lo,hi,left,right;
 float scale;
 void clear(const Cam&cam){
  fill_n(z,size,-1.f); fill_n(sum,size,0.f);
  lo=ny; hi=-1; left=nx; right=-1;
  scale=clamp(W*cam.m[0]/(2.f*cam.m[15]*div),.12f,1.3f);
 }
 V cast(const Cam&cam,V p){
  float h=max(0.f,p.z), k=h/max(650.f,1440.f-h);
  V s=cam.project({p.x+(p.x+800)*k,p.y+(p.y-640)*k,0});
  return {s.x/(2*div)+pad,s.y/(2*div)+pad,h};
 }
 void splat(int x,int y,float h){
  if(x<0||x>=nx||y<0||y>=ny)return;
  int i=y*nx+x;
  z[i]=z[i]<0?h:min(z[i],h);
  left=min(left,x);right=max(right,x);lo=min(lo,y);hi=max(hi,y);
 }
 void strand(V a,V b){
  int n=max(1,(int)ceilf(max(abs(a.x-b.x),abs(a.y-b.y))));
  for(int j=0;j<=n;j++){
   V q=a+(b-a)*(float(j)/n);
   splat(int(q.x),int(q.y),q.z);
  }
 }
 void triangle(V a,V b,V c){
  if(a.y>b.y)swap(a,b);
  if(a.y>c.y)swap(a,c);
  if(b.y>c.y)swap(b,c);
  if(c.y<=0||a.y>=ny||c.y-a.y<.001f)return;
  for(int y=max(0,int(ceilf(a.y)));y<min(ny,int(ceilf(c.y)));y++){
   V q=a+(c-a)*((y-a.y)/(c.y-a.y));
   V s=y<b.y?a+(b-a)*((y-a.y)/(b.y-a.y)):b+(c-b)*((y-b.y)/(c.y-b.y));
   if(s.x>q.x)swap(s,q);
   float dx=(q.z-s.z)/max(.0001f,q.x-s.x);
   for(int x=max(0,int(ceilf(s.x)));x<min(nx,int(ceilf(q.x)));x++)
    splat(x,y,s.z+dx*(x-s.x));
  }
 }
 void box(int radius){
  float inv=1.f/(radius*2+1);
  for(int y=0;y<ny;y++){
   float t=0; int k=y*nx;
   for(int x=-radius;x<nx;x++){
    if(x+radius<nx)t+=mask[k+x+radius];
    if(x>radius)t-=mask[k+x-radius-1];
    if(x>=0)temp[k+x]=t*inv;
   }
  }
  for(int x=0;x<nx;x++){
   float t=0;
   for(int y=-radius;y<ny;y++){
    if(y+radius<ny)t+=temp[(y+radius)*nx+x];
    if(y>radius)t-=temp[(y-radius-1)*nx+x];
    if(y>=0)mask[y*nx+x]=t*inv;
   }
  }
 }
 void apply(U*out){
  if(hi<lo)return;
  int margin=0;
  for(int band=0;band<3;band++){
   int rad=clamp(int(scale*(band==0?3.f:band==1?18.f:60.f)+.5f),1,38);
   margin=max(margin,rad*2+2);
   for(int i=0;i<size;i++){
    float h=z[i];
    float near=clamp((68.f-h)/54.f,0.f,1.f),far=clamp((h-68.f)/170.f,0.f,1.f);
    mask[i]=h<0?0:(band==0?near:band==1?1-near-far:far)*(.39f-.00036f*min(420.f,h));
   }
   box(rad);box(rad);
   for(int i=0;i<size;i++)sum[i]+=mask[i];
  }
  int a=max(0,(lo-pad-margin)*div),b=min(H,(hi-pad+margin)*div);
  int l=max(0,(left-pad-margin)*div),r=min(W,(right-pad+margin)*div);
  for(int y=a;y<b;y++)for(int x=l;x<r;x++){
   int k=(y/div+pad)*nx+x/div+pad;
   float u=(x%div+.25f)/div,v=(y%div+.25f)/div;
   float f=(1-v)*((1-u)*sum[k]+u*sum[k+1])+v*((1-u)*sum[k+nx]+u*sum[k+nx+1]);
   if(f<.004f)continue;
   U&c=out[y*W+x];
   f=min(.46f,f);
   c=(U((c>>16)*(1-1.04f*f))<<16)|(U(((c>>8)&255)*(1-f))<<8)|U((c&255)*(1-.84f*f));
  }
 }
};

struct Renderer{
 float *z=new float[4*S];
 U *col=new U[4*S];
 SoftKey key; V projected[21080]; int x0,y0,x1,y1;
 P vs[21080];
 inline void tri(P a,P b,P c,U rgb){
  if(a.y>b.y)swap(a,b);if(a.y>c.y)swap(a,c);if(b.y>c.y)swap(b,c);
  int ymin=max(0,(int)ceilf(a.y)),yhi=min(H*D,(int)ceilf(c.y));
  if(yhi<=ymin||max({a.x,b.x,c.x})<0||min({a.x,b.x,c.x})>=T)return;
  float inv=1/(c.y-a.y),ddx=(c.x-a.x)*inv,ddz=(c.z-a.z)*inv,ddl=(c.l-a.l)*inv;
  float den=b.x-a.x-(b.y-a.y)*ddx;
  if(fabsf(den)<.005f)return;
  float zx=(b.z-a.z-(b.y-a.y)*ddz)/den,lx=(b.l-a.l-(b.y-a.y)*ddl)/den;
  for(int part=0;part<2;part++){
   P v=part?b:a,u=part?c:b;int y=part?max(ymin,(int)ceilf(b.y)):ymin,top=part?yhi:min(yhi,(int)ceilf(b.y));
   if(y>=top)continue;
   float dx=(u.x-v.x)/(u.y-v.y);
   for(;y<top;y++){
    float x=a.x+ddx*(y-a.y),xx=v.x+dx*(y-v.y);
    int left=max(0,(int)ceilf(min(x,xx))),right=min(T,(int)ceilf(max(x,xx)));
    if(left>=right)continue;
    float Z=a.z+ddz*(y-a.y)+(left-x)*zx,L=a.l+ddl*(y-a.y)+(left-x)*lx;
    int off=y*T;
    for(int j=left;j<right;j++,Z+=zx,L+=lx)if(Z>z[off+j]){
     z[off+j]=Z;col[off+j]=tint(rgb,max(.2f,L));
    }
   }
  }
 }
 void stroke(V a,V b,float r,U rgb){
  float dx=b.x-a.x,dy=b.y-a.y,m=r/sqrtf(dx*dx+dy*dy+.001f);dx*=m;dy*=m;
  P v={a.x+dy,a.y-dx,a.z,.72},w={a.x-dy,a.y+dx,a.z,1.07},e={b.x+dy,b.y-dx,b.z,.74},f={b.x-dy,b.y+dx,b.z,1.09};
  tri(v,w,e,rgb);tri(w,e,f,rgb);
 }
 void draw(U*out,const Frame&f,const Cam&cam){
  if(!f.mode)return;
  key.clear(cam);
  int l=T,r=-1,lo=H*2,hi=-1;
  auto proj=[&](V q){return cam.project(q);};
  // Determine the true screen-space bounds, including the full forearm.
  for(auto &g:gs){
   if(g.mask && !f.mode)continue;
   if(g.mask==2&&f.mode!=2)continue;
   auto &m=f.bones[g.b];
   for(int j=0;j<g.n;j++){
    V v=proj(m.pos(g.p[j]));
    l=min(l,int(v.x));r=max(r,int(v.x));lo=min(lo,int(v.y));hi=max(hi,int(v.y));
   }
  }
  auto tip=proj(V{f.x,f.y,2});int X=tip.x,Y=tip.y;
  if(f.mode){l=min(l,X-480);r=max(r,X+480);lo=min(lo,Y-480);hi=max(hi,Y+480);}
  x0=max(0,(l-2)/2);x1=min(W,(r+4)/2);y0=max(0,(lo-2)/2);y1=min(H,(hi+4)/2);
  if(x0>=x1||y0>=y1)x0=x1=y0=y1=0;
  for(int y=y0*2;y<y1*2;y++)fill(z+y*T+x0*2,z+y*T+x1*2,-1e6f);
  for(auto &g:gs){
   if(g.mask && !f.mode)continue;
   if(g.mask==2&&f.mode!=2)continue;
   auto &m=f.bones[g.b];
   for(int j=0;j<g.n;j++){
    V world=m.pos(g.p[j]), v=proj(world),n=m.rotate(g.norm[j]);
    projected[j]=key.cast(cam,world);
    V ray=V{-800,640,1440}-world;
    auto unit=[](V a){return a*(1.f/sqrtf(a.x*a.x+a.y*a.y+a.z*a.z+.001f));};
    auto cosine=[](V a,V b){return clamp(a.x*b.x+a.y*b.y+a.z*b.z,0.f,1.f);};
    V sun=unit(ray),halfway=unit(sun+V{0,0,1});
    float d=cosine(sun,n), rim=cosine({.72f,-.29f,.62f},n);
    float sp=cosine(halfway,n);sp*=sp;sp*=sp;sp*=sp;sp*=sp;
    float edge=1.f-clamp(n.z,0.f,1.f);edge*=edge;
    float specular=g.col==0xe5ebf5?.095f:g.col==0xa39f92?.59f:.30f;
    vs[j]={v.x,v.y,v.z,.325f+.51f*sqrtf(d)+.193f*rim+specular*sp+.126f*edge};
   }
   U rgb=g.col<0?f.grip:g.col;
   if(rgb==0xe5ebf5)rgb=0xe6e5df;
   if(rgb==0x8793a0)rgb=0x89909a;
   for(int j=0;j<g.k;j+=3){
    key.triangle(projected[g.inds[j]],projected[g.inds[j+1]],projected[g.inds[j+2]]);
    P a=vs[g.inds[j]],b=vs[g.inds[j+1]],c=vs[g.inds[j+2]];
    if((b.x-a.x)*(c.y-a.y)<(b.y-a.y)*(c.x-a.x))tri(a,b,c,rgb);
   }
  }
  if(f.mode==1)for(int h=0;h<112;h++){
   auto a=f.strands[h];V prev=proj(a[0]),prior=key.cast(cam,a[0]);
   for(int j=1;j<=6;j++){
    float t=j/6.f,u=1-t;
    V pt=a[0]*(u*u*u)+a[1]*(3*u*u*t)+a[2]*(3*u*t*t)+a[3]*(t*t*t);
    V p=proj(pt),shadow=key.cast(cam,pt);
    key.strand(prior,shadow);prior=shadow;
    float rad=max(.61f,f.radius*(1.15f-.29f*t)*p.z*.00345f);

    U tone=j>=3+(h%3)?U(f.ink):0xc38850;
    stroke(prev,p,2*rad,tint(tone,.88f+.053f*(h%6)));prev=p;
   }
  }
  key.apply(out);
  for(int j=y0;j<y1;j++){
   for(int x=x0;x<x1;x++){
    int i=2*j*T+x*2;
    if(z[i]<-100&&z[i+1]<-100&&z[i+T]<-100&&z[i+T+1]<-100)continue;
    auto &b=out[j*W+x];auto c=[&](int k){return z[k]>-100?col[k]:b;};
    b=avg(avg(c(i),c(i+1)),avg(c(i+T),c(i+T+1)));
   }
  }
 }
};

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
int main(int argc,char**argv){
 auto geo=bytes<float>("geo.bin");float*q=geo.data();
 assert(*q++==23);int G=*q++;
 for(int i=0;i<G;i++){
  Geom g;g.b=*q++;g.mask=*q++;g.col=*q++;g.n=*q++;g.k=*q++;
  assert(g.n<21080);g.p=(V*)q;q+=g.n*3;g.norm=(V*)q;q+=g.n*3;
  for(int k=0;k<g.k;k++)g.inds.push_back(*q++);
  gs.push_back(g);
 }

 frames=bytes<Frame>("poses.bin");
 auto camera=bytes<Cam>("cams.bin");assert(camera.size()==6);
 // Fixed overhead plate, generated once by the studio. Legacy takes can
 // retain their own background by omitting the optional room cache.
 if(ifstream("room.bgra").good()){
  auto plate=bytes<U>("room.bgra");
  if(plate.size()!=S)throw runtime_error("Invalid studio plate");
  copy(plate.begin(),plate.end(),camera[0].bg);
 }
 struct Meta{int first,samples,cam;};auto meta=bytes<Meta>("meta.bin");
 assert(meta.back().first+1==frames.size());
 auto input=bytes<unsigned char>("paint.bin");auto t=input.data();
 for(int i=0;i<790;i++){
  Patch p;memcpy(&p,t,16);t+=16;p.data=new U[p.w*p.h];memcpy(p.data,t,p.w*p.h*4);t+=p.w*p.h*4;p.phase=t;t+=p.w*p.h;patch.push_back(p);
 }
 assert(t+4000000*4==input.data()+input.size());U* finish=new U[4000000];memcpy(finish,t,4000000*4);
 double tm=omp_get_wtime();
 #pragma omp parallel for
 for(int c=0;c<6;c++)for(int j=0;j<S;j++){
  V b=camera[c].local(j%W+.5f,j/W+.5f);
  float x=clamp((500+b.x)*2.0f-.5f,0.f,1998.999f),y=clamp((500-b.y)*2.0f-.5f,0.f,1998.999f);
  uv[c][j]={fabsf(b.x)<=500&&fabsf(b.y)<=500?int(y)*2000+int(x):-1,(unsigned short)(256*(x-int(x))),(unsigned short)(256*(y-int(y))),
     (unsigned short)clamp(256.f*(1.002f+.050f*(b.y-b.x)/500.f-.022f*(b.x*b.x+b.y*b.y)/500000.f),220.f,278.f)};
  camera[c].bg[j]&=0xffffff;
 }
 vector<int> order;
 if(argc>1){for(int i=1;i<argc;i++)order.push_back(atoi(argv[i]));}
 else{for(int i=0;i<meta.size();i++)order.push_back(i);}
 const int N=6;
 vector<unsigned char> pixels(N*S*3/2);
 #pragma omp parallel
 {
  auto render=new Renderer;auto bd=new Board;
  fill(bd->pix,bd->pix+4000000,0xcabcad);
  vector<U> plate(S),tmp(S),accum(S);
  int prev=-1;
  for(int base=0;base<order.size();base+=N){
   #pragma omp for schedule(static)
   for(int id=0;id<N;id++){
    int j=base+id;if(j>=order.size())continue;
    const auto &m=meta[order[j]];if(m.cam==6){memset(pixels.data()+id*S*3/2,128,S*3/2);continue;} auto &cam=camera[m.cam];
    auto &f=frames[m.first+m.samples/2];int index=int(f.i);
    while(prev+1<index)bd->put(++prev);
    if(f.f>=0&&index<790)bd->put(index,int(f.f*255));
    U* src=index==790?finish:bd->pix;
    for(int h=0;h<S;h++){
     auto v=uv[m.cam][h];if(v.off<0){plate[h]=cam.bg[h];continue;}
     U* a=src+v.off;
     U c=blend(blend(a[0],a[1],v.wx),blend(a[2000],a[2001],v.wx),v.wy);
     plate[h]=tint(c,v.gain/256.f);
    }
    for(int sample=0;sample<m.samples;sample++){
     auto &state=frames[m.first+sample];
     U* buf=(sample==0?accum:tmp).data();memcpy(buf,plate.data(),S*4);
     render->draw(buf,state,cam);
     if(sample>0){
      U w=round(256.f/(sample+1));
      for(int h=0;h<S;h++)accum[h]=blend(accum[h],buf[h],w);
     }
    }
    yuv(accum.data(),&pixels[id*S*3/2]);
   }
   #pragma omp single
   {
    fwrite(pixels.data(),3*S/2,min(N,(int)order.size()-base),stdout);
    if(base%(N*10)==0)fprintf(stderr,"%d %.2fs\n",base,omp_get_wtime()-tm);
   }
  }
 }
 fprintf(stderr,"done %d %.2fs\n",int(order.size()),omp_get_wtime()-tm);
 return 0;
}
