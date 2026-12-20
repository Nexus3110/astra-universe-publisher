"""Full-frame original motion illustrations for seven-scene educational Reels."""
from __future__ import annotations

import math
import subprocess
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

W,H=720,1280
FPS=24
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

# Illustration primitives intentionally do not draw captions or explanatory text.
# Keep the helper signatures so the older subject-specific drawings stay usable.
def textwrap(*args,**kwargs):
    return None

def center(*args,**kwargs):
    return None

def dot(d,x,y,r,c,outline=None,width=1): d.ellipse((x-r,y-r,x+r,y+r),fill=c,outline=outline,width=width)

def line_arrow(d,a,b,col=TEAL,width=5):
    d.line((a,b),fill=col,width=width)
    an=math.atan2(b[1]-a[1],b[0]-a[0]);r=14
    d.polygon([b,(b[0]-r*math.cos(an-.5),b[1]-r*math.sin(an-.5)),(b[0]-r*math.cos(an+.5),b[1]-r*math.sin(an+.5))],fill=col)

def label(*args,**kwargs):
    return None

@lru_cache(maxsize=1)
def background():
    im=Image.new("RGB",(W,H));d=ImageDraw.Draw(im)
    for y in range(H):
        k=y/H
        d.line((0,y,W,y),fill=(int(250-9*k),int(249-10*k),int(246-13*k)))
    return im

