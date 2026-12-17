#pragma once
struct V {
    float x=0,y=0,z=0;
    V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
    V operator*(float t)const{return {x*t,y*t,z*t};}
    V operator/(float t)const{return *this*(1/t);}
    float norm()const{return sqrtf(x*x+y*y+z*z);}
    float length()const{return sqrtf(x*x+y*y);}
};
