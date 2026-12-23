"""Three-factor response-surface reconstruction. No optimization software needed for the exact core."""
from fractions import Fraction as Q
from decimal import Decimal
import math,itertools,collections
from statistics import mean
def half(s):return Q(10)**Decimal(str(s)).as_tuple().exponent/2
def design(values):
 x1,x2,x3,meas,pred=zip(*values)
 lev=[sorted(set(map(Q,t)))for t in [x1,x2,x3]]
 assert all(len(t)==3 for t in lev)
 coded=[tuple(lev[i].index(Q(z))-1 for i,z in enumerate(v[:3]))for v in values]
 assert set(coded)=={z for z in itertools.product([-1,0,1],repeat=3)if sum(abs(u)for u in z)in (0,2)}
 center=coded.count((0,0,0))
 assert center==len(coded)-12
 return coded,list(map(Q,meas)),list(map(Q,pred)),list(map(half,meas)),list(map(half,pred))
def basis(t):
 a,b,c=t
 return [1,a,b,c,a*b,a*c,b*c,a*a,b*b,c*c]
def hat(a,b,n):
 if not any(a)or not any(b):return Q(int(a==b),n-12)
 prod=sum(i*j for i,j in zip(a,b))
 same=tuple(map(abs,a))==tuple(map(abs,b))
 return Q(prod,8)+Q((1+math.prod(i*j for i,j in zip(a,b)if i))*int(same),4)
def dot(a,b):return sum(i*j for i,j in zip(a,b,strict=True))
def projection(t):return [[hat(a,b,len(t))for b in t]for a in t]
def winners(x):return {i for i in range(len(x))if x[i]==max(x)}
def evaluate(values):
 t,x,y,hx,hy=design(values);n=len(t)
 h=projection(t);z=[dot(row,x)for row in h]
 assert sum(h[i][i]for i in range(n))==10 and [dot(row,z)for row in h]==z
 for col in zip(*map(basis,t)):assert all(dot(row,col)==v for row,v in zip(h,col))
 d=[abs(i-j)for i,j in zip(z,y)]
 m=[dot(list(map(abs,row)),hx)for row in h]
 strict=[v<=p for v,p in zip(d,hy)]
 relax=[v<=a+b for v,a,b in zip(d,hy,m)]
 ss=sum((v-mean(x))**2 for v in x)
 rss=sum((a-b)**2 for a,b in zip(z,x))
 groups=list(dict.fromkeys(t));indices=[[i for i,u in enumerate(t)if u==g]for g in groups]
 avg=lambda s:[mean(s[i]for i in a)for a in indices]
 mx,my,mz=map(avg,[x,y,z]);X,Y,Z=map(winners,[mx,my,mz])
 H=[h[a[0]]for a in indices]
 def worst(i):return max(mz[j]-mz[i]+dot([abs(p-q)for p,q in zip(H[i],H[j])],hx)for j in range(len(groups)))
 secure=[i for i in Z if worst(i)==0]
 def loss(ids):return [float(max(mx)-mx[i])for i in ids]
 loo=[None if h[i][i]==1 else v-(v-u)/(1-h[i][i]) for i,(v,u) in enumerate(zip(x,z))]
 edges=[i for i,r in enumerate(t)if any(r)]
 ce=[i for i,r in enumerate(t)if not any(r)]
 assert all(z[i]==mean(x[j]for j in ce) for i in ce)
 assert all(h[i][i]==Q(3,4)for i in edges)
 def err(ii):
  if any(loo[i]is None for i in ii):return ''
  return math.sqrt(float(mean((x[i]-loo[i])**2 for i in ii)))
 q=dict(rows=n,settings=len(groups),centre=len(ce),r2=float(1-rss/ss)if ss else'',rmse=math.sqrt(float(rss/n)),max_gap=float(max(d)),
        exact=int(all(strict)),rows_exact=sum(strict),individual=int(all(relax)),rows_possible=sum(relax),common_peak=int(bool(Z&Y)),
        identical_peak=int(Z==Y),original_pick=int(bool(X&Y)),refit_pick=int(bool(X&Z)),tied=int(len(Z)>1),
        y_tied=int(len(Y)>1),x_tied=int(len(X)>1),stable=int(bool(secure)),min_regret=min(loss(Z)),max_regret=max(loss(Z)),original_min=min(loss(Y)),
        original_max=max(loss(Y)),center_optimum=int(groups.index((0,0,0))in Z),
        edge_loo_rmse=err(edges),row_loo_rmse=err(range(n)),centre_loo_rmse=err(ce),printed_centre_disagree=int(len({y[i]for i in ce})>1))
 records=[dict(row=i+1,code=' '.join(map(str,r)),observed=str(values[i][3]),reported=str(values[i][4]),refit=float(z[i]),
       lower=float(z[i]-m[i]),upper=float(z[i]+m[i]),compatible=int(relax[i]),loo=''if loo[i]is None else float(loo[i]))for i,r in enumerate(t)]
 return q,records
def control():
 t=[z for z in itertools.product([-1,0,1],repeat=3)if sum(map(abs,z))==2]+[(0,0,0)]*3
 values=[list(r)+[str(dot(basis(r),range(1,11)))]*2 for r in t]
 s,records=evaluate(values)
 assert s['exact']and s['r2']==1
 values[-1][-1]='17'
 z,w=evaluate(values);assert not z['individual']
 return True
if __name__=='__main__':print('Synthetic positive and negative controls',control())
