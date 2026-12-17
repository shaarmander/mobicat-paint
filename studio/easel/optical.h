// A nodal pan and tilt. Keep the easel registered to the shelves and tray.
// Hold each paint state, exposing the camera independently at 24 fps.
struct Operator{
 vector<U> sensor=vector<U>(S);
 void expose(const vector<U>& pic,vector<unsigned char>&dst,int fr,int lens){
  const float t=fr/24.f;
  float settle=sat((1430.f-fr)/35.f);settle=settle*settle*(3-2*settle);
  float a=t+.83f*lens;
  const float f=2270.f;
  const float xShift=settle*(3.35f*sinf(a*.83f)+1.37f*cosf(1.61f*a)+.32f*sinf(3.47f*a));
  const float yShift=settle*(3.8f*cosf(a*.64f)+1.72f*sinf(a*1.71f)+.36f*cosf(a*3.91f));
  const float roll=settle*(.00106f*sinf(a*.90f)+.00024f*cosf(a*1.35f+.22f));
  float scale=.979f+.003f*cosf(a*.87f+.65f)+.0014f*sinf(1.51f*a);
  const float power=1.f+settle*(.012f*sinf(.74f*t+.34f)+.006f*cosf(t*1.96f)+.004f*sinf(.365f*t-.32f));
  const float sun=.017f*sinf(.75f*t+.1f)*settle;
  const float warm=.009f*cosf(.63f*t+.6f)*settle;
  float flag=0;
  // Two brief, defocused interruptions of the window fill in the time lapse.
  for(float center:{5.65f,24.1f,32.9f}){
   float q=sat(1-abs(t-center)/1.24f);
   flag+=q*q*(3-2*q);
  }
  float edge=.77f+.22f*sinf(3.13f*t);
  #pragma omp parallel for
  for(int j=0;j<H;j++){
    float y=scale*(j+.5f-H*.5f);
    for(int i=0;i<W;i++){
      float x=scale*(i+.5f-W*.5f);
      float iz=1/(1-(x*xShift+y*yShift)/(f*f));
      float u=(x-roll*y+xShift)*iz+(W-1)*.5f;
      float v=(y+roll*x+yShift)*iz+(H-1)*.5f;
      int ix=int(u),iy=int(v);
      u-=ix;v-=iy;
      auto p=pic.data()+iy*W+ix;
      Rgb px=(rgb(p[0])*(1-u)+rgb(p[1])*u)*(1-v)+(rgb(p[W])*(1-u)+rgb(p[W+1])*u)*v;
      float side=sat((i*.001f+j*.00020f-edge)*2.7f);
      float light=power+sun*(.56f-i*.00089f+y*.00014f)-flag*.059f*side*side*(3-2*side);
      // Retain the practical lamps and neon. Window light mostly affects midtones.
      float amount=sat((274-px.y())*.012f);
      float gain=1+(light-1)*amount;
      sensor[j*W+i]=Rgb(px.r*(gain+amount*warm),px.g*gain,px.b*(gain-amount*warm)).pack();
    }
  }
  yuv(sensor.data(),dst.data());
 }
};
