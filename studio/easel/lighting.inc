using vec3=Rgb;
inline vec3 operator*(vec3 a,vec3 b){return {a.r*b.r,a.g*b.g,a.b*b.b};}
inline vec3 operator/(vec3 a,vec3 b){return {a.r/b.r,a.g/b.g,a.b/b.b};}
inline float dot(vec3 a,vec3 b){return a.r*b.r+a.g*b.g+a.b*b.b;}
inline vec3 normalize(vec3 a){return a*(1/sqrtf(dot(a,a)));}
inline vec3 max(vec3 a,vec3 b){return {max(a.r,b.r),max(a.g,b.g),max(a.b,b.b)};}
inline vec3 pow(vec3 a,vec3 b){return {powf(a.r,b.r),powf(a.g,b.g),powf(a.b,b.b)};}
#include "oil.glsl"
struct OilTexel{uint8_t r,g,b,wet;int8_t dx,dy;uint8_t variance,ao;};
struct Surface{vec3 albedo; float dx,dy,wet,var,ao;};
inline Surface unpack(OilTexel q){
 return {{float(q.r),float(q.g),float(q.b)},float(q.dx),float(q.dy),float(q.wet),float(q.variance),float(q.ao)};
}
inline Surface mixp(Surface a,Surface b,float w){
 return {a.albedo+(b.albedo-a.albedo)*w,a.dx+w*(b.dx-a.dx),a.dy+w*(b.dy-a.dy),
     a.wet+w*(b.wet-a.wet),a.var+w*(b.var-a.var),a.ao+w*(b.ao-a.ao)};
}
inline Rgb paintAt(const OilTexel* p,float u,float v,float x,float y,Rgb eye,Rgb key,float glow,float power){
 auto s=mixp(mixp(unpack(p[0]),unpack(p[1]),u),mixp(unpack(p[N]),unpack(p[N+1]),u),v);
 vec3 n=normalize(vec3{s.dx*.0175f,s.dy*.0175f,1.f});
 vec3 pigment=s.albedo*s.albedo*(1.f/65025);
 return oilLight(pigment,n,s.wet/255,s.var/255,s.ao/255,{x,y,0},eye,key,glow,power)*255;
}
struct Matrix{
 float a[8];
 void read(istream& f){for(auto &q:a)f>>q;assert(f);}
 pair<float,float> operator()(float x,float y) const{
  float k=a[6]*x+a[7]*y+1;
  return {(a[0]*x+a[1]*y+a[2])/k,(a[3]*x+a[4]*y+a[5])/k};
 }
};
