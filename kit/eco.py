import sys, os, subprocess, math
from PIL import Image, ImageDraw
import reel as R
from reel import F, text_img, tight, stack, put, ease, W, H, FPS, TURQ, WHITE, SOFT, DIM, X, GLOW, GLOW_C, header, isotipo

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out_eco"); os.makedirs(OUT, exist_ok=True)

def fo_of(t, dur):
    out = dur - 0.3
    return 1 - ease((t - out) / 0.28) if t > out else 1.0

class Fact:
    def __init__(self, idx, dur, tag, headline=None, num=None, label=None, details=(), source=""):
        self.dur, self.idx = dur, idx
        self.parts = []  # (img, gap_before, t_in)
        self.tag = text_img(tag, F("o", 30, 700), TURQ, maxw=2000)
        t0 = 0.15
        if num:
            self.parts.append((tight(text_img(num, F("m", 140, 800), TURQ, maxw=3000, lh=1.0)), 0, t0)); t0 += 0.35
        if label:
            self.parts.append((text_img(label, F("m", 56, 700), WHITE, lh=1.18, maxw=900), 26, t0)); t0 += 0.45
        if headline:
            self.parts.append((text_img(headline, F("m", 72, 800), WHITE, lh=1.12, maxw=900), 0, t0)); t0 += 0.5
        for d in details:
            self.parts.append((text_img(d, F("o", 40, 400), SOFT, lh=1.34, maxw=890), 34, t0)); t0 += 0.45
        self.src = text_img(source, F("o", 27, 500), DIM, lh=1.3, maxw=900)
        self.count = text_img(f"{idx} / 5", F("o", 28, 600), DIM, maxw=400)
    def frame(self, t):
        fr = R.base(t); fo = fo_of(t, self.dur)
        put(fr, GLOW, X + 260 - GLOW.width / 2, 600 - GLOW.height / 2, 0.38 * ease(t / 0.6) * fo)
        put(fr, header(), X, 250, 1.0)
        put(fr, self.count, W - 90 - self.count.width, 254, 1.0)
        p = ease(t / 0.4); put(fr, self.tag, X, 420 + (1 - p) * 16, p * fo)
        y = 480
        for im, gap, ti in self.parts:
            y += gap
            p = ease((t - ti) / 0.5)
            put(fr, im, X, y + (1 - p) * 30, min(1, p * 1.3) * fo)
            y += im.height
        p = ease((t - 1.2) / 0.6)
        if p > 0:
            ImageDraw.Draw(fr).rectangle([X, 1380, X + int(60 * p), 1383], fill=DIM)
        put(fr, self.src, X, 1396, p * fo)
        return fr

class Statement:
    dur = 4.0
    def __init__(self):
        self.a = text_img("La sostenibilidad dejó de ser una cuestión de reputación.", F("m", 74, 800), WHITE, lh=1.12, maxw=900)
        self.b = text_img("Ahora es regulación y financiamiento.", F("m", 74, 800), TURQ, lh=1.12, maxw=900)
    def frame(self, t):
        fr = R.base(t); fo = fo_of(t, self.dur)
        put(fr, GLOW, X + 300 - GLOW.width / 2, 760 - GLOW.height / 2, 0.45 * ease(t / 0.5) * fo)
        put(fr, header(), X, 250, 1.0)
        p = ease(t / 0.5); put(fr, self.a, X, 560 + (1 - p) * 30, p * fo)
        p = ease((t - 0.9) / 0.5); put(fr, self.b, X, 600 + self.a.height + (1 - p) * 30, p * fo)
        return fr

