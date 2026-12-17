struct Gesture18 {
    double recipe[2][7]{};
    float roll[3]{},lean[3]{},force[3]{};
    float offset=0,error=0,gain=1,reserve=0;
    int pixels=1992;
    bool skip=false;
    static float arc(const float *curve,float t){
        int k=t>.5f;
        float a=2*t-k;
        return lerp(curve[k],curve[k+1],a*a*(3-2*a));
    }
    float bank(float t) const {return sinf(arc(roll,t)*.017453293f);}
    float press(float t) const {
        return arc(force,t)*cosf(.017453293f*arc(lean,t))/.85f;
    }
};
