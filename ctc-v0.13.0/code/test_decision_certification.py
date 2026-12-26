"""Independent exhaustive enumeration, including true 0-bound ties and failure subsets."""
import random, itertools, json
from decision_certification import *
def subsets(ids):
    return [s for k in range(len(ids)+1) for s in itertools.combinations(ids,k)]
def run():
    rng=random.Random(12027); checks=0
    for _ in range(250):
        n=rng.randint(1,8); a=np.array([rng.randint(-20,20) for i in range(n)])
        z=np.array([rng.randrange(2) for i in range(n)])
        c=np.array([rng.randint(1,4) for i in range(n)])
        # Include permanently unknown coefficients, and known signed offset.
        residual=[rng.randint(-10,10) for i in range(rng.randint(0,3))]
        d=rng.randint(-20,20); zz=[-1]*(n+len(residual))
        lo,hi=interval([*a,*residual],zz);lo+=d;hi+=d
        gp,gm=directional(a,z)
        f=rng.randint(0,3); B=rng.randrange(int(c.sum())+1)
        all_subsets=subsets(tuple(range(n)))
        allg=[]; exact_min=None; max_width=0
        for J in all_subsets:
            jc=sum(c[list(J)])
            if jc>B and exact_min is not None and jc>=exact_min:continue
            # True endpoints by independently enumerating all binary completions.
            outcomes=[]; width=[]
            for F in subsets(J):
                if len(F)>f:continue
                S=set(J)-set(F); missing=[i for i in range(n+len(residual)) if i not in S]
                aa=[*a,*residual]; base=d+sum(aa[i]*z[i] for i in S)
                ll=base+sum(min(0,aa[i]) for i in missing);uu=base+sum(max(0,aa[i]) for i in missing)
                # Direct enumeration for a deterministic subset of trials.
                if _<10:
                    vals=[base+sum(aa[i]*v for i,v in zip(missing,bits)) for bits in itertools.product((0,1),repeat=len(missing))]
                    assert (ll,uu)==(min(vals),max(vals)); checks+=1
                outcomes.append(1 if ll>0 else -1 if uu<0 else 0)
                width.append((hi-lo)-(uu-ll))
            robust=outcomes[0] if len(set(outcomes))==1 and outcomes[0]!=0 else 0
            assert robust==robust_sign(lo,hi,gp[list(J)],gm[list(J)],f);checks+=1
            if robust and (exact_min is None or jc<exact_min):exact_min=int(jc)
            if jc<=B:max_width=max(max_width,min(width))
        assert oracle_cost(lo,hi,gp,gm,c,f)==exact_min;checks+=1
        J=robust_plan(abs(a),c,B,f);assert tail(abs(a[J]).tolist(),f)==max_width;checks+=1
        assert sum(c[J])<=B;checks+=1
        assert frontier(abs(a),c,B,f)[-1]==max_width;checks+=1
    return {'synthetic_instances':250,'independent_checks':checks,'status':'PASS'}
if __name__=='__main__':print(json.dumps(run(),indent=2))