class CTA:
    dur = 7.4
    def __init__(self):
        self.iso = isotipo(1.5)
        self.word = text_img("OLEGISAR", F("m", 84, 800), TURQ, maxw=2000)
        self.prog = text_img("PROGRAMA DE AMBIENTE Y ENERGÍA", F("o", 30, 700), SOFT, maxw=2000)
        self.l1 = text_img("Investigamos las reglas que vienen, antes de que lleguen.", F("m", 58, 700), WHITE, lh=1.16, maxw=880, align="center")
        self.l2 = text_img("¿Tu empresa quiere anticiparse? Sumate como empresa aliada.", F("o", 42, 600), TURQ, lh=1.3, maxw=860, align="center")
        self.l3 = text_img("info@olegisar.org · olegisar.org", F("o", 36, 500), SOFT, maxw=2000)
    def frame(self, t):
        fr = R.base(t); cx = W / 2
        put(fr, header(), X, 250, 1 - ease(t / 0.35))
        ga = 0.8 * math.exp(-((t - 0.45) / 0.3) ** 2) + 0.3 * ease((t - 0.3) / 0.8)
        put(fr, GLOW_C, cx - GLOW_C.width / 2, 520 - GLOW_C.height / 2, min(1, ga) * 0.55)
        p = ease((t - 0.2) / 0.6); sc = 1.2 - 0.2 * p
        iso = self.iso.resize((int(self.iso.width * sc), int(self.iso.height * sc)), Image.BICUBIC) if p < 0.999 else self.iso
        put(fr, iso, cx - iso.width / 2, 400 + (self.iso.height - iso.height) / 2, min(1, p * 1.4))
        y = 400 + self.iso.height + 34
        p = ease((t - 0.45) / 0.5); put(fr, self.word, cx - self.word.width / 2, y + (1 - p) * 20, p); y += self.word.height + 10
        p = ease((t - 0.7) / 0.5); put(fr, self.prog, cx - self.prog.width / 2, y + (1 - p) * 16, p); y += self.prog.height + 70
        p = ease((t - 1.1) / 0.5); put(fr, self.l1, cx - self.l1.width / 2, y + (1 - p) * 24, p); y += self.l1.height + 50
        p = ease((t - 1.8) / 0.5); put(fr, self.l2, cx - self.l2.width / 2, y + (1 - p) * 24, p); y += self.l2.height + 46
        p = ease((t - 2.5) / 0.5); put(fr, self.l3, cx - self.l3.width / 2, y + (1 - p) * 16, p)
        return fr

def scenes():
    return [
        ("e1", Fact(1, 7.2, "REGULACIÓN LOCAL",
                    headline="Las empresas que cotizan en la Argentina ya no pueden callar sobre sostenibilidad.",
                    details=["Su memoria anual debe informar su política ambiental y sus indicadores, o explicar por qué no son relevantes para el negocio."],
                    source="Fuente: CNV, Resolución General 1115/2026 (B.O. 2/3/2026)")),
        ("e2", Fact(2, 6.8, "FINANCIAMIENTO", num="US$ 2.917 M",
                    label="en bonos sociales, verdes y sustentables emitidos en la Argentina entre 2019 y 2025.",
                    details=["Entre ellos, el primer bono verde de YPF Luz, de 2022, por US$ 63,9 millones."],
                    source="Fuentes: BCBA, Mercado de Bonos Temáticos en Argentina, Informe 2025; LM Neuquén (2022)")),
        ("e3", Fact(3, 6.6, "LA OPORTUNIDAD", num="3 %",
                    label="de la deuda corporativa emitida en 2025 tuvo etiqueta sostenible. En 2023 había sido el 12 %.",
                    details=["El capital existe, pero llega a quien sabe estructurar y justificar el proyecto."],
                    source="Fuente: Cesis, Universidad Austral (La Nación, 23/10/2026)")),
        ("e4", Fact(4, 7.0, "EXPORTACIONES", num="30/12/2026",
                    label="Desde esa fecha, la soja y la carne que entren a la Unión Europea deberán probar que no provienen de tierras deforestadas.",
                    details=["Con geolocalización de cada parcela y multas que pueden llegar al 4 % o más de la facturación en la UE."],
                    source="Fuente: Reglamento (UE) 2023/1115, modificado por el Reglamento (UE) 2025/2650")),
        ("e5", Fact(5, 8.0, "ENERGÍA",
                    headline="Europa ya legisló cuánto metano puede tener el gas que compra.",
                    details=["Argentina LNG, el proyecto de YPF para exportar gas de Vaca Muerta, mira a Europa y Asia.",
                             "El 6 de noviembre, el Consejo de la UE propuso exigir a los importadores desde 2028 la medición del metano en origen. El Parlamento pide más plazo."],
                    source="Fuentes: Reglamento (UE) 2024/1787; Consejo de la UE (6/11/2026); LM Neuquén")),
        ("e6", Statement()),
        ("e7", CTA()),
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
    print("total", round(acc, 2), {k: round(v, 2) for k, v in st.items()})
    D = dict(S)
    if sys.argv[1] == "preview":
        for spec in sys.argv[2:]:
            nm, t = spec.split(":"); R.CUR_T0 = st[nm]
            D[nm].frame(float(t)).convert("RGB").save(os.path.join(OUT, f"pv_{nm}_{t}.png"))
    else:
        for nm, s in S: render(nm, s, st[nm])
        open(os.path.join(OUT, "list.txt"), "w").write("".join(f"file '{nm}.mp4'\n" for nm, _ in S))
        print("rendered")
