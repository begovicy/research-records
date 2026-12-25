"""Render measured R008b counts from recorded experiment results."""
import json,subprocess,tempfile
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parent.parent
r=json.loads((ROOT/"studies/R008b-certified-vector-retrieval/results.json").read_text())
out=ROOT/"docs";out.mkdir(exist_ok=True)
def font(n,b=False):
    try:return ImageFont.truetype("arialbd.ttf" if b else "arial.ttf",n)
    except OSError:return ImageFont.load_default(size=n)
S=font(18);B=font(22,True);T=font(32,True)
methods=[("global4","Global 4-bit / 204 B","#869eb9"),("global5","Global 5-bit / 252 B","#64d0bc"),("block4","Block 4-bit / 248 B","#e9a078")]
def draw(count):
    im=Image.new("RGB",(1200,750),"#101925");d=ImageDraw.Draw(im)
    d.text((48,30),"R008b / VECTOR RETRIEVAL AUDIT",font=S,fill="#91a9bf")
    d.text((48,61),"More scalar bits beat residual metadata",font=T,fill="#edf4fa")
    d.text((48,112),"256 held-out queries | 7,680 real sensor windows | Lower is better",font=S,fill="#b8c6d5")
    x0,x1=340,1060
    for val in (0,250,500,750,1000):
        x=x0+(x1-x0)*val/1000
        d.line((x,190,x,646),fill="#354658")
        d.text((x,169),str(val),font=S,fill="#a6b9c9",anchor="mb")
    for i,k in enumerate(("10","100")):
        base=202+i*220
        d.text((48,base),"TOP "+k,font=B,fill="#edf4fa")
        for j,(m,label,c) in enumerate(methods):
            y=base+50+j*47;d.text((48,y),label,font=S,fill="#a6b9c9",anchor="lm")
            if i*3+j<count:
                v=r["stats"][k][m]["median_reads"];x=x0+(x1-x0)*v/1000
                d.rounded_rectangle((x0,y-13,x,y+13),radius=4,fill=c)
                d.text((x+9,y),f"{v:g}",font=S,fill="#edf4fa",anchor="lm")
    d.text((48,680),"HOLD: no missed rankings in tests, but no equal-budget advantage.",font=B,fill="#e8b393")
    d.text((48,719),"Counts of full-vector rereads, not elapsed time or disk I/O.",font=S,fill="#9fb0c0")
    return im
draw(6).save(out/"r008b-reads.png")
frames=[]
with tempfile.TemporaryDirectory() as td:
    td=Path(td)
    for i in range(36):
        im=draw(min(6,1+i//5));frames.append(im);im.save(td/f"frame{i:03d}.png")
    frames[0].save(out/"r008b-reads.gif",save_all=True,append_images=frames[1:],duration=180,loop=0,optimize=True)
    subprocess.run(["ffmpeg","-v","error","-y","-framerate","6","-i",str(td/"frame%03d.png"),"-c:v","libx264","-pix_fmt","yuv420p",str(out/"r008b-reads.mp4")],check=True)
