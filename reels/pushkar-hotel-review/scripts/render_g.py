import json, math, subprocess, sys, numpy as np, onnxruntime as ort
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

S = '/tmp/claude-0/-home-user-automation/30a7b273-6306-55c3-bec0-ca5f0409b214/scratchpad'
U = '/root/.claude/uploads/30a7b273-6306-55c3-bec0-ca5f0409b214/'
W, H, FPS = 1080, 1920, 30
DUR = 54.60
MODE = sys.argv[1] if len(sys.argv) > 1 else 'full'   # full | stills
OUT = sys.argv[2] if len(sys.argv) > 2 else S + '/video_noaudio.mp4'

F = lambda n, s: ImageFont.truetype(f'{S}/fonts/{n}.ttf', s)
SAFFRON = (255, 196, 46); ORANGE = (255, 122, 26); WHITE = (255, 255, 255)

def clamp(x, a=0., b=1.): return max(a, min(b, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease_io(x): x = clamp(x); return x * x * (3 - 2 * x)
def back(x):
    x = clamp(x); c1 = 1.9; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2

# ---------------- segmentation (A-roll text-behind) ----------------
sess = ort.InferenceSession(S + '/src/u2net_human_seg.onnx', providers=['CPUExecutionProvider'])
def seg(im):
    x = np.asarray(im.resize((320, 320), Image.BILINEAR)).astype(np.float32) / 255.
    x = (x - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
    o = sess.run(None, {sess.get_inputs()[0].name: x.transpose(2, 0, 1)[None].astype(np.float32)})[0][0, 0]
    o = (o - o.min()) / (o.max() - o.min() + 1e-8)
    return Image.fromarray((o * 255).astype(np.uint8)).resize(im.size, Image.BILINEAR).filter(ImageFilter.GaussianBlur(2))

# ---------------- sources ----------------
photos = {}
def photo(k):
    if k not in photos:
        photos[k] = (Image.open(f'{S}/gprep/{k}.jpg'), Image.open(f'{S}/gprep/{k}_m.png'))
    return photos[k]

def photo_frame(k, z, cx, cy):
    im, m = photo(k)
    s0 = max(W / im.width, H / im.height)
    ww, hh = W / (s0 * z), H / (s0 * z)
    x0 = clamp(cx * im.width - ww / 2, 0, im.width - ww); y0 = clamp(cy * im.height - hh / 2, 0, im.height - hh)
    box = (x0, y0, x0 + ww, y0 + hh)
    return im.resize((W, H), Image.BILINEAR, box=box), m.resize((W, H), Image.BILINEAR, box=box)

class Pipe:
    def __init__(self, args):
        self.p = subprocess.Popen(['ffmpeg', '-v', 'error'] + args + ['-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
        self.last = None
    def read(self):
        b = self.p.stdout.read(W * H * 3)
        if len(b) == W * H * 3: self.last = Image.frombytes('RGB', (W, H), b)
        return self.last

class _D:
    def read(self): return None
aroll = _D()
DELOGO = 'delogo=x=60:y=255:w=290:h=90,'
PV = f'fps={FPS},scale={W}:{H}'
VSRC = {
    'room': ('/tmp/claude-0/-home-user-automation/30a7b273-6306-55c3-bec0-ca5f0409b214/scratchpad/gh/drive/IMG_9279.MOV', 0.0, PV), 'buf': ('/tmp/claude-0/-home-user-automation/30a7b273-6306-55c3-bec0-ca5f0409b214/scratchpad/gh/drive/IMG_9280.MOV', 0.0, PV), 'food': ('/tmp/claude-0/-home-user-automation/30a7b273-6306-55c3-bec0-ca5f0409b214/scratchpad/gh/drive/IMG_9284.MOV', 0.0, PV),
    'night': ('/tmp/claude-0/-home-user-automation/30a7b273-6306-55c3-bec0-ca5f0409b214/scratchpad/gh/drive/IMG_9224.MOV', 0.0, PV), 'lobby': ('/tmp/claude-0/-home-user-automation/30a7b273-6306-55c3-bec0-ca5f0409b214/scratchpad/gh/drive/IMG_9290.MOV', 0.0, PV),
    'drone': ('/tmp/claude-0/-home-user-automation/30a7b273-6306-55c3-bec0-ca5f0409b214/scratchpad/gh/drive/DJI_20261119145441_0002_D.MP4', 0.0, f"fps={FPS},scale=-2:{H},crop={W}:{H}:'(iw-{W})*(0.12+0.76*t/4.2)':0"),
}
def vspec(src):
    n, off = src.split('@'); p, ss, vf = VSRC[n]; return p, ss + float(off), vf
vpipes = {}
def vframe(shot):
    key = (shot[0], shot[3])
    if key not in vpipes:
        path, ss, vf = vspec(shot[3])
        vpipes[key] = Pipe(['-ss', str(ss), '-i', path, '-vf', vf])
    return vpipes[key].read()
def grab(path, ss, vf):
    b = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(ss), '-i', path, '-vf', vf, '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    return Image.frombytes('RGB', (W, H), b[:W * H * 3])

words = json.load(open(S + '/gwords.json'))

# ---------------- shot list ----------------
# (start, end, kind, src, z0, z1, (cx0,cy0), (cx1,cy1))
SHOTS = [
    (0.00, 1.51, 'photo', 'pool3', 1.15, 1.02, (.5, .5), (.5, .5)),
    (1.51, 3.38, 'video', 'room@0.0', 1.00, 1.08, None, None),
    (3.38, 5.94, 'photo', 'facade_low', 1.12, 1.00, (.5, .5), (.5, .5)),
    (5.94, 8.82, 'video', 'buf@0.5', 1.00, 1.08, None, None),
    (8.82, 10.12, 'video', 'food@0.5', 1.05, 1.15, None, None),
    (10.12, 12.86, 'video', 'night@0.8', 1.00, 1.06, None, None),
    (12.86, 15.25, 'photo', 'woman', 1.00, 1.10, (.5, .45), (.5, .42)),
    (15.25, 17.55, 'photo', 'front', 1.08, 1.00, (.5, .5), (.5, .5)),
    (17.55, 20.90, 'photo', 'poolpair', 1.00, 1.10, (.5, .5), (.5, .5)),
    (20.90, 23.20, 'video', 'lobby@3.5', 1.00, 1.06, None, None),
    (23.20, 25.03, 'photo', 'lobby', 1.08, 1.00, (.5, .5), (.5, .5)),
    (25.03, 28.37, 'video', 'buf@6.0', 1.00, 1.06, None, None),
    (28.37, 30.86, 'video', 'buf@14.0', 1.04, 1.12, None, None),
    (30.86, 34.08, 'video', 'food@3.0', 1.00, 1.10, None, None),
    (34.08, 36.22, 'photo', 'stairs', 1.00, 1.08, (.5, .5), (.5, .45)),
    (36.22, 39.58, 'video', 'room@8.0', 1.00, 1.06, None, None),
    (39.58, 41.92, 'video', 'lobby@8.0', 1.00, 1.05, None, None),
    (41.92, 44.98, 'video', 'drone@0.0', 1.00, 1.00, None, None),
    (44.98, 46.65, 'photo', 'balc_mtn', 1.08, 1.00, (.5, .5), (.5, .5)),
    (46.65, 49.20, 'photo', 'mid', 1.00, 1.10, (.5, .5), (.5, .45)),
    (49.20, 50.80, 'photo', 'pool3b', 1.08, 1.00, (.5, .5), (.5, .5)),
    (50.80, DUR + 1, 'photo', 'balc_pool', 1.00, 1.08, (.5, .5), (.5, .5)),
]
CUTS = [s[0] for s in SHOTS[1:]]

def zoom_img(img, z):
    if abs(z - 1) < 1e-3: return img
    ww, hh = W / z, H / z
    return img.resize((W, H), Image.BILINEAR, box=((W - ww) / 2, (H - hh) / 2 * 0.8, (W + ww) / 2, (H - hh) / 2 * 0.8 + hh))

# ---------------- grading ----------------
xs = np.arange(256) / 255.
curve = np.clip(xs + 0.06 * np.sin(np.pi * (xs - 0.5)), 0, 1)
LUT_R = (np.clip(curve * 1.035 + 0.01, 0, 1) * 255).astype(np.uint8)
LUT_G = (np.clip(curve * 1.0, 0, 1) * 255).astype(np.uint8)
LUT_B = (np.clip(curve * 0.95, 0, 1) * 255).astype(np.uint8)
LUT = list(LUT_R) + list(LUT_G) + list(LUT_B)
yy, xx = np.mgrid[0:H, 0:W]
vig = 1 - 0.38 * np.clip(((xx - W / 2) / (W * .62)) ** 2 + ((yy - H / 2) / (H * .58)) ** 2, 0, 1.4) ** 1.6
VIG = Image.fromarray((np.clip(vig, 0, 1) * 255).astype(np.uint8))
from PIL import ImageEnhance
def grade(img):
    img = img.point(LUT)
    img = ImageEnhance.Color(img).enhance(1.15)
    return ImageChops.multiply(img, Image.merge('RGB', [VIG] * 3))

# ---------------- drawing helpers ----------------
def rr_mask(size, r):
    m = Image.new('L', size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), r, fill=255); return m

def glass(frame, box, r=36, alpha=1.0, tint=(255, 255, 255), tint_a=0.16, blur=22, border=True):
    """Frosted glass panel on `frame` (RGB Image) in place."""
    x0, y0, x1, y1 = [int(v) for v in box]
    x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, W), min(y1, H)
    if x1 - x0 < 4 or y1 - y0 < 4 or alpha <= 0.01: return
    w, h = x1 - x0, y1 - y0
    # shadow
    sh = Image.new('L', (w + 80, h + 80), 0)
    ImageDraw.Draw(sh).rounded_rectangle((40, 52, 40 + w, 52 + h), r, fill=int(110 * alpha))
    sh = sh.filter(ImageFilter.GaussianBlur(18))
    frame.paste(Image.new('RGB', sh.size, (0, 0, 0)), (x0 - 40, y0 - 40), sh)
    pad = blur * 2
    big = frame.crop((x0 - pad, y0 - pad, x1 + pad, y1 + pad)).filter(ImageFilter.GaussianBlur(blur))
    reg = big.crop((pad, pad, pad + w, pad + h))
    reg = Image.blend(reg, Image.new('RGB', (w, h), tint), tint_a)
    reg = ImageEnhance.Brightness(reg).enhance(1.06)
    # top sheen gradient
    g = Image.linear_gradient('L').resize((w, h)).point(lambda v: int(max(0, 70 - v * 0.45)))
    reg.paste(Image.new('RGB', (w, h), WHITE), (0, 0), g)
    m = rr_mask((w, h), r)
    if alpha < 1: m = m.point(lambda v: int(v * alpha))
    frame.paste(reg, (x0, y0), m)
    if border:
        lay = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        d.rounded_rectangle((1, 1, w - 2, h - 2), r, outline=(255, 255, 255, int(150 * alpha)), width=3)
        d.rounded_rectangle((4, 4, w - 5, h - 5), r - 3, outline=(255, 255, 255, int(40 * alpha)), width=2)
        frame.paste(lay, (x0, y0), lay)

def text_layer(txt, font, fill=WHITE, stroke=0, stroke_fill=(0, 0, 0), shadow=True, spacing=0):
    """RGBA image of text with soft shadow. supports letter spacing."""
    tmp = ImageDraw.Draw(Image.new('L', (1, 1)))
    if spacing:
        ws = [tmp.textlength(c, font=font) + spacing for c in txt]; tw = int(sum(ws) - spacing)
    else:
        tw = int(tmp.textlength(txt, font=font))
    asc, desc = font.getmetrics(); th = asc + desc
    P = 30 + stroke
    img = Image.new('RGBA', (tw + 2 * P, th + 2 * P), (0, 0, 0, 0))
    def draw_on(d, col, sw, sf, off=(0, 0)):
        if spacing:
            x = P
            for c, cw in zip(txt, ws):
                d.text((x + off[0], P + off[1]), c, font=font, fill=col, stroke_width=sw, stroke_fill=sf); x += cw
        else:
            d.text((P + off[0], P + off[1]), txt, font=font, fill=col, stroke_width=sw, stroke_fill=sf)
    if shadow:
        sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
        draw_on(ImageDraw.Draw(sh), (0, 0, 0, 150), stroke + 2, (0, 0, 0, 150), (0, 6))
        img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(9)))
    draw_on(ImageDraw.Draw(img), fill, stroke, stroke_fill)
    return img

def paste_c(frame, lay, cx, cy, scale=1.0, alpha=1.0):
    if alpha <= 0.01 or scale <= 0.01: return
    if abs(scale - 1) > 1e-3:
        lay = lay.resize((max(1, int(lay.width * scale)), max(1, int(lay.height * scale))), Image.BICUBIC)
    if alpha < 1:
        a = lay.getchannel('A').point(lambda v: int(v * alpha)); lay = lay.copy(); lay.putalpha(a)
    frame.paste(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)), lay)

