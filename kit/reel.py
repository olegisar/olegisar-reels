import sys, os, subprocess, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)

LIGHT = os.environ.get("THEME", "dark") == "light"
if LIGHT:
    TURQ = (0, 124, 133)
    WHITE = (36, 43, 58)
    SOFT = (78, 88, 105)
    DIM = (100, 110, 126)
else:
    TURQ = (69, 190, 198)
    WHITE = (246, 248, 250)
    SOFT = (196, 205, 216)
    DIM = (110, 122, 140)

_fc = {}
def F(kind, size, wght):
    key = (kind, size, wght)
    if key not in _fc:
        path = os.path.join(HERE, "fonts", "Montserrat.ttf" if kind == "m" else "OpenSans.ttf")
        f = ImageFont.truetype(path, size)
        f.set_variation_by_axes([wght] if kind == "m" else [wght, 100])
        _fc[key] = f
    return _fc[key]

def ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3

def wrap(text, font, maxw):
    words, lines, cur = text.split(" "), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if font.getlength(test) <= maxw or not cur:
            cur = test
        else:
            lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def text_img(text, font, fill, maxw=860, lh=1.22, align="left"):
    lines = wrap(text, font, maxw)
    asc, desc = font.getmetrics()
    step = int(font.size * lh)
    wmax = int(max(font.getlength(l) for l in lines)) + 8
    img = Image.new("RGBA", (wmax, step * (len(lines) - 1) + asc + desc + 6), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, l in enumerate(lines):
        x = 0 if align == "left" else (wmax - font.getlength(l)) / 2
        d.text((x, i * step), l, font=font, fill=fill)
    return img

def tight(img):
    b = img.getbbox()
    return img.crop((0, b[1], img.width, b[3]))

def stack(parts, gap=10):
    w = max(p.width for p in parts); h = sum(p.height for p in parts) + gap * (len(parts) - 1)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); y = 0
    for p in parts:
        img.alpha_composite(p, (0, y)); y += p.height + gap
    return img

def isotipo(scale, color=TURQ):
    # 124 x 104 units, as on the cards
    w, h = int(124 * scale), int(104 * scale)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    s = scale
    d.rectangle([0, 0, 124 * s, 8 * s], fill=color)
    d.rectangle([0, 96 * s, 124 * s, 104 * s], fill=color)
    for x in (24, 46, 68, 90):
        d.rectangle([x * s, 18 * s, (x + 13) * s, 86 * s], fill=color)
    return img

# ---------- background ----------
def make_bg():
    top, bot = (np.array([253, 254, 255], float), np.array([238, 243, 246], float)) if LIGHT else (np.array([36, 43, 58], float), np.array([20, 24, 33], float))
    t = np.linspace(0, 1, H)[:, None]
    grad = (top * (1 - t) + bot * t)
    arr = np.repeat(grad[:, None, :], W, axis=1)
    yy, xx = np.mgrid[0:H, 0:W]
    v = 1 - (0.05 if LIGHT else 0.18) * (((xx - W / 2) / W) ** 2 + ((yy - H * 0.42) / H) ** 2) * 2.2
    arr = np.clip(arr * v[..., None], 0, 255).astype(np.uint8)
    bg = Image.fromarray(arr, "RGB").convert("RGBA")
    return bg
BG = make_bg()

def make_glow(w, h, sx, sy, color=TURQ):
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    a = np.exp(-(r * 1.7) ** 2) * np.clip(1 - r, 0, 1) ** 1.5
    img = np.zeros((h, w, 4), np.uint8); img[..., :3] = ((120, 205, 210) if LIGHT else color); img[..., 3] = (a * (110 if LIGHT else 255)).astype(np.uint8)
    return Image.fromarray(img)
GLOW = make_glow(1300, 760, 430, 230)
GLOW_C = make_glow(1100, 1100, 380, 380)

