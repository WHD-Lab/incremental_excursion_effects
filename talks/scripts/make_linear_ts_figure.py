#!/usr/bin/env python3
"""Make a Gaussian Thompson-sampling teaching figure.

All numbers in this file are invented for a mathematical illustration. They are
not study observations, fitted LS4L parameters, or research results. A scalar
prior N(0,.4^2) and contrast estimate .3125 with SE .30 yield posterior
N(.20,.24^2), whose positive probability is .797671619.
"""
from pathlib import Path
import os
import tempfile
from math import erf, sqrt, pi

os.environ.setdefault('MPLCONFIGDIR',str(Path(tempfile.gettempdir())/'research-talk-matplotlib'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'talks/figures/research'
OUT.mkdir(parents=True,exist_ok=True)
NAVY,MAIZE,LIGHT,GRAY='#00274C','#FFCB05','#F2F5F8','#8493A2'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':20,'axes.labelsize':21,'xtick.labelsize':20,'ytick.labelsize':20,'text.color':NAVY,'axes.labelcolor':NAVY,'xtick.color':NAVY,'ytick.color':NAVY,'svg.fonttype':'none','pdf.fonttype':42})
mu,sd=.2,.24
prob=(1+erf(mu/(sd*sqrt(2))))/2
xx=np.linspace(-.64,1.04,1601)
yy=np.exp(-.5*((xx-mu)/sd)**2)/(sd*sqrt(2*pi))
fig,ax=plt.subplots(figsize=(11.5,2.3),facecolor='white')
ax.fill_between(xx,0,yy,where=xx<0,color='#DDE5EC',interpolate=True)
ax.fill_between(xx,0,yy,where=xx>=0,color=MAIZE,alpha=.65,interpolate=True)
ax.plot(xx,yy,lw=3,color=NAVY)
ax.axvline(0,ls=(0,(3,3)),lw=1.4,color=GRAY)
ax.text(.27,.55,'80%',ha='center',va='center',fontsize=30,weight='bold',color=NAVY)
ax.set(xlim=(-.64,1.04),ylim=(0,1.9))
ax.set_xticks([-.4,0,.4,.8])
ax.set_yticks([])
for edge in ['left','right','top']:ax.spines[edge].set_visible(False)
ax.spines['bottom'].set_color('#BCC7D1')
ax.tick_params(axis='x',length=0,pad=7)
fig.subplots_adjust(left=.015,right=.99,top=.98,bottom=.22)
for ext in ['svg','pdf','png']:
 fig.savefig(OUT/f'linear-ts.{ext}',dpi=170,bbox_inches='tight',pad_inches=.12)
plt.close(fig)
(OUT/'linear-ts-NOTES.txt').write_text('TEACHING EXAMPLE ONLY: invented Gaussian posterior delta(s)|data ~ Normal(0.20, 0.24^2). Positive probability = '+str(prob)+'. No study data or fitted parameters. Plot is a schematic numerical example, not a research result.\n')
print(f'Created {OUT}/linear-ts.(svg/pdf/png); P(delta>0)={prob:.9f}')
