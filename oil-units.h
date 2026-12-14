#pragma once
// Physical conventions of the oil solver. The material presets are synthetic.
namespace units {
constexpr float mm=.25f, height=.14f;         // mm per board unit, depth per inventory unit
constexpr float microliter=mm*mm*mm*height;
constexpr float newton=.001f;                 // 1 mN per solver force
constexpr float pascal=newton/(mm*mm*1.e-6f);
constexpr float sigma=.032f;                  // N/m
constexpr float gravity=9.81f;
inline float density(float pigment){return 925+1800*pigment;} // kg/m^3
}
inline float dot3(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline V cross3(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
inline V unit3(V v){return v/max(v.norm(),1.e-9f);}
inline V bound3(V v,float cap){return v*min(1.f,cap/max(v.norm(),1.e-9f));}
struct Binder {
    float body=.28f,cure=0,solid=.38f,structure=1;
    void blend(Binder o,float f){
        body+=(o.body-body)*f;cure+=(o.cure-cure)*f;
        solid+=(o.solid-solid)*f;structure+=(o.structure-structure)*f;
    }
    // Exact integration for a frozen local shear rate (s^-1).
    void shear(float rate,float seconds){
        float rebuild=1/(.33f+1.35f*body),k=rebuild+.012f*abs(rate);
        structure+=(rebuild/k-structure)*(-expm1f(-k*seconds));
    }
    float yieldPa()const{
        return (12+body*170+420*cure)*(.32f+.68f*structure)*(.52f+1.25f*solid);
    }
    float consistency()const{ // Pa sqrt(s)
        return (2.4f+body*17+24*cure)*(.65f+1.2f*solid)*(.6f+.4f*structure);
    }
    float rate(float tau)const{
        // Regularized high-shear branch: tau = Y + K sqrt(rate) + etaInf rate.
        float excess=max(0.f,abs(tau)-yieldPa()),k=consistency();
        float etaInf=1.2f+3.f*body;
        float v=2*excess/(k+sqrtf(k*k+4*etaInf*excess));
        return copysignf(v*v,tau);
    }
};
