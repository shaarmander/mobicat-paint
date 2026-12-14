// Multirate coupling: the score, membrane and slow aging clock run at
// 1 kHz. Integrate the rods, contact, exchange and active flow at 1–4 kHz.
FiberContacts bundleContact;
Menisci bridges;
LocalOil liquid;
vector<Elastic> rods3;
V lastAxis,lastAcross,lastForward,previousRoot;
float liftMM=0;
float maxTwist=0,maxBend=0;
long long multi=0;
int oilRods(vector<Hair> &hairs,V handle,V axis,V across,V forward,float span,
            Settings s,float alpha,int tick,float memory){
    int div=detail.sub,active=0;
    float dt=detail.dt=.001f/div;
    if(!tick){
        rods3.resize(hairs.size());
        previousRoot=handle;lastAxis=axis;lastAcross=across;lastForward=forward;
        for(auto &b:hairs){
            b.nearLink=0;
            for(int j=0;j<=N;j++){
                b.turn[j]=b.turn[j]*memory;b.angular[j]=b.angular[j]*memory;
                b.friction[j]={};b.preload[j]=0;
            }
        }
    }
    for(int pass=1;pass<=(tick?div:1);pass++){
        float t=float(pass)/div;
        V root=mix(previousRoot,handle,t),T=unit3(mix(lastAxis,axis,t));
        V U=unit3(mix(lastAcross,across,t)),F=unit3(mix(lastForward,forward,t));
        float spin=dot3(cross3(lastAcross,across),T)*1000;
        active=0;
        for(int i=0;i<int(hairs.size());i++){
            Hair &b=hairs[i];
            for(int j=0;j<=N;j++)b.old[j]=b.x[j];
            auto &rod=rods3[i];
            rod.init(b,root,U,F,T,span,s.flex);
            rod.shape(b);
        }
        if(tick)bundleContact.solve(hairs,dt,medium.cohesion);
        for(int i=0;i<int(hairs.size());i++){
            auto &b=hairs[i];auto &rod=rods3[i];
            if(tick)rod.evolve(b,bundleContact.forces[i],dt,spin);
            rod.constrain(b,[&](V p){return surfaceAt(p);},dt);
            settleLinks(b,F);
            float weights[N+1]={},sum=0,maxWeight=0;
            int leading=0,links=0;
            for(int j=2;j<=N;j++){
                float sep=b.x[j].z-b.radius(j,1)-surfaceAt(b.x[j]);
                float w=sat(1-sep/.124f);
                w=w*w*(.6f+.4f*j/N);
                weights[j]=w;sum+=w;
                if(w>.05f)links++;
                if(w>maxWeight){maxWeight=w;leading=j;}
                maxTwist=max(maxTwist,abs(b.turn[j-1].z));
                maxBend=max(maxBend,b.turn[j-1].length());
            }
            if(!tick)continue;
            float push=sqrtf(rod.strain/max(1.f,b.rest*N));
            float load=push/(1+.61f*push)*sat(sum*1.8f);
            if(load<.0001f||!leading){
                if(b.nearLink){
                    if(liquid.enabled)liquid.begin(i,b,detail,cloth,taken);
                    else bridges.begin(i,b,detail,cloth,taken);
                }
                b.nearLink=0;
                for(auto &v:b.friction)v={};
            }else{
                active++;collisions++;multi+=links>1;b.nearLink=leading;b.nearLoad=load;
                for(int j=2;j<=N;j++){
                    float force=load*weights[j]/sum;
                    if(force<1.e-7f){b.friction[j]={};continue;}
                    V p=b.x[j],old=b.old[j];
                    V slip=p-old;slip.z=0;
                    float distance=slip.length();
                    auto ground=detail.sample(p);
                    V &f=b.friction[j];
                    // Friction has a spring displacement and a distinct rate term.
                    ground.react(slip,f,force,medium,dt);
                    f=bound3(f,force*1.1f);
                    float mu=f.length();
                    detail.normal+=force/div;detail.drag+=mu/div;
                    detail.impulse+=force*dt;detail.tangentImpulse+=mu*dt;
                    detail.contactX+=p.x*force/div;detail.slide+=distance;
                    cloth.press(p,.015f*force/div);detail.mesh.compress(p,force/div);
                    Film &ink=b.paintAt[j];
                    float before=ink.h;
                    float dose=alpha*b.grip*span/hairs.size()*force*(55*dt+.92f*distance);
                    int steps=1+int(distance/.18f);
                    for(int k=0;k<steps;k++){
                        V center=mix(old,p,(k+.5f)/steps);
                        detail.paintPatch(center,b.radius(j,1),dose/steps,ink,s.pickup*paint.pickup,
                                          f/steps,force/steps,spent,taken);
                    }
                    b.stock+=ink.h-before;
                }
            }
            for(int j=N;j>0;j--){
                Film &src=b.paintAt[j-1],&dst=b.paintAt[j];
                float cap=j==N?6:b.initial*.045f;
                float feed=min(src.h,-expm1f(-1100*dt*b.wick)*max(0.f,cap-dst.h));
                dst.receive(src.k,feed,src.state);src.h-=feed;
            }
        }
        detail.transport(cloth,medium);
        if(tick&&liquid.enabled)liquid.advance(hairs,detail,cloth,dt,spent,taken,tick==gesture.ms&&pass==div);
        else if(tick)bridges.advance(hairs,detail,cloth,dt,spent,taken,tick==gesture.ms&&pass==div);
        for(auto &b:hairs){
            settleLinks(b,F);
            for(int j=1;j<=N;j++)
                maxStrain=max(maxStrain,abs((b.x[j]-b.x[j-1]).norm()/b.rest-1));
        }
    }
    previousRoot=handle;lastAxis=axis;lastAcross=across;lastForward=forward;
    detail.gripDrag=detail.normal>0?min(1.5f,detail.drag/detail.normal):0;
    hashLinks=bundleContact.pairs;
    return active;
}
void oilReport()const{
    if(liquid.enabled)fprintf(stderr,"LOCAL packets=%d peak=%d steps=%d overlap_pairs=%lld low_angle=%.4g high_angle=%.4g input=%.8g brush=%.8g film=%.8g residual=%.8g\n",
        liquid.formed,liquid.peak,liquid.substeps,liquid.crossPairs,liquid.loAngle,liquid.hiAngle,
        liquid.withdrawn,liquid.returned,liquid.deposited,liquid.volume());
    double mass=0;
    for(auto &tile:detail.tiles)for(auto &c:tile.second.cells)
        mass+=(c.film.h*units::density(c.film.state.solid)+c.bound.h*units::density(c.bound.state.solid))
             *tile.second.skip*tile.second.skip;
    fprintf(stderr,"OIL hz=%d d=%d deposited_uL=%.9g pickup_uL=%.9g normal_mNs=%.9g drag_mNs=%.9g film_mg=%.9g pairs=%lld swept=%lld clumps=%lld multi=%lld twist=%.6g bend=%.6g refined=%d structure=%.6g formed=%d %s=%d %s=%.6g\n",
        detail.sub*1000,detail.density,spent*units::microliter,taken*units::microliter,detail.impulse,
        detail.tangentImpulse,mass*units::microliter*.001/(detail.density*detail.density),
        bundleContact.pairs,bundleContact.sweeps,bundleContact.clumps,multi,maxTwist,maxBend,
        detail.refined,detail.minStructure,liquid.enabled?liquid.formed:bridges.formed,
        liquid.enabled?"span_losses":"breaks",liquid.enabled?liquid.spanLoss:bridges.torn,
        liquid.enabled?"max_height_mm":"length_mm",(liquid.enabled?liquid.maxGap:bridges.maxLength)*units::mm);
}
