// Schedule the same per-hair and per-cell work on CPU and device.
// The board is persistent. Only the moving window owns pressure scratch.
using Capture13=void(*)(int,float,const Cell*,const Fibre*,const Step*);
extern "C" int moving(Engine* e, const Cmd* command,const Knot* path,const Root* roots,
    Fibre* initial,Pixel* out,float speed,float compliance,float spacing,int samples,Capture13 capture){
    try{
        Cmd c=*command;
        if(c.side!=e->side||c.x<0||c.y<0||c.w<=0||c.h<=0||c.x+c.w>c.side||c.y+c.h>c.side
           ||c.hairs<=0||c.hairs>4096||c.count<2||c.pitch<=0||speed<=0||spacing<=0)
            throw runtime_error("Invalid moving window");
        int n=c.w*c.h;
        auto& gpu=e->gpu;
        bool cuda=gpu.enabled();
        vector<Fibre> a(initial,initial+c.hairs),b(c.hairs);
        vector<Root> rack(roots,roots+c.hairs);
        vector<Push> f;
        vector<Pixel> result(n);
        float dx=c.pitch*250,arc=0,reach=0;
        for(int j=0;j<c.hairs;j++)reach=max(reach,1000*fabsf(roots[j].y));
        for(int j=1;j<c.count;j++)arc+=250*hypotf(path[j].x-path[j-1].x,path[j].y-path[j-1].y);
        float seconds=arc/(speed*1000);
        double count=ceil(fmax(arc/(spacing*dx),seconds/.00065));
        if(!isfinite(count)||count>1000000)throw runtime_error("Excessive step count");
        int advances=max(2,int(count));
        // Approach and lift use a separate actuator interval.
        constexpr int liftN=24;
        int steps=advances+2*liftN;
        auto pull=[&](){
            if(cuda)for(int row=0;row<c.h;row++){
                int k=(row+c.y)*c.side+c.x;
                gpu.call("cuMemcpyDtoH_v2",e->cells.data()+k,gpu.mem[0]+k*sizeof(Cell),sizeof(Cell)*c.w);
            }
        };
        auto push=[&](){
            if(cuda)for(int row=0;row<c.h;row++){
                int k=(row+c.y)*c.side+c.x;
                gpu.call("cuMemcpyHtoD_v2",gpu.mem[0]+k*sizeof(Cell),e->cells.data()+k,sizeof(Cell)*c.w);
            }
        };
        void* kernel=nullptr;
        if(cuda){
            gpu.call("cuCtxSetCurrent",gpu.context);
            gpu.call("cuModuleGetFunction",&kernel,gpu.module,"couple13");
        }
        pull();
        for(int i=0;i<n;i++){
            Cell& cell=e->cells[(i/c.w+c.y)*c.side+c.x+i%c.w];
            prepare(cell,c.clock);cell.dent=0;
            result[i].phase=1;
        }
        push();
        if(cuda){
            gpu.buffer(1,a);gpu.buffer(2,b,false);gpu.buffer(3,rack);gpu.buffer(4,result);
        }
        int j=0,index=0;
        float prevX=0,prevY=0;
        for(int it=0;it<steps;it++){
            float phase=sat((it+1.f-liftN)/advances);
            while(j+2<c.count&&path[j+1].t<phase)j++;
            Knot l=path[j],r=path[j+1];
            float t=sat((phase-l.t)/max(1.e-8f,r.t-l.t));
            Step s={};
            s.x0=lerp(l.x,r.x,t)/c.pitch;s.y0=lerp(l.y,r.y,t)/c.pitch;
            s.ux=lerp(l.ux,r.ux,t);s.uy=lerp(l.uy,r.uy,t);
            float len=hypotf(s.ux,s.uy);
            if(len<1.e-5f){s.ux=1;s.uy=0;}else{s.ux/=len;s.uy/=len;}
            s.width=250*lerp(l.w,r.w,t);
            s.phase=phase;
            s.travel=it?dx*hypotf(s.x0-prevX,s.y0-prevY):0;
            prevX=s.x0;prevY=s.y0;
            s.dt=(it<liftN||it>=steps-liftN)?.00045f:seconds/advances;
            float z=it<liftN?1-(it+1.f)/liftN:sat((it+1.f-steps+liftN)/liftN);
            s.lift=1200*z*z;
            s.load=c.force*sat(1-z)*sat(s.width/(250*c.width));
            s.compliance=compliance;s.finish=(it==steps-1);
            float across=.5f*s.width+400,along=reach+130*c.longest;
            int rx=int((fabsf(s.ux)*along+fabsf(s.uy)*across)/dx)+10;
            int ry=int((fabsf(s.uy)*along+fabsf(s.ux)*across)/dx)+10;
            s.x=clamp(int(s.x0)-rx,c.x,c.x+c.w-1);
            s.y=clamp(int(s.y0)-ry,c.y,c.y+c.h-1);
            s.w=clamp(int(s.x0)+rx+1-s.x,1,c.x+c.w-s.x);
            s.h=clamp(int(s.y0)+ry+1-s.y,1,c.y+c.h-s.y);
            int area=s.w*s.h;
            if(int(f.size())<area)f.resize(area);
            if(cuda){
                gpu.buffer(5,f,false);
                gpu.call("cuMemsetD8_v2",gpu.mem[5],0u,sizeof(Push)*area);
                auto& m=gpu.mem;
                for(int pass=0;pass<11;pass++){
                    int jobs=pass<3?c.hairs:area;
                    void* args[]={&pass,&jobs,&c,&s,&m[0],&m[4],&m[3],&m[1],&m[2],&m[5]};
                    gpu.call("cuLaunchKernel",kernel,unsigned((jobs+127)/128),1u,1u,128u,1u,1u,0u,
                             (void*)nullptr,args,(void**)nullptr);
                }
                swap(m[1],m[2]);swap(gpu.bytes[1],gpu.bytes[2]);
            }else{
                fill_n(f.begin(),area,Push{});
                // CPU scatters in root order. Device reductions use atomic adds.
                for(int pass=0;pass<3;pass++)for(int i=0;i<c.hairs;i++)
                    do13(pass,i,c,s,e->cells.data(),result.data(),roots,a.data(),b.data(),f.data());
                #pragma omp parallel if(area>20000) num_threads(4)
                {
                    for(int pass=3;pass<11;pass++){
                        #pragma omp for schedule(static)
                        for(int i=0;i<area;i++)
                            do13(pass,i,c,s,e->cells.data(),result.data(),roots,a.data(),b.data(),f.data());
                    }
                }
                a.swap(b);
            }
            if(capture && index<samples && (samples==1?it==steps-1:it>=int(round(double(index)*(steps-1)/(samples-1))))){
                pull();
                if(cuda)gpu.call("cuMemcpyDtoH_v2",a.data(),gpu.mem[1],sizeof(Fibre)*c.hairs);
                capture(index++,phase,e->cells.data(),a.data(),&s);
            }
        }
        if(cuda){
            pull();
            gpu.call("cuMemcpyDtoH_v2",result.data(),gpu.mem[4],sizeof(Pixel)*n);
            gpu.call("cuMemcpyDtoH_v2",a.data(),gpu.mem[1],sizeof(Fibre)*c.hairs);
        }
        for(int i=0;i<n;i++){
            e->cells[(i/c.w+c.y)*c.side+c.x+i%c.w].dent=0;
            optics(i,e->cells.data(),result.data(),c);
        }
        push();
        copy(result.begin(),result.end(),out);
        copy(a.begin(),a.end(),initial);
        return steps;
    }catch(const exception& ex){last=ex.what();return -1;}
}
