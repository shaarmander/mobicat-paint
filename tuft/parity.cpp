// Small analytic cases, plus a device smoke test using the exact same input buffers.
#include <cmath>
#include <vector>
#include <stdexcept>
#include <string>
#include <iostream>
#include <dlfcn.h>
#include <cstdlib>
using namespace std;
#include "kernel.h"
#include "device.h"
using namespace tuft;

void require(bool pass){if(!pass)throw runtime_error("invalid contact result");}
void near(float a,float b){require(abs(a-b)<2e-6f);}
void check(Vec a,Vec b){near(a.x,b.x);near(a.y,b.y);near(a.z,b.z);}
int main(){
    static_assert(sizeof(Grid)==52 && sizeof(Link)==64 && sizeof(Result)==48);
    Device gpu;gpu.select();
    const int n=144;
    vector<Link> links(n);
    vector<Box> boxes(n);
    vector<int> offset{0,n},order;
    vector<Result> cpu(n),device(n);
    Grid g={{},{10,10,10},1,.001f,.7f,1,1,1,n};
    for(int i=0;i<n;i++){
        order.push_back(i);
        float x=10*(i%24)+5*(i/48);
        float sep=i/24%2?0.f:(i<48?.16f:i<96?.24f:.60f);
        Vec p={x+sep,0,0},edge={0,0,1};
        links[i]={p,edge,p,edge,.1f,0,.03f,1};
        boxes[i]={p,{.15f,.15f,.65f}};
    }
    for(int i=0;i<n;i++)cpu[i]=gather(i,g,links.data(),boxes.data(),offset.data(),order.data());
    require(cpu[0].contacts==1 && cpu[0].left.x>0 && cpu[0].partner==24);
    near(cpu[0].largest,.04f);
    check(add(cpu[0].left,cpu[24].left),{});
    require(cpu[48].contacts==0 && cpu[48].bridges==1 && cpu[48].left.x<0);
    require(cpu[96].contacts==0 && cpu[96].bridges==0 && cpu[96].partner==-1);
    Grid dry=g;dry.cohesion=0;
    auto r=gather(48,dry,links.data(),boxes.data(),offset.data(),order.data());
    require(r.partner==-1 && r.bridges==0);
    auto cross=links[0];cross.prev.x=-.5f;cross.start.x=.5f;
    Result sweep={};interact(cross,links[24],1,24,g,sweep);
    require(sweep.swept==1 && sweep.contacts==1 && sweep.left.x<0);
    // On one cantilever only, a unit force in +X applied at the tip
    // should generate a +Y bending moment largest nearest its clamp.
    int hairs=29;
    vector<Bend> rods(hairs*24);
    vector<State> angle(hairs*24);
    for(auto& a:rods)a={{0,0,1},{},{},{1,0,0},{0,1,0},{0,0,1},.001f,1,0};
    rods[2].force={1,0,0};
    auto initial=angle;
    for(int i=0;i<hairs;i++)integrate(i,hairs,rods.data(),angle.data(),.001f,0);
    require(angle[2+hairs].angle.y>angle[2+2*hairs].angle.y);
    require(angle[2+23*hairs].angle.y>0);
    check(angle[3+hairs].angle,{});
    if(gpu.enabled()){
        gpu.bend(hairs,rods,initial,.001f,0);
        for(int i=0;i<24*hairs;i++){
            check(angle[i].angle,initial[i].angle);
            check(angle[i].velocity,initial[i].velocity);
        }
        for(int pass=0;pass<2;pass++){
            gpu.run(g,links,boxes,offset,order,device);
            for(int i=0;i<n;i++){
                auto &a=cpu[i],&b=device[i];
                require(a.contacts==b.contacts && a.bridges==b.bridges && a.partner==b.partner && a.swept==b.swept);
                check(a.left,b.left);check(a.right,b.right);near(a.largest,b.largest);near(a.strength,b.strength);
            }
        }
        cout<<"29 rod and 144 CPU and CUDA link results agree on two launches\n";
    }else cout<<"CPU analytic tests passed\n";
}
