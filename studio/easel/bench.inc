// A small perspective mesh pass for the props between lens and glass.
// Coordinates in mm. +Y points to the painter and +Z rises off the glass.
struct Bench {
 using V=Rgb;
 struct Vertex {float x,y,z;Rgb c;};
 struct Pixel {float z=1e12f;U color=0;};
 int w,h,top;
 V eye;
 float inv[9];
 vector<Pixel> depth;
 vector<float> shade;
 Bench(const Matrix &table,V camera,int width,int height,int low,int high):
    w(width),h(high-low),top(low),eye{420+camera.r*10,-190-camera.g*10,camera.b*10-576},
    depth(4*w*h),shade(w*h){
    assert(low>=0&&high<=height);
    auto m=table.a;
    for(int i=0;i<9;i++){
      int a=(i/3+1)%3,b=(i/3+2)%3,c=(i+1)%3,d=(i+2)%3;
      auto at=[&](int x,int y){int i=3*y+x;return i==8?1.f:m[i];};
      inv[i]=at(a,c)*at(b,d)-at(a,d)*at(b,c);
    }
 }
 static V cross(V a,V b){return {a.g*b.b-a.b*b.g,a.b*b.r-a.r*b.b,a.r*b.g-a.g*b.r};}
 static V unit(V a){return a*(1/sqrtf(max(.000001f,dot(a,a))));}
 Vertex project(V p,Rgb color,bool shadow)const{
   if(shadow)p={p.r+.46f*p.b,p.g-.22f*p.b,0};
   float t=p.b/(eye.b-p.b);
   float x=(p.r+(p.r-eye.r)*t)/840,y=(p.g+(p.g-eye.g)*t)/240;
   float k=(shadow?1.f:2.f)/(inv[6]*x+inv[7]*y+inv[8]);
   return {(inv[0]*x+inv[1]*y+inv[2])*k,(inv[3]*x+inv[4]*y+inv[5])*k-top*(shadow?1:2),
           dot(p-eye,p-eye),color};
 }
 void tri(Vertex a,Vertex b,Vertex c,bool shadow){
   float dx=b.x-a.x,dy=b.y-a.y,ex=c.x-a.x,ey=c.y-a.y,area=dx*ey-dy*ex;
   if(abs(area)<.00001f)return;
   int scale=shadow?1:2;
   int l=max(0,int(min({a.x,b.x,c.x}))),r=min(scale*w-1,int(max({a.x,b.x,c.x})));
   int t=max(0,int(min({a.y,b.y,c.y}))),bot=min(scale*h-1,int(max({a.y,b.y,c.y})));
   for(int y=t;y<=bot;y++)for(int x=l;x<=r;x++){
     float sx=x+.5f-a.x,sy=y+.5f-a.y;
     float u=(sx*ey-sy*ex)/area,v=(sy*dx-sx*dy)/area;
     if(u<0||v<0||u+v>1)continue;
     if(shadow){shade[y*w+x]=1;continue;}
     auto &p=depth[y*2*w+x];
     float z=a.z+u*(b.z-a.z)+v*(c.z-a.z);
     if(p.z>z)p={z,(a.c+(b.c-a.c)*u+(c.c-a.c)*v).pack()};
   }
 }
 struct SurfacePoint {V p,c;};
 // Curved surfaces are sampled before projection, including the cast shadow.
 template<class Shape> void mesh(int rows,int cols,Shape surface,bool casts=true){
   vector<Vertex> front(cols+1),flat(cols+1);
   for(int i=0;i<=rows;i++){
     Vertex a{},b{},sa{},sb{};
     for(int j=0;j<=cols;j++){
       auto [pos,color]=surface(i,j);
       auto next=project(pos,color,false),f=project(pos,color,true);
       if(i&&j){
         tri(a,b,next,false);tri(a,front[j],next,false);
         if(casts){tri(sa,sb,f,true);tri(sa,flat[j],f,true);}
       }
       a=front[j];b=front[j]=next;
       sa=flat[j];sb=flat[j]=f;
     }
   }
 }
 Rgb lit(V p,V n,Rgb base,float metal)const{
   V view=unit(eye-p);
   float a=sat(dot(n,{-.6f,.44f,.66f})),b=sat(dot(n,{.68f,-.09f,.72f}));
   V ref=n*(2*dot(n,view))-view;
   float glint=powf(sat(dot(ref,{-.61f,.42f,.672f})),17);
   float rim=powf(sat(dot(ref,{.75f,-.24f,.615f})),15);
   float strip=expf(-square((ref.r+.36f)*9))*sat(ref.g*3);
   float sky=.89f+.29f*ref.b-.42f*expf(-square((ref.b+.19f)*6));
   return (base*(.29f+.6f*a+.28f*b+.05f*sat(n.g))*(1-metal)+
        base*(metal*sky*.76f)+V{255,221,175}*((.16f+.87f*metal)*glint+metal*.68f*strip)
        +V{141,202,245}*(rim*(metal+.16f)))*(.68f+.32f*sat(p.b*.13f));
 }
 using Profile=initializer_list<pair<float,float>>;
 void turned(V p,V axis,Profile profile,Rgb base,float metal,int ribs=0){
   V u=unit(axis),side=unit(cross(u,abs(u.b)>.91f?V{0,1,0}:V{0,0,1})),up=cross(side,u);
   auto q=profile.begin();int count=profile.size()-1;
   mesh(count,40,[&](int i,int j){
     float phi=j*.15707963f;
     V n=side*cosf(phi)+up*sinf(phi);
     auto [x,r]=q[i];auto prev=q[max(0,i-1)],next=q[min(count,i+1)];
     V norm=unit(n*(next.first-prev.first)+u*(prev.second-next.second));
     V pos=p+u*x+n*r;
     float edge=ribs?(1+.36f*cosf(phi*ribs)):1;
     return SurfacePoint{pos,lit(pos,norm,base,metal)*edge};
   });
 }
 struct TubePose {
   V base,axis,cap,capAxis;
   float wear,length;
   bool out,prone;
 };
 static TubePose pose(const Palette &s,int k){
   auto q=s.tubes[k];bool out=q.slot>=0;
   float seed=Palette::rnd(102*k+17*q.touches+1);
   float tilt=Palette::rnd(k*61+q.touches*27+2)-.5f;
   float wear=sat(q.used/10500.f);
   float length=120-26*wear+10*Palette::rnd(k+12);
   V base={Palette::rack[k]+18*tilt,-42-33*seed,1};
   V axis=unit({.31f*tilt,-.18f-.14f*seed,1});
   // Keep one closed tube on its side at the rear of the glass.
   bool prone=(k==5||k==0)&&!out;
   if(prone){
     base=k==5?V{490,-23,19}:V{145,-62+22*seed,19};
     axis=unit(k==5?V{1,-.25f,.021f}:V{-1,.18f,.021f});
   }
   if(out){
     float side=q.slot?-1:1;
     base={q.slot?714+33*seed:123-42*seed,142+70*tilt,15};
     axis=unit({-side*(.18f+.82f*seed),-.85f,.057f});
   }
   V cap=out?V{q.slot?769.f:54.f,194+tilt*46,0}:base;
   return {base,axis,cap,out?V{0,0,1}:axis,wear,length,out,prone};
 }
 void tube(const Palette &s,int k){
   auto [base,axis,cap,dir,wear,length,out,prone]=pose(s,k);
   V left=unit(cross(axis,out||prone?V{0,0,1}:V{0,1,0})),up=cross(left,axis);
   Rgb band=rgb(Palette::paint[k]);
   // The roll advances into the foil, leaving narrower, buckled shoulders.
   mesh(56,44,[&](int i,int j){
     float t=i/56.f,a=j*.14279966f;
     float x=12+(length-12)*t,fold=sat((t-.58f+.22f*wear)*2.5f);
     float r=(19.8f+4.3f*fold-11*sat(1-t*8))*(1-.065f*wear);
     float kink=sinf(13*a+t*17+k)*.54f+.6f*cosf(t*44+5*a);
     r+=kink*(.27f+1.3f*fold+.48f*wear);
     float flat=1-.93f*fold;
     V p=base+axis*x+left*(r*cosf(a))+up*(flat*r*sinf(a)+fold*(out||prone?-14:0));
     V n=unit(left*(flat*cosf(a))+up*sinf(a)+axis*(kink*(.072f+.24f*fold)-.43f*sat(1-t*8)));
     bool foil=i<11||i>43;
     Rgb c=foil?V{162,152,138}:i<25?band:V{235,218,181};
     if(i==11||i==26||i==42)c={189,131,51};
     float print=cosf(a*2+.55f*k);
     if(i==29||i==40)c=V{109,72,43}*(.95f+.12f*sinf(a*21));
     if((i==31||i==37||i==38)&&print>-.35f)c=V{63,52,40}*(.9f+.43f*sinf(a*13));
     if(i>31&&i<37&&print>.46f+.16f*abs(i-34))c=band*.77f;
     if(i==34&&print>.89f)c={240,194,86};
     if(i>47)c=c*(.82f+.16f*cosf(a*23));
     return SurfacePoint{p,lit(p,n,c,foil?.7f:.15f)};
   });
   V edge=base+axis*length+up*(out||prone?-14:0);
   turned(edge-left*25,left,{{0,1},{1,2.9f},{48,2.9f},{50,1}},V{186,173,144},.63f);
   turned(base,axis,{{0,0},{0,7},{11,8},{13,10},{20,18.9f}},V{173,155,131},.64f);
   if(out){
     turned(base,axis,{{-2,0},{-2,5},{0,6},{.4f,5}},band,.13f);
     for(int j=0;j<3;j++)turned(base+axis*(1+3*j),axis,{{0,8},{1,8.5f},{2,8}},V{194,182,160},.8f);
   }
   turned(cap,dir,{{0,0},{0,10},{2,12},{14,11.5f},{16,10},{16,0}},V{49,40,37},.18f,17);
   if(out)turned(cap,dir,{{16,0},{16.4f,7},{17,7}},band,.15f);
 }
 void knife(const Palette &s){
   V dir{cosf(s.angle),sinf(s.angle),0},side{-dir.g,dir.r,0},z{0,0,1};
   V p{s.tx,s.ty,0};
   // The ground edge catches a bright reflection while dried pigment clings
   // to the tip. A cranked shank lifts the handle clear of the mixing glass.
   mesh(52,16,[&](int i,int j){
     float t=i/52.f,v=(j-8)*.125f,x=-153+146*t;
     float w=1+22*powf(sat(sinf(3.14159265f*powf(t,.80f))),.64f)*(1-.22f*t)+3*t;
     V r=p+dir*x+side*(w*v)+z*(2.9f+5*t*t+1.35f*v+.42f*(1-v*v));
     float light=.73f+.25f*cosf(v*2.4f+t*5)+.26f*expf(-square((t-.48f+v*.1f)*9));
     V steel=V{223,222,212}*light;
     if(abs(v)>.85f)steel=v>0?V{72,64,51}:V{255,248,224};
     float stuck=sat((.27f-t+.072f*sinf(v*6)+.08f*v-.065f*sinf(19*v+3*t))*23);
     return SurfacePoint{r,steel*(1-stuck)+(s.last*(.87f+.16f*sinf(30*v+4*t))+V{16,12,9})*stuck};
   });
   V join=p-dir*10+z*7,mid=p+dir*12+z*15;
   turned(join,mid-join,{{0,3.7f},{12,4.4f},{28,3.8f}},V{208,190,156},.83f);
   V h=mid-dir*2;
   turned(h,dir,{{0,4},{10,4},{11,9},{26,11},{31,10}},V{208,143,60},.68f);
   turned(h+dir*22,dir,{{0,11},{1.6f,11}},V{73,43,27},.3f);
   turned(h,dir,{{27,9},{34,11},{59,11.7f},{105,14},{132,15},{147,13},{155,7},{157,0}},
      V{150,60,27},.08f);
   for(int i:{51,119}){
     V n=unit(V{0,.83f,.6f});
     turned(h+dir*i+n*(i==51?10:13),n,{{0,3.2f},{2,3.1f},{2.4f,0}},V{242,178,90},.61f);
   }
 }
 // Raise the paint relief above the glass. A single surface normal controls
 // both the colour highlight and the silhouette seen from the low cameras.
 void impasto(const Palette& s){
   auto corner=[&](int x,int y){
     auto &p=s.pool[y*s.A+x];
     return project({x+.5f,y+.5f,p.depth},
        s.sample((x+.5f)/s.A,(y+.5f)/s.B,{131,105,81}),false);
   };
   for(int j=2;j<s.B-3;j++)for(int i=2;i<s.A-3;i++){
     int n=j*s.A+i;
     if(s.pool[n].depth<.22f||s.pool[n+1].depth<.08f||
        s.pool[n+s.A].depth<.08f||s.pool[n+s.A+1].depth<.08f)continue;
     auto a=corner(i,j),b=corner(i+1,j),c=corner(i,j+1),d=corner(i+1,j+1);
     tri(a,b,d,false);tri(a,c,d,false);
   }
 }
 template<class Write> void draw(const Palette &s,Write write){
   for(int k=0;k<s.K;k++)tube(s,k);
   knife(s);
   impasto(s);
   vector<float> temp(w*h);
   for(int step=0;step<2;step++){
     int r=step?3:2;
     for(int y=0;y<h;y++){
       float sum=0;
       for(int x=-r;x<w;x++){
         if(x+r<w)sum+=shade[y*w+x+r];
         if(x-r>0)sum-=shade[y*w+x-r-1];
         if(x>=0)temp[y*w+x]=sum/(2*r+1);
       }
     }
     for(int x=0;x<w;x++){
       float sum=0;
       for(int y=-r;y<h;y++){
         if(y+r<h)sum+=temp[(y+r)*w+x];
         if(y-r>0)sum-=temp[(y-r-1)*w+x];
         if(y>=0)shade[y*w+x]=sum/(2*r+1);
       }
     }
   }
   for(int y=0;y<h;y++)for(int x=0;x<w;x++){
     Rgb c;int n=0;
     for(int j:{0,1})for(int k:{0,1}){
       auto &p=depth[(2*y+j)*2*w+2*x+k];
       if(p.z<1e11f){c=c+rgb(p.color);n++;}
     }
     float sh=sat(shade[y*w+x]);
     if(n||sh>.002f)write((top+y)*w+x,c*.25f,(1-n*.25f)*(1-.64f*sh));
   }
 }
};
