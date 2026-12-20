"""Original explanatory motion graphics (not audio). No simulated footage."""
import math, subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

W,H=900,580
BG="#101c20"; GOLD="#e9bc76"; WHITE="#fbf5e8"; BLUE="#75d8ef"; GREEN="#83c9a4"; MUTED="#99aba8"
def font(n,bold=True):
    return ImageFont.truetype("DejaVuSans"+("-Bold" if bold else "")+".ttf",n)
def center(d,text,x,y,w,size=27,fill=WHITE):
    while size>19 and d.textlength(text,font=font(size))>w:size-=1
    d.text((x+(w-d.textlength(text,font=font(size)))/2,y),text,font=font(size),fill=fill)
def arrow(d,x1,y1,x2,y2,color=GOLD):
    d.line((x1,y1,x2,y2),fill=color,width=5)
    a=math.atan2(y2-y1,x2-x1);r=14
    d.polygon([(x2,y2),(x2-r*math.cos(a-0.5),y2-r*math.sin(a-0.5)),(x2-r*math.cos(a+0.5),y2-r*math.sin(a+0.5))],fill=color)
def draw_frame(item,t,duration):
    im=Image.new("RGB",(W,H),BG);d=ImageDraw.Draw(im)
    d.rounded_rectangle((2,2,W-3,H-3),radius=27,outline="#54706c",width=2)
    d.text((36,28),"HOW IT WORKS",font=font(25),fill=GOLD)
    d.text((36,66),"EXPLANATORY DIAGRAM · NOT TO SCALE",font=font(18),fill=MUTED)
    f=item["flow"]; mode=item.get("diagram","flow")
    # Main diagram. All drawings are simplified concepts, never presented as fact footage.
    if mode=="onion":
        cx,cy=190,270
        for i in range(7):
            r=98-i*12
            d.ellipse((cx-r,cy-r,cx+r,cy+r),outline=("#e7bfe1" if i%2 else "#b779bd"),width=6)
        cut=min(1,t/.8)
        d.line((130,170,130+122*cut,170+200*cut),fill=WHITE,width=7)
        # Irritant particles move from cut cells toward the eye.
        arrow(d,300,267,560,267,BLUE)
        for i in range(10):
            phase=(t*.52+i*.113)%1
            x=300+260*phase;y=267+34*math.sin(phase*6.28+i)
            d.ellipse((x-7,y-7,x+7,y+7),fill=GOLD)
        d.arc((595,207,812,327),180,360,fill=WHITE,width=7)
        d.arc((595,207,812,327),0,180,fill=WHITE,width=7)
        d.ellipse((666,222,742,298),fill=BLUE);d.ellipse((687,244,721,278),fill=BG)
        for i in range(3):
            yy=315+((t*75+i*32)%95)
            xx=715+i*20
            d.polygon([(xx,yy-10),(xx-8,yy+6),(xx+8,yy+6)],fill=BLUE)
            d.ellipse((xx-8,yy,xx+8,yy+16),fill=BLUE)
    elif mode=="light":
        # The dots symbolize chemical reactants; not molecular structures.
        pulse=.7+.3*math.sin(t*3)
        for i in range(12):
            a=i*math.tau/12
            r=130-65*min(1,t/2.2)
            x=450+r*math.cos(a);y=268+r*math.sin(a)
            d.ellipse((x-13,y-13,x+13,y+13),fill=BLUE if i%2 else GOLD)
        if t>1.2:
            for i in range(10,0,-1):
                rr=(19+i*11)*pulse
                shade=(int(18+7*i),int(35+9*i),int(39+12*i))
                d.ellipse((450-rr,268-rr,450+rr,268+rr),fill=shade)
            d.ellipse((425,243,475,293),fill=WHITE)
            for i in range(8):
                a=i*math.tau/8; p=75+35*pulse
                arrow(d,450+75*math.cos(a),268+75*math.sin(a),450+p*math.cos(a),268+p*math.sin(a),GOLD)
    elif mode=="moon":
        # Simplified gravitational context: a rotating Moon position, tilt axis,
        # and elongated tidal-water outline. Not a quantitative simulation.
        ex,ey=435,270
        a=t*.7-1
        mx=ex+225*math.cos(a);my=ey+112*math.sin(a)
        d.ellipse((ex-225,ey-112,ex+225,ey+112),outline="#607c80",width=2)
        d.ellipse((ex-105,ey-72,ex+105,ey+72),fill="#23576c",outline=BLUE,width=4)
        d.ellipse((ex-69,ey-69,ex+69,ey+69),fill="#3a839a")
        d.ellipse((ex-42,ey-40,ex+10,ey+3),fill=GREEN)
        d.ellipse((ex+6,ey+9,ex+49,ey+45),fill=GREEN)
        d.line((ex-49,ey+107,ex+49,ey-107),fill=GOLD,width=5)
        d.ellipse((mx-23,my-23,mx+23,my+23),fill="#b9bdbd",outline=WHITE,width=2)
        d.text((mx+28,my-13),"Moon",font=font(21),fill=WHITE)
        d.text((ex-25,ey+90),"Tilt",font=font(19),fill=GOLD)
    else:
        # Generic causal flow with moving pulses, sequential labelled nodes.
        for i in range(3):
            x=160+i*290;y=257
            active=t>=i*.75
            d.ellipse((x-52,y-52,x+52,y+52),fill="#28484a" if active else "#1a2c30",outline=GOLD if active else "#546562",width=5)
            center(d,str(i+1),x-46,y-26,92,43,GOLD if active else MUTED)
            if i<2:
                arrow(d,x+63,y,x+225,y,GOLD if active else MUTED)
                pos=(t*.62)%1; q=x+70+pos*142
                d.ellipse((q-8,y-8,q+8,y+8),fill=WHITE)
    # Text labels are visible as each stage enters; no generic filler.
    for i,label in enumerate(f):
        x=24+i*292;y=449
        active=t>=i*.75
        d.rounded_rectangle((x,y,x+268,y+89),radius=17,fill="#243b3d" if active else "#17272a",outline=GOLD if active else "#516260",width=2)
        center(d,label,x+8,y+30,252,26,WHITE if active else MUTED)
    return im
def render(item,path,duration):
    # Half-rate unique animation frames; final composition is 30 fps.
    rate=15
    proc=subprocess.Popen(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(rate),"-i","-","-an","-c:v","libx264","-preset","ultrafast","-crf","20","-threads","2","-pix_fmt","yuv420p",str(path)],stdin=subprocess.PIPE)
    try:
        for i in range(duration*rate): proc.stdin.write(draw_frame(item,i/rate,duration).tobytes())
    finally:
        proc.stdin.close()
    if proc.wait()!=0:raise RuntimeError("Diagram render failed")
