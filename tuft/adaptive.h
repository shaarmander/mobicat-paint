// Included inside Network. One persistent wet junction per segment with
// closest-partner capture and a larger rupture distance. Local brush units.
struct Bond {int other=-1;V slip{};float age=0;};
vector<Bond> bonds;
bool adaptive=false;
int burst=0;
long long locked=0,sliding=0,joined=0,torn=0,renewed=0,splits=0,polish=0,restarts=0;
void resetHistory(){
    bonds.clear();burst=0;
}
int steps(int base,int tick){
    if(!tick)resetHistory();
    if(!adaptive||!tick||burst==0||base>=4)return base;
    --burst;++splits;return min(4,2*base);
}
void memory(vector<Hair>& hair,float cohesion,float dt){
    bonds.resize(hair.size()*N);
    for(int i=0;i<int(rows.size());i++){
        auto& list=rows[i];
        size_t start=0;
        for(int j=0;j<N;j++){
            int id=i*N+j;
            auto& q=bonds[id];
            size_t end=start;
            const Joint* best=nullptr;
            float range=.015f;
            while(end<list.size()&&list[end].a==id){
                auto& e=list[end++];
                if(!j||e.b%N==0)continue;
                V d=sample(hair[i].x,j,e.u)-sample(hair[e.b/N].x,e.b%N,e.v);
                float g=d.norm()-e.radius;
                if(e.b==q.other&&g<.105f){best=&e;range=-1e5f;}
                if(g<range){range=g;best=&e;}
            }
            start=end;
            if(q.other>=0&&(!best||q.other!=best->b)){if(q.age>0)++torn;q=Bond{};}
            if(!best)continue;
            auto& e=*best;
            int k=e.b%N,h=e.b/N;
            auto& a=hair[i];auto& b=hair[h];
            float wet=cohesion*sat(a.paintAt[j+1].h/(.045f*a.initial+1e-6f))
                              *sat(b.paintAt[k+1].h/(.045f*b.initial+1e-6f));
            q.other=e.b;
            if(wet>.01f){
                if(q.age==0)++joined;else ++renewed;
                q.age+=dt;
            }else if(q.age>0){++torn;q.age=0;}
            V delta=sample(a.x,j,e.u)-sample(b.x,k,e.v);
            V d=delta-(sample(freeShape[i].data(),j,e.u)-sample(freeShape[h].data(),k,e.v));
            V s=q.slip+d;
            s=s-e.normal*dot3(s,e.normal);
            float gap=delta.norm()-e.radius;
            float normal=max(0.f,-gap);
            float bridge=wet*sat(q.age/.006f)*sat(1-gap/.105f);
            float load=normal+.006f*bridge;
            float stick=(.51f-.25f*wet)*load;
            if(s.norm()>stick){
                s=bound3(s,(.31f-.16f*wet)*load);
                if(load>0)++sliding;
            }else if(load>0)++locked;
            q.slip=s*.68f;
            V drag=bound3(s*.24f+e.normal*(bridge*max(gap,0.f)*dt/(dt+.006f)),.009f);
            if(sq(drag)<1e-10f)continue;
            float wa=mobility[i],wb=mobility[h];
            shift(a,j,e.u,drag*(-wa/(wa+wb)));
            shift(b,k,e.v,drag*(wb/(wa+wb)));
            touched[i]=touched[h]=1;
        }
    }
}
// Narrow the stencil and keep a frontier of unresolved segment pairs.
// Rebuild after settling, since contacts can migrate to the adjacent link.
template<class Settle> void refine(vector<Hair>& hair,V axis,Settle settle,bool finish){
    int n=hair.size();
    vector<int> ids;
    vector<unsigned char> dirty(n,0);
    vector<Joint> edges;
    local=true;
    for(int wave=0;wave<24;wave++){
        edges.clear();
        int size=n*N;
        for(int i=0;i<size;i++)segments[i]=segment(hair[i/N],i%N);
        bins.build(segments,vec(axis),.013f);
        float worstGap=0;
        for(int i=0;i<size;i++){
            bins.pairs(i,[&](int a,int b){
                if(a%N==0&&b%N==0)return;
                auto hit=gap(segments[a],segments[b]);
                if(hit.gap>.013f)return;
                float r=segments[a].r+segments[a].dr*hit.t+segments[b].r+segments[b].dr*hit.u;
                if(hit.gap<-.0028f)dirty[a/N]=dirty[b/N]=1;
                worstGap=max(worstGap,-hit.gap);
                edges.push_back({a,b,hit.t,hit.u,r,toV(hit.normal)});
            });
        }
        if(worstGap<.0033f)break;
        if(worstGap>.085f&&!finish)burst=2;
        // The largest tufts may still be jammed after five local waves.
        // Resolve those before letting the oil use the positions. Rebuild
        // with the broader bending kernel and no second friction impulse.
        if(wave>0&&wave%5==0){
            ++restarts;
            local=false;
            for(int pass=0;pass<6;pass++){
                if(pass==0||pass==4)assemble(hair,axis,false,false);
                for(int r=0;r<n;r++){
                    const auto& row=rows[pass%2?n-1-r:r];
                    for(int j=0;j<int(row.size());j++)
                        project(hair,row[pass%2?row.size()-1-j:j],0,false,.001f);
                }
                for(auto& h:hair)settle(h);
            }
            local=true;
            fill(dirty.begin(),dirty.end(),1);
            continue;
        }
        // Concentrate work around actual residuals; a hair can join the
        // frontier through any edge. Retest all links at the next rebuild.
        for(int pass=0;pass<42;pass++){
            ids.clear();fill(next.begin(),next.end(),0);
            for(int r=0;r<int(edges.size());r++){
                auto& e=edges[pass%2?edges.size()-1-r:r];
                int i=e.a/N,h=e.b/N;
                if(!dirty[i]&&!dirty[h])continue;
                if(pass%4==0){
                    auto a=segment(hair[i],e.a%N),b=segment(hair[h],e.b%N);
                    auto hit=gap(a,b);
                    e.u=hit.t;e.v=hit.u;
                    e.radius=a.r+a.dr*hit.t+b.r+b.dr*hit.u;
                    if(dot(hit.normal,hit.normal)>.5f)e.normal=toV(hit.normal);
                }
                V v=sample(hair[i].x,e.a%N,e.u)-sample(hair[h].x,e.b%N,e.v);
                if(e.radius-dot3(v,e.normal)<.0017f)continue;
                if(!next[i])ids.push_back(i);
                if(!next[h])ids.push_back(h);
                auto d=e;d.radius+=.00056f;
                project(hair,d,0,false,.001f);
                next[i]=next[h]=1;
            }
            if(ids.empty())break;
            for(int i:ids)settle(hair[i]);
            dirty.swap(next);
            ++polish;
        }
    }
    local=false;
}
