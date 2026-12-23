"""checkREP | Research Evidence Package. Make a new release without modifying the source folder."""
import argparse,copy,json,html,sys,os,shutil,tempfile,re,math,csv,compare_csv
from pathlib import Path
from lxml import etree
import prepare,refit,evidence as extra,planning as engine,custody as service,release
from prepare import demand,emit
def get(p):
 demand(p.is_file()and not p.is_symlink()and 0<p.stat().st_size<=16000000,'Expected an ordinary local file up to 16 MB.')
 b=p.read_bytes();demand(b'<!ENTITY'not in b.upper()and b'\x00'not in b,'Unsupported XML or text encoding.')
 return b
def local(name,port,prompt):
 import http.client
 demand(len(name)<=180 and 1024<=port<=65535 and len(prompt)<=62000,'Model, length or port not supported.')
 session=http.client.HTTPConnection('127.0.0.1',port=port,timeout=145)
 try:
  session.request('POST','/v1/chat/completions',json.dumps(dict(model=name,messages=[dict(role='user',content=prompt)],temperature=0,max_tokens=700)),{'Content-Type':'application/json'})
  r=session.getresponse();demand(r.status==200,'Local model unavailable.')
  return json.loads(r.read(100000))['choices'][0]['message']['content']
 finally:session.close()
def consistent(h,s,complete=True):
 names=s.get('headers',[])
 if not names or h['thead']!=[names] or any(len(r)!=len(names) for r in h['tbody']):return False
 if not all(s[k+'_column']<=len(names) for k in ('identity','x','y')):return False
 if not all(compare_csv.unit(names[s[k+'_column']-1],s.get(k+'_unit'))for k in 'xy'):return False
 if s['domain']=='Q' and s.get('x_unit')!=s.get('y_unit'):return False
 ids=[r[s['identity_column']-1]for r in h['tbody']]
 members=s.get('members',[])
 return (isinstance(members,list) and 2<=len(members)<=250 and
         all(compare_csv.field_name(a)for a in members) and len(set(members))==len(members) and
         len(set(ids))==len(ids) and set(ids)<=set(members) and (not complete or len(ids)==len(members)))
def blocker(s,reason,code='A02'):
 return dict(code=code,claim=s.get('basis',''),location=s['table'],record='source alignment',
             quantity='identity, quantity and unit',reason=reason,
             consequence='The assignment cannot support an independent choice.',
             request='Check the original identifiers, headings, units and values before releasing this comparison.')
def sample(b,s):
 t=release.organize(b);h=t[s['table']]
 demand(consistent(h,s),'Use the declared headers, units and distinct sample identifiers.')
 if s['domain']=='Q':
  demand(s['identity_column']==1 and s['design']==[2,3,4]and [s['x_column'],s['y_column']]==[5,6],'Use ID, three factors, measured value and reported prediction in that order.')
  demand(h['thead']==[s['headers']] and all(len(v)==6 for v in h['tbody']),'Expected the declared six columns.')
  demand(set(s['members'])=={row[0]for row in h['tbody']}and len(s['members'])==len(h['tbody']),'Verify design run IDs.')
  demand(s['x_unit']==s['y_unit'],'Measured and fitted values must use the same unit.')
  pairs=[dict(zip(refit.names,v))for v in h['tbody']]
  fit=refit.test(pairs,s.get('bounds'))
  vals={v['run']:v for v in fit['rows']}
  leaders=lambda key:sorted(r for a in fit['peak_settings'][key]for r in a['runs'])
  return dict(values=vals,maxima=leaders('common_fit'),observed=leaders('observed'),reported=leaders('reported_fit'),mean=sum(float(v['measured'])for v in pairs)/len(pairs),unit=s['x_unit'],fit=fit)
 records=prepare.extract(t,s)
 data=prepare.select(s,records,release.project(t,prepare.index(s,records)))
 data['values']={u['sample']:{k:v for k,v in u.items()if k not in ('source_row','sample')}for u in data['values']}
 data['maxima'].sort()
 return data