def gradient_text(txt, font, c1, c2, spacing=0, stroke=0):
    base = text_layer(txt, font, WHITE, stroke=0, shadow=False, spacing=spacing)
    g = Image.linear_gradient('L').resize(base.size)
    col = Image.composite(Image.new('RGBA', base.size, c2 + (255,)), Image.new('RGBA', base.size, c1 + (255,)), g)
    col.putalpha(base.getchannel('A'))
    return col

def wt(word, after=0.0):
    for o in words:
        if o['s'] >= after - 1e-6 and o['w'].lower().strip(',.!…') == word.lower(): return o['s']
    raise KeyError(word)

# ---------------- big titles (text-behind-subject) ----------------
fA = lambda s: F('Anton-Regular', s)
TITLES = {}
def big_title(key):
    if key in TITLES: return TITLES[key]
    if key == '3LOG':
        lay = gradient_text('3 LOG', fA(380), (255, 236, 150), (255, 110, 30), spacing=8)
    elif key == 'PRICE':
        lay = gradient_text('₹3,505', F('PoppinsBlack-Regular', 250), (255, 236, 150), (255, 110, 30), spacing=4)
    if lay.width > W + 40: lay = lay.resize((W + 40, int(lay.height * (W + 40) / lay.width)), Image.LANCZOS)
    TITLES[key] = lay; return lay

