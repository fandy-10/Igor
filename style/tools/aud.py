import numpy as np,json
import sys
for n in (sys.argv[1:] or ["godspeed","yujiro","kamehameha","kaioken","gojo"]):
    a=np.fromfile(f"work/{n}/a.raw",np.int16).astype(float)/32768
    hop=8000//30; fr=len(a)//hop
    e=np.array([np.sqrt(np.mean(a[i*hop:(i+1)*hop]**2)+1e-12) for i in range(fr)])
    db=20*np.log10(e+1e-9)
    # high-band energy (transients) via diff
    d=np.abs(np.diff(a)); hb=np.array([d[i*hop:(i+1)*hop].mean() for i in range(fr)])
    cuts=json.load(open(f"work/{n}/cuts.json")); mc=[]
    for c in cuts:
        if not mc or c-mc[-1]>6: mc.append(c)
    on=[]; 
    for c in mc:
        if 6<c<fr-6: on.append(hb[c-1:c+3].max()/np.median(hb[c-15:c-3]))
    rnd=np.random.default_rng(0).integers(20,fr-20,300)
    base=[hb[c-1:c+3].max()/np.median(hb[c-15:c-3]) for c in rnd]
    sil=np.mean(db<-45)
    print(n,"rms_db_med",round(np.median(db),1),"p10",round(np.percentile(db,10),1),"silent_frac",round(sil,3),
          "| transient ratio at cuts med",round(np.median(on),2),"vs random",round(np.median(base),2))
