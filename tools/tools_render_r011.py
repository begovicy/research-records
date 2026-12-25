"""Render actual measured R011 MAE ratios."""
import json,subprocess,tempfile
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parent.parent
rows=json.loads((ROOT/"studies/R011-delayed-thermal-forecast/results.json").read_text())["rows"]
out=ROOT/"docs";out.mkdir(exist_ok=True)
def font(n,b=False):
    try:return ImageFont.truetype("arialbd.ttf" if b else "arial.ttf",n)
    except OSError:return ImageFont.load_default(size=n)
S=font(18);B=font(22,True);T=font(34,True)
def draw(count):
    im=Image.new("RGB",(1200,750),"#101925");d=ImageDraw.Draw(im)
    d.text((48,30),"R011 / DELAYED THERMAL FORECAST",font=S,fill="#91a9bf")
    d.text((48,60),"Residual correction failed its gate",font=T,fill="#edf4fa")
    d.text((48,111),"23,540 origins | Two real transformer series | Lower MAE ratio is better",font=S,fill="#b8c6d5")
    x0,x1=345,1040
    def xp(v):return x0+(x1-x0)*v/1.15
    for val in (0,.25,.5,.75,.95,1,1.15):
        x=xp(val)
        d.line((x,190,x,620),fill="#cfad6b" if val==.95 else "#8195a8" if val==1 else "#354658")
        d.text((x,168 if val!=.95 else 145),f"{val:g}",font=S,fill="#a7b9c9",anchor="mb")
    for i,r in enumerate(rows):
        y=233+i*100;d.text((48,y),f"{r['site']} / {r['horizon']}h",font=B,fill="#d0dce6",anchor="lm")
        d.text((48,y+28),"Ref: "+r["best_baseline"],font=S,fill="#9fb0c0",anchor="lm")
        if i<count:
            v=1-r["mae_reduction"];x=xp(v)
            d.rounded_rectangle((x0,y-15,x,y+15),radius=4,fill="#e9a078")
            d.text((x+9,y),f"{v:.3f}",font=S,fill="#edf4fa",anchor="lm")
    d.text((48,685),"HOLD: zero of four cases reached the 0.95 MAE ratio target.",font=B,fill="#e8b393")
    d.text((48,719),"Historical forecast experiment only; not a deployed equipment safety system.",font=S,fill="#9fb0c0")
    return im
draw(4).save(out/"r011-mae.png")
frames=[]
with tempfile.TemporaryDirectory() as td:
    td=Path(td)
    for i in range(36):
        im=draw(min(4,1+i//7));frames.append(im);im.save(td/f"frame{i:03d}.png")
    frames[0].save(out/"r011-mae.gif",save_all=True,append_images=frames[1:],duration=180,loop=0,optimize=True)
    subprocess.run(["ffmpeg","-v","error","-y","-framerate","6","-i",str(td/"frame%03d.png"),"-c:v","libx264","-pix_fmt","yuv420p",str(out/"r011-mae.mp4")],check=True)
