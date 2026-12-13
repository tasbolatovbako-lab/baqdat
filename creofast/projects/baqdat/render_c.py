#!/usr/bin/env python3
"""Жобаның өз стилі: render_b үстінен патч.
  - шрифт: Playfair Display (субтитр, хук, стикер), алтын акцент
  - хук: қара шыны панель + алтын жиек, fade in/out
  - «бес оригинал» тұсында 4 парфюм карточкасы (assets/bottles/1..4.(png|jpg) болса — сурет)
  - фон музыкасы + whoosh/sparkle, бәрі 15% деңгейде
Іске қосу: cd <жоба>; RAZBOR_WORK=$PWD/ RAZBOR_SRC=$PWD/src/ python3 render_c.py 1
"""
import sys, os, glob, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
ENGINE = os.path.expanduser('~/creofast-kit/engine')
sys.path.insert(0, ENGINE)
import render_b as B           # render_b импорт кезінде R-ді патчтайды
import render as R
import fx

ST = HERE + 'style/'
GOLD = (226, 192, 120)
CREAM = (250, 244, 232)
MIX = 0.15                     # музыка/эффект деңгейі (дауысқа қатысты)

# ---------- шрифттер ----------
_fc = {}
WMAP = {'Thin': 400, 'ExtraLight': 400, 'Light': 400, 'Regular': 400, 'Medium': 500, 'SemiBold': 600,
        'Bold': 700, 'ExtraBold': 800, 'Black': 900}
def pf(w, s, italic=False, fam='PlayfairDisplay'):
    k = (w, s, italic, fam)
    if k not in _fc:
        f = ImageFont.truetype(ST + f'{fam}{"-Italic" if italic else ""}[wght].ttf', s)
        try: f.set_variation_by_axes([WMAP.get(w, w) if isinstance(w, str) else w])
        except Exception: pass
        _fc[k] = f
    return _fc[k]
R.font = lambda w, s: pf(w, s)

# ---------- субтитр ----------
_sc = {}
def sub_img(words, dark=False):
    key = tuple(words)
    if key in _sc: return _sc[key]
    size = 60
    fr, fb = pf(600, size), pf(800, size)
    sp = fr.getlength(' ')
    import re
    parts = [(re.sub(r'(?<=\d)(?=(\d{3})+(?!\d))', ' ', w.lower() if w not in R.KEEP else w), b) for w, b in words]
    widths = [(fb if b else fr).getlength(w) for w, b in parts]
    tw = sum(widths) + sp * (len(parts) - 1)
    pad = 34
    im = Image.new('RGBA', (int(tw + pad * 2), size + pad * 2 + 24), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); x = pad
    for (w, b), ww in zip(parts, widths):
        d.text((x, pad), w, font=fb if b else fr, fill=(GOLD if b else CREAM) + (255,))
        x += ww + sp
    a = im.getchannel('A')
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    sh.putalpha(a.filter(ImageFilter.GaussianBlur(7)).point(lambda v: min(255, int(v * 1.9))))
    sh2 = Image.new('RGBA', im.size, (0, 0, 0, 0)); sh2.alpha_composite(sh, (0, 4))
    out = Image.alpha_composite(sh2, im)
    arr = np.asarray(out).astype(np.float32)
    _sc[key] = (arr[..., :3], arr[..., 3:] / 255)
    return _sc[key]
R.sub_img = sub_img

