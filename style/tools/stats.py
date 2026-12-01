import json,numpy as np,sys
import sys
names=sys.argv[1:] or ["godspeed","yujiro","kamehameha","kaioken","gojo"]
allr={}
for n in names:
    F=json.load(open(f"work/{n}/frames.json")); cuts=json.load(open(f"work/{n}/cuts.json"))
    a=lambda k:np.array([f.get(k,np.nan) for f in F],float)
    L=a("luma");sd=a("luma_std");p1=a("p1");p5=a("p5");p50=a("p50");p95=a("p95");p99=a("p99")
    cr=a("crush");dk=a("dark");cl=a("clip");sat=a("sat_col");ce=a("center");ed=a("edge");top=a("top");bot=a("bottom")
    dx=a("dx");dy=a("dy");z=a("zoom");pk=a("pc_peak");lap=a("lap");diff=a("diff")
    rgb=np.array([f["rgb"] for f in F]); sh=np.array([f["shadow_rgb"] for f in F if f["shadow_rgb"]]); hi=np.array([f["high_rgb"] for f in F if f["high_rgb"]])
    # flash frames: luma jump > 25 above local median
    med=np.array([np.median(L[max(0,i-15):i+15]) for i in range(len(L))])
    flash=np.where(L-med>20)[0]
    # shot lengths using "major" cuts (merge within 6 frames)
    mc=[];
    for c in cuts:
        if not mc or c-mc[-1]>6: mc.append(c)
    b=[0]+mc+[len(F)]; sl=np.diff(b)/30
    hue=np.array([f["hue_hist"] for f in F]).sum(0); hue=hue/hue.sum()
    zr=z[1:]; 
    r=dict(frames=len(F),dur=len(F)/30,
      luma_mean=np.nanmean(L),luma_med=np.nanmedian(L),luma_p10=np.percentile(L,10),luma_p90=np.percentile(L,90),
      contrast_std=np.nanmean(sd),p1=np.nanmean(p1),p5=np.nanmean(p5),p50=np.nanmean(p50),p95=np.nanmean(p95),p99=np.nanmean(p99),
      crush_lt16=np.nanmean(cr),dark_lt40=np.nanmean(dk),clip_gt245=np.nanmean(cl),
      sat=np.nanmean(sat),vignette_center_minus_edge=np.nanmean(ce-ed),top=np.nanmean(top),bottom=np.nanmean(bot),
      rgb=rgb.mean(0).round(1).tolist(),shadow_rgb=sh.mean(0).round(1).tolist(),high_rgb=hi.mean(0).round(1).tolist(),
      lap=np.nanmean(lap),
      shots=len(sl),shot_mean=sl.mean(),shot_med=np.median(sl),shot_min=sl.min(),shot_max=sl.max(),cuts_per_min=len(mc)/(len(F)/30)*60,
      flash_frames=len(flash),
      hue12=(hue*100).round(1).tolist())
    # camera motion within shots (exclude +-4 frames around cuts and low-peak)
    mask=np.ones(len(F),bool); mask[0]=False
    for c in mc:
        mask[max(0,c-4):c+8]=False
    mask&=~np.isin(np.arange(len(F)),flash)
    zz=z[mask]; dxx=dx[mask]; dyy=dy[mask]
    r.update(zoom_frac_in=np.mean(zz>1.0),zoom_frac_out=np.mean(zz<1.0),zoom_frac_static=np.mean(zz==1.0),
             pan_abs_dx_mean=np.mean(np.abs(dxx)),pan_abs_dy_mean=np.mean(np.abs(dyy)),pan_frac_moving=np.mean((np.abs(dxx)+np.abs(dyy))>0),
             diff_mean_inshot=np.nanmean(diff[mask]))
    allr[n]=r
    print("==",n); 
    for k,v in r.items(): print(f"  {k}: {np.round(v,3) if isinstance(v,float) else v}")
json.dump(allr,open("work/stats.json","w"),default=float,indent=1)
