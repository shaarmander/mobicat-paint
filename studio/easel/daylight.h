// The emitter faces the canvas from above the painter's left shoulder.
// Project the swept brush volume onto the receiving surface. A disk light
// produces a spread proportional to separation from that surface.
struct Daylight {
 static constexpr int NX=W/3,NY=H/3;
 vector<float> shadow=vector<float>(NX*NY);
 float lx,ly;
 void cast(Camera& cam,V a,V b,float ra,float rb,float strength){
   auto project=[&](V p){
    float z=max(.02f,p.z-.22f);
    V q=cam.point({p.x+lx*z,p.y-ly*z,.22f});
    return V{(q.x-1)/3,(q.y-1)/3,z};
   };
   a=project(a);b=project(b);
   float k=cam.k/3;
   float dx=b.x-a.x,dy=b.y-a.y,inv=1/max(.0001f,dx*dx+dy*dy);
   float ma=k*(ra+.246f*a.z)+1.5f,mb=k*(rb+.246f*b.z)+1.5f;
   int ymin=max(0,int(min(a.y-ma,b.y-mb))),ymax=min(NY-1,int(max(a.y+ma,b.y+mb)));
   int xmin=max(0,int(min(a.x-ma,b.x-mb))),xmax=min(NX-1,int(max(a.x+ma,b.x+mb)));
   for(int j=ymin;j<=ymax;++j){
     float yy=j-a.y;
     for(int i=xmin;i<=xmax;++i){
       float xx=i-a.x;
       float t=sat((xx*dx+yy*dy)*inv);
       float x=xx-t*dx,y=yy-t*dy;
       float z=a.z+t*(b.z-a.z);
       float r=k*(ra+t*(rb-ra)),p=1.03f+k*.225f*z;
       float dist=sqrtf(x*x+y*y);
       float occlude=ease((r+p-dist)/p*.5f);
       // Thin occluders cover a smaller fraction of the key at a distance.
       float cover=min(1.f,1.45f*r/p);
       float umbra=strength*occlude*cover;
       shadow[j*NX+i]=max(shadow[j*NX+i],umbra);
     }
   }
 }
 void solve(Camera& cam,Frame& f,Stock& stock,V socket,V axis,V offset,float R,float away,float keyX,float keyY){
  lx=keyX;ly=keyY;
  fill(shadow.begin(),shadow.end(),0.f);
  for(int i=0;i<13;i++){
   float u=47+32*i;
   float radius=min(10.2f,R*.89f);
   cast(cam,socket+axis*u,socket+axis*(u+32),radius,radius,.80f);
  }
  cast(cam,socket-axis*3,socket+axis*47,R,R,.92f);
  // Reconstruct tuft sections from the physical contact trajectories.
  const int M=16,G=32;
  V guides[G][M+1],mean[M+1]={};
  for(int n=0;n<G;n++){
   int h=(n*112+56)/G;
   auto& g=f.strands[h];float rod[7];
   stock.tip(f.f,(n*stock.hairs+stock.hairs/2)/G,rod);
   V foot={rod[0]/6.f-500,500-rod[1]/6.f,.34f+rod[2]/250};
   V delta=(foot+offset-g[3])*(1-.93f*away);
   for(int i=0;i<=M;i++){
    float t=float(i)/M,a=1-t;
    V p=(g[0]+axis*(R*.62f))*(a*a*a)+(g[1]+delta*.24f-V{0,0,(1-away)*3.4f})*(3*a*a*t)
        +(g[2]+delta*.72f-V{0,0,f.radius*.63f})*(3*t*t*a)+(g[3]+delta)*(t*t*t);
    guides[n][i]=p;
    mean[i]=mean[i]+p*(1.f/G);
   }
  }
  float radius[M+1];
  for(int i=0;i<=M;i++){
    float var=0;
    for(int n=0;n<G;n++){
     auto d=guides[n][i]-mean[i];
     var+=d.x*d.x+d.y*d.y+d.z*d.z;
    }
    radius[i]=min(R*1.35f,sqrtf(var/G)*1.04f+f.radius*.66f+.27f);
  }
  // Broad tuft penumbra plus a narrower contact core. Keep the spread of
  // flat bristles in the contact core instead of treating it as a sphere.
  for(int i=0;i<M;i++){
    float fade=ease((M-i)/6.f);
    cast(cam,mean[i],mean[i+1],radius[i]*fade,radius[i+1]*fade,.90f*fade);
    for(int n=0;n<G;n++){
     float r=.22f+f.radius*1.26f+.25f*(M-i);
     cast(cam,guides[n][i],guides[n][i+1],r,r,.98f);
    }
  }
 }
 float at(int x,int y)const{
   float u=clamp((x-1.f)/3,0.f,NX-1.001f),v=clamp((y-1.f)/3,0.f,NY-1.001f);
   int a=int(u),b=int(v);u-=a;v-=b;
   auto p=shadow.data()+b*NX+a;
   return (p[0]*(1-u)+p[1]*u)*(1-v)+(p[NX]*(1-u)+p[NX+1]*u)*v;
 }
};
