"""Full-frame original motion illustrations for seven-scene educational Reels."""
from __future__ import annotations

import math
import subprocess
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

W,H=720,1280
FPS=20
# Light editorial palette. Dark neutral ink is reserved for readable typography.
BG=(250,248,244); INK=(255,253,249); PAPER=(53,51,48); TEAL=(83,105,108)
GOLD=(124,99,69); MUTED=(101,98,93); PINK=(137,104,109); PURPLE=(131,109,124)
WHITE=(255,255,255); SAND=(229,219,204); BORDER=(215,210,201)
KEYS=("hook","what","where","when","how","why","takeaway")
QUESTIONS=("THE QUESTION","WHAT?","WHERE?","WHEN?","HOW?","WHY?","THE TAKEAWAY")

@lru_cache(maxsize=64)
def font(size,bold=False):
    return ImageFont.truetype("DejaVuSans"+("-Bold" if bold else "")+".ttf",size)

def smooth(x):
    x=max(0.,min(1.,x));return x*x*(3-2*x)

def textwrap(d,s,x,y,w,size,maxheight,fill=PAPER,bold=False):
    while size>=15:
        f=font(size,bold);lines=[];line=""
        for word in s.split():
            q=(line+" "+word).strip()
            if line and d.textlength(q,font=f)>w:lines.append(line);line=word
            else:line=q
        if line:lines.append(line)
        lineh=int(size*1.2)
        if len(lines)*lineh<=maxheight and all(d.textlength(q,font=f)<=w for q in lines):
            for i,q in enumerate(lines):d.text((x,y+i*lineh),q,font=f,fill=fill)
            return
        size-=1
    raise ValueError("Animation text exceeds safe area")

def center(d,s,x,y,size=24,fill=PAPER,bold=True):
    d.text((x,y),s,font=font(size,bold),fill=fill,anchor="mt")

def dot(d,x,y,r,c): d.ellipse((x-r,y-r,x+r,y+r),fill=c)

def line_arrow(d,a,b,col=TEAL,width=5):
    d.line((a,b),fill=col,width=width)
    an=math.atan2(b[1]-a[1],b[0]-a[0]);r=14
    d.polygon([b,(b[0]-r*math.cos(an-.5),b[1]-r*math.sin(an-.5)),(b[0]-r*math.cos(an+.5),b[1]-r*math.sin(an+.5))],fill=col)

def label(d,s,x,y,fill=TEAL):
    f=font(20,True);width=d.textlength(s,font=f)+28
    d.rounded_rectangle((x-width/2,y,x+width/2,y+40),radius=11,fill=INK,outline=fill,width=2)
    center(d,s,x,y+8,20,fill)

@lru_cache(maxsize=1)
def background():
    im=Image.new("RGB",(W,H));d=ImageDraw.Draw(im)
    for y in range(H):
        k=y/H
        d.line((0,y,W,y),fill=(int(250-9*k),int(249-10*k),int(246-13*k)))
    return im

def chrome(im,item,n,t,duration):
    d=ImageDraw.Draw(im)
    d.text((40,55),"ASTRA UNIVERSE",font=font(23,True),fill=PAPER)
    d.text((40,90),item["topic"],font=font(17,True),fill=TEAL)
    if item["category"]=="HYPOTHETICAL":d.text((40,113),"THOUGHT EXPERIMENT",font=font(15,True),fill=GOLD)
    if item["category"]=="MYTHOLOGY":d.text((40,113),"HINDU SACRED NARRATIVE",font=font(15,True),fill=GOLD)
    for i in range(7):
        x=40+i*91;d.rounded_rectangle((x,147,x+80,152),radius=3,fill=BORDER)
        portion=1 if i<n else min(1,t/duration) if i==n else 0
        if portion>0:d.rounded_rectangle((x,147,x+80*portion,152),radius=3,fill=TEAL)
    d.line((40,854,680,854),fill=BORDER,width=2)
    d.text((40,878),QUESTIONS[n],font=font(22,True),fill=TEAL)
    size=40 if n==0 else 35
    textwrap(d,item["story"][KEYS[n]],40,922,625,size,210,bold=True)
    d.text((40,1164),"@astraa.universe",font=font(18,True),fill=MUTED)
    if n==6:d.text((40,1136),"Source: "+item["source"][:42],font=font(17),fill=MUTED)
    d.text((40,810),"SYMBOLIC ILLUSTRATION OF THE STORY" if item["category"]=="MYTHOLOGY" else "CONCEPTUAL ANIMATION • NOT TO SCALE",font=font(14,True),fill=MUTED)

