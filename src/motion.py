"""Synchronized slow-motion CAD animation and point histories for the README."""
from functools import lru_cache
import numpy as np
from matplotlib import get_data_path
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
from dynamics import FIG
from render import Scene

fg='#142C42'
sub='#4C6376'
blue='#205BC6'
teal='#007B79'
red='#C94130'
bg='#F6F8FA'

@lru_cache(None)
def font(size,bold=False):
    path=Path(get_data_path())/'fonts/ttf'/('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')
    return ImageFont.truetype(str(path),size)

def text(d,x,y,t,size=17,color=fg,bold=False,anchor='lm'):
    d.text((x,y),t,fill=color,font=font(size,bold),anchor=anchor)

def animate(q,case,preview=False):
    scene=Scene(q,az=21,el=13)
    scene.add_platen()
    width,height=1200,660
    img=Image.new("RGB",(width,height),bg)
    d=ImageDraw.Draw(img)
    text(d,35,39,'One corner over a bump',30,fg,True)
    text(d,35,77,f"{case.speed:g} m/s   /   {case.speed*3.6:.1f} km/h    •    {q.spec['bump_height']*1000:g} mm rise over {q.spec['bump_length']:g} m",18,sub)
    text(d,1163,39,'6× SLOW MOTION',16,sub,True,'rm')
    d.line((35,104,1165,104),'#CCDAE4',2)
    t0=q.spec['onset']-.10
    duration=1.
    left,right=694,1158
    def tx(t):
        return left+(t-t0)/duration*(right-left)
    def graph(top,label,limits,series):
        low,high=limits
        y=lambda a:top+149*(high-a)/(high-low)
        text(d,left-22,top-27,label,18,fg,True)
        for val in [low,0,high]:
            d.line((left,y(val),right,y(val)),'#CCD8DF',1)
            text(d,left-9,y(val),f'{val:g}',14,sub,False,'rm')
        for dt in np.arange(0,1.001,.2):
            pos=tx(t0+dt)
            d.line((pos,top,pos,top+149),'#D8E2E9')
            text(d,pos,top+164,f'{t0+dt:.1f}',13,sub,False,'mm')
        ids=np.where((case.t>=t0)&(case.t<=t0+duration))[0][::2]
        for values,col in series:
            d.line(list(zip(tx(case.t[ids]),y(values[ids]))),col,3)
        return y
    y1=graph(181,'Vertical rise  (mm)',(-10,20),
             [(case.r*1000,teal),(case.u*1000,'#65768A'),(case.s*1000,blue)])
    y2=graph(421,'Chassis acceleration  (m/s²)',(-10,10),[(case.acc,red)])
    for x,col,tag in [(915,blue,'Body'),(1000,'#65768A','Hub'),(1075,teal,'Road')]:
        d.ellipse((x,148,x+10,158),col)
        text(d,x+15,153,tag,15,col,True)
    text(d,(left+right)/2,622,'Time (s)',16,sub,False,'mm')
    for x,tag in [(37,'TIME'),(195,'ARM ANGLE'),(394,'TIRE LOAD')]:
        text(d,x,589,tag,14,sub,True)
    frames=[]
    for sec in ([.32] if preview else np.arange(150)/150+t0):
        i=int(np.argmin(abs(case.t-sec)))
        frame=img.copy()
        pic=scene.image(621,464,.707,case.s[i],case.d[i],quality=False,road=case.r[i])
        frame.paste(pic,(12,107))
        draw=ImageDraw.Draw(frame)
        for x,v in [(37,f'{case.t[i]:.3f} s'),(195,f'{np.rad2deg(case.angle[i]):+.2f}°'),(394,f'{case.N[i]:.0f} N')]:
            text(draw,x,622,v,23,fg,True)
        pos=tx(case.t[i])
        for top in [181,421]:
            draw.line((pos,top,pos,top+149),fg,2)
        for y,col in [(y1(case.s[i]*1000),blue),(y2(case.acc[i]),red)]:
            draw.ellipse((pos-6,y-6,pos+6,y+6),col,'white',2)
        if preview:
            return frame
        if not frames:
            palette=frame.quantize(colors=240,method=Image.Quantize.MEDIANCUT)
        frames.append(frame.quantize(palette=palette,dither=Image.Dither.NONE))
    frames[0].save(FIG/'motion.gif',save_all=True,append_images=frames[1:],loop=0,
                   duration=40,optimize=False,disposal=1)

if __name__=='__main__':
    from dynamics import Corner
    q=Corner()
    animate(q,q.run(q.spec['speed']))
