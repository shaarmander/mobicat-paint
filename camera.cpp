// Orthographic view of the 3-D solver stream. Header-free Cairo ABI for Linux.
#include <algorithm>
#include <cstdio>
#include <cmath>
#include <vector>
#include <string>
#include <numeric>
using namespace std;
using P=void*;
extern "C" {
P cairo_image_surface_create_for_data(unsigned char*,int,int,int,int);
P cairo_create(P);
void cairo_destroy(P);
void cairo_surface_destroy(P);
void cairo_surface_flush(P);
void cairo_set_source_rgb(P,double,double,double);
void cairo_set_source_rgba(P,double,double,double,double);
void cairo_move_to(P,double,double);
void cairo_line_to(P,double,double);
void cairo_stroke(P);
void cairo_fill(P);
void cairo_rectangle(P,double,double,double,double);
void cairo_set_line_width(P,double);
void cairo_set_line_cap(P,int);
void cairo_select_font_face(P,const char*,int,int);
void cairo_set_font_size(P,double);
void cairo_show_text(P,const char*);
}
struct V{
    float x,y,z;
    V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
    V operator*(float f)const{return {x*f,y*f,z*f};}
};
V lerp(V a,V b,float t){return a+(b-a)*t;}
const int W=1000;
P cr;
void ink(V v,float a=1){cairo_set_source_rgba(cr,v.x/255,v.y/255,v.z/255,a);}
void rect(float x,float y,float w,float h,V v){ink(v);cairo_rectangle(cr,x,y,w,h);cairo_fill(cr);}
void text(float x,float y,float size,string s,V c,int bold=0){
    ink(c);cairo_select_font_face(cr,"DejaVu Sans",0,bold);cairo_set_font_size(cr,size);
    cairo_move_to(cr,x,y);cairo_show_text(cr,s.c_str());
}
void segment(V a,V b,float d,V c,float opacity=1){
    ink(c,opacity);cairo_set_line_width(cr,d);cairo_move_to(cr,a.x,a.y);cairo_line_to(cr,b.x,b.y);cairo_stroke(cr);
}
struct Strand{V p[9],color;};
int main(){
    vector<unsigned> screen(W*W);
    P canvas=cairo_image_surface_create_for_data((unsigned char*)screen.data(),1,W,W,W*4);
    cr=cairo_create(canvas);cairo_set_line_cap(cr,1);
    float info[14];
    while(fread(info,4,14,stdin)==14){
        int w=info[0],n=info[1],on=info[2],tick=info[3];
        float f=tick/info[4],span=info[5];
        V root{info[6],info[7],info[8]},axis{info[9],info[10],info[11]};
        vector<Strand> hair(n);vector<unsigned char> rgb(3*w*w);
        if(fread(hair.data(),sizeof(Strand),n,stdin)!=unsigned(n)||fread(rgb.data(),1,rgb.size(),stdin)!=rgb.size())return 2;
        const float cs=.852525f,sn=.522687f,sy=.52f,sz=.854166f;
        float mag=2350/w;
        float cx=.63f*root.x+.37f*w*.55f,cy=.66f*root.y+.34f*w*.50f;
        auto project=[&](V p){
            float x=p.x-cx,y=p.y-cy;
            return V{500+mag*(cs*x+sn*y),650+mag*((cs*y-sn*x)*sy-p.z*sz),sz*(cs*y-sn*x)+sy*p.z};
        };
        V tip=project(root+axis*(span*.74f));
        V top=project(root);
        cairo_surface_flush(canvas);
        for(int y=0;y<W;y++)for(int x=0;x<W;x++){
            float u=(x-500)/mag,v=(y-650)/(mag*sy);
            int xx=clamp(int(cx+cs*u-sn*v),0,w-1),yy=clamp(int(cy+sn*u+cs*v),0,w-1);
            int i=3*(xx+w*yy);
            float a=(x-tip.x-36)*.0047f,b=(y-tip.y-8)*.009f;
            float shade=.98f-.35f/(1+3*a*a+4*b*b)-.00000028f*((x-500)*(x-500)+(y-530)*(y-530));
            unsigned out=0;
            for(int j=0;j<3;j++)out=(out<<8)+unsigned(shade*rgb[i+j]);
            screen[y*W+x]=out;
        }
        extern void dirty(P);
        dirty(canvas);
        vector<int> order(n);
        iota(order.begin(),order.end(),0);
        sort(order.begin(),order.end(),[&](int a,int b){return project(hair[a].p[4]).z<project(hair[b].p[4]).z;});
        V left=project(hair.front().p[0]),right=project(hair.back().p[0]);
        // Shadows and individual fibers, colored by the wet load at their tips.
        for(int id:order){
            V pt=hair[id].p[8];float h=pt.z;
            pt.z=0;
            segment(project(pt),project(pt+V{6,6,0}),5,{51,20,5},.12f*max(0.f,1-h/48));
        }
        for(int id:order){
            auto &b=hair[id];float u=id/float(n);
            float grain=.88f+.14f*sinf(id*39.322f)+.07f*sinf(id*.61f);
            float stain=4.4f+.55f*cosf(id*.37f)+.3f*sinf(id*1.12f);
            for(int j=0;j<8;j++){
                V a=project(b.p[j]),z=project(b.p[j+1]);
                V dry=lerp({94,46,24},{248,195,118},min(1.f,j*.38f));
                V color=lerp(dry,b.color,clamp((j-stain+1.6f)*.52f,0.f,1.f));
                color=color*(grain*(.77f+.28f*sinf(u*3.14f)));
                segment(a,z,4.5f,color);
                segment(a+V{-.9f,0,0},z+V{-.9f,0,0},1.15f,{255,246,214},.22f*grain);
            }
        }
        // Project a metal ferrule along the measured root span.
        V across=right-left;
        V rise=project(root-axis*span)-top;
        auto sheet=[&](float low,float high,float shine){
            for(int i=0;i<=450;i++){
                float t=i/450.f;
                float br=.38f+.28f*cosf(t*10)+.23f*sinf(t*3)+.55f*expf(-powf((t-.25f)/.043f,2))
                      +.49f*expf(-powf((t-.86f)/.032f,2))+.015f*sinf(i*.91f);
                V c=V{249,216,166}*(br*shine);
                V pos=top+across*((t-.5f)*1.12f);
                segment(pos+rise*low,pos+rise*high,2.7f,c);
            }
        };
        sheet(-.037f,2.4f,.97f);sheet(-.052f,-.034f,.45f);sheet(-.035f,-.017f,1.35f);
        sheet(.097f,.108f,.51f);sheet(.11f,.123f,1.26f);sheet(.135f,.146f,.48f);
        V bg{25,35,40},cream{251,242,220},honey{248,182,85};
        rect(0,0,W,100,bg);rect(0,860,W,140,bg);
        text(42,64,32,"ATELIER   /   03",cream,1);text(654,63,24,"OIL    •    8 SEGMENTS",honey,1);
        string phase=tick<70?"Approach":tick<135?"Press":tick<395?"Sweep":tick<466?"Release":"Lift";
        text(42,929,38,phase,cream,1);
        text(512,925,26,to_string(on)+" / "+to_string(n)+" fibers in contact",cream,0);
        rect(42,957,916,5,{70,83,86});rect(42,957,916*f,5,honey);
        cairo_surface_flush(canvas);
        fwrite(screen.data(),4,W*W,stdout);
    }
    cairo_destroy(cr);cairo_surface_destroy(canvas);
}
extern "C" void cairo_surface_mark_dirty(P);
void dirty(P p){cairo_surface_mark_dirty(p);}
