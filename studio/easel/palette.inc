// Pigment left on a 84 x 24 cm mixing glass, rasterized in tray coordinates.
struct Palette{
 static constexpr int A=840,B=240;
 struct Dab{Rgb c;float depth=0,coverage=0;};
 vector<Dab> pool=vector<Dab>(A*B);
 float tx=0,ty=0,angle=0;
 Rgb last;
 static float random01(int j){U n=U(j)*2654435761u;n=(n^(n>>16))*2246822519u;return (n^(n>>13))*.00000000023283064f;}
 void dab(int id,U color,U color2,float volume,float pressure){
   if(volume<=0)return;
   Rgb c=rgb(color),d=rgb(color2);
   float bright=c.y()/255,heat=(c.r-c.b)/255;
   float center=bright>.71f?119.f:heat>.37f?262.f:heat>.12f?398.f:c.b>c.r?539.f:671.f;
   float rad=10+min(23.f,sqrtf(volume)*4.8f)+pressure*6;
   float x=center+63*(random01(id*27+41)-.5f),y=94+26*sinf(.023f*center)+64*(random01(id*11+3)-.5f)+bright*7;
   float length=rad*(1.07f+1.03f*random01(id+31)),slope=random01(id+111)-.5f;
   for(int j=max(1,int(y-2*rad));j<min(B-1,int(y+2*rad));j++)
    for(int i=max(1,int(x-length*1.4f));i<min(A-1,int(x+length*1.4f));i++){
     float u=(i-x)/length,v=(j-y)/rad-slope*u+.16f*u*u+.09f*sinf(4*u+id);
     float r=u*u+v*v+.065f*sinf(15*v+id)+.053f*sinf(9*u+id)+.021f*random01(i+j*A);
     if(r>=1)continue;
     auto &p=pool[j*A+i];
     float alpha=sat((1-r)*6),streak=.5f+.46f*sinf(8*v+2*u+id);
     Rgb mixture=c*(1-streak)+d*streak;
     float pickup=.14f+.3f*sat(v+.1f)+.19f*sinf(23*v+u*4);
     float a=alpha*(1-p.coverage*pickup);
     p.c=p.c*(1-a)+mixture*a;
     p.depth=min(12.f,p.depth*(1-.35f*alpha)+alpha*(1.7f+3.8f*r+.64f*sinf(22*v+u*3)+1.66f*sat(v*3)));
     p.coverage=max(alpha,p.coverage);
   }
   tx=166+454*random01(id/13+44);ty=166+21*random01(id/13+36);
   angle=(random01(88+id/13)-.5f)*.37f;
   last=c;
 }
 Rgb sample(float u,float v,Rgb base)const{
   int x=clamp(int(u*A),1,A-2),y=clamp(int(v*B),1,B-2),i=y*A+x;
   auto p=pool[i];
   if(p.coverage>0){
    float a=pool[i-1].depth-pool[i+1].depth,b=pool[i-A].depth-pool[i+A].depth;
    float gain=clamp(.97f-.084f*a-.12f*b,.44f,1.26f);
    float glint=68*sat(1-.23f*(square(a+1.3f)+square(b+1.45f)))+4;
    base=base*(1-p.coverage)+(p.c*gain+Rgb{glint,glint*.93f,glint*.85f})*p.coverage;
   }else if(i>A*5&&pool[i-4*A-2].depth>1)base=base*.68f;
   if(tx==0)return base;
   float d=x-tx,t=y-ty-angle*d;
   if(d<-139||d>184)return base;
   float w=d<-9?min(19.f,min((d+139)*.46f,2.7f-d*.29f)):d<33?3.7f:min(13.f,min(8+(d-33)*.05f,(184-d)*1.22f));
   base=base*(1-.42f*sat((w+7-abs(t-9))*.12f));
   if(abs(t)<w){
      float f=t/w;
      if(d<-9){
       float s=.72f-.4f*f+.2f*sinf(.05f*d+f*2);
       Rgb steel=Rgb{209,191,175}*s;
       if(d<-97+6*sinf(t*.4f))steel=last*.76f+steel*.25f;
       return steel;
      }
      if(d<45)return Rgb{196,135,64}*(.85f-.42f*f);
      return Rgb{92,46,34}*(.87f-.58f*f)+Rgb{64,48,40}*sat(1-abs(f+.48f)*6);
   }
   return base;
 }
};
