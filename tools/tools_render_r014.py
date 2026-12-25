"""Render measured storage-cap solver benchmark metrics."""
import json,subprocess,tempfile
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parent.parent
r=json.loads((ROOT/"studies/R014-storage-cap-certificate/results.json").read_text())
out=ROOT/"docs";out.mkdir(exist_ok=True)
def font(n,b=False):
    try:return ImageFont.truetype("arialbd.ttf" if b else "arial.ttf",n)
    except OSError:return ImageFont.load_default(size=n)
S=font(18);B=font(23,True);T=font(35,True)
def draw(count):
    im=Image.new("RGB",(1200,750),"#101925");d=ImageDraw.Draw(im)
    d.text((48,28),"R014 / OFFLINE STORAGE OPTIMIZATION",font=S,fill="#91a9bf")
    d.text((48,65),"A faster restricted-model peak-cap calculation",font=T,fill="#edf4fa")
    d.text((48,122),"72 cases | 648 timed calls | 6 measured grid-import series",font=S,fill="#b8c6d5")
    d.text((48,172),"Median speed ratio vs fastest tested reference",font=B,fill="#e3edf5")
    x0,x1=300,1090
    for v in (0,1,2,3,4,5):
        x=x0+(x1-x0)*v/5
        d.line((x,237,x,525),fill="#c6a46b" if v==1 else "#354658",width=2 if v==1 else 1)
        d.text((x,216),f"{v}x",font=S,fill="#9fb0c0",anchor="mb")
    for i,(h,s) in enumerate(r["summaries"].items()):
        y=285+100*i;d.text((48,y),f"{h} hours",font=B,fill="#d9e4ee",anchor="lm")
        if i<count:
            v=s["median_ratio"];x=x0+(x1-x0)*v/5
            d.rounded_rectangle((x0,y-16,x,y+16),radius=5,fill="#65ccbb" if v>=1 else "#8da5bb")
            d.text((x+12,y),f"{v:.2f}x",font=B,fill="#edf4fa",anchor="lm")
    d.text((48,570),f"168/720 h pooled median: {r['long_median_ratio']:.2f}x",font=B,fill="#65ccbb")
    d.text((48,614),f"Maximum LP objective difference: {r['max_objective_error_kw']:.3e} kW",font=B,fill="#dce8f2")
    d.text((48,685),"Gate passed / independent validation is the next step.",font=B,fill="#65ccbb")
    d.text((48,719),"Offline modeled battery; one CPU setup, not a novelty or deployment claim.",font=S,fill="#9fb0c0")
    return im
draw(3).save(out/"r014-storage-cap.png")
frames=[]
with tempfile.TemporaryDirectory() as td:
    td=Path(td)
    for i in range(36):
        im=draw(min(3,1+i//8));frames.append(im);im.save(td/f"frame{i:03d}.png")
    frames[0].save(out/"r014-storage-cap.gif",save_all=True,append_images=frames[1:],duration=167,loop=0,optimize=True)
    subprocess.run(["ffmpeg","-v","error","-y","-framerate","6","-i",str(td/"frame%03d.png"),"-c:v","libx264","-pix_fmt","yuv420p",str(out/"r014-storage-cap.mp4")],check=True)
