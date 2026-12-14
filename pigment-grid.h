#pragma once
// Only tiles touched by a footprint allocate pigment. All quantities in a
// texel are thicknesses; a texel's contribution to inventory is h / density².
constexpr int tileSide=32;
struct OilCell {
    Film film;
    float wet=0,last=0;
};
struct OilTile {
    OilCell cells[tileSide*tileSide];
    bool dirty=false;
};
struct PigmentGrid {
    int density=16;
    map<int,OilTile> tiles;
    vector<int> changed;
    double inventory()const{
        double sum=0;
        for(auto &t:tiles)for(auto &p:t.second.cells)sum+=p.film.h;
        return sum/(density*density);
    }
    OilTile &tile(int id){
        auto &t=tiles[id];
        if(!t.dirty){changed.push_back(id);t.dirty=true;}
        return t;
    }
    // Compact parabolic footprint. A swept stroke is integrated at
    // sub-radius intervals. Normalize before clipping at the stretcher.
    void transfer(V pos,float radius,float dose,Film &ink,float grab,float clock,
                  vector<Pixel> &board,Box &box,double &spent,double &taken){
        const int d=density;
        float cx=pos.x*d-.5f,cy=pos.y*d-.5f;
        float r=max(1.1f,radius*d),ir=1/(r*r),norm=0;
        int l=ceilf(cx-r),u=ceilf(cy-r),right=floorf(cx+r),bottom=floorf(cy+r);
        auto weight=[&](int x,int y){
            return max(0.f,1-((x-cx)*(x-cx)+(y-cy)*(y-cy))*ir);
        };
        for(int y=u;y<=bottom;y++)for(int x=l;x<=right;x++)norm+=weight(x,y);
        if(norm<=0)return;
        float area=1.f/(d*d);
        float out=min(ink.h,dose),used=0;
        Film recovered;
        for(int ty=max(0,u)/tileSide;ty<=min(1000*d-1,bottom)/tileSide;ty++)
        for(int tx=max(0,l)/tileSide;tx<=min(1000*d-1,right)/tileSide;tx++){
            int x0=tx*tileSide,y0=ty*tileSide;
            int x1=min({right+1,x0+tileSide,1000*d}),y1=min({bottom+1,y0+tileSide,1000*d});
            if(x1<=x0||y1<=y0)continue;
            auto &page=tile(ty*1024+tx);
            for(int y=max(u,y0);y<y1;y++)for(int x=max(l,x0);x<x1;x++){
                float f=weight(x,y)/norm;
                if(f<=0)continue;
                auto &p=page.cells[(y-y0)*tileSide+x-x0];
                p.wet*=expf(-paint.drying*max(0.f,clock-p.last));
                p.last=clock;
                float pull=min(p.wet,p.film.h)*min(.35f,grab*dose*f/area);
                recovered.receive(p.film.k,pull*area);
                p.wet-=pull;p.film.h-=pull;
                float h=out*f/area;
                p.film.receive(ink.k,h);p.wet=min(1.f,p.wet+h);
                used+=h*area;
                int i=x/d,j=y/d;
                auto &avg=board[j*1000+i].surface;
                avg.h=max(0.f,avg.h-pull*area);
                avg.receive(ink.k,h*area);
                box.add(i,j);
            }
        }
        ink.h=max(0.f,ink.h-used);ink.receive(recovered.k,recovered.h);
        spent+=used;taken+=recovered.h;
    }
    void emit(){
        int meta[]={density,int(changed.size())};
        fwrite(meta,sizeof(int),2,stdout);
        for(int id:changed){
            auto &t=tiles.at(id);
            fwrite(&id,sizeof(int),1,stdout);
            unsigned char rgba[tileSide*tileSide*4];
            int k=0;
            for(auto &p:t.cells){
                V col=visible(p.film.k);
                for(float c:{col.x,col.y,col.z})rgba[k++]=clamp(c,0.f,255.f);
                rgba[k++]=255*(1-expf(-paint.opacity*p.film.h));
            }
            fwrite(rgba,1,sizeof(rgba),stdout);
            t.dirty=false;
        }
        changed.clear();
    }
};
