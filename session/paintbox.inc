// Included inside wetfilm. All stocks use native cell-volume units and K/S.
// A knife mix has a light and dark lip. Each brush lane samples both lips
// in proportions set by its position and the angle of the initial dip.
struct Paintbox {
    float pigment[7][B]{};
    double stock[7]{};
    struct Ribbon {Mass lip[2];};
    vector<Ribbon> glass;
    map<int,vector<Mass>> charges;
    Mass squeezed,rag;
    ifstream input{"recipes.txt"};
    ofstream journal{"atelier.csv"};
    map<int,int> windows;
    Paintbox(){
        for(auto &row:pigment)for(float &x:row)input>>x;
        for(double &v:stock)v=37000/dV;
        int i,w;
        ifstream file("windows.txt");
        while(file>>i>>w)windows[i]=min(1992, int(6.35*w+22));
        journal<<"index,brush,error,offset,gain,well,dip_ul,discard_ul,remaining_ul,delivered_ul,left,right\n"<<setprecision(12);
    }
    int well=-1;
    double dip=0,discard=0;
    U left=0,right=0;
} box;
Point tone(const float *k){
    Point a{};
    for(int j=0;j<B;j++)a.band[j]=bytecase(255*sqrtf(reflect(k[j],180,0,.12f)));
    return a;
}
Point tone(const Mass &v){
    float k[B];for(int j=0;j<B;j++)k[j]=v.k[j]/max(1e-12,v.v);
    return tone(k);
}
float distance18(const Point&a,const Point&b){
    float s=0;
    for(int j=0;j<B;j++)s+=abs(int(a.band[j])-int(b.band[j]));
    return s/B;
}
// Read the live film at the intended path and either side. Preserve the
// sketch envelope and reserve the precise placements of focal accents.
void observe(Mark &m,int i){
    auto &g=m.g;
    for(auto &side:g.recipe)for(double &v:side)box.input>>v;
    for(auto row:{g.roll,g.lean,g.force})for(int j=0;j<3;j++)box.input>>row[j];
    box.input>>g.reserve;
    if(!box.input)throw runtime_error("Incomplete recipe stream");
    if(box.windows.count(i))g.pixels=box.windows[i];
    auto &h=m.h;
    if(h.load>0){
        float k[B];
        for(int j=0;j<B;j++)k[j]=(h.k[j]+h.k2[j])*.5f;
        Point target=tone(k);
        double err[3]={},count[3]={},film=0;
        for(int s=0;s<21;s++){
            Knot q=sample(m,(s+.5f)/21);
            for(int j=-1;j<=1;j++){
                float d=j*q.w*.225f;
                int x=int(6*(q.x-d*q.uy)),y=int(6*(q.y+d*q.ux));
                if(x<0||x>=N||y<0||y>=N)continue;
                auto &p=canvas[y*N+x];
                err[j+1]+=distance18(p,target);
                count[j+1]++;
                if(!j)film+=p.h;
            }
        }
        for(int j=0;j<3;j++)err[j]/=max(1.,count[j]);
        g.error=(err[0]+2*err[1]+err[2])*.25;
        bool focus=h.width<13||h.load>=65;
        if(!focus&&count[1]>8&&film>count[1]*2.5){
            if(min(count[0],count[2])>12)
                g.offset=.068f*clamp((err[2]-err[0])/32.,-1.,1.);
            // Three broad choices made on the measured passage. Sparse
            // scumble across a nearly resolved plane, model a half-tone,
            // or fully cover a shape whose value still misses the sketch.
            float contrast=abs(err[2]-err[0]);
            if(g.error<17)g.gain=.48f+.17f*g.error/17;
            else if(g.error<56)g.gain=.71f+.26f*(g.error-17)/39;
            else g.gain=1;
            if(contrast>42 && h.width>32)g.gain*=.86f;
            g.skip=max({err[0],err[1],err[2]})<11.5;
        }
    }
}
// Apply the chosen normal offset before spatial binning. Use the same
// spline transform for both solved tips and the macro camera.
void shape18(Mark &m){
    for(auto &q:m.path){
        float d=m.g.offset*q.w;
        q.x-=d*q.uy;q.y+=d*q.ux;
        q.w*=1-.27f*abs(m.g.bank(q.t));
    }
}
void loadBrush(Mark &m,Control op,const vector<Slice> &slice,int steps,double demand){
    auto &g=m.g;auto &h=m.h;
    auto &charge=box.charges[op.brush];
    int lanes=int(slice.size())/steps;
    charge.resize(lanes);
    box.dip=box.discard=0;box.well=-1;
    Mass old;
    for(auto &lane:charge)old.merge(lane);
    float target[B];
    for(int j=0;j<B;j++)target[j]=.5f*(h.k[j]+h.k2[j]);
    float delta=old.v>0?distance18(tone(old),tone(target)):255;
    // Independent pigment already on the brush can fund the next pull.
    // A light wipe removes excess only when a new mixture is needed.
    bool broad=h.tool==FLAT && h.width>120;
    bool reuse=delta<20 && old.v>(broad?1.12:.82)*demand && op.wipe<.9;
    vector<double> weights(lanes),required(lanes);
    for(int l=0;l<lanes;l++){
        for(int k=0;k<steps;k++)weights[l]+=slice[l*steps+k].demand;
        required[l]=weights[l];
        weights[l]*=.86+.23*noise(l,seed+17)+.16*g.bank(0)*(2.*l/lanes-1);

    }
    if(!reuse&&demand>0){
        double wipe=delta>48?.994:delta>25?.92:delta>16?.61:.08*op.wipe;
        if(op.wipe==1)wipe=1;
        double need=0;vector<double> a(lanes);
        for(int l=0;l<lanes;l++){
            float pigment[B];
            double waste=charge[l].v*wipe;
            charge[l].draw(waste,pigment);box.rag.put(waste,pigment);box.discard+=waste;
            a[l]=max(0.,weights[l]*(1.21+g.reserve*.83)-charge[l].v);
            need+=a[l];
        }
        if(need>0){
            float best=11;
            for(int k=0;k<int(box.glass.size());k++){
                auto &mix=box.glass[k];
                if(min(mix.lip[0].v,mix.lip[1].v)<need)continue;
                float err=.5f*(distance18(tone(mix.lip[0]),tone(h.k))+distance18(tone(mix.lip[1]),tone(h.k2)));
                if(err<best){box.well=k;best=err;}
            }
            if(box.well<0){
                box.well=box.glass.size();
                box.glass.emplace_back();
                for(int side=0;side<2;side++)for(int k=0;k<7;k++){
                    double q=(need+6./dV)*g.recipe[side][k];
                    if(q>box.stock[k])throw runtime_error("Refill the pigment tube");
                    box.stock[k]-=q;
                    box.glass.back().lip[side].put(q,box.pigment[k]);
                    box.squeezed.put(q,box.pigment[k]);
                }
            }
            for(int l=0;l<lanes;l++){
                float f=sat((l+.5f)/lanes+.15f*g.bank(0)+.06f*(noise(l,seed)-.5f));
                for(int side=0;side<2;side++){
                    float pigment[B];double q=a[l]*(side?f:1-f);
                    box.glass[box.well].lip[side].draw(q,pigment);
                    charge[l].put(q,pigment);box.dip+=q;
                }
            }
        }
    }
    // Compression at the ferrule feeds drier lanes from neighboring
    // saturated bundles. Preserve the actual K/S of every transfer.
    double total=0,requested=0;
    for(int l=0;l<lanes;l++){total+=charge[l].v;requested+=required[l];}
    double cover=min(broad?1.04:.985,total/max(requested,1.e-10));
    for(int l=0;l<lanes;l++){
        double need=required[l]*cover-charge[l].v;
        for(int r=1;need>0 && r<lanes;r++)for(int j:{l-r,l+r}){
            if(j<0||j>=lanes)continue;
            double q=min(need,charge[j].v-required[j]*cover);
            if(q<=0)continue;
            float pigment[B];
            charge[j].draw(q,pigment);charge[l].put(q,pigment);
            need-=q;
        }
    }
    Mass colors[2];
    for(int l=0;l<lanes;l++)colors[l>=lanes/2].merge(charge[l]);
    box.left=pack(rgb(tone(colors[0])));box.right=pack(rgb(tone(colors[1])));
}
void record18(Mark &m,Control op,double fed){
    double v=0;
    for(auto &lane:box.charges[op.brush])v+=lane.v;
    bool loaded=m.h.load>0;
    box.journal<<m.h.idx<<","<<op.brush<<","<<m.g.error<<","<<m.g.offset<<","<<m.g.gain<<","
      <<(loaded?box.well:-1)<<","<<(loaded?box.dip*dV:0)<<","<<(loaded?box.discard*dV:0)
      <<","<<v*dV<<","<<fed*dV<<","<<(loaded?box.left:0)<<","<<(loaded?box.right:0)<<endl;
}
void auditPaintbox(){
    Mass end=supplied;end.merge(box.rag);
    for(auto &pair:box.charges)for(auto &lane:pair.second)end.merge(lane);
    for(auto &mix:box.glass)for(auto &lip:mix.lip)end.merge(lip);
    double e=abs(end.v-box.squeezed.v)*dV,err=0;
    for(int j=0;j<B;j++)err=max(err,abs(end.k[j]-box.squeezed.k[j])/max(1.,box.squeezed.k[j]));
    cerr<<"palette wells "<<box.glass.size()<<" volume_error_ul "<<e<<" band_error "<<err<<endl;
    if(err>1e-5||e>.0001)throw runtime_error("Palette conservation failed");
}
