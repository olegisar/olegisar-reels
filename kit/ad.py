import sys, os, subprocess, math
import numpy as np
from PIL import Image, ImageDraw
import reel as R
from reel import F, text_img, tight, stack, put, ease, W, H, FPS, TURQ, WHITE, SOFT, DIM, X, GLOW, GLOW_C, header, isotipo

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out_ad"); os.makedirs(OUT, exist_ok=True)

# ---------- network background (continuous across cuts) ----------
_r = np.random.default_rng(5)
NN = 34
NX, NY = _r.uniform(-60, W + 60, NN), _r.uniform(150, H - 150, NN)
NA, NP = _r.uniform(20, 55, NN), _r.uniform(0, 6.28, NN)
NS = _r.uniform(0.15, 0.35, NN)
def net_base(t):
    T = R.CUR_T0 + t
    fr = R.base(t)
    xs = NX + NA * np.sin(T * NS + NP); ys = NY + NA * np.cos(T * NS * 0.8 + NP)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for i in range(NN):
        for j in range(i + 1, NN):
            dd = math.hypot(xs[i] - xs[j], ys[i] - ys[j])
            if dd < 300:
                d.line([(xs[i], ys[i]), (xs[j], ys[j])], fill=TURQ + (int(55 * (1 - dd / 300)),), width=2)
    for i in range(NN):
        r = 4 + 2 * math.sin(T * 1.7 + NP[i])
        d.ellipse([xs[i] - r, ys[i] - r, xs[i] + r, ys[i] + r], fill=TURQ + (110,))
    fr.alpha_composite(ov)
    return fr

