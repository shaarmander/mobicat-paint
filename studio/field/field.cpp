// Composite material states and the corresponding contact shots into a
// straight-alpha video. The game is never opened or touched by this process.
#include "../easel/surface.h"
constexpr int A=1422,B=2528;
struct Pixel {
    Rgb premul;
    float alpha;
    Pixel operator+(Pixel p)const{return {premul+p.premul,alpha+p.alpha};}
    Pixel operator*(float t)const{return {premul*t,alpha*t};}
};
struct Point {int i;float u,v;};
struct Stage {
    vector<Pixel> base=vector<Pixel>(A*B),layer;
    vector<Point> face,tray;
    Matrix glass;
    vector<U> screen=vector<U>(S);
    Stage(string folder){
        ifstream tex(folder+"/field.rgba",ios::binary),geo(folder+"/field.matrix");
        Matrix canvas;canvas.read(geo);glass.read(geo);
        float feet[8];for(float& f:feet)geo>>f;
        vector<unsigned char> rgba(A*B*4);
        tex.read((char*)rgba.data(),rgba.size());assert(tex&&geo);
        for(int y=0;y<B;y++)for(int x=0;x<A;x++){
            int i=y*A+x;
            auto q=rgba.data()+i*4;
            float a=q[3]/255.f,shade=0;
            if(y>1650){
                auto patch=[&](float cx,float cy,float w,float h){
                    return expf(-square((x-cx)/w)-square((y-cy)/h));
                };
                shade=.31f*patch(768,2150,469,169);
                for(int j=0;j<8;j+=2)
                    shade+=.47f*patch(feet[j],feet[j+1],97,25)+.22f*patch(feet[j]+64,feet[j+1]-20,143,46);
                shade*=sat(x/135.f)*sat((A-x-1)/135.f)*sat((B-y-1)/130.f);
            }
            base[i]={Rgb(q[0],q[1],q[2])*a,a+(1-a)*sat(shade)};
            auto [u,v]=canvas(x+.5f,y+.5f);
            if(u>=0&&v>=0&&u<1&&v<1)face.push_back({i,u,v});
            auto [s,t]=glass(x+.5f,y+.5f);
            if(s>=0&&t>=0&&s<1&&t<1)tray.push_back({i,s,t});
        }
        layer=base;
    }
    void expose(const vector<OilTexel>& art,const Palette& palette,int frame){
        // Clear the old prop silhouettes and their shadows on each exposure.
        copy(base.begin()+A*1500,base.begin()+A*1900,layer.begin()+A*1500);
        for(auto p:tray)layer[p.i]={palette.sample(p.u,p.v,base[p.i].premul),1};
        Bench(glass,{18,-302,145},A,B,1500,1900).draw(palette,[&](int i,Rgb ink,float through){
            layer[i]={layer[i].premul*through+ink,1};
        });
        float t=frame/24.f;
        Rgb lamp(-96+6*sinf(.43f*t),-86+4*cosf(.32f*t),119);
        float power=1.025f+.027f*sinf(t*.67f);
        #pragma omp parallel for
        for(int i=0;i<int(face.size());i++){
            auto p=face[i];
            float x=clamp(p.u*N-.5f,0.f,N-1.001f),y=clamp(p.v*N-.5f,0.f,N-1.001f);
            auto c=paintAt(&art[int(y)*N+int(x)],x-int(x),y-int(y),
                (p.u-.5f)*102,(p.v-.5f)*102.45f,{18,9,302},lamp,0,power);
            float edge=sat(min({p.u,p.v,1-p.u,1-p.v})*630);
            layer[p.i]={base[p.i].premul*(1-edge)+c*edge,1};
        }
    }
    void render(float scale,float cx,float cy,vector<unsigned char>& out){
        #pragma omp parallel for
        for(int y=0;y<H;y++)for(int x=0;x<W;x++){
            int i=y*W+x;
            float a=(x+.5f-W*.5f)/scale+cx-.5f,b=(y+.5f-H*.5f)/scale+cy-.5f;
            if(a<0||b<0||a>=A-1||b>=B-1){
                screen[i]=0;out[F+i]=0;continue;
            }
            auto q=&layer[int(b)*A+int(a)];
            float u=a-int(a),v=b-int(b);
            auto p=(q[0]*(1-u)+q[1]*u)*(1-v)+(q[A]*(1-u)+q[A+1]*u)*v;
            out[F+i]=uint8_t(sat(p.alpha)*255+.5f);
            screen[i]=p.alpha>.001f?(p.premul*(1/p.alpha)).pack():0;
        }
        yuv(screen.data(),out.data());
    }
};

int main(int argc,char**argv){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    assert(argc==2);
    Stage stage(argv[1]);
    ifstream shots(string(argv[1])+"/camera.txt"),steps("exposures.txt"),oil("oil.bin",ios::binary),mixes("palette.txt");
    int n,lens,target,count,start,seen=-1,frame=0;
    steps>>n;assert(steps&&n>0);
    vector<OilTexel> art(N*N);
    vector<unsigned char> data(F+S),video(F);
    Palette palette;
    while(steps>>lens>>target>>count>>start){
        assert(target>=seen&&target<=n&&count>0);
        while(seen<target){
            int box[4];oil.read((char*)box,16);assert(oil);
            int x=box[0],y=box[1],w=box[2],h=box[3];
            assert(x>=0&&y>=0&&w>0&&h>0&&w<=N&&h<=N&&x<=N-w&&y<=N-h);
            for(int j=0;j<h;j++)oil.read((char*)&art[(y+j)*N+x],w*sizeof(OilTexel));
            assert(oil);
            if(seen>=0){
                U c,d;float volume,pressure;mixes>>c>>d>>volume>>pressure;assert(mixes);
                palette.dab(seen,c,d,volume,pressure);
            }
            ++seen;
        }
        bool macro=lens==2&&target>0;
        if(!macro)stage.expose(art,palette,frame);
        for(int j=0;j<count;++j,++frame){
            float scale,cx,cy;
            shots>>scale>>cx>>cy;assert(shots&&scale>0);
            cin.read((char*)video.data(),F);assert(cin);
            if(macro){
                copy(video.begin(),video.end(),data.begin());
                fill(data.begin()+F,data.end(),255);
            }else stage.render(scale,cx,cy,data);
            cout.write((char*)data.data(),data.size());assert(cout);
        }
    }
    assert(seen==n&&cin.peek()==EOF);
    cerr<<frame<<" frames from "<<seen<<" strokes\n";
}