def onion(d,x,y,r,cut=0.):
    # Cutaway onion: shaded concentric rings, root fibers and cut surfaces.
    dot(d,x+7,y+11,r+9,(224,217,208))
    dot(d,x,y,r+4,(177,141,148));dot(d,x,y,r,(242,226,224))
    for i in range(7):
        rr=r*(.91-i*.121)
        d.ellipse((x-rr,y-rr,x+rr,y+rr),outline=(173+i*5,138+i*6,145+i*5),width=max(3,int(r*.038)))
    dot(d,x,y,r*.095,(250,241,223))
    for i in range(5):
        a=(i-2)*.27;d.line((x+math.sin(a)*r*.4,y+r-5,x+math.sin(a)*r*.85,y+r+16),fill=(151,119,100),width=3)
    if cut:d.line((x-r*.90,y-r*.42,x+r*.86,y+r*.49),fill=WHITE,width=max(5,int(9*cut)))

def blade(d,x,y,s=1):
    d.polygon([(x-106*s,y-12*s),(x+54*s,y-12*s),(x+101*s,y+10*s),(x+37*s,y+40*s),(x-106*s,y+32*s)],fill=(221,225,224),outline=PAPER,width=2)
    d.rounded_rectangle((x-172*s,y-19*s,x-92*s,y+35*s),radius=int(11*s),fill=(112,109,104),outline=MUTED,width=2)
    d.line((x-90*s,y+28*s,x+35*s,y+36*s),fill=WHITE,width=3)

def eye(d,x,y,r,tears=0.,pulse=0.):
    # Animated eyelids, iris and tear film.
    h=r*.53*(1-.56*pulse)
    d.ellipse((x-r,y-h,x+r,y+h),fill=WHITE,outline=(124,137,139),width=4)
    dot(d,x,y,min(h*.92,r*.38),(135,158,161));dot(d,x,y,min(h*.51,r*.21),(61,68,69));dot(d,x-r*.105,y-h*.28,5,WHITE)
    d.arc((x-r*.95,y-h*1.15,x+r*.95,y+h*1.15),185,355,fill=(165,125,127) if tears else MUTED,width=4)
    if tears:
        for i in range(3):
            z=(tears*.55+i*.30)%1;xx=x+r*.6+i*10;yy=y+h+12+z*r*.98
            d.polygon([(xx,yy-13),(xx-9,yy+3),(xx+9,yy+3)],fill=TEAL);dot(d,xx,yy+4,9,TEAL);dot(d,xx-2,yy+1,2,WHITE)

def drift(d,a,b,t,count=16,color=GOLD):
    for i in range(count):
        p=(t*.43+i/count)%1
        x=a[0]+(b[0]-a[0])*p;y=a[1]+(b[1]-a[1])*p+math.sin(i*1.7+p*math.tau)*27
        r=3+(i%3)*2;dot(d,x,y,r+3,(226,217,204));dot(d,x,y,r,color)

def molecule(d,x,y,r,t,c=GOLD):
    # Symbolic reactants rather than a claimed molecular structure.
    for i in range(3):
        a=t*.6+i*math.tau/3;xx=x+r*math.cos(a);yy=y+r*math.sin(a)
        d.line((x,y,xx,yy),fill=c,width=6);dot(d,xx,yy,14,c)
    dot(d,x,y,19,(186,175,157))

