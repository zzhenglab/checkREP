"""Outcome-blind policies. No method accepts the full correspondence or the reference winner."""
from fractions import Fraction as Q
from decimal import Decimal
from math import lcm
from functools import lru_cache
from collections import Counter
def bounds(s,rounded=False,percent=False,nonnegative=False):
 n=Q(s);d=Q(10)**Decimal(s).as_tuple().exponent/2 if rounded else Q(0)
 if percent:return max(Q(),abs(n)-d),min(Q(100),abs(n)+d)
 return (max(Q(),n-d)if nonnegative else n-d),n+d
def scale(seq):
 m=lcm(*(v.denominator for p in seq for v in p))
 return tuple(tuple(int(v*m) for v in p)for p in seq),m
def factors(f,x,y,h=False):
 if f=='R':
  a=[bounds(t,h,True)for t in x]
  b=[tuple((100+w)/200 for w in bounds(t,h,True))for t in y]
 elif f=='P':
  a=[tuple(1000*w for w in bounds(t,h,False,True))for t in x]
  b=[tuple(1/w for w in bounds(t,h,False,True)[::-1])for t in y]
 else:a=[(Q(1),Q(1))]*len(x);b=[bounds(t,h)for t in y]
 A,g=scale(a);B,d=scale(b)
 return A,B,g*d
def low_bottleneck(s,v):
 return max((w*z for w,z in zip(s,v)),default=None)
def largest(a,b):return a if b is None else b if a is None else max(a,b)
def evaluate(u,remaining,known):
 """Known is a partial map into endpoint intervals. All remaining intervals are unlabelled."""
 fixed=tuple(known);free=tuple(i for i in range(len(u))if i not in known)
 assert len(free)==len(remaining)
 low={i:u[i][0]*known[i][0]for i in fixed};high={i:u[i][1]*known[i][1]for i in fixed}
 la=sorted(u[i][0] for i in free);lb=sorted((w[0]for w in remaining),reverse=True)
 bottleneck=low_bottleneck(la,lb)
 mx=max((u[i][1]for i in free),default=0)*max((w[1]for w in remaining),default=0)if free else None

 fl=sorted(low,key=low.get,reverse=True)[:2];fh=sorted(high,key=high.get,reverse=True)[:2]
 def other(order,map_,i):return next((map_[j] for j in order if j!=i),None)
 risks=[None]*len(u);optimists=[None]*len(u)
 for i in fixed:
  best=largest(other(fl,low,i),bottleneck)-high[i]
  worst=largest(other(fh,high,i),mx)-low[i]
  risks[i]=(max(0,best),max(0,worst));optimists[i]=high[i]
 if free:
  ml=low[fl[0]]if fl else None;mh=high[fh[0]]if fh else None



  vals=sorted(remaining)
  front=[];back=[]
  for pair in reversed(vals):
   if not front or pair[1]>front[-1][1]:front.append(pair)
  for pair in vals:
   if not back or pair[1]<back[-1][1]:back.append(pair)
  biggest=max(w[1]for w in remaining)
  tails={w:lb[:lb.index(w[0])]+lb[lb.index(w[0])+1:]for w in front}
  tops={}
  for w in back:
   d=list(remaining);d.remove(w);tops[w]=max((v[1]for v in d),default=None)
  cache={}
  for i in free:
   optimistic=u[i][1]*biggest;optimists[i]=optimistic
   if u[i]not in cache:
    l=la.copy();l.remove(u[i][0])
    big=max((u[j][1]for j in free if j!=i),default=0)
    best=min(largest(ml,low_bottleneck(l,tails[z]))-u[i][1]*z[1] for z in front)
    worst=max(largest(mh,big*tops[z]if tops[z]is not None else None)-u[i][0]*z[0]for z in back)
    cache[u[i]]=max(0,best),max(0,worst)
   risks[i]=cache[u[i]]
 pick=min(range(len(u)),key=lambda i:risks[i][1])
 safe=tuple(i for i,t in enumerate(risks)if not t[1])
 possible=tuple(i for i,t in enumerate(risks)if not t[0])
 return dict(leader='yes'if risks[0][1]==0 else 'no'if risks[0][0]>0 else 'open',
             safe=safe,possible=possible,pick=pick,maxloss=risks[pick][1],bounds=risks,optimistic=optimists)
def utility(u,left,known,i):

 ct=nalt=reg=0
 for pair,n in Counter(left).items():
  rem=list(left);rem.remove(pair)
  r=evaluate(u,rem,{**known,i:pair})
  ct+=n*((r['leader']!='open')+bool(r['safe']));nalt+=n*len(r['possible']);reg+=n*r['maxloss']
 return ct,-nalt,-reg
def next_query(u,left,known,method,priority=None):
 free=[i for i in range(len(u))if i not in known]
 if len(free)<=1:raise ValueError('last record implied')
 if method=='rank':return free[0]
 if method=='rival':
  t=evaluate(u,left,known);options=[i for i in free if i!=t['pick']]or free
  return max(options,key=lambda i:(i in t['possible'],t['optimistic'][i]))
 if method=='ai':return next(v for v in priority if v in free)
 if method not in ('bounds','hybrid'):raise ValueError(method)
 tie=priority if method=='hybrid'else list(range(len(u)))
 scores={};by={}
 for i in free:
  sym=(i==0,u[i])
  if sym not in by:by[sym]=utility(u,left,known,i)
  scores[i]=by[sym]
 return max(free,key=lambda i:(scores[i],-tie.index(i)))
