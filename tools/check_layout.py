"""Check local navigation, JSON records, Python syntax and the SVG banner.

No external requests, no third-party dependencies, no generated writes.
Run from any directory: python tools/check_layout.py
"""
import ast
import json
import re
from pathlib import Path
from urllib.parse import unquote
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parent.parent

def main():
    count={"python":0,"json":0,"links":0}
    broken=[]
    for folder in ("studies","docs","tools"):
        assert (ROOT/folder).is_dir(),folder
    paths=[p for p in ROOT.iterdir() if p.is_file()]
    for folder in ("studies","docs","tools"):
        paths.extend(p for p in (ROOT/folder).rglob("*") if p.is_file() and "__pycache__" not in p.parts and "_deps" not in p.parts and ".venv" not in p.parts)
    for p in paths:
        if p.suffix not in (".md",".py",".json"):continue
        text=p.read_text(encoding="utf-8-sig")
        if p.suffix==".py":
            ast.parse(text,filename=str(p));count["python"]+=1
        elif p.suffix==".json":
            json.loads(text);count["json"]+=1
        else:
            for match in re.finditer(r'\]\(([^)]+)\)|(?:src|href)="([^"]+)"',text):
                target=next(x for x in match.groups() if x)
                if target.startswith(("#","http:","https:","mailto:")):continue
                target=unquote(target.split("#")[0]);count["links"]+=1
                if not (p.parent/target).exists():
                    broken.append({"document":p.relative_to(ROOT).as_posix(),"target":target})
    ET.parse(ROOT/"docs/banner.svg")
    print(json.dumps({"verified":not broken,"checked":count,"broken_links":broken},indent=2))
    if broken:raise SystemExit(1)

if __name__=="__main__":main()
