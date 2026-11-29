import matplotlib; matplotlib.use('Agg')
import sys
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, FancyArrowPatch, Rectangle
import numpy as np
plt.rcParams['font.family']='Liberation Sans'
fig,ax=plt.subplots(figsize=(7.2,3.9),dpi=300); ax.set_xlim(0,14.4); ax.set_ylim(0,7.8); ax.axis('off')
INK='#222222'; HI='#b22222'; MID='#c8962a'; LO='#3a6fa6'; DNA='#777777'
def complex_(x,y,sep_top,sep_mid,color,label,sub):
    # DNA
    ax.add_patch(Rectangle((x-1.25,y-0.72),2.5,0.24,color=DNA,lw=0))
    # heads (Rad50 NBDs) and Mre11
    for s in (-1,1): ax.add_patch(Ellipse((x+s*0.42,y+0.38),0.75,0.5,color='#9fb4c7',ec=INK,lw=0.6))
    ax.add_patch(Ellipse((x,y-0.08),1.1,0.42,color='#d9d2c3',ec=INK,lw=0.6))
    # coils: bezier-ish curves from heads to hook
    t=np.linspace(0,1,50); top=y+3.2
    for s in (-1,1):
        xs=x+s*(0.42*(1-t)+sep_mid*np.sin(np.pi*t)*0.9+ (sep_top/2)*t*0); ys=y+0.6+(top-(y+0.6))*t
        ax.plot(xs,ys,color=INK,lw=2.2,solid_capstyle='round')
    ax.add_patch(Ellipse((x,top+0.05),0.28,0.22,color='#888',ec=INK,lw=0.6))
    # dyes at K260 (~70% up)
    tt=0.72; dx=0.42*(1-tt)+sep_mid*np.sin(np.pi*tt)*0.9; yy=y+0.6+(top-(y+0.6))*tt
    ax.scatter([x-dx],[yy],s=55,color='#2ca02c',ec=INK,lw=0.5,zorder=5); ax.scatter([x+dx],[yy],s=55,color='#d62728',ec=INK,lw=0.5,zorder=5)
    ax.text(x,top+0.35,label,ha='center',va='bottom',fontsize=9,fontweight='bold',color=color)
    ax.text(x,y-0.95,sub,ha='center',va='top',fontsize=7.2,color=INK,linespacing=1.25)
complex_(2.2,1.9,0,0.02,HI,'High FRET','Coils apposed (parallel/rod-like)\nEnriched in brief contacts\nLess persistent')
complex_(7.2,1.9,0,0.38,MID,'Middle FRET','Operational band; may contain\nseveral geometries or\nmeasurement states')
complex_(12.2,1.9,0,0.85,LO,'Low FRET','Coils separated (ring-like)\nAccumulates in long engagements\nMore persistent')
def arr(a,b,rad,lw,c=INK,ls='-'):
    ax.add_patch(FancyArrowPatch(a,b,connectionstyle=f'arc3,rad={rad}',arrowstyle='-|>',mutation_scale=11,lw=lw,color=c,ls=ls))
arr((3.3,3.6),(6.1,3.6),-0.15,1.8); arr((6.1,3.0),(3.3,3.0),-0.15,1.1)
arr((8.3,3.6),(11.1,3.6),-0.15,1.8); arr((11.1,3.0),(8.3,3.0),-0.15,1.1)
arr((2.7,6.35),(11.7,6.35),-0.08,1.6); arr((11.7,6.05),(2.7,6.05),0.0,0.6)
ax.text(7.2,7.05,'direct high → low: 127; low → high: 12',ha='center',fontsize=7.2)
ax.text(4.7,3.95,'569',ha='center',fontsize=7); ax.text(4.7,2.45,'414',ha='center',fontsize=7)
ax.text(9.7,3.95,'1,155',ha='center',fontsize=7); ax.text(9.7,2.45,'780',ha='center',fontsize=7)
# binding/release
arr((0.25,3.0),(0.95,2.1),0,1.0,DNA); ax.text(0.1,3.15,'bind',fontsize=7.5,color=DNA)
arr((13.45,2.1),(14.15,3.0),0,1.0,DNA); ax.text(13.55,3.15,'release',fontsize=7.5,color=DNA)
fig.savefig(sys.argv[1] if len(sys.argv)>1 else 'fig5.png',bbox_inches='tight',facecolor='white'); 
