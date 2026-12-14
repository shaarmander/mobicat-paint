    #include "contact.h"
#ifdef CANVAS_3B
    #include "rod.h"
    #include "oil-brush.h"
#endif
    void simulate(const vector<V>& path,float width,float length,Settings s,V color,float alpha){
        const bool timed=gesture.ms>0;
        const float startTime=clock;
        const double initialNet=spent-taken;
        float span=max(width,1.f);
        int count=forced?forced:clamp(int(2.28f*span)+4,12,2400);
        bool pad=tool&&tool->pad(),built=tool&&!pad&&!tool->shape.empty();
        if(tool)count=pad?tool->cells.size():tool->bundle.size();
        if(!pad)maxFibers=max(maxFibers,count);
        vector<Hair> fresh(tool?0:count);
        vector<Hair> &hairs=tool?tool->bundle:fresh;
        const bool motor=timed && arm.mode;
        float memory=tool && tool->used ? expf(-max(0.f,clock-tool->parked)/(.07f+.12f*s.flex)) : 0;
        Grid grid(count);
        float L=max(6.f,.75f*span+3.5f);
        if(built)L=tool->reach;
        float maxPush=.123f*L;
        if(built)maxPush=L*(.11f+.81f*headSpec(tool->shape).crown);
        float phi=s.roll*.017453293f,cr=cosf(phi),sr=sinf(phi);
        float incline=.30f+.46f*s.tilt;
        float lean=sinf(incline),vertical=cosf(incline);
        float charge=s.load*scale*(130+span/scale*.57f)*alpha*2.28f*span/count;
        if(!tool)for(int q=0;q<count;q++){
            Hair &b=hairs[q];
            b.u=2*(q+.5f+.36f*noise())/count-1;
            b.v=noise()*sqrtf(1-b.u*b.u);
            float crown=.79f*b.u*b.u+.13f*b.v*b.v;
            b.rest=(L-maxPush*(crown+.047f*noise()))/N;
            b.stiff=1+.28f*noise();
            b.grip=(1+.21f*noise())*(noise()>.91f?.5f:1);
            float v=6*noise()+4*sinf(q*.27f);
            V k=pigment(color+V{v,.85f*v,.71f*v});
            float initial=b.initial=b.stock=charge*(1+.25f*noise());
            input+=initial;
            for(int j=N;j>0;j--){
                float cap=j==N?6*scale:initial*.045f;
                float h=min(cap,initial);
                b.paintAt[j].receive(k,h);
                initial-=h;
            }
            b.paintAt[0].receive(k,initial);
        }
        float duration=tempo*(1.14f+min(6.f,length/scale/84))*(1+.13f*noise());
        // Resample the motion. The score supplies intended width. Convert that
        // to ferrule travel via the parabolic cut of the brush.
        vector<float> arc(path.size());
        for(size_t k=1;k<path.size();k++)arc[k]=arc[k-1]+(path[k]-path[k-1]).length();
        int ticks=max(12,int(length/min(2.45f,.85f+.019f*span))+1);
        if(!poses.empty())ticks=40*(poses.size()-1);
        if(timed)ticks=gesture.ms;
        float ds=length/ticks;
        V direction=timed?V{1,0,0}:path[1]-path[0];direction.z=0;
        direction=direction/max(.0001f,direction.length());
        int at=1;
        float smooth=.5f;
        V lastHandle;
        for(int k=0;k<=ticks;k++){
#ifdef CANVAS_3B
            if(k){cloth.step();detail.step(cloth,medium);}
#endif
            V normal,axis,handle;
            Gesture::Key key{};
            if(timed){
                // A 1 kHz clock independent of path length and playback speed.
                clock=startTime+k*.001f;
                float t=float(k)/ticks;
                key=gesture.sample(motor?ticks*(.52f*t+.48f*Arm::ease(t)):k);
                if(motor){
                    bool init=!arm.ready;
                    float drag=paint.drag;
#ifdef CANVAS_3B
                    drag=detail.gripDrag;
#endif
                    arm.drive({key.x,key.y,0},gesture.diameter,drag,false);
                    arm.orient(key,init);
                    key.x=arm.tip().x;key.y=arm.tip().y;
                    key.push*=1-.045f*arm.load;
                }
                constexpr float rad=.01745329252f;
                float yaw=key.yaw*rad, tilt=key.tilt*rad;
                cr=cosf(key.roll*rad);sr=sinf(key.roll*rad);
                direction={cosf(yaw),sinf(yaw),0};
                normal={-direction.y,direction.x,0};
                axis=direction*(-sinf(tilt))+V{0,0,-cosf(tilt)};
                // XY describes the unbent tip. Pressure commands ferrule depth.
                float depth=key.push*1.25f-.14f;
                handle=V{key.x*scale,key.y*scale,-depth*maxPush}-axis*L;
#ifdef CANVAS_3B
                handle.z+=liftMM/units::mm*Arm::ease(sat(1-key.push/.14f));
#endif
                ds=k?(handle-lastHandle).norm():0;
            }else{
                float travel=k*ds;
                while(at+1<int(path.size())&&arc[at]<travel)at++;
                V p=mix(path[at-1],path[at],sat((travel-arc[at-1])/max(.00001f,arc[at]-arc[at-1])));
                V tangent=path[min(at+3,int(path.size()-1))]-path[max(0,at-3)];
                tangent.z=0;tangent=tangent/max(.0001f,tangent.length());
                direction=mix(direction,tangent,1/(1+.051f*span*s.flex/ds));
                if(direction.length()<.0001f)direction={1,0,0};
                direction=direction/direction.length();
                normal={-direction.y,direction.x,0};
                float fade=sat(min(travel,length-travel)/max(.01f,medium.lift*min(length*.22f,.22f*span)));
                float ratio=sat(p.z/span);
                float plunge=clamp((.068f+.932f*ratio*ratio)*s.pressure,0.f,1.36f);
                float target=-.065f+(plunge+.065f)*fade;
                smooth=k?smooth+.63f*(target-smooth):target;
                axis=direction*(-lean)+V{0,0,-vertical};
                handle=V{p.x,p.y,0}-axis*L+V{0,0,-maxPush*smooth};
                if(!poses.empty()){
                    // Equal-duration handle keys, in canvas coordinates and degrees.
                    int seg=min(k/40,int(poses.size())-2);
                    float t=(k-seg*40)/40.f;
                    auto key=[&](int i){return poses[clamp(i,0,int(poses.size()-1))];};
                    auto a=key(seg-1),b=key(seg),c=key(seg+1),d=key(seg+2);
                    auto spline=[&](auto p0,auto p1,auto p2,auto p3){
                        float u=t*t,v=u*t;
                        return p0*(-.5f*t+u-.5f*v)+p1*(1.f-2.5f*u+1.5f*v)+
                            p2*(.5f*t+2.f*u-1.5f*v)+p3*(.5f*v-.5f*u);
                    };
                    constexpr float R=.01745329252f;
                    handle=spline(a.root,b.root,c.root,d.root);
                    float yaw=R*spline(a.yaw,b.yaw,c.yaw,d.yaw);
                    float tilt=R*spline(a.tilt,b.tilt,c.tilt,d.tilt);
                    float roll=R*spline(a.roll,b.roll,c.roll,d.roll);
                    sr=sinf(roll);cr=cosf(roll);
                    direction={cosf(yaw),sinf(yaw),0};normal={-direction.y,direction.x,0};
                    axis=direction*(-sinf(tilt))+V{0,0,-cosf(tilt)};
                    ds=max(.4f,(handle-lastHandle).norm());
                    if(handle.z<L*.31f)throw runtime_error("ferrule through board");
                }
            }
            V delta=k?handle-lastHandle:V{};
            lastHandle=handle;
#ifndef CANVAS_3B
            float coupling=.90f-.13f*sat(s.flex);
            float reach=clamp(span*2.9f/sqrtf(count*9.f),.65f,3.f);
            if(!pad&&k>0&&k%4==1)hashLinks+=grid.rebuild(hairs,reach);
#endif
            if(!pad)for(int q=0;q<count;q++)for(int j=1;j<=N;j++)hairs[q].old[j]=hairs[q].x[j];
            int active=0;
#ifdef CANVAS_3B
            if(detail.sub)active=oilRods(hairs,handle,axis,normal*cr+direction*sr,direction*cr-normal*sr,span,s,alpha,k,memory);
            else active=rods(hairs,handle,direction,normal,axis,cr,sr,span,s,alpha,delta,k,memory);
#else
            if(pad){
                if(k>0)active=touchPad(*tool,key,direction,normal,cr,sr,span,delta,alpha);
            }else for(int q=0;q<count;q++){
                Hair &b=hairs[q];
                float lateral=.48f*span*b.u,fore=(built?.48f:.10f)*span*b.v;
                float side=lateral*cr-fore*sr;
                V root=handle+normal*side+direction*(lateral*sr+fore*cr);
                // Free bristles fan outward slightly at the clamp.
                V shaft=axis+normal*(b.u*.064f);
                if(built){
                    V across=normal*cr+direction*sr,forward=direction*cr-normal*sr;
                    shaft=axis+across*b.slant+forward*b.rake;
                    b.restBend=across*(b.curve*b.rest*2/N);
                }
                shaft=shaft/shaft.norm();
                if(!k){
                    // Transport residual bend and velocity into the next brush pose.
                    V oldRoot=b.x[0],oldStep=b.x[1]-oldRoot;
                    float angle=tool?atan2f(direction.y,direction.x)-tool->heading:0;
                    auto carry=[&](V p){
                        return V{p.x*cosf(angle)-p.y*sinf(angle),p.y*cosf(angle)+p.x*sinf(angle),p.z}*memory;
                    };
                    for(int j=0;j<=N;j++){
                        V bend=carry(b.x[j]-oldRoot-oldStep*j);
                        b.x[j]=root+shaft*(b.rest*j)+bend+b.restBend*(j*(j-1)*.5f*(1-memory));
                        b.velocity[j]=carry(b.velocity[j]);
                    }
                    settleLinks(b,direction);
                    continue;
                }
                b.x[0]=root;b.x[1]=root+shaft*b.rest;
                float surface[N+1]={},load[N+1]={},where[N+1]={};
                for(int j=2;j<=N;j++){
                    V rest=root+shaft*(b.rest*j)+b.restBend*(j*(j-1)*.5f);
                    V proposal=b.x[j]+delta*coupling+b.velocity[j]*.47f;
                    b.x[j]=mix(proposal,rest,.14f/(.45f+s.flex));
                    surface[j]=surfaceAt(b.x[j])+b.radius(j,scale);
                }
                if(b.mate>=0){
                    Hair &other=hairs[b.mate];
                    V gap=other.old[N]-b.old[N];float dist=gap.norm();
                    if(dist>1e-5f && dist<reach*1.28f){
                        float wet=sat((b.paintAt[N].h+other.paintAt[N].h)/(5*scale));
                        float gain=dist<.17f*reach?.21f:.14f*wet*medium.cohesion;
                        b.x[N]=b.x[N]+gap*(gain*(dist-.17f*reach)/dist);
                    }
                }
                project(b,s.flex,surface,load);
                for(int j=2;j<=N;j++){
                    float h=surfaceAt(b.x[j])+b.radius(j,scale);
                    if(b.x[j].z<h){load[j]+=h-b.x[j].z;b.x[j].z=h;}
                    V move=b.x[j]-b.old[j];
                    if(load[j]>0){
                        float slip=move.length();
                        // Stick below a static limit; otherwise apply bounded sliding friction.
                        float limit=min(.75f*ds,paint.drag*load[j]);
                        float amount=slip<=limit?1.f:.63f*limit/max(.0001f,slip);
                        b.x[j].x-=move.x*amount;b.x[j].y-=move.y*amount;
                        b.x[j].z=max(b.x[j].z,surfaceAt(b.x[j])+b.radius(j,scale));
                    }
                    where[j]=1;
                    V parent=b.x[j-1];
                    b.x[j]=fitLink(parent,b.x[j],direction,b.rest,b.radius(j-1,scale),
                                   b.radius(j,scale),load[j],where[j]);
                    V point=mix(parent,b.x[j],where[j]);
                    float radius=b.radius(j-1,scale)*(1-where[j])+b.radius(j,scale)*where[j];
                    if(load[j]>0 && point.z>surfaceAt(point)+radius+.09f*scale)load[j]=0;
                    b.velocity[j]=(b.x[j]-b.old[j])-delta*coupling;
                    float strain=fabsf((b.x[j]-b.x[j-1]).norm()/b.rest-1);
                    maxStrain=max(maxStrain,strain);
                }
                bool on=false;
                for(int j=2;j<=N;j++)if(load[j]>0){
                    ++collisions;on=true;
                    // The normal multiplier, rather than an XY mask, gates contact.
                    float force=1-expf(-load[j]/(.021f*L));
                    float strength=alpha*(span/count)*2.50f*force*b.grip;
                    V old=mix(b.old[j-1],b.old[j],where[j]);
                    V move=mix(b.x[j-1],b.x[j],where[j])-old;
                    float swept=min(1.45f*ds,move.length());
                    // Sliding transfer plus pressure-dependent contact over time.
                    // One step = 1 ms, with a reference wicking rate in board units/s.
                    float sweep=timed ? .22f*swept+.78f*640.f*scale*.001f : max(.22f,swept);
                    int samples=1+int(move.length()/.87f);
                    int sx=roundf(normal.x*(side<0?-1:1)),sy=roundf(normal.y*(side<0?-1:1));
                    for(int m=1;m<=samples;m++){
                        V hit=old+move*(float(m)/samples);
                        int branches=(b.split>0&&j==N)?2:1;
                        for(int fork=0;fork<branches;fork++){
                            V lobe=hit+normal*(branches==1?0:(fork?1:-1)*b.split*scale);
                            int x=floorf(lobe.x),y=floorf(lobe.y);
                            float fx=lobe.x-x,fy=lobe.y-y;
                            float a=strength*sweep/(samples*branches);
                            Film &tip=b.paintAt[j];
                            float satn=sat(b.stock/(.33f*b.initial+.0001f));
                            float before=tip.h;
                            contact(tip,satn,x,y,a*(1-fx)*(1-fy),sx,sy,s);
                            contact(tip,satn,x+1,y,a*fx*(1-fy),sx,sy,s);
                            contact(tip,satn,x,y+1,a*(1-fx)*fy,sx,sy,s);
                            contact(tip,satn,x+1,y+1,a*fx*fy,sx,sy,s);
                            b.stock+=tip.h-before;
                        }
                    }
                }
                if(on)active++;
                // Finite, segment-by-segment capillary refill from the root.
                for(int j=N;j>0;j--){
                    Film &src=b.paintAt[j-1],&dst=b.paintAt[j];
                    float cap=j==N?6*scale:b.initial*.045f;
                    float feed=min(src.h,.68f*b.wick*max(0.f,cap-dst.h));
                    dst.receive(src.k,feed);src.h-=feed;
                }
            }
            // Ink placed by later fibers can raise the surface underneath
            // earlier ones. Resolve once more without adding a second dose.
            if(active && !pad)for(auto &b:hairs){
                settleLinks(b,direction);
                for(int j=2;j<=N;j++)b.velocity[j]=(b.x[j]-b.old[j])-delta*coupling;
            }
#endif
            if(motor)arm.load+=.12f*(active/float(count)-arm.load);
            steps++;
            if(timed && meter)
                printf("%d,%s,%d,%.4f,%.4f,%.5f,%.4f,%.4f,%.4f,%d,%d,%.6f,%.3f\n",
                    number,gesture.name.c_str(),k,key.x,key.y,key.push,key.yaw,key.tilt,key.roll,
                    active,count,spent-taken-initialNet,1000*ds/scale);
            if(record&&(timed||!poses.empty())&&k%2==0){
                render();
                float info[]={float(w),float(count),float(active),float(k),float(ticks),span,
                    handle.x,handle.y,handle.z,axis.x,axis.y,axis.z,cr,sr};
                fwrite(info,sizeof(float),14,stdout);
                for(auto &b:hairs){
                    fwrite(b.x,sizeof(V),N+1,stdout);
                    V col=visible(b.paintAt[N].k);
                    fwrite(&col,sizeof(V),1,stdout);
                }
                fwrite(bytes.data(),1,bytes.size(),stdout);
            }
            if(trace){
                printf("%d %d %d %d %d %.5f %.5f %.5f\n",number,k,ticks,count,active,handle.x,handle.y,handle.z);
                for(auto &b:hairs){
                    for(auto &x:b.x)printf("%.3f %.3f %.3f ",x.x,x.y,x.z);
                    printf("\n");
                }
            }
            if(timed){
                if(cinema)shot={1,active,span,cr,sr,key.push,handle,axis};
                if(k)advanceVideo(1);
            }else{
                elapsed=float(elapsed)+duration/(ticks+1);
                if(elapsed>=1){show();elapsed-=1;}
            }
            if(motor)logMotion(false,k,active,count);
        }
        if(tool){
            tool->ageTo(clock);
            tool->used=true;tool->parked=clock;
            tool->heading=atan2f(direction.y,direction.x);
        }else for(auto &b:hairs)for(auto &f:b.paintAt)remaining+=f.h;
    }
