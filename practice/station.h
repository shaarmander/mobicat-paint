// Only built into the optional Linux practice executable. One warm weave
// per worker. Private child pages isolate time, paint, PRNG and arm history.
#include <sys/wait.h>
#include <unistd.h>
#include <cerrno>

static void sample_window(Studio& a){
    auto &g=a.detail;
    float state[]={float(a.spent),float(a.taken),a.tool?float(a.tool->wet()):0,
        float(a.liquid.formed),float(a.collisions),float(g.ms)};
    fwrite(state,sizeof(state),1,stdout);
    for(int y=452*4;y<548*4;y++){
        float line[96*4][4];
        for(int i=0;i<96*4;i++){
            auto *p=g.find(452*4+i,y);
            float wet=0,dry=0;
            V col=p?g.color(*p,wet,dry):V{};
            V base=mix(V{223,186,133},V{253,246,222},g.mesh.gesso[452+i/4]);
            V c=col+base*(1-wet-dry);
            line[i][0]=c.x;line[i][1]=c.y;line[i][2]=c.z;
            line[i][3]=p?p->depth()*units::height*units::mm:0;
        }
        if(fwrite(line,sizeof(line),1,stdout)!=1)throw runtime_error("swatch pipe closed");
    }
}

static bool next_trial(Studio& a,istringstream& trial){
    a.cloth.set("tight");
    a.detail.density=4;
    a.detail.sub=1;
    a.detail.mesh.physical=true;
    fill_n(a.detail.mesh.gesso,1000,.91f);
    a.detail.mesh.prepare();
    string score;
    while(getline(cin,score,'\f')){
        int child=fork();
        if(child<0)throw runtime_error("fork failed");
        if(!child){trial.str(score);return true;}
        int status;
        while(waitpid(child,&status,0)<0)if(errno!=EINTR)throw runtime_error("wait failed");
        if(!WIFEXITED(status)||WEXITSTATUS(status)!=0)throw runtime_error("practice trial failed");
    }
    return false;
}
