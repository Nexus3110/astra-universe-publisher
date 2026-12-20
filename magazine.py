"""Photo-led editorial design shared by feed cards and six-scene films."""
from __future__ import annotations
import hashlib,io,math,subprocess,tempfile,urllib.parse,urllib.request
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps,ImageFilter
from editorial import valid_visual, STORY_KEYS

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
    adaptation="excerpt, adapted" if v["file"].lower().endswith((".webm",".mp4")) else "cropped"
    return v["credit"]+" ("+v["license"]+", "+adaptation+"): "+page+(" "+license_url if license_url else "")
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

# Public-domain dedication music, downloaded from the exact Commons files and
# cached as 65-second excerpts. No synthesized or copyrighted music generation.
MUSIC={
    "statusq":("3 am West End","statusq","Statusq - 3 am West End.opus"),
    "alien":("Alien Invasion","Rafael Krux","Rafael Krux - Alien Invasion.ogg"),
    "suspense":("Horror Suspense","Rafael Krux","Rafael Krux - Horror Suspense.ogg")
}
def music_selection(item):
    return {"MYSTERIES & HISTORY":"suspense","WHAT IF SCENARIOS":"alien"}.get(item["topic"],"statusq")
def music_credit(item):
    title,artist,src=MUSIC[music_selection(item)]
    url="https://commons.wikimedia.org/wiki/File:"+urllib.parse.quote(src.replace(" ","_"),safe="")
    return f"Music: {title} — {artist} (CC0, excerpt) {url}"
def timing(item):
    # Give readers ~2.7 words/second and a little breathing room.
    story=item["story"]
    durations=[max(5,min(9,math.ceil(len(story[k].split())/2.7)+1)) for k in STORY_KEYS]
    if sum(durations)>60:
        while sum(durations)>60:
            j=max(range(len(durations)),key=lambda i:durations[i]);durations[j]-=1
    return durations
LABELS=("THE QUESTION","WHAT?","WHERE?","WHEN?","HOW?","WHY?","REMEMBER THIS")
W,H=1080,1920
SAFE=860
def fixed_chrome(item,n,path):
    im=Image.new("RGBA",(W,H),(0,0,0,0));d=ImageDraw.Draw(im,"RGBA")
    # Use a transparent gradient, not a static text wall. Photo/footage stays visible.
    for y in range(H):
        if y<250:
            a=int(220*(1-y/280))
        elif y<770: a=0
        elif y<1200:a=int(250*(y-770)/430)
        else:a=255
        if a: d.line((0,y,W,y),fill=(13,20,22,a))
    d.text((72,116),"ASTRA UNIVERSE",font=typeface(31,True),fill=PAPER)
    d.text((72,162),item["topic"],font=typeface(24,True),fill=GOLD)
    if item["category"]=="HYPOTHETICAL":
        d.text((72,210),"THOUGHT EXPERIMENT",font=typeface(23,True),fill=GOLD)
    for j in range(7):
        d.rounded_rectangle((72+j*114,263,169+j*114,271),radius=4,fill=GOLD if j<=n else (215,215,195,90))
    d.text((72,1593),"@astraa.universe",font=typeface(25,True),fill=GOLD)
    if n==6:
        paste_text(d,item["source"],72,1539,850,43,24,20,fill=MUTED)
    im.save(path)
def answer_layer(item,n,path):
    im=Image.new("RGBA",(W,H),(0,0,0,0));d=ImageDraw.Draw(im,"RGBA")
    # Explicit reader questions, large sans-serif, short answer with a clear hierarchy.
    d.rounded_rectangle((72,1038,72+int(d.textlength(LABELS[n],font=typeface(34,True)))+42,1098),radius=18,fill=(215,173,102,255))
    d.text((94,1048),LABELS[n],font=typeface(34,True),fill=INK)
    answer=item["story"][STORY_KEYS[n]]
    paste_text(d,answer,72,1125,SAFE,380,76 if n==0 else 61,43,fill=PAPER,bold=True)
    im.save(path)
def video_asset(v,td):
    if not valid_visual(v,video=True):raise ValueError("Unapproved video")
    key=hashlib.sha256(v["file"].encode()).hexdigest()
    cached=ROOT/"assets"/"clips"/(key+".mp4")
    if cached.exists():return cached
    dest=td/"footage.webm"
    req=urllib.request.Request(asset_url(v["file"]),headers={"User-Agent":"AstraUniverseEditorial/1.0 (educational media)"})
    with urllib.request.urlopen(req,timeout=18) as r:
        if urllib.parse.urlsplit(r.geturl()).hostname!="upload.wikimedia.org":raise ValueError("Unexpected video redirect")
        data=r.read(20_000_001)
    if len(data)>20_000_000:raise ValueError("Video too large")
    dest.write_bytes(data)
    return dest
def chapter(item,n):
    """Static composition preview; no posting."""
    with tempfile.TemporaryDirectory() as tmp:
        td=Path(tmp); bg=Image.new("RGB",(W,H),INK)
        bg.paste(photo_panel(visual(item["visuals"][n%len(item["visuals"])]),(W,1180)),(0,0))
        chrome=td/"chrome.png";answer=td/"answer.png"
        fixed_chrome(item,n,chrome);answer_layer(item,n,answer)
        for path in [chrome,answer]:
            with Image.open(path) as layer:bg.paste(layer,(0,0),layer.getchannel("A"))
        if n==4:
            from motion_graphics import draw_frame
            bg.paste(draw_frame(item,4,6),(72,330))
        return bg
