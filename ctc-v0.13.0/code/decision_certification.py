"""Integer-valued exact certificates; no probabilities required for validity."""
import numpy as np

def sign(lo,hi):
    return 1 if lo>0 else -1 if hi<0 else 0

def interval(a, labels):
    """labels: -1 unknown, 0/1 revealed; exact integer units."""
    d=sum(int(x)*int(z) for x,z in zip(a,labels) if z>=0)
    return (d+sum(min(0,int(x)) for x,z in zip(a,labels) if z<0),
            d+sum(max(0,int(x)) for x,z in zip(a,labels) if z<0))

def directional(a,z):
    x=np.asarray(a,dtype=np.int64); y=np.asarray(z,dtype=np.int64)
    assert np.all((y==0)|(y==1))
    return x*y-np.minimum(x,0), np.maximum(x,0)-x*y

def tail(g,f):
    return int(sum(g)-sum(sorted(g,reverse=True)[:f]))

def frontier(v,c,B,f):
    """Exact max worst-case gain for every integral budget 0..B."""
    v=np.asarray(v,dtype=np.int64); c=np.asarray(c,dtype=np.int64)
    keep=(v>0)&(c<=B); v,c=v[keep],c[keep]
    best=np.zeros(B+1,dtype=np.int64)
    for t in ([int(max(v,default=0))] if f==0 else np.unique(v)):
        dp=np.zeros(B+1,dtype=np.int64)
        for x,k in zip(v,c):
            dp[k:]=np.maximum(dp[k:],dp[:-k]+min(x,t))
        best=np.maximum(best,dp-f*t)
    return best

def robust_plan(v,c,B,f):
    """Exact robust-width batch witness; deterministic ties."""
    v=np.asarray(v,dtype=np.int64); c=np.asarray(c,dtype=np.int64)
    ix=np.flatnonzero((v>0)&(c<=B)); vv=v[ix]; cc=c[ix]
    B=min(B,int(cc.sum()))
    best=0; bt=0
    for t in ([int(max(vv,default=0))] if f==0 else np.unique(vv)):
        dp=np.zeros(B+1,dtype=np.int64)
        for x,k in zip(vv,cc):
            dp[k:]=np.maximum(dp[k:],dp[:-k]+min(x,t))
        if dp[-1]-f*t>best: best=int(dp[-1]-f*t); bt=int(t)
    if best==0:return np.array([],dtype=int)
    dp=np.zeros((len(ix)+1,B+1),dtype=np.int64)
    for i,(x,k) in enumerate(zip(vv,cc),1):
        dp[i]=dp[i-1]
        dp[i,k:]=np.maximum(dp[i,k:],dp[i-1,:-k]+min(x,bt))
    ids=[]; b=B
    for i in range(len(ix),0,-1):
        if dp[i,b]>dp[i-1,b]:
            ids.append(ix[i-1]); b-=cc[i-1]
    assert tail(v[ids].tolist(),f)==best
    return np.array(sorted(ids),dtype=int)

def oracle_cost(lo,hi,gp,gm,c,f):
    """Hindsight minimum nonadaptive budget robust to any <=f failed attempts."""
    if sign(lo,hi):return 0
    out=[]
    for g,threshold in [(gp,-lo),(gm,hi)]:
        if tail(g.tolist(),f)<=threshold:continue
        B=int(c[g>0].sum())
        F=frontier(g,c,B,f)
        idx=np.flatnonzero(F>threshold)
        if len(idx):out.append(int(idx[0]))
    return min(out) if out else None

def robust_sign(lo,hi,gp,gm,f):
    return sign(lo+tail(list(gp),f),hi-tail(list(gm),f))

def prefix_costs(lo,hi,gp,gm,c,order,f):
    """First robust certifiable prefix and first realized certificate with first f failures."""
    r=None; actual=None; pay=0; lp=0; um=0
    G=[]; H=[]; L=lo; U=hi
    for j,i in enumerate(order):
        pay+=int(c[i]); x=int(gp[i]); y=int(gm[i])
        lp+=x; um+=y
        G=sorted(G+[x],reverse=True)[:f]; H=sorted(H+[y],reverse=True)[:f]
        if r is None and sign(lo+lp-sum(G),hi-um+sum(H)): r=pay
        if j>=f: L+=x; U-=y
        if actual is None and sign(L,U): actual=pay
        if r is not None and actual is not None:break
    return r,actual