_pr = np.random.default_rng(11)
PN = 70
P_X = _pr.uniform(0, W, PN); P_Y = _pr.uniform(0, H, PN)
P_V = _pr.uniform(10, 34, PN); P_S = _pr.uniform(1.4, 4.2, PN)
P_A = _pr.uniform(35, 120, PN); P_PH = _pr.uniform(0, 6.28, PN)
P_W = _pr.uniform(0, 1, PN)
CUR_T0 = 0.0
def base(t):
    T = CUR_T0 + t
    fr = BG.copy()
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for i in range(PN):
        y = (P_Y[i] - P_V[i] * T) % (H + 60) - 30
        x = P_X[i] + 18 * math.sin(T * 0.4 + P_PH[i])
        r = P_S[i]; tw = 0.6 + 0.4 * math.sin(T * 1.3 + P_PH[i] * 3)
        col = (TURQ if P_W[i] < 0.7 else (220, 235, 240)) if not LIGHT else ((69, 190, 198) if P_W[i] < 0.7 else (150, 160, 175))
        d.ellipse([x - r, y - r, x + r, y + r], fill=col + (int(P_A[i] * tw * (0.7 if LIGHT else 1)),))
    fr.alpha_composite(ov)
    return fr

def glow_amt(t, out):
    a = 0.75 * math.exp(-((t - 0.32) / 0.22) ** 2) + 0.22 * ease((t - 0.15) / 0.6)
    if t > out: a *= 1 - ease((t - out) / 0.28)
    return min(a, 1.0)

