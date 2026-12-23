"""Local evidence checks for the author release. Input is data only. No external script runs."""
import ast,sys,re,math,json,collections,zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
from release import text
from compare_csv import unit
def extras(folder):
 root=folder/'materials'
 if not root.exists():return []
 assert not root.is_symlink() and root.resolve().parent==folder.resolve()
 return [p for p in sorted(root.iterdir()) if p.is_file() and not p.is_symlink()and p.stat().st_size<52e6]
def pull(file,target):

 if file.suffix.lower()=='.docx':
  with zipfile.ZipFile(file)as z:
   if z.getinfo('word/document.xml').file_size>15e6:raise ValueError('Document too large')
   v=z.read('word/document.xml')
   if b'<!ENTITY'in v.upper():raise ValueError('Entities unsupported')
   paras=[text(x)for x in ET.fromstring(v).iter()if x.tag.endswith('}p')]
 if file.suffix.lower()=='.pdf':
  import pymupdf
  with pymupdf.open(file)as doc:
   if len(doc)>150:raise ValueError('Document too long for extraction')
   paras=[]
   for i,page in enumerate(doc,1):
    paras.append('Page '+str(i));paras.extend(page.get_text().splitlines())
 (target/(file.name+'.txt')).write_text('\n'.join(paras)[:5000000],encoding='utf8')
def routines(f):
 if f.stat().st_size>1000000:return dict(coverage='not assessed, over size limit')
 x=f.read_text('utf-8-sig',errors='replace')
 if f.suffix=='.ipynb':
  nb=json.loads(x);x='\n'.join(''.join(u['source'])for u in nb.get('cells',[])if u.get('cell_type')=='code')
 if f.suffix.lower()in ['.m','.r']:
  return dict(coverage='lexical only',sites=[i for i,l in enumerate(x.splitlines(),1)if re.search(r'\b(sample|runif|rnorm|rand|randn|set\.seed|interpolate|approx)\s*\(',l)][:25])
 t=ast.parse(x)
 mods=set();calls=collections.defaultdict(list);fixed=[];constants=[]
 def label(n):
  if isinstance(n,ast.Attribute):return label(n.value)+'.'+n.attr
  return getattr(n,'id','')
 for n in ast.walk(t):
  if isinstance(n,ast.Import):mods.update(a.name.split('.')[0]for a in n.names)
  elif isinstance(n,ast.ImportFrom)and n.module:mods.add(n.module.split('.')[0])
  elif isinstance(n,ast.Call):
   name=label(n.func)
   for key,expression in [('randomness',r'\b(random|rand|randn|sample|normal|uniform|shuffle|choice|default_rng|train_test_split)\b'),('seed cue',r'\bseed\b'),('estimation',r'\b(interp|interpolate|predict|polyfit|curve_fit|fit)\b'),('membership',r'\b(drop|dropna|query|remove|filter|drop_duplicates)\b')]:
    if re.search(expression,name):calls[key].append(n.lineno)
   if any(a.arg in ('seed','random_state')for a in n.keywords):calls['seed cue'].append(n.lineno)
   if name.endswith(('open','read_csv','read_excel','load','read_table'))and n.args and isinstance(n.args[0],ast.Constant)and isinstance(n.args[0].value,str):constants.append((n.lineno,Path(n.args[0].value).name))
  elif isinstance(n,ast.Assign)and isinstance(n.value,ast.Constant)and isinstance(n.value.value,(float,int))and any(isinstance(z,ast.Subscript)for z in n.targets):fixed.append(n.lineno)
  elif isinstance(n,ast.Subscript)and isinstance(n.slice,ast.Compare):calls['membership'].append(n.lineno)
 other=set(getattr(sys,'stdlib_module_names',()))
 return dict(coverage='Python syntax and explicit calls only',imports=sorted(mods),nonstandard=sorted(mods-other),sites={k:sorted(set(v))[:40]for k,v in calls.items()},literal_subscript_assignments=fixed[:40],named_inputs=constants[:40])
