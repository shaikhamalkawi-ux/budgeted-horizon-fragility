from pathlib import Path
import pandas as pd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).parent
d=pd.read_csv(P/'results/R04_stratified_coupling.csv').query('beta==0.1')
plt.rcParams.update({'font.size':8,'axes.labelsize':8,'legend.fontsize':7,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
fig,axs=plt.subplots(2,2,figsize=(3.45,3.15),sharex=True,sharey=True,layout='constrained')
for (view,g),ax in zip(d.groupby('view',sort=False),axs.flat):
    x=g.H-g.H.iloc[2]
    ax.fill_between(x,100*g.global_min,100*g.global_max,color='#D5DDE6',label='Global')
    ax.fill_between(x,100*g.refined_min,100*g.refined_max,color='#75B5C4',label='Refined')
    ax.plot(x,100*g.actual,color='#143D5B',marker='o',lw=1.5,ms=3,label='Actual')
    ax.set_title(view,fontsize=8,pad=2);ax.set_xticks([-2,-1,0,1,2]);ax.grid(alpha=.15)
    ax.set_ylim(0,65)
fig.supxlabel('Horizon offset (years)',fontsize=8);fig.supylabel('IHFI (%)',fontsize=8)
handles,labels=axs[0,0].get_legend_handles_labels();fig.legend(handles,labels,loc='outside upper center',fontsize=7,frameon=False,ncol=3)
fig.savefig(P/'figures/r04_strata_horizons.pdf');plt.close(fig)
