// Shared between the offline CPU renderer and the WebGL2 light inspector.
// Coordinates in cm in the tilted painting frame. Positive Y points down the image.
float saturate(float a) {return min(1.0f,max(0.0f,a));}
float ggx(vec3 n,vec3 v,vec3 l,float alpha){
    vec3 h=normalize(v+l);
    float nv=max(0.04f,dot(n,v)),nl=saturate(dot(n,l)),nh=saturate(dot(n,h));
    float a2=alpha*alpha,d=1.0f+(a2-1.0f)*nh*nh;
    float vis=0.5f/max(0.00001f,nl*sqrt(a2+(1.0f-a2)*nv*nv)+nv*sqrt(a2+(1.0f-a2)*nl*nl));
    float f=1.0f-saturate(dot(v,h));
    float fresnel=0.039f+0.961f*f*f*f*f*f;
    return nl*vis*fresnel*a2/(3.141593f*d*d);
}
vec3 oilLight(vec3 pigment,vec3 normal,float wet,float variance,float ao,
              vec3 point,vec3 eye,vec3 lamp,float pulse,float power) {
    vec3 k=lamp-point;
    vec3 l=normalize(k),v=normalize(eye-point);
    vec3 fill=normalize(vec3(104.0f,-29.0f,83.0f)-point);
    vec3 rim=normalize(vec3(-129.0f,-7.0f,23.0f)-point);
    float key=power*min(1.39f,1.0f+0.45f*(29800.0f/max(6000.0f,dot(k,k))-1.0f));
    float alpha=0.104f+0.198f*(1.0f-wet)+0.113f*variance;
    float spec=ggx(normal,v,l,alpha)*key;
    float blue=ggx(normal,v,fill,alpha+0.039f);
    float rose=ggx(normal,v,rim,alpha+0.036f);
    float a=saturate(dot(normal,l))*key;
    float b=saturate(dot(normal,fill));
    float c=saturate(dot(normal,rim))*pulse;
    vec3 light=vec3(.349f,.351f,.389f)+vec3(.797f,.712f,.629f)*a+
         vec3(.161f,.221f,.29f)*b+vec3(.088f,.006f,.026f)*c;
    vec3 scatter=pigment*light*(1.0f-.38f*ao);
    vec3 glint=(vec3(1.0f,.907f,.76f)*spec+vec3(.28f,.51f,.74f)*blue+
                vec3(.66f,.04f,.156f)*(rose*pulse))*(.061f+.883f*wet);
    vec3 col=max(scatter-vec3(.026f,.026f,.026f),vec3(0.0f,0.0f,0.0f))*(1.0f/.956f);
    return pow(col,vec3(.64516f,.64516f,.64516f)) + glint/(vec3(.56f,.56f,.56f)+glint);
}
