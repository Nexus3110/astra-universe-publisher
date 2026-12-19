"""Six readable 8-second chapters, with topic-specific educational diagrams."""
from PIL import Image, ImageDraw
import subprocess, tempfile
from pathlib import Path
from project_reel import soundtrack, font, BLUE, INK, MUTED
from publisher import label, wrap_text, fit_text

SECONDS_PER_SCENE = 8
SCENES = 6
FPS = 30

def illustration(draw, item, color):
    """Small schematic, explicitly illustrative, only when it matches the topic."""
    title = item["title"].lower()
    muted = "#94A9C5"
    def label_at(x,y,t):
        draw.text((x,y),t,font=font(18,True),fill=muted,anchor="mm")
    if "transit" in title or "shadow reveals" in title or "planet's atmosphere" in title:
        draw.ellipse((87,584,189,686),fill="#FFD68D")
        draw.ellipse((124,617,154,647),fill="#0B1020")
        draw.line([(246,620),(330,620),(350,660),(425,660),(445,620),(623,620)],fill=color,width=6)
        label_at(138,705,"STAR + PLANET"); label_at(434,705,"ILLUSTRATIVE LIGHT CURVE")
        return
    if "learning" in title or "learn" in title or "training ai" in title:
        for x,t in [(144,"OBSERVE"),(355,"MODEL"),(565,"OUTPUT")]:
            draw.rounded_rectangle((x-78,605,x+78,664),radius=12,outline=color,width=2)
            label_at(x,634,t)
        for a,b in [(223,276),(434,488)]:
            draw.line((a,634,b,634),fill=color,width=3)
            draw.polygon([(b,634),(b-9,629),(b-9,639)],fill=color)
        label_at(355,704,"SIMPLIFIED INFORMATION FLOW")
        return
    if "digital twin" in title:
        for x,t in [(173,"REAL ASSET"),(547,"VIRTUAL MODEL")]:
            draw.rounded_rectangle((x-111,603,x+111,665),radius=12,outline=color,width=2)
            label_at(x,634,t)
        draw.line((287,624,433,624),fill=color,width=4)
        draw.polygon([(433,624),(423,618),(423,630)],fill=color)
        draw.line((433,650,287,650),fill=color,width=4)
        draw.polygon([(287,650),(297,644),(297,656)],fill=color)
        label_at(359,705,"SENSOR DATA AND FEEDBACK")
        return
    if "fusion" in title or "tokamak" in title:
        draw.ellipse((233,568,487,690),outline=color,width=17)
        draw.ellipse((255,590,465,668),outline="#FFD68D",width=5)
        label_at(360,706,"SCHEMATIC PLASMA RING")
        return

def chapter(item, n):
    im=Image.new("RGB",(720,1280),"#0B1020")
    d=ImageDraw.Draw(im)
    color={"AI & ROBOTICS":"#81B9FF","SPACE & ASTRONOMY":"#B4D9FF","FUTURE TECH":"#73E4CC"}[item["topic"]]
    d.text((55,132),"ASTRA UNIVERSE",font=font(24,True),fill=INK)
    d.text((55,177),item["topic"],font=font(25,True),fill=color)
    d.line((55,218,665,218),fill="#344158",width=2)
    headers=(label(item),"WHAT IT IS","HOW IT WORKS","WHY IT MATTERS","REAL-WORLD EXAMPLE","KEY FACT")
    text=(item["title"],*item["screen"][:3],item["example"],item["screen"][3])[n]
    d.text((55,259),headers[n],font=font(27,True),fill=color)
    fit_text(d,text,(55,325,610,248),58 if n==0 else 47,29,"#F5F8FF",n==0)
    illustration(d,item,color)
    d.rounded_rectangle((55,735,665,913),radius=18,fill="#172237",outline="#344158",width=2)
    if n == 0:
        fit_text(d,item["screen"][0],(82,762,556,125),34,24,"#F5F8FF")
    elif n == 5:
        fit_text(d,"Source: "+item["source"]+(" / "+item["date"] if item.get("date") else "")+" · Full source in caption.",(82,762,556,125),30,21,color)
    else:
        fit_text(d,item["title"],(82,762,556,125),29,21,"#C4D3E9",True)
    if label(item) == "PREPRINT":
        d.text((55,945),"PREPRINT · Peer review may be pending",font=font(20,True),fill=color)
    d.text((55,1003),"Full explanation in caption",font=font(23),fill=MUTED)
    d.text((55,1044),"@astraa.universe",font=font(25,True),fill=color)
    d.text((665,1044),f"{n+1} / {SCENES}",font=font(23,True),fill=color,anchor="ra")
    return im

def make_reel(item,path):
    path=Path(path)
    path.parent.mkdir(exist_ok=True,parents=True)
    bases=[chapter(item,n) for n in range(SCENES)]
    count=FPS*SECONDS_PER_SCENE*SCENES
    with tempfile.TemporaryDirectory() as td:
        audio=Path(td)/"audio.wav"
        soundtrack(audio)
        cmd=["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","720x1280","-r",str(FPS),"-i","-","-stream_loop","-1","-i",str(audio),"-c:v","libx264","-preset","veryfast","-crf","21","-pix_fmt","yuv420p","-c:a","aac","-b:a","128k","-ar","48000","-t",str(SCENES*SECONDS_PER_SCENE),"-movflags","+faststart",str(path)]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            for n in range(count):
                frame=bases[n//(FPS*SECONDS_PER_SCENE)].copy()
                d=ImageDraw.Draw(frame)
                d.line((55,1110,665,1110),fill="#344158",width=4)
                d.line((55,1110,55+n*610//(count-1),1110),fill=BLUE,width=4)
                proc.stdin.write(frame.tobytes())
            proc.stdin.close()
            if proc.wait(): raise RuntimeError("Reel encoding failed")
