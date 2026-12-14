"""A new mark-by-mark oil sketch. All paths and width requests are authored here."""
import argparse
import json
from pathlib import Path
import numpy as np
from .plan import Intent, PracticeBook
from .brushes import score
from .takes import capture, poses

def draw(book, dest):
    moves=[]
    records=[]
    def mark(ink,w,*xy,other=None,ground='dry',keep=False):
        pts=(np.array(xy).reshape(-1,2)+410).tolist()
        widths=np.array((w,w,w) if np.isscalar(w) else w)*.25
        plan=book.plan(Intent(tuple(widths),ground,split=bool(other)),pts)
        moves.append(plan.actions(ink,other,tempo=1.5,service=not keep))
        records.append(dict(ink=ink,swatch=plan.source,brush=plan.move.brush,
                            widths=widths.tolist(),warnings=plan.warnings))
    # Low, cool cushion. Leave the outer linen exposed.
    mark('173e52',30, 23,119, 58,128, 110,130, 152,118)
    mark('136276',22, 22,115, 39,115, 82,126, 132,122, 165,111)
    mark('15384b',16, 34,120, 86,126, 133,121)
    mark('1b8690',(13,13,4), 48,140, 83,144, 112,142, 134,137)
    mark('75b7ae',(4,3,1), 21,129, 34,135, 57,138)
    # The arch of the back is carried by the direction of the filbert.
    mark('ca521f',39, 77,74, 98,55, 118,55, 138,68, 142,88, 135,104)
    mark('e56d1e',36, 84,89, 103,72, 122,74, 132,94, 115,110)
    mark('ba4319',31, 75,101, 98,102, 129,95)
    mark('ffac3a',23, 82,64, 99,51, 115,50, 136,61, 145,78)
    mark('ffc457',(8,8,2), 83,54, 103,43, 120,44, 136,54)
    mark('e77d21',22, 85,80, 99,65, 115,63, 132,73)
    mark('ad3c21',(11,10,3), 98,46, 102,54, 103,68)
    mark('a53520',(12,10,3), 120,47, 117,53, 116,61, 112,71)
    mark('ae411c',(14,11,4), 138,57, 130,62, 123,73)
    mark('94311e',(11,10,4), 149,76, 144,75, 136,78, 130,86)
    mark('bf4719',(7,5,2), 153,91, 144,93, 135,100)
    mark('f5a23d',14, 86,85, 103,77, 119,79, 127,91)
    # Two triangular ears and an orange crown, tipped a little to the right.
    mark('b33f20',(4,12,14), 29,53, 31,68, 36,84)
    mark('ee7b21',(4,11,12), 30,53, 41,61, 54,69)
    mark('db5242',(3,7,10), 33,60, 40,69, 42,78)
    mark('a63225',(4,9,13), 82,42, 84,57, 84,75)
    mark('ec681c',(3,10,11), 83,42, 72,53, 64,66)
    mark('ed7351',(3,6,10), 80,49, 78,57, 76,65)
    mark('ffb74a',(2,2,1), 67,58, 77,47, 82,42)
    mark('dc591a',28, 42,84, 55,76, 72,73, 85,83)
    mark('ee8929',27, 44,99, 67,95, 83,93)
    mark('ffad40',21, 38,87, 49,76, 65,71, 78,75)
    mark('d85a18',(10,10,3), 37,76, 48,72, 58,74)
    mark('ae361e',(7,6,1.8), 46,70, 52,74, 57,81)
    mark('b43c1d',(7,6,1.6), 58,65, 61,71, 63,79)
    mark('b23b1e',(7,6,2), 70,65, 70,73, 68,77)
    mark('c8471d',(8,5,2), 37,91, 42,92, 48,95)
    # Soft cheek and ivory bib.
    mark('ffd887',18, 48,102, 60,103, 76,99, 85,88)
    mark('fff0bf',(6,14,14), 65,77, 65,86, 66,99)
    mark('fff2c5',11, 51,100, 58,103, 66,100, 78,96)
    mark('ffe1a0',12, 82,100, 90,94, 93,84)
    mark('fff1c2',12, 76,109, 87,107, 100,101)
    # A tail wrapping round the muzzle. Two colors laid on one brush.
    mark('d1541e',18, 147,95, 138,109, 120,117, 95,120, 68,119)
    mark('f99825',14, 145,99, 130,111, 105,116, 81,116, 56,115,other='f5b542')
    mark('bc411e',(8,7,3), 131,106, 134,112, 136,118)
    mark('ad3419',(9,7,3), 114,111, 117,116, 118,124)
    mark('b83919',(8,6,3), 98,112, 100,117, 100,124)
    mark('fff0c3',15, 77,116, 61,116, 47,113, 39,109)
    mark('ffdc85',8, 61,119, 77,119, 90,119)
    mark('fff4c1',7, 48,114, 62,118, 78,117)
    mark('fffbdb',(7,6,3), 37,109, 52,116, 64,117)
    mark('f5bd78',(3,2,1), 47,114, 64,121, 81,120)
    mark('ffc15a',(3,2,1), 93,71, 112,70, 123,75, 130,84)
    mark('fee2a1',(2.5,1.8,1), 122,122, 136,116, 146,103)
    mark('f29135',(4,3,1.4), 47,63, 53,65, 58,67)
    # A calligraphic shadow, followed by the expression.
    mark('bd5129',(3,2,1), 38,104, 47,109, 61,110)
    mark('d88531',(2,1.5,1.1), 43,86, 47,87, 53,87, 60,84)
    mark('411f25',(2.5,2.2,1.1), 45,87, 49,89, 54,89, 59,86)
    mark('542020',(2.5,2.3,1.1), 72,84, 77,86, 83,84, 86,80)
    mark('fdb54b',(1.6,1.5,1), 73,81, 77,82, 82,81, 86,77)
    mark('e07c48',(1.8,1.5,.8), 47,92, 52,93, 57,91)
    mark('842934',3.1, 63,95, 67,97, 71,93)
    mark('dc6162',2.2, 64,94, 67,94, 70,93)
    mark('501d2b',1.3, 67,97, 68,100, 66,102, 62,102)
    mark('501d2b',1.3, 68,100, 71,102, 75,100)
    # Diminishing charge across the whiskers.
    for n,pts in enumerate([(55,99,40,97,24,98,15,100),(54,101,33,102,19,108),
                            (56,103,42,107,29,116),(77,95,94,88,108,87),
                            (77,97,94,95,112,97),(78,99,89,100,101,105)]):
        mark('fff9db',1.15,*pts,keep=n not in (0,3))
    mark('c87447',1.2, 60,97, 61,97.3)
    mark('c87447',1.2, 74,94, 75,94.4)
    mark('ffe280',(2,1.4,.8), 32,68, 30,60, 29,51)
    mark('fff3ab',(2,1.4,.8), 87,55, 84,46, 82,42)
    mark('ffcc68',(2.5,2,1.3), 139,62, 147,71, 150,85)
    mark('205362',(3,2,1), 119,135, 137,128, 147,120)
    # Tiny accents floating in the linen.
    for x,y,r in [(51,41,5),(148,36,7),(162,55,3),(18,76,3)]:
        mark('d98728',1.5,x-r*.68,y, x+r*.68,y)
        mark('d98728',1.7,x,y-r, x,y+r)
    dest.mkdir(exist_ok=False)
    (dest/'choices.json').write_text(json.dumps(records,indent=2))
    cmd=score('dry',''.join(moves))
    (dest/'Nap.paint').write_text(cmd)
    scene=dest/'Nap.scene'
    capture(cmd,scene)
    h=np.array(list(poses(scene)))
    (dest/'still.cam').write_text(f'{len(h)-1} 500 500 0 0 0 180\n')
    print(len(moves),'marks',len(h),'frames',flush=True)

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('book',type=Path)
    cli.add_argument('dest',type=Path)
    args=cli.parse_args()
    draw(PracticeBook(args.book),args.dest)