def cells(d,t,n):
    # Zoom into a stylized grid of onion cells. The slit progressively opens.
    q=smooth(t/2.3)
    for row in range(4):
        for col in range(5):
            x=53+col*126+(row%2)*13;y=277+row*101
            split=(col==2 and n in (3,4));shift=(q*13 if split else 0)
            d.rounded_rectangle((x-shift,y,x+109+shift,y+82),radius=19,fill=(238,224,224),outline=PINK,width=3)
            if split:d.line((x+52,y+2,x+45-q*11,y+42,x+55,y+82),fill=WHITE,width=6)
            for i in range(3):
                xx=x+20+i*30+math.sin(t+i+col)*5;yy=y+28+math.sin(t*1.7+i+row)*14
                dot(d,xx,yy,6,TEAL if i!=1 else GOLD)
    if n in (3,4):drift(d,(340,460),(634,244),t,12)

def onion_scene(d,n,t,duration):
    p=t/duration
    if n==0:
        onion(d,185,445,134,1);eye(d,530,465,110,t+.2,.18*math.sin(t*3)**2)
        drift(d,(295,424),(440,461),t);blade(d,184,285+75*smooth(t/2),.7)
        label(d,"SLICED ONION",185,651,PINK);label(d,"WATERY EYE",530,651)
    elif n==1:
        onion(d,166,454,119,1);molecule(d,480,449,75,t);drift(d,(265,454),(401,449),t,12)
        label(d,"DAMAGED TISSUE",166,645,PINK);label(d,"IRRITANT IN AIR",480,645,GOLD)
    elif n==2:
        onion(d,184,414,125,1);eye(d,530,550,107,.15+t)
        d.arc((245,318,571,580),193,343,fill=TEAL,width=3);drift(d,(285,393),(444,535),t,17)
        label(d,"ONION CELLS",184,600,PINK);label(d,"EYE SURFACE",530,701)
    elif n==3:
        onion(d,212,431,146,smooth(t/2));blade(d,212,242+265*smooth(t/2.3),.85)
        line_arrow(d,(362,430),(428,430),TEAL);d.ellipse((432,322,645,535),fill=(239,226,225),outline=PINK,width=4)
        for i in range(7):
            a=i*math.tau/7;xx=538+61*math.cos(a);yy=427+61*math.sin(a)
            dot(d,xx,yy,23,(201,175,179));dot(d,xx+3,yy-3,7,TEAL)
        d.line((508,334,544,434,512,523),fill=WHITE,width=8);drift(d,(545,430),(659,284),t,10)
        label(d,"SLICE",212,645,PINK);label(d,"CELLS BREAK",538,645,GOLD)
    elif n==4:
        # An animated chemical process takes the entire visual area.
        center(d,"INSIDE THE CUT CELLS",360,220,23,TEAL)
        a=smooth(t/2.0);molecule(d,160+110*a,437,43,t,TEAL);molecule(d,558-110*a,437,43,-t,GOLD)
        dot(d,360,437,58,(221,227,224));d.ellipse((298,375,422,499),outline=TEAL,width=5)
        center(d,"ENZYME",360,424,20,PAPER)
        if t>1.5:
            for i in range(13):
                q=(t*.4+i/13)%1;ang=i*2.4;rr=64+q*170;dot(d,360+rr*math.cos(ang),437+rr*math.sin(ang),5,GOLD)
        line_arrow(d,(360,515),(360,595),GOLD);label(d,"VOLATILE IRRITANT FORMS",360,614,GOLD)
        center(d,"Chemical reaction releases a gas",360,718,22,MUTED,False)
    elif n==5:
        eye(d,360,441,245,t+.6,.22*math.sin(t*2.6)**2)
        drift(d,(35,350),(222,420),t,15,GOLD)
        label(d,"TEAR GLANDS RESPOND",360,710,TEAL)
    else:
        ys=330
        onion(d,141,ys,91,1);molecule(d,360,ys,42,t);eye(d,579,ys,81,t+.5)
        drift(d,(226,ys),(302,ys),t,8);drift(d,(423,ys),(502,ys),t,8)
        for x,s,c in ((141,"CUT CELLS",PINK),(360,"IRRITANT",GOLD),(579,"TEARS",TEAL)):label(d,s,x,468,c)
        line_arrow(d,(141,550),(579,550),TEAL,3)
        center(d,"A protective response",360,620,32,PAPER)
        center(d,"not an emotion",360,665,29,TEAL)

