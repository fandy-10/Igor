"""Per-frame analysis at 30 fps: light, contrast, shadows, color, motion, cuts.
Usage: python analyze.py <video> <outdir>
Writes frames.json (per-frame metrics) and a raw npy of 135x240 grayscale frames.
"""
import json, subprocess, sys
import numpy as np

W, H = 270, 480
video, out = sys.argv[1], sys.argv[2]
cmd = ["ffmpeg", "-v", "error", "-i", video, "-vf", f"fps=30,scale={W}:{H}:flags=area",
       "-pix_fmt", "rgb24", "-f", "rawvideo", "-"]
p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
fs = W * H * 3

def luma(rgb):
    return 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]

def hsv_sat(rgb):
    mx = rgb.max(-1); mn = rgb.min(-1)
    return np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)

def hue(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx = rgb.max(-1); mn = rgb.min(-1); d = mx - mn + 1e-6
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4))
    return h * 60

def phase_shift(a, b):
    A = np.fft.fft2(a); B = np.fft.fft2(b)
    R = A * np.conj(B); R /= np.abs(R) + 1e-9
    r = np.fft.ifft2(R).real
    y, x = np.unravel_index(np.argmax(r), r.shape)
    if y > a.shape[0] // 2: y -= a.shape[0]
    if x > a.shape[1] // 2: x -= a.shape[1]
    return float(x), float(y), float(r.max())

def zoom_est(prev, cur):
    # radial scale estimate: compare centre crop of cur with scaled prev (nearest neighbour sampling)
    h, w = prev.shape
    yy, xx = np.mgrid[0:h, 0:w]
    cy, cx = h / 2, w / 2
    best, bs = 1e18, 1.0
    m = (slice(h // 6, -h // 6), slice(w // 6, -w // 6))
    for s in (0.96, 0.97, 0.98, 0.99, 0.995, 1.0, 1.005, 1.01, 1.02, 1.03, 1.04):
        sy = np.clip(((yy - cy) / s + cy).astype(int), 0, h - 1)
        sx = np.clip(((xx - cx) / s + cx).astype(int), 0, w - 1)
        warped = prev[sy, sx]
        e = np.mean(np.abs(warped[m] - cur[m]))
        if e < best: best, bs = e, s
    return bs, best

frames = []
grays = []
prev_g = None; prev_hist = None; prev_small = None
i = 0
win = np.outer(np.hanning(H // 2), np.hanning(W // 2))
while True:
    buf = p.stdout.read(fs)
    if len(buf) < fs: break
    rgb = np.frombuffer(buf, np.uint8).reshape(H, W, 3).astype(np.float32)
    y = luma(rgb)
    sat = hsv_sat(rgb)
    hh = hue(rgb)
    small = y[::2, ::2]
    grays.append(small.astype(np.uint8))
    hist = np.histogram(y, bins=32, range=(0, 256))[0].astype(np.float32); hist /= hist.sum()
    # regions
    t, b = y[: H // 10], y[-H // 10:]
    c = y[H // 4: 3 * H // 4, W // 4: 3 * W // 4]
    edge = np.concatenate([y[:, : W // 10].ravel(), y[:, -W // 10:].ravel(), t.ravel(), b.ravel()])
    # colourful pixels hue histogram (12 bins, sat>0.35 and luma>40)
    msk = (sat > 0.35) & (y > 40)
    hue_hist = np.histogram(hh[msk], bins=12, range=(0, 360))[0].tolist() if msk.any() else [0] * 12
    # high frequency (grain/sharpness)
    lap = np.abs(4 * y[1:-1, 1:-1] - y[:-2, 1:-1] - y[2:, 1:-1] - y[1:-1, :-2] - y[1:-1, 2:])
    rec = dict(
        i=i, t=round(i / 30, 3),
        luma=float(y.mean()), luma_std=float(y.std()),
        p1=float(np.percentile(y, 1)), p5=float(np.percentile(y, 5)), p50=float(np.median(y)),
        p95=float(np.percentile(y, 95)), p99=float(np.percentile(y, 99)),
        crush=float((y < 16).mean()), dark=float((y < 40).mean()), clip=float((y > 245).mean()),
        sat=float(sat.mean()), sat_col=float(sat[y > 30].mean()) if (y > 30).any() else 0.0,
        rgb=[float(v) for v in rgb.reshape(-1, 3).mean(0)],
        shadow_rgb=[float(v) for v in rgb[y < 50].mean(0)] if (y < 50).sum() > 50 else None,
        high_rgb=[float(v) for v in rgb[y > 180].mean(0)] if (y > 180).sum() > 50 else None,
        center=float(c.mean()), edge=float(edge.mean()),
        top=float(t.mean()), bottom=float(b.mean()),
        hue_hist=hue_hist, colorful=float(msk.mean()),
        lap=float(lap.mean()),
    )
    if prev_g is not None:
        rec["diff"] = float(np.abs(y - prev_g).mean())
        rec["hist_d"] = float(np.abs(hist - prev_hist).sum())
        a = (prev_small - prev_small.mean()) * win; bb = (small - small.mean()) * win
        dx, dy, pk = phase_shift(bb, a)
        rec["dx"], rec["dy"], rec["pc_peak"] = dx * 4, dy * 4, pk  # in 1080-wide pixels
        z, ze = zoom_est(prev_small, small)
        rec["zoom"], rec["zoom_err"] = z, float(ze)
    frames.append(rec)
    prev_g = y; prev_hist = hist; prev_small = small
    i += 1
p.wait()
json.dump(frames, open(f"{out}/frames.json", "w"))
np.save(f"{out}/gray.npy", np.stack(grays))
print(video, i, "frames")
