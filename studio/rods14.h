// Eight lumped elastic joints per fibre, with local taper and torsion.
// Torque from contact and wet bridges is resolved in the tool frame.
CF void rod14(int i,Cmd c,Step s,const Root* roots,const Fibre* a,Fibre& b,
              float normal,float drag,float tangent,float visc,float wet){
    const Root& r=roots[i];
    float slip=0,pullX=0,pullY=0,twist=0;
    float coat=sat((a[i].tank.h+a[i].neck.h)*sq(c.pitch*250)/850000);
    for(int k=0;k<8;k++){
        int j=r.near[k];const Root& t=roots[j];
        float dl=(r.y-t.y)*1000-a[i].lag+a[j].lag;
        float da=(r.x-t.x)*s.width/(2*c.half)+a[i].splay-a[j].splay;
        float d=sqrtf(dl*dl+da*da+.01f),sep=(r.tip+t.tip)*1000;
        float other=sat((a[j].tank.h+a[j].neck.h)*sq(c.pitch*250)/850000);
        float meniscus=sqrtf(coat*other)*sat(1-fabsf(d-sep)/(sep*1.7f));
        float contact=sat(1.15f-d/sep);
        float f=(contact*.8f-.11f*meniscus);
        pullX-=f*dl/d;pullY+=f*da/d;
        float friction=(contact+.24f*meniscus)*tanhf((a[j].lag-a[i].lag)/35);
        slip+=friction;twist+=friction*da/d;
    }
    // Persistent rest curvature from crimping and trimming a tuft. Each
    // shaft receives one unloaded shape in its local frame for its lifetime.
    float curl=(noise(i,7117)-.5f)*.008f;
    float sweep=(noise(i,9381)-.5f)*.007f;
    float angle=0,side=0,roll=0,dx=0,dy=0;
    float stiff=clampf(sq(sq(r.r/c.gauge))*sq(c.longest/r.len),.23f,4.f);
    for(int j=0;j<8;j++){
        float u=(j+.5f)/8, radius=lerp(1.f,r.tip/r.r,u);
        float bend=stiff*sq(sq(radius));
        float moment=(1-u)/fmaxf(.14f,bend);
        int k=32+3*j;
        float mu=1-expf(-s.dt*clampf(bend,.3f,3.f)/(.00125f+.00145f*wet+.00045f*visc));
        float torque=.025f*moment*(twist+.16f*drag*(r.x/c.half));
        b.rod[k-32+2]=lerp(a[i].rod[k-32+2],clampf(torque,-.06f,.06f),mu*.62f);
        roll+=b.rod[k-32+2];
        float x=.026f*moment*(.39f*normal+.69f*drag+.20f*slip+.22f*pullX);
        float y=.018f*moment*(tangent+.36f*pullY);
        float ax=clampf(sweep+x*cosf(roll)-y*sinf(roll),-.09f,.09f);
        float ay=clampf(curl+y*cosf(roll)+x*sinf(roll),-.065f,.065f);
        b.rod[k-32]=lerp(a[i].rod[k-32],ax,mu);
        b.rod[k-31]=lerp(a[i].rod[k-31],ay,mu);
        angle+=b.rod[k-32];side+=b.rod[k-31];
        dx+=sinf(angle)*r.len*125;dy+=sinf(side)*r.len*125;
    }
    b.lag=clampf(dx,-190,r.len*128);
    b.splay=clampf(dy,-370,370);
    b.adhesion=coat;b.twist=roll;
}
