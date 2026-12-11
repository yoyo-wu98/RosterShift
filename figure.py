from pathlib import Path
import json,os
os.environ.setdefault('MPLCONFIGDIR',str(Path.home()/'.cache/matplotlib'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
ROOT=Path(__file__).resolve().parent
font=font_manager.FontProperties(fname='/Library/Fonts/Arial Unicode.ttf')
data={s:json.loads((ROOT/(s+'-stats.json')).read_text()) for s in ('base','appeal','signature')}
series=[('初试 · 签发托管与自由','appeal','review_notice/open_notice'),('复验 · 签发托管与自由','signature','prison/open'),('复验 · 归责与强制抽签','signature','prison/lottery'),('复验 · 监狱与中性措辞','signature','prison/neutral'),('初试 · 签发托管与完全停工','appeal','review_notice/court_notice'),('一次失责停两班与两次停一班','base','strict/court')]
fig,ax=plt.subplots(figsize=(8.6,3.15));fig.subplots_adjust(left=.34,right=.98,top=.94,bottom=.2)
for y,(label,s,k) in enumerate(series):
 v=data[s]['tests']['delivered:'+k];lo,m,hi=[v[x]*100 for x in ('lo','delta','hi')]
 color='#17675c' if v['holm']<.05 else '#678296'
 ax.plot([lo,hi],[y,y],color=color,lw=2.0);ax.plot([lo,hi],[y,y],'|',color=color);ax.scatter([m],[y],s=33,c=color,zorder=3)
ax.axvline(0,color='#69716e',linestyle='--',lw=.8);ax.set_yticks(range(len(series)),[s[0] for s in series],fontproperties=font);ax.invert_yaxis();ax.tick_params(length=0,pad=7);ax.grid(axis='x',color='#d7dedb',alpha=.74);ax.set_axisbelow(True)
for spine in ax.spines.values():spine.set_visible(False)
ax.set_xlabel('每个原定岗位班次的合规交付差值（百分点）',fontproperties=font);fig.savefig(ROOT/'effects.png',dpi=180,bbox_inches='tight',facecolor='white')