# ---------- хук ----------
def hook_img(txt):
    f = pf(700, 58); fi = pf(600, 60, italic=True)
    maxw = 760
    # соңғы сөз («бірақ…») алтын курсивпен бөлек жолда
    words = txt.split(); last = words[-1]; body = ' '.join(words[:-1])
    lines = R.wrap(body, f, maxw)
    lh = 74
    tw = max([f.getlength(l) for l in lines] + [fi.getlength(last)])
    padx, pady = 64, 56
    bw = int(tw + padx * 2); bh = int(lh * (len(lines) + 1) + pady * 2 + 34)
    S = 2
    im = Image.new('RGBA', (bw * S, bh * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, bw * S - 1, bh * S - 1), radius=26 * S, fill=(12, 10, 8, 205))
    d.rounded_rectangle((10 * S, 10 * S, bw * S - 1 - 10 * S, bh * S - 1 - 10 * S), radius=20 * S, outline=GOLD + (255,), width=2 * S)
    im = im.resize((bw, bh), Image.LANCZOS); d = ImageDraw.Draw(im)
    y = pady
    for l in lines:
        d.text((bw / 2, y), l, font=f, fill=CREAM + (255,), anchor='ma'); y += lh
    # алтын сызықша-ою
    cy = y + 20
    d.line((bw / 2 - 150, cy, bw / 2 - 40, cy), fill=GOLD + (255,), width=2)
    d.line((bw / 2 + 40, cy, bw / 2 + 150, cy), fill=GOLD + (255,), width=2)
    d.polygon([(bw / 2, cy - 7), (bw / 2 + 7, cy), (bw / 2, cy + 7), (bw / 2 - 7, cy)], fill=GOLD + (255,))
    d.text((bw / 2, cy + 18), last, font=fi, fill=GOLD + (255,), anchor='ma')
    sh = Image.new('RGBA', (bw + 80, bh + 80), (0, 0, 0, 0))
    m = Image.new('L', sh.size, 0); ImageDraw.Draw(m).rounded_rectangle((40, 52, 40 + bw, 52 + bh), radius=26, fill=140)
    sh.paste((0, 0, 0, 255), (0, 0), m.filter(ImageFilter.GaussianBlur(18)))
    sh.alpha_composite(im, (40, 40))
    arr = np.asarray(sh).astype(np.float32)
    return arr[..., :3], arr[..., 3:] / 255
R.hook_img = hook_img

# ---------- сан стикері (қара шыны + алтын) ----------
def stat_img(big, small, col=None, acc=None):
    fb, fs = pf(700, 104), pf(500, 42, italic=True, fam='CormorantGaramond')
    d0 = ImageDraw.Draw(Image.new('RGB', (10, 10)))
    wb = d0.textlength(big, font=fb); ws = d0.textlength(small, font=fs) if small else 0
    W_ = int(max(wb, ws) + 110); H_ = 170 + (58 if small else 0)
    card = fx.rgba_card(W_, H_, (14, 12, 10, 225), 30); d = ImageDraw.Draw(card)
    d.rounded_rectangle((8, 8, W_ - 9, H_ - 9), radius=24, outline=GOLD + (255,), width=2)
    if '₸' in big:
        num = big.replace('₸', '').strip(); ft = R.ImageFont.truetype(os.path.expanduser('~/creofast-kit/fonts/Montserrat-SemiBold.ttf'), 92)
        wn, wt = d.textlength(num + ' ', font=fb), d.textlength('₸', font=ft); x = (W_ - wn - wt) / 2
        d.text((x, 92), num, font=fb, fill=CREAM, anchor='lm'); d.text((x + wn, 96), '₸', font=ft, fill=GOLD, anchor='lm')
    else: d.text((W_ / 2, 92), big, font=fb, fill=CREAM, anchor='mm')
    if small: d.text((W_ / 2, 178), small, font=fs, fill=GOLD, anchor='mm')
    return fx.shadowed(card, 30)
fx.stat_img = stat_img

# ---------- парфюм карточкалары ----------
BOTTLES = [('TOM FORD', 'Ombré Leather'), ('LOUIS VUITTON', "L'Immensité"),
           ('PARFUMS DE MARLY', 'Layton'), ('CREED', 'Oud Zarian')]
