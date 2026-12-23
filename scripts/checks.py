"""checkREP evidence triage for a specified JATS comparison. Pure functions. No grading or source reference."""
import sources as ex
import json,re,math,statistics,collections,itertools
from collections import defaultdict,Counter
from xml.etree import ElementTree as ET
parse=ex.parse
def short(s,n=120):
 v=ex.flat(str(s))
 return v[:n]
def row(h,i):
 return ' | '.join(str(z)for z in h['tbody'][i-1])[:280]
def make(action,r,c=0,s=0,reason='',strength=0,support=None,value=None):
 return dict(action=action,r=r,c=c,s=s,reason=reason,strength=round(float(strength),3),support=support,value=value)
def design(h,desc,docs):

 if desc['field']!='Q'or len(desc['design'])!=3:return []
 b=h['tbody'];cols=desc['design']
 if any(len(q)<max(cols)for q in b)or len(b)<13:return []
 z=[[parse(q[j-1])for j in cols]for q in b];missing=[(i,j)for i,w in enumerate(z)for j,v in enumerate(w)if v is None]
 if len(missing)!=1:return []
 i,j=missing[0]
 if b[i][cols[j]-1].strip()not in ('','—','–','-'):return []
 levels=[sorted(set(q)-{None})for q in zip(*z)]
 if list(map(len,levels))!=[3]*3:return []
 ref=[a for a in itertools.product(range(3),repeat=3)if a.count(1)==1]+[(1,1,1)]*(len(z)-12)
 actual=[tuple(levels[t].index(v)for t,v in enumerate(x))for u,x in enumerate(z)if i!=u]
 diff=list((Counter(ref)-Counter(actual)).elements())
 if len(diff)!=1 or any(z[i][u]!=levels[u][t]for u,t in enumerate(diff[0])if j!=u):return []
 value=levels[j][diff[0][j]]
 token=next(q[cols[j]-1]for q in b if parse(q[cols[j]-1])==value)
 doc=next((loc for loc,s in [(desc['table']+' caption',h['caption'])]+docs if re.search(r'(?i)(?:box[\W_]*behnken|\bBBD\b)',s)),None)
 if not doc:return []
 return [make('cell',i+1,cols[j],reason='Exactly one site is absent from the documented three-factor design. The two surviving coordinates agree. This identifies a setting only.',strength=120,support=doc,value=token)]
def side_values(text,d):

 result=defaultdict(list)
 if d=='R':
  for m in re.finditer(r'(?i)(?<![A-Za-z0-9.])(\d+(?:\.\d+)?)\s*%\s*(?:(?:isolated|chemical|NMR)\s+)?(yields?|e\.?\s*e\.?\b|enantiomeric excess)',text):
   result['X'if m[2].lower().startswith('y')else'Y'].append(m[1])
  for m in re.finditer(r'(?i)\b(yield|ee)\s+(?:of|was)\s+(\d+(?:\.\d+)?)\s*%',text):
   result['X'if m[1].lower().startswith('y')else'Y'].append(m[2])
 if d=='P':
  if re.search(r'(?i)micro(?:pore|porous)|external surface|Langmuir|t-plot',text):return result
  for m in re.finditer(r'(?i)(?<![\w.])(\d+(?:\.\d+)?)\s*(cm\s*[³3]|m\s*[²2])\s*(?:/|[·⋅×])?\s*g',text):
   result['X'if m[2].lower().startswith('c')else'Y'].append(m[1])
 return result