def behind(frame, mask, items):
    """items: list of (layer, cx, cy, scale, alpha). Draw behind subject using mask."""
    if not items: return frame
    bg = frame.copy()
    for lay, cx, cy, sc, al in items:
        # glow
        paste_c(bg, lay, cx, cy, sc, al)
    return Image.composite(frame, bg, mask)

# ---------------- captions ----------------
CAP_FONT = F('PoppinsBlack-Regular', 74)
pages = []
cur = []
for i, o in enumerate(words):
    if cur and (o['g'] != cur[-1]['g'] or len(cur) >= 3 or sum(len(x['w']) for x in cur) + len(o['w']) > 17):
        pages.append(cur); cur = []
    cur.append(o)
pages.append(cur)
for i, p in enumerate(pages):
    nxt = pages[i + 1][0]['s'] if i + 1 < len(pages) else DUR
    p_end = min(nxt, p[-1]['e'] + 0.6)
    p.append({'_ps': p[0]['s'] - 0.05, '_pe': p_end})

cap_cache = {}
def word_img(w, state, hl):
    key = (w, state, hl)
    if key in cap_cache: return cap_cache[key]
    txt = w.upper()
    if state == 'active':
        col = SAFFRON if not hl else (255, 150, 40)
    elif hl:
        col = (255, 214, 120)
    elif state == 'done':
        col = WHITE
    else:
        col = (255, 255, 255, 150)
    lay = text_layer(txt, CAP_FONT, col, stroke=4, stroke_fill=(40, 20, 0), shadow=True)
    cap_cache[key] = lay; return lay

