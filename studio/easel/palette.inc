// 1 mm square cells on the mixing glass. Each mm of height is one microlitre.
// The stroke ledger supplies the brush charge. Never feed a new colour or
// volume back to the already committed canvas.
struct Palette {
 static constexpr int A=840,B=240,K=7;
 static constexpr U paint[K]={0xfff6dc,0xf5ad29,0xcd3b1b,0x74342a,0x26378a,0x368347,0x201c24};
 static constexpr float source[K]={129,220,284,365,488,593,664};
 static constexpr float rack[K]={83,181,247,327,428,503,677};
 struct Dab { Rgb c;float depth=0,coverage=0; };
 vector<Dab> pool=vector<Dab>(A*B);
 struct Tube { float used=0;int touches=0,slot=-1; };
 Tube tubes[K];
 int loose[2]={-1,-1},loads=0,lastMove=-12,moves=0,folds=0;
 struct Mix {float x=0,y=0,charge=0;int visits=0;};
 Mix mixes[K];
 float tx=516,ty=190,angle=.13f,mx=0,my=0;
 Rgb last={226,197,138};
 double dispensed=0,removed=0;
 static float rnd(int j){
   U n=U(j)*2654435761u;n=(n^(n>>16))*2246822519u;
   return ((n^(n>>13))&65535u)*(1.f/65536);
 }
 static int pigment(Rgb c){
   if(c.g>c.r*1.067f&&c.g>c.b*1.1f)return 5;
   if(c.b>c.r*1.16f&&c.b>c.g*1.1f&&c.b>48)return 4;
   if(c.r>c.g*1.35f&&c.r>152)return c.g>c.r*.57f?1:2;
   if(c.y()>168)return 0;
   if(c.r>c.b+12&&c.r>c.g+5)return 3;
   return c.y()<94?6:0;
 }
 struct Portion {int i;float w;};
 vector<Portion> brush;
 // Rounded knife and brush footprints include the ridge where the blade lifts.
 // Weights are normalized after clipping so a stroke at the rim cannot leak paint.
 void stroke(float x,float y,float length,float width,float theta,int seed,bool squeeze=false){
   brush.clear();
   float cs=cosf(theta),sn=sinf(theta),rx=abs(cs)*length+abs(sn)*width*1.45f+2;
   float ry=abs(sn)*length+abs(cs)*width*1.45f+2;
   for(int j=max(2,int(y-ry));j<=min(B-3,int(y+ry));j++)
    for(int i=max(2,int(x-rx));i<=min(A-3,int(x+rx));i++){
     float s=((i-x)*cs+(j-y)*sn)/length;
     if(abs(s)>=1)continue;
     float t=(-(i-x)*sn+(j-y)*cs)/width+.2f*s*s+.11f*sinf(5*s+seed);
     float e=1-t*t-s*s*(squeeze?1:.65f)-.16f*s-.09f*sinf(t*14+s*3+seed)-.13f*rnd(i+A*j+seed);
     if(e<=0)continue;
     float h=squeeze?e*(.84f+.28f*sin(6*t-3*s)):(.35f+1.25f*expf(-square(7*(e-.18f)))+1.9f*sat(5*s-3));
     brush.push_back({j*A+i,h*sat(e*7)*sat((1-abs(s))*14)});
    }
 }
 static void wet(Dab &d){
   d.coverage=1-expf(-d.depth*11);
 }
 void lay(float volume,Rgb c,Rgb d,int id){
   double sum=0;for(auto q:brush)sum+=q.w;
   assert(sum>0);
   for(auto q:brush){
     auto &p=pool[q.i];float v=volume*q.w/sum;
     float f=.5f+.42f*sinf(.23f*(q.i/A)+.087f*(q.i%A)+id);
     Rgb tint=c*f+d*(1-f);
     p.c=p.c+(tint-p.c)*(v/max(1e-12f,p.depth+v));
     p.depth+=v;wet(p);
   }
 }
 // Pick up a measured quantity. A second, broader pass catches paint at the
 // edges if the middle has already been scraped clean.
 float lift(float requested,Rgb &color,float limit){
   double available=0;
   for(auto q:brush)available+=pool[q.i].depth*min(1.f,q.w*limit);
   if(available<.00001f)return 0;
   float f=min(1.,requested/available);double taken=0;
   Rgb amount;
   for(auto q:brush){
     auto &p=pool[q.i];
     float v=p.depth*min(1.f,q.w*limit)*f;
     amount=amount+p.c*v;taken+=v;p.depth-=v;wet(p);
   }
   if(taken>0)color=amount*(1/taken);
   return taken;
 }
 void squeeze(int k,float volume,int seed){
   float x=source[k]+14*(rnd(seed+14)-.5f);
   float y=16+25*rnd(k*37+8);
   stroke(x,y,15+9*rnd(seed),12+6*rnd(seed+5),.53f+1.4f*rnd(seed+1),seed,true);
   Rgb tint=rgb(paint[k]);lay(volume,tint,tint*.9f,seed);
   tubes[k].used+=volume;dispensed+=volume;
 }
 Palette(){
   for(int k=0;k<K;k++)squeeze(k, k==0?3780:1140+1640*rnd(47*k+9),k*53+14);
   // Pull the nozzle away at different angles. These setup tails come out
   // of the original piles and leave open edges for the first knife cut.
   for(int k=0;k<K;k++){
     float x=source[k], y=16+25*rnd(k*37+8), skew=rnd(k+21)-.5f;
     Rgb c=rgb(paint[k]);
     stroke(x,y,21,16,1.2f,k);
     float v=lift(90+175*rnd(k*11+2),c,1);
     stroke(x+skew*23,y+12,16+13*rnd(k*19+1),6+6*rnd(k+35),1.5f-skew*1.7f,k+31);
     lay(v,c,c*.93f,k+7);
   }
   // A tube already unrolled on the left at setup.
   loose[0]=0;tubes[0].slot=0;
 }
 void handle(int k){
   if(loads-lastMove<9)return;
   auto &t=tubes[k];
   if(t.slot<0){
     int slot=moves%2?0:1;
     if(loose[slot]>=0)tubes[loose[slot]].slot=-1;
     t.slot=slot;loose[slot]=k;
   }
   lastMove=loads;t.touches++;moves++;
 }
 void mix(int k,int id,Rgb base,Rgb second,float volume){
   folds++;
   float x=source[k],y=16+25*rnd(k*37+8);
   float jitter=rnd(id+99)-.5f;
   mx=clamp(x+97*jitter+(425-x)*.26f,155.f,643.f);
   my=84+57*rnd(id+31);
   float target=volume+255+280*rnd(id+12);
   Rgb sourceColor=rgb(paint[k]);
   stroke(x+8*jitter,y+6,25,19,1.44f+jitter,id);
   float got=lift(target,sourceColor,1.2f);
   if(got<target-.005f){
     float more=target-got;
     squeeze(k,more+1160,id+117);
     stroke(x,y,35,32,1.54f,id);
     Rgb fresh=sourceColor;
     float v=lift(more,fresh,2);
     sourceColor=(sourceColor*got+fresh*v)*(1/max(.0001f,got+v));got+=v;
   }
   // Carry a tail away from the source. Fold a ribbon into old paint,
   // then lay the loaded edge down at an angle across the new mixture.
   // Tint with a small second pickup. A cool shadow takes blue,
   // a warm light takes ochre, and a grassy green takes yellow.
   int tint=k==0?(base.r>base.b+20?1:3):k==6?4:k==3?(base.r>base.g+27?2:0):k==5?1:0;
   if(pigment(second)!=k)tint=pigment(second);
   float ax=source[tint],ay=16+25*rnd(tint*37+8);
   stroke(ax+4,ay+7,21,14,1.28f+jitter,id+41);
   Rgb tintColor=second;
   float tintVol=lift(55+85*rnd(id+5),tintColor,1.55f);
   stroke(ax+(mx>ax?11:-11),ay+19,22,6,mx>ax?.87f:2.27f,id+37);
   lay(tintVol*.26f,tintColor,second,id+37);
   stroke(mx-18,my-4,43,7,jitter,id+11);
   lay(tintVol*.74f,tintColor,base,id+19);
   float dx=mx-x,dy=my-y;
   stroke(x+dx*.51f,y+dy*.51f,hypotf(dx,dy)*.59f,7+6*rnd(id),atan2f(dy,dx),id);
   lay(got*.12f,sourceColor,base,id);
   float tilt=jitter*.97f;
   stroke(mx-10,my,44+19*rnd(id+1),18+4*rnd(id+15),tilt,id);
   lay(got*.88f,base*.84f+sourceColor*.16f,second,id);
   stroke(mx-14,my-2,54,18,tilt,id+31);
   Rgb picked=base;
   float lifted=lift(got*.66f+350,picked,1.38f);
   stroke(mx+9,my+8,43+20*rnd(id+45),15+7*rnd(id+4),-tilt*.7f-.17f,id+3);
   lay(lifted,picked*.76f+second*.24f,base,id+1);
   last=picked;
   tx=clamp(mx+109+55*jitter,292.f,536.f);
   ty=164+34*rnd(id+11);
   angle=clamp((ty-my-27)*.0068f+.18f*jitter,.04f,.32f);
   if(folds%3==0){tx=clamp(mx-88,303.f,538.f);angle=3.14159265f-angle;}
   mixes[k]={mx,my,got*.76f,0};
 }
 void dab(int id,U color,U color2,float volume,float pressure){
   if(volume<=0)return;
   Rgb c=rgb(color),d=rgb(color2);int k=pigment(c);
   loads++;
   auto &m=mixes[k];
   if(m.visits>=11||m.charge<volume*1.12f||m.x==0){
     handle(k);
     mix(k,id,c,d,volume);
   }
   mx=m.x;my=m.y;m.visits++;
   // The brush leaves parallel grooves. Only the measured fresh load leaves
   // the glass. A zero-load softening pass never touches it.
   float dx=22*(rnd(id+11)-.5f),dy=12*(rnd(id+41)-.5f),t=.43f*(rnd(id+47)-.5f);
   float left=volume;Rgb used=c;
   for(int j=-1;j<=1;j++){
     stroke(mx+dx,my+dy+5*j,26+14*pressure,2.25f+pressure,t,id+j);
     left-=lift(max(left,0.f)/(2-j),used,1.22f);
   }
   if(left>.0001f){
     stroke(mx,my,89,64,0,id);
     left-=lift(left,used,4);
   }
   if(left>.0001f){
     // A brush can take the remainder straight from a newly opened tube.
     tubes[k].used+=left;dispensed+=left;
   }
   removed+=volume;m.charge-=volume;
 }
 double onGlass()const{double v=0;for(auto& p:pool)v+=p.depth;return v;}
 Rgb sample(float u,float v,Rgb base)const{
   int x=clamp(int(u*A),2,A-3),y=clamp(int(v*B),2,B-3),i=y*A+x;
   auto &p=pool[i];
   float shade=sat(.11f*(pool[i+2*A-2].depth+pool[i+A-1].depth));
   base=base*(1-.41f*shade);
   if(!p.coverage)return base;
   float dx=(pool[i-1].depth-pool[i+1].depth)*.74f;
   float dy=(pool[i-A].depth-pool[i+A].depth)*.74f;
   Rgb n=normalize({dx,dy,1});
   float light=.69f+.37f*max(0.f,dot(n,{-.65f,.31f,.69f}));
   float shine=powf(sat(dot(n,{-.37f,.58f,.725f})),18);
   return base*(1-p.coverage)+(p.c*light+Rgb{120,110,89}*shine)*p.coverage;
 }
};