HEADER = None
def header():
    global HEADER
    if HEADER is None:
        iso = isotipo(0.42)
        word = text_img("OLEGISAR", F("m", 34, 700), TURQ, maxw=2000)
        img = Image.new("RGBA", (iso.width + 18 + word.width, max(iso.height, word.height)), (0, 0, 0, 0))
        img.alpha_composite(iso, (0, (img.height - iso.height) // 2))
        img.alpha_composite(word, (iso.width + 18, (img.height - word.height) // 2 - 3))
        HEADER = img
    return HEADER

def put(frame, img, x, y, alpha):
    if alpha <= 0.003: return
    if alpha < 0.997:
        a = np.array(img); a[..., 3] = (a[..., 3].astype(float) * alpha).astype(np.uint8)
        img = Image.fromarray(a)
    frame.alpha_composite(img, (int(x), int(y)))

# ---------- timeline ----------
YEARS = list(range(2019, 2027))
TL_X0, TL_X1, TL_Y = 100, 860, 1500
def tl_x(i): return TL_X0 + (TL_X1 - TL_X0) * i / 7

def draw_timeline(frame, pos, cur, alpha):
    """pos: float index of progress; cur: int index highlighted"""
    if alpha <= 0: return
    layer = Image.new("RGBA", (W, 120), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    y = 30
    d.line([(TL_X0, y), (TL_X1, y)], fill=(80, 92, 110, 255), width=3)
    d.line([(TL_X0, y), (TL_X0 + (TL_X1 - TL_X0) * pos / 7, y)], fill=TURQ + (255,), width=5)
    f = F("o", 25, 600)
    for i, yr in enumerate(YEARS):
        x = tl_x(i)
        reached = i <= pos + 1e-6
        r = 11 if i == cur else 7
        d.ellipse([x - r, y - r, x + r, y + r], fill=(TURQ if reached else (80, 92, 110)) + (255,))
        if i == cur:
            d.ellipse([x - 20, y - 20, x + 20, y + 20], outline=TURQ + (110,), width=2)
        s = str(yr); col = WHITE if i == cur else DIM
        d.text((x - f.getlength(s) / 2, y + 26), s, font=f, fill=col + (255,))
    put(frame, layer, 0, TL_Y - 30, alpha)

# ---------- elements ----------
class El:
    def __init__(self, img, x, y, t_in, t_out=None, dy=46, dur=0.55, s0=1.0):
        self.img, self.x, self.y, self.t_in, self.t_out, self.dy, self.dur, self.s0 = img, x, y, t_in, t_out, dy, dur, s0
    def draw(self, frame, t, scene_out):
        p = ease((t - self.t_in) / self.dur)
        a = min(1.0, p * 1.4)
        to = self.t_out if self.t_out is not None else scene_out
        if t > to: a *= 1 - ease((t - to) / 0.28)
        img, x, y = self.img, self.x, self.y + (1 - p) * self.dy
        if self.s0 != 1.0 and p < 0.999 and a > 0.003:
            sc = self.s0 + (1 - self.s0) * p
            nw, nh = max(1, int(img.width * sc)), max(1, int(img.height * sc))
            img = img.resize((nw, nh), Image.BICUBIC)
            y = y - (nh - self.img.height) / 2
        put(frame, img, x, y, a)

X = 90
def year_img(y): return tight(text_img(str(y), F("m", 270, 800), TURQ, maxw=2000))

def fact(head, sub=None):
    parts = [text_img(head, F("m", 62, 700), WHITE, lh=1.16)]
    if sub: parts.append(text_img(sub, F("o", 38, 400), SOFT, lh=1.3))
    return stack(parts, 14)

def numfact(num, label):
    return stack([tight(text_img(num, F("m", 150, 800), WHITE, maxw=2000, lh=1.0)),
                  text_img(label, F("o", 40, 400), SOFT, lh=1.3)], 20)

class YearScene:
    def __init__(self, idx, dur, facts, quote=None):
        self.idx, self.dur = idx, dur
        self.els = [El(year_img(YEARS[idx]), X - 10, 400, 0.05, dy=0, dur=0.55, s0=1.18)]
        y = 690; t0 = 0.75
        for f in facts:
            self.els.append(El(f, X, y, t0)); y += f.height + 48; t0 += 0.7
        self.fact_bottom = y
    def frame(self, t):
        fr = base(t)
        out = self.dur - 0.32
        put(fr, GLOW, X + 290 - GLOW.width / 2, 505 - GLOW.height / 2, glow_amt(t, out) * 0.55)
        put(fr, header(), X, 250, 1.0)
        # growing rule under year
        g = ease((t - 0.45) / 0.6) * (1 - ease((t - out) / 0.28) if t > out else 1)
        if g > 0:
            d = ImageDraw.Draw(fr); d.rectangle([X, 632, X + int(150 * g), 638], fill=TURQ)
        prev = max(self.idx - 1, 0)
        pos = prev + (self.idx - prev) * ease((t - 0.1) / 0.8)
        tla = 1.0 if self.idx > 0 else ease(t / 0.5)
        draw_timeline(fr, pos, self.idx, tla)
        for e in self.els: e.draw(fr, t, out)
        return fr

# ---------- scene: opening ----------
class Opening:
    dur = 5.5
    def __init__(self):
        self.title = text_img("Siete años de OLEGISAR", F("m", 92, 800), WHITE, lh=1.08, maxw=880)
        self.stats = [(234, "publicaciones"), (36, "entrevistas"), (15, "programas de investigación")]
    def frame(self, t):
        fr = base(t)
        put(fr, GLOW, X + 330 - GLOW.width / 2, 500 - GLOW.height / 2, 0.3 * ease(t / 1.2) * (1 - ease((t - self.dur + 0.32) / 0.28) if t > self.dur - 0.32 else 0.3 * ease(t / 1.2)))
        put(fr, header(), X, 250, ease(t / 0.4))
        out = self.dur - 0.32
        fo = 1 - ease((t - out) / 0.28) if t > out else 1
        p = ease((t - 0.1) / 0.6)
        put(fr, self.title, X, 420 + (1 - p) * 50, p * fo)
        d = ImageDraw.Draw(fr); g = ease((t - 0.5) / 0.6) * fo
        if g > 0: d.rectangle([X, 650, X + int(150 * g), 656], fill=TURQ)
        y = 730
        for i, (n, lab) in enumerate(self.stats):
            ti = 0.9 + i * 0.55
            p = ease((t - ti) / 0.5)
            cnt = int(round(n * ease((t - ti) / 1.3)))
            num = text_img(str(cnt), F("m", 150, 800), TURQ, maxw=2000, lh=1.0)
            labi = text_img(lab, F("o", 42, 600), WHITE, maxw=560)
            put(fr, num, X, y + (1 - p) * 40, p * fo)
            put(fr, labi, X + 330, y + 52 + (1 - p) * 40, p * fo)
            y += 215
        return fr

# ---------- scene: 2019 quote ----------
class Y2019(YearScene):
    def __init__(self):
        super().__init__(0, 7.0, [fact("Surge OLEGISAR", "Un proyecto de estudiantes de la Universidad de Buenos Aires para aunar esfuerzos en la investigación jurídica y social")])
        q = text_img("«Una ventana a la oportunidad para que jóvenes investigadores puedan publicar sus producciones»",
                     F("o", 50, 500), WHITE, lh=1.32, maxw=820)
        src = text_img("Memoria 2021", F("o", 32, 600), TURQ, maxw=800)
        blk = stack([q, src], 26)
        y = self.fact_bottom + 10
        bar = Image.new("RGBA", (6, blk.height), TURQ + (255,))
        whole = Image.new("RGBA", (blk.width + 40, blk.height), (0, 0, 0, 0))
        whole.alpha_composite(bar, (0, 0)); whole.alpha_composite(blk, (34, 0))
        self.els.append(El(whole, X, y, 1.5, dur=0.7))

# ---------- scene: 2026 burst ----------
class Y2026(YearScene):
    def __init__(self):
        super().__init__(7, 12.0, [])
        items = [
            ("Reconocimiento del", "Foro Ecuménico Social"),
            ("Consejo Académico Asesor", "14 profesores de universidades de la Argentina y del exterior"),
            ("15 programas", "de investigación con dirección académica"),
            ("Beca de Yale University", "El director de OLEGISAR es becado para investigar derecho en Yale"),
            ("1er Foro Ejecutivo de Derecho Penal Económico", "Colegio Público de la Abogacía de la Capital Federal"),
            ("Nuevas secretarías", "Ambiente y Recursos Naturales, Prensa, Enlace y Finanzas"),
            ("36 entrevistas", "a referentes del derecho y la política"),
            ("Libros «Investigaciones» y «Entrevistas»", "Los dos primeros tomos de OLEGISAR · ISBN en trámite"),
        ]
        t0, step = 0.8, 1.4
        for i, (h, s) in enumerate(items):
            img = stack([text_img(h, F("m", 70, 800), WHITE, lh=1.12, maxw=880),
                         text_img(s, F("o", 40, 400), SOFT, lh=1.3, maxw=860)], 18)
            last = i == len(items) - 1
            self.els.append(El(img, X, 700, t0 + i * step, None if last else t0 + (i + 1) * step - 0.22,
                               dy=70, dur=0.35))

# ---------- closing ----------
class Closing:
    dur = 6.6
    def __init__(self):
        self.iso = isotipo(2.0)
        self.word = text_img("OLEGISAR", F("m", 104, 800), TURQ, maxw=2000)
        self.sub = text_img("OBSERVATORIO LEGISLATIVO ARGENTINO", F("o", 31, 600), SOFT, maxw=2000)
        self.mission = text_img("Queremos contribuir a un mejor diseño legislativo, con más inclusión y justicia para todos.",
                                F("o", 46, 500), WHITE, lh=1.34, maxw=820, align="center")
        self.url = text_img("olegisar.org", F("m", 50, 700), TURQ, maxw=2000)
    def frame(self, t):
        fr = base(t)
        ga = 0.85 * math.exp(-((t - 0.45) / 0.3) ** 2) + 0.35 * ease((t - 0.3) / 0.8)
        put(fr, GLOW_C, W / 2 - GLOW_C.width / 2, 600 - GLOW_C.height / 2, min(1, ga) * 0.6)
        hd = 1 - ease(t / 0.35)
        put(fr, header(), X, 250, hd)
        draw_timeline(fr, 7, 7, 1 - ease(t / 0.4))
        cx = W / 2
        p = ease((t - 0.25) / 0.7)
        sc = 1.25 - 0.25 * p
        iso = self.iso.resize((int(self.iso.width * sc), int(self.iso.height * sc)), Image.BICUBIC) if p < 0.999 else self.iso
        put(fr, iso, cx - iso.width / 2, 470 + self.iso.height / 2 - iso.height / 2, min(1, p * 1.4))
        p2 = ease((t - 0.55) / 0.6)
        put(fr, self.word, cx - self.word.width / 2, 720 + (1 - p2) * 40, p2)
        p3 = ease((t - 0.85) / 0.6)
        put(fr, self.sub, cx - self.sub.width / 2, 860 + (1 - p3) * 30, p3)
        g = ease((t - 1.2) / 0.6)
        if g > 0:
            d = ImageDraw.Draw(fr); half = int(80 * g); d.rectangle([cx - half, 945, cx + half, 951], fill=TURQ)
        p4 = ease((t - 1.6) / 0.7)
        put(fr, self.mission, cx - self.mission.width / 2, 1010 + (1 - p4) * 40, p4)
        p5 = ease((t - 2.4) / 0.6)
        put(fr, self.url, cx - self.url.width / 2, 1260 + (1 - p5) * 30, p5)
        return fr

def scenes():
    return [
        ("s01", Opening()),
        ("s02", Y2019()),
        ("s03", YearScene(1, 5.8, [
            fact("Se lanza olegisar.org", "Primer artículo, «El único video de Carlos Nino»"),
            numfact("27", "publicaciones en el primer año"),
            fact("La primera camada se recibe de abogados", "Facultad de Derecho de la Universidad de Buenos Aires"),
        ])),
        ("s04", YearScene(2, 5.9, [
            numfact("74", "artículos, el año de mayor producción"),
            fact("Llegan el voluntariado y el Consejo Asesor"),
            fact("Primeras entrevistas de OLEGISAR", "Pablo Ceriani Cernadas, Gloria Santiago, Ricardo Guibourg y Karim Alume"),
        ])),
        ("s05", YearScene(3, 5.8, [
            fact("Dos visitas al Congreso de la Nación"),
            fact("Nuevo sitio y primeras reuniones presenciales"),
            numfact("75", "participantes en distintos roles"),
        ])),
        ("s06", YearScene(4, 5.9, [
            fact("Primera sede propia", "Julio de 2023, Ciudad de Buenos Aires"),
            numfact("+80", "personas en el proyecto"),
            fact("Primer trabajo en derecho constitucional provincial", "La Rioja"),
        ])),
        ("s07", YearScene(5, 5.8, [
            fact("La revista obtiene su ISSN", "Otorgado por el CONICET · ISSN 3008-8577"),
            fact("Recomendaciones a la Convención Constituyente de La Rioja"),
        ])),
        ("s08", YearScene(6, 6.3, [
            fact("Recomendaciones a la Convención Constituyente de Santa Fe"),
            fact("Visitas a múltiples embajadas"),
            fact("7.700 reproducciones", "de la entrevista a Ramiro Álvarez Ugarte, la más vista del canal"),
        ])),
        ("s09", Y2026()),
        ("s10", Closing()),
    ]

def starts():
    acc, st = 0.0, {}
    for nm, sc in scenes_cache():
        st[nm] = acc; acc += sc.dur
    return st

_SC = None
def scenes_cache():
    global _SC
    if _SC is None: _SC = scenes()
    return _SC

def render(name, sc):
    global CUR_T0
    CUR_T0 = starts()[name]
    n = int(round(sc.dur * FPS))
    tmp = os.path.join(OUT, name + ".part.mp4"); final = os.path.join(OUT, name + ".mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18",
                          "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", str(FPS), tmp], stdin=subprocess.PIPE)
    for i in range(n):
        p.stdin.write(sc.frame(i / FPS).convert("RGB").tobytes())
    p.stdin.close()
    if p.wait() == 0: os.replace(tmp, final)
    else: raise SystemExit("ffmpeg failed " + name)

if __name__ == "__main__":
    mode = sys.argv[1]
    S = dict(scenes_cache())
    print({k: round(v, 2) for k, v in starts().items()})
    if mode == "preview":
        # name:t pairs
        for spec in sys.argv[2:]:
            name, t = spec.split(":")
            CUR_T0 = starts()[name]
            S[name].frame(float(t)).convert("RGB").save(os.path.join(OUT, f"pv_{name}_{t}.png"))
    else:
        names = sys.argv[2:] or list(S)
        for nm in names:
            render(nm, S[nm]); print("done", nm, flush=True)
