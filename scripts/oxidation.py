"""Replay Figure 4b with the archived locator, on the extracted table. No inference."""
from pathlib import Path
from lxml import etree as xml
import json,argparse,math,re
import planning as checker
from custody import response,count
from release import text
data=Path(__file__).resolve().parents[1]/'demo'/'Lam'
def analyse(b):
 t=xml.fromstring(b,xml.XMLParser(resolve_entities=False,no_network=True))
 rows=t.findall('.//tbody/tr')
 entries={};other=[]
 for r in rows:
  key=text(r[0]).strip('.')
  if key in entries:raise ValueError('Duplicate record')
  if r[3].find('.//xref[@rid="t1fn3"]')is not None:
   other.append([key,'isolated yield']);continue
  if not all(re.fullmatch(r'\d+(?:\.\d+)?%',text(v))for v in r[3:5]):
   other.append([key,'incomplete pair']);continue
  y,e=[float(text(v).rstrip('%'))for v in r[3:5]]
  entries[key]=dict(NMR_yield_pct=y,ee_pct=e,major_pct=round(y*(100+abs(e))/200,8),conditions=text(r[2]),oxidant=text(r[1]))
 best=max(i['major_pct'] for i in entries.values())
 return dict(rows=entries,excluded=other,maximum=best,leaders=[k for k,r in entries.items()if r['major_pct']==best])
def run(dest):
 dest.mkdir(parents=True,exist_ok=False)
 bad=(data/'damaged.xml').read_bytes()
 spec=json.loads((data/'declaration.json').read_bytes())
 proposal=(data/'archived_locator.json').read_text(encoding='utf8')
 h,p=checker.packet(bad,spec,[])
 a,how=checker.directive(h,p,proposal)
 if how!='parsed' or a is None:raise ValueError('Missing archived diagnosis')
 q=checker.request(h,spec,a)
 event=checker.alerts(h,spec,a)[0]
 if event['code']!='B02':raise ValueError('Unexpected alert type')
 before=analyse(bad)
 source=(data/'protected.xml').read_bytes()
 receipt=response(source,q)
 if not receipt or count(receipt)['rows']!=1:raise ValueError('No unique record for this location')
 invalid=dict(q,before=['different preparation'])
 if response(source,invalid)or response(source,q,False):raise ValueError('Failed negative control')
 fixed=dest/'release.xml'
 fixed.write_bytes(checker.apply(bad,receipt))
 revised=fixed.read_bytes()
 after=analyse(revised)
 if after!=analyse(source):raise ValueError('Released scope differs from the protected record')
 tree=xml.fromstring(revised)
 body=tree.find('.//tbody')
 row=next(r for r in body if text(r[0]).strip('.')==after['leaders'][0])
 for v in list(row[3]):row[3].remove(v)
 row[3].text='1%'
 control=analyse(xml.tostring(tree))
 if control['leaders']==after['leaders']:raise ValueError('Calculation did not respond to the changed observation')
 before_lead=before['leaders'];now=after['leaders']
 result=dict(source='10.1021/jacs.4c13919, Table 1. Controlled omission.',diagnosis='Archived request type and row, with abbreviated rationale. No new AI run.',alert=event,request=q,supplied=count(receipt),incomplete_selection=before,restored_selection=after,change_in_major_yield_points=round(after['maximum']-before['maximum'],8),controls={'withheld and mismatched record refused':True,'sensitivity to returned measurement':True})
 (dest/'comparison.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
 print('Incomplete comparison',before_lead,before['maximum'],'percent. Corrected comparison',now,after['maximum'],'percent.')
 return result
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--out',type=Path,required=True)
 run(p.parse_args().out)
