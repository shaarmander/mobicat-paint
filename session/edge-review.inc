// Compare the live trial with the pre-pass surface in the direction of the
// original edge. Keep this direction fixed across trials, even if it shifts.
float valueOf(const Point& p){
    auto c=rgb(p);
    return 255.f*sqrtf(.2126f*c.r+.7152f*c.g+.0722f*c.b);
}
Assessment review(Mark &m,const Snapshot &s,bool lost){
    double before=0,after=0,delta=0,drift=0,high=0,drop=0,weight=0;
    int n=0, H=m.b-m.t, W=m.w;
    for(int y=18;y<H-18;y+=5)for(int x=18;x<W-18;x+=5){
        int k=y*W+x,z=(y+m.t)*N+x+m.l;
        if(m.hits[k].p<5)continue;
        float a=valueOf(s.surface[k]), b=valueOf(canvas[z]);
        delta+=difference(s.surface[k],canvas[z]); drift+=b-a; n++;
        if(a>188){high++;drop+=max(0.f,a-b);}
        float dx=valueOf(s.surface[k+8])-valueOf(s.surface[k-8]);
        float dy=valueOf(s.surface[k+8*W])-valueOf(s.surface[k-8*W]);
        float norm=hypotf(dx,dy);
        if(norm<3)continue;
        for(int radius:{6,18}){
            int i=lroundf(radius*dx/norm),j=lroundf(radius*dy/norm);
            int u=i+j*W,v=i+j*N;
            double original=difference(s.surface[k-u],s.surface[k+u]);
            double trial=difference(canvas[z-v],canvas[z+v]);
            before+=original*original;after+=trial*trial;
            weight++;
        }
    }
    double edge=sqrt((after+1)/(before+1)), shift=delta/max(1,n);
    double bias=abs(drift)/max(1,n), fade=drop/max(1.,high);
    double score=abs(edge-(lost?.76:.87))+.012*shift+.03*bias+.004*fade;
    // Retain the original if there is no meaningful seam, or if the gain
    // comes from losing light. The caller rolls back every rejected trial.
    if(weight<16 || before<36*weight || bias>4 || (high>n*.035 && fade>13))
        score+=1000;
    return {score,shift,edge};
}
