// The same manufactured MPC6 shafts and tapered segment geometry as the
// reference. Retain a bending mode per hair instead of 23 angular DOFs.
// Local offsets, radii and lengths in mm. Each thread owns one hair.
constexpr int D=192;
struct Root { float x,y,r,tip,len; int near[8]; };
struct Tip { float x,y,stress,lag; };
struct Line { float force,lag; };
F void flex(int i,Cmd c,const Knot* p,const Root* roots,const Cell* grid,Tip* tips){
    Root r=roots[i];
    float u=r.x/c.half,dx=0,dy=0,v=0,w=0;
    float stiffness=fminf(2.f,fmaxf(.35f,sq(sq(r.r/c.gauge))*sq(c.longest/r.len)));
    float taper=1-r.tip/r.r;
    for(int t=0;t<c.count;t++){
        Knot a=p[t],b=p[t?t-1:0];
        float twist=a.ux*b.uy-a.uy*b.ux;
        float f=sat(a.w/c.width)*c.force;
        float X=(a.x-a.uy*u*a.w*.5f)/c.pitch;
        float Y=(a.y+a.ux*u*a.w*.5f)/c.pitch;
        float wet=0,relief=0;
        if(X>=0&&Y>=0&&X<c.side&&Y<c.side){
            const Cell& s=grid[int(Y)*c.side+int(X)];
            float film=depth(s);
            wet=sat(film/95.f)*(1-s.cure);relief=sat(film/380.f);
        }
        float spring=stiffness*(1-.24f*taper);
        float trim=1-(c.longest-r.len)/c.longest;
        float load=fmaxf(.03f,1-(1-trim)*3.7f/(.42f+f))*(.72f+.28f*spring);
        load*=1+.22f*relief;
        float slip=f/(.5f+spring)*(.96f-.46f*wet+.18f*c.body);
        float X0=c.half*(.10f*twist+.048f*slip*u)+r.r*(noise(i,581)-.5f)*slip;
        float Y0=-(.061f*c.half+.06f)*slip;
        v=.64f*(v+.45f*spring*(X0-dx));dx+=v;
        w=.63f*(w+.43f*spring*(Y0-dy));dy+=w;
        tips[t*c.hairs+i]={r.x+dx,r.y+dy,load,-dy*4};
    }
}
F tuft::Link shaft(const Root& r,const Tip& p,int k){
    float a=k/24.f,b=(k+1)/24.f;
    float s=a*a*(1.5f-.5f*a),t=b*b*(1.5f-.5f*b);
    tuft::Vec x={lerp(r.x,p.x,s),lerp(r.y,p.y,s),r.len*a};
    tuft::Vec y={lerp(r.x,p.x,t),lerp(r.y,p.y,t),r.len*b};
    auto e=tuft::sub(y,x);
    return {x,e,x,e,lerp(r.r,r.tip,a),(r.tip-r.r)/24,0,0};
}
// Jacobi projection in transverse coordinates. Along a gently bent rod
// check the terminal shaft. Refine more intervals at high curvature/load.
F void contact(int id,Cmd c,const Root* roots,const Tip* in,Tip* out){
    int i=id%c.hairs,t=id/c.hairs;
    const Root& r=roots[i];Tip a=in[id];
    float x=0,y=0,stress=0;
    for(int j=0;j<8;j++){
        int m=r.near[j];
        const Root& b=roots[m];Tip u=in[t*c.hairs+m];
        float dx=a.x-u.x,dy=a.y-u.y;
        float radial=r.r+b.r;
        if(dx*dx+dy*dy>sq(radial*1.6f)&&
          sq(dx-r.x+b.x)+sq(dy-r.y+b.y)<sq(.4f*radial))continue;
        float maxpush=-1.e5f,fx=0,fy=0;
        int stride=c.quality==2?1:(fabsf(dx-r.x+b.x)+fabsf(dy-r.y+b.y)>radial*.53f?4:12);
        for(int k=23;k>=0;k-=stride){
            float z=fminf(r.len,b.len)*(k+.5f)/24.f;
            int l=int(z*24/r.len),h=int(z*24/b.len);
            auto gap=tuft::closest(shaft(r,a,l),shaft(b,u,h),1.f);
            float d=-gap.gap;
            if(d>maxpush){maxpush=d;fx=gap.normal.x;fy=gap.normal.y;}
        }
        float pull=.045f*radial*sat(1+maxpush/(.44f*radial))*sat(c.load*.02f);
        float push=fmaxf(0,maxpush)-pull;
        float slide=.034f*c.body*sat(1+maxpush/radial);
        x+=push*fx+(u.x-b.x-a.x+r.x)*slide;
        y+=push*fy+(u.y-b.y-a.y+r.y)*slide;
        stress+=fmaxf(0,maxpush)/radial;
    }
    a.x+=x*.23f;a.y+=y*.23f;a.stress*=1+.048f*fminf(stress,1);
    a.lag-=y*.92f;out[id]=a;
}
// Conservatively gather tip footprints in transverse bins. Input roots
// are sorted in x. A support of two hair diameters blends nearby tips.
F void line(int id,Cmd c,const Root* roots,const Tip* p,Line* o){
    int t=id/D,j=id%D;
    float x=((j+.5f)*2.f/D-1.f)*c.half;
    float radius=fmaxf(c.half*2.f/D,2.2f*c.gauge);
    float reach=radius*2+.13f*c.half;
    int lo=0,hi=c.hairs;
    while(lo<hi){int k=(lo+hi)/2;if(roots[k].x<x-reach)lo=k+1;else hi=k;}
    float sum=0,w=0,lag=0,h=0;
    for(int i=lo;i<c.hairs&&roots[i].x<x+reach;i++){
        Tip v=p[t*c.hairs+i];
        float r=radius+.85f*roots[i].tip;
        float a=sq(sat(1-sq((v.x-x)/r)));
        float m=sq(roots[i].tip/c.gauge);
        w+=a*m;sum+=a*m*v.stress;lag+=a*m*v.lag;
        h+=m*sq(sat(1-sq((roots[i].x-x)/r)));
    }
    float relief=fminf(1.8f,(w+.04f)/(h+.04f));
    float force=w>1.e-6f?sum/w*(.33f+.67f*relief):.04f;
    if(c.tool==FAN)force*=.20f+.9f*sq(sinf(15.f*x/c.half));
    o[id]={fminf(2,force),lag/fmaxf(.00001f,w)};
}
F void history(int id,Guide* g,const Line* o){
    int j=3*id;
    g[id].pressure=(o[j].force+o[j+1].force+o[j+2].force)/3;
    g[id].drag=(o[j].lag+o[j+1].lag+o[j+2].lag)/3;
}