def padlock(size=230):
    s = size / 230
    img = Image.new("RGBA", (int(230 * s), int(270 * s)), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    lw = int(16 * s)
    d.arc([45 * s, 0, 185 * s, 150 * s], 180, 360, fill=TURQ, width=lw)
    d.line([(45 * s + lw / 2, 75 * s), (45 * s + lw / 2, 120 * s)], fill=TURQ, width=lw)
    d.line([(185 * s - lw / 2, 75 * s), (185 * s - lw / 2, 120 * s)], fill=TURQ, width=lw)
    d.rounded_rectangle([10 * s, 110 * s, 220 * s, 268 * s], radius=int(26 * s), fill=TURQ)
    d.ellipse([97 * s, 160 * s, 133 * s, 196 * s], fill=(28, 34, 46))
    d.polygon([(105 * s, 185 * s), (125 * s, 185 * s), (131 * s, 232 * s), (99 * s, 232 * s)], fill=(28, 34, 46))
    return img

def fo_of(t, dur):
    out = dur - 0.28
    return 1 - ease((t - out) / 0.26) if t > out else 1.0

def words_reveal(fr, words_imgs, x0, y0, maxw, t0, t, lh, step=0.09, fo=1.0):
    x, y = x0, y0
    for k, (im, sp) in enumerate(words_imgs):
        if x + im.width > x0 + maxw and x > x0: x = x0; y += lh
        p = ease((t - t0 - k * step) / 0.35)
        put(fr, im, x, y + (1 - p) * 30, min(1, p * 1.4) * fo)
        x += im.width + sp
    return y + lh

def wimgs(text, font, color, colors=None):
    out = []
    for i, w in enumerate(text.split()):
        c = colors[i] if colors else color
        out.append((text_img(w, font, c, maxw=3000, lh=1.0), int(font.size * 0.28)))
    return out

class Statement:
    def __init__(self, dur, text, size=96, color=WHITE, hl=None, y=700):
        self.dur = dur; f = F("m", size, 800)
        cols = None
        if hl:
            cols = [TURQ if i in hl else color for i in range(len(text.split()))]
        self.w = wimgs(text, f, color, cols); self.lh = int(size * 1.12); self.y = y
    def frame(self, t):
        fr = net_base(t); fo = fo_of(t, self.dur)
        put(fr, GLOW, X + 300 - GLOW.width / 2, self.y + 120 - GLOW.height / 2, 0.4 * ease(t / 0.5) * fo)
        put(fr, header(), X, 250, 1.0)
        words_reveal(fr, self.w, X, self.y, 900, 0.05, t, self.lh, fo=fo)
        return fr

class TitleCard:
    dur = 4.5
    def __init__(self):
        self.lock = padlock(200)
        self.lab = text_img("Próximo evento", F("o", 40, 600), SOFT, maxw=2000)
        f = F("m", 84, 800)
        self.t1 = text_img("CRIMEN ORGANIZADO EN LA ERA DIGITAL", f, TURQ, lh=1.08, maxw=900)
        self.t2 = text_img("NUEVAS MODALIDADES Y DESAFÍOS", F("m", 64, 800), WHITE, lh=1.1, maxw=900)
    def frame(self, t):
        fr = net_base(t); fo = fo_of(t, self.dur)
        flash = 0.9 * math.exp(-((t - 0.12) / 0.18) ** 2)
        put(fr, GLOW_C, X + 100 - GLOW_C.width / 2, 470 - GLOW_C.height / 2, (0.45 * ease(t / 0.3) + flash * 0.5) * fo)
        put(fr, header(), X, 250, 1.0)
        p = ease(t / 0.4); sc = 1.25 - 0.25 * p
        lk = self.lock.resize((int(self.lock.width * sc), int(self.lock.height * sc)), Image.BICUBIC) if p < 0.999 else self.lock
        put(fr, lk, X, 360 - (lk.height - self.lock.height) / 2, min(1, p * 1.5) * fo)
        y = 360 + self.lock.height + 60
        p = ease((t - 0.25) / 0.4); put(fr, self.lab, X, y + (1 - p) * 20, p * fo)
        y += 70
        p = ease((t - 0.4) / 0.45); put(fr, self.t1, X, y + (1 - p) * 40, p * fo)
        y += self.t1.height + 24
        p = ease((t - 0.8) / 0.45); put(fr, self.t2, X, y + (1 - p) * 30, p * fo)
        return fr

class Speakers:
    dur = 4.5
    def __init__(self):
        self.lab = text_img("ORADORES", F("o", 34, 700), TURQ, maxw=2000)
        self.names = [text_img(n, F("m", 76, 700), WHITE, maxw=2000) for n in ["Diego Lugo", "Edgardo C. Glavinich", "Matías N. Peronja", "Sergio Barboza"]]
        self.lab2 = text_img("MODERA", F("o", 34, 700), TURQ, maxw=2000)
        self.mod = text_img("Milagros Agüero", F("m", 62, 600), SOFT, maxw=2000)
    def frame(self, t):
        fr = net_base(t); fo = fo_of(t, self.dur)
        put(fr, header(), X, 250, 1.0)
        y = 520
        p = ease(t / 0.35); put(fr, self.lab, X, y + (1 - p) * 20, p * fo); y += 70
        for k, im in enumerate(self.names):
            p = ease((t - 0.2 - 0.25 * k) / 0.4)
            put(fr, im, X + (1 - p) * -40, y, p * fo); y += 110
        y += 40
        p = ease((t - 1.45) / 0.4); put(fr, self.lab2, X, y + (1 - p) * 20, p * fo); y += 66
        p = ease((t - 1.6) / 0.4); put(fr, self.mod, X, y + (1 - p) * 20, p * fo)
        return fr

def icon_cal(s=64):
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(img); w = max(3, s // 14)
    d.rounded_rectangle([w, s * 0.18, s - w, s - w], radius=s // 8, outline=TURQ, width=w)
    d.line([(w, s * 0.38), (s - w, s * 0.38)], fill=TURQ, width=w)
    for x in (0.3, 0.7): d.line([(s * x, 0), (s * x, s * 0.28)], fill=TURQ, width=w)
    return img
def icon_pin(s=64):
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(img); w = max(3, s // 14)
    d.ellipse([s * 0.2, w, s * 0.8, s * 0.62], outline=TURQ, width=w)
    d.polygon([(s * 0.26, s * 0.45), (s * 0.74, s * 0.45), (s * 0.5, s - w)], fill=TURQ)
    d.ellipse([s * 0.38, s * 0.2, s * 0.62, s * 0.44], fill=(28, 34, 46))
    return img
def icon_tick(s=64):
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(img); w = max(3, s // 12)
    d.ellipse([w, w, s - w, s - w], outline=TURQ, width=w)
    d.line([(s * 0.28, s * 0.52), (s * 0.44, s * 0.68), (s * 0.73, s * 0.36)], fill=TURQ, width=w, joint="curve")
    return img

class Info:
    dur = 6.0
    def __init__(self):
        self.rows = [
            (icon_cal(), text_img("24 de noviembre · 19 h", F("m", 60, 800), WHITE, maxw=2000), None),
            (icon_pin(), text_img("Café VIP 70", F("m", 58, 700), WHITE, maxw=2000),
             text_img("Av. San Juan 3119", F("o", 38, 400), SOFT, maxw=2000)),
            (icon_tick(), text_img("Entrada libre y gratuita", F("m", 58, 700), TURQ, maxw=2000),
             text_img("No se requiere inscripción", F("o", 38, 400), SOFT, maxw=2000)),
        ]
        self.share = text_img("Mandáselo a quien tiene que estar ahí", F("o", 36, 600), SOFT, maxw=2000)
        self.iso = isotipo(0.9)
        self.word = text_img("OLEGISAR", F("m", 56, 800), TURQ, maxw=2000)
    def frame(self, t):
        fr = net_base(t)
        put(fr, header(), X, 250, 1 - ease(t / 0.3))
        y = 470
        for k, (ic, a, b) in enumerate(self.rows):
            p = ease((t - 0.1 - 0.3 * k) / 0.45)
            put(fr, ic, X, y + 6 + (1 - p) * 26, p)
            put(fr, a, X + 96, y + (1 - p) * 26, p)
            hh = a.height
            if b is not None:
                put(fr, b, X + 96, y + a.height + 4 + (1 - p) * 26, p); hh += b.height + 4
            y += hh + 70
        p = ease((t - 1.6) / 0.5)
        lx = W / 2 - (self.iso.width + 20 + self.word.width) / 2
        put(fr, self.iso, lx, 1210 + (1 - p) * 20, p)
        put(fr, self.word, lx + self.iso.width + 20, 1210 + (self.iso.height - self.word.height) / 2 - 4 + (1 - p) * 20, p)
        p = ease((t - 2.4) / 0.5)
        put(fr, self.share, W / 2 - self.share.width / 2, 1340 + (1 - p) * 16, p)
        return fr

def scenes():
    return [
        ("a1", Statement(3.0, "El crimen organizado ya no tiene fronteras.", 104, hl={4, 5, 6})),
        ("a2", Statement(3.0, "Del narcotráfico a las estafas y el lavado con activos digitales.", 84, hl={9, 10})),
        ("a3", Statement(3.0, "¿Cómo responden los Estados y las instituciones?", 92, color=WHITE, hl={1})),
        ("a4", TitleCard()),
        ("a5", Speakers()),
        ("a6", Info()),
    ]

def render(name, s, t0):
    R.CUR_T0 = t0
    n = int(round(s.dur * FPS))
    tmp = os.path.join(OUT, name + ".part.mp4"); final = os.path.join(OUT, name + ".mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast",
                          "-pix_fmt", "yuv420p", "-r", str(FPS), tmp], stdin=subprocess.PIPE)
    for i in range(n): p.stdin.write(s.frame(i / FPS).convert("RGB").tobytes())
    p.stdin.close()
    if p.wait() == 0: os.replace(tmp, final)
    else: raise SystemExit("ffmpeg failed " + name)

if __name__ == "__main__":
    S = scenes(); st = {}; acc = 0.0
    for nm, s in S: st[nm] = acc; acc += s.dur
    print("total", acc, st)
    D = dict(S)
    if sys.argv[1] == "preview":
        for spec in sys.argv[2:]:
            nm, t = spec.split(":"); R.CUR_T0 = st[nm]
            D[nm].frame(float(t)).convert("RGB").save(os.path.join(OUT, f"pv_{nm}_{t}.png"))
    else:
        for nm, s in S: render(nm, s, st[nm])
        open(os.path.join(OUT, "list.txt"), "w").write("".join(f"file '{nm}.mp4'\n" for nm, _ in S))
        print("rendered")
