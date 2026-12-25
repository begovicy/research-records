"""Render the actual R010 pilot outcome counts."""
import json,subprocess,tempfile
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parent.parent
r=json.loads((ROOT/"studies/R010-arithmetic-verification/progress.json").read_text())
out=ROOT/"docs";out.mkdir(exist_ok=True)
def font(n,b=False):
    try:return ImageFont.truetype("arialbd.ttf" if b else "arial.ttf",n)
    except OSError:return ImageFont.load_default(size=n)
S=font(18);B=font(23,True);T=font(33,True)
labels={"first_draw":"First draw","first_parseable":"First parseable","agreement":"Two-draw agreement","arithmetic":"Arithmetic-consistent"}
colors={"correct":"#63cbb7","wrong":"#eb9b79","abstain":"#7c91aa"}
def draw(count):
    im=Image.new("RGB",(1200,750),"#101925");d=ImageDraw.Draw(im)
    d.text((48,32),"R010 / LOCAL MODEL ARITHMETIC AUDIT",font=S,fill="#91a9bf")
    d.text((48,64),"Valid calculations can still yield wrong answers",font=T,fill="#edf4fa")
    d.text((48,120),"8 fixed GSM8K cases | 16 draws | Independent offline check",font=S,fill="#b8c6d5")
    for i,(k,c) in enumerate(colors.items()):
        x=48+220*i;d.rounded_rectangle((x,174,x+23,197),radius=4,fill=c)
        d.text((x+34,185),k.capitalize(),font=S,fill="#d4e1ec",anchor="lm")
    for i,(m,v) in enumerate(r["methods"].items()):
        y=255+90*i;d.text((48,y),labels[m],font=B,fill="#d9e4ee",anchor="lm")
        if i<count:
            x=325
            for k,c in colors.items():
                n=v[k]
                if n:
                    w=94*n;d.rectangle((x,y-18,x+w-2,y+18),fill=c)
                    d.text((x+w/2,y),str(n),font=B,fill="#101925",anchor="mm")
                    x+=w
    d.text((48,641),"HOLD / No increase in correct answers over first draw.",font=B,fill="#eb9b79")
    d.text((48,693),"4 of 10 arithmetic-consistent draws were wrong. Small pilot; no generalization.",font=S,fill="#b8c6d5")
    return im
draw(4).save(out/"r010-selection.png")
frames=[]
with tempfile.TemporaryDirectory() as td:
    td=Path(td)
    for i in range(36):
        im=draw(min(4,1+i//6));frames.append(im);im.save(td/f"frame{i:03d}.png")
    frames[0].save(out/"r010-selection.gif",save_all=True,append_images=frames[1:],duration=167,loop=0,optimize=True)
    subprocess.run(["ffmpeg","-v","error","-y","-framerate","6","-i",str(td/"frame%03d.png"),"-c:v","libx264","-pix_fmt","yuv420p",str(out/"r010-selection.mp4")],check=True)
