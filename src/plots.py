"""Figures for the GitHub report. All arguments are simulation results."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
from matplotlib.patches import FancyArrowPatch, Rectangle, Circle, Polygon
import numpy as np
from dynamics import FIG

ink,sub,grid='#142C42','#486176','#D9E3EB'
blue,teal,red,gold,gray='#1E5ABC','#007D75','#C3412B','#9D6800','#5A6479'
series=[teal,blue,red]
plt.rcParams.update({'font.size':10,'axes.edgecolor':grid,'axes.spines.top':False,
 'axes.spines.right':False,'axes.labelcolor':ink,'text.color':ink,
 'xtick.color':sub,'ytick.color':sub,'grid.color':grid,'grid.linewidth':.6,
 'axes.titleweight':'bold','axes.titlelocation':'left','axes.titlepad':11,
 'axes.titlesize':12,'font.family':'DejaVu Sans','axes.axisbelow':True,
 'lines.linewidth':1.75,'legend.frameon':False,'savefig.dpi':165,'axes.unicode_minus':True})

def new(n,m,title,subhead,ht):
    fig,ax=plt.subplots(n,m,figsize=(12,ht),squeeze=False)
    fig.subplots_adjust(top=1-1.26/ht,left=.083,right=.976,bottom=.67/ht,wspace=.31,hspace=.58)
    fig.text(.053,1-.16/ht,title,fontsize=18,weight='bold',va='top')
    fig.text(.054,1-.57/ht,subhead,fontsize=10.5,va='top',color=sub)
    for a in ax.flat:
        a.grid(True)
        a.xaxis.set_major_locator(MaxNLocator(6))
        a.yaxis.set_major_locator(MaxNLocator(5))
        a.margins(x=.01,y=.12)
    return fig,ax

def save(f,name):
    f.savefig(FIG/name,facecolor='white')
    plt.close(f)

def labels(ax,title,y,x='Time (s)'):
    ax.set_title(title)
    ax.set_ylabel(y)
    ax.set_xlabel(x)

def key(f,ax,cols=3):
    lines,names=ax.get_legend_handles_labels()
    f.legend(lines,names,loc='upper right',ncol=cols,bbox_to_anchor=(.985,.997),
             columnspacing=1.3,handlelength=2.1,fontsize=10)

def compare(q,cases,sweep):
    f,a=new(2,2,'One bump, three speeds',
        'The road rises by 14 mm in each trial. Shading marks the full passage of the slowest car.',7.8)
    for b,c in zip(cases,series):
        for ax,values in zip(a.flat,[1000*b.s,b.acc,1000*b.d,b.N]):
            ax.plot(b.t,values,color=c,label=f'{b.speed:g} m/s')
    for ax,title,lab in zip(a.flat,['Chassis height','Chassis acceleration',
                                    'Wheel travel relative to the chassis','Vertical force at the road'],
                            ['Rise  s  (mm)','Acceleration  (m/s²)','Travel  d  (mm)','Normal load  (N)']):
        labels(ax,title,lab)
        ax.set_xlim(.12,1.10)
        ax.axvspan(q.spec['onset'],q.spec['onset']+q.spec['bump_length']/cases[0].speed,
                   color='#EDF3F8',zorder=-1)
    a[1,1].axhline(q.A*q.g,color=gray,ls=':',lw=1)
    a[1,1].set_ylim(bottom=0)
    key(f,a[0,0]);save(f,'speed.png')
    f,a=new(1,3,'Speed sweep','Each marker is a separate simulation. Larger dots pick out the three main trials.',4.35)
    f.subplots_adjust(wspace=.40)
    for ax,col,caption,unit in zip(a.flat,[2,3,5],['Peak body rise','Peak acceleration magnitude',
            'Lightest tire load'],['Rise (mm)','Acceleration (m/s²)','Normal load (N)']):
        labels(ax,caption,unit,'Speed (m/s)')
        ax.plot(sweep[:,0],sweep[:,col],'.-',color=ink,lw=1.3)
        for b,c in zip(cases,series):
            sel=sweep[sweep[:,0]==b.speed]
            if len(sel): ax.scatter(b.speed,sel[0,col],color=c,s=65,zorder=5,edgecolor='white')
    save(f,'sweep.png')

def histories(free,cases):
    f,a=new(3,2,'Coordinates and rates','The free release and the three bump runs all start at rest. Positive travel brings the wheel toward the chassis.',10.3)
    for i,(title,name,rate,units) in enumerate([
            ('Chassis','s','v',('s  (mm)','ds/dt  (m/s)')),
            ('Relative travel','d','w',('d  (mm)','dd/dt  (m/s)')),
            ('Wheel centre','u','vu',('u  (mm)','du/dt  (m/s)'))]):
        for j,(prop,factor) in enumerate([(name,1000),(rate,1)]):
            ax=a[i,j]
            for b,col in zip([free]+cases,[gray]+series):
                ax.plot(b.t,getattr(b,prop)*factor,color=col,
                        label=f'{b.speed:g} m/s' if b.speed else 'Free',
                        lw=1.48,ls='-' if b.speed else '--')
            labels(ax,title+(' displacement' if not j else ' velocity'),units[j])
    key(f,a[0,0],4);save(f,'coordinates.png')
    f,a=new(2,2,'Phase portraits','A point moves through each curve in time. Each dot marks the initial state.',7.65)
    for row,(name,rate,tag) in enumerate([('s','v','Chassis'),('d','w','Suspension travel')]):
        for j,group in enumerate([[free],cases]):
            ax=a[row,j]
            for b,c in zip(group,series if j else [gray]):
                x=getattr(b,name)*1e3
                v=getattr(b,rate)
                ax.plot(x,v,color=c,lw=1.45,label=f'{b.speed:g} m/s')
                ax.scatter(x[0],v[0],s=34,color=ink,zorder=5)
            labels(ax,tag+('  /  bump' if j else '  /  free release'),f'd{name}/dt  (m/s)',name+'  (mm)')
    key(f,a[0,1]);save(f,'phase.png')

def energies(free,un,cases):
    f,a=new(3,2,'Energy and road work','All energies are measured from static equilibrium. The bottom right panel checks input work against storage and dissipation.',10.4)
    for ax,b,ttl in zip(a.flat,[un,free]+cases,['Free  /  damper removed','Free  /  damper active']+
                         [f'Bump  /  {b.speed:g} m/s' for b in cases]):
        for name,col,lab in [('T',teal,'Kinetic T'),('V',gold,'Potential V'),('E',ink,'Total E')]:
            ax.plot(b.t,getattr(b,name),color=col,label=lab,lw=1.35)
        labels(ax,ttl,'Energy (J)')
        ax.set_ylim(bottom=-.02)
        if b is un:
            ax.set_xlim(0,1.0)
    ax=a[2,1]
    for b,c in zip(cases,series):
        ax.plot(b.t,b.resid*1000,color=c,label=f'{b.speed:g} m/s',lw=1.2)
    ax.set_xlim(.15,.85);labels(ax,'Energy balance residual','Residual (mJ)')
    ax.legend(loc='lower right',fontsize=8)
    key(f,a[0,0]);save(f,'energy.png')

def checkplot(q,b,lin,checks):
    f,a=new(2,2,'Checks on the equations','Top row compares the two models at the reference speed. The bottom row isolates a single mode by holding the hub height fixed.',7.85)
    ax=a[0,0]
    ax.plot(b.t,b.s*1000,color=blue,label='Nonlinear',lw=2.5)
    ax.plot(lin.t,lin.s*1000,color=gold,label='Linear',ls='--')
    labels(ax,f'Body response  /  {b.speed:g} m/s','Rise (mm)')
    ax.legend();ax.set_xlim(.15,1.15)
    ax=a[0,1]
    diff=(b.s-lin.s)*1e3
    ax.plot(b.t,diff,color=red)
    i=np.argmax(abs(diff))
    ax.scatter(b.t[i],diff[i],color=red)
    ax.text(.97,.90,f'Max. magnitude  {abs(diff[i]):.3f} mm',ha='right',transform=ax.transAxes,fontsize=9)
    labels(ax,'Nonlinear minus linear','Difference (mm)');ax.set_xlim(.15,1.15)
    ax=a[1,0]
    x=checks.x*1e3
    ax.plot(checks.t,x,color=teal)
    ax.scatter(checks.t[checks.idx],x[checks.idx],s=32,color=ink)
    ax.set_xlim(-.018,1.18)
    for i in checks.idx:
        ax.annotate(f'{x[i]:.3f} mm',(checks.t[i],x[i]),xytext=(8,5),textcoords='offset points',fontsize=8.5)
    labels(ax,'Fixed hub  /  positive peaks','Rise (mm)')
    ax=a[1,1]
    ax.plot(checks.t,np.log(np.maximum(1e-16,10*np.exp(-checks.zeta*checks.wn*checks.t))),
            color=teal,ls='--',label='Theoretical envelope')
    ax.scatter(checks.t[checks.idx],np.log(x[checks.idx]),color=ink,label='Sampled peaks',zorder=5)
    ax.set_xlim(-.02,.77);ax.set_ylim(-3,2.9)
    ax.legend(fontsize=8.5);labels(ax,'Fixed hub  /  decay rate','ln(peak / 1 mm)')
    save(f,'validation.png')

def points(b):
    f,a=new(2,2,'Two points on the lower wishbone',
       'P is the chassis pivot. B is the outboard joint. The small inward movement of B follows from the fixed arm length.',7.6)
    for ax,data,lab in zip(a.flat,[(b.s*1000,b.u*1000),(b.v,b.vu),(b.acc,b.au)],
                          ['Vertical rise (mm)','Vertical velocity (m/s)','Vertical acceleration (m/s²)']):
        for val,c,tag in zip(data,[blue,teal],['P • inboard','B • outboard']):
            ax.plot(b.t,val,color=c,label=tag)
        labels(ax,lab.split(' (')[0],lab)
    a[1,1].plot(b.t,(b.p-b.p[0])*1e3,color=red)
    labels(a[1,1],'Outboard joint  /  lateral shift','X change (mm)')
    for ax in a.flat: ax.set_xlim(.12,1.1)
    key(f,a[0,0]);save(f,'points.png')

def arrow(ax,start,end,value='',offset=(0,.28),col=ink,lw=1.65,align='center'):
    ax.add_patch(FancyArrowPatch(start,end,arrowstyle='-|>',mutation_scale=13,
                                 lw=lw,color=col,shrinkA=0,shrinkB=0,zorder=6))
    if value:
        ax.text(end[0]+offset[0],end[1]+offset[1],value,color=col,va='center',ha=align,fontsize=11)

def fbd():
    f,axes=plt.subplots(2,2,figsize=(12,7.6))
    f.subplots_adjust(top=.84,left=.05,right=.97,bottom=.06,wspace=.1,hspace=.18)
    f.text(.053,.97,'Free-body diagrams',fontsize=18,weight='bold',va='top')
    f.text(.054,.905,'Force arrows show positive directions. Pin reactions represent in-plane resultants. Each weight acts at its own mass centre.',color=sub,fontsize=10.4)
    for ax,tag in zip(axes.flat,['Chassis and upper mount','Upright and wheel','Lower wishbone  /  i = 1','Upper wishbone  /  i = 2']):
        ax.set_xlim(0,12);ax.set_ylim(0,6.35);ax.set_aspect('equal');ax.axis('off')
        ax.text(.05,6.07,tag,weight='bold',fontsize=12)
        ax.plot([0,11.82],[5.73,5.73],color=grid,lw=1)
    def bar(ax,x,y,w,h):
        ax.add_patch(Rectangle((x,y),w,h,facecolor='#EAF0F5',edgecolor=ink,lw=1.4))
    def dot(ax,x,y):
        ax.add_patch(Circle((x,y),.082,fc=ink,zorder=7))
    a=axes[0,0]
    bar(a,3.35,1.38,4.65,3)
    for y,i in [(2.35,1),(3.6,2)]:
        arrow(a,(8,y),(6.42,y-.56),rf'$-\mathbf{{P}}_{i}$',(-.09,.03),teal,align='right');dot(a,8,y)
    arrow(a,(8,4.38),(7.46,5.43),r'$F\,\mathbf{n}$',(-.15,-.02),red,align='right');dot(a,8,4.38)
    dot(a,4.5,2.86);arrow(a,(4.5,2.86),(4.5,.64),r'$m_s g$',(0,-.3))
    arrow(a,(3.35,3.55),(1.67,3.55),r'$R_X$',(0,.36),gray)
    a.text(.75,1.57,'Guide couple',fontsize=9,color=sub)
    a.add_patch(FancyArrowPatch((2,1.98),(2.25,2.95),connectionstyle='arc3,rad=-1.3',
                                arrowstyle='-|>',color=gray,mutation_scale=11,lw=1.5))
    a=axes[0,1]
    bar(a,4,1.13,3.66,3.86)
    for y,i in [(1.51,1),(3.99,2)]:
        arrow(a,(4,y),(5.49,y+.57),rf'$\mathbf{{H}}_{i}$',(.14,0),blue,align='left');dot(a,4,y)
    dot(a,6.55,3.26);arrow(a,(6.55,3.26),(6.55,1.65),r'$m_u g$',(.17,0),align='left')
    arrow(a,(5.9,.16),(5.9,1.66),r'$N$',(.3,-.23),gold)
    a.text(8.13,3.43,'Vertical road force',fontsize=9.5,color=sub)
    a.text(8.13,2.85,'No lateral tire force',fontsize=9.5,color=sub)
    for i,ax in enumerate(axes[1,:],1):
        bar(ax,1.48,2.6,8.72,.45)
        for x in [1.48,10.2]:dot(ax,x,2.825)
        arrow(ax,(1.48,2.825),(3.2,3.44),rf'$\mathbf{{P}}_{i}$',(.18,0),teal,align='left')
        arrow(ax,(10.2,2.825),(8.48,2.21),rf'$-\mathbf{{H}}_{i}$',(.06,-.39),blue)
        dot(ax,5.38,2.825)
        arrow(ax,(5.38,2.825),(5.38,.8),rf'$m_{i} g$',(0,-.33))
        if i==1:
            dot(ax,7.43,2.825)
            arrow(ax,(7.43,2.825),(8.12,1.45),r'$-F\,\mathbf{n}$',(0,-.38),red)
            ax.text(7.43,3.33,'C',ha='center',color=red)
        ax.text(1.48,2.15,'Inboard',ha='center',color=sub,fontsize=9)
        ax.text(10.2,3.42,'Outboard',ha='center',color=sub,fontsize=9)
    save(f,'free_body.png')

def frames(q):
    f=plt.figure(figsize=(12,6.5))
    a=f.add_axes([.025,.035,.95,.83])
    a.set_aspect('equal');a.axis('off')
    a.set_xlim(-160,530);a.set_ylim(-168,390)
    f.text(.05,.963,'Point frames and motion',fontsize=18,va='top',weight='bold')
    f.text(.051,.897,'Front projection   /   dashed lines show ride height   /   angle exaggerated to make the two body frames visible',color=sub,fontsize=10)
    a.add_patch(Rectangle((-92,-20),75,351,fc='#E3EAF1',ec=sub,lw=1.6))
    a.text(-54,150,'Chassis',ha='center',rotation=90,fontsize=11,color=ink)
    h=q.cfg['geometry']['uprights']*1e3
    w=q.cfg['geometry']['axle_offset']*1e3
    L=q.L*1000
    theta=np.deg2rad(11)
    x=L*np.cos(theta);y=L*np.sin(theta)
    for z in [0,h]:
        a.plot([-16,L],[z,z],ls='--',color=gray,lw=1)
        a.plot([-16,0,x],[z,z,y+z],color=ink,lw=5,solid_capstyle='round')
    a.plot([x,x],[y,h+y],color=ink,lw=6)
    a.plot([x,x+w],[y+h/2,y+h/2],color=ink,lw=5)
    a.plot([L,L],[0,h],color=gray,lw=1,ls='--')
    a.add_patch(Rectangle((x+w-89,y+h/2-228),178,456,fill=False,ec=gray,lw=1.5))
    a.plot([x+w-90,x+w+90],[y+h/2]*2,ls='-.',lw=1,color=gray)
    a.plot([-16,45],[320,320],color=ink,lw=4)
    a.plot([q.a*1e3,x*q.h],[q.b*1e3,y*q.h],lw=6,color=red,solid_capstyle='round')
    def circle(x,y,ec=ink):
        a.add_patch(Circle((x,y),7,fc='white',ec=ec,lw=1.7,zorder=5))
    for px,py in [(0,h),(x,h+y),(x+w,y+h/2),(q.a*1e3,q.b*1e3),(x*q.h,y*q.h)]:circle(px,py)
    for tag,px,py in [('P',0,0),('B',x,y)]:
        circle(px,py,blue)
        a.text(px-10,py-26,tag,fontsize=13,weight='bold',color=blue)
        for j,n in enumerate(['x','y']):
            angle=theta+j*np.pi/2
            arrow(a,(px,py),(px+52*np.cos(angle),py+52*np.sin(angle)),
                  f'${n}_{tag}$',((-24,8) if j and tag=='B' else (11,17)),blue,2.3)
    arrow(a,(-122,-112),(-56,-112),'X',(13,0))
    arrow(a,(-122,-112),(-122,-46),'Y',(0,13))
    a.text(-128,-143,'Z out of page',fontsize=9,color=sub)
    a.text(103,37,r'$\theta$',color=teal,fontsize=12)
    a.text(158,233,'Upper arm',fontsize=10)
    a.text(95,-30,'Lower arm',fontsize=10)
    a.text(29,342,'U',fontsize=11,color=red,weight='bold')
    a.text(x*q.h-19,y*q.h-26,'C',fontsize=11,color=red,weight='bold')
    a.text(15,259,'Shock',fontsize=10,color=red)
    a.text(x+w-22,y+h/2+27,'Hub',fontsize=10)
    arrow(a,(252,0),(252,y),r'$d$',(-14,-25),teal)
    a.text(374,-124,'Wheel',fontsize=10,color=gray)
    save(f,'frames.png')
