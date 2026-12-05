"""Reel diario de OLEGISAR a partir de un guion JSON.

Uso (desde la carpeta de trabajo donde se copiaron los scripts):
  THEME=light|dark python diario.py guion.json check     -> valida el guion y los bordes
  THEME=light|dark python diario.py guion.json preview   -> hoja de contacto en <out>/contacto.png
  THEME=light|dark python diario.py guion.json render    -> <out>/<slug>.mp4 con musica original

El tema se elige con la variable THEME antes de importar reel.py.
"""
import sys, os, json, subprocess, math
from PIL import Image, ImageDraw

SPEC = json.load(open(sys.argv[1], encoding="utf-8"))
if "theme" in SPEC and "THEME" not in os.environ:
    os.environ["THEME"] = SPEC["theme"]

import reel as R
import ad as A
import eco as E
from reel import F, text_img, put, ease, W, H, FPS, TURQ, WHITE, SOFT, DIM, X, GLOW_C, header, isotipo

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out_" + SPEC["slug"] + ("_claro" if R.LIGHT else "_oscuro"))
os.makedirs(OUT, exist_ok=True)

BANNED = ["—", "·"]  # raya larga y punto medio
PROBLEMS = []


def words(s):
    return len(s.split())


def auto_dur(n_words, lo, hi, base=3.0, per=0.17):
    return max(lo, min(hi, base + per * n_words))


def check_text(where, s):
    for b in BANNED:
        if b in s:
            PROBLEMS.append(f"{where}: contiene un caracter prohibido ({b!r})")
    if "OLEGISAR".lower() in s.lower() and "OLEGISAR" not in s:
        PROBLEMS.append(f"{where}: OLEGISAR tiene que ir en mayusculas")
    import re
    if re.search(r"(?<![Ll]a )(?<![Dd]e la )\bArgentina\b", s) and not re.search(r"\bArgentinas\b", s):
        # aviso blando: revisar a mano si el uso es correcto
        PROBLEMS.append(f"{where}: revisar 'Argentina' sin articulo ('la Argentina')")


class Fact(E.Fact):
    def __init__(self, i, n, d):
        txt = " ".join([d.get("num", ""), d.get("label", ""), d.get("headline", "")] + d.get("details", []))
        dur = d.get("dur") or auto_dur(words(txt), 5.6, 9.0)
        super().__init__(i, dur, d["tag"], headline=d.get("headline"), num=d.get("num"), label=d.get("label"),
                         details=d.get("details", []), source=d.get("source", ""))
        self.count = text_img(f"{i} / {n}", F("o", 28, 600), DIM, maxw=400)
        bottom = 480 + sum(g + im.height for im, g, _ in self.parts)
        if bottom > 1360:
            PROBLEMS.append(f"dato {i}: el texto baja hasta y={bottom} y pisa la fuente (max 1360); acortar")
        if self.src.height > 120:
            PROBLEMS.append(f"dato {i}: la fuente ocupa mas de tres lineas; acortar")


class Hook(A.Statement):
    """Portada: la frase del gancho grande y centrada, completa desde el primer fotograma,
    para que la vista previa y la portada de Instagram ya muestren las letras."""
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        lines, cur, cw = [], [], 0
        for im, sp in self.w:
            if cur and cw + im.width > 920:
                lines.append((cur, cw - cur[-1][1])); cur, cw = [], 0
            cur.append((im, sp)); cw += im.width + sp
        if cur: lines.append((cur, cw - cur[-1][1]))
        self.lines = lines
        self.y0 = int(H / 2 - len(lines) * self.lh / 2 - 40)
    def frame(self, t):
        fr = A.net_base(t); fo = A.fo_of(t, self.dur)
        put(fr, R.GLOW_C, W / 2 - R.GLOW_C.width / 2, H / 2 - R.GLOW_C.height / 2, 0.45 * fo)
        put(fr, header(), W / 2 - header().width / 2, 250, 1.0)
        y = self.y0
        for words, lw in self.lines:
            x = W / 2 - lw / 2
            for im, sp in words:
                put(fr, im, x, y, fo); x += im.width + sp
            y += self.lh
        return fr


