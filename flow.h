// Finite-volume, dimensionless thin film. Split face updates exchange
// the same volume and pigment in both directions. No flux at the frame.
// Brush impulse is local at 1 kHz. Slower gravity/leveling runs at 25 Hz.
void face(int x,int y,int dx,int dy,const Cloth &cloth,const Medium &m,bool passive){
    if(sub)return oilFace(x,y,dx,dy,cloth,m,passive);
    int X=x+dx,Y=y+dy,d=density;
    if(min({x,y,X,Y})<0||max({x,y,X,Y})>=1000*d)return;
    OilCell *a=find(x,y),*b=find(X,Y);
    if((!a||!a->film.h)&&(!b||!b->film.h))return;
    if(a)a->age(ms);
    if(b)b->age(ms);
    float stress=0;
    if(passive){
        float ha=a?a->depth():0,hb=b?b->depth():0;
        V p={(x+.5f)/d,(y+.5f)/d,0},q={(X+.5f)/d,(Y+.5f)/d,0};
        float dh=mesh.at(p)-mesh.at(q)+cloth.at(p.x,p.y)-cloth.at(q.x,q.y);
        // Blend subvertex film variation into the shared free surface.
        stress=.056f*d*(dh+.032f*(ha-hb));
    }else{
        auto shear=[&](OilCell* c){return c?(dx?c->tx:c->ty):0.f;};
        float dp=(a?a->pressure:0)-(b?b->pressure:0);
        float h=min(1.f,.5f*((a?a->film.h:0)+(b?b->film.h:0)));
        stress=.24f*(shear(a)+shear(b))+.032f*h*d*dp;
    }
    if(!stress)return;
    bool left=stress>0;
    OilCell *src=left?a:b;
    if(!src||src->film.h<=1.e-7f)return;
    Rheology r(src->body,src->cure,m);
    float rate=fabsf(r.rate(stress));
    if(rate<=0)return;
    float dt=passive?.040f:.001f;
    float fraction=min(.115f,dt*m.fluid*d*rate*min(1.f,src->film.h));
    float h=src->film.h*fraction;
    if(h<1.e-7f)return;
    auto &from=write(left?x:X,left?y:Y);
    auto &to=write(left?X:x,left?Y:y);
    to.age(ms);to.add(from.film.k,h,from.body,from.cure);
    from.film.h-=h;
    relief(x,y,left?-h:h);relief(X,Y,left?h:-h);
    flow+=h/(d*d);
    if(dx)drift+=(left?h:-h)/(d*d*d);
}
void transport(const Cloth &cloth,const Medium &m){
    if(loaded.r<0)return;
    // Alternate upwind sweep order to avoid a persistent preferred axis.
    int l=max(0,loaded.l),r=min(1000*density-1,loaded.r);
    int u=max(0,loaded.u),b=min(1000*density-1,loaded.d);
    for(int j=u;j<=b;j++)for(int i=l;i<=r;i++){
        int x=ms&1?i:l+r-i,y=ms&2?j:u+b-j;
        if(auto p=find(x,y);p&&p->pressure){
            if(sub&&p->film.h>0){
                float stress=units::pascal*.09f*sqrtf(p->tx*p->tx+p->ty*p->ty);
                auto &binder=p->film.state;
                binder.shear(min(9000.f,binder.rate(stress)),dt);
                minStructure=min(minStructure,binder.structure);
            }
            face(x,y,1,0,cloth,m,false);face(x,y,0,1,cloth,m,false);
            auto left=find(x-1,y),above=find(x,y-1);
            if(!left||!left->pressure)face(x-1,y,1,0,cloth,m,false);
            if(!above||!above->pressure)face(x,y-1,0,1,cloth,m,false);
        }
    }
    for(int y=u;y<=b;y++)for(int x=l;x<=r;x++)
        if(auto p=find(x,y))p->pressure=p->tx=p->ty=0;
    loaded=Box{};
}
void step(const Cloth &cloth,const Medium &m){
    ++ms;mesh.recover();
    normal=drag=contactX=slide=0;
    if(ms%40)return;
    vector<int> ids;
    for(auto &t:tiles)ids.push_back(t.first);
    if((ms/40)&1)reverse(ids.begin(),ids.end());
    for(int id:ids){
        int l=(id%1024)*32,t=(id/1024)*32;
        for(int j=0;j<1024;j++){
            int k=(ms/40)&1?1023-j:j;
            int x=l+k%32,y=t+k/32;
            face(x,y,1,0,cloth,m,true);face(x,y,0,1,cloth,m,true);
            if(x==l&&!find(x-1,y))face(x-1,y,1,0,cloth,m,true);
            if(y==t&&!find(x,y-1))face(x,y-1,0,1,cloth,m,true);
        }
        // Refresh optical wetness even if no paint is in motion.
        if(ms%1000==0&&!lookup[id]->dirty){changed.push_back(id);lookup[id]->dirty=true;}
    }
}
