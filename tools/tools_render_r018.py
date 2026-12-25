"""Render archived R018 results."""
import json,subprocess,tempfile
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parent.parent
r=json.loads((ROOT/"studies/R018-australian-demand-calibration/results.json").read_text())
out=ROOT/"docs"
def font(n,b=False):
    try:return ImageFont.truetype("arialbd.ttf" if b else "arial.ttf",n)
    except OSError:return ImageFont.load_default(size=n)
S=font(18);B=font(22,True);T=font(30,True)
def draw(count):
    im=Image.new("RGB",(1200,750),"#101925");d=ImageDraw.Draw(im)
    d.text((42,28),"R018 / REGIONAL DEMAND CALIBRATION",font=S,fill="#91a9bf")
    d.text((42,61),"Dynamic scaling does not beat the fixed reference",font=T,fill="#edf4fa")
    d.text((42,110),"5 regions | 6,018 test days | 2,022,048 verified half-hour bounds",font=S,fill="#b8c6d5")
    d.text((42,160),"Joint-day coverage (%)",font=B,fill="#edf4fa")
    d.text((810,160),"Normalized margin",font=B,fill="#edf4fa")
    x0,x1=285,760
    for v in (0,25,50,75,100):
        x=x0+(x1-x0)*v/100
        d.line((x,216,x,602),fill="#354658");d.text((x,198),str(v),font=S,fill="#9fb0c0",anchor="mb")
    d.line((x0+(x1-x0)*.895,216,x0+(x1-x0)*.895,602),fill="#c9ad77",width=2)
    for i,(name,s) in enumerate(r["summary"].items()):
        y=240+i*54
        d.text((42,y),name.replace("_"," "),font=B,fill="#edf4fa",anchor="lm")
        if i<count:
            v=100*s["joint_coverage"];x=x0+(x1-x0)*v/100
            col="#e4a27d" if name=="feedback_dynamic" else ("#68c8bb" if s["eligible"] else "#719db5")
            d.rounded_rectangle((x0,y-12,x,y+12),radius=4,fill=col)
            d.text((x-8,y),f"{v:.2f}%",font=S,fill="#101925",anchor="rm")
            m=s["margin"];d.rectangle((810,y-12,810+215*m/.30,y+12),fill=col)
            d.text((1040,y),f"{m:.3f}",font=S,fill="#edf4fa",anchor="lm")
    d.text((42,625),"HOLD: eligible candidate uses 17.13% more margin than best reference.",font=B,fill="#e8b393")
    d.text((42,671),"Coverage thresholds include worst-region and rolling-window performance.",font=S,fill="#9fb0c0")
    d.text((42,711),"Historical regional demand, dimensionless margin; no dispatch or cost-saving claim.",font=S,fill="#9fb0c0")
    return im
draw(7).save(out/"r018-calibration.png")
frames=[]
with tempfile.TemporaryDirectory() as td:
    td=Path(td)
    for i in range(36):
        im=draw(min(7,1+i//5));frames.append(im);im.save(td/f"frame{i:03d}.png")
    frames[0].save(out/"r018-calibration.gif",save_all=True,append_images=frames[1:],duration=180,loop=0,optimize=True)
    subprocess.run(["ffmpeg","-v","error","-y","-framerate","6","-i",str(td/"frame%03d.png"),"-c:v","libx264","-pix_fmt","yuv420p",str(out/"r018-calibration.mp4")],check=True)
