"""checkREP prepublication check for a complete rectangular JATS comparison.
No network, arbitrary code execution or modification of inputs. Python 3.10+.
"""
from pathlib import Path
from fractions import Fraction as Q
import json,argparse,sys,re,math,copy
from xml.etree import ElementTree as ET
from release import organize,project
def unit(header,value):
    if not isinstance(value,str) or not value or value.strip()!=value:return False
    if value=='%' and re.fullmatch(r'%\s+(?:yield|ee|conversion|selectivity|removal|efficiency),?',header,re.I):return True
    if value in ('eV','meV') and header.endswith(')/'+value):return True
    u=re.escape(value)
    return bool(re.search(r'(?:\('+u+r'\)|\['+u+r'\])(?:\s*(?:[a-z]\)?|\[[a-z]\]))?$|[ ]'+u+r'$',header))
from selection import factors,evaluate,next_query
def emit(p,obj):
 with p.open('x',encoding='utf8')as f:json.dump(obj,f,indent=2,ensure_ascii=False,allow_nan=False)
def read(p):
 if p.stat().st_size>16000000:raise ValueError('Use a smaller release or extract a single table.')
 return json.loads(p.read_text(encoding='utf-8-sig'))
def demand(cond,message):
 if not cond:raise ValueError(message)
def quantity(v):
 t=v.strip().replace('−','-')
 demand(re.fullmatch(r'[-+]?(?:[0-9]{1,16}(?:\.[0-9]{0,16})?|\.[0-9]{1,16})(?:[eE][-+]?\d{1,2})?',t),'Need a scalar decimal in each declared cell.')
 return t
def extract(material,s):
 """Explicit contract. All rows are in scope. Units must agree literally with the header."""
 d=s['domain'];i,x,y=[s[z]for z in ['identity_column','x_column','y_column']]
 demand(d in ('R','P','M')and all(type(t)==int and t>0 for t in (i,x,y))and len({i,x,y})==3,'Provide three distinct positive column positions and a domain.')
 demand(s['basis'].strip()and s['conditions'].strip()and s['x_origin'].strip()and s['y_origin'].strip(),'State measurement basis, conditions and origins of both columns.')
 h=material[s['table']]
 demand(len(h['thead'])==1 and h['thead'][0]==s['headers'],'Check column names and physical units against the source.')
 demand(2<=len(h['tbody'])<=250 and len(s['members'])==len(h['tbody']),'All 2–250 declared samples must be available.')
 demand(len(s['members'])==len(set(s['members'])),'Assign each repeat its own preparation ID.')
 demand(unit(s['headers'][x-1],s['x_unit']) and unit(s['headers'][y-1],s['y_unit']),'Units must be explicit in the selected headers.')
 a,b=s['x_unit'],s['y_unit']
 demand((d=='R'and a==b=='%')or(d=='P'and a=='cm3 g−1'and b=='m2 g−1')or(d=='M'and a==b and a.strip()),'Unsupported unit pair. No automatic unit conversion.')
 records=[];ids=set()
 for n,cells in enumerate(h['tbody'],1):
  demand(len(cells)==len(s['headers']) and h['grid'][n-1]==[[n,j+1]for j in range(len(cells))],'Flat body required. Resolve merged cells upstream.')
  key=cells[i-1]
  demand(key and key in s['members']and key not in ids,'Sample missing, duplicated or outside the specified menu.')
  ids.add(key);a,b=map(quantity,(cells[x-1],cells[y-1]))
  demand((d=='P'and min(Q(a),Q(b))>0)or(d=='R'and 0<=Q(a)<=100 and abs(Q(b))<=100)or d=='M','Quantity outside the permitted range.')
  records.append((key,n,a,b))
 return records
def index(s,records):
 return dict(table=s['table'],pairs=[[n,s['x_column'],n,s['y_column'],float(x),float(y)]for k,n,x,y in records])
def select(s,records,p):
 """The scores consume the proposed numbers. Source comparison precedes calculation."""
 rows={r[1]:r for r in records}
 expected=index(s,records)
 demand(expected['table']==p['table']and sorted(expected['pairs'])==sorted(p['pairs']),'Value, address or declared population differs. No merged release.')
 scored=[]
 for r,c,r1,c1,a,b in p['pairs']:
  score={'P':lambda:1000*a/b,'R':lambda:a*(100+abs(b))/200,'M':lambda:b}[s['domain']]()
  scored.append(dict(sample=rows[r][0],source_row=r,X=a,Y=b,Z=score))
 scored.sort(key=lambda v:v['source_row'])
 best=max(v['Z']for v in scored)
 return dict(values=scored,mean=sum(v['Z']for v in scored)/len(scored),maxima=[v['sample']for v in scored if math.isclose(v['Z'],best,rel_tol=1e-10)],unit='nm'if s['domain']=='P'else s['y_unit'])
