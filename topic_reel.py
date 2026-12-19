"""Three 10-second chapters with an animated, subject-specific illustration."""
from PIL import Image, ImageDraw
import subprocess, tempfile
from pathlib import Path
from project_reel import graphic, soundtrack, font, BG, BLUE, INK, MUTED
from publisher import label, wrap_text

def chapter(item, n):
    im=Image.new("RGB",(720,1280),BG)
    d=ImageDraw.Draw(im)
    d.text((58,155),"ASTRA UNIVERSE",font=font(23,True),fill=INK)
    d.text((58,212),item["topic"],font=font(29,True),fill=BLUE)
    heading,body=[
        (label(item),item["title"]),
        ("BACKGROUND FACT", item["explanation"]),
        ("SOURCES", item["source"]+"  /  "+item.get("date","Explainer")+
         ("\nFact: "+item["fact_source"] if item.get("fact_source") else "")+
         ("\nPreprint. Peer review may be pending." if label(item)=="PREPRINT" else "")+"\nFull links in the caption.")
    ][n]
    d.text((58,282),heading,font=font(23,True),fill=MUTED)
    for size in range(51,21,-1):
        f=font(size,n==0)
        lines=[s for part in body.splitlines() for s in wrap_text(d,part,f,552)]
        if len(lines)*int(size*1.25)<=408: break
    for k,line in enumerate(lines):
        d.text((58,335+k*int(size*1.25)),line,font=f,fill=INK)
    d.text((58,1050),"@astraa.universe",font=font(23,True),fill=BLUE)
    return im

def make_reel(item,path):
    path=Path(path)
    path.parent.mkdir(exist_ok=True,parents=True)
    kind={"SPACE & ASTRONOMY":"orbit","AI & ROBOTICS":"pipeline","FUTURE TECH":"result"}[item["topic"]]
    bases=[chapter(item,n) for n in range(3)]
    with tempfile.TemporaryDirectory() as td:
        audio=Path(td)/"audio.wav"
        soundtrack(audio)
        cmd=["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","720x1280","-r","30","-i","-","-i",str(audio),"-c:v","libx264","-preset","veryfast","-crf","21","-pix_fmt","yuv420p","-c:a","aac","-b:a","128k","-ar","48000","-t","30","-movflags","+faststart",str(path)]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            for n in range(900):
                frame=bases[n//300].copy()
                anim=Image.new("RGB",(720,760),BG)
                draw=ImageDraw.Draw(anim)
                if kind=="pipeline":
                    import math
                    layers=[[(x,610+(j-(count-1)/2)*52) for j in range(count)] for x,count in [(160,3),(330,5),(500,2)]]
                    for left,right in zip(layers,layers[1:]):
                        for a in left:
                            for b in right:draw.line([a,b],fill="#344B66",width=2)
                    for i,layer in enumerate(layers):
                        for x,y in layer:draw.ellipse((x-11,y-11,x+11,y+11),fill=BLUE if n//15%3==i else MUTED)
                else:
                    graphic(draw,kind,n/30)
                frame.paste(anim.crop((0,470,720,752)),(0,754))
                ImageDraw.Draw(frame).line((58,1104,58+n*550//899,1104),fill=BLUE,width=4)
                proc.stdin.write(frame.tobytes())
            proc.stdin.close()
            if proc.wait(): raise RuntimeError("Reel encoding failed")
