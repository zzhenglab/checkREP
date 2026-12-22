"""Numerical LP and least squares checks against the exact projection. Single-threaded."""
import os
for k in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS']:os.environ[k]='1'
import numpy as np,math,itertools
from scipy.optimize import linprog
from quadratic import *
def linear(h,x,y,dx,dy,peaks=False):
 H,xx,yy,a,b=(np.array(q,dtype=float)for q in (h,x,y,dx,dy))
 n=len(a);e=H@xx-yy;S=H*a
 m=np.maximum(abs(S).max(axis=1),b)
 Z=S/m[:,None];r=e/m;u=b/m
 A=np.c_[np.vstack([Z,-Z,np.eye(n),-np.eye(n)]),-np.r_[u,u,np.ones(2*n)]]
 B=np.r_[-r,r,np.zeros(2*n)]
 c=np.r_[np.zeros(n),1.]
 fit=linprog(c,A_ub=A,b_ub=B,bounds=(None,None),method='highs')
 if not fit.success:return dict(t='',compatible='',secure='',check='solver')
 scale=fit.fun
 residual=np.max(A@fit.x-B)
 dual=fit.ineqlin.marginals
 dual_gap=max(np.max(abs(A.T@dual-c)),np.max(dual),abs(B@dual-fit.fun)/max(1,abs(fit.fun)))
 if residual>1e-7 or dual_gap>1e-7:return dict(t=scale,compatible='',secure='',check='precision')
 okay=scale<=1+1e-7
 safe=''
 if okay and peaks:

  C=A[:2*n,:-1];rhs=B[:2*n]-A[:2*n,-1]
  reps=list(dict.fromkeys(tuple(row)for row in h));items=np.array(reps,dtype=float)
  good=False;unknown=False
  for p in items:
   if np.max(items@(xx+a*fit.x[:-1])-p@(xx+a*fit.x[:-1]))>1e-7:continue
   yes=True
   for q in items:
    if np.array_equal(p,q):continue
    v=p-q;k=max(1e-100,np.max(abs(v*a)))
    sol=linprog(v*a/k,A_ub=C,b_ub=rhs,bounds=(-1,1),method='highs')
    if not sol.success:unknown=True;yes=False;break
    if v@xx/k+sol.fun<-1e-7:yes=False;break
   if yes:good=True;break
  safe=int(good)if good or not unknown else ''
 return dict(t=scale,compatible=int(okay),secure=safe,check='ok')
def computation(values):
 t,x,y,hx,hy=design(values);h=projection(t);s,rs=evaluate(values)
 A=np.array(list(map(basis,t)),float);v=np.array(x,float)
 edges=np.any(A[:,1:4]!=0,axis=1)
 rank=lambda a:int(np.linalg.matrix_rank(a))
 assert rank(A)==10 and rank(A[edges])==9 and rank(A[~edges])==1
 assert rank(np.vstack([A[edges],A[~edges][0]]))==10
 fit=np.linalg.lstsq(A,v,rcond=None)[0]
 assert np.allclose(A@fit,[row['refit']for row in rs],rtol=1e-10,atol=1e-7)
 n=len(t);group_edge=[];lin_edge=[]
 for j,r in enumerate(t):
  g=np.arange(n)!=j
  if rank(A[g])==10:
   lo=A[j]@np.linalg.lstsq(A[g],v[g],rcond=None)[0]
   assert np.isclose(lo,rs[j]['loo'],rtol=1e-9,atol=1e-7)
  if edges[j]:
   assert rank(A[g])==10
   group_edge.append(lo)
   lin_edge.append(A[j,:4]@np.linalg.lstsq(A[g,:4],v[g],rcond=None)[0])
 def summary(pred):
  peak=np.isclose(max(pred),pred,rtol=1e-10,atol=1e-12)
  z=v[edges];reg=max(z)-z[peak]
  return int(np.any(reg==0)),float(np.min(reg)),float(np.max(reg)),float(np.sqrt(np.mean((z-np.array(pred))**2)))
 qa,ql,qh,qe=summary(group_edge);la,ll,lh,le=summary(lin_edge)
 assert math.isclose(qe,s['edge_loo_rmse'],abs_tol=1e-7,rel_tol=1e-9)
 first=linear(h,x,y,hx,hy,True)
 uniform=linear(h,x,y,[min(hx)]*n,[min(hy)]*n)
 if first['compatible']!='':assert s['exact']<=first['compatible']<=s['individual']
 if first['compatible']==1 and s['stable']==1:assert first['secure']in [1,'']
 return dict(**s,**first,fixed_precision=uniform['compatible'],rank_all=rank(A),rank_without_center=rank(A[edges]),quad_edge_hit=qa,quad_low=ql,quad_high=qh,linear_edge_hit=la,linear_low=ll,linear_high=lh,linear_rmse=le),rs
def controls():
 t=[z for z in itertools.product([-1,0,1],repeat=3)if sum(map(abs,z))==2]+[(0,0,0)]*3
 v=[list(r)+[str(dot(basis(r),range(1,11)))]*2 for r in t]
 a,_=computation(v);assert a['compatible']
 v[-1][-1]='1.4';v[-2][-1]='0.6'
 s,_=computation(v);assert s['individual']and s['compatible']==0
 print('Known fit and joint counterexample verified',s['t'])
if __name__=='__main__':controls()
