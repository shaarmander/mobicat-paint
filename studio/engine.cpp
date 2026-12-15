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
static_assert(sizeof(Cmd)==104*4 && sizeof(Pixel)==17*4 && sizeof(Cell)==38*4);
struct Engine {
    tuft::Device gpu;
    vector<Cell> cells;
    vector<Guide> guides;
    vector<Knot> knots;
    vector<Bin> bins_;
    vector<Pixel> result;
    int side;
    void* entry=nullptr;
    Engine(int n):cells(n*n),side(n){
        gpu.select();
        if(gpu.enabled()){
            gpu.call("cuModuleGetFunction",&entry,gpu.module,"studio_pass");
            gpu.buffer(0,cells);
        }
    }
    void run(Cmd c,const Knot* path,Pixel* out,Guide* q){
        if(c.side!=side||c.x<0||c.y<0||c.w<=0||c.h<=0||c.w>side-c.x||c.h>side-c.y||
                c.count<2||c.count>4096||c.tool<0||c.tool>CLOTH)throw runtime_error("invalid stroke");
        int n=c.w*c.h,b=((c.w+15)/16)*((c.h+15)/16);
        guides.resize(G*c.count);knots.assign(path,path+c.count);bins_.resize(b);
        if(gpu.enabled()){
            gpu.call("cuCtxSetCurrent",gpu.context);
            result.resize(n);
            gpu.buffer(1,knots);gpu.buffer(2,guides,false);
            gpu.buffer(3,bins_,false);gpu.buffer(4,result,false);
            for(int stage=0;stage<9;stage++){
                int count=stage==0?G:stage==1?c.count:stage==2?b:n;
                auto &m=gpu.mem;
                void* args[]={&stage,&c,&m[0],&m[1],&m[2],&m[3],&m[4],&count};
                gpu.call("cuLaunchKernel",entry,unsigned((count+127)/128),1u,1u,128u,1u,1u,0u,
                         static_cast<void*>(nullptr),args,static_cast<void**>(nullptr));
            }
            gpu.call("cuMemcpyDtoH_v2",static_cast<void*>(out),gpu.mem[4],n*sizeof(Pixel));
            gpu.call("cuMemcpyDtoH_v2",static_cast<void*>(q),gpu.mem[2],guides.size()*sizeof(Guide));
        }else{
            auto a=cells.data();auto z=bins_.data();
            #pragma omp parallel if(n>50000) num_threads(4)
            {
                #pragma omp for
                for(int i=0;i<G;i++)predict(i,c,path,q);
                #pragma omp for
                for(int i=0;i<c.count;i++)constrain(i,q,c);
                #pragma omp for
                for(int i=0;i<b;i++)bins(i,path,z,c);
                #pragma omp for
                for(int i=0;i<n;i++)put(i,path,q,z,a,out,c);
                for(int j=0;j<4;j++){
                    #pragma omp for
                    for(int i=0;i<n;i++)flux(i,a,c,j);
                }
                #pragma omp for
                for(int i=0;i<n;i++)optics(i,a,out,c);
            }
        }
    }
};
static thread_local string last;
extern "C" {
const char* fail(){return last.c_str();}
Engine* create(int n){
    if(n<32||n>4096){last="side out of range";return nullptr;}
    try{return new Engine(n);}catch(const exception& e){last=e.what();return nullptr;}
}
int stroke(Engine* e,const Cmd* c,const Knot* path,Pixel* out,Guide* q){
    try{e->run(*c,path,out,q);return 0;}catch(const exception& ex){last=ex.what();return -1;}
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
void release(Engine* e){delete e;}
}
