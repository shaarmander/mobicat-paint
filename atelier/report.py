"""Bundle the generated study and its audit evidence without the large scene files."""
import argparse
from pathlib import Path
from html import escape
import json
from zipfile import ZipFile, ZIP_DEFLATED


HEADER="""<!DOCTYPE html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Studio record · Mobicat Paint</title>
<style>
*{box-sizing:border-box}body{margin:auto;max-width:1024px;padding:5vw 4vw;background:#0f252c;color:#fff4d8;
font:17px/1.55 system-ui,sans-serif}h1,h2{font:normal clamp(31px,5vw,54px)/1.2 Georgia,serif;margin:.5em 0}
h2{margin-top:1.4em}a{color:#8ee2ce}nav,small{font:15px/1.6 monospace;color:#ffbd69}img{width:100%;display:block}
section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,255px),1fr));gap:16px}
article{margin:26px 0}figure{margin:0;padding:12px;background:#19363d}figcaption{padding-top:.45em}
.pick{outline:2px solid #8ee2ce}p{max-width:68ch;color:#c5d4d4}summary{cursor:pointer;padding:.8em 0;
border-top:1px solid #476167}details{margin-top:15px}strong{color:#8ee2ce}td,th{padding:8px;text-align:left}
table{border-collapse:collapse}td{border-top:1px solid #476167}</style><body>
<nav>MOBICAT PAINT &nbsp; / &nbsp; 04 &nbsp; · &nbsp; <a href="#tide">Low Tide</a> &nbsp; · &nbsp;
<a href="#amber">Amber Hour</a> &nbsp; · &nbsp; <a href="#transfer">Transfer</a></nav>
<h1>Studio record</h1><p>Two original paintings share one notebook. The artist supplies the paths and the
questions. Each alternative starts with an identical copy of the wet canvas. Open a decision to see
the candidates. A mint border marks the winner. Click a checkpoint for its full unlit image.</p>"""


def figure(path,caption,pick=False):
    path=escape(path)
    cls=' class="pick"' if pick else ''
    return (f'<figure{cls}><a href="{path}"><img alt="{escape(caption)}" src="{path}"></a>'
            f'<figcaption>{escape(caption)}</figcaption></figure>')


def build(root,dest):
    html=[HEADER]
    for name,title in [('tide','Low Tide'),('amber','Amber Hour')]:
        rows=[json.loads(r) for r in (root/name/'journal.jsonl').read_text().splitlines()]
        html.append(f'<article id="{name}"><h2>{title}</h2><section>')
        for r in rows:
            if r['kind']=='view':
                html.append(figure(name+'/'+r['image'],f"{r['strokes']} · {r['heading']}"))
        html.append('</section>')
        for r in rows:
            if r['kind']=='critique':
                html.append(f"""<p><small>AFTER {r['after']} STROKES</small><br>{escape(r['observation'])}
                          <br><strong>{escape(r['decision'])}</strong></p>""")
            if r['kind']=='choice':
                folder=name+'/'+r['folder']+'/'
                html.append(f"""<details open><summary>{escape(r['task'].capitalize())} · {r['chosen']}% flow</summary>
                    <p>Requested response {r['requested']:.3f}. Height figures show added oil at the 90th percentile.</p>""")
                if r['source']:
                    html.append(f"<p>Retrieved from {escape(r['source']['source'])}.</p>")
                html.append('<section>'+figure(folder+'before.png','Before'))
                for test in r['errors']:
                    f=test['flow']
                    label=f"{f}% · {test['color_step']:.3f} response · +{test['raise_um']:.1f} µm"
                    html.append(figure(folder+f'flow-{f}.png',label,f==r['chosen']))
                html.append('</section></details>')
            if r['kind']=='edit':
                html.append(f"""<details open><summary>{escape(r['title'])} · {escape(r['choice'])}</summary>""")
                if r.get('crops'):
                    html.append('<p>Lower loss is better for this decision.</p><section>')
                    for k,crop in r['crops'].items():
                        html.append(figure(name+'/'+crop,f"{k} · {r['loss'][k]:.3f} loss",k==r['choice']))
                    html.append('</section>')
                else:
                    html.append('<p>The existing painting met the goal. No extra marks were tested.</p>')
                html.append('</details>')
        html.append(f"""<p><a href="{name}/journal.jsonl">Decision log</a> ·
                     <a href="{name}/oil.paint">Score</a> · <a href="{name}/audit.log">Oil audit</a></p></article>""")
    results=json.loads((root/'transfer/report.json').read_text())
    html.append("""<h2 id="transfer">Six more wet passages</h2><p>Absolute error for the same requested color
    response of 0.320. Both marks in each pair start on the same ground. The notebook stays frozen.
    This test covers one task and one round brush.</p><table><tr><th>Ground</th><th>Full flow</th><th>Recall</th></tr>""")
    for row in results['pairs']:
        known=row['learned_error']
        result=f'{known:.3f}' if known is not None else 'No match'
        html.append(f"<tr><td>#{escape(row['ground'])}</td><td>{row['default_error']:.3f}</td><td>{result}</td></tr>")
    html.append("""</table><p><a href="transfer/report.json">All six pairs</a> ·
    <a href="lessons/lessons.json">Notebook export</a> · <a href="timings.json">Run time</a></p></body></html>""")
    with ZipFile(dest,'w',compression=ZIP_DEFLATED) as out:
        out.writestr('index.html','\n'.join(html))
        for folder in ('tide','amber','lessons','transfer'):
            for p in sorted((root/folder).rglob('*')):
                if p.is_file() and (p.suffix in {'.png','.jsonl','.json','.paint'} or p.name=='audit.log'):
                    out.write(p,p.relative_to(root))
        for name in ('timings.json','memory.db'):out.write(root/name,name)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('dest',type=Path)
    args=cli.parse_args()
    build(args.root,args.dest)