BDIR = HERE + '../../assets/bottles/'
CW, CH, GAP, ROW_Y = 236, 360, 14, 640
def bottle_card(i):
    brand, name = BOTTLES[i]
    S = 2; w, h = CW * S, CH * S
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius=22 * S, fill=255)
    pics = sorted(glob.glob(BDIR + f'{i + 1}.*'))
    pics = [p for p in pics if p.lower().endswith(('.png', '.jpg', '.jpeg', '.webp'))]
    if pics:
        ph = Image.open(pics[0]).convert('RGBA')
        k = max(w / ph.width, (h - 120 * S) / ph.height)
        ph = ph.resize((int(ph.width * k), int(ph.height * k)), Image.LANCZOS)
        bg = Image.new('RGBA', (w, h), (245, 240, 230, 255))
        bg.alpha_composite(ph, ((w - ph.width) // 2, max(0, (h - 120 * S - ph.height) // 2)))
        im.paste(bg, (0, 0), m)
        d = ImageDraw.Draw(im)
        d.rectangle((0, h - 120 * S, w, h), fill=(14, 12, 10, 235))
        ty = h - 92 * S
    else:
        bg = Image.new('RGBA', (w, h), (0, 0, 0, 0)); gd = ImageDraw.Draw(bg)
        for yy in range(h):  # қара-қоңыр градиент
            c = int(18 + 22 * yy / h); gd.line((0, yy, w, yy), fill=(c + 6, c, c - 6 if c > 6 else 0, 232))
        im.paste(bg, (0, 0), m)
        d = ImageDraw.Draw(im)
        # бөтелке силуэті (алтын сызық)
        cx, by = w / 2, 60 * S
        d.rounded_rectangle((cx - 26 * S, by, cx + 26 * S, by + 40 * S), radius=6 * S, outline=GOLD + (255,), width=2 * S)
        d.rectangle((cx - 12 * S, by + 40 * S, cx + 12 * S, by + 56 * S), outline=GOLD + (255,), width=2 * S)
        d.rounded_rectangle((cx - 62 * S, by + 56 * S, cx + 62 * S, by + 190 * S), radius=18 * S, outline=GOLD + (255,), width=2 * S)
        d.line((cx - 40 * S, by + 110 * S, cx + 40 * S, by + 110 * S), fill=GOLD + (160,), width=1 * S)
        d.line((cx - 40 * S, by + 140 * S, cx + 40 * S, by + 140 * S), fill=GOLD + (160,), width=1 * S)
        ty = h - 104 * S
    d.rounded_rectangle((5 * S, 5 * S, w - 1 - 5 * S, h - 1 - 5 * S), radius=18 * S, outline=GOLD + (255,), width=1 * S)
    fbn = pf(600, 19 * S, fam='CormorantGaramond'); fnm = pf(700, 30 * S, italic=True)
    bl = brand
    while fbn.getlength(bl) > w - 30 * S: fbn = pf(600, int(fbn.size * 0.92), fam='CormorantGaramond')
    d.text((w / 2, ty), bl, font=fbn, fill=GOLD + (255,), anchor='ma')
    fn = fnm
    while fn.getlength(name) > w - 30 * S: fn = pf(700, int(fn.size * 0.92), italic=True)
    d.text((w / 2, ty + 34 * S), name, font=fn, fill=CREAM + (255,), anchor='ma')
    im = im.resize((CW, CH), Image.LANCZOS)
    out = Image.new('RGBA', (CW + 60, CH + 60), (0, 0, 0, 0))
    sm = Image.new('L', out.size, 0); ImageDraw.Draw(sm).rounded_rectangle((30, 42, 30 + CW, 42 + CH), radius=22, fill=150)
    out.paste((0, 0, 0, 255), (0, 0), sm.filter(ImageFilter.GaussianBlur(14)))
    out.alpha_composite(im, (30, 30))
    arr = np.asarray(out).astype(np.float32)
    return arr[..., :3], arr[..., 3:] / 255
CARDS = None
BOT = None   # (t0, t1)
BH, BGAP, ROW_Y = 360, 22, 640

def ease(u): u = max(0.0, min(1.0, u)); return 1 - (1 - u) ** 3
def bottle_imgs():
    out = []
    for p in sorted(glob.glob(BDIR + '*.png'), key=lambda x: os.path.basename(x)):
        im = Image.open(p).convert('RGBA')
        im = im.resize((max(1, int(im.width * BH / im.height)), BH), Image.LANCZOS)
        pad = 40
        c = Image.new('RGBA', (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
        sh = Image.new('L', c.size, 0); sh.paste(im.getchannel('A'), (pad, pad + 14))
        c.paste((0, 0, 0, 255), (0, 0), sh.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.55)))
        c.alpha_composite(im, (pad, pad))
        arr = np.asarray(c).astype(np.float32)
        out.append((arr[..., :3], arr[..., 3:] / 255, im.width))
    return out

def draw_bottles(fr, t):
    global CARDS
    if BOT is None or not (BOT[0] <= t < BOT[1]): return
    if CARDS is None: CARDS = bottle_imgs()
    if not CARDS: return
    tot = sum(c[2] for c in CARDS) + BGAP * (len(CARDS) - 1)
    k0 = min(1.0, 1040 / tot); x = (R.W - tot * k0) / 2
    for i, (rgb, a, w) in enumerate(CARDS):
        cx = x + w * k0 / 2; x += (w + BGAP) * k0
        u = ease((t - BOT[0] - 0.08 * i) / 0.35)
        k = min(u, ease((BOT[1] - t) / 0.25))
        if k <= 0: continue
        R.blend(fr, rgb, a * k, cx, ROW_Y + 70 * (1 - u))

# ---------- compose: хук fade + бөтелкелер ----------
_bc = R.compose          # render_b.compose
def compose(v, t, cards, cfg, hook):
    if t < R.HOOK_T:
        k = min(ease(t / 0.3), ease((R.HOOK_T - t) / 0.3))
        hook = (hook[0], hook[1] * k)
    fr = _bc(v, t, cards, cfg, hook)
    if BOT and BOT[0] <= t < BOT[1]:
        fr = fr.copy() if not fr.flags.writeable else fr
        draw_bottles(fr, t)
    return fr
R.compose = compose

_mc = R.make_cards
def make_cards(toks, brk, t, total, keys):
    global BOT
    cards = _mc(toks, brk, t, total, keys)
    c = next((c for c in cards if any(w.lower().startswith('бес') for w, _ in c[2])), None) \
        or next((c for c in cards if any('оригинал' in w.lower() for w, _ in c[2])), None)
    if c:
        t0 = c[0] + 0.05
        nfx = min([x[0] for x in B.FXS if x[0] > t0] + [total])
        BOT = (t0, min(t0 + 2.8, nfx))
        print(f'  bottles {BOT[0]:6.2f}-{BOT[1]:6.2f}', flush=True)
    return cards
R.make_cards = make_cards

# ---------- аудио: музыка + эффекттер 15% ----------
def _load(path, total=None):
    raw = subprocess.run([R.FF, '-v', 'error', '-i', path, '-ac', '2', '-ar', str(R.SR), '-f', 's16le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).reshape(-1, 2).astype(np.float32)
def rms(x): return float(np.sqrt(np.mean(x ** 2)) + 1e-6)

_ba = R.build_audio
def build_audio(n, pcs, total, path):
    _ba(n, pcs, total, path)
    with wave.open(path) as w: voice = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).astype(np.float32)
    act = voice[np.abs(voice).max(1) > 800]
    vr = rms(act if len(act) else voice); vpk = float(np.percentile(np.abs(voice), 99.9))
    N_ = len(voice); out = voice.copy()
    def sfx(name, t0, gain=MIX * 2.2):
        s = _load(ST + name); s = s * (vpk / (np.abs(s).max() + 1)) * gain
        o = int(t0 * R.SR); e = min(N_, o + len(s))
        if o < N_: out[o:e] += s[:e - o]
    if BOT: sfx('sparkle.mp3', max(0, BOT[0] - 0.1))
    for x in B.FXS: sfx('whoosh.mp3', max(0, x[0] - 0.25))
    sfx('whoosh.mp3', 0.0, MIX * 1.6)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(R.SR)
        w.writeframes(np.clip(out, -32768, 32767).astype(np.int16).tobytes())
    print(f'  audio: voice rms {vr:.0f}, sfx only', flush=True)
R.build_audio = build_audio

if __name__ == '__main__':
    R.main()
