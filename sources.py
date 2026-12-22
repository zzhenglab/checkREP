"""Pure evidence extraction for a declared comparison. No access to grading, original data or trial state.
Python 3.11. All text and code in the release are treated as data only."""
from pathlib import Path
import re,csv,json,io,math,zipfile,collections,statistics,ast
from xml.etree import ElementTree as ET
from collections import Counter,defaultdict
from release import text,organize,numbers
def flat(v):return re.sub(r'\s+',' ',v).strip()
def key(v):return re.sub(r'[\W_]','',v.casefold())
def parse(v):
 v=flat(str(v)).replace('−','-').replace('–','-').replace('- ','-')
 return float(v)if re.fullmatch(r'[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d{1,2})?',v)and math.isfinite(float(v))else None
def tokens(v):
 return re.findall(r'(?<![\w.])[-−+]?(?:\d+(?:\.\d+)?|\.\d+)(?:[eE][-+]?\d{1,2})?(?![\w]|[.]\d)',v)
def paragraphs(t):
 for tag in ('abstract','body'):
  for p in t.findall('.//'+tag):
   for i,q in enumerate(p.iter('p'),1):
    if q.find('.//table-wrap')is not None or q.find('.//table')is not None:continue
    ptext=text(q)
    for j,s in enumerate(re.split(r'(?<=[.!?])\s+(?=[A-Z0-9(])',ptext),1):
     if 12<=len(s)<=1250:yield f'{tag} p{i}.{j}',s
def xlsx(path):
 with zipfile.ZipFile(path)as z:
  if sum(q.file_size for q in z.infolist())>25_000_000:return
  shared=[]
  if 'xl/sharedStrings.xml'in z.namelist():
   data=z.read('xl/sharedStrings.xml')
   if b'<!ENTITY'in data.upper():return
   shared=[text(t)for t in ET.fromstring(data)]
  for file in sorted(z.namelist()):
   if not re.fullmatch(r'xl/worksheets/sheet\d+\.xml',file):continue
   data=z.read(file)
   if b'<!ENTITY'in data.upper():continue
   for row in ET.fromstring(data).findall('.//{*}row'):
    vs=[]
    for c in row.findall('{*}c'):
     val=c.findtext('{*}v','')or text(c.find('{*}is'))
     if c.get('t')=='s'and val.isdecimal():val=shared[int(val)]
     vs.append(val)
    yield file.split('/')[-1]+' '+str(row.get('r')), ' | '.join(vs)
def additions(f):
 if f.suffix.lower()=='.xlsx':yield from xlsx(f);return
 if f.suffix.lower()in ('.csv','.txt','.tsv','.py','.r','.m','.json','.smi','.cif','.ipynb','.md'):
  if f.stat().st_size>12e6:return
  for i,z in enumerate(f.read_text('utf-8-sig',errors='replace').splitlines(),1):
   if 6<=len(z)<1350:yield 'line '+str(i),flat(z)
def context(b,desc,other=()):
 if len(b)>16e6 or b'<!ENTITY'in b.upper()or b'\x00'in b:raise ValueError('Unsupported article encoding, size or internal declaration')
 tree=ET.fromstring(b);tb=organize(b);name=desc['table'];h=tb[name];lines=[]
 for p,s in paragraphs(tree):
  if re.search(r'(?i)[0-9]|box[\W_]*behnken|\bBBD\b',s):lines.append(('article.xml '+p,s))
 for n,t in tb.items():
  if n!=name:
   for i,z in enumerate(t['tbody'],1):lines.append(('article.xml '+n+' row '+str(i),' | '.join(z)[:1150]))
 failed=[]
 for p in sorted(other,key=lambda f:f.name):
  try:
   for ref,value in additions(p):
    if len(lines)>=16000:break
    lines.append((p.name+' '+ref,value))
  except (IndexError,ValueError,KeyError,TypeError,ET.ParseError,OSError,zipfile.BadZipFile):failed.append(p.name)
 return h,lines,failed
def support(h,lines,desc):
 """Find redundant printed observations by identity + independent number + quantity context.
 Candidates are not automatic evidence of equivalence."""
 b=h['tbody'];d=desc['field'];xs=desc['X'];ys=desc['Y'];main=set(xs+ys)
 vals={};labels={};byname=defaultdict(set);byval=defaultdict(set)
 for i,row in enumerate(b,1):
  for c in main:
   if c<=len(row)and (w:=parse(row[c-1]))is not None:vals[i,c]=w;byval[w].add(i)
  if 1 not in main and row:
   s=flat(row[0]);a=key(s)
   if len(a)>=3 and not s.isnumeric():labels[i]=a;byname[a].add(i)
 matches=defaultdict(list)
 for j,(loc,s)in enumerate(lines):
  if len(s)>850:continue
  nums={parse(q)for q in tokens(s)}-{None}
  hits=Counter(i for n in nums for i in byval.get(n,()))
  named=set()
  if byname:
   cleaned=key(s)
   named={v for lab,ids in byname.items()if lab in cleaned and len(ids)==1 for v in ids}
  for q in re.finditer(r'(?i)(?:entry|run|experiment)\s*(?:no\.?\s*)?(\d+)\b',s):
   v=q[1]
   if 1 not in main and sum(bool(r and r[0]==v)for r in b)==1:named.update(i for i,r in enumerate(b,1)if r and r[0]==v)
  for i in named|{i for i,v in hits.items()if v>=2}:
   anchors=[c for c in main if (i,c)in vals and vals[i,c]in nums]
   if not anchors:continue
   for c in anchors:
    if i in named or len(set(vals[i,m]for m in anchors))>=2:
     matches[i,c].append((j,int(i in named),len(anchors)))
 return matches
def attachment_inventory(folder):
 results=[]
 for p in sorted(folder.iterdir(),key=lambda x:x.name):
  if not p.is_file()or p.name=='article.xml':continue
  rec=dict(file=p.name,bytes=p.stat().st_size,scope='unassessed')
  if p.suffix.lower()in ('.csv','.tsv','.xlsx','.txt','.json','.md','.smi','.cif'):rec['scope']='searchable text or table'
  if p.suffix.lower()in ('.py','.m','.r','.ipynb')and p.stat().st_size<=3_000_000:
   code=p.read_text('utf8',errors='replace');rec.update(scope='static inspection only',stochastic=bool(re.search(r'\b(?:random|rand|runif|rnorm)\b',code)),seed=bool(re.search(r'\b(?:set[.]seed|seed|random_state)\b',code)),dependencies=[],literal_files=[])
   if p.suffix.lower()=='.py':
    try:
     t=ast.parse(code)
     rec['dependencies']=sorted(set([m.name.split('.')[0]for n in ast.walk(t)if isinstance(n,ast.Import)for m in n.names]+[(n.module or '').split('.')[0]for n in ast.walk(t)if isinstance(n,ast.ImportFrom)]))
     rec['literal_files']=[c.args[0].value for c in ast.walk(t)if isinstance(c,ast.Call)and getattr(c.func,'id',getattr(c.func,'attr',''))in ('open','read_csv','load','read_excel')and c.args and isinstance(c.args[0],ast.Constant)and type(c.args[0].value)==str][:40]
    except SyntaxError:rec['syntax']='unresolved'
  results.append(rec)
 return results