def endpoint(path,s):
 try:
  q=get(path);current=sample(q,s)
  def table():
   a=etree.fromstring(q,etree.XMLParser(resolve_entities=False,no_network=True))
   z=next(e for e in a.findall('.//body//table-wrap')if e.get('id')==s['table'])
   return a,z.find('.//tbody')
  a,rows=table();rows[:]=list(reversed(rows))
  second=sample(etree.tostring(a,encoding='utf-8'),s)
  same=current['maxima']==second['maxima']and math.isclose(current['mean'],second['mean'],abs_tol=1e-12,rel_tol=1e-10)
  if s['domain']!='Q':same=same and current['values']==second['values']
  else:same=same and current['reported']==second['reported'] and current['observed']==second['observed']

  a,rows=table();j=s['y_column']if s['domain']=='M'else s['x_column']
  vals=[(n,engine.parse(release.text(r[j-1])))for n,r in enumerate(rows)]
  nd=max(vals,key=lambda pair:abs(pair[1]))[0]
  v=vals[nd][1];alt=v*0.971 if v else 0.125
  cell=rows[nd][j-1]
  for e in list(cell):cell.remove(e)
  cell.text=format(alt,'.12f').rstrip('0').rstrip('.')
  probe=sample(etree.tostring(a,encoding='utf-8'),s)
  var=not math.isclose(current['mean'],probe['mean'],abs_tol=1e-12,rel_tol=1e-10)
  if s['domain']=='Q':var=var and any(r['refit']!=probe['values'][k]['refit']for k,r in current['values'].items())
  return dict(state='computed'if same and var else'control failed',calculation=current,stable_order=same,responds=var,probe=dict(row=nd+1,column=j,mean=probe['mean']))
 except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,AssertionError,StopIteration)as err:
  return dict(state='unresolved',reason=str(err)[:220]or type(err).__name__)
def proposal(d,h,item,source,args,s):
 mode='rules';why=None
 if args.model or args.diagnosis:
  try:
   reply=local(args.model,args.port,engine.instructions(item))if args.model else get(Path(args.diagnosis)).decode('utf8')
   act,state=engine.directive(h,item,reply)
   mode=('local AI'if args.model else 'supplied diagnosis')if state=='parsed'else'rule fallback'
  except Exception as e:
   act=engine.directive(h,item)[0];mode='rule fallback';why=type(e).__name__
 else:act=engine.directive(h,item)[0]
 req=engine.request(h,d,act);fix=engine.support_move(h,d,act)

 if fix and h['tbody'][fix['row']-1][fix['column']-1].strip()not in ('','—','–','-'):
  claim=dict(act,value=None);req=engine.request(h,d,claim);fix=None
 if req and args.protected:
  path=Path(args.protected).resolve()
  demand(not path.is_relative_to(source),'Store the protected article outside the public submission.')
  protected=get(path)
  private=release.organize(protected).get(s['table'])
  if private is None or not consistent(private,s) or private['thead']!=h['thead']:
   return act,mode,why,req,None,'Protected table has different identifiers, units or headings. No value copied.'
  fix=service.response(protected,req)
 return act,mode,why,req,fix,None
