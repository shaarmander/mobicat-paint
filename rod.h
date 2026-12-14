// Reduced discrete elastic rods. Only the first tangent is fixed. Bending
// uses the integrated tapered cantilever mode, with a damped angular degree
// of freedom and an azimuth driven by drag and adjacent fibers.
int rods(vector<Hair>& hairs,V handle,V direction,V normal,V axis,float cr,float sr,
         float span,Settings s,float alpha,V /*delta*/,int tick,float memory){
    int active=0;
    const V across=normal*cr+direction*sr,forward=direction*cr-normal*sr;
    // Sweep neighbors by X at three sections of the tuft. Use last tick's
    // positions for both ends of a pair, applying equal and opposite forces.
    vector<V> lateral(hairs.size());
    if(tick){
        vector<int> order(hairs.size());
        for(int i=0;i<int(order.size());i++)order[i]=i;
        for(int j:{N/3,2*N/3,N}){
            sort(order.begin(),order.end(),[&](int a,int b){
                return hairs[a].old[j].x<hairs[b].old[j].x;
            });
            for(int i=0;i<int(order.size());i++){
                Hair &a=hairs[order[i]];
                for(int m=i+1;m<int(order.size());m++){
                    Hair &b=hairs[order[m]];
                    V v=b.old[j]-a.old[j];
                    if(v.x>2.5f)break;
                    float width=a.radius(j,1)+b.radius(j,1),dist=v.norm();
                    if(dist>1.5f*width||dist<1.e-5f)continue;
                    ++hashLinks;
                    float wet=sat(min(a.paintAt[N].h,b.paintAt[N].h));
                    float gain=dist<width?.09f:.04f*medium.cohesion*wet;
                    V f=v*(gain*(dist-width)/dist);
                    lateral[order[i]]=lateral[order[i]]+f;
                    lateral[order[m]]=lateral[order[m]]-f;
                }
            }
        }
    }
    for(int q=0;q<int(hairs.size());q++){
        Hair &b=hairs[q];
        V root=handle+(across*b.u+forward*b.v)*(.48f*span);
        V shaft=axis+across*b.slant+forward*b.rake;
        shaft=shaft/shaft.norm();
        float stiffness=b.stiff/(.45f+s.flex);
        if(!tick){b.angle*=memory;b.omega*=memory;}
        if(!tick)b.traction=b.spring={};
        V target=V{shaft.x,shaft.y,0}+b.traction*.47f
                 +lateral[q]+across*(.11f*b.u);
        if(target.length()<1.e-5f)target=direction*(-1);
        target=target/target.length();
        b.heading=tick?mix(b.heading,target,.075f):target;
        V bend=b.heading-shaft*(b.heading.x*shaft.x+b.heading.y*shaft.y);
        // Resolve the bend away from the support even during a reversal.
        if(bend.z<0) bend=bend*-1;
        bend=bend.norm()>1.e-6f?bend/bend.norm():normal;
        float freeAngle=b.angle;
        if(tick){
            float rate=clamp(.095f*sqrtf(stiffness*35/(b.rest*N)),.042f,.24f);
            b.omega=(1-1.5f*rate)*b.omega-rate*rate*b.angle;
            freeAngle=max(0.f,b.angle+b.omega);
        }
        auto shape=[&](float angle){
            b.x[0]=root;
            float lowest=1.e6f;
            for(int j=1;j<=N;j++){
                float u=b.mode[j-1];
                float a=angle*(u+.57f*min(.85f,b.traction.length())*u*(1-u));
                V tangent=shaft*cosf(a)+bend*sinf(a)+across*(b.curve*2*(j-1)/N);
                b.x[j]=b.x[j-1]+tangent*(b.rest/tangent.norm());
                if(j>1){
                    float gap=b.x[j].z-b.radius(j,1)-surfaceAt(b.x[j]);
                    lowest=min(lowest,gap);
                }
            }
            return lowest;
        };
        float gap=shape(freeAngle),a=freeAngle;
        if(gap<0){
            float low=freeAngle,high=2.4f;
            for(int i=0;i<12;i++){
                float mid=.5f*(low+high);
                if(shape(mid)<0)low=mid;else high=mid;
            }
            a=high;shape(a);
            b.omega=0;
        }
        b.angle=a;
        // Contact at triangle edges can be missed by testing only the nodes.
        // Preserve the link length while fitting the contact patch.
        float best=1.e6f;
        int hit=N;
        float where=1;
        for(int j=2;j<=N;j++){
            float constraint=0,t=1;
            b.x[j]=fitLink(b.x[j-1],b.x[j],direction,b.rest,b.radius(j-1,1),
                           b.radius(j,1),constraint,t);
            V point=mix(b.x[j-1],b.x[j],t);
            float sep=point.z-surfaceAt(point)-b.radius(j-1,1)*(1-t)-b.radius(j,1)*t;
            if(sep<best){best=sep;hit=j;where=t;}
            maxStrain=max(maxStrain,abs((b.x[j]-b.x[j-1]).norm()/b.rest-1));
        }
        if(tick && best<.018f && a>0){
            active++;collisions++;
            V p=mix(b.x[hit-1],b.x[hit],where);
            float support=stiffness*a*min(2.f,40.f/(b.rest*N));
            float force=support/(1+.55f*support);
            cloth.press(p,.015f*force);
            V old=mix(b.old[hit-1],b.old[hit],where);
            V slip=p-old;slip.z=0;
            float dist=slip.length();
            auto material=detail.sample(p);
            V reaction=material.react(slip,b.spring,force,medium);
            b.traction=mix(b.traction,reaction,.24f);
            detail.mesh.compress(p,force);
            detail.normal+=force;detail.drag+=reaction.length();
            detail.contactX+=p.x*force;detail.slide+=dist;
            float radius=b.radius(hit-1,1)*(1-where)+b.radius(hit,1)*where;
            int steps=1+int(dist/max(.05f,.62f*radius));
            // Integrate the contact sweep independently of the camera clock.
            float dose=alpha*b.grip*span/hairs.size()*force*(.055f+.92f*dist);
            Film &ink=b.paintAt[hit];
            float before=ink.h;
            for(int i=0;i<steps;i++){
                V pos=mix(old,p,(i+.5f)/steps);
                detail.transfer(pos,radius,dose/steps,ink,s.pickup*paint.pickup,
                                reaction/steps,force/steps,spent,taken);
            }
            b.stock+=ink.h-before;
        }else{
            b.spring={};b.traction=b.traction*.72f;
        }
        for(int j=N;j>0;j--){
            Film &src=b.paintAt[j-1],&dst=b.paintAt[j];
            float cap=j==N?6:b.initial*.045f;
            float feed=min(src.h,.68f*b.wick*max(0.f,cap-dst.h));
            dst.receive(src.k,feed);src.h-=feed;
        }
    }
    detail.transport(cloth,medium);
    detail.gripDrag=detail.normal>0?min(1.5f,detail.drag/detail.normal):0;
    for(auto &b:hairs)settleLinks(b,direction);
    return active;
}
