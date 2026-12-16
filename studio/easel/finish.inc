// Camera rays in the original portrait view. Reproject the high-resolution
// painted plane separately so that magnification never enlarges a video frame.
struct Finish {
 struct Mip {
  int w,h;
  vector<U> pixels;
  Mip(int a,int b):w(a),h(b),pixels(a*b){}
  Rgb sample(float u,float v) const {
   float x=clamp(u*w-.5f,0.f,w-1.001f),y=clamp(v*h-.5f,0.f,h-1.001f);
   const U *q=&pixels[int(y)*w+int(x)];
   float fx=x-int(x),fy=y-int(y);
   return (rgb(q[0])*(1-fx)+rgb(q[1])*fx)*(1-fy)
         +(rgb(q[w])*(1-fx)+rgb(q[w+1])*fx)*fy;
  }
 };
 vector<Mip> levels;
 Mip wide{W,H};
 Matrix uv;
 Finish(const View &camera,const vector<OilTexel> &art,const vector<U>& shot,int frame){
  wide.pixels=shot;
  ifstream model("hero.matrix");uv.read(model);
  ifstream image("native.ppm",ios::binary);
  string magic;int w,h,maxval;
  image>>magic>>w>>h>>maxval;image.get();
  if(!image || magic!="P6"||w!=N*3||h!=w||maxval!=255)throw runtime_error("Expected the 6000 px native painting");
  vector<unsigned char> source(w*h*3);
  image.read((char*)source.data(),source.size());assert(image);
  auto native=[&](int i){auto q=source.data()+3*i;return Rgb(q[0],q[1],q[2]);};
  float t=frame/24.f;
  float pulse=.95f+.11f*sinf(1.43f*t)+.046f*sinf(4.2f*t);
  float power=.994f+.033f*sinf(.81f*t)+.022f*cosf(2.13f*t);
  Rgb lamp{-84.f+7.f*sinf(.56f*t),-92.f+6.f*cosf(.63f*t),114};
  Mip lit(N,N),low(N,N);
  // Keep the studio's material shading. Add the fine native relief and
  // bristle detail above its spatial bandwidth, without lighting it twice.
  #pragma omp parallel for
  for(int j=0;j<N;j++)for(int i=0;i<N;i++){
   Rgb avg;
   for(int a=0;a<3;a++)for(int b=0;b<3;b++)avg=avg+native((3*j+a)*w+3*i+b);
   low.pixels[j*N+i]=(avg*(1.f/9)).pack();
   int x=min(i,N-2),y=min(j,N-2);
   lit.pixels[j*N+i]=paintAt(art.data()+y*N+x,i-x,j-y,((i+.5f)/N-.5f)*102,
           ((j+.5f)/N-.5f)*102.45f,camera.eye,lamp,pulse,power).pack();
  }
  levels.reserve(4);
  levels.emplace_back(w,w);
  #pragma omp parallel for
  for(int y=0;y<w;y++)for(int x=0;x<w;x++){
   float u=(x+.5f)/w,v=(y+.5f)/w;
   Rgb fine=native(y*w+x)-low.sample(u,v);
   levels[0].pixels[y*w+x]=(lit.sample(u,v)+fine*.94f).pack();
  }
  for(int k=1;k<=3;k++){
   int n=w>>k;
   levels.emplace_back(n,n);
   auto &src=levels[k-1].pixels;
   #pragma omp parallel for
   for(int j=0;j<n;j++)for(int i=0;i<n;i++){
    const U *q=src.data()+4*j*n+2*i;
    levels[k].pixels[j*n+i]=((rgb(q[0])+rgb(q[1])+rgb(q[2*n])+rgb(q[2*n+1]))*.25f).pack();
   }
  }
 }
 void render(vector<U>& out,float cx,float cy,float zoom){
  float lod=clamp(log2f(6000.f/(765.f*zoom))-.32f,0.f,2.9999f);
  int k=int(lod);
  float a=lod-k,fade=sat((zoom-1)*2);
  fade=fade*fade*(3-2*fade);
  #pragma omp parallel for
  for(int j=0;j<H;j++)for(int i=0;i<W;i++){
   float x=cx+(i+.5f-W*.5f)/zoom,y=cy+(j+.5f-H*.5f)/zoom;
   auto [u,v]=uv(x,y);
   float edge=min(min(u,v),min(1-u,1-v));
   float alpha=fade*sat(edge*765.f*zoom-.4f);
   Rgb color;
   if(alpha<1)color=wide.sample(x/W,y/H)*(1-alpha);
   if(alpha>0){
    Rgb c=levels[k].sample(u,v)*(1-a)+levels[k+1].sample(u,v)*a;
    color=color+c*(alpha*(1.f-.084f*expf(-edge*165)));
   }
   out[j*W+i]=color.pack();
  }
 }
};