def uncertainty(s,records,rounded):
 d=s['domain'];ordered=sorted(records,key=lambda r:-Q(r[2]));labels=[k for k,*a in ordered]
 A,B,g=factors(d,[a[2]for a in ordered],[a[3]for a in ordered],rounded)
 missing=evaluate(A,sorted(B),{})
 complete=evaluate(A,[],dict(enumerate(B)))
 out={}
 for title,m in [('reported_links',complete),('all_links_withheld',missing)]:
  out[title]=dict(guaranteed=[labels[i]for i in m['safe']],possible=[labels[i]for i in m['possible']],first_leader=m['leader'],worst_loss_of_minimax_choice=m['maxloss']/g)
 if not missing['safe']and len(labels)<=12:out['first_record_to_confirm']=labels[next_query(A,sorted(B),{},'bounds')]
 return out
def source(article,scope):
 b=article.read_bytes()
 demand(len(b)<=16000000 and b'<!ENTITY'not in b.upper() and b'\x00'not in b,'XML with internal entities or over 16 MB is unsupported.')
 root=ET.fromstring(b)
 ids=[n.get('id')for n in root.findall('.//body//table-wrap')]
 demand(all(ids)and len(ids)==len(set(ids)),'Table ids must exist and be unique.')
 return organize(b)
def compute(article,scope,proposal,out):
 out.mkdir(parents=True,exist_ok=False)
 alerts=[];note=dict(status='blocked',alerts=alerts)
 try:
  s=read(scope);m=source(article,s)
  rec=extract(m,s);exp=index(s,rec)
  emit(out/'tables.json',m)
  proposed=read(proposal)if proposal else exp
  linked=project(m,proposed)
  raw=select(s,rec,linked)
  linked['pairs'].sort(key=lambda v:v[:4])
  emit(out/'observations.json',linked)

  verified=read(out/'observations.json');source_copy=source(article,s)
  after=select(s,extract(source_copy,s),project(source_copy,verified))
  demand(raw==after,'Recheck disagrees with the prepared calculation.')
  if proposed['pairs']!=linked['pairs']:alerts.append(dict(level='C',reason='Put intact records in source order. The addressed multiset is unchanged.'))
  if 'obstacle'in proposed and str(proposed['obstacle']).strip().lower()not in ('','none'):
   alerts.append(dict(level='B',reason='Editor caveat. '+str(proposed['obstacle'])[:500]))
  if s.get('conflict'):
   alerts.append(dict(level='B',reason=str(s['conflict'])[:500]))
  note.update(status='conditional on the specified table'if alerts else'passed the specified checks',mode='proposal'if proposal else'deterministic',
      membership=s['table'],release_files=['tables.json','observations.json'],conditional_result=after,
      physical_assignment='unresolved'if any(a['level']=='B'for a in alerts)else'not independently tested',
      printed=uncertainty(s,rec,False),rounded=uncertainty(s,rec,True))
 except (ValueError,ArithmeticError,TypeError,IndexError,KeyError,AttributeError,ET.ParseError,FileNotFoundError)as err:
  note=dict(status='blocked',alerts=[dict(level='A',reason=str(err))])
 emit(out/'report.json',note)
 return note
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('source',help='demo or a directory with article.xml and scope.json')
 p.add_argument('--proposal',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--rules',action='store_true')
 a=p.parse_args();d=Path(__file__).resolve().parent/'UiO66'if a.source=='demo'else Path(a.source)
 if not d.is_dir()or a.out.exists()or a.out.resolve().is_relative_to(d.resolve()):p.error('Supply a source folder and a new, separate output folder.')
 if a.proposal and a.rules:p.error('Choose a proposal or the deterministic option.')
 prop=a.proposal or (d/'projection.json'if a.source=='demo'and not a.rules else None)
 r=compute(d/'article.xml',d/'scope.json',prop,a.out)
 print(r['status'],'|',a.out/'report.json')
 if r['status']=='blocked':print(r['alerts'][0]['reason']);return 2
 print('Table maximum:',*r['conditional_result']['maxima'],'| Physical assignment:',r['physical_assignment'])
 return 0
if __name__=='__main__':sys.exit(main())
