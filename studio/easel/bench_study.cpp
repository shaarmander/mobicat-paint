// Isolated inspection camera. Only the framing changes. Read the exact charge
// log and replay the same tool states used in the easel shots.
#include "surface.h"
int main(){
 constexpr int width=1600,height=900;
 ifstream matrix("bench.matrix"),image("bench.rgb",ios::binary),mixes("palette.txt");
 Matrix glass;glass.read(matrix);Rgb eye;matrix>>eye.r>>eye.g>>eye.b;assert(matrix);
 vector<uint8_t> raw(width*height*3);
 image.read((char*)raw.data(),raw.size());assert(image);
 vector<U> base(width*height),pixels;
 struct Point {int i;float u,v;};
 vector<Point> tray;
 for(int y=0;y<height;y++)for(int x=0;x<width;x++){
   int i=y*width+x;
   base[i]=Rgb(raw[3*i],raw[3*i+1],raw[3*i+2]).pack();
   auto [u,v]=glass(x+.5f,y+.5f);
   if(u>=0&&u<1&&v>=0&&v<1)tray.push_back({i,u,v});
 }
 Palette p;
 auto shoot=[&](int frames){
    pixels=base;
    for(auto q:tray)pixels[q.i]=p.sample(q.u,q.v,rgb(base[q.i])).pack();
    Bench(glass,eye,width,height,0,height).draw(p,[&](int i,Rgb c,float k){
      pixels[i]=(rgb(pixels[i])*k+c).pack();
    });
    for(int i=0;i<int(pixels.size());i++){
      raw[i*3]=pixels[i]>>16;raw[i*3+1]=pixels[i]>>8;raw[i*3+2]=pixels[i];
    }
    while(frames-->0)cout.write((char*)raw.data(),raw.size());
 };
 shoot(19);
 unsigned c,d;float vol,pressure;int id=0;
 while(mixes>>c>>d>>vol>>pressure){
   int folds=p.folds;
   p.dab(id++,c,d,vol,pressure);
   if(p.folds!=folds)shoot(10);
 }
 assert(mixes.eof()&&id>0);
 shoot(32);
 cerr<<id<<" strokes, "<<p.loads<<" charges, "<<p.moves<<" tube changes, "<<p.folds
     <<" folds, "<<p.removed<<" uL charged, "<<p.dispensed<<" uL dispensed, "
     <<p.onGlass()<<" uL remaining, residual "<<p.dispensed-p.removed-p.onGlass()<<" uL\n";
}
