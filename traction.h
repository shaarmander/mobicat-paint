#pragma once
// Relative stress and film units. n=1/2 allows inexpensive inversion of
// the yielded branch of Herschel-Bulkley in the face flux calculation.
struct Rheology {
    float yield,K;
    Rheology(float body,float cure,const Medium &m):
        yield(m.yield*(.35f+2.4f*body+1.9f*cure)),
        K(.18f+.69f*body+.55f*cure){}
    float stress(float rate)const{return yield+K*sqrtf(max(0.f,rate));}
    float rate(float stress)const{
        float excess=max(0.f,abs(stress)-yield)/K;
        return copysignf(excess*excess,stress);
    }
};
struct SurfaceState {
    float primer=0,slope=0,wet=0,dry=0,body=0,cure=0;
    // Elastic tangential displacement with a static limit, kinetic slip,
    // mixed lubrication and binder tack. Return traction on the hair.
    V react(V slip,V &spring,float load,const Medium &m,float dt=.001f)const{
        float speed=slip.length()*.001f/dt;
        float cover=sat(dry*1.8f);
        float solid=(.68f-.32f*primer)*(1-cover)+.46f*cover+.41f*slope;
        float oil=wet/(wet+.135f),tack=4*cure*(1-cure);
        float shear=Rheology(body,cure,m).stress(speed/(.06f+wet));
        float mu=solid*(1-oil)+oil*(.075f+.52f*shear+.26f*tack);
        float limit=load*mu+.035f*tack*oil;
        spring=spring-slip*2.8f;
        float f=spring.length();
        if(f>limit*(1+.22f*(1-oil)))spring=spring*(limit/f);
        return spring;
    }
};
