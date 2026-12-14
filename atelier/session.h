// In-process snapshots on a second pipe. No mutation of oil, time or brushes.
// The parent always consumes an entire preview packet BEFORE forking. A
// proposal's pixels, input cursor and animation never enter the main score.
struct Session {
    FILE* vision=nullptr;
    bool preview=false;
    istringstream candidate;
    Session(){
        if(const char *fd=getenv("MOBICAT_VIEW_FD")){
            int id=stoi(fd);
            if(id<3||!(vision=fdopen(id,"wb")))throw runtime_error("observation pipe unavailable");
        }
    }
    void branch(Studio &s,istream &src){
        if(!vision||preview)throw runtime_error("invalid preview");
        string actions;
        if(!getline(src,actions,'\f')||src.eof())throw runtime_error("truncated preview");
        fflush(stdout);
        fflush(vision);
        pid_t id=fork();
        if(id<0)throw runtime_error("preview fork failed");
        if(id==0){
            preview=true;
            s.video=s.cinema=false;
            candidate.str(actions);
            src.rdbuf(candidate.rdbuf());
            return;
        }
        int status;
        while(waitpid(id,&status,0)<0)if(errno!=EINTR)throw runtime_error("preview wait failed");
        if(!WIFEXITED(status)||WEXITSTATUS(status))throw runtime_error("preview failed");
    }
    void look(Studio &s,stringstream& args){
        auto &g=s.detail;
        int l,t,n;
        string tail;
        if(!(args>>l>>t>>n)||args>>tail||l<0||t<0||n<1||n>500||
           l>1000-n||t>1000-n||g.density!=4||!s.spatial||!s.liquid.enabled)
            throw runtime_error("look left top side requires portrait oil at density 4");
        if(!preview){
            // Refresh even parked tiles for a brush-free checkpoint. Only
            // presentation flags change. Optical aging occurs on copies.
            for(auto& e:g.tiles)if(!e.second.dirty){
                e.second.dirty=true;
                g.changed.push_back(e.first);
            }
            s.show();
            fflush(stdout);
        }
        if(!vision)return; // Ordinary replay can consume committed look commands.
        int head[6]={n*4,s.number,s.frames-1,g.ms,int(preview),s.liquid.formed};
        fwrite(head,sizeof(head),1,vision);
        float mass[]={float(s.spent*units::microliter),float(s.taken*units::microliter)};
        fwrite(mass,sizeof(mass),1,vision);
        vector<unsigned char> row(n*4*7);
        for(int j=0;j<n*4;j++){
            for(int i=0;i<n*4;i++){
                int x=4*l+i;
                auto* p=g.find(x,4*t+j);
                float a=0,b=0,total=0,wet=0;
                V c{};
                if(p){
                    auto copy=*p;
                    copy.age(g.ms);
                    c=g.color(copy,a,b);
                    total=copy.depth();wet=copy.film.h;
                }
                V base=mix(V{223,186,133},V{253,246,222},g.mesh.gesso[x/4]);
                c=c+base*(1-a-b);
                int k=7*i;
                for(float v:{c.x,c.y,c.z})row[k++]=clamp(v+.5f,0.f,255.f);
                // Quantize film depth and mobile depth in tenths of microns.
                for(float v:{total,wet}){
                    int u=int(clamp(.5f+10000.f*v*units::height*units::mm,0.f,65535.f));
                    row[k++]=u&255;row[k++]=u>>8;
                }
            }
            if(fwrite(row.data(),row.size(),1,vision)!=1)throw runtime_error("snapshot failed");
        }
        if(fflush(vision))throw runtime_error("snapshot flush failed");
        if(preview)_exit(0);
    }
};
