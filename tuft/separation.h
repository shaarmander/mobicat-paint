#pragma once
#include <cmath>
#include "kernel.h"
#include <vector>
#include <algorithm>
namespace tuft {
inline Vec cross(Vec a,Vec b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
inline float length(Vec v){return sqrtf(dot(v,v));}
struct Segment { Vec p,d;float r,dr; };
// Minimise |w+t*r-u*s| - R(t,u) on the parameter square. For each
// boundary, project onto the axis then shift toward the thicker end.
// An interior minimizer has a unit normal with both prescribed slopes.
inline Hit gap(const Segment &a,const Segment &b){
    Vec w=sub(a.p,b.p),r=a.d,s=b.d;
    float A=dot(r,r),C=dot(s,s),B=dot(r,s),D=dot(r,w),E=dot(s,w);
    float aa=1.f/A,cc=1.f/C;
    float kr=a.dr/sqrtf(fmaxf(1e-12f,A-a.dr*a.dr));
    float ks=b.dr/sqrtf(fmaxf(1e-12f,C-b.dr*b.dr));
    Hit out={0,0,1e30f,{}};
    auto test=[&](float t,float u){
        Vec n=add(w,sub(mul(r,t),mul(s,u)));
        float d=length(n),v=d-a.r-b.r-a.dr*t-b.dr*u;
        if(v<out.gap)out={t,u,v,n};
    };
    for(int i=0;i<=1;i++){
        float t=(B*i-D)*aa,u=(E+B*i)*cc;
        Vec n=add(w,sub(mul(r,t),mul(s,i)));
        Vec m=add(w,sub(mul(r,i),mul(s,u)));
        test(clip(t+kr*sqrtf(dot(n,n)*aa)),i);
        test(i,clip(u+ks*sqrtf(dot(m,m)*cc)));
    }
    Vec perp=cross(r,s);
    float det=dot(perp,perp);
    if(det>1.e-10f*A*C){
        Vec R=mul(cross(s,perp),1.f/det),S=mul(cross(perp,r),1.f/det);
        Vec target=sub(mul(R,a.dr),mul(S,b.dr));
        float h=1.f-dot(target,target);
        if(h>1e-8f){
            float z=fabsf(dot(perp,w))/sqrtf(det*h);
            Vec v=sub(mul(target,z),w);
            float t=dot(R,v),u=-dot(S,v);
            if(t>0&&t<1&&u>0&&u<1)test(t,u);
        }
    }
    out.normal=unit(out.normal);
    return out;
}

// Grid aligned with the moving brush. Every segment occupies one cell by
// its midpoint. Search extent includes both half lengths and both radii.
struct Neighbors {
    std::vector<Box> box;
    std::vector<int> offset,cursor,order,keys;
    Vec low,reach;
    float step,depth;
    int nx,ny,nz;
    Vec cells(Vec v)const{return {v.x*step,v.y*step,v.z*depth};}
    void build(const std::vector<Segment>& s,Vec axis,float skin){
        int n=int(s.size());
        box.resize(n);order.resize(n);keys.resize(n);
        Vec Z=unit(axis);
        Vec X=unit(cross(Z,fabsf(Z.x)<.7f?Vec{1,0,0}:Vec{0,1,0})),Y=cross(Z,X);
        auto local=[&](Vec q){return Vec{dot(q,X),dot(q,Y),dot(q,Z)};};
        auto small=[](Vec a,Vec b){return Vec{std::min(a.x,b.x),std::min(a.y,b.y),std::min(a.z,b.z)};};
        auto large=[](Vec a,Vec b){return Vec{std::max(a.x,b.x),std::max(a.y,b.y),std::max(a.z,b.z)};};
        low={1e9f,1e9f,1e9f};Vec high=mul(low,-1);reach={};
        for(int i=0;i<n;i++){
            Vec mid=local(add(s[i].p,mul(s[i].d,.5f))),d=local(mul(s[i].d,.5f));
            float r=s[i].r+std::max(0.f,s[i].dr)+.5f*skin+.0004f;
            Vec e={fabsf(d.x)+r,fabsf(d.y)+r,fabsf(d.z)+r};
            box[i]={mid,e};low=small(low,mid);high=large(high,mid);reach=large(reach,e);
        }
        step=1.f/std::max(.28f,2.5f*s[0].r);
        depth=1.f/std::max(.4f,length(s[0].d));
        Vec size=cells(sub(high,low));
        while((size.x+1)*(size.y+1)*(size.z+1)>std::max(16384,6*n)){
            step*=.8f;depth*=.8f;size=cells(sub(high,low));
        }
        nx=int(size.x)+1;ny=int(size.y)+1;nz=int(size.z)+1;
        int k=nx*ny*nz;
        offset.assign(k+1,0);
        for(int i=0;i<n;i++){
            Vec c=cells(sub(box[i].mid,low));
            keys[i]=(cell(c.z,nz)*ny+cell(c.y,ny))*nx+cell(c.x,nx);
            offset[keys[i]+1]++;
        }
        for(int i=1;i<=k;i++)offset[i]+=offset[i-1];
        cursor=offset;
        for(int i=0;i<n;i++)order[cursor[keys[i]]++]=i;
    }
    template<class F>void pairs(int i,F visit)const{
        auto a=box[i];
        Vec p=cells(sub(a.mid,low)),h=cells(add(reach,a.extent));
        int x0=cell(p.x-h.x,nx),x1=cell(p.x+h.x,nx);
        int y0=cell(p.y-h.y,ny),y1=cell(p.y+h.y,ny);
        int z0=cell(p.z-h.z,nz),z1=cell(p.z+h.z,nz);
        for(int z=z0;z<=z1;z++)for(int y=y0;y<=y1;y++){
            int k=(z*ny+y)*nx;
            for(int j=offset[k+x0];j<offset[k+x1+1];j++){
                int b=order[j];
                if(b/24<=i/24)continue;
                Vec v=sub(a.mid,box[b].mid),e=add(a.extent,box[b].extent);
                if(fabsf(v.x)<=e.x&&fabsf(v.y)<=e.y&&fabsf(v.z)<=e.z)visit(i,b);
            }
        }
    }
};
}