class Statement:
    def __init__(self, a, b, dur=None, size=80):
        self.dur = dur or auto_dur(words(a + " " + b), 3.8, 5.2, base=2.4, per=0.14)
        self.a = text_img(a, F("m", size, 800), WHITE, lh=1.12, maxw=900)
        self.b = text_img(b, F("m", size, 800), TURQ, lh=1.12, maxw=900)
        if 560 + self.a.height + 40 + self.b.height > 1500:
            PROBLEMS.append("cierre: demasiado largo, no entra en pantalla")
    def frame(self, t):
        fr = R.base(t); fo = E.fo_of(t, self.dur)
        put(fr, R.GLOW, X + 300 - R.GLOW.width / 2, 760 - R.GLOW.height / 2, 0.45 * ease(t / 0.5) * fo)
        put(fr, header(), X, 250, 1.0)
        p = ease(t / 0.5); put(fr, self.a, X, 560 + (1 - p) * 30, p * fo)
        p = ease((t - 0.9) / 0.5); put(fr, self.b, X, 600 + self.a.height + (1 - p) * 30, p * fo)
        return fr


class CTA:
    def __init__(self, l1, l2, dur=6.5):
        self.dur = dur
        self.iso = isotipo(1.5)
        self.word = text_img("OLEGISAR", F("m", 84, 800), TURQ, maxw=2000)
        self.sub = text_img("OBSERVATORIO LEGISLATIVO ARGENTINO", F("o", 30, 700), SOFT, maxw=2000)
        self.l1 = text_img(l1, F("m", 50, 700), WHITE, lh=1.2, maxw=840, align="center")
        self.l2 = text_img(l2, F("o", 40, 600), TURQ, lh=1.3, maxw=860, align="center") if l2 else None
        self.l3 = text_img("olegisar.org", F("m", 40, 700), SOFT, maxw=2000)
    def frame(self, t):
        fr = R.base(t); cx = W / 2
        put(fr, header(), X, 250, 1 - ease(t / 0.35))
        ga = 0.8 * math.exp(-((t - 0.45) / 0.3) ** 2) + 0.3 * ease((t - 0.3) / 0.8)
        put(fr, GLOW_C, cx - GLOW_C.width / 2, 520 - GLOW_C.height / 2, min(1, ga) * 0.55)
        p = ease((t - 0.2) / 0.6); sc = 1.2 - 0.2 * p
        iso = self.iso.resize((int(self.iso.width * sc), int(self.iso.height * sc)), Image.BICUBIC) if p < 0.999 else self.iso
        put(fr, iso, cx - iso.width / 2, 400 + (self.iso.height - iso.height) / 2, min(1, p * 1.4))
        y = 400 + self.iso.height + 34
        seq = [(self.word, 0.45, 10), (self.sub, 0.7, 70), (self.l1, 1.1, 60)]
        if self.l2: seq.append((self.l2, 1.9, 60))
        seq.append((self.l3, 2.5, 0))
        for im, ti, gap in seq:
            p = ease((t - ti) / 0.5)
            put(fr, im, cx - im.width / 2, y + (1 - p) * 20, p); y += im.height + gap
        return fr


def scenes():
    h = SPEC["hook"]
    check_text("gancho", h["text"])
    hl = set(h.get("hl", []))
    hdur = h.get("dur") or auto_dur(words(h["text"]), 2.8, 3.4, base=2.2, per=0.08)
    S = [("s1", Hook(hdur, h["text"], h.get("size", 100), hl=hl))]
    n_lines = 0; x = 0; f = F("m", h.get("size", 100), 800)
    for wd in h["text"].split():
        wl = f.getlength(wd) + f.size * 0.28
        if x + wl > 900 and x > 0: n_lines += 1; x = 0
        x += wl
    if 700 + (n_lines + 1) * f.size * 1.12 > 1500:
        PROBLEMS.append("gancho: demasiadas lineas; acortar o bajar el tamano")
    facts = SPEC["facts"]
    for i, d in enumerate(facts, 1):
        for k in ("tag", "num", "label", "headline", "source"):
            if d.get(k): check_text(f"dato {i} {k}", d[k])
        for dd in d.get("details", []): check_text(f"dato {i} detalle", dd)
        if not d.get("source"):
            PROBLEMS.append(f"dato {i}: falta la fuente al pie")
        S.append((f"s{i+1}", Fact(i, len(facts), d)))
    st = SPEC["statement"]; check_text("cierre", st["a"] + " " + st["b"])
    S.append((f"s{len(facts)+2}", Statement(st["a"], st["b"], st.get("dur"))))
    c = SPEC["cta"]; check_text("cta", c["l1"] + " " + c.get("l2", ""))
    S.append((f"s{len(facts)+3}", CTA(c["l1"], c.get("l2"), c.get("dur", 6.5))))
    return S


