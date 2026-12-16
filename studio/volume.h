// Lift high-activity patches into an Eulerian 8 x 8 x 6 finite-volume
// grid. Each z slab has its own pigment, fill and three directional
// fluxes. Sweep disjoint faces so CPU and CUDA share an update order.
constexpr int ZN=6;
struct Brick { Oil z[ZN]; float ux,uy,press,block; };
F int address(int tile,int j,Cmd c,int offset){
    int cols=(c.w+offset+7)/8;
    int x=tile%cols*8+j%8-offset,y=tile/cols*8+j/8-offset;
    return x<0||x>=c.w||y<0||y>=c.h?-1:(c.y+y)*c.side+c.x+x;
}
F float activity(int idx,Cell* a){
    if(idx<0)return 0;
    Cell& s=a[idx];
    float h=s.layer[2].h;
    return (s.pressure>.045f&&h>42.f&&(s.pressure>.55f||h>78.f))?h:0;
}
F void lift3(int idx,Brick& b,Cell* grid,float dz){
    b={};b.block=1;
    if(idx<0)return;
    Cell& a=grid[idx];
    b.ux=a.dx;b.uy=a.dy;b.press=a.pressure;
    b.block=fmaxf(a.skin,a.cure);
    float bottom=0;
    for(int k=L-1;k<L;k++){
        Oil s=a.layer[k];
        for(int j=0;j<ZN;j++){
            float z0=fmaxf(bottom,dz*j),z1=fminf(bottom+s.h,j==ZN-1?1.e9f:dz*(j+1));
            add(b.z[j],s.k,z1-z0);
        }
        bottom+=s.h;
    }
}
F void flow3(Brick* m,int i,float dz,Cmd c,int phase){
    int dim=phase/2;
    if(dim<2){
        int n=dim?i/8:i%8;
        if(n==7||(n&1)!=(phase&1))return;
        Brick& a=m[i];Brick& b=m[i+(dim?8:1)];
        float free=1-fmaxf(a.block,b.block);
        if(free<.001f)return;
        float u=dim?a.uy+b.uy:a.ux+b.ux;
        float grad=(a.press-b.press)*81;
        for(int j=0;j<ZN;j++){
            Oil& x=a.z[j];Oil& y=b.z[j];
            if(x.h+y.h<.0001f)continue;
            float stress=grad+u*(j+1)*12+(x.h-y.h)*.73f;
            float speed=fluid(fabsf(stress),c.yield,c.body,.6f);
            Oil& src=stress>0?x:y;Oil& dst=stress>0?y:x;
            float fraction=c.quality==4?sat(c.drag):1;
            float v=fminf(.14f*src.h,.033f*fabsf(stress)*speed*free)*fraction;
            move(src,dst,v);
        }
    }else{
        Brick& a=m[i];
        for(int j=phase&1;j+1<ZN;j+=2){
            Oil& lo=a.z[j];Oil& hi=a.z[j+1];
            // Lift a squeezed lower voxel. Let unsupported liquid drain.
            float f=lo.h-dz;
            if(f>0)move(lo,hi,f*.82f);
            else move(hi,lo,-f*.68f);
            mix(lo,hi,.036f*(1-a.block)*a.press*fminf(lo.h,hi.h));
        }
    }
}
F void lower3(int idx,Brick& a,Cell* grid){
    if(idx<0)return;
    Cell& s=grid[idx];
    // Leave buried layers intact. Voxelizing a thin new glaze with
    // the entire underpainting creates spurious bulk pigment mixing.
    s.layer[2].h=0;
    for(int j=0;j<ZN;j++)move(a.z[j],s.layer[2],a.z[j].h);
}
#ifdef __CUDACC__
extern "C" __global__ void volume_pass(Cmd c,Cell* a,int offset){
    int j=threadIdx.x,id=address(blockIdx.x,j,c,offset);
    __shared__ float peak[64];
    __shared__ Brick m[64];
    peak[j]=activity(id,a);__syncthreads();
    for(int n=32;n;n/=2){
        if(j<n)peak[j]=fmaxf(peak[j],peak[j+n]);
        __syncthreads();
    }
    if(!peak[0])return;
    float dz=peak[0]/5;
    lift3(id,m[j],a,dz);__syncthreads();
    for(int k=0;k<12;k++){flow3(m,j,dz,c,k%6);__syncthreads();}
    lower3(id,m[j],a);
}
#else
inline int volume_pass(int tile,Cmd c,Cell* a,int offset){
    int id[64];float peak=0;
    for(int j=0;j<64;j++){
        id[j]=address(tile,j,c,offset);
        peak=fmaxf(peak,activity(id[j],a));
    }
    if(!peak)return 0;
    Brick m[64];float dz=peak/5;
    for(int j=0;j<64;j++)lift3(id[j],m[j],a,dz);
    for(int k=0;k<12;k++)for(int j=0;j<64;j++)flow3(m,j,dz,c,k%6);
    for(int j=0;j<64;j++)lower3(id[j],m[j],a);
    return 1;
}
#endif
