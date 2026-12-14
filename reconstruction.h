// MPC6. Build one continuous scalar field per overlapping group, on a
// grid fitted to the film. Never draw the solver particles as spheres.
struct Audit {double target=0,volume=0;int faces=0,patches=0;};
struct Sample {
    V p,c,n;
    float f=0;
};
struct Tet {
    float a,b,c,d;
    // Occupied fraction of a linear tetrahedron, a >= b >= c >= d.
    double fraction(double t)const{
        if(t>=a)return 0;
        if(t<=d)return 1;
        if(t>=b)return (a-t)/(a-b)*((a-t)/(a-c))*((a-t)/(a-d));
        if(t<=c)return 1-(t-d)/(a-d)*((t-d)/(b-d))*((t-d)/(c-d));
        double u=(a-t)/(a-c),v=(a-t)/(a-d),w=(b-t)/(b-c),x=(b-t)/(b-d);
        return u*v+w*(1-u)*v+w*x*(1-v);
    }
};
void reconstruct(const vector<int> &group,Audit &sum,bool draw){
    constexpr float dx=.0625f,R=.238f;
    V low=parcels[group[0]].p,high=low;
    double target=0;
    for(int i:group){
        auto &a=parcels[i];target+=a.volume;
        low={min(low.x,a.p.x),min(low.y,a.p.y),min(low.z,a.p.z)};
        high={max(high.x,a.p.x),max(high.y,a.p.y),max(high.z,a.p.z)};
    }
    const V origin={floorf((low.x-.39f)/dx)*dx,floorf((low.y-.39f)/dx)*dx,0};
    int nx=2+int((high.x+.39f-origin.x)/dx),ny=2+int((high.y+.39f-origin.y)/dx);
    if(1LL*nx*ny>2000000)throw runtime_error("oversized fluid footprint");
    int slice=nx*ny;
    vector<float> floorZ(slice);
    float bottom=1.e9f;
    for(int j=0;j<ny;j++)for(int i=0;i<nx;i++){
        float x=origin.x+i*dx,y=origin.y+j*dx;
        // Sample the same triangles as the 4x contact and camera mesh.
        float h=triangleHeight(x*4,y*4,side,[&](int k){
            return top[k]+cloth.at((k%side)*.25f,(k/side)*.25f);
        });
        floorZ[i+nx*j]=h;bottom=min(bottom,h);
    }
    int nz=max(3,2+int((high.z+.39f-bottom)/dx));
    if(1LL*slice*nz>6000000)throw runtime_error("oversized fluid patch");
    vector<Sample> field(slice*nz);
    for(int k=0;k<nz;k++)for(int j=0;j<ny;j++)for(int i=0;i<nx;i++)
        field[i+j*nx+k*slice].p={i*dx,j*dx,k*dx+floorZ[i+j*nx]};
    for(int id:group){
        const Parcel &a=parcels[id];
        V p=a.p-origin;
        int x=int(p.x/dx),y=int(p.y/dx);
        // Tangential spreading at the contact line. Mirror the lower part
        // of the kernel across the film to avoid a second, rounded end.
        float wet=sat(1-(p.z-floorZ[x+y*nx])/R);
        float width=R*(1+wet*.27f*cosf(a.angle));
        float in=1/(width*width),iz=1/(R*R);
        float mass=a.volume*in/R;
        for(int j=y-5;j<=y+5;j++)for(int i=x-5;i<=x+5;i++){
            float u=i*dx-p.x,v=j*dx-p.y;
            float q=1-(u*u+v*v)*in;
            if(q<=0)continue;
            int cell=i+j*nx;
            float z=p.z-floorZ[cell];
            for(int k=max(0,int((z-R)/dx));k<=min(nz-1,int((z+R)/dx));k++){
                auto &s=field[cell+k*slice];
                auto add=[&](float w,float scale){
                    float b=q-w*w*iz;if(b<=0)return;
                    float factor=mass*b*b*scale;
                    s.f+=factor*b;s.c=s.c+a.color*(factor*b);
                    s.n=s.n+V{u*in,v*in,w*iz}*(6*factor);
                };
                add(k*dx-z,1);
                if(z<R)add(k*dx+z,.82f);
            }
        }
    }
    // Reflected Kuhn split. The lower faces match the x+y=1 canvas
    // diagonal. Shearing Z by floorZ leaves each volume dx^3/6.
    const int offsets[8]={0,1,nx,nx+1,slice,slice+1,slice+nx,slice+nx+1};
    constexpr int split[6][4]={{1,0,2,6},{1,0,4,6},{1,3,2,6},
                                 {1,3,7,6},{1,5,4,6},{1,5,7,6}};
    vector<int> cubes;
    vector<Tet> tets;
    float peak=0;
    for(int z=0;z<nz-1;z++)for(int y=0;y<ny-1;y++)for(int x=0;x<nx-1;x++){
        int idx=x+nx*y+slice*z;
        float f[8],m=0;
        for(int i=0;i<8;i++)m=max(m,f[i]=field[idx+offsets[i]].f);
        if(!m)continue;
        cubes.push_back(idx);peak=max(peak,m);
        for(auto &t:split){
            float a=f[t[0]],b=f[t[1]],c=f[t[2]],d=f[t[3]];
            if(a<b)swap(a,b);
            if(c<d)swap(c,d);
            if(a<c)swap(a,c);
            if(b<d)swap(b,d);
            if(b<c)swap(b,c);
            if(a)tets.push_back({a,b,c,d});
        }
    }
    // Choose the isovalue from cell occupancy. The later surface integral
    // deliberately doesn't use the fractions, the isovalue or the target.
    double left=0,right=peak;
    double goal=target*6/(dx*dx*dx);
    if(goal>=tets.size()||goal<=0)throw runtime_error("unresolved parcel volume");
    for(int iter=0;iter<27;iter++){
        double mid=(left+right)*.5,total=0;
        for(const auto &t:tets)total+=t.fraction(mid);
        (total>goal?left:right)=mid;
        if(abs(total-goal)<goal*1.e-8){left=right=mid;break;}
    }
    double iso=(left+right)*.5;
    auto shade=[&](const Sample &q){
        V pos=q.p+origin,view=(cam.eye-pos).unit(),n=q.n.unit();
        V key=V{-.57f,-.38f,1}.unit();
        float spec=powf(sat(n.dot((key+view).unit())),44);
        float rim=powf(1-sat(n.dot(view)),4);
        V color=q.c*((.60f+.48f*sat(n.dot(key)))/max(q.f,1.e-12f));
        return Vertex{cam.project(pos),color+V{235,251,255}*(.57f*spec+.12f*rim)};
    };
    V center=low-origin;
    auto face=[&](const Sample &a,const Sample &b,const Sample &c,V out,bool base){
        // Signed, closed mesh integral in local coordinates. The cap is
        // included in the audit and hidden where it abuts the film.
        V u=a.p-center,v=b.p-a.p,w=c.p-a.p;
        double x=double(v.y)*w.z-double(v.z)*w.y;
        double y=double(v.z)*w.x-double(v.x)*w.z;
        double z=double(v.x)*w.y-double(v.y)*w.x;
        double sign=x*out.x+y*out.y+z*out.z<0?-1:1;
        sum.volume+=sign*(x*u.x+y*u.y+z*u.z)/6;
        sum.faces++;
        if(draw&&!base)triangle(shade(a),shade(b),shade(c));
    };
    // Always interpolate inside -> outside so neighbors share exact edges.
    auto cutEdge=[&](const Sample *a,const Sample *b){
        if(a->f<iso)swap(a,b);
        float s=float((a->f-iso)/(double(a->f)-b->f));
        return Sample{mix(a->p,b->p,s),mix(a->c,b->c,s),mix(a->n,b->n,s),float(iso)};
    };
    for(int idx:cubes){
        const Sample *pt[8];
        for(int i=0;i<8;i++)pt[i]=&field[idx+offsets[i]];
        for(auto &t:split){
            const Sample *in[4],*out[4];int count=0,m=0;
            for(int j:t){
                if(pt[j]->f>=iso)in[count++]=pt[j];else out[m++]=pt[j];
            }
            if(!count||!m)continue;
            V dir=out[0]->p-in[0]->p;
            if(count==1||m==1){
                auto one=count==1?in[0]:out[0];
                auto trio=count==1?out:in;
                face(cutEdge(one,trio[0]),cutEdge(one,trio[1]),cutEdge(one,trio[2]),dir,false);
            }else{
                auto a=cutEdge(in[0],out[0]),b=cutEdge(in[1],out[0]);
                auto c=cutEdge(in[1],out[1]),d=cutEdge(in[0],out[1]);
                face(a,b,c,dir,false);face(a,c,d,dir,false);
            }
        }
        if(idx<slice){
            constexpr int cap[2][3]={{0,1,2},{1,3,2}};
            for(auto &t:cap){
                Sample poly[4];int n=0;
                for(int i=0;i<3;i++){
                    auto p=pt[t[i]],q=pt[t[(i+1)%3]];
                    if(p->f>=iso)poly[n++]=*p;
                    if((p->f>=iso)!=(q->f>=iso))poly[n++]=cutEdge(p,q);
                }
                for(int i=2;i<n;i++)face(poly[0],poly[i-1],poly[i],{0,0,-1},true);
            }
        }
    }
    sum.target+=target;sum.patches++;
}
Audit freeSurface(bool draw){
    Audit sum;
    int n=parcels.size();
    vector<int> id(n),order(n);
    for(int i=0;i<n;i++){
        auto &a=parcels[i];
        if(!(a.volume>0&&a.volume<10&&abs(a.p.x)<2000&&abs(a.p.y)<2000&&abs(a.p.z)<100))
            throw runtime_error("invalid free surface parcel");
        id[i]=order[i]=i;
    }
    sort(order.begin(),order.end(),[&](int i,int j){return parcels[i].p.x<parcels[j].p.x;});
    auto root=[&](int i){while(id[i]!=i){id[i]=id[id[i]];i=id[i];}return i;};
    for(int i=0;i<n;i++)for(int j=i+1;j<n;j++){
        int a=order[i],b=order[j];V d=parcels[b].p-parcels[a].p;
        if(d.x>.73f)break;
        if(d.dot(d)<.73f*.73f){int u=root(a),v=root(b);id[max(u,v)]=min(u,v);}
    }
    vector<vector<int>> groups(n);
    for(int i=0;i<n;i++)groups[root(i)].push_back(i);
    for(auto &g:groups)if(!g.empty())reconstruct(g,sum,draw);
    return sum;
}
