#define main studio_main
#include "mobicat-paint.cpp"
#undef main
#include <cassert>

int main(int argc,char **argv){
    selectPaint("oil");
    // Synthetic step-strain / rest test. Both state and stress recover.
    Binder oil{.80f,0,.46f,1};
    float y0=oil.yieldPa();
    assert(oil.rate(y0*.9f)==0 && oil.rate(y0*1.1f)>0);
    assert(oil.rate(750)>2*oil.rate(375));
    assert(oil.rate(-520)==-oil.rate(520));
    FILE *probe=nullptr;
    if(argc>1){
        probe=fopen(argv[1],"wx");assert(probe);
        fprintf(probe,"seconds,shear_per_second,structure,yield_Pa\n");
    }
    float lowest=y0;
    for(int i=0;i<=5000;i++){
        float shear=i>300&&i<=1000?600:0;
        oil.shear(shear,.001f);
        if(i==1000)lowest=oil.yieldPa();
        if(probe&&i%10==0)fprintf(probe,"%.3f,%g,%.7f,%.7f\n",i*.001,shear,oil.structure,oil.yieldPa());
    }
    if(probe)fclose(probe);
    assert(lowest<.55f*y0&&oil.yieldPa()>.90f*y0&&oil.yieldPa()<y0);
    printf("Yield stress Pa: %.3f -> %.3f -> %.3f\n",y0,lowest,oil.yieldPa());
    // Segments cross between two separated endpoint snapshots.
    Hair a{},b{};
    a.baseRadius=b.baseRadius=.08f;a.tipRatio=b.tipRatio=1;
    a.old[0]={-1,0,-1};a.old[1]={1,0,-1};
    a.x[0]={-1,0,1};a.x[1]={1,0,1};
    b.old[0]=b.x[0]={0,-1,0};b.old[1]=b.x[1]={0,1,0};
    bool swept=false;
    LinkPair hit=FiberContacts::swept(a,1,b,1,swept);
    assert(swept&&hit.gap<0);
    // Roll torque and an off-axis load affect independent hinge DOFs.
    a.stiff=1;a.rest=.75f;fill(a.bend,a.bend+N+1,1);
    Elastic rod;rod.init(a,{0,0,20},{1,0,0},{0,1,0},{0,0,-1},12,1);
    FiberContacts::Forces forces{};forces[13]={.18f,.2f,0};
    rod.shape(a);rod.evolve(a,forces,.001f,10);
    assert(a.turn[1].length()>a.turn[11].length()&&a.turn[14].length()==0);
    assert(abs(a.turn[12].z)>0);
    forces={};
    for(int i=0;i<200;i++){rod.shape(a);rod.evolve(a,forces,.001f,0);}
    assert(a.turn[1].norm()<.00001f);
    // A dry brush picks up and redeposits the same binder composition.
    PigmentGrid g;g.density=16;g.mesh.physical=true;g.sub=2;
    double input=0,spent=0,taken=0;
    stringstream ground("490 495 500 505 236586 1 .85 .3 0");
    g.prepare("coat",ground,input);
    assert(abs(g.inventory()-input)<1.e-4);
    Film bristle;
    g.paintPatch({495,500,0},.42f,.15f,bristle,1,{},0,spent,taken);
    assert(bristle.h>0 && g.refined>0);
    assert(abs(bristle.state.body-.85f)<.0001f&&abs(bristle.state.cure-.3f)<.0001f);
    g.paintPatch({502,500,0},.42f,bristle.h,bristle,0,{},0,spent,taken);
    auto c=g.find(502*16,500*16);
    assert(c&&c->film.h>0&&abs(c->film.state.solid-.57f)<1.e-4);
    assert(abs(c->cure-.3f)<.0001f&&abs(c->body-.85f)<1.e-4);
    assert(abs(g.inventory()+bristle.h-input)<1.e-4);
    // Oil leaves the 2D grid while stretched, and returns on release.
    vector<Hair> hairs(1);auto &hair=hairs[0];Menisci m;Cloth cloth;
    hair.nearLink=N;hair.nearLoad=.1f;
    hair.paintAt[N].receive(pigment({123,34,101}),4,oil);
    hair.old[N]={495,500,.27};hair.x[N]={495,500,.32};
    m.begin(0,hair,g,cloth,taken);
    assert(m.live.size()==1&&m.volume()>0);
    for(int i=0;i<200;i++){
        hair.x[N].z+=.07f;
        m.advance(hairs,g,cloth,.0005f,spent,taken);
        assert(abs(g.inventory()+m.volume()+hair.paintAt[N].h-(input+4))<1.e-4);
    }
    assert(m.live.empty()&&m.torn==1);
    // Two nearby release sites share a neighborhood and exchange
    // momentum. Check the grid + two hairs + 3D oil at every step.
    hairs.resize(2);
    LocalOil local;
    double total=g.inventory();
    for(int i=0;i<2;i++){
        auto &h=hairs[i];
        h.baseRadius=.095f;h.tipRatio=1;h.nearLoad=.1f;h.nearLink=N;
        if(i==1)h.paintAt[N].receive(pigment({239,113,40}),4,oil);
        total+=h.paintAt[N].h;
        h.old[N]={495.f+i*.32f,500,.22f};h.x[N]=h.old[N]+V{0,0,.04f};
        h.old[N-1]=h.old[N]+V{0,0,1};h.x[N-1]=h.x[N]+V{0,0,1};
        local.begin(i,h,g,cloth,taken);
    }
    assert(local.formed==2&&local.volume()>0);
    for(int i=0;i<120;i++){
        for(auto &h:hairs)for(int j=N-1;j<=N;j++){
            h.old[j]=h.x[j];h.x[j].z+=.042f;
        }
        local.advance(hairs,g,cloth,.0005f,spent,taken,i==119);
        double sum=g.inventory()+local.volume()+hairs[0].paintAt[N].h+hairs[1].paintAt[N].h;
        assert(abs(sum-total)<.0002);
    }
    assert(local.crossPairs>0&&local.drops.empty()&&local.spanLoss>0);
    assert(abs(local.withdrawn-local.deposited-local.returned)<.00001);
    puts("Rheology, swept collision, independent hinges, adaptive transfer and bridge volume passed");
}
