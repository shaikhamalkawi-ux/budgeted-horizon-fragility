from pathlib import Path
import pandas as pd
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
P=Path(__file__).resolve().parent
g=pd.read_csv(P/'results/R08_grouped_metrics.csv');g=g[g.beta==.1]
c=pd.read_csv(P/'results/R08_CCUS_baseline_metrics.csv');c=c[(c.beta==.1)&(c.H==2030)]
mpl.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':180,'pdf.fonttype':42})
fig,axes=plt.subplots(1,2,figsize=(9.4,3.3),gridspec_kw={'width_ratios':[1.05,1.35]})
ax=axes[0];colors=['#2a6471','#c28c36','#587d58'];labs=['2025 baseline','2025 matched','2026 baseline']
for j,v in enumerate(['capture','storage']):
 rows=[c[(c.view==v)&(c.release==2025)&(c.cohort=='baseline_all')].iloc[0],c[(c.view==v)&(c.cohort=='retrospective_same_status')].iloc[0],c[(c.view==v)&(c.release==2026)&(c.cohort=='baseline_all')].iloc[0]]
 for k,r in enumerate(rows):
  x=j+(k-1)*.24;ax.bar(x,r.IHFI_pct,.22,color=colors[k],label=labs[k] if j==0 else None);ax.text(x,r.IHFI_pct+.24,f'{r.IHFI_pct:.2f}',ha='center',fontsize=7.5)
ax.set_xticks([0,1],['Capture','Storage']);ax.set_ylabel('IHFI (%)');ax.set_ylim(0,25);ax.legend(frameon=False,fontsize=7,loc='upper center',ncol=1);ax.set_title('A  CCUS: admission changes estimand',loc='left',weight='bold',fontsize=10)
ax=axes[1]
for nm,k in [('EIA_dec24','Dec 2024'),('EIA_jun25','June 2025'),('EIA_dec25','Dec 2025'),('GEM_global','GEM global'),('GEM_United States','GEM US'),('GEM_Colombia','GEM Colombia')]:
 t=g[g.source==nm];ax.plot(t.H,t.gap_pp,marker='o',markersize=3,label=k,linestyle='-' if nm.startswith('EIA') else '--')
ax.set_ylim(-.045,1.12);ax.set_xticks(range(2025,2031));ax.set_ylabel('Independent minus shared IHFI (pp)');ax.set_title('B  Same-budget common-shift sensitivity',loc='left',weight='bold',fontsize=10);ax.legend(frameon=False,ncol=2,fontsize=7,loc='upper right');ax.grid(axis='y',alpha=.22)
fig.subplots_adjust(left=.075,right=.985,bottom=.15,top=.89,wspace=.33);fig.savefig(P/'figures/R08_admission_group.pdf',bbox_inches='tight');plt.close(fig)