def chrome(im,item,n,t,duration):
    d=ImageDraw.Draw(im)
    # Brand and source only. No subtitles, English explanations or Hindi text.
    # Context markers distinguish myth and hypothetical scenarios from fact.
    d.text((40,55),"ASTRA UNIVERSE",font=font(23,True),fill=PAPER)
    if item["category"]=="HYPOTHETICAL":
        d.text((40,91),"THOUGHT EXPERIMENT",font=font(15,True),fill=GOLD)
    if item["category"]=="MYTHOLOGY":
        d.text((40,91),"SACRED NARRATIVE",font=font(15,True),fill=GOLD)
    for i in range(7):
        x=40+i*91;d.rounded_rectangle((x,136,x+80,142),radius=3,fill=BORDER)
        portion=1 if i<n else min(1,t/duration) if i==n else 0
        if portion>0:d.rounded_rectangle((x,136,x+80*portion,142),radius=3,fill=TEAL)
    d.text((40,1145),"@astraa.universe",font=font(17,True),fill=MUTED)
    d.text((680,1145),item["source"][:42],font=font(16),fill=MUTED,anchor="ra")
    # Small conceptual-art disclosure stays out of the main illustration.
    d.text((40,1171),"ILLUSTRATION",font=font(12,True),fill=MUTED)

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
    # Specific, recognisable subjects rather than a generic rectangle.
    from motion_visuals import ship,lifeboat,ice_floe,glacier,crate,barrel,flamingo,shrimp
    if kind=="ship":ship(d,x,y+r*.6,r/132,t);return
    if kind=="boat":lifeboat(d,x,y,r/65);return
    if kind=="ice":ice_floe(d,x,y,r,t*.1);return
    if kind=="glacier":glacier(d,x,y+r*.5,r/145);return
    if kind=="crate":crate(d,x,y,r/40);return
    if kind=="barrel":barrel(d,x,y,r/50);return
    if kind=="bird":
        q=.35*math.sin(t*5)
        d.ellipse((x-r*.42,y-r*.32,x+r*.5,y+r*.27),fill=c)
        dot(d,x+r*.45,y-r*.22,r*.19,c)
        d.polygon([(x+r*.56,y-r*.25),(x+r*.86,y-r*.15),(x+r*.56,y-r*.09)],fill=GOLD)
        for side in (-1,1):
            d.polygon([(x,y),(x-r*.5,y+side*r*.2),(x-r*.8,y+side*(r*.8+q*r)),(x-r*.2,y+side*r*.42)],fill=c)
        return
    if kind=="fish":
        d.ellipse((x-r*.62,y-r*.42,x+r*.62,y+r*.42),fill=c)
        d.polygon([(x-r*.45,y),(x-r*.95,y-r*.5),(x-r*.95,y+r*.5)],fill=c);dot(d,x+r*.34,y-r*.12,r*.07,WHITE);return
    if kind=="feather":
        d.line((x-r*.52,y+r*.9,x+r*.5,y-r*.9),fill=c,width=5)
        for j in range(16):
            q=j/16;xx=x-r*.48+r*q;yy=y+r*.8-1.6*r*q
            d.line((xx,yy,xx-r*.34*math.sin(q*math.pi),yy-r*.28),fill=c,width=5)
            d.line((xx,yy,xx+r*.2*math.sin(q*math.pi),yy-r*.35),fill=c,width=5)
        return
    if kind in ("rain","cloud"):
        for dx,dy,rr in [(-.48,.1,.4),(0,-.2,.55),(.48,.1,.4)]:dot(d,x+dx*r,y+dy*r,rr*r,c)
        if kind=="rain":
            for i in range(8):
                xx=x-r*.75+i*r*.2;yy=y+r*.3+(t*.8+i*.17)%1*r*.75
                d.line((xx,yy,xx-r*.11,yy+r*.19),fill=TEAL,width=4)
        return
    if kind in ("tree","seed"):
        if kind=="tree":
            d.rounded_rectangle((x-r*.11,y-r*.1,x+r*.11,y+r*.9),radius=4,fill=GOLD)
            for j in range(5):
                a=j*math.tau/5;dot(d,x+r*.36*math.cos(a),y-r*.28+r*.36*math.sin(a),r*.45,c)
        else:
            d.ellipse((x-r*.4,y-r*.5,x+r*.4,y+r*.6),fill=GOLD,outline=MUTED,width=3)
            q=smooth(t/2);d.line((x,y-r*.1,x,y-r*.85*q),fill=TEAL,width=6)
            d.ellipse((x,y-r*.85*q-r*.23,x+r*.45,y-r*.85*q),fill=TEAL)
        return
    if kind=="moon":
        dot(d,x,y,r*.82,(211,210,201),MUTED,2)
        for xx,yy,rr in [(-.28,-.12,.16),(.22,.4,.2),(.32,-.35,.1)]:dot(d,x+xx*r,y+yy*r,rr*r,BORDER)
        return
    if kind=="building":
        d.rectangle((x-r*.60,y-r*.85,x+r*.60,y+r*.85),fill=SAND,outline=c,width=4)
        for i in range(3):
            for j in range(4):
                xx=x-r*.42+i*r*.34;yy=y-r*.65+j*r*.36
                d.rectangle((xx,yy,xx+r*.16,yy+r*.17),fill=c)
        return
    if kind=="fire":
        for i in range(3):
            a=(t*3+i)%1
            d.polygon([(x-r*.78+i*.4*r,y+r*.65),(x-r*.5+i*.4*r,y-r*.3-a*r*.6),(x-r*.1+i*.35*r,y+r*.65)],fill=GOLD if i!=1 else PINK)
        return
    if kind=="insect":
        for side in (-1,1):
            for j in range(3):
                yy=y-r*.3+j*r*.3;d.line((x,yy,x+side*r*.72,yy-r*.25+math.sin(t*6+j)*r*.12),fill=c,width=5)
        for j in range(3):dot(d,x,y-r*.45+j*r*.45,r*(.32 if j==1 else .24),c)
        return
    if kind=="shell":
        for i in range(8):
            a=t*.06+i*math.tau/8
            d.arc((x-r*.8,y-r*.8,x+r*.8,y+r*.8),math.degrees(a),math.degrees(a)+35,fill=c,width=12)
        dot(d,x,y,r*.23,GOLD);return
    if kind=="telescope":
        d.line((x-r*.5,y+r*.68,x+r*.18,y-r*.13,x+r*.5,y+r*.68),fill=c,width=7)
        d.line((x-r*.65,y+r*.12,x+r*.65,y-r*.65),fill=c,width=max(8,int(r*.35)))
        return
    if kind=="compass":
        dot(d,x,y,r*.86,INK,c,5);a=t*.36
        for sign in (-1,1):
            d.polygon([(x+sign*r*.72*math.cos(a),y+sign*r*.72*math.sin(a)),(x+r*.17*math.cos(a+math.pi/2),y+r*.17*math.sin(a+math.pi/2)),(x-r*.17*math.cos(a+math.pi/2),y-r*.17*math.sin(a+math.pi/2))],fill=GOLD if sign==1 else c)
        return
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
    """Kinetic, large-scale visual choreography driven by each scene's actors."""
    actors=s["actors"];count=len(actors);kind=s["kind"]
    p=smooth(t/duration);colors=(TEAL,GOLD,PINK)
    d.rounded_rectangle((28,174,692,1107),radius=32,fill=(249,246,239),outline=BORDER,width=2)
    if kind=="orbit":
        center_x,center_y=360,645
        actor_icon(d,actors[0]["icon"],center_x,center_y,121,colors[0],t)
        for i,a in enumerate(actors[1:]):
            rr=235-i*42;phase=t*.55+i*math.pi
            d.ellipse((center_x-rr,center_y-rr*.86,center_x+rr,center_y+rr*.86),outline=BORDER,width=3)
            actor_icon(d,a["icon"],center_x+rr*math.cos(phase),center_y+rr*.86*math.sin(phase),58,colors[i+1],t)
        return
    if kind=="compare":
        ys=[435,849] if count==2 else [345,640,935]
        for i,(y,a) in enumerate(zip(ys,actors)):
            d.rounded_rectangle((62,y-132,658,y+132),radius=30,fill=INK,outline=BORDER,width=2)
            actor_icon(d,a["icon"],360+18*math.sin(t*.8+i),y,105,colors[i],t)
            if i<count-1:d.line((90,y+204,630,y+204),fill=BORDER,width=2)
        return
    if kind=="reaction":
        # Reactants visually converge; the last actor emerges as the product.
        from math import sin
        result=actors[-1]
        starts=((190,410),(530,410))
        for i,a in enumerate(actors[:-1]):
            x,y=starts[i];q=smooth(t/(duration*.55))
            x=x+(360-x)*q;y=y+150*q
            actor_icon(d,a["icon"],x,y,92*(1-.3*q),colors[i],t)
        for j in range(12):
            phase=(t*.6+j/12)%1
            dot(d,360+(65+phase*155)*math.cos(j*2.4),560+(45+phase*95)*math.sin(j*2.4),4,GOLD)
        q=smooth((t-duration*.25)/(duration*.55))
        if q>0:actor_icon(d,result["icon"],360,865-50*(1-q),96*q+8,colors[count-1],t)
        return
    ys=[410,858] if count==2 else [330,640,950]
    for i,(y,a) in enumerate(zip(ys,actors)):
        q=smooth((t-i*duration*.15)/max(.3,duration*.24))
        if q<.01:continue
        x=360+16*math.sin(t*.95+i)
        r=(112 if count==2 else 91)*(.68+.32*q)
        d.ellipse((x-r-20,y-r-20,x+r+20,y+r+20),fill=(238,232,220),outline=BORDER,width=2)
        actor_icon(d,a["icon"],x,y,r,colors[i],t)
        if i<count-1:
            a0=(360,y+r+31);b0=(360,ys[i+1]-(112 if count==2 else 91)-30)
            if b0[1]>a0[1]:
                line_arrow(d,a0,b0,colors[i],5)
                drift(d,a0,b0,t,10,GOLD)
        if kind=="reveal":
            ring=r+20+(t*40)%39
            d.ellipse((x-ring,y-ring,x+ring,y+ring),outline=BORDER,width=2)
    if kind=="timeline":
        d.line((97,314,97,990),fill=BORDER,width=4)
        dot(d,97,314+676*p,10,GOLD)
        for y in ys:dot(d,97,y,6,TEAL)

