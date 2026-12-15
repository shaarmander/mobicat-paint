// Offline cross-check of the actual xyz values in a 3D replay.
// Reports the worst tapered overlap touching each segment, in microns.
#include <cstdio>
#include <array>
#include <cstdint>
#include <cstdlib>
#include <stdexcept>
#include "separation.h"
using namespace tuft;
using namespace std;
int main(){
    int n;Vec axis;
    while(fread(&n,4,1,stdin)){
        if(n<=0||n>16384||!fread(&axis,12,1,stdin))return 1;
        vector<array<float,81>> rod(n);
        if(fread(rod.data(),324,n,stdin)!=size_t(n))return 2;
        vector<Segment> s;
        for(auto &a:rod){
            float dr=(a[80]-a[79])/24;
            for(int j=0;j<24;j++){
                Vec p={a[3*j],a[3*j+1],a[3*j+2]},q={a[3*j+3],a[3*j+4],a[3*j+5]};
                s.push_back({p,sub(q,p),a[79]+dr*j,dr});
            }
        }
        Neighbors grid;grid.build(s,axis,0);
        struct Worst{float depth;int other;float t,u;};
        vector<Worst> out(n*24);
        for(int i=0;i<n*24;i++)grid.pairs(i,[&](int a,int b){
            Hit h=gap(s[a],s[b]);float d=-h.gap*250;
            if(d>out[a].depth)out[a]={d,b,h.t,h.u};
            if(d>out[b].depth)out[b]={d,a,h.u,h.t};
        });
        if(fwrite(out.data(),sizeof(Worst),out.size(),stdout)!=out.size())return 3;
        fflush(stdout);
    }
}
