// Ray / capsule intersections for the short three-dimensional necks.
// Use the actual simulation radii. Specular highlights follow camera angle.
void liquid(const Filament &f){
    if(f.r<=0)return;
    V a=cam.project(f.a),b=cam.project(f.b);
    if(min(a.z,b.z)<1)return;
    float radius=1+f.r*cam.f/max(.1f,min(a.z,b.z)-f.r);
    V ab=f.b-f.a,origin=cam.eye-f.a;
    float length=ab.mag();
    V axis=ab*(1/max(1.e-8f,length));
    float o=origin.dot(axis);
    V oc=origin-axis*o;
    V source=V{-.51f,-.36f,1}.unit();
    for(int y=max(0,int(min(a.y,b.y)-radius));y<=min(W-1,int(max(a.y,b.y)+radius));y++)
    for(int x=max(0,int(min(a.x,b.x)-radius));x<=min(W-1,int(max(a.x,b.x)+radius));x++){
        V dir=cam.right*((x+.5f-cam.mid)/cam.f)+cam.down*((y+.5f-cam.mid)/cam.f)-cam.back;
        int k=y*W+x;
        float along=dir.dot(axis);
        V perp=dir-axis*along;
        auto intersect=[&](V p,V v){
            float A=v.dot(v),B=p.dot(v);
            if(A<1.e-9f)return 1.e8f;
            float t=-B/A;
            V near=p+v*t;
            float h=f.r*f.r-near.dot(near);
            return h>=0?t-sqrtf(h/A):1.e8f;
        };
        float t=intersect(oc,perp),h=o+t*along;
        if(h<0||h>length)t=1.e8f;
        t=min({t,intersect(origin,dir),intersect(origin-ab,dir)});
        if(t<=0||t>=depth[k])continue;
        V p=origin+dir*t;
        V normal=(p-axis*clamp(p.dot(axis),0.f,length)).unit();
        V view=dir.unit()*(-1);
        float spec=powf(sat(normal.dot((source+view).unit())),46);
        float rim=powf(1-sat(normal.dot(view)),4);
        float diffuse=.66f+.45f*sat(normal.dot(source));
        frame[k]=rgb(f.color*diffuse+V{235,251,255}*(.69f*spec+.2f*rim));
        depth[k]=t;
    }
}
