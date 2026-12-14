// The blade has an elastic edge. Cloth and foam have an array of compressible
// surface elements. All three retain their own finite films between contacts.
void makePad(Tool &t,float span){
    bool knife=t.shape=="knife",rag=t.shape=="rag";
    if(t.material!=(knife?"steel":rag?"cotton":"foam"))
        throw runtime_error("expected knife steel, rag cotton or sponge foam");
    int nx=clamp(int(1.4f*span),10,3200),ny=knife?1:clamp(int(.58f*span),6,320);
    if(!knife)nx=min(nx,480);
    for(int y=0;y<ny;y++)for(int x=0;x<nx;x++){
        float u=2*(x+.5f)/nx-1,v=2*(y+.5f)/ny-1;
        if(!knife&&!rag){u+=.84f*noise()/nx;v+=.84f*noise()/ny;}
        float r=u*u+v*v;
        if(!knife && r>1+.075f*noise())continue;
        float relief=0;
        if(!knife){
            float fold=sinf(19*u+4*sinf(5*v));
            float pore=cosf(19*u+4*sinf(15*v+6*u))*sinf(24*v+5*cosf(13*u+v));
            relief=(rag?.23f+.16f*fold:.33f+.35f*pore)+.24f*r+.18f*noise();
            if(!rag && noise()>.57f)relief+=.78f;
        }
        float cap=knife?span/nx*scale*540:span*span/(nx*ny)*(rag?3.4f:2.2f);
        t.cells.push_back({u,v,max(0.f,relief),cap,0,{}});
    }
}
void servicePad(Tool &t,string cmd,string col,float f){
    V k; Film pool;
    if(cmd=="rinse"){removed+=t.residue;t.residue=0;}
    if(cmd=="dip")k=pigment(rgb(col));
    if(cmd=="stir")for(auto &p:t.cells)pool.receive(p.film.k,p.film.h);
    for(auto &p:t.cells){
        auto &a=p.film;
        if(cmd=="dip"){
            float dose=min(p.capacity*f,max(0.f,3*p.capacity-a.h));
            a.receive(k,dose);input+=dose;
        }else if(cmd=="stir")a.k=mix(a.k,pool.k,f);
        else{removed+=a.h*f;a.h*=1-f;}
    }
}
int touchPad(Tool &t,Gesture::Key key,V dir,V normal,float cr,float sr,
             float span,V delta,float alpha){
    bool knife=t.shape=="knife", rag=t.shape=="rag";
    V along=normal*cr+dir*sr,cross=dir*cr-normal*sr;
    V center={key.x*scale,key.y*scale,0};
    float travel=delta.length();
    int n=knife?max(1,int(1+travel/.8f)):1,active=0;
    int sx=roundf(dir.x),sy=roundf(dir.y);
    float angle=sinf(key.tilt*.017453293f);
    for(auto &c:t.cells){
        V pt=center+along*(span*.5f*c.u)+cross*(span*.32f*c.v);
        bool hit=false;
        for(int j=1;j<=n;j++){
            V p=pt-delta*(1-j/float(n));
            int x=floorf(p.x),y=floorf(p.y);
            if(x<0||x>=w||y<0||y>=w)continue;
            Pixel &a=board[y*w+x];
            float push=key.push*1.22f-.12f;
            float stress=push-c.recess+min(.15f,.035f*a.top())-angle*c.v*.22f;
            if(knife){
                // Local elastic recovery and more compliance at free corners.
                float target=max(stress,0.f)*(.12f+.31f*c.u*c.u);
                c.deflection+=(target-c.deflection)*(.23f/n);
                stress-=c.deflection;
            }
            if(push<=0||stress<=0||alpha==0)continue;
            hit=true;collisions++;age(a);
            if(a.mark!=number){a.mark=number;a.contact=0;}
            float load=sat(stress)*alpha*(knife?(.14f+travel)/n:1.f);
            a.contact+=load;dab.add(x,y);box.add(x,y);
            Film &wet=a.surface,&store=c.film;
            float room=sat(1-store.h/(3*c.capacity));
            float uptake=(knife?.27f+angle*.87f:rag?.35f:.048f)*load*room;
            float liftedWet=min(3*c.capacity*room,wet.h*sat(uptake));
            store.receive(wet.k,liftedWet);wet.h-=liftedWet;taken+=liftedWet;
            int X=x+sx,Y=y+sy;
            if(knife && X>=0&&Y>=0&&X<w&&Y<w){
                Pixel &b=board[Y*w+X];age(b);
                float q=wet.h*sat(.88f*load);
                wet.h-=q;b.surface.receive(wet.k,q);pushed+=q;
            }
            float cap=knife?1.6f*(1-.79f*angle):rag?.10f:1.02f;
            float flow=knife?1.04f:rag?.011f:.18f;
            float give=min({store.h,max(0.f,cap-wet.h),flow*load*sat(store.h/(.28f*c.capacity))});
            wet.receive(store.k,give);store.h-=give;spent+=give;
        }
        active+=hit;
    }
    return active;
}