def run(args):
 src=Path(args.release).resolve();out=Path(args.out).resolve()
 demand(not out.is_relative_to(src)and not out.exists(),'Supply a new result folder outside the input.')
 b=get(src/'article.xml');s=compare_csv.config(src/'scope.json')
 mapping=compare_csv.config(Path(args.map))if getattr(args,'map',None)else None
 initial_csv=compare_csv.compare(src,mapping)if mapping is not None else None
 demand(2<=len(b)<16000000 and s['domain']in ('P','M','R','Q'),'Use a supported domain.')
 xc,yc,ic=[s[key+'_column']for key in ('x','y','identity')]
 demand(all(type(x)is int and x>=1 for x in (xc,yc,ic))and len({xc,yc,ic})==3,'Provide distinct identity, X and Y columns.')
 desc=dict(claim=s.get('basis','')+' '+s.get('conditions',''),table=s['table'],field=s['domain'],identity_column=ic,X=[xc],Y=[yc],design=s.get('design',[]))
 tree=etree.fromstring(b,etree.XMLParser(resolve_entities=False,no_network=True))
 demand(len([e for e in tree.findall('.//body//table-wrap')if e.get('id')==s['table']])==1,'Expected exactly one declared table.')
 paths=extra.extras(src)
 before=endpoint(src/'article.xml',s)
 with tempfile.TemporaryDirectory()as td:
  files,coverage,calls=extra.scan(paths,Path(td))
  h,item=engine.packet(b,desc,files)
  act,mode,why,req,fix,denied=proposal(desc,h,item,src,args,s)
  if not consistent(h,s,False):
   fix=None;denied='Declared identities, units or headings disagree with the received table. No change permitted.'
  if s.get('conflict') or any(x['reason'].startswith('Conflicting passages') for x in item['alerts']):
   fix=None;denied='An unresolved source conflict precludes automatic editing.'
  changes=[];automatic=bool(fix and fix['kind']=='value');status='no change'
  if act:status='request pending'if req else'proposal'
  selected=engine.alerts(h,desc,act)
  previous=extra.supplemental(s,b,h,calls,paths)
  if denied:
   status='source conflict retained'
   previous.append(blocker(s,denied))
  bb=b
  if fix:
   try:
    v=engine.apply(b,fix);ht=release.organize(v)[s['table']]
    demand(ht['thead']==h['thead'] and consistent(ht,s),'Changed header, units or membership.')
    if ht['tbody']==h['tbody']:status='no numerical change'
    else:
     for i,line in enumerate(ht['tbody']):
      if fix['kind']=='insert':
       if i==fix['after']:changes.append(dict(row=i+1,added=line))
       else:demand(line==h['tbody'][i-int(i>fix['after'])],'Unexpected record edit.')
      else:
       for j,(u,w)in enumerate(zip(h['tbody'][i],line,strict=True)):
        if u==w:continue
        demand(j+1==act['c']and i+1 in [act['r'],act['s']],'Unexpected cell edit.')
        changes.append(dict(row=i+1,column=j+1,previous=u,released=w))
     demand(len(changes) in [1,2],'Unexpected edit count.')
     bb=v;status='source response applied'if req else'corroborated change'
   except (ValueError,IndexError,KeyError,TypeError,AssertionError,etree.XMLSyntaxError)as err:
    changes=[];status='blocked '+type(err).__name__
  if initial_csv is not None and bb!=b:
   preview=Path(td)/'csv_preview';preview.mkdir()
   (preview/'article.xml').write_bytes(bb)
   shutil.copyfile(src/'scope.json',preview/'scope.json')
   (preview/'materials').mkdir()
   f=mapping['file']
   shutil.copyfile(src/'materials'/f,preview/'materials'/f)
   if compare_csv.compare(preview,mapping)['issues']:
    bb=b;changes=[];status='source conflict retained'
    denied='Proposed release disagrees with the mapped CSV. No changes published.'
  out.mkdir(parents=True);dest=out/'release';dest.mkdir()
  (dest/'article.xml').write_bytes(bb);shutil.copyfile(src/'scope.json',dest/'scope.json')
  if paths:(dest/'materials').mkdir()
  for f in paths:shutil.copyfile(f,dest/'materials'/f.name)
  after=endpoint(dest/'article.xml',s)
  reloaded=get(dest/'article.xml');h2,item2=engine.packet(reloaded,desc,files)
  emit(dest/'tables.json',release.organize(reloaded))
  active=extra.supplemental(s,reloaded,h2,calls,paths)
  if denied:active.append(blocker(s,denied))
  final_csv=None
  if initial_csv is not None:
   final_csv=compare_csv.compare(dest,mapping)
   compare_csv.write(initial_csv,out/'received_records')
   compare_csv.write(final_csv,out/'released_records')
   if initial_csv['issues']:previous.append(blocker(s,'The submitted table and the mapped CSV disagree.'))
   if final_csv['issues']:active.append(blocker(s,'The released table and the mapped CSV disagree. Inspect the comparison by ID.'))
  if req and not fix:active+=selected
  if after.get('calculation',{}).get('fit'):
   f=after['calculation']['fit']
   for problem in f['alerts']+(['The printed fit is incompatible with the common quadratic within the checked rounding bounds.']if f['whole_table']['compatible']is False else[]):
    active.append(dict(code='A03'if 'incompatible'in problem else'B04',claim=s['basis'],record='tested design',location=s['table'],quantity='measured and fitted response',reason=problem,request='Check model terms and scale. Retain both the measured and predicted columns.',consequence='Interpretation is conditional on the specified model.'))
  post=engine.alerts(h2,desc,engine.directive(h2,item2)[0])
  for z in post:
   if z not in active:active.append(z)
  if after['state']!='computed':
   active.append(dict(code='A01',claim=s.get('basis',''),record='comparison',location=s['table'],quantity='executable result',reason=after.get('reason',after['state']),request='Check every declared scalar, identity, unit and included record.',consequence='Do not rely on a preferred option.'))
  discrepancy=s.get('conflict')or any(u['code'][0]in 'AB'for u in active)
  label='Unresolved'if after['state']!='computed'else'Conditional on stated source'if discrepancy else'Passed stated checks'
  if (src/'materials').is_dir():
   for f in (src/'materials').iterdir():
    if f not in paths:coverage[f.name]='not assessed or copied, size, link or nested directory'
  report=dict(status=label,claim=s.get('basis'),method=mode,fallback=why,before=before,after=after,initial=selected+previous,active=active,evidence=coverage,code=calls,not_read=item['unread'],action=status,changes=changes,request=req,returned=service.count(fix)if req else None,support=act.get('support')if act else None,coverage='One declared comparison. Code cues are static. No independent claim about unexamined evidence, original collection, causality or performance beyond the candidate set.')
  if final_csv is not None:
   report['source_check']={'received':initial_csv,'released':final_csv}
   if final_csv['issues']:
    label=report['status']='Unresolved'
  emit(out/'report.json',report)
  if req and not fix:emit(out/'request.json',req)
  if args.prompt: (out/'diagnosis.txt').write_text(engine.instructions(item),encoding='utf8')
  display(report,out)
  print('Declared table only |',label,'|',status,'|',mode)
  print('Author code was not run. '+('Two declared CSV columns compared by sample ID.'if final_csv else 'Raw files were not reconciled by sample ID.')+' See report.html for attachment coverage.')
  if any('not assessed' in v for v in coverage.values()) or any('not assessed' in v.get('coverage','') for v in calls.values()) or item['unread']:
   print('Some files could not be assessed. Check the attachment list before using the result.')
  return report