def draw_captions(frame, t, cy=1390):
    for p in pages:
        meta = p[-1]; ws = p[:-1]
        if not (meta['_ps'] <= t < meta['_pe']): continue
        k = ease((t - meta['_ps']) / 0.16)
        out = clamp((meta['_pe'] - t) / 0.08)
        imgs = []
        for o in ws:
            st = 'active' if o['s'] <= t < o['e'] + 0.04 else ('done' if t >= o['e'] else 'todo')
            imgs.append((o, st, word_img(o['w'], st, o['hl'])))
        gap = -40
        h = imgs[0][2].height
        sc = 0.86 + 0.14 * back(k)
        scs = []
        for o, st, im in imgs:
            ws_ = sc
            if st == 'active':
                pk = clamp((t - o['s']) / 0.12)
                ws_ = sc * (1.06 + 0.12 * math.sin(math.pi * min(pk, 1)))
            scs.append(ws_)
        total = sum(im.width * s_ + gap * sc for (_, _, im), s_ in zip(imgs, scs)) - gap * sc
        bw, bh = total - 24 * sc, 130 * sc
        glass(frame, (W / 2 - bw / 2, cy - bh / 2, W / 2 + bw / 2, cy + bh / 2), r=int(40 * sc),
              alpha=k * out, tint=(30, 20, 10), tint_a=0.28, blur=18)
        x = W / 2 - total / 2
        for (o, st, im), s_ in zip(imgs, scs):
            dy = -6 if st == 'active' else 0
            paste_c(frame, im, x + im.width * s_ / 2, cy + dy, s_, k * out)
            x += im.width * s_ + gap * sc
        break

# ---------------- overlays ----------------
fM = lambda s: F('Montserrat-Black', s)
fMb = lambda s: F('Montserrat-Bold', s)
fP = lambda s: F('PoppinsExtraBold-Regular', s)
fY = lambda s: F('YatraOne-Regular', s)
LCACHE = {}
def L(key, fn):
    if key not in LCACHE: LCACHE[key] = fn()
    return LCACHE[key]

def chip(frame, txt, cx, cy, t0, t, t1=None, dot=SAFFRON, size=40):
    if t < t0: return
    k = ease((t - t0) / 0.25)
    out = 1 if t1 is None else clamp((t1 - t) / 0.2)
    if out <= 0: return
    lay = L(('chip', txt, size), lambda: text_layer(txt, fMb(size), WHITE, shadow=False, spacing=4))
    w = lay.width + 40; h = size + 52
    x = cx - w / 2 + (1 - k) * 60
    glass(frame, (x, cy - h / 2, x + w, cy + h / 2), r=h // 2, alpha=k * out, tint=(20, 20, 20), tint_a=0.25)
    d = ImageDraw.Draw(frame)
    d.ellipse((x + 26, cy - 9, x + 44, cy + 9), fill=dot)
    paste_c(frame, lay, x + w / 2 + 18, cy + 2, 1, k * out)

def check_icon(frame, cx, cy, k):
    r = 30
    d = ImageDraw.Draw(frame)
    if k <= 0:
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(255, 255, 255), width=4); return
    rr = r * (0.6 + 0.4 * back(k))
    d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=(255, 170, 30))
    pts = [(cx - 13, cy + 1), (cx - 3, cy + 11), (cx + 15, cy - 11)]
    d.line(pts, fill=(255, 255, 255), width=7, joint='curve')

def draw_bookmark(frame, cx, cy, s, fillk):
    d = ImageDraw.Draw(frame)
    w, h = 70 * s, 95 * s
    poly = [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx, cy + h / 2 - 26 * s), (cx - w / 2, cy + h / 2)]
    if fillk > 0: d.polygon(poly, fill=SAFFRON)
    d.line(poly + [poly[0]], fill=WHITE, width=int(7 * s), joint='curve')

def bubble_icon(frame, cx, cy, s):
    d = ImageDraw.Draw(frame)
    r = 34 * s
    d.ellipse((cx - r, cy - r * 0.85, cx + r, cy + r * 0.85), outline=WHITE, width=int(6 * s))
    d.polygon([(cx - r * 0.5, cy + r * 0.55), (cx - r * 0.9, cy + r * 1.1), (cx - r * 0.05, cy + r * 0.78)], fill=WHITE)

