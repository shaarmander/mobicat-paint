"""Local experience. No user image, credentials, executable code or global state."""
from io import BytesIO
import json
import math
from pathlib import Path
import sqlite3
from practice.brushes import fingerprint

def encode(image):
    out=BytesIO()
    image.save(out,format='PNG')
    return out.getvalue()

class Notebook:
    def __init__(self,path):
        self.path=Path(path)
        self.version=fingerprint()
        with self.open() as c:
            c.execute("""CREATE TABLE IF NOT EXISTS lessons(
                id INTEGER PRIMARY KEY, engine TEXT, source TEXT, task TEXT,
                brush TEXT, context TEXT, results TEXT, advice TEXT,
                before BLOB, after BLOB)""")

    def open(self):
        return sqlite3.connect(self.path)

    def remember(self,source,ctx,results,advice,before,after):
        with self.open() as c:
            return c.execute('INSERT INTO lessons VALUES(NULL,?,?,?,?,?,?,?,?,?)',
                 (self.version,source,ctx['task'],ctx['brush'],json.dumps(ctx,allow_nan=False),
                  json.dumps(results,allow_nan=False),advice,encode(before),encode(after))).lastrowid

    def recall(self,ctx,limit=4):
        """Find previous solutions in comparable paint, with provenance."""
        hits=[]
        with self.open() as c:
            rows=c.execute('''SELECT id,source,context,results,advice FROM lessons
                        WHERE engine=? AND task=? AND brush=? ORDER BY id DESC''',
                        (self.version,ctx['task'],ctx['brush']))
            for ident,source,old,report,tip in rows:
                q=json.loads(old)
                if (ctx['wet']>1)!=(q['wet']>1):continue
                distance=(abs(q['value']-ctx['value'])/.32+
                          abs(q['amount']-ctx['amount'])/.25+
                          abs(math.log((q['wet']+4)/(ctx['wet']+4)))/2+
                          abs(math.log(q['width']/ctx['width']))+
                          abs(q['contact']-ctx['contact'])/.32+
                          abs(q['light']-ctx['light'])/.4)
                if distance>2.5:continue
                result=json.loads(report)
                hits.append(dict(id=ident,source=source,distance=distance,
                                 flow=result['chosen'],advice=tip,errors=result['errors']))
        return sorted(hits,key=lambda v:v['distance'])[:limit]

    def export(self,folder):
        folder=Path(folder)
        folder.mkdir(exist_ok=False)
        with self.open() as c:
            rows=c.execute('SELECT * FROM lessons ORDER BY id')
            data=[]
            for key,engine,source,task,brush,ctx,report,note,before,after in rows:
                for side,png in [('before',before),('after',after)]:
                    (folder/f'{key}-{side}.png').write_bytes(png)
                data.append(dict(id=key,engine=engine,source=source,context=json.loads(ctx),
                                 results=json.loads(report),advice=note))
        (folder/'lessons.json').write_text(json.dumps(data,indent=2))
