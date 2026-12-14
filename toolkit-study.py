"""Print one reproducible workshop study. See TOOLKIT.md for commands."""
import sys

def compare(single=None):
    print('!3.0')
    for j,shape in enumerate(('flat','round','filbert','fan','dagger','comb')):
        if single and single!=shape:continue
        y=500 if single else 87+165*j
        print('tool',shape,112,shape,'nylon')
        print('dip 125572 2.6\ngesture',shape,'carry 100 112 990')
        for t,x,dy,p in [(0,100,6,0),(10,155,12,.31),(31,319,-24,.86),
                         (55,524,27,.43),(76,704,-18,1),(91,831,-4,.34),(100,925,12,0)]:
            print('at',t,x,y+dy,p,0,9,0)
        print('end')

def press(shape,material):
    print('fibers 180\ntool sample 112',shape,material)
    print('dip 155578 1\ngesture press carry 100 112 180')
    for t,x,p in [(0,435,0),(17,437,.29),(48,463,1),(64,486,.96),(89,510,.25),(100,524,0)]:
        print('at',t,x,500,p,0,4,0)
    print('end')

def surfaces():
    print('!2.8\ntool blade 219 knife steel\ndip 185673 2.7')
    for n,y in enumerate([193,804]):
        if n:print('rinse\ndip a53628 2.6')
        print('gesture spread carry 100 219 950')
        for t,x,dy,p,r in [(0,100,30,0,7),(6,118,23,.83,11),(45,437,-22,.98,-11),
                            (87,805,1,.79,-6),(95,866,6,.4,18),(100,915,8,0,27)]:
            print('at',t,x,y+dy,p,0,18,r)
        print('end')
    print('tool foam 215 sponge foam\ndip aa4029 1.6')
    for j in range(5):
        x,y=159+171*j,494+[15,-12,18,-24,12][j]
        print('gesture print carry 100 215 228')
        for t,p in [(0,0),(38,.42+.11*j),(64,.46+.12*j),(100,0)]:
            print('at',t,x,y,p,0,5,18*j-36)
        print('end')
    print('tool cloth 137 rag cotton\ngesture lift carry 100 137 1080')
    for t,x,y,p in [(0,143,827,0),(12,209,816,.72),(45,424,759,.67),
                     (79,656,836,.81),(92,762,783,.61),(100,845,756,0)]:
        print('at',t,x,y,p,0,9,22)
    print('end')

if __name__=='__main__':
    {'compare':compare,'press':press,'surfaces':surfaces}[sys.argv[1]](*sys.argv[2:])
