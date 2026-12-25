"""Render observed R012 secondary trade-off, not an advancement claim."""
import json,subprocess,tempfile
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parent.parent
rows=json.loads((ROOT/"studies/R012-peak-reserve/secondary.json").read_text())["rows"]
out=ROOT/"docs";out.mkdir(exist_ok=True)
def font(n,b=False):
    try:return ImageFont.truetype("arialbd.ttf" if b else "arial.ttf",n)
    except OSError:return ImageFont.load_default(size=n)
S=font(18);B=font(21,True);T=font(33,True)
def draw(count):
    im=Image.new("RGB",(1200,750),"#101925");d=ImageDraw.Draw(im)
    d.text((44,32),"R012 / ENERGY-LIMITED PEAK REDUCTION",font=S,fill="#91a9bf")
    d.text((44,62),"Reserve policy: tail / discharge trade-off",font=T,fill="#edf4fa")
    d.text((44,110),"Six real households | 1,631 held-out days | compared with median-scenario control",font=S,fill="#b8c6d5")
    x0,x1=260,1060
    def xp(v):return x0+(v+.05)/.45*(x1-x0)
    for v in (-.05,0,.1,.2,.3,.4):
        x=xp(v);d.line((x,180,x,601),fill="#8092a6" if v==0 else "#354658")
        d.text((x,165),f"{v*100:.0f}%",font=S,fill="#aabacc",anchor="mb")
    for i,row in enumerate(rows):
        y=208+i*66
        d.text((44,y+16),f"Household {i+1}",font=B,fill="#d0dce6",anchor="lm")
        if i<count:
            for j,(key,c) in enumerate((("mean_peak_reduction","#eaa07b"),("p95_reduction_vs_median","#78b6d9"),("discharge_reduction_vs_median","#64d0bc"))):
                val=row[key];yy=y+j*17;end=xp(val);zero=xp(0)
                d.rounded_rectangle((min(zero,end),yy-6,max(zero,end)+1,yy+6),radius=2,fill=c)
                d.text((end+(6 if val>=0 else -6),yy),f"{val*100:+.1f}%",font=S,fill=c,anchor="lm" if val>=0 else "rm")
    for i,(label,c) in enumerate((("Mean peak","#eaa07b"),("P95 peak","#78b6d9"),("Discharged energy","#64d0bc"))):
        x=44+i*245;d.rectangle((x,623,x+14,637),fill=c);d.text((x+23,630),label,font=S,fill="#c3d0dc",anchor="lm")
    d.text((44,674),"HOLD ? primary mean-peak gate failed. Secondary comparisons are descriptive.",font=B,fill="#e8b393")
    d.text((44,715),"Simulated discharge only; not measured energy savings or battery wear.",font=S,fill="#9fb0c0")
    return im
draw(6).save(out/"r012-tradeoff.png")
frames=[]
with tempfile.TemporaryDirectory() as td:
    td=Path(td)
    for i in range(36):
        im=draw(min(6,1+i//5));frames.append(im);im.save(td/f"frame{i:03d}.png")
    frames[0].save(out/"r012-tradeoff.gif",save_all=True,append_images=frames[1:],duration=180,loop=0,optimize=True)
    subprocess.run(["ffmpeg","-v","error","-y","-framerate","6","-i",str(td/"frame%03d.png"),"-c:v","libx264","-pix_fmt","yuv420p",str(out/"r012-tradeoff.mp4")],check=True)
