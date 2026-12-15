#pragma once
namespace tuft {
// The CPU binary also runs CUDA through the Linux driver ABI. No SDK or
// driver is needed on a CPU machine. Fail explicitly on an unavailable GPU.
struct Device {
    using Ptr=unsigned long long;
    using Handle=void*;
    Handle driver=nullptr,context=nullptr,module=nullptr,function=nullptr;
    Ptr mem[7]={};
    size_t bytes[7]={};
    bool active=false;
    bool enabled()const{return active;}
    template<typename... A> void call(const char* name,A... args){
        auto fn=reinterpret_cast<int(*)(A...)>(dlsym(driver,name));
        if(!fn)throw runtime_error(string("Missing CUDA symbol ")+name);
        int code=fn(args...);
        if(code)throw runtime_error(string(name)+" CUDA status "+to_string(code));
    }
    void select(){
        const char *value=getenv("MOBICAT_BACKEND");
        if(!value||string(value)=="cpu")return;
        if(string(value)!="cuda")throw runtime_error("MOBICAT_BACKEND must be cpu or cuda");
        if(active)return;
        driver=dlopen("libcuda.so.1",RTLD_NOW|RTLD_LOCAL);
        if(!driver)throw runtime_error("CUDA requested but libcuda.so.1 is unavailable");
        call("cuInit",0u);
        int ordinal=0;call("cuDeviceGet",&ordinal,0);
        call("cuCtxCreate_v2",&context,0u,ordinal);
        const char* file=getenv("MOBICAT_CUBIN");
        call("cuModuleLoad",&module,file?file:"tuft/sm_120.cubin");
        call("cuModuleGetFunction",&function,module,"contacts");
        active=true;
    }
    template<class T>void buffer(int id,const vector<T>& v,bool upload=true){
        size_t n=v.size()*sizeof(T);
        if(n>bytes[id]){
            if(mem[id])call("cuMemFree_v2",mem[id]);
            mem[id]=0;bytes[id]=n+n/3;call("cuMemAlloc_v2",&mem[id],bytes[id]);
        }
        if(upload)call("cuMemcpyHtoD_v2",mem[id],static_cast<const void*>(v.data()),n);
    }
    Handle rodFunction=nullptr;
    void bend(int n,const vector<Bend>& nodes,vector<State>& angles,float dt,float roll){
        if(!rodFunction)call("cuModuleGetFunction",&rodFunction,module,"rods");
        buffer(5,nodes);buffer(6,angles);
        void* params[]={&n,&mem[5],&mem[6],&dt,&roll};
        call("cuLaunchKernel",rodFunction,unsigned((n+127)/128),1u,1u,128u,1u,1u,0u,
             Handle(nullptr),static_cast<void**>(params),static_cast<void**>(nullptr));
        call("cuMemcpyDtoH_v2",static_cast<void*>(angles.data()),mem[6],angles.size()*sizeof(State));
    }
    void run(Grid g,const vector<Link>& links,const vector<Box>& bounds,const vector<int>& offsets,
             const vector<int>& order,vector<Result>& results){
        buffer(0,links);buffer(1,bounds);buffer(2,offsets);buffer(3,order);buffer(4,results,false);
        void *params[]={&g,&mem[0],&mem[1],&mem[2],&mem[3],&mem[4]};
        call("cuLaunchKernel",function,unsigned((g.count+127)/128),1u,1u,128u,1u,1u,0u,
             Handle(nullptr),static_cast<void**>(params),static_cast<void**>(nullptr));
        call("cuMemcpyDtoH_v2",static_cast<void*>(results.data()),mem[4],results.size()*sizeof(Result));
    }
    ~Device(){
        if(context){
            auto destroy=reinterpret_cast<int(*)(Handle)>(dlsym(driver,"cuCtxDestroy_v2"));
            if(destroy)destroy(context);
        }
        if(driver)dlclose(driver);
    }
};
}