def corroborate(h,docs,d):
 if d['field']not in 'RP'or len(d['X'])!=1 or len(d['Y'])!=1 or d['X']==d['Y']:return []
 xs=d['X'][0];ys=d['Y'][0];ic=d.get('identity_column',1)
 b=h['tbody'];hits=defaultdict(list)
 for loc,span in docs:
  if len(span)>820:continue
  if re.search(r'[<>≤≥~≈±−–—+-]\s*\d|\d\s*(?:to|or|±)\s*\d|\d\s*%?\s*(?:[-−–—]|to)\s*\d',span,re.I):continue
  vals=side_values(span,d['field'])
  if any(len(vals[k])!=1 for k in ('X','Y')):continue
  if d['field']=='R' and any(not 0<=float(vals[k][0])<=100 for k in ('X','Y')):continue
  if d['field']=='P' and any(not 0<float(vals[k][0]) for k in ('X','Y')):continue
  if re.search(r'\bNMR\b',span,re.I) and 'isolated'in d['claim'].lower():continue
  ids=re.findall(r'(?i)\bentry\s*(?:no\.?\s*)?(\d+)\b',span)
  if len(ids)>1:continue
  names=[]
  for i,r in enumerate(b,1):
   if len(r)<max(xs,ys,ic):continue
   name=r[ic-1].strip()
   if name.isdigit():
    ok=name in ids
   else:
    ok=len(name)>=3 and re.search(r'(?<![\w-])'+re.escape(name)+r'(?![\w-])',span)
   if ok:names.append(i)
  if len(names)!=1:continue
  i=names[0];r=b[i-1]
  for c,role,oc,other in [(xs,'X',ys,'Y'),(ys,'Y',xs,'X')]:
   if parse(r[oc-1])!=parse(vals[other][0]):continue
   hits[i,c].append((loc,vals[role][0],span))
 e=[]
 for (i,c),v in hits.items():
  if len({parse(a[1])for a in v})!=1:
   e.append(make('cell',i,c,reason='Conflicting passages give different values for the same identifier and paired quantity. Preserve both statements and locate the original measurement.',strength=125))
   continue
  loc,x,span=v[0];actual=b[i-1][c-1]
  if parse(actual)==parse(x):continue
  if parse(actual)is None and actual.strip()not in ('','—','–','-'):continue
  e.append(make('cell',i,c,reason='A passage identifies the record and its paired quantity. Verify the stated measurement before deciding.',strength=108,support=loc,value=x))
 return e
def gap(h):
 b=h['tbody']
 if len(b)<2:return []
 tags=[v[0].strip()if v else''for v in b]
 if not all(re.fullmatch(r'\d+',v)for v in tags):return []
 z=list(map(int,tags))

 missing=set(range(1,max(z)+1))-set(z)if max(z)<len(z)+3 else set()
 if len(missing)!=1 or len(set(z))!=len(z):return []
 a=next(iter(missing))
 if sorted(z)!=z:
  return [make('label',a,1,reason='Exactly one numbered run is absent. Confirm whether the missing label was excluded deliberately.',strength=95)]
 return [make('gap',a-1,reason='A single missing experiment identifier interrupts consecutive numbering. Verify the adjacent records and any documented exclusion.',strength=95)]
