#include <algorithm>
#include <cmath>
#include <cstdio>
#include <stdexcept>
#include <string>
#include <vector>
#include <dlfcn.h>
#include <cstdlib>
using namespace std;
#include "../tuft/kernel.h"
#include "../tuft/device.h"
#include "engine.h"
using namespace studio;
#include "linen.h"
#include "level.h"
static_assert(sizeof(Cmd)==112*4 && sizeof(Pixel)==17*4 && sizeof(Cell)==44*4);
struct Engine {
    tuft::Device gpu;
    vector<Cell> cells;
    vector<Guide> guides;
    vector<Root> roots;
    vector<Tip> tips,temp;
    vector<Line> lines;
    void* volume=nullptr;
    vector<Knot> knots;
    vector<Bin> bins_;
    vector<Pixel> result;
    int side;
    void* entry=nullptr;
    Engine(int n):cells(n*n),side(n){
        gpu.select();
        if(gpu.enabled()){
            gpu.call("cuModuleGetFunction",&entry,gpu.module,"studio_pass");
            gpu.call("cuModuleGetFunction",&volume,gpu.module,"volume_pass");
            gpu.buffer(0,cells);
        }
    }
    void run(Cmd c,const Knot* path,Pixel* out,Guide* q,const Root* r){
        if(c.side!=side||c.x<0||c.y<0||c.w<=0||c.h<=0||c.w>side-c.x||c.h>side-c.y||
                c.count<2||c.count>4096||c.tool<0||c.tool>CLOTH)throw runtime_error("invalid stroke");
        if(c.hairs<0||c.hairs>4096||(c.hairs&&!r))throw runtime_error("invalid ferrule");
        int dn=c.hairs*c.count,ln=D*c.count;
        if(dn){
            tips.resize(dn);lines.resize(ln);
            if(!gpu.enabled())temp.resize(dn);
        }
        int n=c.w*c.h,b=((c.w+15)/16)*((c.h+15)/16);
        guides.resize(G*c.count);knots.assign(path,path+c.count);bins_.resize(b);
        if(gpu.enabled()){
            gpu.call("cuCtxSetCurrent",gpu.context);
            result.resize(n);
            gpu.buffer(1,knots);gpu.buffer(2,guides,false);
            gpu.buffer(3,bins_,false);gpu.buffer(4,result,false);
            if(dn){
                roots.assign(r,r+c.hairs);
                gpu.buffer(5,roots);gpu.buffer(6,tips,false);
                gpu.buffer(7,tips,false);gpu.buffer(8,lines,false);
            }
            auto launch=[&](int stage,int count){
                auto &m=gpu.mem;
                void* args[]={&stage,&c,&m[0],&m[1],&m[2],&m[3],&m[4],&count,&m[5],&m[6],&m[7],&m[8]};
                gpu.call("cuLaunchKernel",entry,unsigned((count+127)/128),1u,1u,128u,1u,1u,0u,
                         static_cast<void*>(nullptr),args,static_cast<void**>(nullptr));
            };
            launch(0,G);launch(1,c.count);launch(2,b);
            if(dn){
                launch(9,c.hairs);launch(10,dn);launch(11,dn);
                launch(12,ln);launch(13,c.count*G);
            }
            for(int k=3;k<8;k++)launch(k,n);
            if(c.quality)for(int off:{0,4}){
                unsigned count=((c.w+off+7)/8)*((c.h+off+7)/8);
                void* args[]={&c,&gpu.mem[0],&off};
                gpu.call("cuLaunchKernel",volume,count,1u,1u,64u,1u,1u,0u,
                         static_cast<void*>(nullptr),args,static_cast<void**>(nullptr));
            }
            launch(8,n);
            gpu.call("cuMemcpyDtoH_v2",static_cast<void*>(out),gpu.mem[4],n*sizeof(Pixel));
            gpu.call("cuMemcpyDtoH_v2",static_cast<void*>(q),gpu.mem[2],guides.size()*sizeof(Guide));
        }else{
            auto a=cells.data();auto z=bins_.data();
            #pragma omp parallel if(n>50000||dn>15000) num_threads(4)
            {
                #pragma omp for
                for(int i=0;i<G;i++)predict(i,c,path,q);
                #pragma omp for
                for(int i=0;i<c.count;i++)constrain(i,q,c);
                #pragma omp for
                for(int i=0;i<b;i++)bins(i,path,z,c);
                if(dn){
                    #pragma omp for
                    for(int i=0;i<c.hairs;i++)flex(i,c,path,r,a,tips.data());
                    #pragma omp for
                    for(int i=0;i<dn;i++)contact(i,c,r,tips.data(),temp.data());
                    #pragma omp for
                    for(int i=0;i<dn;i++)contact(i,c,r,temp.data(),tips.data());
                    #pragma omp for
                    for(int i=0;i<ln;i++)line(i,c,r,tips.data(),lines.data());
                    #pragma omp for
                    for(int i=0;i<c.count*G;i++)history(i,q,lines.data());
                }
                #pragma omp for
                for(int i=0;i<n;i++)put(i,path,q,z,a,out,c,lines.data());
                for(int j=0;j<4;j++){
                    #pragma omp for
                    for(int i=0;i<n;i++)flux(i,a,c,j);
                }
                if(c.quality)for(int off:{0,4}){
                    int count=((c.w+off+7)/8)*((c.h+off+7)/8);
                    #pragma omp for
                    for(int i=0;i<count;i++)volume_pass(i,c,a,off);
                }
                #pragma omp for
                for(int i=0;i<n;i++)optics(i,a,out,c);
            }
        }
    }
};
static thread_local string last;
#include "moving.h"
extern "C" {
const char* fail(){return last.c_str();}
Engine* create(int n){
    if(n<32||n>4096){last="side out of range";return nullptr;}
    try{return new Engine(n);}catch(const exception& e){last=e.what();return nullptr;}
}
int stroke(Engine* e,const Cmd* c,const Knot* path,Pixel* out,Guide* q,const Root* r){
    try{e->run(*c,path,out,q,r);return 0;}catch(const exception& ex){last=ex.what();return -1;}
}
int snapshot(Engine* e,int x,int y,int w,int h,Cell* data,int restore){
    if(x<0||y<0||w<1||h<1||w>e->side-x||h>e->side-y)return -1;
    try{
        auto& gpu=e->gpu;
        if(gpu.enabled())gpu.call("cuCtxSetCurrent",gpu.context);
        for(int k=0;k<h;k++){
            int i=(y+k)*e->side+x;
            if(gpu.enabled()){
                auto p=gpu.mem[0]+i*sizeof(Cell);
                if(restore)gpu.call("cuMemcpyHtoD_v2",p,(const void*)(data+k*w),w*sizeof(Cell));
                else gpu.call("cuMemcpyDtoH_v2",(void*)(data+k*w),p,w*sizeof(Cell));
            }else if(restore)copy_n(data+k*w,w,e->cells.data()+i);
            else copy_n(e->cells.data()+i,w,data+k*w);
        }
        return 0;
    }catch(const exception& ex){last=ex.what();return -1;}
}
int weave(Engine* e,float pitch,float* out){
    try{
        linen::build(e->cells,e->side,pitch,out);
        if(e->gpu.enabled())e->gpu.buffer(0,e->cells);
        return 0;
    }catch(const exception& ex){last=ex.what();return -1;}
}
// Host pass shares the identical face solver with GPU-backed boards via a
// bounded snapshot. The device allocation remains the source of truth.
int settle(Engine* e,int x,int y,int w,int h,float pitch,float now,float dt,
           float opacity,float* out){
    if(x<0||y<0||w<1||h<1||x>e->side-w||y>e->side-h)return -1;
    try{
        vector<Cell> tmp;
        Cmd c={};c.w=w;c.h=h;c.opacity=opacity;
        Cell* grid=e->cells.data()+y*e->side+x;
        c.side=e->side;
        if(e->gpu.enabled()){
            tmp.resize(w*h);grid=tmp.data();c.side=w;
            if(snapshot(e,x,y,w,h,grid,0))return -1;
        }
        float dx=250.f*pitch,inv=1.f/(dx*dx*dx);
        #pragma omp parallel if(w*h>30000) num_threads(4)
        {
            for(int j=0;j<8;j++){
                int dir=j<4?j:7-j;
                int vert=dir/2;
                #pragma omp for
                for(int r=0;r<h-vert;r++){
                    if(vert&&(r&1)!=(dir&1))continue;
                    Cell* row=grid+r*c.side;
                    for(int col=vert?0:(dir&1);col<w-1+vert;col+=vert?1:2){
                        relax_face(row[col],row[col+(vert?c.side:1)],now,.5f*dt,inv);
                    }
                }
            }
            #pragma omp for
            for(int r=0;r<h;r++){
                Cmd line=c;line.y=r;
                for(int col=0;col<w;col++){
                    Pixel p={};line.x=col;
                    optics(0,grid,&p,line);
                    float* dest=out+4*(r*w+col);
                    dest[0]=p.r;dest[1]=p.g;dest[2]=p.b;dest[3]=p.h;
                }
            }
        }
        return e->gpu.enabled()?snapshot(e,x,y,w,h,grid,1):0;
    }catch(const exception& ex){last=ex.what();return -1;}
}
void release(Engine* e){delete e;}
}
// Map a solved, settled reference charge onto a canvas snapshot. Only
// transport it once. This small host bridge also works for GPU snapshots.
extern "C" int charge(Cell* cells,int w,int h,float clock,float opacity,float drytime,
                     float scatter,const float* k,Pixel* out){
    Cmd c={};c.w=w;c.side=w;c.h=h;c.clock=clock;c.opacity=opacity;
    for(int i=0;i<w*h;i++){
        Cell& a=cells[i];
        float v=out[i].laid;
        if(v>0){
            prepare(a,clock);
            float f=v/(depth(a)+v);
            move(a.layer[1],a.layer[0],a.layer[1].h);
            move(a.layer[2],a.layer[1],a.layer[2].h);
            add(a.layer[2],k,v);
            a.skin*=expf(-v/7);a.cure*=1-f;
            a.scattering=lerp(a.scattering,scatter,f);
            a.drytime=lerp(a.drytime,drytime,f);
        }
        optics(i,cells,out,c);
    }
    return 0;
}
extern "C" int origin14(Engine* e,float pitch,float* out,int x,int y,int side){
    try{
        if(x<0||y<0||max(x,y)+e->side>side||side>32000)return -1;
        fill(e->cells.begin(),e->cells.end(),Cell{});
        linen::build(e->cells,e->side,pitch,out,x,y,side);
        if(e->gpu.enabled()){
            e->gpu.call("cuCtxSetCurrent",e->gpu.context);
            e->gpu.buffer(0,e->cells);
        }
        return 0;
    }catch(const exception& ex){last=ex.what();return -1;}
}
