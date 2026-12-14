#ifdef CANVAS_3B
constexpr int N=24;
#else
constexpr int N=8;
#endif
struct Hair {
    V x[N+1],old[N+1],velocity[N+1];
    Film paintAt[N+1];
    float u,v,rest,stiff,grip,initial,stock;
    float slant=0,rake=0,bend[N+1]={},wick=1,curve=0,split=0;
    V restBend;
#ifdef CANVAS_3B
    float angle=0,omega=0;
    V heading,traction,spring;
    float mode[N]={};
    // Local rotations, rates and a friction spring at each link.
    V turn[N+1],angular[N+1],friction[N+1];
    float preload[N+1]={};
    int nearLink=0;
    float nearLoad=0;
#endif
    float baseRadius=.5f,tipRatio=.60f;
    float radius(int j,float scale)const{
        return scale*baseRadius*(1+(tipRatio-1)*j/N);
    }
    int next=-1,mate=-1;
};
float sq(V d){return d.x*d.x+d.y*d.y+d.z*d.z;}
// A small spatial hash of tip positions. Search nearby cells and retain
// at most one nearest wet neighbour per fiber, plus a short-range exclusion.
struct Grid {
    vector<int> bins;
    unsigned mask;
    Grid(int n){
        int m=64;while(m<4*n)m*=2;
        bins.resize(m);mask=m-1;
    }
    unsigned key(int x,int y,int z)const{
        return ((unsigned(x)*73856093u)^(unsigned(y)*19349663u)^(unsigned(z)*83492791u))&mask;
    }
    int rebuild(vector<Hair>& brush,float d){
        fill(bins.begin(),bins.end(),-1);
        float inv=1/d;
        int links=0;
        for(int i=0;i<(int)brush.size();i++){
            Hair &h=brush[i];V p=h.x[N]*inv;
            int a=floorf(p.x),b=floorf(p.y),c=floorf(p.z);
            unsigned k=key(a,b,c);
            h.next=bins[k];bins[k]=i;
        }
        for(int i=0;i<(int)brush.size();i++){
            Hair &h=brush[i];V p=h.x[N]*inv;
            int a=floorf(p.x),b=floorf(p.y),c=floorf(p.z);
            float best=d*d;int match=-1;
            for(int x=a-1;x<=a+1;x++)for(int y=b-1;y<=b+1;y++)
            for(int z=c-1;z<=c+1;z++){
                int tries=0;
                for(int j=bins[key(x,y,z)];j!=-1 && tries++<24;j=brush[j].next){
                    if(j==i)continue;
                    float ds=sq(h.x[N]-brush[j].x[N])*(j==h.mate?.68f:1.f);
                    if(ds<best){best=ds;match=j;}
                }
            }
            h.mate=match;links+=match>=0;
        }
        return links;
    }
};
// XPBD stretch and second-difference bending constraints. The first edge is
// clamped to the ferrule. Alphas include the inverse squared numerical timestep.
void project(Hair &h,float flex,float floorZ[],float load[]){
    float lengthLambda[N+1]={};
    V bendLambda[N+1]={};
    const float alpha=.012f;
    const float beta=(.13f+.96f*flex)/h.stiff;
    for(int it=0;it<4;it++){
        for(int j=1;j<N;j++){
            V C=h.x[j-1]-h.x[j]*2+h.x[j+1];
            float compliance=h.bend[j]>0?beta/h.bend[j]:beta;
            C=C-h.restBend;
            float inv=1.f/((j==1?1:j==2?5:6)+compliance);
            V dl=(C+bendLambda[j]*compliance)*(-inv);
            bendLambda[j]=bendLambda[j]+dl;
            if(j>=3)h.x[j-1]=h.x[j-1]+dl;
            if(j>=2)h.x[j]=h.x[j]-dl*2;
            h.x[j+1]=h.x[j+1]+dl;
        }
        for(int t=2;t<=N;t++){
            int j=it%2?N+2-t:t;
            V gap=h.x[j]-h.x[j-1];float len=max(.00001f,gap.norm());
            float dl=(h.rest-len-alpha*lengthLambda[j])/((j==2?1:2)+alpha);
            lengthLambda[j]+=dl;
            V shift=gap*(dl/len);
            h.x[j]=h.x[j]+shift;
            if(j>2)h.x[j-1]=h.x[j-1]-shift;
        }
        for(int j=2;j<=N;j++){
            float correction=max(0.f,floorZ[j]-h.x[j].z);
            h.x[j].z+=correction;load[j]+=correction;
        }
    }
}
