// Planar, four-link right arm projected into the 1000-unit canvas.
// The end of the pinch link controls the nominal brush tip. Angles in radians.
struct Arm {
    static constexpr float pi=3.14159265f;
    static constexpr float lengths[]={820,718,148,80};
    V anchor{870,1280,0},joint[4],goal,slow,grip,deflection,gripRate;
    float q[4]{},dq[4]{},load=0,lag=0;
    float roll=0,tilt=0,yaw=0;
    bool ready=false;
    int mode=0; // 0 direct, 1 normal, 2 deliberately loose, 3 firm
    static float ease(float u){return u*u*u*(10+u*(-15+6*u));}
    static V dir(float a){return {cosf(a),sinf(a),0};}
    static float angle(V v){return atan2f(v.y,v.x);}
    static float wrap(float a){return remainderf(a,2*pi);}
    void drive(V target,float width,float drag,bool air){
        goal=target;
        if(!ready)slow=target;
        // Split fast transverse corrections into the small joints. Long reaches
        // are taken up by the shoulder and elbow as the slow reference catches up.
        slow=slow+(target-slow)*(air?.042f:.016f);
        V r=target-anchor;
        float radius=max(r.length(),.001f);
        float hint=ready?q[0]+q[1]:angle(r);
        V v=target-slow;
        float fine=(-v.x*sinf(hint)+v.y*cosf(hint));
        float share=1.f/(1+width/65);
        float ref[4];
        ref[2]=clamp(fine*(.0019f+.0021f*share),-.56f,.56f);
        ref[3]=clamp(fine*.006f*share,-.41f,.41f);
        // Reduce the articulated distal chain to one vector for the inverse solve.
        V distal=V{lengths[1],0,0}+dir(ref[2])*lengths[2]+dir(ref[2]+ref[3])*lengths[3];
        float a=lengths[0],b=distal.length();
        float bend=-acosf(clamp((radius*radius-a*a-b*b)/(2*a*b),-1.f,1.f));
        ref[0]=angle(r)-atan2f(b*sinf(bend),a+b*cosf(bend));
        ref[1]=bend-angle(distal);
        constexpr float rate[]={4,6,10,14},freq[]={64,75,100,128};
        constexpr float lo[]={-2.65f,-3.04f,-.7f,-.55f},hi[]={1.32f,.08f,.7f,.55f};
        float gain=mode==2?.58f:mode==3?1.55f:1.f;
        float theta=0;
        V p=anchor;
        for(int i=0;i<4;i++){
            float dest=clamp(ref[i],lo[i],hi[i]);
            if(!ready)q[i]=dest;
            // Unit-inertia joint with bounded torque, velocity and travel.
            float w=freq[i]*gain;
            float torque=w*w*(dest-q[i])-1.9f*w*dq[i];
            float cap=rate[i]*34*gain;
            dq[i]=clamp(dq[i]+.001f*clamp(torque,-cap,cap),-rate[i],rate[i]);
            q[i]=clamp(q[i]+.001f*dq[i],lo[i],hi[i]);
            if(q[i]==lo[i]||q[i]==hi[i])dq[i]=0;
            theta+=q[i];
            p=p+dir(theta)*lengths[i];
            joint[i]=p;
        }
        V motion=ready?p-grip:V{};
        grip=p;
        // Resist motion using the previous millisecond's bristle contact.
        if(air)load=0;
        V dragTarget=motion*(-drag*load*min(19.f,.14f*width+2)/(gain*(motion.length()+.05f)));
        gripRate=gripRate+((dragTarget-deflection)*.0225f-gripRate*.28f);
        deflection=deflection+gripRate;
        lag=(goal-tip()).length();
        ready=true;
    }
    V tip()const{return grip+deflection;}
    void orient(Gesture::Key &k,bool reset){
        if(reset){yaw=k.yaw;tilt=k.tilt;roll=k.roll;}
        float g=mode==2?.055f:mode==3?.18f:.11f;
        yaw+=g*remainderf(k.yaw-yaw,360);
        tilt+=g*(k.tilt-tilt);
        roll+=g*remainderf(k.roll-roll,360);
        k.yaw=yaw;k.tilt=tilt;k.roll=roll;
    }
};
