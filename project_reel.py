"""Original 30-second vertical AutoAstraa project recap, rendered without paid APIs."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math, subprocess, tempfile, wave, array, sys

W,H,FPS=720,1280,30
BG="#101319"; INK="#F6F6F4"; BLUE="#7EB6FF"; MUTED="#A8B6C7"; LINE="#303E52"
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def font(s,b=False): return ImageFont.truetype(BOLD if b else FONT,s)
scenes=[
    ("THE PROJECT","From idea to\nautomation.","AutoAstraa for Astra Universe","An Instagram publisher built with GPT Astra.","orbit"),
    ("STEP 01 / CONNECT","Connect\nthe account.","Meta for Developers + Instagram API","Authorized publishing for @astraa.universe.","connect"),
    ("STEP 02 / BUILD","Create\nthe pipeline.","Python + Pillow","Discover tech topics. Generate graphics, captions and hashtags.","pipeline"),
    ("STEP 03 / DEPLOY","Run in\nthe cloud.","GitHub Actions","Schedule a new post every two hours. No phone needs to stay online.","clock"),
    ("STEP 04 / VERIFY","2 live posts\nverified.","Official Instagram API","Duplicate checks and an emergency stop keep the owner in control.","check"),
    ("THE RESULT","~2 hours.\n12 posts/day.","Absolutely at zero cost*","*Additional automation cost at launch; existing ChatGPT plan excluded.","result"),
]
def wrapped(d,txt,f,width):
    lines=[]
    for para in txt.split("\n"):
        line=""
        for word in para.split():
            test=(line+" "+word).strip()
            if line and d.textlength(test,font=f)>width:
                lines.append(line);line=word
            else: line=test
        lines.append(line)
    return lines

def block(d,txt,x,y,size,bold,color,width=566,leading=1.19):
    f=font(size,bold)
    for line in wrapped(d,txt,f,width):
        d.text((x,y),line,font=f,fill=color)
        y+=int(size*leading)
    return y

def base(i):
    phase,title,sub,desc,kind=scenes[i]
    im=Image.new("RGB",(W,H),BG);d=ImageDraw.Draw(im)
    # Fine grid marks and consistent editorial hierarchy.
    d.text((60,130),"A S T R A  U N I V E R S E",font=font(18,True),fill=INK)
    d.line((60,178,660,178),fill=LINE,width=2)
    d.text((60,220),phase,font=font(23,True),fill=BLUE)
    d.text((660,220),f"0{i+1} / 06",font=font(21),fill=MUTED,anchor="ra")
    block(d,title,60,270,73,True,INK,600,1.12)
    if kind=="result":
        block(d,sub,60,750,41,True,BLUE,600)
        block(d,desc,60,865,25,False,MUTED,600)
    else:
        yy=block(d,sub,60,755,37,True,BLUE,600,1.18)
        block(d,desc,60,max(yy+29,856),29,False,INK,600,1.28)
    d.line((60,1065,660,1065),fill=LINE,width=2)
    d.text((60,1090),"@astraa.universe",font=font(21,True),fill=MUTED)
    d.text((660,1090),"19 DEC 2026",font=font(19),fill=MUTED,anchor="ra")
    return im

def graphic(d,kind,t):
    cx,cy=360,610
    c=BLUE; faint="#374E6C"
    if kind=="orbit":
        for r in (70,100,130): d.ellipse((cx-r,cy-r,cx+r,cy+r),outline=faint,width=2)
        d.ellipse((180,550,540,670),outline=c,width=3)
        a=t*1.6
        px=cx+180*math.cos(a);py=cy+60*math.sin(a)
        d.ellipse((px-10,py-10,px+10,py+10),fill=c)
        d.polygon([(cx,510),(cx-60,678),(cx,642),(cx+60,678)],fill=INK)
    elif kind=="connect":
        for x,label in [(135,"META"),(425,"IG")]:
            d.rounded_rectangle((x,545,x+160,675),radius=24,outline=c,width=3)
            d.text((x+80,610),label,font=font(32,True),fill=INK,anchor="mm")
        d.line((295,610,425,610),fill=faint,width=4)
        x=295+130*((t*.8)%1);d.ellipse((x-7,603,x+7,617),fill=c)
    elif kind=="pipeline":
        for j,(x,label) in enumerate(zip((100,287,474),("RSS","IMG","TXT"))):
            active=int(t*1.4)%3==j
            d.rounded_rectangle((x,555,x+146,665),radius=18,outline=c if active else faint,width=4)
            d.text((x+73,610),label,font=font(30,True),fill=c if active else INK,anchor="mm")
            if j<2:d.line((x+146,610,x+187,610),fill=LINE,width=3)
    elif kind=="clock":
        d.ellipse((250,500,470,720),outline=faint,width=4)
        for j in range(12):
            a=j*math.pi/6-math.pi/2
            d.line((cx+94*math.cos(a),cy+94*math.sin(a),cx+105*math.cos(a),cy+105*math.sin(a)),fill=c,width=3)
        a=t*2-math.pi/2;d.line((cx,cy,cx+86*math.cos(a),cy+86*math.sin(a)),fill=c,width=5)
        d.line((cx,cy,cx-43,cy+16),fill=INK,width=6);d.ellipse((cx-6,cy-6,cx+6,cy+6),fill=INK)
    elif kind=="check":
        for j,x in enumerate((185,385)):
            d.rounded_rectangle((x,530,x+150,690),radius=22,outline=c,width=3)
            if t>.25+j*.35:
                d.line((x+38,610,x+65,639,x+116,577),fill=c,width=10,joint="curve")
    else:
        for j in range(12):
            x=120+j*42; h=28+int(66*(.5+.5*math.sin(t*2-j*.41)))
            d.rounded_rectangle((x,660-h,x+24,660),radius=5,fill=c if j<=int(t*3) else faint)

def soundtrack(path):
    # Original synthesized, gentle electronic pulse, not a commercial track.
    rate=48000; data=array.array("h")
    notes=(220,261.63,329.63,293.66,220,261.63,392,329.63)
    for n in range(rate*30):
        t=n/rate; beat=t*2; p=beat%1; k=int(beat)
        f=notes[k%len(notes)]
        env=min(1,p*25)*math.exp(-p*4.2)
        v=.10*env*(math.sin(2*math.pi*f*t)+.35*math.sin(4*math.pi*f*t))
        v+=.13*math.exp(-p*13)*math.sin(2*math.pi*58*t)
        v+=.035*math.sin(2*math.pi*110*t)*(.6+.4*math.sin(2*math.pi*.2*t))
        v*=min(1,t*3,(30-t)*2)
        data.append(int(max(-1,min(1,v))*32767))
    with wave.open(str(path),"wb") as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(rate);w.writeframes(data.tobytes())

def render_reel(out):
    out=Path(out);out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        wav=Path(td)/"original.wav";soundtrack(wav)
        bases=[base(i) for i in range(6)]
        command=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",str(wav),"-c:v","libx264","-preset","veryfast","-crf","22","-pix_fmt","yuv420p","-c:a","aac","-b:a","128k","-ar","48000","-t","30","-movflags","+faststart",str(out)]
        p=subprocess.Popen(command,stdin=subprocess.PIPE)
        try:
            for frame in range(30*FPS):
                i=frame//(5*FPS);t=(frame%(5*FPS))/FPS;im=bases[i].copy();d=ImageDraw.Draw(im)
                graphic(d,scenes[i][4],t)
                d.line((60,1150,660,1150),fill=LINE,width=4)
                d.line((60,1150,60+int(600*(frame+1)/(30*FPS)),1150),fill=BLUE,width=4)
                # Smooth brief transitions between chapters.
                a=min(1, .55+t*3, .55+(5-t)*3)
                if a<1: im=Image.blend(Image.new("RGB",(W,H),BG),im,a)
                p.stdin.write(im.tobytes())
            p.stdin.close()
            if p.wait()!=0: raise RuntimeError("Video encoding failed")
        except BaseException:
            p.kill();p.wait();raise
    return out

if __name__=="__main__": render_reel(sys.argv[1])
