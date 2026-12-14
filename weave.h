#pragma once
// One shared contact mesh, four vertices per board unit along each axis.
// The broad membrane displacement is added separately, at the same XY.
struct Weave {
    static constexpr int rate=4, n=4000;
    struct Node { float base=0,film=0,dent=0; };
    vector<Node> nodes=vector<Node>(n*n);
    vector<float> z=vector<float>(n*n);
    vector<int> pressed;
    float gesso[1000]={};
    Box dirty;
    bool ready=false,physical=false;
    float ceiling=1;
    static int index(int x,int y){return clamp(y,0,n-1)*n+clamp(x,0,n-1);}
    float primer(float x)const{return gesso[clamp(int(x),0,999)];}
    void prepare(){
        if(ready)return;
        ready=true;
        // Two families of rounded yarns alternate which thread passes over.
        // Slow wander varies pitch slightly across the cloth.
        for(int y=0;y<n;y++){
            float u=.21f*sinf(.034f*y)+.09f*cosf(.17f*y);
            for(int x=0;x<n;x++){
                float a=cosf(.52359878f*(x+u));
                float b=cosf(.44879895f*(y+.26f*sinf(.029f*x)));
                float over=.047f*a*b,fill=primer(x*.25f);
                float h=max(.121f*a*a+over,.113f*b*b-over)-.092f;
                int i=y*n+x;
                z[i]=nodes[i].base=h*(1-.81f*fill)+.081f*fill;
            }
        }
        dirty.add(0,0);dirty.add(n-1,n-1);
    }
    float at(V p)const{
        return triangleHeight(p.x*rate,p.y*rate,n,[&](int i){return z[i];});
    }
    void update(int i){
        auto &v=nodes[i];
        z[i]=v.base+(physical?units::height*v.film:.14f*v.film/(1+.17f*v.film))-v.dent;
        if(physical)ceiling=max(ceiling,z[i]+.01f);
        dirty.add(i%n,i/n);
    }
    void compress(V p,float load){
        if(p.x<0||p.x>=1000||p.y<0||p.y>=1000)return;
        float x=p.x*rate,y=p.y*rate;
        for(int j=int(y);j<=int(y)+1;j++)for(int k=int(x);k<=int(x)+1;k++){
            int i=index(k,j);
            auto &v=nodes[i];
            float w=(1-fabsf(k-x))*(1-fabsf(j-y));
            if(w<=0)continue;
            if(!v.dent)pressed.push_back(i);
            v.dent=min(.048f,v.dent+.046f*load*w*(1-.73f*primer(p.x))/(1+v.film));
            update(i);
        }
    }
    void recover(){
        int count=0;
        for(int i:pressed){
            float &dent=nodes[i].dent;
            dent*=.91f;
            if(dent<.00008f)dent=0;
            else pressed[count++]=i;
            update(i);
        }
        pressed.resize(count);
    }
    void emit(){
        int l=max(0,dirty.l),u=max(0,dirty.u);
        int w=max(0,min(n-1,dirty.r)-l+1),h=max(0,min(n-1,dirty.d)-u+1);
        int a[]={l,u,w,h};fwrite(a,4,4,stdout);
        for(int j=u;j<u+h;j++)fwrite(&z[j*n+l],4,w,stdout);
        dirty=Box{};
    }
};
