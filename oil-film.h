// The footprint is integrated in physical space. In particular a narrow
// brush does not acquire extra ink when the number of cells doubles.
void condition(OilCell &p){
    p.age(ms);
    if(p.relaxed!=ms){
        p.film.state.shear(0,.001f*(ms-p.relaxed));
        p.relaxed=ms;
    }
}
void paintPatch(V pos,float radius,float dose,Film &ink,float grab,
                V reaction,float force,double &spent,double &taken){
    int d=density;
    float area=1.f/(d*d),r=max(.49f,1.3f*radius),r2=r*r;
    float cx=pos.x*d,cy=pos.y*d;
    int x0=floorf(cx-r*d),x1=floorf(cx+r*d),y0=floorf(cy-r*d),y1=floorf(cy+r*d);
    int n=max(1,16/d);
    float norm=0,center=mesh.at(pos);
    weights.clear();
    for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
        float sum=0;
        for(int j=0;j<n;j++)for(int i=0;i<n;i++){
            float a=(x+(i+.5f)/n-cx)/d,b=(y+(j+.5f)/n-cy)/d;
            float w=1-(a*a+b*b)/r2;
            if(w>0)sum+=w*w*w*clamp(1+3*(mesh.at(pos+V{a,b,0})-center),.15f,1.8f);
        }
        norm+=sum;weights.push_back(sum);
    }
    quadrature+=weights.size()*n*n;
    if(norm<=0)return;
    float out=min(ink.h,dose),used=0;
    int index=0;
    Film pool;
    for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
        float f=weights[index++]/norm;
        if(f<=0||min(x,y)<0||max(x,y)>=1000*d)continue;
        auto &p=write(x,y);condition(p);
        float h=out*f/area;
        // Symmetric lay / lift / lay split for simultaneous exchange.
        Binder b=ink.state;
        p.add(ink.k,h*.5f,b.body,b.cure,b);
        float pull=p.film.h*(-expm1f(-grab*dose*f/area/(1+p.body)));
        pool.receive(p.film.k,pull*area,p.film.state);p.film.h-=pull;
        p.add(ink.k,h*.5f,b.body,b.cure,b);
        used+=h*area;
        relief(x,y,h-pull);
        p.pressure+=force*f/area;
        p.tx-=reaction.x*f/area;p.ty-=reaction.y*f/area;
        loaded.add(x,y);
    }
    ink.h=max(0.f,ink.h-used);ink.receive(pool.k,pool.h,pool.state);
    spent+=used;taken+=pool.h;
}
// Resolve the substrate under a column separately from its local depth.
float solidZ(int x,int y,const Cloth &cloth)const{
    float u=(x+.5f)/density,v=(y+.5f)/density;
    float base=triangleHeight(u*4,v*4,Weave::n,[&](int i){
        auto &a=mesh.nodes[i];return a.base-a.dent;
    });
    return base+cloth.at(u,v);
}
// Integrate vertical shear rate through the film. The upper plug can
// translate when the lower part yields. Stress in Pa, output in board units/s.
float velocity(Binder b,float h,float traction,float gradient)const{
    float sum=0;
    int n=abs(h*gradient)>2*b.yieldPa()?6:2;
    for(int j=0;j<n;j++){
        float z=(j+.5f)/n;
        sum+=z*b.rate(traction+gradient*h*z);
    }
    return h*sum/n;
}
void oilFace(int x,int y,int dx,int dy,const Cloth &cloth,const Medium &m,bool passive){
    int X=x+dx,Y=y+dy,d=density;
    if(min({x,y,X,Y})<0||max({x,y,X,Y})>=1000*d)return;
    OilCell *a=find(x,y),*b=find(X,Y);
    float ha=a?a->film.h:0,hb=b?b->film.h:0;
    if(ha+hb<1.e-6f||!m.fluid)return;
    float shear=0,grad=0,level=0;
    if(passive){
        // Two-column meniscus: the free-surface drop sets curvature
        // over a finite wetting length. A pair cannot overshoot equilibrium.
        float delta=solidZ(x,y,cloth)-solidZ(X,Y,cloth)+
            ((a?a->depth():0)-(b?b->depth():0))*units::height;
        float scale=units::mm*.001f;
        float smoothing=.45f;
        float pressure=1420*units::gravity*scale+units::sigma/(smoothing*smoothing*scale);
        grad=d*delta*pressure;
        level=.24f*abs(delta)/units::height;
    }else{
        auto t=[&](OilCell *p){return p?(dx?p->tx:p->ty):0.f;};
        // Load is shared with the solid yarns. Only the mobile fraction
        // drives the film, the remainder is supported by the weave.
        float frac=.09f*sat((ha+hb)*.8f);
        shear=.5f*frac*units::pascal*(t(a)+t(b));
        grad=.45f*frac*d*units::pascal*((a?a->pressure:0)-(b?b->pressure:0));
    }
    float h=.5f*(ha+hb)*units::height;
    bool left=shear+.667f*h*grad>0;
    auto src=left?a:b;
    if(!src||src->film.h<=1.e-6f)return;
    auto state=src->film.state;
    if(abs(shear)+abs(h*grad)<state.yieldPa())return;
    float v=velocity(state,h,shear,grad);
    if((v>0)!=left)return;
    float sec=passive?.04f:dt;
    float f=min(.115f,m.fluid*abs(v)*sec*d);
    if(f*src->film.h<1.e-7f)return;
    // Splitting a coarse page may invalidate both pointers above.
    auto &from=write(left?x:X,left?y:Y);
    auto &to=write(left?X:x,left?Y:y);
    condition(from);condition(to);
    float amount=from.film.h*f;
    if(passive)amount=min(amount,level);
    state=from.film.state;
    to.add(from.film.k,amount,state.body,state.cure,state);
    from.film.h-=amount;
    relief(x,y,left?-amount:amount);relief(X,Y,left?amount:-amount);
    flow+=amount/(d*d);
    if(dx)drift+=(left?amount:-amount)/(d*d*d);
}
