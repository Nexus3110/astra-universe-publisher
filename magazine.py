"""Photo-led editorial design shared by feed cards and six-scene films."""
from __future__ import annotations
import hashlib,io,math,random,subprocess,tempfile,urllib.parse,urllib.request,wave,array
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps,ImageFilter
from editorial import valid_visual

ROOT=Path(__file__).resolve().parent
INK="#161916"; PAPER="#F5F0E5"; GOLD="#D7AD66"; MUTED="#A9A498"
def typeface(size,bold=False,serif=False):
    base="DejaVuSerif" if serif else "DejaVuSans"
    return ImageFont.truetype(base+("-Bold" if bold else "")+".ttf",size)
def paste_text(d,text,x,y,w,h,size,minimum=26,fill=PAPER,bold=False,serif=False):
    for n in range(size,minimum-1,-1):
        f=typeface(n,bold,serif); lines=[]; line=""
        for word in text.split():
            trial=(line+" "+word).strip()
            if d.textlength(trial,font=f)>w and line: lines.append(line);line=word
            else: line=trial
        if line: lines.append(line)
        step=int(n*1.2)
        if len(lines)*step<=h and all(d.textlength(a,font=f)<=w for a in lines):
            for i,a in enumerate(lines): d.text((x,y+i*step),a,font=f,fill=fill)
            return
    raise ValueError("Text is too long for the designed safe zone")

def asset_url(file):
    normalized=file.replace(" ","_"); h=hashlib.md5(normalized.encode()).hexdigest()
    return "https://upload.wikimedia.org/wikipedia/commons/"+h[0]+"/"+h[:2]+"/"+urllib.parse.quote(normalized,safe="")
def asset_key(file): return hashlib.sha256(file.encode()).hexdigest()+".jpg"
def visual(v):
    if not valid_visual(v): raise ValueError("Unapproved visual")
    cache=ROOT/"assets"/asset_key(v["file"])
    if cache.exists():
        im=Image.open(cache)
    else:
        req=urllib.request.Request(asset_url(v["file"]),headers={"User-Agent":"AstraUniverseEditorial/1.0 (educational media)"})
        with urllib.request.urlopen(req,timeout=18) as resp:
            if urllib.parse.urlsplit(resp.geturl()).hostname!="upload.wikimedia.org": raise ValueError("Unexpected media redirect")
            data=resp.read(18_000_001)
        if len(data)>18_000_000: raise ValueError("Media too large")
        im=Image.open(io.BytesIO(data))
    im=ImageOps.exif_transpose(im).convert("RGB")
    if min(im.size)<450: raise ValueError("Visual quality too low")
    return im
def visual_credit(v):
    page="https://commons.wikimedia.org/wiki/File:"+urllib.parse.quote(v["file"].replace(" ","_"),safe="")
    license_url={"CC0":"https://creativecommons.org/publicdomain/zero/1.0/","CC BY 2.0":"https://creativecommons.org/licenses/by/2.0/","CC BY 3.0":"https://creativecommons.org/licenses/by/3.0/","CC BY 4.0":"https://creativecommons.org/licenses/by/4.0/"}.get(v["license"],"")
    return v["credit"]+" ("+v["license"]+", cropped): "+page+(" "+license_url if license_url else "")
