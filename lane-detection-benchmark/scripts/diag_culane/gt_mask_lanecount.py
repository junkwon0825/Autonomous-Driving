import sys, json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
ROOT=Path(sys.argv[1]); sys.path.insert(0,str(ROOT/"src"))
from lane_segmentation.culane import CATEGORIES, read_lines_file, lines_path
D=ROOT/"data"/"culane"
def f(e):
    g=len(read_lines_file(lines_path(D,e)))
    m=np.asarray(Image.open(D/"laneseg_label_w16_test"/(e.lstrip("/").rsplit(".",1)[0]+".png")))
    return g,len(set(np.unique(m).tolist())-{0})
out={}
for cat,name in CATEGORIES.items():
    ents=[l.split()[0] for l in (D/"list"/"test_split"/name).read_text(encoding="utf-8").splitlines() if l.strip()]
    with ThreadPoolExecutor(8) as p: r=list(p.map(f,ents))
    mism=[(e,a,b) for e,(a,b) in zip(ents,r) if a!=b]
    out[cat]={"n":len(ents),"gt_lanes":sum(a for a,_ in r),"mismatch":len(mism),"gt0_mask>0":sum(1 for _,a,b in mism if a==0),"ex":mism[:2]}
print(json.dumps(out,indent=1))
