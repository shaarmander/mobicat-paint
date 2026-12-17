// Feed the Blender materials from the same completed contacts as the fast film.
#define main film_entry
#include "exposures.cpp"
#undef main
int main(){
 ifstream steps("exposures.txt"),paint("oil.bin",ios::binary),mixes("palette.txt");
 int n,seen=-1,lens,target,duration,start,time=0;steps>>n;assert(steps);
 Palette palette;
 ofstream props("tools.csv");
 ofstream rig("rig.csv"),frames("tiles.rgb",ios::binary),table("mix.rgb",ios::binary);
 vector<OilTexel> art(N*N);
 vector<unsigned char> tile(400*400*3),tray(336*96*3);
 while(steps>>lens>>target>>duration>>start){
   while(seen<target){
     int box[4];paint.read((char*)box,16);assert(paint);
     int x=box[0],y=box[1],w=box[2],h=box[3];
     for(int j=0;j<h;j++)paint.read((char*)&art[(y+j)*N+x],w*sizeof(OilTexel));
     assert(paint);
     if(seen>=0){
       U c,d;float ml,p;mixes>>c>>d>>ml>>p;assert(mixes);
       palette.dab(seen,c,d,ml,p);
     }
     seen++;
   }
   if(lens!=2){
     for(int k=0;k<Palette::K;k++){
       auto q=Bench::pose(palette,k);
       props<<time+1<<","<<k<<","<<palette.paint[k]<<","<<q.length;
       for(auto v:{q.base,q.axis,q.cap,q.capAxis})props<<","<<v.r<<","<<v.g<<","<<v.b;
       props<<"\n";
     }
     rig<<time+1<<","<<lens<<","<<seen<<","<<palette.tx<<","<<palette.ty<<","<<palette.angle<<"\n";
     #pragma omp parallel for
     for(int y=0;y<400;y++)for(int x=0;x<400;x++){
       float sum[3]={};
       for(int j=0;j<5;j++)for(int i=0;i<5;i++){
         auto a=art[(y*5+j)*N+x*5+i];
         sum[0]+=a.r;sum[1]+=a.g;sum[2]+=a.b;
       }
       for(int c=0;c<3;c++)tile[(y*400+x)*3+c]=int(sum[c]*.04f+.5f);
     }
     frames.write((char*)tile.data(),tile.size());
     for(int y=0;y<96;y++)for(int x=0;x<336;x++){
       auto p=palette.pool[int((y+.5f)*2.5f)*840+int((x+.5f)*2.5f)];
       U a=(p.c*p.coverage+Rgb{150,124,99}*(1-p.coverage)).pack();
       for(int c=0;c<3;c++)tray[(y*336+x)*3+c]=(a>>(16-8*c))&255;
     }
     table.write((char*)tray.data(),tray.size());
   }
   time+=duration;
 }
 int total=1710;
 ifstream durationFile("duration.txt");
 if(durationFile)durationFile>>total;
 assert(time==total&&seen==n);
 ofstream finish("finish.oil",ios::binary);
 finish.write((char*)art.data(),N*N*sizeof(OilTexel));
}