def photo_panel(im, size):
    # Preserve the whole historical/scientific subject; blurred extension fills negative space.
    w,h=size
    bg=ImageOps.fit(im,size,method=Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(36))
    bg=Image.blend(bg,Image.new("RGB",size,INK),.35)
    fg=ImageOps.contain(im,(w,h),method=Image.Resampling.LANCZOS)
    bg.paste(fg,((w-fg.width)//2,(h-fg.height)//2))
    return bg
def header(d,item,y=76,w=1080):
    d.text((76,y),"ASTRA UNIVERSE",font=typeface(30,True),fill=PAPER)
    d.text((76,y+45),item["topic"],font=typeface(25,True),fill=GOLD)
    d.line((76,y+87,w-90,y+87),fill=GOLD,width=2)
def feed_card(item,path):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    im=Image.new("RGB",(1080,1350),INK)
    im.paste(photo_panel(visual(item["visuals"][0]),(1080,664)),(0,0))
    d=ImageDraw.Draw(im,"RGBA")
    d.rectangle((0,0,1080,184),fill=(22,25,22,211))
    header(d,item,46)
    d.rectangle((0,646,1080,1350),fill=INK)
    d.rectangle((0,646,1080,654),fill=GOLD)
    paste_text(d,item["title"],76,703,928,245,76,45,bold=True,serif=True)
    paste_text(d,item["beats"][2],76,966,925,138,45,32)
    d.line((76,1132,1004,1132),fill=GOLD,width=2)
    paste_text(d,item["source"],76,1161,923,60,27,20,fill=GOLD)
    d.text((76,1260),"@astraa.universe",font=typeface(25,True),fill=MUTED)
    im.save(path,"JPEG",quality=93,optimize=True)
    return path
def scene_overlay(item,n,path):
    im=Image.new("RGBA",(1080,1920),(0,0,0,0)); d=ImageDraw.Draw(im,"RGBA")
    # Instagram controls occupy right/bottom; all text stays inside protected area.
    d.rectangle((0,0,1080,274),fill=(22,25,22,220))
    header(d,item,130)
    d.rectangle((0,1024,1080,1920),fill=INK)
    d.rectangle((0,1024,1080,1032),fill=GOLD)
    if item["category"]=="HYPOTHETICAL":
        d.text((76,1070),"THOUGHT EXPERIMENT",font=typeface(25,True),fill=GOLD)
        y=1128
    else: y=1080
    paste_text(d,item["beats"][n],76,y,822,410,70 if n==0 else 61,40,bold=True,serif=True)
    d.line((76,1518,888,1518),fill=(100,100,90,255),width=2)
    if n==5:
        paste_text(d,item["source"],76,1551,800,85,29,22,fill=GOLD)
    else:
        v=item["visuals"][n%len(item["visuals"])]
        paste_text(d,v["description"],76,1551,800,85,29,22,fill=MUTED)
    d.text((76,1664),"@astraa.universe",font=typeface(26,True),fill=GOLD)
    for j in range(6):
        d.rounded_rectangle((76+j*100,1732,155+j*100,1739),radius=3,fill=GOLD if j<=n else "#494B43")
    im.save(path)
def chapter(item,n):
    # Static preview of the exact chapter composition.
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/"overlay.png";scene_overlay(item,n,path)
        bg=Image.new("RGB",(1080,1920),INK)
        bg.paste(photo_panel(visual(item["visuals"][n%len(item["visuals"])]),(1080,1032)),(0,0))
        bg.paste(Image.open(path),(0,0),Image.open(path).getchannel("A"))
        return bg

def music(path,seed,duration):
    # Original, quiet cinematic ambient music. No copyrighted recordings.
    rate=24000; samples=array.array("h"); rng=random.Random(seed)
    root=rng.choice([130.81,146.83,164.81,196.0]); ratios=[1,1.25,1.5,2,1.125,1.5,1.25,1]
    for n in range(rate*duration):
        t=n/rate; phase=t%2.5; f=root*ratios[int(t/2.5)%len(ratios)]
        env=min(1,phase*3)*math.exp(-phase*.85)
        melody=.07*env*(math.sin(2*math.pi*f*t)+.25*math.sin(4*math.pi*f*t))
        pad=.045*(math.sin(2*math.pi*root/2*t)+.55*math.sin(2*math.pi*root*.75*t))*(.65+.35*math.sin(t*.55))
        fade=max(0,min(1,t/1.2,(duration-t)/1.8))
        samples.append(int((melody+pad)*fade*32767))
    with wave.open(str(path),"wb") as out:
        out.setnchannels(1);out.setsampwidth(2);out.setframerate(rate);out.writeframes(samples.tobytes())

def make_reel(item,path):
    path=Path(path).resolve(); path.parent.mkdir(parents=True,exist_ok=True)
    durations=(4,6,6,6,6,7)
    fps=30
    images=[visual(v) for v in item["visuals"]]
    with tempfile.TemporaryDirectory() as tmp:
        td=Path(tmp); clips=[]
        for n,seconds in enumerate(durations):
            background=td/f"image{n}.jpg"; overlay=td/f"text{n}.png"; clip=td/f"scene{n}.mp4"
            photo_panel(images[n%len(images)],(1080,1032)).save(background,quality=95)
            scene_overlay(item,n,overlay)
            # Slow photo motion; type and captions never move or zoom.
            motion="min(1.085,1+on*0.00044)" if n%2==0 else "max(1,1.085-on*0.00044)"
            vf=f"[0:v]scale=2160:2064,zoompan=z='{motion}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={fps*seconds}:s=1080x1032:fps={fps},pad=1080:1920:0:0:color=0x161916[bg];[bg][1:v]overlay=0:0:format=auto,format=yuv420p"
            subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(background),"-i",str(overlay),"-filter_complex_threads","1","-filter_complex",vf,"-t",str(seconds),"-r",str(fps),"-c:v","libx264","-preset","veryfast","-crf","22","-threads","2","-an",str(clip)],check=True)
            clips.append(clip)
        listing=td/"concat.txt";listing.write_text("".join(f"file '{p}'\n" for p in clips))
        wav=td/"original.wav";music(wav,item["title"],sum(durations))
        subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","concat","-safe","0","-i",str(listing),"-i",str(wav),"-c:v","copy","-c:a","aac","-b:a","128k","-ar","48000","-shortest","-movflags","+faststart",str(path)],check=True)
