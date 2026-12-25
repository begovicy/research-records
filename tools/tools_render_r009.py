"""Render R009 observed pooled and worst-group coverage plus interval score."""
import json,subprocess,tempfile
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parent.parent
r=json.loads((ROOT/"studies/R009-forecast-uncertainty/results.json").read_text())
out=ROOT/"docs";out.mkdir(exist_ok=True)
def font(n,b=False):
    try:return ImageFont.truetype("arialbd.ttf" if b else "arial.ttf",n)
    except OSError:return ImageFont.load_default(size=n)
S=font(17);B=font(21,True);T=font(32,True)
labels=["Fixed","Rolling raw","Rolling normalized","Rolling group","Station ACI-style","Group ACI-style","Shrinkage + ACI-style"]
def draw(count):
    im=Image.new("RGB",(1200,750),"#101925");d=ImageDraw.Draw(im)
    d.text((44,32),"R009 / ENVIRONMENTAL FORECAST UNCERTAINTY",font=S,fill="#91a9bf")
    d.text((44,61),"Overall coverage can hide undercoverage",font=T,fill="#edf4fa")
    d.text((44,110),"204,315 next-hour cases | 12 stations | 144 evaluated groups",font=S,fill="#b8c6d5")
    d.text((320,157),"Observed coverage (%)",font=B,fill="#e3edf5")
    d.text((956,157),"Interval score",font=B,fill="#e3edf5")
    x0,x1=320,920
    def xp(v):return x0+(v-.65)/.35*(x1-x0)
    for val in (.65,.7,.8,.9,1.):
        x=xp(val);d.line((x,205,x,620),fill="#cfad6b" if val==.9 else "#354658")
        d.text((x,185),str(round(val*100)),font=S,fill="#a7b9c9",anchor="mb")
    for i,(m,stat) in enumerate(r["stats"].items()):
        y=235+i*55
        d.text((44,y),labels[i],font=S,fill="#d0dce6",anchor="lm")
        if i<count:
            low=xp(stat["group_min"]);high=xp(stat["coverage"])
            d.line((low,y,high,y),fill="#8195a8",width=2)
            d.ellipse((low-6,y-6,low+6,y+6),fill="#eaa07b")
            d.ellipse((high-6,y-6,high+6,y+6),fill="#64d0bc")
            d.text((low,y-13),f"{stat['group_min']*100:.1f}",font=S,fill="#eaa07b",anchor="mb")
            d.text((high,y+13),f"{stat['coverage']*100:.1f}",font=S,fill="#64d0bc",anchor="mt")
            d.text((1018,y),f"{stat['mean_score']:.2f}",font=B if m=="aci_station" else S,fill="#edf4fa",anchor="mm")
    d.ellipse((44,644,56,656),fill="#eaa07b");d.text((67,650),"Worst group",font=S,fill="#c3d0dc",anchor="lm")
    d.ellipse((225,644,237,656),fill="#64d0bc");d.text((248,650),"Overall",font=S,fill="#c3d0dc",anchor="lm")
    d.text((44,685),"HOLD: improved group balance, but no interval-score advantage over best baseline.",font=B,fill="#e8b393")
    d.text((44,719),"Historical observations; descriptive group coverage, not a mathematical or health guarantee.",font=S,fill="#9fb0c0")
    return im
draw(7).save(out/"r009-coverage.png")
frames=[]
with tempfile.TemporaryDirectory() as td:
    td=Path(td)
    for i in range(36):
        im=draw(min(7,1+i//4));frames.append(im);im.save(td/f"frame{i:03d}.png")
    frames[0].save(out/"r009-coverage.gif",save_all=True,append_images=frames[1:],duration=180,loop=0,optimize=True)
    subprocess.run(["ffmpeg","-v","error","-y","-framerate","6","-i",str(td/"frame%03d.png"),"-c:v","libx264","-pix_fmt","yuv420p",str(out/"r009-coverage.mp4")],check=True)
