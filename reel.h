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
    shot={2,0,span,cosf(r),sinf(r),0,V{at.x*scale,at.y*scale,h}-axis*tool->reach,axis};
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
