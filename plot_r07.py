from pathlib import Path
import pandas as pd
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).parent
d=pd.read_csv(P/'results/R07_calendar_profiles.csv').query("cohort=='snapshot_dec24' and H==2027")
plt.rcParams.update({'font.size':8,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
fig,ax=plt.subplots(figsize=(3.45,2.25))
x=d.beta_years;ax.fill_between(x,d.annual,d.upper,color='#cce3e2',label='Year only');ax.fill_between(x,d.hist_lower,d.hist_upper,color='#edc68b',label='Year + technology histogram');ax.plot(x,d.monthly,color='#00676b',lw=1.5,label='Exact months');ax.set_xlabel('Budget (record-years per incumbent)');ax.set_ylabel('Worst loss (%)');ax.set_xlim(0,.1);ax.set_ylim(bottom=0);ax.grid(axis='y',alpha=.22);ax.legend(loc='upper left',frameon=False,fontsize=6.8);fig.tight_layout(pad=.45);fig.savefig(P/'figures/calendar_eia.pdf');plt.close(fig)
