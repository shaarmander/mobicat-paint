// Deferred material buffers. One sample covers a 3 x 3 cell footprint in this study.
struct OilTexel {
 unsigned char r,g,b,wet; int8_t dx,dy; unsigned char variance,ao;
};
static_assert(sizeof(OilTexel)==8);
ofstream oils("oil.bin",ios::binary);
void record_oil(int x0,int y0,int w,int h){
 int header[]={x0,y0,w,h};
 oils.write((char*)header,16);
 vector<OilTexel> cells(w*h);
 #pragma omp parallel for if(w*h>15000)
 for(int y=0;y<h;y++)for(int x=0;x<w;x++){
    int k=(y+y0)*N*R+(x+x0)*R;
    float ax=0,ay=0,power=0,oc=0,wet=0;RGB c{};
    for(int j=0;j<R;j++)for(int i=0;i<R;i++){
        int id=k+j*N+i;
        auto &q=canvas[id];
        float l=canvas[id-(id%N!=0)].top(),r=canvas[id+(id%N!=N-1)].top();
        float a=canvas[id-(id>=N)*N].top(),b=canvas[id+(id<N*(N-1))*N].top();
        float dx=(l-r)*.012f,dy=(a-b)*.012f;
        ax+=dx;ay+=dy;power+=dx*dx+dy*dy;
        oc+=sat(((l+r+a+b)*.25f-q.top())/22);
        wet+=sat(q.h/42);c=c+rgb(q);
    }
    float f=1.f/(R*R);ax*=f;ay*=f;c=c*f;
    auto slope=[](float a){return int8_t(clamp(roundf(a*88),-127.f,127.f));};
    cells[y*w+x]={bytecase(255*sqrtf(c.r)),bytecase(255*sqrtf(c.g)),bytecase(255*sqrtf(c.b)),
      bytecase(255*wet*f),slope(ax),slope(ay),bytecase(550*sqrtf(max(0.f,power*f-ax*ax-ay*ay))),bytecase(255*oc*f)};
 }
 oils.write((char*)cells.data(),cells.size()*sizeof(OilTexel));assert(oils);
}
