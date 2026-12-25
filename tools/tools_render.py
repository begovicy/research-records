"""Render recorded phase sensitivity; no simulated performance data."""
from pathlib import Path
import json,subprocess,tempfile
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parent.parent
r=json.loads((ROOT/"studies/R002/phase_audit.json").read_text(encoding="utf-8"))["cases"]
def font(n,b=False):
    for p in (Path("C:/Windows/Fonts/"+("segoeuib.ttf" if b else "segoeui.ttf")),Path("/usr/share/fonts/truetype/dejavu/"+("DejaVuSans-Bold.ttf" if b else "DejaVuSans.ttf"))):
        if p.exists():return ImageFont.truetype(str(p),n)
    return ImageFont.load_default()
def frame(progress):
    im=Image.new("RGB",(1440,900),"#0e1822");g=ImageDraw.Draw(im)
    def tx(x,y,s,n=22,c="#e5eef4",b=False):g.text((x,y),str(s),font=font(n,b),fill=c)
    tx(48,30,"BEGOVIC / R002-A / NEGATIVE RESULT",20,"#7bdfca",True)
    tx(48,75,"Does the baseline phase matter?",45,b=True)
    tx(48,145,"12 stations / 744 short episodes / chronological historical replay",25,"#a8bcc8")
    x0,x1=330,1330
    for k in range(0,101,20):
        x=x0+(x1-x0)*k/100
        g.line((x,245,x,690),fill="#334955",width=1)
        tx(x-15,704,f"{k}%",17,"#a8bcc8")
    for i,(budget,v) in enumerate(r.items()):
        y=300+i*160
        tx(48,y-20,f"K = {budget}",27,b=True)
        tx(48,y+20,f"{v['schedules']} schedules",19,"#a8bcc8")
        a,b,m,c=[v[k] for k in ("short_recall_min","short_recall_max","phase_expected_short_recall","candidate_short_recall")]
        for j,z in enumerate(v["rows"][:max(1,int(progress*len(v["rows"])))]):
            x=x0+(x1-x0)*z["short_recall"];yy=y-20+(j%9)*5
            g.ellipse((x-2,yy-2,x+2,yy+2),fill="#597787")
        g.line((x0+(x1-x0)*a,y+32,x0+(x1-x0)*b,y+32),fill="#9ec5da",width=5)
        x=x0+(x1-x0)*m;g.rectangle((x-4,y+24,x+4,y+40),fill="#7bdfca")
        x=x0+(x1-x0)*c;g.polygon([(x,y-50),(x-9,y-65),(x+9,y-65)],fill="#efba84")
        tx(1030,y-62,f"Periodic {m*100:.2f}% | candidate {c*100:.2f}%",17,"#b7cbd5")
    tx(48,770,"Teal: mean over all phases / orange: frozen candidate / line: full measured range",21,"#a8bcc8")
    tx(48,820,"Post-hoc descriptive audit. No new held-out dataset. Publication gate remains failed.",22,"#efba84",True)
    return im
with tempfile.TemporaryDirectory() as td:
    for i in range(48):frame((i+1)/48).save(Path(td)/f"{i:04d}.png")
    frame(1).save(ROOT/"docs/phase-robustness.png")
    base=["ffmpeg","-hide_banner","-loglevel","error","-y","-framerate","8","-i",str(Path(td)/"%04d.png")]
    subprocess.run(base+["-vf","scale=1200:-2","-c:v","libx264","-pix_fmt","yuv420p",str(ROOT/"docs/phase-robustness.mp4")],check=True)
    subprocess.run(base+["-filter_complex","scale=960:-2,split[a][b];[a]palettegen[p];[b][p]paletteuse","-loop","0",str(ROOT/"docs/phase-robustness.gif")],check=True)
