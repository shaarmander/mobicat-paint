// Relative studio parameters. Single formulation per board.
struct Paint {
    const char* name;
    float opacity, drying, yield, mobility, relief, gloss, drag, pickup, water, lift, grain;
    V ground;
};
const Paint paints[]={
    {"oil",        3.65f,.019f,1.3f,.87f,.82f,1.f,.52f,.87f,0,0,.17f,{208,155,120}},
    {"acrylic",    3.1f,.48f,.62f,1.15f,.42f,.37f,.33f,.48f,0,0,.13f,{233,218,194}},
    {"gouache",    5.5f,.35f,.78f,1.2f,.15f,0,.39f,.84f,.33f,.40f,.26f,{238,225,202}},
    {"watercolor", .63f,.255f,.05f,1.73f,.02f,0,.16f,.7f,1,.14f,.48f,{251,246,229}}
};
Paint paint=paints[0];
bool wash(){return paint.water>.9f;}
void selectPaint(string name){
    for(auto p:paints)if(name==p.name){paint=p;return;}
    throw runtime_error("choose oil, acrylic, gouache or watercolor");
}
V coat(V back,V k,float depth){
    if(depth<=0)return back;
    V tone=visible(k);
    if(wash()){
        // A transmitting wash. Stacked layers attenuate the reflected light.
        auto trans=[&](float s){return expf(-depth*paint.opacity*max(0.f,1-s/255.f));};
        return {back.x*trans(tone.x),back.y*trans(tone.y),back.z*trans(tone.z)};
    }
    return mix(back,tone,1-expf(-paint.opacity*depth));
}
struct Pixel {
    Film surface,soluble;
    V ground;
    float relief=0,tooth=0,last=0,contact=0,water=0;
    int mark=-1;
    V view()const{
        V base=coat(ground,soluble.k,soluble.h);
        return coat(base,surface.k,surface.h);
    }
    void bind(float depth){
        if(depth<=0)return;
        depth=min(surface.h,depth);
        if(paint.lift>0){
            // A finite re-wettable skin above a permanent stain.
            float recover=depth*paint.lift;
            ground=coat(ground,surface.k,depth-recover);
            relief+=depth-recover;
            soluble.receive(surface.k,recover);
            if(soluble.h>1.2f){
                float old=soluble.h-1.2f;
                ground=coat(ground,soluble.k,old);
                relief+=old;soluble.h-=old;
            }
        }else{
            ground=coat(ground,surface.k,depth);
            relief+=depth;
        }
        surface.h-=depth;
    }
    float lift(float waterDose){
        if(soluble.h<=0)return 0;
        float amount=soluble.h*sat(waterDose);
        soluble.h-=amount;
        surface.receive(soluble.k,amount);
        return amount;
    }
    float top()const{
        return (surface.h+soluble.h+relief)*paint.relief;
    }
};