def ocean_scene(d,n,t,duration):
    # Stylized jellyfish and glowing particles. Light is a conceptual effect.
    y=420+27*math.sin(t*1.7);x=360
    for i in range(8):
        xx=x+(i-3.5)*30;pts=[(xx+20*math.sin(t*2+j*.16+i),y+64+j*7) for j in range(31)]
        d.line(pts,fill=(120,145,150),width=5)
    d.pieslice((x-155,y-115,x+155,y+115),180,360,fill=(202,219,220),outline=TEAL,width=5)
    d.arc((x-155,y-115,x+155,y+115),180,360,fill=WHITE,width=4)
    for i in range(18):
        a=i*2.4+t*.28;r=95+54*math.sin(i*2);dot(d,x+r*math.cos(a),y+70+r*.62*math.sin(a),3+int(3*math.sin(t+i)**2),TEAL)
    if n in (1,4,6):
        for i in range(3):
            r=35+int((t*30+i*50)%125);d.ellipse((x-r,y-r,x+r,y+r),outline=(172,186,187),width=3)
        center(d,"CHEMICAL REACTION → LIGHT",360,735,23,TEAL)
    else:center(d,"BIOLUMINESCENCE",360,735,24,TEAL)

def moon_scene(d,n,t,duration):
    x,y=340,465;a=t*.55;rr=166
    d.ellipse((x-rr-63,y-rr*.7,x+rr+63,y+rr*.7),outline=(174,174,169),width=3)
    d.ellipse((x-115,y-87,x+115,y+87),fill=(220,226,225),outline=TEAL,width=4)
    dot(d,x,y,83,(153,177,183));d.ellipse((x-55,y-55,x+5,y-5),fill=(193,199,170));d.polygon([(x+8,y+12),(x+45,y+5),(x+57,y+40),(x+16,y+58)],fill=(193,199,170))
    d.line((x-50,y+119,x+50,y-119),fill=GOLD,width=5)
    mx=x+229*math.cos(a);my=y+116*math.sin(a)
    if n in (0,6):
        d.ellipse((mx-25,my-25,mx+25,my+25),outline=MUTED,width=3)
    else:dot(d,mx,my,27,(214,213,207));dot(d,mx+7,my-5,7,(171,167,159))
    if n==4:line_arrow(d,(mx,my),(x,y),GOLD,3)
    label(d,"EARTH",340,645,TEAL);center(d,"Moon gravity • tides • axial tilt",360,739,21,MUTED)

def nectar_vessel(d,x,y,scale=1,poison=False):
    # Symbolic vessel, not a claimed historical artefact.
    c=(190,178,167) if poison else (223,200,158)
    w=65*scale
    d.ellipse((x-w,y-32*scale,x+w,y+70*scale),fill=c,outline=GOLD,width=3)
    d.rounded_rectangle((x-w*.55,y-50*scale,x+w*.55,y-20*scale),radius=7,fill=c,outline=GOLD,width=3)
    d.ellipse((x-w*.62,y-57*scale,x+w*.62,y-37*scale),fill=INK,outline=GOLD,width=3)
    d.arc((x-w*.7,y-12*scale,x+w*.7,y+46*scale),10,170,fill=GOLD,width=3)

