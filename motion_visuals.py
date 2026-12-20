"""Original, text-free, story-specific motion artwork for Astra Universe.

All artwork is illustrative, not a reenactment or filmed evidence. Each scene
uses a different visual composition and a continuous physical motion.
"""
from __future__ import annotations
import math
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFilter

W,H=720,1280
INK=(55,58,56); CREAM=(250,247,241); WHITE=(255,254,251)
SAND=(221,208,187); TAN=(164,133,101); SEA=(119,155,160)
DEEP=(77,111,122); MIST=(198,216,216); ROSE=(208,131,145)
PINK=(235,180,190); GREY=(157,164,165); GOLD=(195,149,84)
SAGE=(123,145,128); DARK=(27,47,65)
def ease(x):
    x=max(0,min(1,x));return x*x*(3-2*x)
def blend(a,b,t):return tuple(round(x+(y-x)*t) for x,y in zip(a,b))
def dot(d,x,y,r,c,outline=None,w=1):
    d.ellipse((x-r,y-r,x+r,y+r),fill=c,outline=outline,width=w)
def arrow(d,a,b,c=GOLD,width=5):
    d.line((a,b),fill=c,width=width)
    ang=math.atan2(b[1]-a[1],b[0]-a[0]);sz=15
    d.polygon([b,(b[0]-sz*math.cos(ang-.5),b[1]-sz*math.sin(ang-.5)),(b[0]-sz*math.cos(ang+.5),b[1]-sz*math.sin(ang+.5))],fill=c)
def trail(d,a,b,t,c=GOLD,count=18,spread=14):
    for i in range(count):
        p=(t*.48+i/count)%1
        x=a[0]+(b[0]-a[0])*p; y=a[1]+(b[1]-a[1])*p+spread*math.sin(i*2.4+p*math.tau)
        dot(d,x,y,2.4+(i%3)*1.6,c)
def panel(im,fill=CREAM):
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((28,174,692,1107),radius=32,fill=fill,outline=(220,215,207),width=2)
    return d
def sun(d,x,y,r,c=GOLD):
    dot(d,x,y,r,c)
    for i in range(12):
        a=i*math.tau/12
        d.line((x+math.cos(a)*(r+9),y+math.sin(a)*(r+9),x+math.cos(a)*(r+26),y+math.sin(a)*(r+26)),fill=c,width=4)
def clouds(d,t,y=275):
    for j in range(3):
        x=130+j*230+18*math.sin(t*.25+j)
        for dx,dy,r in [(-31,10,22),(0,0,31),(31,8,21)]:
            dot(d,x+dx,y+dy,r,WHITE)
