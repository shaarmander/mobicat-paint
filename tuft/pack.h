// Included inside Studio. Physical diameters and exposed lengths here are in mm.
// Taper, mix, wear and free length are explicit design inputs, not specimen scans.
bool packed=false;
float diameterMM=0, lengthMM=0;
void manufacture(Tool &t,float span){
    const Head head=headSpec(t.shape);
    const float width=span*units::mm, depth=width*head.depth;
    const bool mixHair=t.material=="mixed";
    auto gauge=[](const string &m){
        if(m=="sable")return .073f;
        if(m=="goat")return .084f;
        if(m=="squirrel")return .062f;
        if(m=="hog")return .152f;
        return .118f;
    };
    float mean=diameterMM?diameterMM:(mixHair?.133f:gauge(t.material));
    if(!diameterMM&&t.shape=="rigger")mean=.055f;
    // Generate a triangular lattice in the ferrule plane. Displace, then
    // validate every proposed center against the actual accepted disks.
    float pitch=mean*1.135f,row=pitch*.866025404f;
    if(width*depth/(row*pitch)>26000)throw runtime_error("tuft too large for MPC6");
    float length=lengthMM?lengthMM:clamp(width*(t.shape=="rigger"?10.f:2.15f)+
        (t.shape=="round"?5.f:3.f),3.f,30.f)*head.length;
    if(!lengthMM&&t.shape=="rigger")length=8.2f;
    t.reach=length/units::mm;
    float area=0;
    vector<array<float,3>> centers;
    const int rows=int(.5f*depth/row),cols=int(.5f*width/pitch)+1;
    for(int y=-rows;y<=rows;y++)for(int x=-cols;x<=cols;x++){
        string type=mixHair?(noise()<-.1f?"sable":"hog"):t.material;
        auto m=fiberType(type);
        float rel=mixHair?(type=="hog"?1.07f:.89f):1.f;
        float d=mean*rel*(1+.075f*noise()+.032f*noise());
        float px=0,py=0;
        bool ok=false;
        for(int attempt=0;attempt<4&&!ok;attempt++){
            float jitter=attempt<3?.105f:0;
            px=pitch*(x+.5f*(abs(y)&1)+noise()*jitter);
            py=row*(y+noise()*jitter);
            float ux=2*px/width,uy=2*py/depth;
            if(head.square){
                if(2*abs(px)+d>width||2*abs(py)+d>depth)continue;
            }else{
                // Map the ellipse to the unit disk. A circumscribed
                // normalized radius guarantees clearance in every direction.
                if(hypotf(ux,uy)+d/min(width,depth)>1)continue;
            }
            if(t.shape=="comb"&&abs(remainderf(ux,.25f))>.077f)continue;
            ok=true;
            for(auto it=centers.rbegin();it!=centers.rend();++it){
                auto c=*it;
                if(py-c[1]>2*pitch)break;
                float dx=px-c[0],dy=py-c[1],r=(d+c[2])*.501f;
                if(dx*dx+dy*dy<r*r){ok=false;break;}
            }
        }
        if(!ok)continue;
        if(centers.size()>=16384)throw runtime_error("more than 16384 roots, use a smaller ferrule");
        centers.push_back({px,py,d});
        area+=.7853981634f*d*d;
        t.bundle.emplace_back();
        Hair &b=t.bundle.back();
        b.u=px/(.48f*width);b.v=py/(.48f*width);
        float u=px*2/width,v=py*2/depth,r2=min(1.f,u*u+v*v);
        float cut=head.square?u*u:r2;
        if(t.shape=="filbert")cut=1-sqrtf(1-r2);
        if(t.shape=="dagger"||t.shape=="deerfoot")cut=.5f*(1-u);
        const float trim=(t.shape=="rigger"?.012f:head.crown)*cut+(t.shape=="rigger"?.28f:1.f)*(.005f*noise()+.003f*noise())+.075f*t.wear*abs(noise());
        float h=t.reach*(1-trim);
        // The point is cut from a bundle. Limit convergence to the space
        // freed up by the individual tapers to avoid crossing the axis.
        float radial=head.convergence>0?min(head.convergence,.84f*(1-m.tip)):head.convergence;
        float sx=-radial*px/units::mm, sy=-max(0.f,radial)*py/units::mm;
        b.slant=sx/h;b.rake=sy/h;b.rest=sqrtf(h*h+sx*sx+sy*sy)/N;
        b.baseRadius=d/(2*units::mm);
        b.tipRatio=clamp(m.tip+.055f*noise(),.12f,.98f);
        b.stiff=m.modulus*powf(d/.12f,4);
        for(int j=1;j<N;j++)b.bend[j]=max(.012f,powf(1-(1-b.tipRatio)*j/N,4));
        b.curve=(m.curl*.23f+.028f*t.wear)*noise();
        b.grip=m.release*(1+.08f*noise());b.wick=m.wick;
        b.initial=m.hold*d*length;
    }
    if(t.bundle.empty())throw runtime_error("no filament fits this ferrule");
    // Scale inventory by available void volume, then allocate by wetted area.
    float outer=width*depth*(head.square?1.f:.7853981634f),sum=0;
    for(auto &b:t.bundle)sum+=b.initial;
    float volume=(outer-area)*length*.24f;
    for(auto &b:t.bundle)b.initial*=volume/(sum*units::microliter);
    fprintf(stderr,"PACK hairs=%zu width_mm=%.6g depth_mm=%.6g length_mm=%.6g fill=%.6g charge_uL=%.6g\n",
            centers.size(),width,depth,length,area/outer,volume);
}
