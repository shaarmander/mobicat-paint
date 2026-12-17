#pragma once
// Shared oil shader, pixel format and palette for both stages.
#include <bits/stdc++.h>
using namespace std;
using U=uint32_t;
constexpr int W=1080,H=1920,S=W*H,N=2000,F=S*3/2;
struct Rgb{
 Rgb(float x=0,float y=0,float z=0):r(x),g(y),b(z){}
 float r=0,g=0,b=0;
 Rgb operator+(Rgb a)const{return {r+a.r,g+a.g,b+a.b};}
 Rgb operator-(Rgb a)const{return {r-a.r,g-a.g,b-a.b};}
 Rgb operator*(float a)const{return {r*a,g*a,b*a};}
 float y()const{return .26f*r+.61f*g+.13f*b;}
 U pack()const{
  auto k=[](float v){return U(clamp(v+.5f,0.f,255.f));};
  return (k(r)<<16)|(k(g)<<8)|k(b);
 }
};
inline Rgb rgb(U c){return {float(c>>16&255),float(c>>8&255),float(c&255)};}
inline float sat(float x){return clamp(x,0.f,1.f);}
inline float square(float v){return v*v;}
inline int at(int x,int y){return clamp(y,0,H-1)*W+clamp(x,0,W-1);}
static inline U avg(U a,U b){return (a&b)+(((a^b)&0xfefefe)>>1);}
void yuv(const U* __restrict p,unsigned char* __restrict dst){
 for(int j=0;j<S;j++){
  int r=(p[j]>>16)&255,g=(p[j]>>8)&255,b=p[j]&255;
  dst[j]=16+((47*r+157*g+16*b+128)>>8);
 }
 for(int k=0;k<H;k+=2){
  const U*row=p+k*W;
  auto *u=dst+S+k*W/4,*v=u+S/4;
  for(int x=0;x<W/2;x++){
   U c=avg(avg(row[2*x],row[2*x+1]),avg(row[2*x+W],row[2*x+W+1]));
   int r=(c>>16)&255,g=(c>>8)&255,b=c&255;
   u[x]=128+((-26*r-86*g+112*b+128)>>8);
   v[x]=128+((112*r-102*g-10*b+128)>>8);
  }
 }
}
#include "lighting.inc"
#include "palette.inc"
#include "bench.inc"
