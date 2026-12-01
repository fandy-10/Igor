import json,numpy as np
from PIL import Image
import sys
names=sys.argv[1:] or ["godspeed","yujiro","kamehameha","kaioken","gojo"]
def best_scale(a,b):
    h,w=a.shape; best=(1e9,1.0,0,0)
    A=Image.fromarray(a)
    for s in np.arange(0.94,1.0601,0.005):
        nw,nh=int(round(w*s)),int(round(h*s))
        R=np.asarray(A.resize((nw,nh),Image.BILINEAR),float)
        y0=(nh-h)//2; x0=(nw-w)//2
        if s>=1: R=R[y0:y0+h,x0:x0+w]
        else:
            P=np.zeros((h,w)); P[-y0:-y0+nh,-x0:-x0+nw]=R; R=P
        m=(slice(h//5,-h//5),slice(w//5,-w//5))
        for dy in (-4,-2,0,2,4):
            for dx in (-4,-2,0,2,4):
                e=np.mean(np.abs(np.roll(np.roll(R,dy,0),dx,1)[m]-b[m]))
                if e<best[0]: best=(e,s,dx,dy)
    return best
out={}
for n in names:
    G=np.load(f"work/{n}/gray.npy").astype(np.uint8); F=json.load(open(f"work/{n}/frames.json"))
    cuts=json.load(open(f"work/{n}/cuts.json")); mc=[]
    for c in cuts:
        if not mc or c-mc[-1]>6: mc.append(c)
    b=[0]+mc+[len(G)]
    res=[]
    for s,e in zip(b[:-1],b[1:]):
        s2,e2=s+8,e-3
        if e2-s2<16: continue
        for t in range(s2,e2-15,15):
            err,sc,dx,dy=best_scale(G[t],G[t+15])
            res.append((t,sc,dx,dy,err))
    r=np.array(res)
    sc=r[:,1]; 
    out[n]=dict(windows=len(r),push_in=float(np.mean(sc>1.0)),pull_out=float(np.mean(sc<1.0)),static=float(np.mean(sc==1.0)),
        mean_scale_per_half_s=float(sc.mean()),median_scale_in_when_in=float(np.median(sc[sc>1])) if (sc>1).any() else None,
        shift=float(np.mean((r[:,2]!=0)|(r[:,3]!=0))))
    print(n,out[n])
    # luma profile around cuts
    L=np.array([f["luma"] for f in F])
    prof=[]
    for c in mc:
        if c>10 and c+12<len(L):
            base=L[c-8:c-2].mean(); prof.append(L[c-3:c+10]-base)
    P=np.array(prof)
    print("  cut luma profile (frames -3..+9, delta vs pre-cut):",np.round(np.median(P,0),1).tolist())
    print("  share of cuts with flash (peak delta>15 in 0..3):",round(float(np.mean(P[:,3:7].max(1)>15)),2), " n=",len(P))
json.dump(out,open("work/cam.json","w"),indent=1)
