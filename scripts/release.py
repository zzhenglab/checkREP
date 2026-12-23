"""Portable, target-independent article table export and checked projection."""
from pathlib import Path
from xml.etree import ElementTree as ET
import json,re,math
def text(t):
 if t is None:return ''
 return ' '.join(''.join(t.itertext()).replace('\u200b','').split())
def numbers(s):
 return [float(i)for i in re.findall(r'[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?',s.replace('−','-').replace('–','-').replace(',','').replace('- ','-')) if math.isfinite(float(i))]
def table(t):
 z=dict(label=text(t.find('label')),caption=text(t.find('caption')),notes=text(t.find('table-wrap-foot')))
 for key in ['thead','tbody']:
  a=t.find('.//'+key)
  rows=[];values=[];grid=[];future={}
  for i,r in enumerate([]if a is None else a.findall('tr'),1):
   line=[];vs=[];col=1
   for j,c in enumerate(r,1):
    while (i,col)in future:col+=1
    s=text(c);line.append(s);vs.append(numbers(s))
    for di in range(min(int(c.get('rowspan',1)),100)):
     for dj in range(min(int(c.get('colspan',1)),100)):
      future[i+di,col+dj]=[i,j]
    col+=min(int(c.get('colspan',1)),100)
   rows.append(line);values.append(vs)
   grid.append([future.get((i,q))for q in range(1,max([j for k,j in future if k==i]or [0])+1)])
  z[key]=rows
  if key=='tbody':z.update(numeric=values,grid=grid)
 z['check']=dict(rows=len(grid),widths=sorted(set(map(len,grid))),empty=sum(not s for row in rows for s in row),repeated=len(rows)-len(set(map(tuple,rows))))
 return z
def organize(b):
 root=ET.fromstring(b)
 return {t.get('id')or('block%d'%i):table(t)for i,t in enumerate(root.findall('.//body//table-wrap'),1)}
def dump(x):return json.dumps(x,ensure_ascii=False,allow_nan=False,separators=(',',':'))
def project(tables,proposal):
 if not isinstance(proposal,dict):raise ValueError('expected object')
 key=proposal['table'];z=tables[key]
 out=[];seen=set()
 if not 1<=len(proposal['pairs'])<=5000:raise ValueError('empty or oversized projection')
 for row in proposal['pairs']:
  if type(row)!=list or len(row)!=6:raise ValueError('need six items per pair')
  r,c,s,d,x,y=row
  if not all(type(q)==int and q>0 for q in row[:4]):raise ValueError('bad cell address')
  if not all(type(v)in(int,float)and math.isfinite(v)for v in [x,y]):raise ValueError('finite numbers required')
  if tuple(row)in seen:raise ValueError('repeated measurement at same address')
  seen.add(tuple(row))
  for i,j,n in [(r,c,x),(s,d,y)]:
   vs=z['numeric'][i-1][j-1]
   if not any(math.isclose(n,u,rel_tol=1e-12)for u in vs):raise ValueError('unsupported value at row %d cell %d'%(i,j))
  out.append(row)
 return dict(table=key,pairs=out)
def organize_folder(p,d,proposal=None):
 p,d=Path(p),Path(d)
 d.mkdir(parents=True,exist_ok=False)
 tables=organize((p/'article.xml').read_bytes())
 (d/'tables.json').write_text(dump(tables),encoding='utf8')
 if proposal is not None:(d/'observations.json').write_text(dump(project(tables,proposal)),encoding='utf8')
