// Run without arguments for a compact regression, or pass a palette.txt to audit a session.
#include "surface.h"
void verify(const Palette &p){
 double sum=0;
 for(auto &d:p.pool){
   assert(d.depth>=0&&d.coverage>=0&&d.coverage<=1);
   assert(isfinite(d.depth)&&isfinite(d.c.r+d.c.g+d.c.b));
 }
 for(int k=0;k<p.K;k++){
   auto t=p.tubes[k];sum+=t.used;
   if(t.slot>=0)assert(p.loose[t.slot]==k);
 }
 for(int i:{0,1})if(p.loose[i]>=0)assert(p.tubes[p.loose[i]].slot==i);
 assert(abs(p.dispensed-sum)<.1);
 assert(abs(p.dispensed-p.removed-p.onGlass())<.05);
}
int main(int argc,char**argv){
 Palette p;
 verify(p);
 double initial=p.onGlass();
 auto a=Bench::pose(p,0);
 p.dab(0,0x000001,0x000001,0,.5);
 assert(p.onGlass()==initial&&p.moves==0&&p.folds==0);
 if(argc==2){
   ifstream log(argv[1]);int id=0;U c,d;float v,f;
   while(log>>c>>d>>v>>f)p.dab(id++,c,d,v,f);
   assert(id>0&&log.eof());verify(p);
   cout<<id<<" strokes, "<<p.loads<<" charges, "<<p.moves<<" tube moves, "
       <<p.folds<<" folds, "<<p.removed<<" uL removed, "
       <<p.dispensed-p.onGlass()-p.removed<<" uL residual\n";
   return 0;
 }
 p.dab(1,0x211a19,0x303335,64,.9);
 assert(p.removed==64&&p.folds==1&&p.moves==1);
 assert(p.loose[1]==6&&Bench::pose(p,6).out);
 assert(p.tx!=516&&p.ty!=190);
 assert(Bench::pose(p,0).base.r==a.base.r);
 auto before=p.onGlass();
 p.dab(2,0x211a19,0x303335,7,.8);
 assert(abs(before-p.onGlass()-7)<.001&&p.folds==1);
 int outside=0;
 for(int i=60*p.A;i<p.A*p.B;i++)if(p.pool[i].depth>.03)outside++;
 assert(outside>300);
 for(int i=3;i<180;i++){
    U c=p.paint[(i/13)%p.K];
    p.dab(i,c,0xe6e1af,i%7?72:0,.61);
 }
 verify(p);
 assert(p.folds>5&&p.moves>5&&p.moves<p.loads/3);
 assert(Bench::pose(p,0).length<a.length);
}