def render_scene(name, s, t0):
    R.CUR_T0 = t0; n = int(round(s.dur * FPS))
    tmp = os.path.join(OUT, name + ".part.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast",
                          "-pix_fmt", "yuv420p", "-r", str(FPS), tmp], stdin=subprocess.PIPE)
    for i in range(n): p.stdin.write(s.frame(i / FPS).convert("RGB").tobytes())
    p.stdin.close()
    if p.wait(): raise SystemExit("ffmpeg fallo en " + name)
    os.replace(tmp, os.path.join(OUT, name + ".mp4"))


if __name__ == "__main__":
    S = scenes(); st = {}; acc = 0.0
    for nm, s in S: st[nm] = acc; acc += s.dur
    total = round(sum(round(s.dur * FPS) for _, s in S) / FPS, 3)
    print("tema", "claro" if R.LIGHT else "oscuro", "| duracion", total, "s |", {k: round(v, 1) for k, v in st.items()})
    if total < 28 or total > 52:
        PROBLEMS.append(f"duracion {total} s fuera del rango 28-52 s")
    if PROBLEMS:
        print("PROBLEMAS:"); [print(" -", p) for p in PROBLEMS]
    mode = sys.argv[2]
    if mode == "check":
        sys.exit(1 if any("revisar" not in p for p in PROBLEMS) else 0)
    if mode == "preview":
        thumbs = []
        for nm, s in S:
            R.CUR_T0 = st[nm]
            fr = s.frame(max(0.1, s.dur - 0.45)).convert("RGB").resize((360, 640))
            thumbs.append(fr)
        cols = 4; rows = math.ceil(len(thumbs) / cols)
        sheet = Image.new("RGB", (cols * 370 + 10, rows * 650 + 10), (128, 128, 128))
        for k, im in enumerate(thumbs): sheet.paste(im, (10 + (k % cols) * 370, 10 + (k // cols) * 650))
        sheet.save(os.path.join(OUT, "contacto.png")); print("hoja", os.path.join(OUT, "contacto.png"))
        R.CUR_T0 = 0; S[0][1].frame(S[0][1].dur - 0.4).convert("RGB").save(os.path.join(OUT, "portada.png"))
    if mode == "render":
        for nm, s in S: render_scene(nm, s, st[nm])
        open(os.path.join(OUT, "list.txt"), "w").write("".join(f"file '{nm}.mp4'\n" for nm, _ in S))
        close = st[S[-1][0]]
        seed = sum(map(ord, SPEC["slug"])) % 997
        wav = os.path.join(OUT, "music.wav")
        subprocess.run([sys.executable, os.path.join(HERE, "musica.py"), str(total), str(round(close, 3)), str(seed), wav], check=True)
        silent = os.path.join(OUT, "video.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(OUT, "list.txt"), "-c", "copy", silent], check=True)
        final = os.path.join(OUT, SPEC.get("filename", "Reel_OLEGISAR_" + SPEC["slug"]) + ".mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                        "-af", "loudnorm=I=-14:TP=-1.5:LRA=9", "-ar", "48000", "-c:a", "aac", "-b:a", "128k", "-ac", "2", "-shortest", "-movflags", "+faststart", final], check=True)
        print("FINAL", final)
