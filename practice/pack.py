"""Compact an empirical catalog for use on machines without the practice images."""
import argparse
import json
from pathlib import Path

def export(folder,path):
    data=json.loads((folder/'catalog.json').read_text())
    rows=[]
    for item in data['swatches']:
        if item['kind']=='depletion':continue
        obs=item['observations'][0]
        obs={k:obs[k] for k in ['widths','centers','continuity','fill','contacts','clipped']}
        row={k:item[k] for k in ['ground','kind','id','move']}
        rows.append(dict(row,observations=[obs]))
    payload={k:data[k] for k in ['profile','units','length_mm','version']}
    def records(group):
        return '[\n'+',\n'.join(json.dumps(row,separators=(',',':')) for row in group)+'\n]'
    path.write_text(json.dumps(payload,indent=2)[:-2]+',\n  "swatches": '+records(rows)+
                    ',\n  "short": '+records(data['short'])+'\n}\n')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('path',type=Path)
    args=parser.parse_args()
    export(args.folder,args.path)