def samudra_scene(d,n,t,duration):
    """Respectful diagram of the narrated Puranic tale; not historical footage."""
    water=(167,183,185); rock=(215,204,187); edge=(136,124,105); cord=(143,117,82)
    phase=math.sin(t*2.1); appear=smooth(t/2.2)
    if n==5 or n==6:
        # The emergence of two very different outcomes is represented with pots.
        center(d,"TREASURES AND DANGERS OF THE CHURNING",360,220,21,GOLD)
        for i,(x,title,c) in enumerate(((190,"HALAHALA",MUTED),(530,"AMRITA",GOLD))):
            y=465+35*(1-smooth((t-i*.7)/1.5))
            nectar_vessel(d,x,y,1.25,i==0)
            for j in range(5):
                a=j*math.tau/5+t*.7
                dot(d,x+math.cos(a)*106,y+math.sin(a)*87,3,c)
            label(d,title,x,615,c)
            center(d,"Poison" if i==0 else "Nectar of immortality",x,666,20,c,False)
        if n==5:
            center(d,"Shiva protects",190,719,22,PAPER)
            center(d,"Dhanvantari emerges",530,719,22,PAPER)
        else: center(d,"Two outcomes in the traditional story",360,734,23,MUTED)
        return
    # Continuous water motion, a rotating mountain and a serpent rope.
    center(d,"THE OCEAN OF MILK",360,207,24,GOLD)
    for j in range(6):
        y=554+j*27
        pts=[(x,y+8*math.sin(x/32+t*1.75+j*.87)) for x in range(52,670,4)]
        d.line(pts,fill=water,width=3)
    sink=45*math.sin(math.pi*min(1,t/duration)) if n==3 else 0
    shift=12*phase if n==4 else 0
    base=563+sink;cx=360+shift
    d.polygon([(cx-134,base),(cx-88,base-125),(cx-48,base-148),(cx+3,base-268),(cx+58,base-188),(cx+102,base-115),(cx+134,base)],fill=rock,outline=edge,width=3)
    for xx,yy in [(-78,-103),(-24,-150),(35,-122),(80,-56)]:
        d.line((cx+xx,base+yy,cx+xx+27*phase,base+yy+38),fill=edge,width=3)
    if n in (0,2,3,4):
        # Kurma's shell becomes visible underneath the descending mountain.
        r=1 if n!=3 else smooth((t-.45)/1.6)
        ty=base+37+24*(1-r)
        d.ellipse((cx-114,ty-39,cx+104,ty+39),fill=(188,191,169),outline=TEAL,width=4)
        d.arc((cx-85,ty-33,cx+85,ty+35),180,360,fill=TEAL,width=3)
        for off in (-48,0,48):d.line((cx+off,ty-33,cx+off*.7,ty+15),fill=TEAL,width=2)
        d.ellipse((cx+86,ty-9,cx+143,ty+25),fill=(188,191,169),outline=TEAL,width=3)
        dot(d,cx+130,ty+2,3,PAPER)
        label(d,"KURMA",360,715,TEAL)
    # Rope oscillates around the mountain as the teams pull.
    if n in (0,2,4):
        y=base-108
        pts=[(x,y+15*math.sin((x-cx)/34+t*2.1)) for x in range(65,656,3)]
        d.line(pts,fill=cord,width=14);d.line(pts,fill=(213,189,144),width=6)
        for j in range(3):
            d.arc((cx-94,y-33+j*24,cx+94,y+31+j*24),0,180,fill=cord,width=9)
        dot(d,649,y+15*math.sin((649-cx)/34+t*2.1),12,cord)
        dot(d,653,y+15*math.sin((649-cx)/34+t*2.1)-3,2,PAPER)
        label(d,"VASUKI",360,258,GOLD)
    if n in (0,1,4):
        for side,name in ((-1,"DEVAS"),(1,"ASURAS")):
            x=360+side*232+phase*16
            actor_icon(d,"human",x,405,57,TEAL if side==-1 else GOLD,t)
            label(d,name,360+side*222,510,TEAL if side==-1 else GOLD)
        if n==4:
            direction=1 if phase>0 else -1
            line_arrow(d,(360-direction*125,680),(360+direction*125,680),GOLD,6)
            center(d,"ALTERNATING PULLS",360,765,20,GOLD)
        elif n==1:
            nectar_vessel(d,360,673,.6);label(d,"QUEST FOR AMRITA",360,753,GOLD)
    if n==2:label(d,"MOUNT MANDARA",360,312,GOLD)
    if n==3:label(d,"VISHNU AS KURMA SUPPORTS IT",360,279,TEAL)

