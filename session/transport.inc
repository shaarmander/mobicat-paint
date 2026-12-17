// A metered stream follows the scored spline. Integrate a compact footprint
// along arc length, including re-entry on a loop. Normalize once per dose.
void pour(Mark &m){
    m.ns=-1; // no rod steps
    vector<double> weights(m.hits.size());
    double sum=0;
    int samples=max(2,int(ceil(m.h.len*6)));
    for(int i=0;i<samples;++i){
        float t=(i+.5f)/samples;
        Knot p=sample(m,t);
        float r=max(1.f,p.w);
        for(int y=max(m.t,int(p.y-r));y<min(m.b,int(p.y+r+1));y++)
            for(int x=max(m.l,int(p.x-r));x<min(m.r,int(p.x+r+1));x++){
                float f=1-(sq(x+.5f-p.x)+sq(y+.5f-p.y))/(r*r);
                if(f<=0)continue;
                int k=(y-m.t)*m.w+x-m.l;
                double w=sq(f)/(r*r);
                sum+=w;weights[k]+=w;
                m.hits[k]={bytecase(t*255),125};
            }
    }
    if(sum<=0)throw runtime_error("Pour misses canvas");
    double delivered=0;
    for(int k=0;k<int(weights.size());k++){
        if(weights[k]<=0)continue;
        int id=(m.t+k/m.w)*N+m.l+k%m.w;
        auto &s=skin[id];
        float depth=recipe.pour/dV*weights[k]/sum;
        if(depth>3000)throw runtime_error("Stream too deep for thin film. Widen path or reduce dose.");
        float t=m.h.clock+m.hits[k].time/255.f*m.h.len*.25f/m.h.speed;
        lock(s,s.oil.h*(1-mobile(t-s.stamp)),buried);
        s.stamp=(s.oil.h*s.stamp+t*depth)/(s.oil.h+depth);
        add(s.oil,m.h.k,depth);
        canvas[id].h+=depth;
        updateOptics(id);
        delivered+=depth;m.cnt++;
    }
    supplied.put(delivered,m.h.k);
    m.feed=delivered*dV;
    ledger<<m.h.idx<<","<<m.feed<<",0,0,0,0,"<<inventory()*dV<<endl;
}
// Conservative finite-volume Bingham film. A control volume spans six
// native samples per axis (one quarter mm). Keep the untouched fraction
// of each cell on its original yarns and remap only exchanged material.
struct Column {
    double base=0,age=0,z=0,pressure=0,retained=1;
    Mass oil,in;
    double out=0,ageIn=0;
};
void settle(Mark &m){
    auto p=recipe;
    if(p.seconds<=0)return;
    constexpr int D=6,A=D*D;
    constexpr double pitch=.00025;
    const int w=m.w/D,h=(m.b-m.t)/D;
    if(size_t(w)*h>300000)throw runtime_error("Split the settling region into smaller strokes");
    vector<Column> grid(w*h);
    auto visit=[&](int k,auto fn){
        int off=(m.t+k/w*D)*N+m.l+k%w*D;
        for(int j=0;j<D;j++)for(int i=0;i<D;i++)fn(off+j*N+i);
    };
    for(int k=0;k<w*h;k++){
        auto &c=grid[k];
        visit(k,[&](int id){
            auto &s=skin[id];
            c.base+=canvas[id].h-s.oil.h;
            c.oil.put(s.oil.h,s.oil.k);
            c.age+=double(s.stamp)*s.oil.h;
        });
        if(c.oil.v>0)c.age/=c.oil.v;
    }
    double theta=p.tilt*M_PI/180,phi=p.direction*M_PI/180;
    double gravity=p.density*9.81;
    double gx=gravity*sin(theta)*cos(phi),gy=gravity*sin(theta)*sin(phi);
    double normal=gravity*cos(theta),capillary=p.sigma/(pitch*pitch);
    double time=m.h.clock+.25*m.h.len/m.h.speed;
    int steps=max(1,int(ceil(p.seconds*240)));
    double dt=p.seconds/steps;
    for(int step=0;step<steps;step++){
        diag.steps++;
        for(auto &c:grid)c.z=(c.base+c.oil.v)*1.e-6/A;
        for(int y=0,k=0;y<h;y++)for(int x=0;x<w;x++,k++){
            auto &c=grid[k];
            double lap=grid[k-(x>0)].z+grid[k+(x+1<w)].z
                      +grid[k-(y>0)*w].z+grid[k+(y+1<h)*w].z-4*c.z;
            c.pressure=normal*c.z-capillary*lap;
        }
        auto face=[&](Column &a,Column &b,double g,double &moment){
            double drive=g+(a.pressure-b.pressure)/pitch;
            if(abs(drive)<1.e-12)return;
            Column &src=drive>0?a:b,&dst=drive>0?b:a;
            double depth=src.oil.v*1.e-6/A;
            double yielded=depth-p.yield/abs(drive);
            if(yielded<=0)return;
            double flux=abs(drive)*yielded*yielded*(3*depth-yielded)/(6*p.viscosity);
            double q=flux*dt/pitch*1.e6*A*mobile(time+step*dt-src.age);
            // A face cannot move past hydrostatic/capillary equilibrium.
            // Bound the change of the pressure jump including the other
            // three simultaneous outgoing faces at each endpoint.
            double stiffness=2*normal+10*capillary;
            double bound=abs(drive)*pitch*1.e6*A/(4*max(1.e-9,stiffness));
            double cap=min(.20*src.oil.v,bound);
            if(q>cap){q=cap;diag.limited++;}
            if(q<=0)return;
            src.out+=q;
            dst.in.v+=q;dst.ageIn+=src.age*q;
            double ratio=q/src.oil.v;
            for(int j=0;j<B;j++)dst.in.k[j]+=src.oil.k[j]*ratio;
            diag.moved+=q*dV;
            moment+=copysign(q*dV*pitch*1000,drive);
        };
        for(int y=0,k=0;y<h;y++)for(int x=0;x<w;x++,k++){
            if(x+1<w)face(grid[k],grid[k+1],gx,diag.dx);
            if(y+1<h)face(grid[k],grid[k+w],gy,diag.dy);
        }
        for(auto &c:grid){
            if(!c.out && !c.in.v)continue;
            double keep=c.out?1-c.out/c.oil.v:1;
            c.retained*=keep;
            c.oil.v*=keep;
            for(double &v:c.oil.k)v*=keep;
            c.age=(c.age*c.oil.v+c.ageIn)/(c.oil.v+c.in.v);
            c.oil.merge(c.in);
            c.in={};c.ageIn=c.out=0;
        }
    }
    vector<float> change(m.w*(m.b-m.t));
    for(int k=0;k<w*h;k++){
        auto &c=grid[k];
        Mass arrived=c.oil;
        double age=c.age*c.oil.v;
        visit(k,[&](int id){
            auto &s=skin[id];
            double q=s.oil.h*c.retained;
            arrived.put(-q,s.oil.k);
            age-=q*s.stamp;
        });
        if(c.retained==1 && arrived.v<1.e-10)continue;
        float ink[B]{};
        double incoming=max(0.,arrived.v);
        if(incoming>1.e-9)arrived.draw(incoming,ink);
        visit(k,[&](int id){
            auto &s=skin[id];
            float before=s.oil.h;
            s.oil.h*=c.retained;
            double stamp=s.stamp*double(s.oil.h)+age/A;
            add(s.oil,ink,incoming/A);
            if(s.oil.h>1.e-7)s.stamp=stamp/s.oil.h;
            canvas[id].h+=s.oil.h-before;
            change[(id/N-m.t)*m.w+id%N-m.l]=s.oil.h-before;
            auto &hit=m.hits[(id/N-m.t)*m.w+id%N-m.l];
            if(!hit.p)hit={255,1};
        });
    }
    // Smooth the *increment* from coarse transport. Keep pre-existing
    // brush texture and move the actual pigment and age with each correction.
    for(int pass=0;pass<16;pass++){
        bool vertical=(pass/2)%2;
        int stride=vertical?m.w:1;
        for(int y=vertical*(pass%2);y<m.b-m.t-vertical;y+=1+vertical)
            for(int x=(!vertical)*(pass%2);x<m.w-int(!vertical);x+=2-vertical){
                int a=y*m.w+x,b=a+stride;
                if(change[a]==change[b])continue;
                int u=(y+m.t)*N+m.l+x,v=u+(vertical?N:1);
                if(change[a]<change[b]){swap(a,b);swap(u,v);}
                float q=min(.24f*(change[a]-change[b]),skin[u].oil.h);
                if(q<=0)continue;
                auto &src=skin[u],&dst=skin[v];
                dst.stamp=lerp(dst.stamp,src.stamp,q/(q+dst.oil.h));
                move(src.oil,dst.oil,q);
                canvas[u].h-=q;canvas[v].h+=q;
                change[a]-=q;change[b]+=q;
                for(int i:{a,b})if(!m.hits[i].p)m.hits[i]={255,1};
            }
    }
    for(int y=0;y<m.b-m.t;y++)for(int x=0;x<m.w;x++)
        if(m.hits[y*m.w+x].p)updateOptics((m.t+y)*N+m.l+x);
}
