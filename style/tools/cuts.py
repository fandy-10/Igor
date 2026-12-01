import json,sys,numpy as np
n=sys.argv[1]; F=json.load(open(f"work/{n}/frames.json"))
d=np.array([f.get("diff",0) for f in F]); hd=np.array([f.get("hist_d",0) for f in F])
pk=np.array([f.get("pc_peak",1) for f in F])
# adaptive: cut if diff > max(12, 3*median of local window) 
cuts=[]
for i in range(1,len(F)):
    lo=max(1,i-15); loc=np.median(d[lo:i+15])
    if (d[i]>max(10,3.0*loc) and hd[i]>0.25) or hd[i]>0.6:
        if not cuts or i-cuts[-1]>2: cuts.append(i)
print(n,len(F),"cuts:",len(cuts))
print(" ".join(f"{c}({c/30:.2f}s d{d[c]:.0f} h{hd[c]:.2f})" for c in cuts))
json.dump(cuts,open(f"work/{n}/cuts.json","w"))