def viewfinder(frame, t, t0):
    d = ImageDraw.Draw(frame)
    m, L_ = 70, 110
    for (x, y, sx, sy) in [(m, 250, 1, 1), (W - m, 250, -1, 1), (m, 1650, 1, -1), (W - m, 1650, -1, -1)]:
        d.line([(x, y + sy * L_), (x, y), (x + sx * L_, y)], fill=WHITE, width=7)
    if int(t * 2) % 2 == 0: d.ellipse((m + 30, 290, m + 62, 322), fill=(255, 50, 50))
    rec = L(('rec',), lambda: text_layer('REC', fMb(38), WHITE, shadow=False))
    paste_c(frame, rec, m + 130, 306)
    d.line([(W / 2 - 40, H / 2), (W / 2 + 40, H / 2)], fill=(255, 255, 255), width=3)
    d.line([(W / 2, H / 2 - 40), (W / 2, H / 2 + 40)], fill=(255, 255, 255), width=3)

def brand_tag(frame, t):
    lay = L(('brand',), lambda: text_layer('HOW IS TRAVELLERS LIFE', fMb(30), WHITE, shadow=False, spacing=3))
    w = lay.width + 30; h = 66
    x = W / 2 - w / 2; y = 120
    glass(frame, (x, y, x + w, y + h), r=33, tint=(20, 20, 20), tint_a=0.2, blur=14)
    d = ImageDraw.Draw(frame)
    paste_c(frame, lay, W / 2 + 14, y + h / 2 + 1)
    d.ellipse((x + 20, y + h / 2 - 8, x + 36, y + h / 2 + 8), fill=SAFFRON)

def progress(frame, t):
    d = ImageDraw.Draw(frame)
    d.rectangle((0, 0, W, 9), fill=(0, 0, 0))
    d.rectangle((0, 0, int(W * t / DUR), 9), fill=SAFFRON)

T_KAMRA = wt('kamra', 12.8); T_ADU = wt('adults'); T_TOT = wt('₹3,505', 15.0); T_SAAF = wt('saaf'); T_LUX = wt('luxury')
T_UNL2 = wt('unlimited', 25.0); T_KHA = wt('khaayein'); T_CHH = wt('chhodein'); T_AUTO = wt('auto'); T_COM = wt('comment'); T_FOL = wt('follow')
T_MENU = wt('menu'); T_ITEMS = wt('items')
T_COM = wt('Comment'); T_FOL = wt('follow')
fPB = lambda s_: F('PoppinsBlack-Regular', s_)

def stamp(frame, t, t0, t1, key, txt, y, col=(215, 30, 40, 235), size=110, rot=-4):
    if not (t0 <= t < t1): return
    k = ease((t - t0) / 0.2); o = clamp((t1 - t) / 0.15)
    lay = L(('stl', key), lambda: text_layer(txt, fA(size), WHITE, shadow=False, spacing=3))
    w = lay.width - 20; h = int(size * 1.36)
    pill = Image.new('RGBA', (int(w), h), (0, 0, 0, 0)); ImageDraw.Draw(pill).rounded_rectangle((0, 0, w - 1, h - 1), 40, fill=col)
    pill.alpha_composite(lay, (int((w - lay.width) / 2), int((h - lay.height) / 2) + 4))
    pill = pill.rotate(rot, expand=True, resample=Image.BICUBIC)
    paste_c(frame, pill, W / 2, y, 1.3 - 0.3 * back(k), k * o)

def title_card(frame, t, t0, t1, top, main, y0, w=860, font=None, tint=(30, 15, 5)):
    if not (t0 <= t < t1): return
    k = ease((t - t0) / 0.35); o = clamp((t1 - t) / 0.2)
    ch = 220; x0 = W / 2 - w / 2; y = y0 - (1 - k) * 60
    glass(frame, (x0, y, x0 + w, y + ch), r=46, alpha=k * o, tint=tint, tint_a=0.32)
    l1 = L(('tc1', top), lambda: text_layer(top, fMb(40), WHITE, shadow=False, spacing=12))
    l2 = L(('tc2', main), lambda: gradient_text(main, font or fA(92), (255, 230, 120), (255, 120, 30), spacing=3))
    if l2.width - 60 > w - 40: l2 = l2.resize((w - 40 + 60, int(l2.height * (w - 40 + 60) / l2.width)), Image.LANCZOS)
    paste_c(frame, l1, W / 2, y + 62, 1, k * o); paste_c(frame, l2, W / 2, y + 145, 1, k * o)

def big_front(frame, t, t0, t1, key, txt, font, y, c1=(255, 255, 255), c2=(255, 200, 90), pop=True):
    if not (t0 <= t < t1): return
    k = ease((t - t0) / 0.3); o = clamp((t1 - t) / 0.15)
    lay = L(('bf', key), lambda: gradient_text(txt, font, c1, c2, spacing=4))
    sh = L(('bfs', key), lambda: text_layer(txt, font, (40, 15, 0), stroke=8, stroke_fill=(40, 15, 0), shadow=True, spacing=4))
    sc = 0.75 + 0.25 * back(k) if pop else 1
    paste_c(frame, sh, W / 2, y, sc, k * o); paste_c(frame, lay, W / 2, y, sc, k * o)

