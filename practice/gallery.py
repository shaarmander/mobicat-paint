"""Write a stand-alone swatch book. All images are native material samples."""
import argparse
import base64
import json
from pathlib import Path
from .brushes import RACK
from .plan import profile

STYLE="""
*{box-sizing:border-box}body{margin:0;background:#f6f2ea;color:#152c34;font:17px/1.45 system-ui,sans-serif}
header{background:#11272f;color:#fff7e6;padding:40px 0 32px}main,.wrap{width:min(960px,92%);margin:auto}
small,.cap{font:600 12px/1.5 ui-monospace,monospace;letter-spacing:1px;text-transform:uppercase}
header small{color:#ffbd69}h1,h2,h3{font:normal 46px/1.05 Georgia,serif;margin:15px 0}
h2{font-size:34px;margin-top:32px}h3{font-size:26px}header p{color:#c0d3d4}p{max-width:730px}
a{color:inherit}nav{display:flex;gap:22px;font-size:15px;color:#8be2cb;flex-wrap:wrap}
.metrics{display:flex;gap:5vw;flex-wrap:wrap;margin:24px 0}
.metrics b{font:normal clamp(30px,5vw,53px) Georgia,serif;display:block}
.metrics div:last-child{color:#8be2cb}
details{border-top:1px solid #cfcac0}summary{cursor:pointer;padding:15px 2px;font-weight:600}
summary span{float:right;font-weight:500;font-size:15px;font-variant-numeric:tabular-nums}
[open]>summary{color:#096b68}summary:hover{color:#087067}article{padding:0 0 20px 0}
.row{display:grid;grid-template-columns:repeat(2,1fr);gap:14px}
figure{margin:0;min-width:0}figure img{display:block;width:100%;height:auto;aspect-ratio:2.2;object-fit:cover}
figcaption{padding:8px 0 12px}figcaption strong{display:block}.note,figcaption{font-size:15px}
.note{color:#48616a}.samples{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(275px,100%),1fr));gap:20px}
.samples img{aspect-ratio:1.45}.samples div{font-variant-numeric:tabular-nums}
footer{margin:45px 0 55px;border-top:1px solid #cfcac0;padding-top:16px}
@media(max-width:560px){body{font-size:16px}h1{font-size:38px}header{padding:26px 0}.row{gap:6px}summary span{font-size:13px}
figcaption, .note{font-size:14px}.metrics{gap:22px}.samples img{aspect-ratio:1.42}}
"""
def picture(file,alt):
    data=base64.b64encode(file.read_bytes()).decode()
    return f'<img alt="{alt}" loading="lazy" src="data:image/png;base64,{data}">'

def widths(q):
    return ' · '.join(f'{w:.2f}' for w in q)+' mm'

def description(m):
    return (f'{m["pressure"]:.2f} pressure · {m["speed"]} mm/s<br>'
            f'{m["tilt"]}° tilt · {m["roll"]}° roll · {m["turn"]}° turn')

def make(root,output):
    folder=root/'validation'
    tests=json.loads((folder/'results.json').read_text())
    book=json.loads((root/'skills/catalog.json').read_text())
    old,new=tests['summary']['mean_mae_mm']
    wins=tests['summary']['wins']
    html=[f"""<!doctype html><html lang=en><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>Mobicat Paint · Oil practice book</title><style>{STYLE}</style>
<header id="top"><div class=wrap><small>Mobicat Paint　/　Oil study 04 A+B</small>
<h1>Learning the brush</h1>
<p>Nine brushes went through 351 exercises on three surfaces and 48 short strokes.
The artist then requested 16 new marks. Practice brought {wins} closer to the intended widths.</p>
<div class=metrics><div><small>By brush size</small><b>{old:.2f} mm</b></div>
<div><small>After practice</small><b>{new:.2f} mm</b></div></div>
<p>Mean absolute width error across 48 measurements per controller.</p>
<nav><a href="#marks">16 comparisons</a><a href="#rack">Brush rack</a><a href="#method">Method</a></nav>
</div></header><main><h2 id="marks">The test marks</h2>
<p>Open a row to compare the same request before and after practice. Each number on the right is the average width error. Lower is better.</p>"""]
    rows=tests['tests']
    for a,b in zip(rows[::2],rows[1::2]):
        name=a['name']
        hint=' open' if name=='Lock' else ''
        target=widths(a['intent']['widths'])
        html.append(f"""<details{hint}><summary>{name}<span>{a['mae']:.2f} → {b['mae']:.2f} mm</span></summary>
        <article><p>Requested widths on {a['intent']['ground']} ground<br><strong>{target}</strong></p><div class=row>""")
        for entry in [a,b]:
            tag='By size' if entry==a else 'After practice'
            m=entry['move']
            _,head,hair,_,_=RACK[m['brush']]
            pic=picture(folder/(name+'-'+entry['side']+'.png'),tag+' '+name)
            html.append(f"""<figure><figcaption class=cap>{tag}</figcaption>{pic}
<figcaption><strong>{widths(entry['observed'])}</strong>{hair.title()} {head}<br>
<span class=note>{description(m)}</span></figcaption></figure>""")
        html.append('</div></article></details>')
    html.append("""<h2 id="rack">Brush rack</h2><p>Open a brush to browse its practice swatches. The three widths describe the early, middle and late stroke. Split loads carry two pigments. Depletion trials show the oil deposited on each of three pulls without reloading.</p>""")
    for name,(d,head,hair,n,wear) in reversed(RACK.items()):
        html.append(f'<details><summary>{name.title()}<span>{hair.title()} {head} · {d/4:.2f} mm</span></summary><article class=samples>')
        for r in book['swatches']:
            m=r['move']
            if m['brush']!=name:continue
            o=r['observations'][0]
            desc=r['kind'] if r['kind']!='single' else m['profile']
            values=widths(profile(o['widths']))
            if desc=='depletion':
                values=' · '.join(f"{sample['deposit_nl']:.1f}" for sample in r['observations'])+' nL'
            html.append(f"""<figure><figcaption class=cap>{r['id']:03}　{r['ground']} / {desc}</figcaption>
{picture(root/'skills'/r['image'],name+' '+desc)}
<figcaption><strong>{values}</strong><div class=note>{description(m)}<br>
{o['fill']:.0%} fill · {o['pickup_nl']:.1f} nL pickup</div></figcaption></figure>""")
        html.append('</article></details>')
    html.append("""<footer id="method"><h2>How to read the marks</h2>
<p>The first controller chooses the nearest nominal diameter and uses a typical pressure curve for an even stroke, taper or petal. The second searches measured brush movements, then compensates for sideways drift. Both paint with the same 3E.1 portrait oil settings.</p>
<p>Widths come from material color sampled across the path, before lighting. A cell counts once its color has shifted at least 20% of the way from ground to paint in RGB distance. We measure the envelope between its outer marks. Fill measures how much of that span contains paint.</p>
<p>We average the sections around 20%, 50% and 80% of the intended path, then compare those widths with the three requests. A separate test measures short-stroke endpoints. The nominal spatial sampling interval is 0.0625 mm. Values are simulated and rounded.</p>
<p>The images show unlit oil samples cropped to the central portion of the same physical window. A narrower width error alone says little about expression, composition or color harmony.</p><a href="#top">Back to the top ↑</a></footer></main></html>""")
    output.write_text(''.join(html),encoding='utf-8')

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('folder',type=Path)
    cli.add_argument('output',type=Path)
    args=cli.parse_args()
    make(args.folder,args.output)
