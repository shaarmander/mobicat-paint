// A bench test in air. Seven identical straight rods, one external force.
// The two runs differ only in the geometric coupling stage.
#define main paint_entry_for_test
#include "mobicat-paint.cpp"
#undef main

int main(int argc,char**argv){
    int mode=argc>1?stoi(argv[1]):1;
    float peak=argc>2?stof(argv[2]):.18f;
    constexpr int count=7;
    constexpr float dt=.001f,pitch=.508f;
    vector<Hair> h(count);
    vector<Elastic> rod(count);
    tuft::Network net;
    tuft::Bundle forces;
    FiberContacts contact;
    V T={0,0,-1},U={1,0,0},F={0,-1,0};
    for(int i=0;i<count;i++){
        auto &b=h[i];
        b.u=b.v=0;b.stiff=1.55f;b.rest=16.f/N;b.initial=1;
        b.baseRadius=.25f;b.tipRatio=1;
        fill_n(b.bend,N,1.f);
        rod[i].init(b,{i*pitch,0,16},U,F,T,1,.86f);
        rod[i].shape(b);
    }
    auto settle=[](Hair& b){
        for(int j=2;j<=N;j++)b.x[j]=b.x[j-1]+unit3(b.x[j]-b.x[j-1])*b.rest;
    };
    for(int k=0;k<=220;k++){
        float a=sat((k-10)/35.f)*sat((115-k)/25.f);
        float load=peak*a*a*(3-2*a);
        for(int i=0;i<count;i++){
            auto &b=h[i];
            copy(b.x,b.x+N+1,b.old);
            rod[i].shape(b);
        }
        if(mode>=0)forces.solve(h,dt,0,contact);
        else contact.forces.assign(count,{});
        contact.forces[0][N].x+=load;
        if(mode>0)net.begin(h);
        for(int i=0;i<count;i++){
            rod[i].evolve(h[i],contact.forces[i],dt,0,true);
            rod[i].shape(h[i]);
        }
        if(mode>0){
            net.solve(h,T,dt,0,k,settle);
            net.solve(h,T,dt,0,k,settle,true);
            for(int i=0;i<count;i++)if(net.touched[i])net.commit(h[i],rod[i],dt);
        }
        fwrite(&load,4,1,stdout);
        for(auto &b:h)fwrite(b.x,sizeof(V),N+1,stdout);
    }
}
