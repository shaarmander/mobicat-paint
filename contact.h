// Geometry in native raster coordinates. Radius is a vertical clearance,
// i.e. a tapered lower envelope on a height field, not a 3D swept sphere.
float surfaceAt(V p)const{
#ifdef CANVAS_3B
    return detail.mesh.at(p)+cloth.at(p.x,p.y);
#else
    return scale*triangleHeight(p.x,p.y,w,[&](int i){
        float h=reliefHeight(board[i].tooth,board[i].top());
        return h;
    });
#endif
}
struct Hit {float lift=0,t=1;};
// Minimum change of endpoint Z with fixed projected footprint. The root is
// already feasible. Keep the point applying the largest bending constraint.
Hit obstruction(V a,V b,float ra,float rb)const{
    Hit result;
#ifndef CANVAS_3B
    if(min(a.z-ra,b.z-rb)>surfaceCeiling*scale)return result;
#endif
#ifdef CANVAS_3B
    if(min(a.z-ra,b.z-rb)>detail.mesh.ceiling+cloth.ceiling)return result;
    breakpoints(a*4,b*4,[&](float t){
#else
    breakpoints(a,b,[&](float t){
#endif
        if(t<=0)return;
        V p=mix(a,b,t);
        float gap=surfaceAt(p)+ra+(rb-ra)*t-p.z;
        if(gap>result.lift*t+2.e-6f*scale)result={gap/t,t};
    });
    return result;
}
// Rotate a rigid link about the solved parent. Recheck after each change
// to the XY projection, since a different triangle can become limiting.
V fitLink(V a,V trial,V fallback,float len,float ra,float rb,float &load,float &where)const{
    V d=trial-a;
    float norm=d.norm();
    V unit=norm>1.e-6f?d/norm:fallback;
    V b=a+unit*len;
#ifndef CANVAS_3B
    if(min(a.z-ra,b.z-rb)>surfaceCeiling*scale)return b;
#endif
    V tangent={unit.x,unit.y,0};
    float run=tangent.length();
    tangent=run>1.e-6f?tangent/run:fallback;
    for(int pass=0;pass<10;pass++){
        Hit hit=obstruction(a,b,ra,rb);
        if(hit.lift<=0)return b;
        where=hit.t;
        float rise=min(len,b.z-a.z+hit.lift+3.e-6f*scale);
        // For a steep crest use a steeper, shorter projection rather than
        // jumping to vertical on the first iteration.
        if(rise>=len && pass<6)rise=.5f*(len+b.z-a.z);
        load+=max(0.f,a.z+rise-b.z);
        float run=sqrtf(max(0.f,len*len-rise*rise));
        b=a+tangent*run;b.z=a.z+rise;
    }
    return a+V{0,0,len};
}
void settleLinks(Hair &b,V direction)const{
    float ignored=0,where=1;
    for(int j=2;j<=N;j++){
        b.x[j]=fitLink(b.x[j-1],b.x[j],direction,b.rest,b.radius(j-1,scale),
                       b.radius(j,scale),ignored,where);
    }
}
