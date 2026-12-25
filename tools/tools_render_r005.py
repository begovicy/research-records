"""Render measured R005 CPU ratios from original raw timing results."""
import json,subprocess,tempfile
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parent.parent
rows=json.loads((ROOT/"studies/R005-structural-solver-audit/results.json").read_text())["rows"]
out=ROOT/"docs";out.mkdir(exist_ok=True)
def font(n,b=False):
    try:return ImageFont.truetype("arialbd.ttf" if b else "arial.ttf",n)
    except OSError:return ImageFont.load_default(size=n)
S=font(18);B=font(22,True);T=font(34,True)
def draw(count):
    im=Image.new("RGB",(1200,750),"#101925");d=ImageDraw.Draw(im)
    d.text((48,30),"R005 / CPU SOLVER AUDIT",font=S,fill="#91a9bf")
    d.text((48,60),"Condition screening did not accelerate solves",font=T,fill="#edf4fa")
    d.text((48,111),"180 timed solves | 9 synthetic systems | Median of five repetitions",font=S,fill="#b8c6d5")
    x0,x1=320,1050
    def xp(v):return x0+(x1-x0)*v/1.25
    for val in (0,.25,.5,.75,1,1.2):
        x=xp(val);col="#d0a96d" if val==1.2 else "#647c91" if val==1 else "#2b3c4e"
        d.line((x,180,x,653),fill=col,width=2 if val in (1,1.2) else 1)
        d.text((x,164),f"{val:.2f}x",font=S,fill=col,anchor="mb")
    for i,row in enumerate(rows):
        y=204+i*49
        d.text((48,y),f"{row['grid']}x{row['grid']}  /  {row['regime']}",font=S,fill="#d0dce6",anchor="lm")
        if i<count:
            v=row["speedup"]
            d.rounded_rectangle((x0,y-13,xp(v),y+13),radius=4,fill="#eaa07b")
            d.text((xp(v)+10,y),f"{v:.3f}x",font=S,fill="#edf4fa",anchor="lm")
    d.text((48,687),"HOLD: target >=1.20x; all candidate accuracy checks passed.",font=B,fill="#e8b393")
    d.text((48,721),"CPU only. No real structural matrices, GPU speedup, or power measurement.",font=S,fill="#9fb0c0")
    return im
draw(9).save(out/"r005-speed.png")
frames=[]
with tempfile.TemporaryDirectory() as td:
    td=Path(td)
    for i in range(36):
        im=draw(min(9,1+i//3));frames.append(im);im.save(td/f"frame{i:03d}.png")
    frames[0].save(out/"r005-speed.gif",save_all=True,append_images=frames[1:],duration=180,loop=0,optimize=True)
    subprocess.run(["ffmpeg","-v","error","-y","-framerate","6","-i",str(td/"frame%03d.png"),"-c:v","libx264","-pix_fmt","yuv420p",str(out/"r005-speed.mp4")],check=True)
