#pragma once
// One vertex per raster sample. Height in board units, independent of tool.
// Compress very deep deposits smoothly. The film inventory itself is unchanged.
inline float reliefHeight(float tooth,float top){
    return .03f*tooth+.052f*top/(1+.08f*top);
}
constexpr float surfaceCeiling=.7f; // |tooth| <= 1.5
// Each square is split along x+y=1. Constant extrapolation at the boundary.
template<class Height>
inline float triangleHeight(float x,float y,int n,const Height &height){
    x=std::clamp(x,0.f,float(n-1));y=std::clamp(y,0.f,float(n-1));
    int i=std::min(int(x),n-2),j=std::min(int(y),n-2),k=j*n+i;
    float u=x-i,v=y-j;
    if(u+v<=1)return (1-u-v)*height(k)+u*height(k+1)+v*height(k+n);
    return (u+v-1)*height(k+n+1)+(1-v)*height(k+1)+(1-u)*height(k+n);
}
// A tapered segment's lower envelope and the support are both affine between
// crossings. Test their difference at every breakpoint, even on long hairs.
template<class F>
inline void crossings(float a,float b,const F &visit){
    if(int(a)==int(b) && a>=0 && b>=0)return;
    if(a==b)return;
    float inv=1/(b-a);
    for(int i=int(std::floor(std::min(a,b)))+1;i<std::max(a,b);++i)
        visit((i-a)*inv);
}
template<class F>
inline void breakpoints(V a,V b,const F &visit){
    crossings(a.x,b.x,visit);crossings(a.y,b.y,visit);
    crossings(a.x+a.y,b.x+b.y,visit);
    visit(1.f);
}
