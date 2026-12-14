// Dimensionless workshop parameters. A fiber is a representative strand.
struct FiberType {
    float gauge,modulus,tip,wick,hold,release,flags,curl;
};
FiberType fiberType(string name) {
    if(name=="hog")       return {1.26f,1.5f,.74f,.68f,.80f,.87f,.62f,.035f};
    if(name=="sable")     return {.98f,1.18f,.27f,1.22f,1.35f,1.06f,0,.009f};
    if(name=="squirrel")  return {.81f,.58f,.33f,1.4f,1.65f,.86f,0,.022f};
    if(name=="nylon")     return {1,1.55f,.70f,.88f,.93f,1,0,.004f};
    if(name=="goat")      return {.94f,.71f,.52f,1.15f,1.23f,.91f,.05f,.047f};
    throw runtime_error("unknown hair material");
}
struct Head {
    float depth, length, crown, convergence, density;
    bool square=false;
};
Head headSpec(string name) {
    if(name=="round")    return {.94f,1.18f,.305f,.66f,1.35f};
    if(name=="flat")     return {.19f,.91f,.012f,0,1,true};
    if(name=="bright")   return {.25f,.53f,.023f,0,1.16f,true};
    if(name=="filbert")  return {.34f,.94f,.174f,.07f,1.22f};
    if(name=="fan")      return {.09f,.92f,.035f,-.65f,.68f,true};
    if(name=="rigger")   return {.83f,2.24f,.18f,.50f,1.08f};
    if(name=="mop")      return {1,1.14f,.23f,.13f,1.84f};
    if(name=="dagger")   return {.16f,1.14f,.42f,0,.96f,true};
    if(name=="deerfoot") return {.76f,.68f,.24f,0,1.44f};
    if(name=="comb")     return {.15f,.88f,.018f,0,.69f,true};
    throw runtime_error("unknown brush shape");
}
struct PadCell {
    float u,v,recess,capacity,deflection=0;
    Film film;
};
