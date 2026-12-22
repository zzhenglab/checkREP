"""Private, bounded response service. No intervention labels, manifests, answers or caller-provided code."""
import json
from lxml import etree as xml
from sources import text
def response(original,request,allowed=True):
 if not request or not allowed:return None
 try:
  z=request;t=z['kind'];r=z['row'];c=z['column'];j=z['second']
  if not (type(z['basis'])is str and 8<=len(z['basis'])<=300 and all(type(x)is int for x in [r,c,j])and z['quantity']):return None
  src=xml.fromstring(original,xml.XMLParser(resolve_entities=False,no_network=True))
  tables=[p for p in src.findall('.//body//table-wrap')if p.get('id')==z['table']]
  if len(tables)!=1:return None
  b=tables[0].find('.//tbody');values=[[text(u)for u in v]for v in b];n=len(b)
  def literal(v):
   s=xml.tostring(v,encoding='unicode',with_tail=False)
   if len(s)>14500 or v.find('.//table')is not None or v.find('.//table-wrap')is not None:raise ValueError('oversized')
   return s
  if t in ('gap','label'):
   if n<3:return None
   if t=='gap':
    if not 0<=r<n or z['before']!=(values[r-1]if r>0 else None)or z['after']!=(values[r+1]if r+1<n else None):return None
    if any(a is not None and values.count(a)!=1 for a in [z['before'],z['after']]):return None
    i=r
   else:
    matches=[i for i,row in enumerate(values)if row and row[0]==str(r)]
    if len(matches)!=1 or str(r)!=z['identifier']or c!=1:return None
    i=matches[0]
   return dict(kind='insert',after=i,literal=literal(b[i]),table=z['table'])
  if t not in ('cell','swap')or t=='swap'and r==j:return None
  chosen=[r]if t=='cell'else [r,j]
  if len(z['records'])!=len(chosen):return None
  items=[]
  for pos,v in enumerate(chosen):
   if not 1<=v<=n or not 1<=c<=len(b[v-1]):return None
   ident=list(values[v-1]);ident[c-1]=None
   if not any(ident)or ident!=z['records'][pos]:return None
   items.append(dict(row=v,column=c,literal=literal(b[v-1][c-1])))
  return dict(kind='restore',table=z['table'],payload=items)
 except (ValueError,KeyError,IndexError,AttributeError,TypeError,xml.XMLSyntaxError):return None
def count(fix):
 if fix is None:return dict(rows=0,cells=0,numbers=0,bytes=0)
 from sources import tokens
 data=[v['literal']for v in fix['payload']]if fix['kind']=='restore'else [fix['literal']]
 cells=[xml.fromstring(z.encode('utf8'))for z in data]
 if fix['kind']=='insert':cells=list(cells[0])
 return dict(rows=1 if fix['kind']=='insert'else 0,cells=len(cells),numbers=sum(len(tokens(text(x)))for x in cells),bytes=sum(len(z.encode('utf8'))for z in data))