def display(r,out):
 import html
 def safe(x):return html.escape(str(x))
 def row(xs,head=False,cls=''):
  tag='th' if head else 'td'
  return '<tr class="'+cls+'">'+''.join('<'+tag+'>'+safe(x)+'</'+tag+'>' for x in xs)+'</tr>'
 def number(x):
  return format(x,'.7g')if type(x) is float else str(x)
 def messages(items):
  groups={}
  for a in items:
   k=tuple(str(a[f]) for f in ['code','quantity','location','consequence','request','record'])
   if k not in groups:groups[k]=[a,[]]
   message=str(a['reason']).replace('reported_fit','Printed fit').replace('common_fit','Common quadratic')
   if message not in groups[k][1]:groups[k][1].append(message)
  return ''.join(alert(dict(a,reason=' '.join(msg))) for a,msg in groups.values())
 def alert(a):
  return '<p class="issue"><b>'+safe(a['code'])+'  ·  '+safe(a['quantity'])+'  ·  '+safe(a['location'])+'</b><br>'+safe(a['reason'])+' '+safe(a['consequence'])+'<br>'+safe(a['request'])+'<br><small>'+safe(a['record'])+'</small></p>'
 def values(x,which):
  z=x.get('calculation')
  if not z:return '<p>'+safe(x.get('reason',x['state']))+'</p>'
  if r['status']=='Unresolved':
   return '<p>Arithmetic was possible. The unresolved comparison prevents a reliable choice.</p>'
  if x['state']!='computed':return '<p>The input controls did not verify this calculation.</p>'
  if 'fit'in z:
   pairs=[('Measured mean',number(z['mean'])+' '+z['unit']),('Highest observed',', '.join(z['observed'])),('Highest printed fit',', '.join(z['reported'])),('Highest common refit',', '.join(z['maxima']))]
  else:
   pairs=[('Derived mean',number(z['mean'])+' '+z['unit']),('Maximizing IDs',', '.join(z['maxima']))]
  return '<table>'+''.join(row([k,v]) for k,v in pairs)+'</table>'
 check=r.get('source_check')
 title={'Passed stated checks':'Declared table calculation completed',
        'Conditional on stated source':'Table result depends on unresolved assumptions',
        'Unresolved':'Declared comparison unresolved'}[r['status']]
 style="""body{max-width:830px;margin:38px auto;padding:0 20px 46px;font:16px/1.48 Arial;color:#19222e;text-wrap:pretty;overflow-wrap:anywhere}
 h1{font:normal 32px/1.15 Georgia;margin:.5em 0} h2{font:normal 23px Georgia;border-top:1px solid #9aabba;padding-top:10px;margin:1.1em 0 .4em}
 h3{font-size:15px;color:#234d8e;margin:.3em 0} a{color:#184fa6} p{margin:8px 0} small{color:#536475}
 .mast{border-bottom:2px solid #234d8e;color:#234d8e;padding-bottom:7px;letter-spacing:.1em}
 .issue{padding:5px 0 5px 12px;border-left:3px solid #c02c41;margin-bottom:12px}
 .pair{display:flex;flex-wrap:wrap;gap:1.5em}.pair>section{flex:1;min-width:235px}
 table{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}
 th,td{text-align:right;border-bottom:.7px solid #d3dce6;padding:5px;vertical-align:top}
 th{font-weight:normal;color:#234d8e;border-bottom:1px solid #72889e}
 td:first-child,th:first-child{text-align:left}.marked{background:#e5edfb}
 .edits{color:#154b9d}.note{color:#893043} h2,h3{break-after:avoid} tr,.issue{break-inside:avoid} code{font-size:.91em}
 @media print{body{margin:0;padding:0;font-size:12px}table{font-size:11px}a{color:inherit}h1{font-size:23px}h2{font-size:16px}}
 """
 page=['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>checkREP</title><style>'+style+'</style><body>',
       '<div class="mast">checkREP &nbsp; / &nbsp; RESEARCH EVIDENCE PACKAGE</div><h1>'+safe(title)+'</h1><p>'+safe(r['claim'])+'</p>',
       '<small>'+safe(r['method'])+' · '+safe(r['action'])+'</small>']
 unread=set(r['not_read'])
 partial=bool(unread)
 details=[]
 for filename,coverage in sorted(r['evidence'].items()):
  reason=r['code'].get(filename,{}).get('coverage',coverage)
  if filename in unread or filename+'.txt' in unread:reason='not assessed during passage extraction'
  partial=partial or 'not assessed' in reason
  if 'SyntaxError' in reason:reason='not assessed (SyntaxError). Check the file with the intended Python version.'
  details.append(row([filename,reason]))
 if partial:page.append('<p class="issue"><strong>Incomplete attachment coverage.</strong> Consult the file list before using this result.</p>')
 if r['active']:
  page.append('<h2>Remaining alerts</h2>'+messages(r['active']))
 page.append('<h2>Changes to the released copy</h2>')
 if r['changes']:
  page.append('<table>'+row(['Body row','Column','Received','Released'],True)+''.join(row([v['row'],v.get('column','All'),v.get('previous') or 'Missing',v.get('released',' · '.join(v.get('added',[])))],'','edits') for v in r['changes'])+'</table>')
 else:page.append('<p>No table entries changed.</p>')
 page.append('<p>'+safe(r['support'] or 'Source addresses and request history appear in report.json.')+'</p>')
 if check:
  page.append('<h2>Agreement by sample ID</h2>')
  for phase,name in [('received','Received'),('released','Released copy')]:
   item=check[phase];p=str(len(item['issues']))+' issues' if item['issues'] else 'matched'
   page.append('<p><a href="'+phase+'_records/comparison.html">'+name+'</a> · '+safe(item['mapping']['file'])+' · '+str(item['compared_values'])+' cell pairs compared · '+p+'</p>')
  page.append('<p>Agreement covers only the two declared quantities and their identifiers. Factor settings and experimental origin require separate evidence.</p>')
 page.append('<h2>Table calculation</h2><div class="pair">')
 for t,v in [('Received',r['before']),('Released copy',r['after'])]:
  page.append('<section><h3>'+t+'</h3>'+values(v,t)+'</section>')
 page.append('</div>')
 if r['status']!='Unresolved'and r['after']['state']=='computed':
  z=r['after']['calculation']
  scope=json.loads((out/'release'/'scope.json').read_text(encoding='utf-8-sig'))
  key=scope['domain']
  fields=['observed','reported','refit'] if key=='Q'else ['X','Y','Z']
  computed={'Q':'Common refit','R':'Major enantiomer','P':'V / area','M':'Reference score'}[key]+' ('+z['unit']+')'
  heads=[scope['headers'][scope[k+'_column']-1] for k in ['identity','x','y']]
  if key=='M':fields=fields[:2]
  else:heads.append(computed)
  page.append('<p><small>'+safe(scope.get('conditions',''))+'</small></p>')
  page.append('<p>Reversing the rows preserved the result. A hidden numerical change altered the calculation.</p>')
  page.append('<p><small>Blue shading marks a maximum in this calculation. A maximum alone cannot settle a source conflict.</small></p>')
  page.append('<table><thead>'+row(heads,True)+'</thead><tbody>')
  for name,data in z['values'].items():
   page.append(row([name]+[number(data[k]) for k in fields],False,'marked' if name in z['maxima']else ''))
  page.append('</tbody></table>')
 page.append('<h2>Scope of this result</h2><p>Only the declared comparison and the built-in calculation were tested. <strong>Author code was not run.</strong> This result does not certify the paper.</p>')
 if not check:page.append('<p>Raw files were not reconciled by sample ID. To include a mapped CSV, supply <code>--map</code> as described in README.md.</p>')
 page.append('<h2>Attachment coverage</h2>'+('<table>'+''.join(details)+'</table>' if details else '<p>No public attachments supplied.</p>'))
 if unread:page.append('<p>Unread during extraction · '+safe(', '.join(sorted(unread)))+'</p>')
 page.append('<h2>Alerts on receipt</h2>'+(messages(r['initial'])or'<p>No specific alert selected.</p>'))
 page.append('<small>'+safe(r['coverage'])+'</small></body></html>')
 (out/'report.html').write_text('\n'.join(page),encoding='utf8')
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('release');p.add_argument('--out',required=True)
 p.add_argument('--map',type=Path,help='Compare the supplied and released tables against a mapped CSV by sample ID.')
 group=p.add_mutually_exclusive_group();group.add_argument('--diagnosis');group.add_argument('--model')
 p.add_argument('--port',type=int,default=11434);p.add_argument('--protected');p.add_argument('--prompt',action='store_true')
 args=p.parse_args()
 try:return 0 if run(args)['status']!='Unresolved'else 2
 except (OSError,ValueError,KeyError,TypeError,IndexError,AssertionError,etree.XMLSyntaxError,csv.Error,compare_csv.ET.ParseError)as e:
  print('Input not supported.',str(e)[:250],file=sys.stderr);return 1
if __name__=='__main__':sys.exit(main())
