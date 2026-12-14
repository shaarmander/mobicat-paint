// Frame stream for the artist camera. Geometry is sampled only when an RGB
// frame is due. Scene coordinates are in native raster units.
bool cinema=false;
struct Shot {
    int phase=0,active=0;
    float width=0,cr=1,sr=0,pressure=0;
    V root,axis;
} shot;
void airborne(int elapsedMs,int n){
    if(!tool)return;
    V at=arm.tip();
    float a=arm.yaw*.01745329252f,b=arm.tilt*.01745329252f,r=arm.roll*.01745329252f;
    V axis={-cosf(a)*sinf(b),-sinf(a)*sinf(b),-cosf(b)};
    float span=tool->width*scale;
    float u=sat(float(elapsedMs)/n);
    float h=scale*62*4*u*(1-u)+.027f*tool->reach;
    // A relaxed strand can extend below the nominal brush reach. The free
    // arc must clear even the longest, thickest tip over a tall deposit.
    V dir={-axis.x,-axis.y,0};
    dir=dir/max(dir.length(),.00001f);
    V normal={-dir.y,dir.x,0},across=normal*cosf(r)+dir*sinf(r),forward=dir*cosf(r)-normal*sinf(r);
    float rootZ=h-axis.z*tool->reach;
    for(const auto &b:tool->bundle){
        V tangent=axis+across*b.slant+forward*b.rake;
        float dz=tangent.z*b.rest*N/tangent.norm();
        // Both z and radius are linear in the material coordinate in flight.
#ifdef CANVAS_3B
        rootZ=max(rootZ,(detail.mesh.ceiling+.01f+cloth.ceiling)*scale+max(b.radius(0,scale),b.radius(N,scale)-dz));
#else
        rootZ=max(rootZ,(surfaceCeiling+.01f)*scale+max(b.radius(0,scale),b.radius(N,scale)-dz));
#endif
    }
    shot={2,0,span,cosf(r),sinf(r),0,V{at.x*scale,at.y*scale,rootZ+axis.z*tool->reach}-axis*tool->reach,axis};
}
void emitShot(){
    auto &s=shot;
    bool on=s.phase&&tool;
    int count=on?int(tool->bundle.size()):0;
    float data[]={float(number),float(on?s.phase:0),float(s.active),float(count),
        s.width,s.root.x,s.root.y,s.root.z,s.axis.x,s.axis.y,s.axis.z,
        s.cr,s.sr,s.pressure,float(on&&tool->pad()?tool->cells.size():count)};
    fwrite(data,sizeof(float),15,stdout);
    if(!count)return;
    V dir={-s.axis.x,-s.axis.y,0};
    dir=dir/max(dir.length(),.00001f);
    V normal={-dir.y,dir.x,0},across=normal*s.cr+dir*s.sr,forward=dir*s.cr-normal*s.sr;
    for(auto &b:tool->bundle){
        if(s.phase==1)fwrite(b.x,sizeof(V),N+1,stdout);
        else{
            // The simulation transports a lifted brush analytically. Visualize
            // its unloaded shape at the measured XY grip position and orientation.
            V root=s.root+(across*b.u+forward*b.v)*(.48f*s.width);
            V tangent=s.axis+across*b.slant+forward*b.rake;
            V step=tangent*(b.rest/tangent.norm());
            for(int j=0;j<=N;j++){
                V p=root+step*j+across*(b.curve*b.rest*j*(j-1)/N);
                fwrite(&p,sizeof(V),1,stdout);
            }
        }
        Film tip=b.paintAt[N];
        V color=visible(tip.k);
        fwrite(&color,sizeof(V),1,stdout);
        fwrite(&tip.h,sizeof(float),1,stdout);
        if(spatial){
            float radii[]={b.baseRadius,b.baseRadius*b.tipRatio};
            fwrite(radii,sizeof(float),2,stdout);
        }
    }
}
void describe(){
    // Reading a parked tool must not advance the drying clock.
    printf("%.6f %d %d\n",clock,number,int(rack.size()));
    for(auto &pair:rack){
        auto &t=pair.second;
        double wet=t.wet()*exp(-max(0.f,clock-t.last)*paint.drying*.32f);
        printf("%s %.8g %d\n",pair.first.c_str(),wet,int(t.pad()?t.cells.size():t.bundle.size()));
    }
    fflush(stdout);
}

// Spatial stream adds a dirty rectangle of linear-depth descriptors after
// each pose. RGB uses the normal studio finish. MPC2 stores RGB, wetness and a float
// height (board units, including tooth) at each vertex.
bool spatial=false;
void emitPatch(Box area){
#ifdef CANVAS_3B
    fwrite(cloth.z,sizeof(float),Cloth::count,stdout);
    detail.emit(taken,spent);
    if(detail.sub){
        float extra[]={detail.mesh.ceiling,float(bridges.formed),float(bridges.torn),
            float(bundleContact.pairs),float(bundleContact.sweeps),float(bundleContact.clumps),
            maxTwist,maxBend,detail.minStructure,float(multi),float(detail.impulse),float(detail.tangentImpulse)};
        if(liquid.enabled){extra[1]=liquid.formed;extra[2]=liquid.spanLoss;}
        fwrite(extra,4,12,stdout);
        if(liquid.enabled)liquid.emit();else bridges.emit();
    }
    return;
#endif
    int l=max(0,area.l),t=max(0,area.u);
    int dx=max(0,min(w-1,area.r)-l+1),dy=max(0,min(w-1,area.d)-t+1);
    int header[]={l,t,dx,dy};
    fwrite(header,sizeof(int),4,stdout);
    if(!dx||!dy)return;
    struct Vertex {unsigned char rgb[3],wet;float z;};
    static_assert(sizeof(Vertex)==8);
    vector<Vertex> row(dx);
    for(int y=t;y<t+dy;y++){
        for(int x=0;x<dx;x++){
            int i=y*w+l+x;
            const auto &p=board[i];
            for(int c=0;c<3;c++)row[x].rgb[c]=bytes[3*i+c];
            row[x].z=reliefHeight(p.tooth,p.top());
            row[x].wet=255*sat(p.surface.h);
        }
        fwrite(row.data(),sizeof(Vertex),row.size(),stdout);
    }
}
