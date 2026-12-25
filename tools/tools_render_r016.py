"""Render only observed simulation metrics from the archived R016 result."""
import json,subprocess,tempfile
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parent.parent
r=json.loads((ROOT/"studies/R016-robust-storage-reserve/results.json").read_text())
out=ROOT/"docs"
def font(n,b=False):
    try:return ImageFont.truetype("arialbd.ttf" if b else "arial.ttf",n)
    except OSError:return ImageFont.load_default(size=n)
S=font(18);B=font(22,True);T=font(31,True)
def draw(count):
    im=Image.new("RGB",(1200,750),"#101925");d=ImageDraw.Draw(im)
    d.text((42,28),"R016 / ROBUST STORAGE RESERVE REPLAY",font=S,fill="#91a9bf")
    d.text((42,61),"Avoiding surplus modeled charging",font=T,fill="#edf4fa")
    d.text((42,111),"36 measured windows | 216 simulated scenarios | 432 audited schedules",font=S,fill="#b8c6d5")
    d.text((42,154),"Median reduction vs maximal-SOC greedy (%)",font=B,fill="#edf4fa")
    x0,x1=280,1030
    for v in (0,10,20,30,40):
        x=x0+(x1-x0)*v/40
        d.line((x,218,x,584),fill="#bca776" if v==10 else "#354658")
        d.text((x,200),str(v),font=S,fill="#9fb0c0",anchor="mb")
    for i,(name,a) in enumerate(r["summary"].items()):
        y=247+i*61
        d.text((42,y),name.capitalize(),font=B,fill="#edf4fa",anchor="lm")
        if i<count:
            v=100*a["median_reduction"];x=x0+(x1-x0)*v/40
            d.rounded_rectangle((x0,y-13,x,y+13),radius=4,fill="#68c8bb")
            d.text((x+10,y),f"{v:.1f}%",font=S,fill="#b9e6de",anchor="lm")
    d.text((42,613),"Gate passed: 23.5% median reduction across 180 non-upper traces.",font=B,fill="#a7dcd1")
    d.text((42,657),"Lower surplus final SOC explains the difference; not efficiency or bill savings.",font=S,fill="#e8b393")
    d.text((42,701),"Artificial demand envelopes, identical minimum final SOC, no hardware deployment.",font=S,fill="#9fb0c0")
    return im
draw(6).save(out/"r016-reserve.png")
frames=[]
with tempfile.TemporaryDirectory() as td:
    td=Path(td)
    for i in range(36):
        im=draw(min(6,1+i//5));frames.append(im);im.save(td/f"frame{i:03d}.png")
    frames[0].save(out/"r016-reserve.gif",save_all=True,append_images=frames[1:],duration=180,loop=0,optimize=True)
    subprocess.run(["ffmpeg","-v","error","-y","-framerate","6","-i",str(td/"frame%03d.png"),"-c:v","libx264","-pix_fmt","yuv420p",str(out/"r016-reserve.mp4")],check=True)