def make_reel(item,path):
    path=Path(path).resolve();path.parent.mkdir(parents=True,exist_ok=True);fps=30
    images=[visual(v) for v in item["visuals"]]
    with tempfile.TemporaryDirectory() as tmp:
        td=Path(tmp);scene_files=[]
        from narration import make_voice_track
        speech,durations=make_voice_track(item,td,timing(item))
        # Licensed footage, when available. If it fails, use verified photos
        # with real motion graphics; never substitute an unrelated video.
        footage=None
        if item.get("clip"):
            try:footage=video_asset(item["clip"],td)
            except (OSError,ValueError):pass
        for n,seconds in enumerate(durations):
            background=td/f"image{n}.jpg";chrome=td/f"chrome{n}.png";answer=td/f"answer{n}.png";scene=td/f"scene{n}.mp4"
            fixed_chrome(item,n,chrome);answer_layer(item,n,answer)
            use_footage=footage is not None and n in (0,2,3)
            if use_footage:
                args=["-stream_loop","-1","-i",str(footage)]
                # Don't crop away the object. Footage is a context shot, not proof
                # of any mechanism. Label the actual subject clearly.
                base="[0:v]fps=30,scale=1080:1060:force_original_aspect_ratio=decrease,pad=1080:1180:(ow-iw)/2:(oh-ih)/2:color=0x0d1416,pad=1080:1920:0:0:color=0x0d1416[bg]"
                note=td/f"note{n}.png";ov=Image.new("RGBA",(W,H),(0,0,0,0));d=ImageDraw.Draw(ov,"RGBA")
                d.rounded_rectangle((72,800,915,870),radius=10,fill=(13,20,22,218))
                paste_text(d,item["clip"]["description"],90,817,810,50,25,20,fill=PAPER)
                ov.save(note)
            else:
                photo_panel(images[n%len(images)],(W,1180)).save(background,quality=95)
                args=["-i",str(background)]
                # Alternate zoom and directional travel; each shot is actually animated.
                z="min(1.12,1+on*0.0006)" if n%2==0 else "max(1,1.12-on*0.0006)"
                x="(iw-iw/zoom)*0.24" if n%2==0 else "(iw-iw/zoom)*0.76"
                base=f"[0:v]scale=2160:2360,zoompan=z='{z}':x='{x}':y='ih/2-ih/zoom/2':d={fps*seconds}:s=1080x1180:fps={fps},pad=1080:1920:0:0:color=0x0d1416[bg]"
            args+=["-i",str(chrome),"-i",str(answer)]
            # Slide answers upwards as each question appears. Each scene has new motion,
            # fast fades, and sequence-specific motion diagrams in the mechanism scene.
            filters=[base,"[bg][1:v]overlay=0:0:format=auto[c]","[c][2:v]overlay=x=0:y='if(lt(t,0.42),32*(1-t/0.42),0)':format=auto[a]"]
            last="a";idx=3
            if use_footage:
                args+=["-i",str(note)]
                filters.append(f"[{last}][{idx}:v]overlay=0:0:format=auto[note]");last="note";idx+=1
            if n==4:
                from motion_graphics import render
                diagram=td/"diagram.mp4"
                render(item,diagram,seconds)
                args+=["-i",str(diagram)]
                filters.append(f"[{last}][{idx}:v]overlay=72:330:format=auto[diagram]");last="diagram";idx+=1
            filters.append(f"[{last}]fade=t=in:st=0:d=0.14,fade=t=out:st={seconds-0.14}:d=0.14,format=yuv420p[v]")
            subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y",*args,"-filter_complex_threads","1","-filter_complex",";".join(filters),"-map","[v]","-t",str(seconds),"-r",str(fps),"-c:v","libx264","-preset","veryfast","-crf","22","-threads","2","-an",str(scene)],check=True)
            scene_files.append(scene)
        listing=td/"concat.txt";listing.write_text("".join(f"file '{p}'\n" for p in scene_files))
        song=ROOT/"assets"/"music"/(music_selection(item)+".m4a")
        if not song.exists():raise ValueError("Licensed music asset missing")
        total=sum(durations)
        # Speech stays foremost; licensed music remains audible, with a clean mix.
        af=(f"[1:a]loudnorm=I=-22:TP=-2:LRA=8,aresample=48000,aformat=channel_layouts=stereo,"
            f"afade=t=in:st=0:d=0.25,afade=t=out:st={total-1}:d=1[music];"
            "[2:a]loudnorm=I=-15:TP=-2:LRA=7,aresample=48000,aformat=channel_layouts=stereo[voice];"
            "[voice][music]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.85:level=0,"
            "loudnorm=I=-14:TP=-1.5:LRA=8,aresample=48000[audio]")
        subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","concat","-safe","0","-i",str(listing),"-i",str(song),"-i",str(speech),"-filter_complex",af,"-map","0:v:0","-map","[audio]","-c:v","copy","-c:a","aac","-b:a","192k","-ar","48000","-t",str(total),"-movflags","+faststart",str(path)],check=True)
