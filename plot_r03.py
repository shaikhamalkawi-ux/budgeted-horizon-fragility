"""Draw pointwise pairing controls using exact scaled source decimals and record examples."""
from pathlib import Path
import sys,argparse
from fractions import Fraction
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0,str(Path(__file__).resolve().parent/'toolkit'))
from bhf_toolkit import scaled_weights,curve,audit,classify,coupling_bounds
from run import extract,instance
from experiment_r03 import SRC,H0
def main(data):
    d=extract(data)
    plt.rcParams.update({'font.size':8.3,'axes.labelsize':8.3,'legend.fontsize':8,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
    fig,axes=plt.subplots(2,2,figsize=(6.9,3.4),sharex=True,sharey=True,layout='constrained')
    examples=[]
    for ax,(view,t) in zip(axes.flat,d.items()):
        H=H0[view]; _,x,c,_,_,*_=instance(t,H); n=len(c); B=int(.1*n)
        fn,col=SRC[view]; raw=pd.read_csv(next(data.rglob(fn)),dtype=str)[col]
        w,s=scaled_weights(raw.loc[x.index].tolist()); C=sum(map(int,w)); K=int(.2*n)
        a=curve(c,w,K); l,u=coupling_bounds(c,w,K)
        xx=np.arange(K+1)/n
        # Extend final step to common x=.2 when floor(beta*n) is not a grid endpoint.
        if xx[-1]<.2:xx=np.append(xx,.2);a=np.append(a,a[-1]);l=np.append(l,l[-1]);u=np.append(u,u[-1])
        def pct(v):return 100*np.asarray(v,dtype=float)/C
        ax.fill_between(xx,pct(l),pct(u),step='post',color='#94BED7',alpha=.45,label='Sharp coupling range')
        ax.step(xx,pct(l),where='post',color='#527895',lw=.8,ls='--')
        ax.step(xx,pct(u),where='post',color='#527895',lw=.8,ls='--')
        ax.step(xx,pct(a),where='post',color='#9B330C',lw=1.5,label='Actual pairing')
        ax.set_title(view,loc='left',weight='bold',fontsize=9);ax.grid(alpha=.18);ax.set_xlim(0,.20);ax.set_ylim(0,85)
        ax.set_xticks([0,.05,.10,.15,.20])
        if ax in axes[:,0]:ax.set_ylabel('Worst gross loss (%)')
        if ax in axes[-1,:]:ax.set_xlabel('Revision budget / incumbent')
        V,E,A=audit(c,w,B); j=max(range(n),key=lambda j:V-E[j]); P,N=classify(V,E,A,Fraction(19,20)*V)
        examples.append({'view':view,'horizon':H,'source_file':fn,'row_ordinal_1based':int(x.index[j])+1,'capacity_exact':str(Fraction(int(w[j]),s)),'capacity_display':float(Fraction(int(w[j]),s)),'year':int(x.iloc[j].a),'cost':int(c[j]),'B':B,'necessary95':N[j],'V_pct':100*float(Fraction(V,C)),'E_pct':100*float(Fraction(E[j],C)),'REL_pp':100*float(Fraction(V-E[j],C))})
    axes[0,0].legend(loc='upper left',frameon=False,fontsize=7.1)
    fig.savefig('figures/coupling_controls.pdf');plt.close(fig)
    pd.DataFrame(examples).to_csv('results/R03_anchor_record_examples.csv',index=False)
    print(pd.DataFrame(examples).to_string(index=False))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);main(p.parse_args().data)
