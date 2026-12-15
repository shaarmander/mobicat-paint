// Capillary relaxation on the exposed layer between strokes. Each pass
// visits disjoint faces. Transport pigment with the oil using move().
inline void relax_face(Cell& a,Cell& b,float now,float dt,float inv_dx3){
    float ha=depth(a),hb=depth(b);
    if(fminf(ha,hb)<.25f)return; // pinned contact line at dry canvas
    float d=ha+a.tooth-hb-b.tooth;
    Cell &src=d>0?a:b,&dst=d>0?b:a;
    float h=src.layer[2].h;
    if(h<.001f)return;
    float age=fmaxf(0,now-src.stamp);
    float tau=src.drytime>0?src.drytime:14400.f;
    float wet=(1-src.cure)*(1-src.skin)*(1-dst.skin)*expf(-age/tau);
    float slope=fabsf(d);
    // Thin-film scale gamma*h*dh/dx^3, gamma = 31 mN/m, lengths in um.
    float stress=31000.f*inv_dx3*fminf(h,120.f)*slope;
    float yield=src.threshold*(1-.76f*(1-src.structure)*expf(-age/3.2f));
    if(stress<=yield||wet<1e-5f)return;
    float mobility=wet*(1-yield/stress)/(1+3*src.stiffness);
    float f=.19f*(1-expf(-dt*mobility));
    move(src.layer[2],dst.layer[2],fminf(.12f*h,f*slope));
}
