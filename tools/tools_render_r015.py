import json,subprocess,tempfile
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parent.parent
r=json.loads((ROOT/"studies/R015-native-storage-validation/results.json").read_text())
out=ROOT/"docs"
def font(n,b=False):
    try:return ImageFont.truetype("arialbd.ttf" if b else "arial.ttf",n)
    except OSError:return ImageFont.load_default(size=n)
S=font(19);B=font(23,True);T=font(30,True)
def draw(count):
    im=Image.new("RGB",(1200,750),"#101925");d=ImageDraw.Draw(im)
    d.text((44,28),"R015 / INDEPENDENT STORAGE SOLVER VALIDATION",font=S,fill="#91a9bf")
    d.text((44,60),"Native code overturns the earlier speed advantage",font=T,fill="#edf4fa")
    d.text((44,112),"36 cases | 540 timed calls | 108 audited schedules",font=S,fill="#b8c6d5")
    d.text((44,166),"Median fastest-reference / NumPy runtime",font=B,fill="#edf4fa")
    x0,x1=300,1080
    for v in (0,.25,.5,.75,1):
        x=x0+(x1-x0)*v
        d.line((x,234,x,530),fill="#c9ad77" if v==1 else "#354658")
        d.text((x,216),f"{v:g}x",font=S,fill="#9fb0c0",anchor="mb")
    for i,(h,a) in enumerate(r["summaries"].items()):
        y=278+i*94
        d.text((44,y),h+" hours",font=B,fill="#edf4fa",anchor="lm")
        if i<count:
            v=a["median_speed_ratio"];x=x0+(x1-x0)*v
            d.rounded_rectangle((x0,y-15,x,y+15),radius=5,fill="#e8a479")
            d.text((x+13,y),f"{v:.4f}x",font=B,fill="#e8a479",anchor="lm")
    d.text((44,566),"Parity = 1.0x. Ratios below 1 indicate NumPy is slower.",font=S,fill="#b8c6d5")
    d.text((44,620),"Accuracy verified; advancement gate failed.",font=B,fill="#e8b393")
    d.text((44,669),"Maximum LP objective difference: "+f"{r['max_objective_error_kw']:.3e} kW",font=S,fill="#8fcabb")
    d.text((44,711),"One household, offline model, one workstation. No real-world battery benefit claimed.",font=S,fill="#9fb0c0")
    return im
draw(3).save(out/"r015-native.png")
frames=[]
with tempfile.TemporaryDirectory() as td:
    td=Path(td)
    for i in range(36):
        im=draw(min(3,1+i//9));frames.append(im);im.save(td/f"frame{i:03d}.png")
    frames[0].save(out/"r015-native.gif",save_all=True,append_images=frames[1:],duration=180,loop=0,optimize=True)
    subprocess.run(["ffmpeg","-v","error","-y","-framerate","6","-i",str(td/"frame%03d.png"),"-c:v","libx264","-pix_fmt","yuv420p",str(out/"r015-native.mp4")],check=True)