def scan(paths,tmp):
 usable=[];info={};calls={}
 for f in paths:
  ext=f.suffix.lower()
  try:
   if ext in ('.pdf','.docx'):
    pull(f,tmp)
    usable.append(tmp/(f.name+'.txt'));info[f.name]='derived text only'
   elif ext in ('.py','.r','.m','.ipynb'):

    calls[f.name]=routines(f);info[f.name]='code cues only'
   elif ext in ('.xlsx','.csv','.txt','.tsv','.json','.smi','.cif','.md'):
    if f.stat().st_size>12e6:raise ValueError('size')
    if ext=='.xlsx':
     with zipfile.ZipFile(f)as z:
      if sum(a.file_size for a in z.infolist())>25000000:raise ValueError('size')
    usable.append(f);info[f.name]='candidate passages only'
   else:info[f.name]='not assessed'
  except Exception as exc:info[f.name]='not assessed, '+type(exc).__name__
 return usable,info,calls
def supplemental(s,b,h,calls,paths):
 out=[];notes=[]
 def add(code,where,record,qty,why,action,risk):
  out.append(dict(code=code,claim=s.get('basis','unspecified'),table=s.get('table','unspecified'),location=where,record=record,quantity=qty,reason=why,consequence=risk,request=action))
 for axis in ['x','y']:
  provenance=s.get(axis+'_origin','')
  if not provenance.strip()or provenance.strip().lower()in ('unknown','?','na'):
   add('A05','scope.json',axis,axis+'_origin','Origin unresolved.','Name the measurement, equation, fit or simulation and its location.','Independent measurement support is unverified.')
 for field in ['conditions','basis','members']:
  if not s.get(field):add('B02'if field=='members'else 'A04','scope.json',field,field,'Required definition absent.','Supply the recorded population or method.','Calculation boundary undefined.')
 if s.get('conflict'):add('A02','scope.json','affected records','physical assignment',s['conflict'],'Supply independent identity-linked records.','The table may support an arithmetic comparison while leaving the physical choice unresolved.')
 ids=[row[s['identity_column']-1].strip()if len(row)>=s['identity_column']else''for row in h['tbody']]
 for v,n in collections.Counter(ids).items():
  if not v or n>1:add('A02',s['table'],v or '(blank)','identifier','Repeated or absent identifier.','Distinguish individual preparations or trials.','The record assignment is unresolved.')
 if set(ids)!=set(s.get('members',[])):
  a=sorted(set(s.get('members',[]))-set(ids));o=sorted(set(ids)-set(s.get('members',[])))
  add('B02',s['table'],str(dict(missing=a,extra=o))[:300],'membership','Different candidate sets.','Verify exclusions and eligible preparations.','A preferred candidate may be missing.')
 if h['thead']!=[s.get('headers',[])]or not all(s[axis+'_column']<=len(h['thead'][0]) and unit(h['thead'][0][s[axis+'_column']-1],s.get(axis+'_unit'))for axis in 'xy'):
  add('B01',s['table'],'headers','units','Headers or stated units disagree.','Confirm basis, reference and unit.','Numerical differences are uninterpretable until resolved.')
 supplied={p.name for p in paths}
 for n,r in calls.items():
  st=r.get('sites',{})
  if isinstance(st,dict)and st.get('randomness')and not st.get('seed cue'):
   add('B03',n+' line '+str(st['randomness'][0]),'code','random state','Random operation without a visible seed in this file.','Check upstream initialization and report sensitivity.','The impact on the endpoint is unassessed.')
  missing=[(j,f)for j,f in r.get('named_inputs',[])if f not in supplied]
  if missing:add('C02',n+' line '+str(missing[0][0]),'code',missing[0][1],'Literal file name not in supplied attachments.','Document the input or how it is generated.','Possible missing dependency. The execution path is unknown.')
  if r.get('nonstandard')and not s.get('environment'):add('C01',n,'environment',', '.join(r['nonstandard']),'Imports without an environment description.','Supply versions and any local modules.','Execution elsewhere has not been verified.')
 return out