def waves(d,t,y=740,bottom=1045,rough=0):
    d.rounded_rectangle((40,y,680,bottom),radius=15,fill=MIST)
    for j in range(9):
        yy=y+j*(bottom-y)/9
        c=blend(SEA,DEEP,j/11)
        pts=[(x,yy+(5+rough)*math.sin(x/36+t*2+j*.94)) for x in range(42,680,5)]
        d.line(pts,fill=c,width=3+j//3)
def ship(d,x,y,s,t,crew=False,small=False):
    # Brigantine silhouette with wind-filled sails; symbolic reconstruction.
    y+=math.sin(t*1.8)*7*s
    def p(a,b):return (x+a*s,y+b*s)
    d.polygon([p(-135,3),p(148,3),p(99,47),p(-94,47)],fill=TAN,outline=INK,width=3)
    d.line((p(-122,12),p(128,12)),fill=SAND,width=max(2,int(4*s)))
    d.line((p(-111,0),p(122,0)),fill=INK,width=max(2,int(3*s)))
    for m,h in [(-48,220),(65,174)]:
        d.line((p(m,1),p(m,-h)),fill=INK,width=max(2,int(5*s)))
        for a,b,c in [(-h+14,-h*.55,84),(-h*.52,-h*.13,92)]:
            bulge=6*math.sin(t*1.7+m)
            d.polygon([p(m-4,a),p(m-c,a+6),p(m-c+bulge,b-4),p(m-4,b+1)],fill=WHITE,outline=TAN,width=2)
            d.line((p(m-c,a+6),p(m+14,a+6)),fill=INK,width=max(1,int(3*s)))
        d.line((p(m,-h),p(132,2)),fill=GREY,width=1)
    d.polygon([p(65,-174),p(142,-124),p(65,-124)],fill=SAND,outline=TAN,width=1)
    if crew:
        for q in (-88,2,88):
            dot(d,*p(q,-15),5*s,INK);d.line((p(q,-9),p(q,1)),fill=INK,width=max(2,int(4*s)))
def lifeboat(d,x,y,s=1):
    d.polygon([(x-65*s,y),(x+65*s,y),(x+39*s,y+22*s),(x-39*s,y+22*s)],fill=TAN,outline=INK,width=2)
    d.line((x-60*s,y,x+60*s,y),fill=INK,width=3)
    for v in (-28,0,28):d.line((x+v*s,y+2*s,x+v*s,y+16*s),fill=SAND,width=4)
def crate(d,x,y,s=1):
    q=30*s;d.rectangle((x-q,y-q,x+q,y+q),fill=SAND,outline=TAN,width=3)
    d.line((x-q,y-q,x+q,y+q),fill=TAN,width=4);d.line((x-q,y+q,x+q,y-q),fill=TAN,width=4)
def barrel(d,x,y,s=1):
    d.rounded_rectangle((x-28*s,y-40*s,x+28*s,y+38*s),radius=int(10*s),fill=TAN,outline=INK,width=2)
    for yy in (-25,22):d.line((x-27*s,y+yy*s,x+27*s,y+yy*s),fill=SAND,width=4)
def question(d,x,y,s=1):
    # Pictorial uncertainty mark, not a textual explanation.
    d.arc((x-47*s,y-62*s,x+47*s,y+32*s),200,505,fill=GREY,width=max(4,int(10*s)))
    d.line((x+9*s,y+21*s,x,y+43*s),fill=GREY,width=max(4,int(10*s)))
    dot(d,x,y+68*s,6*s,GREY)
def mary(im,n,t,dur):
    d=panel(im,(236,239,234));p=ease(t/dur)
    if n in (0,1,3,6):
        clouds(d,t);sun(d,570,330,48,(216,185,137))
        waves(d,t,730,1084,3 if n==0 else 0)
        if n==0:ship(d,355+20*math.sin(t*.5),743,1.75,t)
        if n==1:
            ship(d,225,635,1.18,t,True)
            ship(d,502,875,1.0,t+.6)
            d.line((85,727,635,727),fill=WHITE,width=3)
        if n==3:
            # Before and after: a departure, then discovery by another vessel.
            ship(d,170+190*p,740,1.18,t,True)
            if p>.35:ship(d,570-117*ease((p-.35)/.65),864,.80,t+.9,True)
            for k in range(9):dot(d,85+67*k,1036,4 if k<8 else 6,GOLD if k/8<=p else GREY)
        if n==6:ship(d,160+390*p,760,1.38,t);question(d,360,350,.9)
    elif n==2:
        # Schematic Atlantic crossing, not a navigational map.
        d.rounded_rectangle((45,226,675,1032),radius=28,fill=MIST)
        d.polygon([(45,227),(237,227),(243,278),(216,340),(197,381),(222,448),(151,497),(137,559),(93,585),(45,570)],fill=SAND)
        d.polygon([(675,227),(532,227),(500,281),(526,320),(483,361),(551,404),(601,456),(609,524),(675,553)],fill=SAND)
        a=(160,473);b=(467,519);c=(590,356)
        for q in (a,b,c):dot(d,*q,9,INK);dot(d,*q,4,WHITE)
        pts=[]
        for j in range(101):
            z=j/100;pts.append((a[0]+(c[0]-a[0])*z,a[1]+(c[1]-a[1])*z+125*math.sin(z*math.pi)))
        d.line(pts,fill=GREY,width=3);d.line(pts[:max(2,int(p*100)+1)],fill=GOLD,width=7)
        xx,yy=pts[min(100,int(p*100))];ship(d,xx,yy,.32,t)
        for q in [(426,519),(448,529),(472,516)]:dot(d,*q,6,SAGE)
    elif n==4:
        # Hold and vacant boat davits: show evidence, not invented causation.
        d.rounded_rectangle((61,276,659,710),radius=30,fill=SAND,outline=TAN,width=4)
        for i in range(4):
            d.line((80,335+i*105,640,335+i*105),fill=TAN,width=4)
        for j in range(5):barrel(d,120+j*117,542+(j%2)*75,1.1)
        for j in range(3):crate(d,200+j*160,405,.95)
        d.line((120,790,120,957,601,957,601,790),fill=INK,width=5)
        for x in (170,550):d.line((x,792,x,865),fill=TAN,width=5);d.arc((x-12,850,x+12,880),0,180,fill=TAN,width=4)
        # An outline indicates the missing lifeboat; no claim about its fate.
        d.rounded_rectangle((155,872,565,937),radius=28,outline=GREY,width=3)
        # A travelling evidence highlight reveals the cargo and absence,
        # rather than depicting an unverified abandonment event.
        phase=(t/dur)*2
        if phase<1:
            cx=113+510*phase
            d.rounded_rectangle((cx-43,367,cx+43,649),radius=23,outline=GOLD,width=4)
        else:
            r=16+44*(phase-1)
            d.rounded_rectangle((155-r*.3,872-r*.3,565+r*.3,937+r*.3),radius=28,outline=GOLD,width=4)
    else:
        clouds(d,t);waves(d,t,655,1030,15);ship(d,270,715,1.1,t)
        # Two possible concerns, not a depicted evacuation.
        for j in range(9):
            x=445+j*19;y=430+j*18+14*math.sin(t*4+j)
            d.line((x,y,x-11,y+23),fill=DEEP,width=3)
        question(d,440,890,1.0)
    return True

def flamingo(d,x,y,s,t,colour,feed=False,small=False):
    # Recognisable long-leg wader; downturned bill, bent neck and wing.
    def P(a,b):return x+a*s,y+b*s
    c=colour;dark=blend(c,INK,.24)
    bend=math.sin(t*1.6)*7
    for o in (-37,17):
        points=[P(o,37),P(o+12,154),P(o-5+bend,279)]
        d.line(points,fill=dark,width=max(3,int(9*s)))
        d.line((P(o-5+bend,279),P(o+39+bend,279)),fill=dark,width=max(3,int(7*s)))
    d.ellipse((*P(-103,-58),*P(104,50)),fill=c,outline=dark,width=max(1,int(2*s)))
    d.ellipse((*P(-83,-40),*P(52,29)),fill=blend(c,WHITE,.27))
    if feed:
        points=[P(63,-18),P(105,-7),P(153,58),P(178,133),P(152,196)]
        head=P(152,207)
    else:
        points=[P(58,-20),P(101,-91),P(68,-135),P(58,-194),P(119,-230)]
        head=P(124,-229)
    d.line(points,fill=dark,width=max(4,int(30*s)),joint="curve")
    d.line(points,fill=c,width=max(3,int(24*s)),joint="curve")
    dot(d,*head,24*s,c,outline=dark,w=2)
    xx,yy=head;d.polygon([(xx+12*s,yy-4*s),(xx+51*s,yy+9*s),(xx+38*s,yy+27*s),(xx+12*s,yy+14*s)],fill=blend(c,WHITE,.3),outline=dark)
    d.polygon([(xx+40*s,yy+7*s),(xx+52*s,yy+9*s),(xx+39*s,yy+27*s)],fill=INK)
    dot(d,xx+5*s,yy-5*s,3*s,INK)
def algae(d,x,y,t):
    for j in range(5):
        pts=[(x+j*10+10*math.sin(k*.17+t+j),y-k*3) for k in range(22)]
        d.line(pts,fill=SAGE,width=5)
def shrimp(d,x,y,s=1):
    d.arc((x-33*s,y-24*s,x+32*s,y+35*s),-25,265,fill=ROSE,width=max(3,int(11*s)))
    dot(d,x+21*s,y-15*s,4*s,INK)
    for j in range(4):d.line((x-13*s+j*11*s,y+13*s,x-18*s+j*13*s,y+29*s),fill=ROSE,width=2)
def flamingos(im,n,t,dur):
    d=panel(im,(244,240,231));p=ease(t/dur)
    waves(d,t,886,1082,1)
    if n in (0,3,5,6):
        if n in (0,5): cols=[(163,166,166),ROSE] if n==0 else [PINK,ROSE]
        else:cols=[blend(GREY,ROSE,p)]
        if len(cols)==2:
            flamingo(d,178,631,.90,t,cols[0]);flamingo(d,480,631,.90,t+.8,cols[1])
            arrow(d,(300,640),(417,640),GOLD,4)
        else:
            flamingo(d,310,580,1.32,t,cols[0])
            for j in range(13):
                a=j*2.4+t*.24;r=80+38*math.sin(j)
                dot(d,310+r*math.cos(a),580+r*.7*math.sin(a),3,ROSE)
    elif n in (1,2):
        flamingo(d,230,547,1.18,t,ROSE,True)
        for j in range(9):
            xx=87+j*63; yy=945+24*math.sin(t+j)
            algae(d,xx,yy,t);shrimp(d,xx+25,yy+16,.52)
        trail(d,(525,947),(420,797),t,ROSE,18,10)
    else:
        # Food pigment → processing → growing feather, with animated particles.
        algae(d,132,397,t);shrimp(d,182,443,1.15)
        for j in range(20):dot(d,90+j*8,507+22*math.sin(t+j),5,ROSE)
        arrow(d,(205,510),(296,620),GOLD,5);trail(d,(205,510),(296,620),t,ROSE,10)
        dot(d,360,648,106,(234,218,207),TAN,3)
        for j in range(15):
            a=j*2.4+t*.35;r=62+24*math.sin(j);dot(d,360+r*math.cos(a),648+r*math.sin(a),7,ROSE)
        arrow(d,(448,700),(531,810),GOLD,5);trail(d,(448,700),(531,810),t,ROSE,10)
        x,y=565,870
        d.line((x-38,y+88,x+20,y-100),fill=INK,width=4)
        for j in range(17):
            a=j/17;xx=x-35+55*a;yy=y+70-170*a
            d.line((xx,yy,xx-34*(1-a),yy-31),fill=blend(PINK,ROSE,p),width=6)
            d.line((xx,yy,xx+34*(1-a),yy-18),fill=blend(PINK,ROSE,p),width=6)
    return True

@lru_cache(maxsize=5)
def sky_base():
    im=Image.new("RGB",(644,854));d=ImageDraw.Draw(im)
    for y in range(854):d.line((0,y,644,y),fill=blend((27,43,61),(73,105,111),y/854))
    for j in range(83):
        x=(j*137+37)%644;y=(j*73+15)%610;dot(d,x,y,1+(j%7==0),MIST)
    return im
def aurora_sky(im,t,colors=((125,207,170),(175,231,199))):
    sky=sky_base().copy();d=ImageDraw.Draw(sky)
    for k in range(5):
        c=colors[k%len(colors)]
        for j in range(20):
            yy=228+k*56+j*3.6
            pts=[(x,yy+61*math.sin(x/105+t*.45+k*.7)+20*math.sin(x/37+t*.9+j*.05)) for x in range(0,645,5)]
            d.line(pts,fill=blend((36,67,80),c,(1-j/24)*.76),width=4)
    for j in range(5):
        x=j*150-80;y=760+j%2*38;d.polygon([(x-110,853),(x+80,y-120),(x+240,853)],fill=(62,78,80))
    im.paste(sky,(38,211))
def earth(d,x,y,r,t):
    dot(d,x,y,r,DEEP,WHITE,3)
    d.ellipse((x-r*.84,y-r*.70,x+r*.05,y+r*.05),fill=SAGE)
    d.polygon([(x+r*.1,y-r*.23),(x+r*.65,y-r*.45),(x+r*.8,y+r*.13),(x+r*.25,y+r*.64),(x-r*.02,y+r*.25)],fill=SAGE)
    d.arc((x-r,y-r*.55,x+r,y+r*.55),0,360,fill=MIST,width=2)
    d.arc((x-r*.55,y-r,x+r*.55,y+r),0,360,fill=MIST,width=2)
    for sign in (-1,1):
        yy=y+sign*r*.83
        d.arc((x-r*.50,yy-r*.13,x+r*.50,yy+r*.13),0,360,fill=(153,218,180),width=7)
def field_lines(d,x,y,r,t):
    for j in range(4):
        rr=r*(1.2+j*.30)
        d.ellipse((x-rr,y-r*.89-j*16,x+rr,y+r*.89+j*16),outline=(141,169,169),width=2)
        a=t*.65+j*1.8
        dot(d,x+rr*math.cos(a),y+(r*.89+j*16)*math.sin(a),5,GOLD)
def aurora(im,n,t,dur):
    d=panel(im,(235,237,229))
    if n in (0,5,6):
        if n==5:
            aurora_sky(im,t,((156,220,169),(217,149,180),(151,160,235)))
        else:aurora_sky(im,t)
        if n==6:
            d=ImageDraw.Draw(im);sun(d,133,908,39,GOLD);earth(d,565,908,58,t)
            trail(d,(205,908),(492,908),t,GOLD,15)
    elif n in (2,3):
        if n==2:
            earth(d,360,646,193,t);field_lines(d,360,646,182,t)
            for yy in (477,815):
                for j in range(3):
                    rr=24+(t*24+j*17)%75;d.ellipse((360-rr,yy-rr*.35,360+rr,yy+rr*.35),outline=SAGE,width=3)
        else:
            sun(d,133,410,70,GOLD);earth(d,497,742,130,t)
            field_lines(d,497,742,105,t);trail(d,(215,460),(400,646),t,GOLD,30,32)
    else:
        # Abstract excitation and emission from a collision; not a molecular model.
        for j in range(4):
            x=115+(t*102+j*100)%460;y=369+j*125
            dot(d,x,y,10,GOLD);d.line((x-42,y,x-13,y),fill=GOLD,width=4)
        for j in range(3):
            x=219+j*138;y=638+25*math.sin(t*2+j)
            dot(d,x,y,52,MIST,DEEP,3);dot(d,x,y,11,DEEP)
            for i in range(5):
                a=t*1.2+i*math.tau/5;dot(d,x+53*math.cos(a),y+53*math.sin(a),6,ROSE)
        if t/dur>.33:
            for j in range(13):
                q=(t*.47+j/13)%1;a=j*2.4
                d.line((360+math.cos(a)*140,650+math.sin(a)*80,360+math.cos(a)*(160+q*150),650+math.sin(a)*(100+q*155)),fill=SAGE,width=3)
    return True

def ice_floe(d,x,y,r,rotation=0,col=WHITE):
    pts=[(x+r*(.83+.17*math.sin(i*3.5))*math.cos(rotation+i*math.tau/9),y+r*.46*(.84+.15*math.sin(i*2))*math.sin(rotation+i*math.tau/9)) for i in range(9)]
    d.polygon(pts,fill=col,outline=MIST,width=3)
def polar_bear(d,x,y,s=1):
    d.ellipse((x-54*s,y-22*s,x+53*s,y+26*s),fill=WHITE,outline=GREY,width=2)
    for q in (-37,-11,20,40):d.rounded_rectangle((x+q*s-8*s,y+9*s,x+q*s+8*s,y+48*s),radius=5,fill=WHITE,outline=GREY,width=1)
    dot(d,x+54*s,y-14*s,19*s,WHITE,GREY,2);dot(d,x+51*s,y-30*s,7*s,WHITE,GREY);dot(d,x+70*s,y-12*s,4*s,INK)
def glacier(d,x,y,s=1):
    d.polygon([(x-140*s,y),(x-112*s,y-105*s),(x-39*s,y-72*s),(x+25*s,y-189*s),(x+100*s,y-113*s),(x+141*s,y)],fill=SAND,outline=TAN,width=2)
    d.polygon([(x-86*s,y-39*s),(x-56*s,y-80*s),(x+25*s,y-189*s),(x+89*s,y-96*s),(x+110*s,y-26*s)],fill=WHITE,outline=MIST,width=2)
def sea_ice(im,n,t,dur):
    d=panel(im,(236,240,234));p=ease(t/dur)
    if n in (0,1,4,5,6):
        waves(d,t,650,1080)
        if n==0:
            for i in range(9):
                x=90+(i%3)*265;y=710+(i//3)*125
                r=90*(1-p*.95);ice_floe(d,x+9*math.sin(t+i),y,r,t*.04+i*.2)
        elif n==1 or n==6:
            d.line((360,251,360,1060),fill=WHITE,width=5)
            glacier(d,520,657,.92)
            ice_floe(d,185,720,122*(1-.88*p),0)
            d.line((54,773,335,773),fill=DEEP,width=4);d.line((390,773-62*p,656,773-62*p),fill=DEEP,width=4)
            if n==6:trail(d,(520,665),(540,773),t,DEEP,11)
        elif n==4:
            sun(d,360,318,75,GOLD)
            ice_floe(d,180,754,133,0);d.line((360,420,360,1040),fill=WHITE,width=3)
            trail(d,(320,411),(176,718),t,GOLD,16);trail(d,(176,718),(99,433),t,WHITE,13)
            trail(d,(400,411),(537,760),t,GOLD,17)
            for i in range(3):
                r=22+(t*32+i*45)%120;d.ellipse((540-r,795-r*.4,540+r,795+r*.4),outline=TAN,width=3)
        else:
            r=138*(1-.61*p);ice_floe(d,335,786,r,t*.02);polar_bear(d,326,733,1.3)
            for i in range(7):ice_floe(d,80+(i%3)*260,940+(i//3)*45,33*(1-p),i*.4)
    else:
        earth(d,360,640,187,t)
        if n==2:
            for y in (470,810):
                for i in range(4):
                    ice_floe(d,310+i*33,y+8*math.sin(i+t),24,0)
        if n==3:
            a=-.6+p*2.6;sun(d,360+252*math.cos(a),650-300*math.sin(a),48,GOLD)
            d.arc((171,451,549,831),90,270,fill=INK,width=13)
    return True

def draw_topic(im,item,n,t,dur):
    """Exact subject matches only. For other topics use the general scene engine."""
    url=item.get("link","").split("#")[0].rstrip("/")
    fn={"https://en.wikipedia.org/wiki/Mary_Celeste":mary,
        "https://en.wikipedia.org/wiki/Flamingo":flamingos,
        "https://en.wikipedia.org/wiki/Aurora":aurora,
        "https://en.wikipedia.org/wiki/Sea_ice":sea_ice}.get(url)
    return fn(im,n,t,dur) if fn else False
