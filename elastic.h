#pragma once
// Inextensible discrete rod in material coordinates. The two bending
// coordinates and one torsional coordinate per hinge have independent
// stiffness, rate and memory. The clamp controls only the first edge.
struct Elastic {
    V root,T,U;
    V xaxis[N],yaxis[N],tangent[N];
    float compliance[N];
    float strain=0;
    void init(const Hair &b,V handle,V across,V forward,V axis,float span,float flex){
        root=handle+(across*b.u+forward*b.v)*(.48f*span);
        T=unit3(axis+across*b.slant+forward*b.rake);
        U=unit3(across-T*dot3(T,across));
        for(int j=1;j<N;j++)
            compliance[j]=(.45f+flex)/(8.f*max(.16f,b.stiff)*N*b.rest*(.11f+.89f*b.bend[j]));
    }
    void shape(Hair &b){
        V t=T,u=U;
        b.x[0]=root;
        b.x[1]=root+t*b.rest;
        for(int j=1;j<N;j++){
            V v=cross3(t,u);
            xaxis[j]=u;yaxis[j]=v;tangent[j]=t;
            V a=b.turn[j];
            V r=u*(a.x+2*b.curve/N)+v*a.y+t*a.z;
            // Cayley rotation preserves the transported cross section.
            float inv=1/(1+.25f*sq(r));
            auto spin=[&](V p){V q=cross3(r,p);return p+(q+cross3(r,q)*.5f)*inv;};
            t=unit3(spin(t));u=unit3(spin(u));
            b.x[j+1]=b.x[j]+t*b.rest;
        }
    }
    V local(int j,V moment)const{
        return {dot3(moment,xaxis[j]),dot3(moment,yaxis[j]),dot3(moment,tangent[j])};
    }
    void evolve(Hair &b,const FiberContacts::Forces &forces,float dt,float rollSpeed){
        V force=forces[N],moment;
        for(int j=N-1;j>=1;j--){
            V contact=b.friction[j+1];
            force=force+contact;
            moment=moment+cross3(b.x[j+1]-b.x[j],force);
            V target=local(j,moment)*compliance[j];
            target.z=target.z*1.6f-rollSpeed*.00014f;
            float hz=88.f+79.f*b.bend[j];
            float damp=2.1f+.12f*sat(b.paintAt[j].h);
            // Backward Euler in angular coordinates. External torque is
            // lagged by one sweep. Project normal constraints separately.
            V v=(b.angular[j]+(bound3(target,.27f)-b.turn[j])*(dt*hz*hz))/
                 (1+dt*hz*damp+dt*dt*hz*hz);
            b.angular[j]=bound3(v,18);
            b.turn[j]=bound3(b.turn[j]+b.angular[j]*dt,.31f);
            force=force+forces[j];
        }
    }
    template<class Surface>
    void constrain(Hair &b,Surface surface,float dt){
        // Unilateral normal projection in hinge space. Earlier joints
        // contribute according to moment arm and tapered compliance.
        for(int it=0;it<10;it++){
            shape(b);
            float depth=0;
            int k=0;
            for(int j=2;j<=N;j++){
                float h=surface(b.x[j])+b.radius(j,1)-b.x[j].z;
                if(h>depth){depth=h;k=j;}
            }
            if(depth<=.00002f)break;
            V grad[N];float den=0;
            for(int j=1;j<k;j++){
                V g=local(j,cross3(b.x[k]-b.x[j],{0,0,1}));
                g.z*=.24f;
                grad[j]=g;den+=sq(g)*compliance[j];
            }
            if(den<1.e-6f){
                // Symmetry breaking for an exactly axial buckling load.
                b.turn[1].x+=.002f;continue;
            }
            for(int j=1;j<k;j++){
                V d=bound3(grad[j]*(compliance[j]*depth/den),.088f);
                b.turn[j]=bound3(b.turn[j]+d,.33f);
                b.angular[j]=bound3(b.angular[j]+d*(.25f/dt),18.f);
            }
            if(it==9)shape(b);
        }
        strain=0;
        for(int j=1;j<N;j++)strain+=sq(b.turn[j])/compliance[j];
    }
};