def actor_icon(d,kind,x,y,r,c,t):
    """Symbolic, animated visual vocabulary; never pretend to be measured footage."""
    if kind=="eye":eye(d,x,y,r,t*.3);return
    if kind in ("atom","cell","spark","light"):
        molecule(d,x,y,r*.56,t,c);return
    if kind in ("planet","sun","star"):
        dot(d,x,y,r,c)
        if kind=="planet":
            d.arc((x-r,y-r*.5,x+r,y+r*.5),0,360,fill=WHITE,width=5)
            d.arc((x-r*.5,y-r,x+r*.5,y+r),0,360,fill=WHITE,width=4)
        else:
            for i in range(8):
                a=i*math.tau/8;d.line((x+(r+7)*math.cos(a),y+(r+7)*math.sin(a),x+(r+22)*math.cos(a),y+(r+22)*math.sin(a)),fill=c,width=5)
        return
    if kind in ("water","wave"):
        for i in range(3):
            pts=[(x-r+j*2,y-r*.4+i*r*.45+12*math.sin(j*.13+t*3+i)) for j in range(int(r))];d.line(pts,fill=c,width=7)
        return
    if kind in ("human","animal"):
        dot(d,x,y-r*.56,r*.3,c);d.rounded_rectangle((x-r*.43,y-r*.16,x+r*.43,y+r*.35),radius=int(r*.2),fill=c)
        d.line((x-r*.2,y+r*.23,x-r*.42,y+r*.85),fill=c,width=9);d.line((x+r*.2,y+r*.23,x+r*.42,y+r*.85),fill=c,width=9);return
    if kind in ("plant","mountain"):
        if kind=="plant":
            d.line((x,y+r,x,y-r),fill=c,width=8)
            for side in (-1,1):d.ellipse((x+min(0,side*r),y-r*.5,x+max(0,side*r),y+r*.2),fill=c)
        else:d.polygon([(x-r,y+r*.7),(x,y-r),(x+r,y+r*.7)],fill=c,outline=PAPER)
        return
    if kind in ("clock","gear","magnifier","lock"):
        d.ellipse((x-r*.72,y-r*.72,x+r*.72,y+r*.72),outline=c,width=7)
        if kind=="clock":
            a=t*.4;d.line((x,y,x,y-r*.50),fill=PAPER,width=6);d.line((x,y,x+r*.54*math.cos(a),y+r*.54*math.sin(a)),fill=c,width=6)
        elif kind=="magnifier":d.line((x+r*.5,y+r*.5,x+r,y+r),fill=c,width=13)
        elif kind=="lock":d.rounded_rectangle((x-r*.72,y-r*.15,x+r*.72,y+r*.82),radius=10,fill=c);dot(d,x,y+r*.3,8,BG)
        else:
            for i in range(8):
                a=i*math.tau/8+t*.2;d.line((x+r*.65*math.cos(a),y+r*.65*math.sin(a),x+r*math.cos(a),y+r*math.sin(a)),fill=c,width=9)
        return
    if kind in ("book","document","map","stone"):
        d.rounded_rectangle((x-r*.68,y-r*.85,x+r*.68,y+r*.85),radius=13,fill=SAND,outline=c,width=4)
        for i in range(5):d.line((x-r*.43,y-r*.57+i*r*.25,x+r*.43,y-r*.57+i*r*.25),fill=c,width=4)
        if kind=="book":d.line((x,y-r*.80,x,y+r*.80),fill=PAPER,width=3)
        return
    d.rounded_rectangle((x-r*.72,y-r*.65,x+r*.72,y+r*.65),radius=18,fill=SAND,outline=c,width=5)
    d.line((x-r*.39,y,x+r*.39,y),fill=c,width=6)