def baseline(h,d,docs):
 b=h['tbody'];out=design(h,d,docs)+corroborate(h,docs,d)+(gap(h)if d.get('identity_column',1)==1 else [])
 for j in sorted(set(d['X']+d['Y']+d['design'])):
  numbers={i:parse(r[j-1])for i,r in enumerate(b,1)if len(r)>=j}
  good={i:x for i,x in numbers.items()if x is not None}
  if not good:continue
  m=statistics.median(good.values());mad=statistics.median(abs(z-m)for z in good.values())
  for i,z in numbers.items():
   q=b[i-1]
   if z is None:
    if q[j-1].strip()in ('','—','–','-','n.d.','NA','N/A')and any(q)and len(good)>=.5*len(numbers):
     out.append(make('cell',i,j,reason='A quantity is blank in a populated record. Confirm absence, censoring or an omitted value.',strength=99 if not q[j-1].strip()else 68))
    continue
   if j in d['design']:continue
   if (d['field']=='R'and(abs(z)>100 or(j in d['X']and z<0)))or(d['field']=='P'and z<=0):
    out.append(make('cell',i,j,reason='Check the physical range, units and measurement basis before comparing preparations.',strength=91))
   if d['field']=='R'and j in d['X']and 0<z<=1 and m>10:
    out.append(make('cell',i,j,reason='Check fraction versus percent for this small yield. Low conversion is also possible.',strength=82))
   if len(good)>=3:
    scale=abs(z-m)/max(mad,abs(m)*.01,1e-10)
    if scale>6:out.append(make('cell',i,j,reason='Large departure from the median relative to median absolute deviation. A genuine observation is possible.',strength=min(80,53+scale)))

 if d['field']in 'MQ'and len(d['X'])==len(d['Y'])==1:
  c=d['X'][0];f=d['Y'][0];vals={}
  for i,v in enumerate(b,1):
   if len(v)<max(c,f):continue
   x,y=parse(v[c-1]),parse(v[f-1])
   if None not in (x,y):vals[i]=x,y
  if len(vals)>=4 and c!=f:
   err={i:abs(x-y)for i,(x,y)in vals.items()};med=statistics.median(err.values())or 1e-10
   for i,e in err.items():
    if e>6*med:out.append(make('cell',i,c,reason='A large residual merits a source check. Prediction error is possible.',strength=min(78,50+e/med)))
   for i,j in itertools.combinations(vals,2):
    a,b2=vals[i];p,q=vals[j];moved=abs(a-q)+abs(p-b2)
    if min(err[i],err[j])>=3*med and moved*5<err[i]+err[j]:
     out.append(make('swap',i,c,j,reason='Two large residuals shrink on exchange. Verify their association without changing measurements on that basis.',strength=81))
 return sorted(out,key=lambda r:-r['strength'])
def validate(h,d,a):
 if not isinstance(a,dict)or a.get('action')not in ('cell','swap','gap','label'):return False
 r,c,s=[a.get(k,0)for k in ('r','c','s')]
 if not all(type(v)==int for v in (r,c,s))or len(str(a.get('reason','')).strip())<8:return False
 b=h['tbody']
 if a['action'] in ('gap','label') and d.get('identity_column',1)!=1:return False
 if a['action']=='gap':return 0<=r<=len(b)and len(b)>=2
 if a['action']=='label':return 0<r<=len(b)+1 and c==1 and not any(t and t[0]==str(r)for t in b)
 if c not in set(d['X']+d['Y']+d['design'])or not(1<=r<=len(b)and 1<=c<=len(b[r-1])):return False
 return a['action']=='cell'or(1<=s<=len(b)and s!=r and 1<=c<=len(b[s-1]))
def alerts(h,d,a):
 if not a:return []
 assert validate(h,d,a)
 k=a['action'];r,c=a['r'],a['c'];b=h['tbody']
 if k=='gap':
  sample=' | '.join([row(h,i)for i in [r,r+1]if 0<i<=len(b)])
  where=f'after body row {r}';code='B02';quantity='one experimental record'
 elif k=='label':
  sample='identifier '+str(r);where='first column, '+sample;code='B02';quantity='one experimental record'
 else:
  sample=row(h,r);where=f'row {r}, cell {c}'
  if k=='swap':sample+=' ↔ '+row(h,a['s']);where+=f" and row {a['s']}, cell {c}";code='A02'
  elif a['reason'].startswith('Conflicting passages'):code='A02'
  elif not b[r-1][c-1].strip():code='A01'
  elif a.get('value')is not None:code='A03'
  elif 'percent'in a['reason'].lower()or 'unit'in a['reason'].lower():code='B01'
  else:code='B04'
  quantity=next((v[c-1]for v in reversed(h['thead'])if len(v)>=c and v[c-1]),'column '+str(c))
 return [dict(code=code,claim=d['claim'],table=d['table'],location=where,record=sample,quantity=quantity,reason=a['reason'],consequence='Membership or the score of a candidate may change. The preferred record requires verification.',request='Confirm only the stated observation, setting, assignment or missing record from the original source.',source=a.get('support'))]
