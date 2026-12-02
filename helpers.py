from pathlib import Path
import csv, io, json, html, hashlib, math, urllib.request, time, sys
START,END='2018-01-01','2025-12-31'
CACHE=Path(sys.argv[sys.argv.index('--cache')+1]) if '--cache' in sys.argv else None
sources={}
def get(name,url):
 if CACHE:
  r=(CACHE/name).read_bytes()
 else:
  for k in range(3):
   try:
    r=urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Portfolio-analytics/1.0'}),timeout=50).read();break
   except OSError:
    if k==2:raise
    time.sleep(2**k)
 sources[name]={'url':url,'retrieval_sha256':hashlib.sha256(r).hexdigest()}
 return r
def fred(s):
 r=get(s+'.csv',f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={s}&cosd={START}&coed={END}')
 d={}
 for x in csv.DictReader(io.StringIO(r.decode('utf-8-sig'))):
  y=x['observation_date'];v=x[s]
  if v not in ('','.'):
   assert y not in d
   d[y]=float(v)
 assert len(d)>20 and all(math.isfinite(v) for v in d.values())
 return d
def save(p, title, description, columns, rows, results):
 (p/'provenance.json').write_text(json.dumps(sources,indent=2)+'\n')
 (p/'summary.json').write_text(json.dumps(results,indent=2,allow_nan=False)+'\n')
 with (p/'results.csv').open('w',newline='') as t:
  w=csv.writer(t);w.writerow(columns);w.writerows(rows)
 th=''.join(f'<th scope="col">{html.escape(str(k))}</th>' for k in columns)
 tr=''.join('<tr>'+''.join('<td>'+html.escape(str(k))+'</td>' for k in row)+'</tr>' for row in rows)
 (p/'index.html').write_text(f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{title}</title><style>body{{font:16px/1.55 system-ui;margin:2rem auto;padding:0 1rem;max-width:900px;background:#eff5f1;color:#173826}}section{{overflow:auto}}table{{border-collapse:collapse;width:100%;background:#fff}}td,th{{text-align:left;padding:.55rem;border-bottom:1px solid #ddd}}a{{color:#116747}}</style><main><h1>{title}</h1><p>{description}</p><section><table><caption>Historical evaluation results</caption><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></section><p><a href="results.csv">Evaluation CSV</a> · <a href="provenance.json">Data provenance</a> · <a href="summary.json">Results JSON</a></p></main></html>''',encoding='utf-8')
