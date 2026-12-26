"""Build pooled summaries from authorized replay detail and redraw the public figure."""
from pathlib import Path
import argparse
import pandas as pd
import numpy as np
def aggregate(r):
    p=pd.read_csv(r/'R12_prefix_private.csv'); b=pd.read_csv(r/'R12_batch_private.csv')
    p['at25']=p.robust_cost<=np.floor(p.total_cost*.25)
    p['at10']=p.robust_cost<=np.floor(p.total_cost*.10)
    p['act25']=p.realized_cost<=np.floor(p.total_cost*.25)
    g=p.groupby(['method','failures']).agg(n=('at25','size'),certified25=('at25','sum'),certified10=('at10','sum'),eventual=('robust_cost','count'),median=('robust_cost','median'),realized25=('act25','sum')).reset_index()
    g.loc[g.method=='hindsight_oracle','realized25']=np.nan
    g.to_csv(r/'R12_pooled_prefix.csv',index=False)
    b.groupby(['method','failures','budget_fraction']).certified.agg(n='size',certified='sum').reset_index().to_csv(r/'R12_pooled_batch.csv',index=False)
    wide=p.pivot(index=['baseline','horizon','mode','fraction','rep','policy','ref','failures'],columns='method',values='robust_cost').reset_index()
    qs=[]
    for f,gg in wide.groupby('failures'):
        gg=gg[gg.hindsight_oracle.notna()]
        for m in ['random','capacity_cost','coefficient_cost','variance_proxy','directional_cost']:
            assert (gg[m]>=gg.hindsight_oracle).all()
            qs.append(dict(failures=f,method=m,n=len(gg),median_excess_cost=float((gg[m]-gg.hindsight_oracle).median()),exact_cost_matches=int((gg[m]==gg.hindsight_oracle).sum()),median_cost_ratio=float((gg[m]/gg.hindsight_oracle).median())))
    pd.DataFrame(qs).to_csv(r/'R12_paired_oracle_gap.csv',index=False)
def figure(r,out):
    import matplotlib;matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    p=pd.read_csv(r/'R12_cost_to_certainty.csv')
    t=p.groupby(['mode','method','failures'])[['robust_by_25pct','n']].sum()
    t['rate']=100*t.robust_by_25pct/t.n
    plt.rcParams.update({'font.size':8,'axes.labelsize':8,'axes.titlesize':9,'legend.fontsize':7.4,'pdf.fonttype':42})
    fig,axs=plt.subplots(1,2,figsize=(3.55,2.65),sharey=True)
    styles=[('coefficient_cost','Coefficient/cost','#006d77','o','-'),('directional_cost','Directional/cost','#c36518','x','--'),('capacity_cost','Capacity/cost','#70658c','s','-'),('random','Random','#676767','^',':'),('hindsight_oracle','Hindsight','#182d39','D','-.')]
    for ax,mode in zip(axs,['uniform','MW_weighted']):
        for m,label,c,mk,ls in styles:ax.plot([0,1,2],t.loc[(mode,m),'rate'].sort_index(),label=label,color=c,marker=mk,ls=ls,lw=1.1,ms=3.7)
        ax.set_xticks([0,1,2]);ax.set_ylim(0,100);ax.set_title('Uniform' if mode=='uniform' else 'MW-weighted');ax.grid(axis='y',alpha=.3);ax.set_xlabel('Failure cap')
    axs[0].set_ylabel('Certified (%)')
    fig.legend(handles=axs[0].lines,loc='lower center',ncol=2,bbox_to_anchor=(.5,.00),frameon=False)
    fig.subplots_adjust(bottom=.40,left=.15,right=.98,wspace=.18,top=.88)
    fig.savefig(out,bbox_inches='tight',pad_inches=.025)
    plt.close(fig)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--results',type=Path,required=True);p.add_argument('--aggregate-private',action='store_true');p.add_argument('--figure',type=Path);a=p.parse_args()
    if a.aggregate_private:aggregate(a.results)
    if a.figure:figure(a.results,a.figure)
