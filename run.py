from pathlib import Path
from helpers import fred,save,get
from datetime import date,timedelta
from statistics import mean,median
import bisect,json
import numpy as np
P=Path(__file__).resolve().parent
U='https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/auctions_query?filter=auction_date:gte:2018-01-01,auction_date:lte:2025-12-31,original_security_term:eq:10-Year,security_type:eq:Note,inflation_index_security:eq:No&fields=auction_date,high_yield,bid_to_cover_ratio,security_term,original_security_term,security_type,inflation_index_security,record_date&sort=auction_date&page%5Bsize%5D=300'
r=json.loads(get('nominal.json',U))
assert r['meta']['total-pages']==1 and r['meta']['total-count']==len(r['data'])
assert len({x['auction_date'] for x in r['data']})==len(r['data'])
y=fred('DGS10');days=sorted(y)
records=[]
for x in r['data']:
 assert x['security_type']=='Note' and x['inflation_index_security']=='No' and x['original_security_term']=='10-Year'
 a,q=x['auction_date'],x['record_date']
 assert a<=q
 i,j,k=bisect.bisect_left(days,a)-1,bisect.bisect_right(days,a),bisect.bisect_right(days,q)
 if min(i,j)>=0 and j<len(days) and k+1<len(days):
  assert days[i]<a<days[j] and q<days[k]<days[k+1]
  if max((date.fromisoformat(a)-date.fromisoformat(days[i])).days,(date.fromisoformat(days[j])-date.fromisoformat(a)).days)>5:continue
  surprise=(float(x['high_yield'])-y[days[i]])*100
  btc=float(x['bid_to_cover_ratio'])
  assert 0<btc<10
  records.append((a,q,days[k],days[k+1],surprise,btc,(y[days[j]]-y[days[i]])*100,(y[days[k+1]]-y[days[k]])*100))
def evaluate(rows):
 v=np.array([[u[4],u[6]] for u in rows])
 assert len(v)>15
 return round(float(np.corrcoef(v.T)[0,1]),3)
def outofsample(lag):
 model=[];baseline=[];unt=[]
 def formation(u):
  delayed=str(date.fromisoformat(u[1])+timedelta(days=lag))
  return bisect.bisect_left(days,max(u[2],delayed))
 def label(u):
  j=formation(u)
  return (days[j+1],(y[days[j+1]]-y[days[j]])*100) if j+1<len(days) else ('9999-99-99',0)
 for i,z in enumerate(records):
  a=formation(z)
  if a+1>=len(days):continue
  cutoff=days[a];due=days[a+1]
  train=[(u,label(u)[1]) for u in records[:i] if label(u)[0]<cutoff]
  if len(train)<30:continue
  assert z[1]<cutoff<due and all(label(u)[0]<cutoff for u,_ in train)
  assert (date.fromisoformat(cutoff)-date.fromisoformat(z[1])).days>=lag
  mat=np.array([[1,u[4],u[5]] for u,_ in train]);tar=np.array([v for _,v in train])
  estimate=float(np.array([1,z[4],z[5]])@np.linalg.lstsq(mat,tar,rcond=None)[0])
  obs=label(z)[1]
  model.append(abs(obs-estimate));baseline.append(abs(obs));unt.append(abs(obs-float(median(tar))))
 return [len(model),round(mean(model),3),round(mean(baseline),3),round(mean(unt),3)]
r0,r7=outofsample(0),outofsample(7)
c=evaluate(records);q=evaluate([u for u in records if abs(u[4])<=10])
rows=[['Forecast: first close strictly after archived record date',*r0],['Forecast sensitivity: ≥7 calendar days after record date, next observed move',*r7]]
save(P,'Treasury auction surprises',f'US nominal 10-year Treasury note auctions, including reopenings. The previous business date Treasury yield is a proxy, not a when-issued market quote. Retrospective event-window correlation is {c:.3f} and {q:.3f} with event gaps above 10 bp excluded. These descriptive correlations are partly mechanical; forecasting tests only use features after the archive record-date gate.',('Timing rule','Rolling test events','OLS MAE (bp)','Zero MAE (bp)','Historical median MAE (bp)'),rows,{'events':len(records),'median_record_delay_days':median((date.fromisoformat(z[1])-date.fromisoformat(z[0])).days for z in records),'descriptive_correlation':c,'descriptive_correlation_abs_surprise_le_10bp':q,'raw_data_shared':False,'rows':rows})
print(len(records),c,q,rows)
