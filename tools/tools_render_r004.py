"""Render the actual R004 median errors. Requires Pillow and FFmpeg on PATH."""
import json, math, subprocess, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parent.parent
r=json.loads((ROOT/"studies/R004-predictive-compression-audit/results.json").read_text())
out=ROOT/"docs"
out.mkdir(exist_ok=True)
W,H=1200,750
def font(n,bold=False):
    for name in (("arialbd.ttf","DejaVuSans-Bold.ttf") if bold else ("arial.ttf","DejaVuSans.ttf")):
        try:return ImageFont.truetype(name,n)
        except OSError:pass
    return ImageFont.load_default(size=n)
F=font(18);SM=font(15);B=font(22,True);T=font(33,True)
methods=[("signed_greedy","Signed greedy","#f39b71"),("uniform10","Uniform 10-bit","#92acc7"),("predict_copy","Previous-state predictor","#a3cfbd"),("predict_physics","Physics predictor","#49d9b7")]
X0,X1=345,985
def xp(value):
    return X0+(math.log10(value)+4)/4*(X1-X0)
def draw(progress):
    im=Image.new("RGB",(W,H),"#101925");d=ImageDraw.Draw(im)
    d.text((45,35),"R004  /  CHECKPOINT COMPRESSION",font=SM,fill="#93a8bb")
    d.text((45,62),"Stronger baselines overturn R003",font=T,fill="#eff5fa")
    d.text((45,110),"72 synthetic diffusion cases  |  Equal/sub-budget serialized streams  |  Lower is better",font=F,fill="#b7c5d3")
    d.text((X0,152),"Median relative gradient error (%) ? logarithmic axis",font=F,fill="#d9e5ec")
    for j in range(5):
        x=X0+j*(X1-X0)/4
        d.line((x,185,x,644),fill="#354658",width=1)
        d.text((x,665),["0.0001","0.001","0.01","0.1","1"][j],font=SM,fill="#9fb0bf",anchor="mt")
    for i,(family,s) in enumerate(r["stats"].items()):
        base=190+i*150
        d.text((45,base),family.upper(),font=B,fill="#e4eaf1")
        for j,(m,label,col) in enumerate(methods):
            y=base+37+j*25
            d.text((62,y),label,font=SM,fill="#a7b5c3",anchor="lm")
            if progress>=j+1:
                v=100*s[m]["median"];x=xp(v)
                d.ellipse((x-5,y-5,x+5,y+5),fill=col)
                d.text((X1+30,y),f"{v:.6f}%",font=SM,fill=col,anchor="lm")
    d.line((45,695,1155,695),fill="#354658")
    d.text((45,712),"HOLD ? no claimed new technology. Not a runtime, RAM or energy benchmark.",font=SM,fill="#e2b69a")
    return im
final=draw(4);final.save(out/"r004-comparison.png")
frames=[]
with tempfile.TemporaryDirectory() as td:
    t=Path(td)
    for i in range(48):
        n=min(4,1+i//8)
        im=draw(n)
        im.save(t/f"frame{i:03d}.png");frames.append(im)
    frames[0].save(out/"r004-comparison.gif",save_all=True,append_images=frames[1:],duration=160,loop=0,optimize=True)
    subprocess.run(["ffmpeg","-v","error","-y","-framerate","6.25","-i",str(t/"frame%03d.png"),"-c:v","libx264","-pix_fmt","yuv420p",str(out/"r004-comparison.mp4")],check=True)
print("PNG/GIF/MP4 rendered from measured data.")
