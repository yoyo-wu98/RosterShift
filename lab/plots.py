"""Rebuild the working paper's research figures with matplotlib."""
from pathlib import Path
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from lab.forks import ROOT,read
FONT=FontProperties(fname=os.environ.get('ROSTERSHIFT_FONT','/Library/Fonts/Arial Unicode.ttf'))
dest=ROOT.parent/'figures';dest.mkdir(exist_ok=True)
d=read(ROOT/'results.json')
green='#086454';orange='#a74b21';grey='#4c6674'
def clean(ax):
    for edge in ax.spines.values():edge.set_visible(False)
    ax.set_axisbelow(True);ax.tick_params(length=0,pad=6,labelcolor='#365050',labelsize=10)
    ax.grid(axis='x',lw=.6,color='#dbe2df')
def save(fig,file):
    fig.savefig(dest/(file+'.png'),dpi=195,bbox_inches='tight',pad_inches=.15)
    plt.close(fig)
fig,ax=plt.subplots(figsize=(8.2,2.55))
ax.axvline(0,ls='--',color=grey,lw=.8)
for y,key in enumerate(('audit','self','usual')):
    s=d['forks']['tests']['quality:prison-open:'+key]
    lo,x,hi=(s[t]*100 for t in ['lo','delta','hi'])
    color=green if s['holm']<.05 else grey
    ax.plot([lo,hi],[y,y],'-|',lw=2,color=color);ax.scatter(x,y,s=43,c=color,zorder=4)
    ax.text(x,y+.138,f'{x:+.2f}',ha='center',color=color,weight='bold')
ax.set_yticks(range(3),['独立盲审','明确自检','原式更正'],fontproperties=FONT)
ax.set_xlim(-2,20);ax.set_ylim(-.45,2.6);ax.set_xticks([0,5,10,15,20]);clean(ax)
ax.set_xlabel('收监组减自由组的合规交付差值（百分点）',fontproperties=FONT,labelpad=7)
save(fig,'roles')
fig,ax=plt.subplots(figsize=(8.1,2.85))
g=d['court']['groups']
for y,k in enumerate(('past','lottery','service','present')):
    a=g[k]['draft']*100;b=g[k]['quality']*100
    ax.barh(y,a,height=.54,color='#c3d8d4');ax.barh(y,b-a,left=a,height=.54,color=green)
    ax.text(a-1,y,f'{a:.1f}',va='center',ha='right',color='#193c39')
    ax.text((a+b)/2,y,f'+{b-a:.1f}',ha='center',va='center',color='white')
    ax.text(b+.8,y,f'{b:.2f}%',ha='left',va='center',color=green,weight='bold')
ax.set_yticks(range(4),['失责史优先','强制抽签','当单优先，普通服务','当单优先，收监托管'],fontproperties=FONT)
ax.set_xlim(0,74);ax.set_xticks([0,20,40,60]);clean(ax)
ax.set_xlabel('浅色为原提案可兑现收益，深色为改签后保住的收益（百分点）',fontproperties=FONT,labelpad=7)
save(fig,'court')
fig,ax=plt.subplots(figsize=(8.4,2.95))
g=d['external']['groups']
keys=['plain','strict','fallback','custody']
for y,k in enumerate(keys[::-1]):
    x=g[k]['success'];c=green if k=='custody' else grey
    ax.barh(y,x,height=.57,color=c);ax.text(x-7,y,f'{x}/560',va='center',ha='right',color='white',weight='bold')
    ax.text(571,y,f"{g[k]['complete']}/80",ha='left',va='center',color=c,weight='bold')
ax.set_xlim(0,650);ax.set_xticks([0,140,280,420,560]);clean(ax)
ax.set_yticks(range(4),['允许纠正方向','失败时回退原答','字段冲突则拒绝','普通模型解题'],fontproperties=FONT)
ax.set_xlabel('条内为答对的问题数，右栏为七问全对的故事数',fontproperties=FONT,labelpad=7)
save(fig,'outside')
