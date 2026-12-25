"""Render R013 observed test error ratios and coefficient accounting."""
import json,subprocess,tempfile
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parent.parent
r=json.loads((ROOT/"studies/R013-missing-load-forecast/results.json").read_text())
out=ROOT/"docs";out.mkdir(exist_ok=True)
def font(n,b=False):
    try:return ImageFont.truetype("arialbd.ttf" if b else "arial.ttf",n)
    except OSError:return ImageFont.load_default(size=n)
S=font(17);B=font(22,True);T=font(31,True)
def draw(count):
    im=Image.new("RGB",(1200,750),"#101925");d=ImageDraw.Draw(im)
    d.text((45,30),"R013 / SENSOR AVAILABILITY",font=S,fill="#91a9bf")
    d.text((45,62),"Compact coefficients do not guarantee better forecasts",font=T,fill="#edf4fa")
    d.text((45,112),"23,540 historical origins | 64 masks | 6 methods | 2 sites",font=S,fill="#b8c6d5")
    d.text((45,158),"Missing-mask MAE relative to best simple model",font=B,fill="#e3edf5")
    x0,x1=330,1090
    def xp(v):return x0+(v-.90)/.20*(x1-x0)
    for v in (.9,.95,1.,1.05,1.10):
        x=xp(v);d.line((x,221,x,467),fill="#b59c72" if v==1 else "#354658",width=2 if v==1 else 1)
        d.text((x,201),f"{v:.2f}x",font=S,fill="#9fb0c0",anchor="mb")
    for i,c in enumerate(r["cases"]):
        y=245+60*i;d.text((45,y),f"{c['site']} / {c['horizon']} h",font=B,fill="#d9e4ee",anchor="lm")
        if i<count:
            v=1-c["reduction"];x=xp(v)
            d.line((xp(1),y,x,y),fill="#eaa07b",width=5)
            d.ellipse((x-6,y-6,x+6,y+6),fill="#eaa07b")
            d.text((x+12,y),f"{v:.3f}x",font=S,fill="#eaa07b",anchor="lm")
    d.text((45,500),"Stored coefficients (not measured RAM)",font=B,fill="#e3edf5")
    for j,(label,v,color) in enumerate([("Mask bank",2368,"#8da5bb"),("Affine",427,"#65ccbb")]):
        y=551+j*43;d.text((45,y),label,font=S,fill="#d0dce6",anchor="lm")
        if count>=4:
            x=330+700*v/2368;d.rounded_rectangle((330,y-12,x,y+12),radius=4,fill=color)
            d.text((x+10,y),f"{v:,}",font=S,fill="#edf4fa",anchor="lm")
    d.text((45,682),"HOLD: 81.97% fewer bank coefficients; no simple-baseline accuracy advantage.",font=B,fill="#e8b393")
    d.text((45,718),"Observed temperatures, artificial sensor absence; no deployment or energy claim.",font=S,fill="#9fb0c0")
    return im
draw(4).save(out/"r013-masks.png")
frames=[]
with tempfile.TemporaryDirectory() as td:
    td=Path(td)
    for i in range(36):
        im=draw(min(4,1+i//6));frames.append(im);im.save(td/f"frame{i:03d}.png")
    frames[0].save(out/"r013-masks.gif",save_all=True,append_images=frames[1:],duration=180,loop=0,optimize=True)
    subprocess.run(["ffmpeg","-v","error","-y","-framerate","6","-i",str(td/"frame%03d.png"),"-c:v","libx264","-pix_fmt","yuv420p",str(out/"r013-masks.mp4")],check=True)
