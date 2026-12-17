// Exchange equal volumes between neighboring loaded strips every few
// travel slices. Pigment mass and the volume-weighted age move together.
const bool crossflow=[]{
    auto value=getenv("MOBICAT_CROSSFLOW");
    return value && string(value)=="1";
}();
void couple(Brush& brush,double strength,int parity){
    for(int l=parity;l+1<int(brush.strip.size());l+=2){
        Strip &a=brush.strip[l], &b=brush.strip[l+1];
        double q=min(a.held.v,b.held.v)*strength;
        if(q<=0)continue;
        double fa=q/a.held.v,fb=q/b.held.v;
        for(int j=0;j<B;j++){
            double mass=b.held.k[j]*fb-a.held.k[j]*fa;
            a.held.k[j]+=mass;b.held.k[j]-=mass;
        }
        double dt=b.stamp-a.stamp;
        a.stamp+=dt*fa;b.stamp-=dt*fb;
    }
}