def scripted_scene(d,s,t,duration):
    actors=s["actors"];count=len(actors);kind=s["kind"]
    centers=[180,540] if count==2 else [130,360,590]
    colors=(TEAL,GOLD,PINK);r=79 if count==2 else 66
    for i,(x,a) in enumerate(zip(centers,actors)):
        appear=smooth((t-i*.42)/.6);yy=455+35*(1-appear)
        d.ellipse((x-r-15,yy-r-15,x+r+15,yy+r+15),fill=(244,239,230),outline=BORDER,width=3)
        actor_icon(d,a["icon"],x,yy,r*.92,colors[i],t)
        textwrap(d,a["label"],int(x-103),593,206,24,85,fill=PAPER,bold=True)
        if i<count-1:
            b=centers[i+1];line_arrow(d,(x+r+20,455),(b-r-20,455),colors[i],4)
            if kind in ("transfer","reaction","sequence","reveal","timeline"):
                drift(d,(x+r+15,455),(b-r-15,455),t,7,GOLD)
    if kind=="reaction":
        pulse=20+(t*45)%80
        d.ellipse((360-pulse,344-pulse,360+pulse,344+pulse),outline=TEAL,width=3)
    elif kind=="orbit":
        d.arc((90,275,630,495),180,360,fill=MUTED,width=3);q=t*.6;dot(d,360+270*math.cos(q),385+110*math.sin(q),10,GOLD)
    elif kind=="compare":d.line((360,330,360,550),fill=MUTED,width=3)
    elif kind=="timeline":
        d.line((115,710,605,710),fill=TEAL,width=4);dot(d,115+490*min(1,t/duration),710,9,GOLD)

def generic_scene(im,d,item,n,t,duration,photos):
    # Source photographs remain context, but are animated as moving panels.
    # Every chapter visually advances an evidence/causal sequence; no invented footage.
    step=min(2,max(0,(n-1)//2));photo=photos[step%len(photos)]
    z=1+.07*smooth(t/duration);sz=(int(584*z),int(349*z));p=ImageOps.fit(photo,sz,method=Image.Resampling.BILINEAR)
    px=(sz[0]-584)//2;py=(sz[1]-349)//2;p=p.crop((px,py,px+584,py+349))
    mask=Image.new("L",(584,349));ImageDraw.Draw(mask).rounded_rectangle((0,0,583,348),radius=22,fill=255)
    offset=int(14*(1-smooth(t/.6)));im.paste(p,(68,216+offset),mask)
    d.rounded_rectangle((68,216+offset,652,565+offset),radius=22,outline=TEAL,width=3)
    # Causal flow steps move into view and progress across the diagram.
    centers=(130,360,590)
    for i,x in enumerate(centers):
        active=i<=step or n>=4;dot(d,x,637,22,TEAL if active else (174,168,159));center(d,str(i+1),x,624,21,BG)
        if i<2:
            line_arrow(d,(x+27,637),(centers[i+1]-28,637),TEAL if active else MUTED,4)
            xx=x+30+((t*.5+i*.3)%1)*(centers[i+1]-x-60);dot(d,xx,637,5,GOLD)
        textwrap(d,item["flow"][i],x-102,677,204,22,75,fill=PAPER if active else MUTED,bold=True)

def frame(item,n,t,duration,photos):
    im=background().copy();d=ImageDraw.Draw(im)
    mode=item.get("diagram","flow")
    if mode=="onion":onion_scene(d,n,t,duration)
    elif mode=="light":ocean_scene(d,n,t,duration)
    elif mode=="moon":moon_scene(d,n,t,duration)
    elif mode=="samudra":samudra_scene(d,n,t,duration)
    elif item.get("motion"):scripted_scene(d,item["motion"][n],t,duration)
    else:generic_scene(im,d,item,n,t,duration,photos)
    chrome(im,item,n,t,duration)
    return im

def render_animation(item,path,durations,photos):
    # 20 unique frames/sec, rendered from scratch; output 30fps H.264 vertical.
    command=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-an","-vf","scale=1080:1920:flags=lanczos,fps=30,format=yuv420p","-c:v","libx264","-preset","veryfast","-crf","21","-threads","2",str(path)]
    proc=subprocess.Popen(command,stdin=subprocess.PIPE)
    try:
        for n,duration in enumerate(durations):
            for i in range(duration*FPS):proc.stdin.write(frame(item,n,i/FPS,duration,photos).tobytes())
    finally:proc.stdin.close()
    if proc.wait()!=0:raise RuntimeError("Full-frame animation render failed")
    return Path(path)
