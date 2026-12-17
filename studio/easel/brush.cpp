#define main preview_main
#include "../reel15/film.cpp"
#undef main
using B=unsigned char;
float sat(float x){return min(1.f,max(0.f,x));}
float ease(float x){x=sat(x);return x*x*(3-2*x);}
float length(V a){return sqrtf(a.x*a.x+a.y*a.y+a.z*a.z);}
V unit(V a){return a*(1.f/max(.00001f,length(a)));}
V mix(V a,V b,float t){return a+(b-a)*t;}
V color(U c){return {float((c>>16)&255),float((c>>8)&255),float(c&255)};}
U rgb(V a){return (U(clamp(a.x,0.f,255.f))<<16)|(U(clamp(a.y,0.f,255.f))<<8)|U(clamp(a.z,0.f,255.f));}
float noise(int seed){U n=seed;n^=n>>16;n*=0x7feb352du;n^=n>>15;n*=0x846ca68bu;n^=n>>16;return (n&65535)/65535.f;}
struct Meta{int first,n,c;};
struct Sample{U c;float z;};
struct Stock{
 int x,y,w,h;
 vector<Sample> pre,post;
 vector<float> rods;int hairs=0,rows=0;
 void read(int id,int count){
   hairs=count;
   rods=bytes<float>(("rods"+to_string(id)+".bin").c_str());
   rows=rods.size()/(hairs*7+1);assert(rows>1);
   for(int i=0;i<2;i++){
     ifstream in("patch"+to_string(id)+(i?"b":"a"),ios::binary);
     int d[4];in.read((char*)d,16);x=d[0];y=d[1];w=d[2];h=d[3];
     auto& a=i?post:pre;a.resize(w*h);
     in.read((char*)a.data(),w*h*sizeof(Sample));assert(in);
   }
 }
 float u(float world)const{return clamp((world+500)*6-x-.5f,1.f,w-2.01f);}
 float v(float world)const{return clamp((500-world)*6-y-.5f,1.f,h-2.01f);}
 void tip(float t,int i,float* out)const{
   int s=7*hairs+1,k=0;
   while(k+2<rows&&rods[(k+1)*s]<t)k++;
   float a=sat((t-rods[k*s])/(rods[(k+1)*s]-rods[k*s]));
   for(int j=0;j<7;j++){int n=k*s+1+i*7+j;out[j]=(1-a)*rods[n]+a*rods[n+s];}
 }
};
struct Setting{int start,end;float x,y,z,width,elev;int id;U other;bool sweep;int fibers;bool prev,next;int screen;};
Setting sets[]={
#include "settings.inc"
};
struct Camera{
 Setting g;float c,s,k;
 Camera(Setting v):g(v){float ang=v.elev*.01745329f;c=cosf(ang);s=sinf(ang);k=W/v.width;}
 V point(V p)const{
  float y=p.y-g.y;
  return {W*.5f+(p.x-g.x)*k,H*.5f-((p.z-g.z)*c+y*s)*k,-y*c+p.z*s};
 }
};
struct Tex{U a,b;float phase,z0,z1;};
struct Plane{
 Camera cam;vector<Tex> tex;
 Stock* src;
 float level(float x,float y,float progress)const{
   int side=src->w;
   float u=src->u(x),v=src->v(y);
   int i=int(v)*side+int(u);
   auto val=[&](int j){float q=ease(24.f*(progress-(src->post[j].c>>24)/255.f)+.5f);
    return (src->pre[j].z*(1-q)+q*src->post[j].z)/250.f;};
   float ax=u-int(u),ay=v-int(v);
   return (val(i)*(1-ax)+val(i+1)*ax)*(1-ay)+(val(i+side)*(1-ax)+val(i+side+1)*ax)*ay;
 }
 Plane(Setting st,Stock &stock):cam(st),tex(S),src(&stock){
  const float dx=1.f/cam.k,dy=dx/cam.s;
  #pragma omp parallel for
  for(int j=0;j<H;j++){
   float y=st.y+((H*.5f-j)*dx+st.z*cam.c)/cam.s;
   for(int i=0;i<W;i++){
    int n=j*W+i;
    float x=st.x+(i-W*.5f)*dx;
    // Intersect the orthographic camera ray with the solved skin. The
    // normal comes from that same surface, in micrometres on both axes.
    auto sample=[&](const vector<Sample>& img,float& phase,float& z){
     int side=stock.w;
     float u=stock.u(x),v=0;
     float fx=u-int(u),fy=0;int b=0;
     auto val=[&](auto get){
      return (get(b)*(1-fx)+get(b+1)*fx)*(1-fy)+(get(b+side)*(1-fx)+get(b+side+1)*fx)*fy;
     };
     float yy=y;
     for(int it=0;it<4;it++){
      v=stock.v(yy);
      b=int(u)+side*int(v);fy=v-int(v);
      z=val([&](int k){return img[k].z;})/250.f;
      yy=y-z*cam.c/cam.s;
     }
     auto get=[&](int ch){return val([&](int k){return float((img[k].c>>(16-8*ch))&255);});};
     V col{get(0),get(1),get(2)};
     float film=val([&](int k){return max(0.f,img[k].z-5);});
     float du=val([&](int k){return img[k+1].z-img[k-1].z;})*(3.f/250.f);
     float dv=val([&](int k){return img[k+side].z-img[k-side].z;})*(3.f/250.f);
     V N=unit({-du,dv,1});
     V L=unit({-.39f,.65f,.89f}),Vw={0,-cam.c,cam.s};
     V halfway=unit(L+Vw);
     auto dot=[](V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;};
     float ndl=sat(dot(L,N)),ndh=sat(dot(halfway,N));
     float cover=1-expf(-film/28.f),rough=.54f-.19f*cover;
     float a2=rough*rough*rough*rough;
     float D=a2/(3.14159f*powf(1+(a2-1)*ndh*ndh,2));
     float glint=min(52.f,cover*3.7f*D*ndl);
     phase=val([&](int k){return (stock.post[k].c>>24)/255.f;});
     return rgb(col*(.65f+.45f*ndl)+V{1,.98f,.94f}*glint);
    };
    Tex& px=tex[n];
    px.a=sample(stock.pre,px.phase,px.z0);
    px.b=sample(stock.post,px.phase,px.z1);
   }
  }
 }
};
const Frame* pathFrames;
#include "daylight.h"
struct Lens{
 Daylight lamp;
 vector<unsigned char> brushMask=vector<unsigned char>(S);
 int minx,miny,maxx,maxy;
 void shutter(V v){
   float len=hypotf(v.x,v.y);
   if(len<1.3f||maxx<minx)return;
   int rad=min(27,max(1,int(len*.5f+.5f)));
   int offsets[55];
   for(int t=-rad;t<=rad;t++)offsets[t+rad]=lround(v.x*t/len)+W*lround(v.y*t/len);
   int i0=max(0,minx-rad),i1=min(W-1,maxx+rad),j0=max(0,miny-rad),j1=min(H-1,maxy+rad);
   for(int j=j0;j<=j1;j++)for(int i=i0;i<=i1;i++){
     int n=j*W+i;
     U base=soft[n];
     V sum={};
     for(int k=0;k<=2*rad;k++){
       int p=clamp(n+offsets[k],0,S-1);
       if(abs(i-p%W)>rad+1)p=n;
       sum=sum+color(brushMask[p]?col[p]:base);
     }
     soft[n]=rgb(sum*(1.f/(2*rad+1)));
   }
   for(int j=j0;j<=j1;j++)copy_n(&soft[j*W+i0],i1-i0+1,&col[j*W+i0]);
 }
 vector<U> col,soft;
 vector<float> depth,shade,blur;
 Lens():col(S),soft(S),depth(S),shade(S/4),blur(S/4){}
 void capsule(V a,V b,float r,V pigment,float shine,bool metal=false){
  float vx=b.x-a.x,vy=b.y-a.y;
  float len=sqrtf(vx*vx+vy*vy+.00001f),inv=1.f/len;
  float nx=-vy*inv,ny=vx*inv,ax=vx*inv,ay=vy*inv;
  float rr=r*r,dr=1.f/r;
  int y0=max(0,(int)floorf(min(a.y,b.y)-r)),y1=min(H-1,(int)ceilf(max(a.y,b.y)+r));
  int x0=max(0,(int)floorf(min(a.x,b.x)-r)),x1=min(W-1,(int)ceilf(max(a.x,b.x)+r));
  float key=nx*(-.65f)+ny*(-.7f);
  for(int y=y0;y<=y1;y++){
   float h=y-a.y;
   int l=x0,m=x1;
   if(fabsf(vy)>r){
    float x=a.x+h*vx/vy,w=r*len/fabsf(vy)+1;
    l=max(l,int(x-w));m=min(m,int(x+w));
   }
   for(int x=l;x<=m;x++){
    float g=x-a.x,t=g*ax+h*ay,e=t-clamp(t,0.f,len);
    float q=nx*g+ny*h,rad=rr-q*q-e*e;if(rad<=0)continue;
    float w=sqrtf(rad),z=a.z+(b.z-a.z)*sat(t*inv)+w*scale;
    int j=y*W+x;if(z<depth[j])continue;
    float u=q*dr,f=w*dr,lit=.57f+.28f*f+.26f*key*u;
    float glow=sat(1.f-2.9f*(u-key*.49f)*(u-key*.49f));
    glow*=glow;glow*=glow;glow*=glow;
    if(metal){lit=.58f+.19f*f+.2f*sinf(u*5)+.19f*cosf(8*u)+.08f*cosf(21*u);glow+=.3f*sat(1-abs(u-.62f)*10);}
    float spec=glow*shine;V result=pigment*lit+V{spec,spec*.98f,spec*.96f};
    float coverage=sat(.5f+(rad-.09f)*dr*.57f);
    col[j]=coverage>.99f?rgb(result):rgb(mix(color(col[j]),result,coverage));
    depth[j]=z;brushMask[j]=1;minx=min(minx,x);maxx=max(maxx,x);miny=min(miny,y);maxy=max(maxy,y);
   }
  }
 }
 float scale;
 void paint(Plane &plane,Frame f,U*out,int frame){

  auto st=plane.cam.g;
  // A drifting close focus rig. Never reset it at a stroke boundary.
  const float t=(st.screen+frame-st.start)/24.f;
  float sx=.0058f*sinf(.78f*t+.3f)+.0023f*cosf(1.91f*t)+.00047f*sinf(4.3f*t);
  float sy=.0074f*cosf(.71f*t)+.0021f*sinf(1.62f*t)+.00053f*sinf(3.4f*t);
  st.x+=sx*st.width; st.y+=sy*st.width;
  st.width*=.971f+.0047f*cosf(t*.69f);
  st.elev+=.49f*sinf(.54f*t+.8f)+.108f*cosf(1.49f*t);
  Camera cam(st);
  float sunX=.48f+.031f*sinf(.67f*t), sunY=.740f+.020f*cosf(.75f*t);
  float exposure=1.f+.013f*sinf(.74f*t+.34f)+.007f*cosf(1.96f*t);

  scale=1.f/cam.k;
  V center={},tip={},d1={};
  for(auto &g:f.strands){center=center+g[0];tip=tip+g[3];d1=d1+g[1];}
  center=center*(1.f/112);tip=tip*(1.f/112);d1=d1*(1.f/112);
  V axis=unit(center-d1);
  // Enter gently, unload in contact, then draw the tuft clear. For a
  // long through-stroke the entry and release occur outside this lens.

  const int left=st.end-1-frame, right=frame-st.start;
  bool approaching=right<4,departing=left<5;
  const bool returning=(approaching && st.prev)||(departing && st.next);
  float away=ease(max((4-right)/4.f,(5-left)/4.f));
  float press=1-away;
  V exit=unit(V{axis.x,axis.y,.48f});
  V offset=exit*(away*1.31f*st.width);
  offset.z+=sqrtf(away)*st.width*.12f;
  // Between strokes with the same brush, lift and arc to the next start.
  if(returning){
    const auto& partner=pathFrames[approaching?st.start-1:st.end];
    float phase=approaching?(4-right)/10.f:(5-left)/10.f;
    V step=V{partner.x,partner.y,0}-V{f.x,f.y,0};
    float arc=sinf(3.14159265f*phase);
    offset=step*ease(phase)+V{0,-.048f*st.width*arc,arc*(.115f*st.width+.105f*length(step))};
    press=1-arc;
    away=arc;
  }
  for(auto &g:f.strands)for(auto &v:g)v=v+offset;
  center=center+offset;
  float focus=cam.point(tip).z*.56f;

  float R=st.fibers<500?6.3f:st.fibers>1500?23.f:12.5f;
  V socket=center+axis*R*.61f;
  if(st.fibers>1500)for(auto& g:f.strands){
    V r=g[0]-center;
    g[0]=center+r*.358f;
    g[1]=g[1]-r*.51f;
  }
  lamp.solve(cam,f,*plane.src,socket,axis,offset,R,away,sunX,sunY);
  auto& c0=plane.cam;
  float kx=c0.k/cam.k,ky=kx*c0.s/cam.s;
  float bx=W*.5f*(1-kx)+(st.x-c0.g.x)*c0.k;
  float by=H*.5f*(1-ky)-((st.y-c0.g.y)*c0.s+st.z*(cam.c*c0.s/cam.s-c0.c))*c0.k;
  for(int y=0;y<H;y++){
   float dep=-((H*.5f-y)/cam.k+st.z*cam.c)*cam.c/cam.s;
   float v=by+ky*y;
   int row=int(v)*W;v-=int(v);
   float sky=exposure+.016f*(.5f-float(y)/H);
   for(int x=0;x<W;x++){
    int j=y*W+x;
    float u=bx+kx*x;
    const Tex* px=plane.tex.data()+row+int(u); u-=int(u);
    auto tap=[&](const Tex& b){
      float progress=approaching?0.f:departing||f.f>=.999f?1.f:ease((f.f-b.phase)*110.f+.33f);
      return color(blend(b.a,b.b,int(256*progress)));
    };
    V base=mix(mix(tap(px[0]),tap(px[1]),u),mix(tap(px[W]),tap(px[W+1]),u),v);
    float sh=lamp.at(x,y);
    float illum=sky+.014f*(.5f-float(x)/W);
    col[j]=rgb({base.x*illum*(1.009f-.391f*sh),base.y*illum*(1.f-.349f*sh),base.z*illum*(.988f-.295f*sh)});
    auto& b=px[0];depth[j]=dep+(f.f>=b.phase?b.z1:b.z0)/cam.s;
   }
  }
  soft=col;
  fill(brushMask.begin(),brushMask.end(),0);
  minx=W;miny=H;maxx=maxy=0;
  auto cyl=[&](float l,float h,float r,V c,float spec,bool metal=true){capsule(cam.point(socket+axis*l),cam.point(socket+axis*h),cam.k*r,c,spec,metal);};
  cyl(44,680,min(10.2f,R*.89f),{35,70,67},37,false);
  cyl(-3,47,R,{161,146,126},70);
  cyl(38,42,R*1.017f,{106,85,61},46);
  cyl(34,35,R*1.023f,{177,149,106},65);
  V oil=color(U(f.ink));
  // Guide each tuft with the solved contact coordinates (six cells per quarter mm).
  // Release into the hand replay as the brush leaves the support.
  float ramp=1-.93f*away;
  auto& stock=*plane.src;
  for(int h=0;h<112;h++){
   auto g=f.strands[h];
   for(int n=0;n<10;n++){
    int id=h*989+n*19+12345;
    float phi=noise(id)*6.2831853f;
    float a=cosf(phi)*f.radius*1.11f,b=sinf(phi)*f.radius*.99f;
    float jitter=noise(id+1)-.5f;
    V adj{a,b,.65f*jitter};
    V p0=g[0]+adj+axis*(R*.62f),p1=g[1]+adj*1.16f,p2=g[2]+adj*1.28f,p3=g[3]+adj*1.2f;
    float size=clamp(f.radius*(.101f+.081f*noise(id+8)),.055f,.238f);
    float support=plane.level(p3.x,p3.y,f.f);
    p3.z=support+max(size+.02f,p3.z-f.radius-.5f+size+.45f*jitter);
    p2.z-=f.radius*.63f;
    p1.z-=press*3.4f;
    p3.x+=.72f*jitter;p3.y+=.61f*jitter;
    float scatter=noise(h*111+21);
    float stray=(scatter>.91f?1.75f:.45f)*f.radius;
    p3.x+=stray*(noise(h*37)-.5f);p3.y+=stray*(noise(h*59)-.5f);
    p3.z+=stray*sat(scatter*9-8.25f);
    p2.y+=a*.82f; p2.x+=b*.62f;
    int hair=(h*10+n)*stock.hairs/1120;
    float rod[7];stock.tip(f.f,hair,rod);
    V point={rod[0]/6.f-500,500-rod[1]/6.f,0};
    // Preserve independent root depth along the brush.

    point.x+=.21f*jitter+.025f*(g[3].x-tip.x-offset.x);
    point.y+=.21f*jitter+.025f*(g[3].y-tip.y-offset.y);
    point.z=plane.level(point.x,point.y,f.f)+size+.025f+rod[2]/250;
    point=point+offset;
    V shift=(point-p3)*ramp;
    p3=p3+shift;p2=p2+shift*.72f;p1=p1+shift*.24f;
    p2.z+=ramp*rod[3]*.0013f;
    p2.x+=ramp*rod[4]*.001f;
    p1.y+=ramp*rod[5]*2;
    float form=.80f+.27f*sat(.54f+((g[0].y-center.y)*.78f+(g[0].z-center.z)*.48f)/R);
    V tan=mix(V{79,40,22},V{213,168,107},noise(id+2))*form;
    float wet=.52f+.17f*(noise(h*193)-.5f)+.09f*jitter+.15f*f.f;
    // The roots are sorted across the ferrule, as in the two-tone
    // charge in wet.inc. Keep each load visible down to its contact.
    V tintOil=mix(oil,color(st.other),(hair+.5f)/stock.hairs);
    if(returning){
      const auto& partner=pathFrames[approaching?st.start-1:st.end];
      float step=approaching?(4-right)/10.f:(5-left)/10.f;
      tintOil=mix(tintOil,color(U(partner.ink)),ease(step));
    }
    float variation=.90f+.14f*noise(id+4)+.07f*noise(73*h);
    V prev=cam.point(p0);
    for(int j=1;j<=26;j++){
     float t=j/26.f,u=1-t;
     V p=p0*(u*u*u)+p1*(3*u*u*t)+p2*(3*u*t*t)+p3*(t*t*t);
     p.z=max(size+.02f+(p.z<4.f?plane.level(p.x,p.y,f.f):0.f),p.z);
     V next=cam.point(p);float satn=ease((t-wet)*7.7f);
     float radius=max(.54f,cam.k*size*(1.07f-.23f*t+.83f*satn));
     capsule(prev,next,radius,mix(tan,tintOil*(variation*1.073f*form),satn),6+satn*(16+27*noise(id+5)));
     prev=next;
    }
   }
  }
  // Integrate the moving foreground over the shutter interval. The
  // stationary paint beneath it remains in focus during a quick lift.
  V velocity={};
  if(returning){
    const auto& partner=pathFrames[approaching?st.start-1:st.end];
    float phase=approaching?(4-right)/10.f:(5-left)/10.f;
    V step=V{partner.x-f.x,partner.y-f.y,0};
    velocity=step*(.6f*phase*(1-phase))+V{0,-.048f*st.width,.115f*st.width+.105f*length(step)}*(.31416f*cosf(phase*3.14159f));
  }else if(approaching||departing){
    float q=sat(max((4-right)/4.f,(5-left)/5.f));
    velocity=exit*(st.width*1.31f*6*q*(1-q)/(approaching?4:5));
  }else{
    auto &a=pathFrames[frame-1],&b=pathFrames[frame+1];
    velocity=V{b.x-a.x,b.y-a.y,0}*.5f;
  }
  V motion=cam.point(tip+velocity)-cam.point(tip);
  shutter(motion*(returning||approaching||departing?.315f:.19f));
  // Shallow depth of field, focal plane through the bristle tips.
  for(int i=0;i<S;i++){
   int y=i/W,x=i%W;
   float defocus=max(0.f,abs(depth[i]-focus)*cam.k-137.f);
   int rad=min(18,int((st.sweep?.013f:.010f)*defocus));
   if(rad==0){soft[i]=col[i];continue;}
   int lo=max(-x,-rad),hi=min(W-1-x,rad);
   V sum={};for(int p=lo;p<=hi;p++)sum=sum+color(col[i+p]);
   soft[i]=rgb(sum*(1.f/(hi-lo+1)));
  }
  for(int i=0;i<S;i++){
   int y=i/W,x=i%W;
   float defocus=max(0.f,abs(depth[i]-focus)*cam.k-137.f);
   int rad=min(18,int((st.sweep?.013f:.010f)*defocus));
   int lo=max(-y,-rad),hi=min(H-1-y,rad);
   V sum={};for(int p=lo;p<=hi;p++)sum=sum+color(soft[i+p*W]);
   float dx=x*1.f/W-.5f,dy=y*1.f/H-.5f;
   out[i]=rgb(sum*((1.06f-.29f*(dx*dx+dy*dy))/(hi-lo+1)));
  }
 }
};
int main(int argc,char**argv){

 auto poses=bytes<Frame>("poses.bin");auto meta=bytes<Meta>("meta.bin");pathFrames=poses.data();
 for(size_t i=0;i<size(sets);i++){
  auto st=sets[i];Stock stock;stock.read(st.id,st.fibers);Plane plane(st,stock);int n=st.end-st.start;
  vector<B> output(S*3/2*n);
  #pragma omp parallel
  {
   Lens lens;vector<U> pix(S);
   #pragma omp for schedule(dynamic)
   for(int k=0;k<n;k++){
    int j=st.start+k;auto m=meta.at(j);
    auto &f=poses[m.first+m.n/2];assert(int(f.i)==st.id);lens.paint(plane,f,pix.data(),j);
    yuv(pix.data(),output.data()+k*S*3/2);
   }
  }
  fwrite(output.data(),1,output.size(),stdout);fprintf(stderr,"done %zu\n",i);
 }
}
