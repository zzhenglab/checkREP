"""Apply a three-factor quadratic to an explicit run table. Read a separate prediction column for comparison only."""
import argparse,csv,json,re,sys
from pathlib import Path
from fractions import Fraction as Q
from statistics import mean
from collections import Counter
from quadratic import design,evaluate,projection,dot
names='run factor1 factor2 factor3 measured predicted'.split()
def require(x,why):
 if not x:raise ValueError(why)
def read(p):
 require(p.stat().st_size<=1000000,'This tool supports one small table only.')
 with p.open(encoding='utf-8-sig',newline='')as fp:
  rd=csv.DictReader(fp)
  require(rd.fieldnames==names,'The header must be '+','.join(names))
  rs=list(rd)
 return rs
def test(rows,bounds=None,joint=False):
 require(13<=len(rows)<=100,'Provide 12 distinct edge midpoints and 1 to 88 centre runs.')
 ids=[r['run']for r in rows]
 require(all(isinstance(k,str)and k and k.strip()==k for k in ids)and len(set(ids))==len(ids),'Use a distinct run ID for each measurement, including replicates.')
 require(all(list(row)==names for row in rows),'Unexpected or missing column.')
 R=[[r[k]for k in names[1:]]for r in rows]
 require(all(isinstance(s,str)and re.fullmatch(r'[+-]?(?:\d{1,15}(?:\.\d{1,16})?|\.\d{1,16})',s)for row in R for s in row),'Use ordinary decimals without units, missing cells or exponents.')
 levels=[sorted(set(map(Q,a)))for a in list(zip(*R))[:3]]
 require(all(len(v)==3 for v in levels),'Each factor needs exactly three levels.')
 c=Counter(tuple(levels[j].index(Q(t))-1 for j,t in enumerate(r[:3]))for r in R)
 require(sum(g==(0,0,0)for g in c)==1 and sum(sum(map(abs,g))==2 and n==1 for g,n in c.items())==12 and len(c)==13,'Use all 12 distinct edges and at least one centre. A different design requires a different model.')
 t,x,y,hx,hy=design(R);H=projection(t);pred=[dot(p,x)for p in H]
 ss,output=evaluate(R);alert=[]
 if any(l[2]+l[0]!=2*l[1]for l in levels):alert.append('Uneven factor intervals. This fit uses ordinal codes, not raw physical spacings.')
 peak={}
 for flag,v in [('observed',x),('reported_fit',y),('common_fit',pred)]:
  units={g:mean(s for s,a in zip(v,t)if a==g)for g in c}
  peak[flag]=[dict(levels=[str(float(l[i+1]))for i,l in zip(g,levels)],coded=g,runs=[k for k,u in zip(ids,t)if u==g],mean=float(u))for g,u in units.items()if u==max(units.values())]
  if bounds:
   low,high=map(Q,bounds)
   require(low<high,'The upper limit must exceed the lower limit.')
   bad=[k for k,val in zip(ids,v)if val<low or val>high]
   if bad:alert.append(flag+' beyond supplied bounds at run(s) '+', '.join(bad)+'. Values preserved.')
 if not ss['common_peak']:alert.append('The fitted maxima do not overlap on the tested grid.')
 if not ss['refit_pick']:alert.append('The refit and measured maxima do not overlap on the tested grid.')
 if not ss['individual']:pair={'compatible':False,'method':'At least one row violates its necessary rounding bound.'}
 elif ss['exact']:pair={'compatible':True,'method':'The unmodified measured column generates every reported fit within its rounding interval.'}
 else:pair={'compatible':None,'method':'Passing every pointwise test is insufficient. Use --joint to check shared input values.'}
 if joint:
  try:from joint import linear
  except ImportError:raise ValueError('The optional joint calculation requires NumPy and SciPy.')
  v=linear(H,x,y,hx,hy)
  if v['check']=='ok':
   require(pair['compatible'] in (None,bool(v['compatible'])),'Numerical precision conflict. Check the scaling of your results.')
   pair={'compatible':bool(v['compatible']),'method':'Linear programming with simultaneous rounding bounds. Numerical tolerance 1e-7.','minimum_scale':v['t']}
  else:alert.append('Solver returned no reliable answer. Retained any direct bounds.')
 return dict(status='comparison completed',alerts=alert,source_conditions='All experimental rows including repeats. Maximize the response averaged at each tested setting. Equal weights. No extrapolation.',r_squared=ss['r2'],predictions_in_printed_intervals=ss['rows_exact'],pointwise_possible=ss['rows_possible'],whole_table=pair,
             peak_settings=peak,common_maximum=bool(ss['common_peak']),observed_shortfall_at_refit_maxima=[ss['min_regret'],ss['max_regret']],
             rows=[dict(run=k,**rec)for k,rec in zip(ids,output)])
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',help='demo or path to runs.csv')
 p.add_argument('--bounds',nargs=2);p.add_argument('--joint',action='store_true');p.add_argument('--out',type=Path,required=True)
 args=p.parse_args();demo=args.source=='demo'
 f=Path(__file__).resolve().parents[1]/'demo'/'CongoRed'/'runs.csv'if demo else Path(args.source)
 try:out=test(read(f),args.bounds or (['0','100']if demo else None),args.joint)
 except (ValueError,ArithmeticError,KeyError,OSError,csv.Error)as e:out={'status':'blocked','reason':str(e)}
 with args.out.open('x',encoding='utf-8')as w:json.dump(out,w,allow_nan=False,ensure_ascii=False,indent=2)
 print(out['status'],out.get('reason',''),*out.get('alerts',[]),sep='\n')
 return 0 if out['status']!='blocked'else 2
if __name__=='__main__':sys.exit(main())