def overlays(frame, t, mask):
    items = []
    if t < 1.51 and mask is not None:
        k = ease(t / 0.35)
        items.append((big_title('3LOG'), W / 2, 560, 1.25 - 0.25 * k, k))
    if 3.38 <= t < 5.94 and mask is not None:
        k = ease((t - 3.45) / 0.35)
        items.append((big_title('PRICE'), W / 2, 560, 0.8 + 0.2 * back(k), k))
    if mask is not None and items: frame = behind(frame, mask, items)

    if t < 1.51:
        lay = L(('h0',), lambda: text_layer('PUSHKAR HOTEL REVIEW', fM(54), WHITE, shadow=True, spacing=8))
        paste_c(frame, lay, W / 2, 255, 1, ease(t / 0.3))
    title_card(frame, t, 1.6, 3.35, 'EK KAMRA', 'SUPER DELUXE', 250, w=780)
    if 3.38 <= t < 5.94:
        lay = L(('h1',), lambda: text_layer('SIRF', fM(64), WHITE, shadow=True, spacing=14))
        paste_c(frame, lay, W / 2, 300, 1, ease((t - 3.4) / 0.3))
        chip(frame, 'TOTAL • 3 ADULTS', W / 2, 1790, 3.7, t, 5.9)
    title_card(frame, t, 6.0, 8.8, 'SUBAH KA', 'BREAKFAST BUFFET', 250, w=900)
    stamp(frame, t, 8.82, 10.08, 'unl', 'UNLIMITED!', 420, col=(230, 110, 20, 240), size=120)
    title_card(frame, t, 10.2, 12.82, 'PUSHKAR ME HUM RUKE', 'HOTEL GOLDEN HERITANCE', 240, w=960)
    if 12.86 <= t < 17.55:
        k = ease((t - 12.95) / 0.35); o = clamp((17.5 - t) / 0.2)
        cw, ch = 900, 440; x0 = W / 2 - cw / 2; y0 = 210 + (1 - k) * 60
        glass(frame, (x0, y0, x0 + cw, y0 + ch), r=46, alpha=k * o, tint=(25, 12, 4), tint_a=0.34)
        l0 = L(('bk0',), lambda: gradient_text('BOOKED ON MAKEMYTRIP', fA(70), (255, 230, 120), (255, 120, 30), spacing=3))
        paste_c(frame, l0, W / 2, y0 + 78, 1, k * o)
        for i, (nm, tt) in enumerate([('SUPER DELUXE ROOM', T_KAMRA), ('3 ADULTS', T_ADU), ('TOTAL: ₹3,505', T_TOT)]):
            kk = ease((t - tt) / 0.3) if t >= tt else 0
            yy_ = y0 + 175 + i * 88
            if k * o > 0.3:
                check_icon(frame, x0 + 95, yy_, kk)
                ln = L(('bk', nm), lambda nm=nm, i=i: text_layer(nm, fP(50), WHITE if i < 2 else SAFFRON, shadow=False, spacing=2))
                paste_c(frame, ln, x0 + 150 + ln.width / 2 - 30, yy_ + 4, 1, k * o * (0.55 + 0.45 * kk))
    if 17.55 <= t < 20.90:
        title_card(frame, t, 17.65, 20.85, 'HAR AADMI KA KHARCHA', '₹1,168 SIRF!', 230, w=820, font=fPB(88))
        chip(frame, '₹3,505 ÷ 3 = 1200 SE BHI KAM', W / 2, 560, 18.2, t, 20.85)
    if 20.90 <= t < 25.03:
        for i, (nm, tt) in enumerate([('RECEPTION', 21.2), ('SAAF-SUTHRA', T_SAAF - 0.1), ('LUXURY FEEL', T_LUX - 0.1)]):
            lay = L(('ch', nm, 44), lambda nm=nm: text_layer(nm, fMb(44), WHITE, shadow=False, spacing=4))
            chip(frame, nm, 70 + (lay.width + 40) / 2, 290 + i * 122, tt, t, 24.98, size=44)
    stamp(frame, t, T_UNL2 - 0.15, 28.32, 'unl2', 'UNLIMITED BUFFET', 400, col=(230, 110, 20, 240), size=104, rot=3)
    if 28.37 <= t < 30.86:
        for i, (nm, tt) in enumerate([('ITNA ACHHA MENU', T_MENU - 0.4), ('ITNE SAARE ITEMS', T_ITEMS - 0.4)]):
            lay = L(('ch', nm, 44), lambda nm=nm: text_layer(nm, fMb(44), WHITE, shadow=False, spacing=4))
            chip(frame, nm, 70 + (lay.width + 40) / 2, 290 + i * 122, tt, t, 30.82, size=44)
    big_front(frame, t, T_KHA - 0.1, 34.04, 'kha', 'KYA KHAAYEIN?', fA(130), 330)
    big_front(frame, t, T_CHH - 0.1, 34.04, 'chh', 'KYA CHHODEIN?', fA(130), 480, c2=(255, 150, 60))
    stamp(frame, t, 34.12, 36.18, 'hon', 'HONEST REVIEW', 400, col=(205, 30, 40, 240), size=110)
    title_card(frame, t, 36.3, 39.54, 'DHYAAN DEIN', 'SAFAAI BEHTAR HO SAKTI THI', 240, w=980, font=fA(76), tint=(90, 10, 10))
    title_card(frame, t, 39.65, 41.88, 'PRO TIP', 'PEHLE KAMRA DEKHO', 240, w=860)
    if 41.92 <= t < 46.65:
        title_card(frame, t, 42.0, 46.6, 'PUSHKAR LAKE', '1.5 - 2 KM DOOR', 240, w=780)
        chip(frame, 'AUTO / E-RICKSHAW LEGA', W / 2, 560, T_AUTO - 0.2, t, 46.6, size=44)
    title_card(frame, t, 46.72, 49.16, 'PUSHKAR JAA RAHE HO?', 'FREE TRAVEL GUIDE', 240, w=900)
    if 49.20 <= t < 50.80:
        s_ = 1 + 0.05 * math.sin((t - 49.2) * 2 * math.pi * 1.6) if t > T_COM else 1
        k = ease((t - 49.25) / 0.25)
        l1 = L(('cm1',), lambda: text_layer('COMMENT', fMb(50), WHITE, shadow=False, spacing=6))
        l2 = L(('cm2g',), lambda: gradient_text('"PUSHKAR"', fA(96), (255, 230, 120), (255, 120, 30), spacing=4))
        inner = 70 + 20 + (l1.width - 60) + 24 + (l2.width - 60)
        cw, ch = (inner + 90) * s_, 150 * s_; x0 = W / 2 - cw / 2; y0 = 250 + (1 - k) * 60
        glass(frame, (x0, y0, x0 + cw, y0 + ch), r=int(ch / 2), alpha=k, tint=(30, 15, 5), tint_a=0.35)
        x = x0 + 45 * s_
        if k > 0.3: bubble_icon(frame, x + 35 * s_, y0 + ch / 2, s_)
        x += 90 * s_
        paste_c(frame, l1, x + (l1.width - 60) * s_ / 2, y0 + ch / 2 + 2, s_, k); x += (l1.width - 60 + 24) * s_
        paste_c(frame, l2, x + (l2.width - 60) * s_ / 2, y0 + ch / 2 + 2, s_, k)
        chip(frame, 'GUIDE SEEDHA DM ME', W / 2, 470, 49.5, t, 50.78)
    if t >= 50.80:
        k = ease((t - 50.9) / 0.4)
        cw, ch = 900, 300; x0 = W / 2 - cw / 2; y0 = 1250 + (1 - k) * 60
        glass(frame, (x0, y0, x0 + cw, y0 + ch), r=50, alpha=k, tint=(30, 15, 5), tint_a=0.3)
        l1 = L(('e1',), lambda: text_layer('FOLLOW', fMb(42), WHITE, shadow=False, spacing=18))
        l2 = L(('e2',), lambda: gradient_text('HOW IS TRAVELLERS LIFE', fA(84), (255, 230, 120), (255, 120, 30), spacing=3))
        l3 = L(('e3g',), lambda: text_layer('sachche travel reviews ke liye', fP(38), WHITE, shadow=False))
        paste_c(frame, l1, W / 2, y0 + 60, 1, k); paste_c(frame, l2, W / 2, y0 + 145, 1, k); paste_c(frame, l3, W / 2, y0 + 235, 1, k)
    return frame


