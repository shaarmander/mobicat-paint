// One channel for each independent degree of freedom, sampled every millisecond.
// Key times are percentages so the same motion can be stretched without editing it.
struct Gesture {
    struct Key { float t, x, y, push, yaw, tilt, roll; };
    string name;
    int ms=0;
    float diameter=0, alpha=0;
    V color;
    bool carry=false;
    vector<Key> keys;
    size_t segment=0;

    void begin(stringstream &in) {
        string pigmentName, tail;
        int duration;
        float strength;
        if(!(in>>name>>pigmentName>>strength>>diameter>>duration) || in>>tail ||
           name.size()>64 || name.find_first_not_of("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-")!=string::npos ||
           !(strength>=0 && strength<=100 && diameter>=1 && diameter<=500) ||
           duration<2 || duration>30000)
            throw runtime_error("gesture label RRGGBB strength diameter duration_ms");
        carry=pigmentName=="carry";
        color=carry?V{}:rgb(pigmentName);
        alpha=.01f*strength;
        ms=duration;
        keys.clear();
        segment=0;
    }

    void append(stringstream &in) {
        Key k;
        string tail;
        if(!(in>>k.t>>k.x>>k.y>>k.push>>k.yaw>>k.tilt>>k.roll) || in>>tail ||
           !(k.t>=0 && k.t<=100 && abs(k.x)<=3000 && abs(k.y)<=3000 &&
             k.push>=0 && k.push<=1 && abs(k.yaw)<=720 && abs(k.tilt)<=65 && abs(k.roll)<=360) ||
           (keys.empty()? k.t!=0 : (k.t-keys.back().t)*ms<99.9f))
            throw runtime_error("at percent x y pressure yaw tilt roll (start at 0, separate by >=1 ms)");
        keys.push_back(k);
    }

    // Shape-preserving cubic interpolation. Zero slope at a reversal or hold.
    Key sample(float tick) {
        float t=100.f*tick/ms;
        while(segment+2<keys.size() && t>keys[segment+1].t) ++segment;
        auto channel=[&](float Key::*member){
            auto slope=[&](size_t i){
                return (keys[i+1].*member-keys[i].*member)/(keys[i+1].t-keys[i].t);
            };
            auto tangent=[&](size_t i){
                if(i==0)return slope(0);
                if(i+1==keys.size())return slope(i-1);
                float a=slope(i-1),b=slope(i);
                return a*b<=0?0.f:2*a*b/(a+b);
            };
            const Key &a=keys[segment],&b=keys[segment+1];
            float dt=b.t-a.t,u=sat((t-a.t)/dt);
            return a.*member+(b.*member-a.*member)*u*u*(3-2*u)
                +dt*u*(1-u)*((1-u)*tangent(segment)-u*tangent(segment+1));
        };
        return {t,channel(&Key::x),channel(&Key::y),channel(&Key::push),
                channel(&Key::yaw),channel(&Key::tilt),channel(&Key::roll)};
    }
};
