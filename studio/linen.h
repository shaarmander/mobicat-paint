// Plain weave in quarter-mm world coordinates. Cumulative yarn widths change
// spacing without resetting the phase at stroke, tile or patch boundaries.
namespace linen {
struct Yarn {float center,radius,tension,loft;};
struct Axis {
    vector<Yarn> yarn;
    vector<int> near;
    int seed;
    Axis(int n,float pitch,int seed):near(n),seed(seed){
        float x=-5;
        for(int j=0;x<n*pitch+6;j++){
            float tension=.67f+.63f*noise(j,seed);
            float width=2.24f*(.79f+.42f*noise(j,seed+1));
            yarn.push_back({x,width*.54f,tension,3.8f+2.3f*noise(j,seed+2)});
            x+=width*(.92f+.16f*noise(j,seed+3));
        }
        int k=1;
        for(int i=0;i<n;i++){
            float p=(i+.5f)*pitch;
            while(k+1<int(yarn.size()) && yarn[k].center<p)k++;
            near[i]=k;
        }
    }
    float height(int i,float x,float along,int crossing,int invert)const{
        float h=0;
        for(int k=near[i]-1;k<=near[i];k++){
            auto &r=yarn[k];
            float s=along*.084f;int j=int(s);s-=j;s=s*s*(3-2*s);
            float drift=lerp(noise(j,seed+k*13),noise(j+1,seed+k*13),s)-.5f;
            float offset=x-r.center-.47f*drift/r.tension;
            float u=offset/(r.radius*(1+.13f*drift));
            float arch=sqrtf(fmaxf(0,1-u*u));
            bool over=(k+crossing+invert)&1;
            h=fmaxf(h,arch*r.loft*(over?1.f:.56f)*(1+.11f*drift)/sqrtf(r.tension));
        }
        return h;
    }
};
inline void build(vector<Cell>& grid,int n,float pitch,float* out,int ox=0,int oy=0,int span=0){
    if(!span)span=n;
    Axis warp(span,pitch,379),weft(span,pitch,821);
    // A coarse cell integrates multiple threads. Filter unresolved relief.
    float filter=1.f/(1.f+sq(pitch/1.13f));
    #pragma omp parallel for if(n>=512) num_threads(4)
    for(int y=0;y<n;y++)for(int x=0;x<n;x++){
        int gx=x+ox,gy=y+oy;
        float u=(gx+.5f)*pitch,v=(gy+.5f)*pitch;
        auto crossing=[](const Axis& a,int i,float p){
            int k=a.near[i];
            return k-int(p<.5f*(a.yarn[k-1].center+a.yarn[k].center));
        };
        float a=warp.height(gx,u,v,crossing(weft,gy,v),0);
        float b=weft.height(gy,v,u,crossing(warp,gx,u),1);
        int idx=y*n+x;
        float z=5.f+filter*(fmaxf(a,b)-3.55f+.53f*(noise(gy*span+gx,337)-.5f));
        grid[idx].structure=1;
        grid[idx].tooth=out[idx]=z;
    }
}
}
