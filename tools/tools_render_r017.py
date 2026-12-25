"""Render recorded R017 metrics; not a forecast or simulation generator."""
import json,subprocess,tempfile
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parent.parent
r=json.loads((ROOT/"studies/R017-day-ahead-envelope/results.json").read_text())
out=ROOT/"docs"
def font(n,b=False):
    try:return ImageFont.truetype("arialbd.ttf" if b else "arial.ttf",n)
    except OSError:return ImageFont.load_default(size=n)
S=font(18);B=font(22,True);T=font(30,True)
def draw(count):
    im=Image.new("RGB",(1200,750),"#101925");d=ImageDraw.Draw(im)
    d.text((42,28),"R017 / DAY-AHEAD DEMAND ENVELOPES",font=S,fill="#91a9bf")
    d.text((42,61),"Rolling calibration improves coverage, but misses gate",font=T,fill="#edf4fa")
    d.text((42,112),"6 households | 1,019 test days | 6,114 forecasts",font=S,fill="#b8c6d5")
    d.text((42,160),"Full-day coverage (%)",font=B,fill="#edf4fa")
    d.text((820,160),"Excess cap (kW)",font=B,fill="#edf4fa")
    x0,x1=280,760
    for val in (0,25,50,75,90,100):
        x=x0+(x1-x0)*val/100
        d.line((x,220,x,582),fill="#c9ad77" if val==90 else "#354658")
        d.text((x,201),str(val),font=S,fill="#9fb0c0",anchor="mb")
    for i,(name,s) in enumerate(r["summary"].items()):
        y=247+i*61;d.text((42,y),name.replace("_"," "),font=B,fill="#edf4fa",anchor="lm")
        if i<count:
            val=100*s["joint_coverage"];x=x0+(x1-x0)*val/100
            d.rounded_rectangle((x0,y-13,x,y+13),radius=4,fill="#e4a27d" if name=="rolling_scaled" else "#719db5")
            d.text((x-8,y),f"{val:.1f}%",font=S,fill="#101925",anchor="rm")
            v=s["mean_positive_cap_excess_kw"]
            d.rectangle((820,y-12,820+150*v/2,y+12),fill="#719db5")
            d.text((985,y),f"{v:.3f}",font=S,fill="#edf4fa",anchor="lm")
    d.text((42,620),"HOLD: no method reached all coverage and cap adequacy thresholds.",font=B,fill="#e8b393")
    d.text((42,667),"Historical grid import; retrospective offline cap reference, not a field controller.",font=S,fill="#9fb0c0")
    d.text((42,709),"42 independent LP spot checks passed. No energy or novelty claim.",font=S,fill="#9fb0c0")
    return im
draw(6).save(out/"r017-envelope.png")
frames=[]
with tempfile.TemporaryDirectory() as td:
    td=Path(td)
    for i in range(36):
        im=draw(min(6,1+i//5));frames.append(im);im.save(td/f"frame{i:03d}.png")
    frames[0].save(out/"r017-envelope.gif",save_all=True,append_images=frames[1:],duration=180,loop=0,optimize=True)
    subprocess.run(["ffmpeg","-v","error","-y","-framerate","6","-i",str(td/"frame%03d.png"),"-c:v","libx264","-pix_fmt","yuv420p",str(out/"r017-envelope.mp4")],check=True)
