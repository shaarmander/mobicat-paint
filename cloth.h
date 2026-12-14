#pragma once
// Simulation units: 1/1000 of a board side, 1 millisecond. Positive z points
// away from the fabric. The 1000-unit panel is pinned at all four edges.
struct Cloth {
    static constexpr int pitch=10, side=101, count=side*side;
    float z[count]={},v[count]={},load[count]={},lap[count]={};
    float ceiling=0;
    float warp=0,weft=0,drag=.046f;
    void set(const string &mount){
        if(mount=="rigid"){warp=weft=0;}
        else if(mount=="tight"){warp=.244f;weft=.178f;}
        else if(mount=="loose"){warp=.049f;weft=.035f;}
        else throw runtime_error("support rigid|tight|loose");
    }
    float at(float x,float y)const{
        return triangleHeight(x/pitch,y/pitch,side,[&](int i){return z[i];});
    }
    void press(V p,float force){
        if(!warp||p.x<=0||p.y<=0||p.x>=1000||p.y>=1000)return;
        float x=p.x/pitch,y=p.y/pitch;
        int a=min(99,int(x)),b=min(99,int(y)),k=a+b*side;
        float u=x-a,w=y-b;
        // Transpose of the height interpolation. The frame absorbs its share.
        load[k]+=force*max(0.f,1-u-w);
        load[k+1]+=force*min(u,1-w);
        load[k+side]+=force*min(w,1-u);
        load[k+side+1]+=force*max(0.f,u+w-1);
    }
    void step(){
        if(!warp)return;
        // Damped wave with unequal warp/weft tension, a bending term and
        // linear drag. Kick all velocities before drifting positions.
        for(int y=1;y<side-1;y++)for(int k=y*side+1;k<(y+1)*side-1;k++)
            lap[k]=z[k-1]+z[k+1]+z[k-side]+z[k+side]-4*z[k];
        for(int y=1;y<side-1;y++)for(int k=y*side+1;k<(y+1)*side-1;k++){
            float xx=z[k+1]+z[k-1]-2*z[k],yy=z[k+side]+z[k-side]-2*z[k];
            float bend=lap[k-1]+lap[k+1]+lap[k-side]+lap[k+side]-4*lap[k];
            v[k]=(1-drag)*v[k]+warp*xx+weft*yy-.002f*bend-load[k];
        }
        ceiling=0;
        for(int k=0;k<count;k++){z[k]+=v[k];ceiling=max(ceiling,z[k]);}
        fill(load,load+count,0.f);
    }
};