# ---------------- main loop ----------------
def shot_at(t):
    for s in SHOTS:
        if s[0] <= t < s[1]: return s
    return SHOTS[-1]

def render(t, aroll_img, sheesh_img=None):
    s = shot_at(t)
    if s[2] == 'video': sheesh_img = vframe(s)
    st, en, kind, src, z0, z1, c0, c1 = s
    p = (t - st) / (en - st if en < DUR else DUR - st)
    pe = ease_io(p)
    z = z0 + (z1 - z0) * pe
    # punch-in at cut
    dt = t - st
    punch = 1 + 0.10 * (1 - ease(dt / 0.25)) if st > 0 else 1
    mask = None
    if kind == 'photo':
        cx = c0[0] + (c1[0] - c0[0]) * pe; cy = c0[1] + (c1[1] - c0[1]) * pe
        frame, mask = photo_frame(src, z * punch, cx, cy)
    elif kind == 'aroll':
        # subtle handheld + zoom
        frame = zoom_img(aroll_img, z * punch)
    else:
        frame = zoom_img(sheesh_img, (z0 + (z1 - z0) * pe) + (punch - 1))
    frame = grade(frame)
    frame = overlays(frame, t, mask)
    # flash at cut
    fl = 0
    for c in CUTS:
        if 0 <= t - c < 0.12: fl = max(fl, 0.55 * (1 - (t - c) / 0.12))
    for c in (3.38, 8.82, 34.08):
        if 0 <= t - c < 0.15: fl = max(fl, 0.8 * (1 - (t - c) / 0.15))
    if fl > 0: frame = Image.blend(frame, Image.new('RGB', (W, H), (255, 248, 235)), fl)
    if t >= 0.15: brand_tag(frame, t) if not (t >= 50.8) else None
    draw_captions(frame, t, CAPY.get(s[0], 1390))
    progress(frame, t)
    # fade in/out
    if t < 0.15: frame = Image.blend(Image.new('RGB', (W, H)), frame, t / 0.15)
    return frame