def generic_scene(im,d,item,n,t,duration,photos):
    # Older fallback briefs without storyboard data: visual evidence receives
    # a full-frame pan with an animated focus; never show written explanations.
    if not photos:raise ValueError("A visual-only Reel needs motion or photo references")
    photo=photos[min(len(photos)-1,n*len(photos)//7)]
    z=1.0+.12*smooth(t/duration);sz=(int(644*z),int(884*z))
    pic=ImageOps.fit(photo,sz,method=Image.Resampling.BILINEAR)
    px=int((sz[0]-644)*(.2+.6*smooth(t/duration)));py=(sz[1]-884)//2
    pic=pic.crop((px,py,px+644,py+884))
    mask=Image.new("L",(644,884));ImageDraw.Draw(mask).rounded_rectangle((0,0,643,883),radius=26,fill=255)
    im.paste(pic,(38,188),mask)
    d.rounded_rectangle((38,188,682,1072),radius=26,outline=BORDER,width=3)

def frame(item,n,t,duration,photos):
    from motion_visuals import draw_topic
    im=background().copy();d=ImageDraw.Draw(im)
    mode=item.get("diagram","flow")
    if draw_topic(im,item,n,t,duration):
        pass
    elif mode in {"onion","light","moon","samudra"}:
        # Scale the legacy custom illustrations into the newly freed space,
        # retaining the light colour scheme and all original subject motion.
        if mode=="onion":onion_scene(d,n,t,duration)
        elif mode=="light":ocean_scene(d,n,t,duration)
        elif mode=="moon":moon_scene(d,n,t,duration)
        else:samudra_scene(d,n,t,duration)
        crop=im.crop((16,180,704,800))
        # Preserve the aspect ratio instead of stretching the actual diagram.
        enlarged=ImageOps.contain(crop,(704,930),Image.Resampling.BICUBIC)
        im=background().copy()
        im.paste(enlarged,((W-enlarged.width)//2,174+(930-enlarged.height)//2))
    elif item.get("motion"):
        scripted_scene(d,item["motion"][n],t,duration)
    else:generic_scene(im,d,item,n,t,duration,photos)
    chrome(im,item,n,t,duration)
    return im

def render_animation(item,path,durations,photos):
    # 24 unique frames/sec, rendered from scratch; output 30fps H.264 vertical.
    command=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-an","-vf","scale=1080:1920:flags=lanczos,fps=30,format=yuv420p","-c:v","libx264","-preset","veryfast","-crf","21","-threads","2",str(path)]
    proc=subprocess.Popen(command,stdin=subprocess.PIPE)
    try:
        for n,duration in enumerate(durations):
            for i in range(duration*FPS):proc.stdin.write(frame(item,n,i/FPS,duration,photos).tobytes())
    finally:proc.stdin.close()
    if proc.wait()!=0:raise RuntimeError("Full-frame animation render failed")
    return Path(path)

