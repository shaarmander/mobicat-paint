import os
from pathlib import Path
s=open('../studio/reel15/surface.cpp').read()
s=s.replace('#include "../linen.h"','#include "../studio/linen.h"')
for a,b in [('10000,T=40,R=5','6000,T=24,R=3'),('.000000625f','0.000001736111111f'),('N,.1f','N,1.f/6'),('+.5f)*.1f','+.5f)/6'),('c.pitch=.1f','c.pitch=1.f/6'),('q.x*=10;q.y*=10;q.w*=5','q.x*=6;q.y*=6;q.w*=3'),('q.w*50','q.w*(250.f/3)'),('h.width*5','h.width*3'),('q.w*25','q.w*41.66667f'),('q.w/(h.half*40','q.w/(h.half*24'),('lag)/25.f','lag)/41.66667f'),('rad/(5*m','rad/(3*m'),('east)*.02f','east)*.012f'),('south)*.02f','south)*.012f'),('h.width*10+8','h.width*6+8'),('h.clock*10','min(65535.f,h.clock*10)')]:s=s.replace(a,b)
s=s.replace('m.special=i==12||i==317||i==531||i==699;', 'm.special=centers.count(i);').replace('void crop(', 'map<int,pair<int,int>> centers;\nvoid crop(')
s=s[:s.index(' int cx=a==')]+''' int cx=centers[a].first,cy=centers[a].second;
 int w=1176,h=2376;
'''+s[s.index(' int x0=max(0,cx'):]
s=s.replace('int x0=max(0,cx-w/2),y0=max(0,cy-h/2);','int x0=clamp(cx-w/2,0,N-w),y0=clamp(cy-h/2,0,N-h);')
s=s.replace('int limit=argc>1?atoi(argv[1]):790;','int limit; ifstream ins("heroes"); ins>>limit;int ii,xx,yy;while(ins>>ii>>xx>>yy)centers[ii]={xx,yy};').replace('if(i==10||i==99||i==350||i==640||i==limit-1)','if(false)')
s=s[:s.index(' if(limit==790)')]+''' still("native.ppm",1);still("final.ppm",3);
 cerr<<"finished "<<omp_get_wtime()-t0<<endl;
}
'''
s=s.replace('#pragma omp parallel for schedule(dynamic,32)','#pragma omp parallel for schedule(dynamic,32) if(m.bins.size()>150)').replace('schedule(dynamic,24) reduction','schedule(dynamic,24) if(m.bins.size()>150) reduction').replace('schedule(dynamic,4)','schedule(dynamic,4) if(m.bins.size()>150)')
s=s.replace('vector<Contact> hits;', 'vector<Contact> hits;').replace('in.read((char*)m.roots.data(),h.m*sizeof(Root));assert(in);','static map<int,vector<Root>> cache;if(!cache.count(h.tool)){in.read((char*)m.roots.data(),h.m*sizeof(Root));cache[h.tool]=m.roots;}else m.roots=cache[h.tool];assert(in);')
# Replace the film transfer pass while retaining the upstream rod and contact model.
s=s[:s.index('// Transport the yielding')]+ '#include "wet.inc"\n#include "strategy.inc"\n' + s[s.index('// Finite-area'):]
s=s.replace('rack(m);deposit(m);squeeze(m);','if(!wetfilm::paint(m))continue;')
s=s.replace(' setup();',' wetfilm::start(); setup();')
s=s.replace('cerr<<setprecision(12)<<"wet uL "','wetfilm::audit(volume);\n cerr<<setprecision(12)<<"wet uL "')
# Store unlit reflectance and normal statistics alongside the legacy shaded film.
s=s.replace('void movie(Mark& m,ofstream& out){',Path('../studio/easel/relief.inc').read_text()+'\nvoid movie(Mark& m,ofstream& out){')
s=s.replace('int header[]={m.l/R,m.t/R,W,H};','record_oil(m.l/R,m.t/R,W,H); int header[]={m.l/R,m.t/R,W,H};')
s=s.replace(' setup();',' setup(); record_oil(0,0,V,V);')
# Keep macro patch names, trace and material stream contiguous on abstention.
s=s.replace('for(int i=0;i<limit;i++){','int outputIndex=0;for(int i=0;i<limit;i++){')
s=s.replace('m.special=centers.count(i);','m.special=centers.count(i);h.idx=outputIndex;if(m.special)centers[outputIndex]=centers[i];')
s=s.replace('stats<<setprecision(12)<<i<<','stats<<setprecision(12)<<outputIndex++<<')
if os.environ.get('MOBICAT_MODE')=='studio':
    # Cover the largest automatic view including lens drift and filter margins.
    s=s.replace('int w=1176,h=2376;', 'int w=1992,h=3984;')
if Path('plan.json').exists() and __import__('json').loads(Path('plan.json').read_text()).get('atelier')==18:
    s=s.replace('struct Mark{', '#include "gesture18.inc"\nstruct Mark{\n Gesture18 g;')
    s=s.replace('partition(m);if(m.special)', 'wetfilm::observe(m,i);wetfilm::shape18(m);partition(m);if(m.special)')
    s=s.replace('float force=h.pressure*','float force=m.g.press(t)*h.pressure*')
    s=s.replace('float u=r.x/h.half;', 'float u=r.x/h.half;float tilt=m.g.bank(t);')
    s=s.replace('float visc=wet*','contact*=clamp(1+u*tilt*.74f,.35f,1.6f);float visc=wet*')
    s=s.replace('float offset=(r.y*1000', 'float offset=u*q.w*tilt*.16f+(r.y*1000')
    s=s.replace('int w=1992,h=3984;', 'int w=m.g.pixels,h=w*2;')
    s=s.replace('wetfilm::audit(volume);','wetfilm::auditPaintbox(); wetfilm::audit(volume);')
# Allocate a transport halo before binning. The renderer must also
# refresh deposits that flow outside of the swept contact bins.
s=s.replace(' m.l=clamp(m.l/T*T', ' if(flowWindow){m.l-=96;m.t-=96;m.r+=96;m.b+=96;}\n m.l=clamp(m.l/T*T')
s=s.replace('void partition(Mark& m){','bool flowWindow=false;\nvoid partition(Mark& m){')
s=s.replace('partition(m);if(m.special)', 'flowWindow=wetfilm::hasFlow(i);partition(m);if(m.special)')
s=s.replace('if(!m.bins[y*R/T*m.cols+x*R/T].empty())','if(flowWindow||!m.bins[y*R/T*m.cols+x*R/T].empty())')
s='#define MOBICAT_EASEL 1\n'+s
open('surface.cpp','w').write(s)