# ---------------- face-aware caption placement ----------------
import cv2, os
CASC = [cv2.CascadeClassifier(cv2.data.haarcascades + n) for n in ('haarcascade_frontalface_default.xml', 'haarcascade_profileface.xml')]
def faces(img):
    g = cv2.cvtColor(np.asarray(img.resize((540, 960))), cv2.COLOR_RGB2GRAY)
    g = cv2.equalizeHist(g)
    out = []
    for c in CASC:
        for flip in (False, True):
            gg = cv2.flip(g, 1) if flip else g
            for (x, y, w, h) in c.detectMultiScale(gg, 1.08, 7, minSize=(34, 34)):
                if flip: x = 540 - x - w
                out.append((x * 2, (y - 0.45 * h) * 2, (x + w) * 2, (y + h * 1.3) * 2))
    return out
RESERVED = [
    (0, 1.51, 150, 780), (1.51, 3.38, 150, 500), (3.38, 5.94, 150, 780), (3.38, 5.94, 1720, 1860), (5.94, 8.82, 150, 500), (8.82, 10.12, 300, 540),
    (10.12, 12.86, 140, 500), (12.86, 17.55, 150, 680), (17.55, 20.9, 150, 620), (20.9, 25.03, 220, 580), (25.03, 28.37, 300, 500), (28.37, 30.86, 220, 460),
    (30.86, 34.08, 250, 560), (34.08, 36.22, 300, 500), (36.22, 39.58, 140, 500), (39.58, 41.92, 140, 500), (41.92, 46.65, 140, 620), (46.65, 49.2, 140, 500),
    (49.2, 50.8, 220, 520), (50.8, 99, 1180, 1580)]
CANDS = [1390, 1530, 1250, 1110, 1630, 960, 820, 330]
def base_for(shot, t):
    st, en, kind, src, z0, z1, c0, c1 = shot
    pe = ease_io((t - st) / ((min(en, DUR)) - st)); z = z0 + (z1 - z0) * pe
    if kind == 'photo':
        cx = c0[0] + (c1[0] - c0[0]) * pe; cy = c0[1] + (c1[1] - c0[1]) * pe
        return photo_frame(src, z, cx, cy)
    if kind == 'aroll':
        return zoom_img(grab(U + '193c93de-Aamer.mp4', t, f'scale={W}:{H}'), z)
    path, ss, vf = vspec(src)
    return zoom_img(grab(path, ss + t - st, vf.replace(f'fps={FPS},', '')), z)
CAPY = {}
cache_f = S + '/gcapy.json'
if os.path.exists(cache_f) and os.path.getmtime(cache_f) > os.path.getmtime(__file__):
    CAPY = {float(k): v for k, v in json.load(open(cache_f)).items()}
else:
    for sh in SHOTS:
        st, en = sh[0], min(sh[1], DUR)
        boxes = []
        if sh[2] == 'aroll':
            CAPY[st] = 1390; continue
        for f in (0.1, 0.35, 0.6, 0.9):
            b = base_for(sh, st + (en - st) * f)
            if isinstance(b, tuple):
                img, m = b; ma = np.asarray(m)
                for bx in faces(img):
                    cx_, cy_ = int((bx[0] + bx[2]) / 2), int(min(H - 1, (bx[1] + bx[3]) / 2))
                    if ma[cy_, min(W - 1, cx_)] > 128: boxes.append(bx)
            else:
                boxes += faces(b)
        res = [(a, b) for (t0, t1, a, b) in RESERVED if t0 < en and t1 > st]
        def cost(cy):
            y0, y1 = cy - 80, cy + 80
            c = sum(max(0, min(y1, b[3]) - max(y0, b[1])) for b in boxes) * 3
            c += sum(max(0, min(y1, b) - max(y0, a)) for a, b in res) * 2
            return c + abs(cy - 1390) * 0.05
        CAPY[st] = min(CANDS, key=cost)
        print('shot', st, 'faces', [tuple(int(v) for v in b) for b in boxes][:6], '->', CAPY[st], flush=True)
    json.dump(CAPY, open(cache_f, 'w'))

N = int(DUR * FPS)
if MODE == 'stills':
    ts = [float(x) for x in sys.argv[3].split(',')]
    fi = 0; want = sorted(int(x * FPS) for x in ts)
    for i in range(max(want) + 1):
        a = aroll.read(); t = i / FPS
        if i not in want and shot_at(t)[2] == 'video': vframe(shot_at(t))
        if i in want:
          fr = render(t, a)
          if i in want:
            fr.save(f'{S}/frames/still_{t:05.2f}.jpg', quality=88); print('still', t, flush=True)
    sys.exit()

enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                        '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', OUT], stdin=subprocess.PIPE)
for i in range(N):
    t = i / FPS
    a = aroll.read()
    enc.stdin.write(render(t, a).tobytes())
    if i % 150 == 0: print('frame', i, '/', N, flush=True)
enc.stdin.close(); enc.wait()
print('done')
