"""Generate every texture, palette, fog table, sprite and glyph for the SNES-CD demo as a C header."""
import sys, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

rng = np.random.default_rng(7)
out = []
FONT_BOLD = str(Path(sys.argv[2]) / 'DejaVuSans-Bold.ttf')
FONT_OBL = str(Path(sys.argv[2]) / 'DejaVuSans-BoldOblique.ttf')

def carray(name, data, ctype='uint8_t', align=4):
    data = np.asarray(data).ravel()
    vals = ','.join(str(int(v)) for v in data)
    out.append(f'static const {ctype} {name}[{len(data)}] __attribute__((aligned({align}))) = {{{vals}}};')

def rgb555(img, key_mask=None):
    a = np.asarray(img.convert('RGB')).astype(np.int32)
    v = (a[..., 0] >> 3) | ((a[..., 1] >> 3) << 5) | ((a[..., 2] >> 3) << 10)
    if key_mask is not None:
        v = np.where(key_mask, 0x8000, v)
    return v.astype(np.uint16)

def periodic_noise(n, power=2.2, seed=0):
    r = np.random.default_rng(seed)
    f = np.fft.fftfreq(n)
    fx, fy = np.meshgrid(f, f)
    k = np.sqrt(fx ** 2 + fy ** 2); k[0, 0] = 1
    spec = (r.standard_normal((n, n)) + 1j * r.standard_normal((n, n))) / k ** power
    spec[0, 0] = 0
    x = np.real(np.fft.ifft2(spec))
    return (x - x.min()) / (x.max() - x.min())

def quantize_scene(images, fog_rgb, levels=32, colors=256):
    """Joint palette for a scene plus fog tables mapping (level, index) -> index."""
    tiles = []
    for im in images:
        a = np.asarray(im.convert('RGB')).astype(np.float32)
        tiles.append(a.reshape(-1, 3))
        for k in (8, 16, 24, 31):
            t = k / (levels - 1)
            tiles.append((a * (1 - t) + np.array(fog_rgb) * t).reshape(-1, 3)[::7])
    pix = np.concatenate(tiles).astype(np.uint8)
    side = int(math.ceil(math.sqrt(len(pix))))
    pad = np.zeros((side * side, 3), np.uint8); pad[:len(pix)] = pix
    mosaic = Image.fromarray(pad.reshape(side, side, 3))
    q = mosaic.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pal = np.array(q.getpalette()[:colors * 3], np.float32).reshape(colors, 3)
    def nearest(c):
        d = ((pal[None, :, :] - c[:, None, :]) ** 2).sum(-1)
        return d.argmin(1)
    fog = np.zeros((levels, colors), np.uint8)
    for k in range(levels):
        t = k / (levels - 1)
        fog[k] = nearest(pal * (1 - t) + np.array(fog_rgb, np.float32) * t)
    def index(im):
        a = np.asarray(im.convert('RGB')).astype(np.float32).reshape(-1, 3)
        res = np.empty(len(a), np.uint8)
        for s in range(0, len(a), 4096):
            res[s:s + 4096] = nearest(a[s:s + 4096])
        return res.reshape(im.size[1], im.size[0])
    return pal.astype(np.uint8), fog, index

# ----------------------------------------------------------------- flight scene
N = 256
h = periodic_noise(N, 1.9, 3)
h = 0.65 * h + 0.35 * periodic_noise(N, 1.2, 4)
detail = periodic_noise(N, 0.9, 5)
ground = np.zeros((N, N, 3), np.float32)
stops = [(0.00, (18, 40, 96)), (0.34, (24, 74, 140)), (0.42, (46, 126, 170)), (0.45, (214, 196, 140)),
         (0.50, (98, 156, 64)), (0.62, (52, 112, 46)), (0.74, (96, 92, 70)), (0.84, (138, 130, 120)),
         (0.92, (236, 238, 244)), (1.01, (255, 255, 255))]
for (a, ca), (b, cb) in zip(stops, stops[1:]):
    m = (h >= a) & (h < b)
    t = ((h - a) / (b - a))[..., None]
    ground[m] = (np.array(ca) * (1 - t) + np.array(cb) * t)[m]
# farm fields on gentle lowland, checker-ish for motion readability
yy, xx = np.mgrid[0:N, 0:N]
fields = ((xx // 16 + yy // 16) % 2 == 0) & (h > 0.5) & (h < 0.6)
ground[fields] *= np.array([1.12, 1.05, 0.7])
ground *= (0.85 + 0.3 * detail)[..., None]
# a runway
run = (abs(xx - 128) < 5) & (yy > 40) & (yy < 120)
ground[run] = (70, 70, 78)
ground[run & (abs(xx - 128) < 1) & ((yy // 6) % 2 == 0)] = (240, 240, 230)
ground = np.clip(ground, 0, 255).astype(np.uint8)
ground_img = Image.fromarray(ground)

SKY_W, SKY_H = 256, 64
sy = np.linspace(0, 1, SKY_H)[:, None]
sky = np.zeros((SKY_H, SKY_W, 3), np.float32)
top, mid, hor = np.array([40, 70, 160]), np.array([110, 150, 220]), np.array([250, 210, 170])
sky[:] = np.where(sy < 0.6, top * (1 - sy / 0.6) + mid * (sy / 0.6), mid * (1 - (sy - 0.6) / 0.4) + hor * ((sy - 0.6) / 0.4))[:, None, :] * np.ones((1, SKY_W, 1))
cl = periodic_noise(256, 1.6, 9)[:SKY_H * 2:2, :]
cloud = np.clip((cl - 0.55) * 4, 0, 1) * np.clip(1 - abs(sy - 0.55) * 2.2, 0, 1)
sky = sky * (1 - cloud[..., None] * 0.85) + np.array([255, 245, 240]) * cloud[..., None] * 0.85
# far mountains silhouette in the bottom rows
mx = np.arange(SKY_W)
ridge = SKY_H - 6 - (np.sin(mx / 256 * 2 * np.pi * 3) * 3 + np.sin(mx / 256 * 2 * np.pi * 7 + 1) * 2 + 4)
for x in range(SKY_W):
    r0 = int(ridge[x])
    sky[r0:, x] = sky[r0:, x] * 0.25 + np.array([120, 120, 160]) * 0.75
sky_img = Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8))
HAZE = (240, 214, 186)
pal, fog, index = quantize_scene([ground_img, sky_img], HAZE)
carray('flight_pal', pal)
carray('flight_fog', fog)
carray('flight_ground', index(ground_img))
carray('flight_sky', index(sky_img))

# ----------------------------------------------------------------- corridor scene
def brick():
    im = Image.new('RGB', (64, 64), (60, 40, 34)); d = ImageDraw.Draw(im)
    for row in range(8):
        off = 8 if row % 2 else 0
        for col in range(-1, 4):
            x0 = col * 16 + off
            c = tuple(int(v) for v in np.array([150, 78, 56]) * (0.8 + 0.35 * rng.random()))
            d.rectangle([x0 + 1, row * 8 + 1, x0 + 15, row * 8 + 7], fill=c)
    a = np.asarray(im).astype(np.float32) * (0.85 + 0.3 * periodic_noise(64, 1.0, 11))[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def tech():
    im = Image.new('RGB', (64, 64), (48, 56, 70)); d = ImageDraw.Draw(im)
    d.rectangle([2, 2, 61, 61], outline=(90, 104, 124))
    d.rectangle([6, 6, 57, 28], fill=(30, 36, 48), outline=(110, 126, 150))
    for i in range(6):
        d.rectangle([9 + i * 8, 10, 13 + i * 8, 24], fill=[(60, 220, 160), (220, 180, 60), (90, 160, 255)][i % 3])
    for y in range(34, 58, 6):
        d.line([6, y, 57, y], fill=(70, 80, 98))
    d.ellipse([44, 40, 54, 50], fill=(230, 70, 70))
    a = np.asarray(im).astype(np.float32) * (0.9 + 0.2 * periodic_noise(64, 1.3, 12))[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def stone():
    n = periodic_noise(64, 1.5, 13)
    a = np.stack([90 + 70 * n, 88 + 66 * n, 96 + 60 * n], -1)
    a[::16, :] *= 0.55; a[:, ::32] *= 0.55
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def sign():
    im = Image.new('RGB', (64, 64), (34, 30, 52)); d = ImageDraw.Draw(im)
    d.rectangle([3, 8, 60, 55], fill=(70, 40, 120), outline=(200, 170, 255))
    f = ImageFont.truetype(FONT_BOLD, 11)
    d.text((32, 22), 'PLAYER', font=f, fill=(255, 230, 120), anchor='mm')
    d.text((32, 34), 'TWO', font=f, fill=(255, 230, 120), anchor='mm')
    d.text((32, 46), 'START', font=f, fill=(255, 230, 120), anchor='mm')
    return im

def floor_tex():
    n = periodic_noise(64, 1.4, 14)
    a = np.stack([70 + 50 * n, 66 + 44 * n, 60 + 40 * n], -1)
    yy, xx = np.mgrid[0:64, 0:64]
    a[(xx % 32 == 0) | (yy % 32 == 0)] *= 0.5
    a[((xx // 32 + yy // 32) % 2) == 1] *= 0.85
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def ceil_tex():
    im = Image.new('RGB', (64, 64), (44, 44, 50)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 63, 63], outline=(26, 26, 30))
    d.rectangle([20, 20, 43, 43], fill=(255, 236, 190), outline=(150, 140, 120))
    return im

walls = [brick(), tech(), stone(), sign()]
fl, ce = floor_tex(), ceil_tex()
cpal, cfog, cindex = quantize_scene(walls + [fl, ce], (0, 0, 0))
carray('corr_pal', cpal)
carray('corr_fog', cfog)
# walls are stored column-major so a column is contiguous
carray('corr_walls', np.concatenate([cindex(w).T.ravel() for w in walls]))
carray('corr_floor', cindex(fl))
carray('corr_ceil', cindex(ce))

# ----------------------------------------------------------------- title / outro / poly backgrounds
W, H = 320, 224
yy, xx = np.mgrid[0:H, 0:W]
g = yy / H
bg = np.stack([10 + 40 * g, 8 + 10 * g, 30 + 60 * g], -1)
neb = periodic_noise(256, 1.7, 21)
nb = np.array(Image.fromarray((neb * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)) / 255.0
neb2 = np.array(Image.fromarray((periodic_noise(256, 1.4, 22) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)) / 255.0
space = bg + np.clip(nb - 0.45, 0, 1)[..., None] * np.array([260, 80, 220]) + np.clip(neb2 - 0.55, 0, 1)[..., None] * np.array([40, 200, 255])
for _ in range(260):
    x, y = rng.integers(0, W), rng.integers(0, H)
    b = rng.random() ** 3
    space[y, x] = np.maximum(space[y, x], 120 + 135 * b)
space_img = Image.fromarray(np.clip(space, 0, 255).astype(np.uint8))
spal, _, sindex = quantize_scene([space_img], (0, 0, 0))
carray('space_pal', spal)
carray('space_bg', sindex(space_img))

# ----------------------------------------------------------------- RGB555 sprites
# disc: 128 x 128, iridescent, transparent outside the disc and inside the hole
D = 128
yy, xx = np.mgrid[0:D, 0:D] + 0.5
cx = cy = D / 2
r = np.hypot(xx - cx, yy - cy) / (D / 2)
ang = np.arctan2(yy - cy, xx - cx)
hue = (ang / (2 * np.pi) * 2 + r * 1.3) % 1.0
import colorsys
rgb = np.zeros((D, D, 3))
for i in range(D):
    for j in range(D):
        rgb[i, j] = colorsys.hsv_to_rgb(hue[i, j], 0.35 + 0.25 * np.sin(ang[i, j] * 3) ** 2, 1.0)
silver = np.array([200, 205, 215]) / 255
shine = (np.cos(ang * 2) ** 8) * 0.7
disc = silver * (1 - 0.55) + rgb * 0.55
disc = disc * (0.65 + 0.35 * np.cos(r * 40) ** 2)[..., None] * 0.9 + shine[..., None] * 0.35
disc[(r > 0.26) & (r < 0.34)] = np.array([235, 238, 245]) / 255      # clear hub ring
disc[(r < 0.26)] = np.array([170, 175, 185]) / 255
disc[(r > 0.96)] = np.array([150, 155, 170]) / 255
disc_img = Image.fromarray(np.clip(disc * 255, 0, 255).astype(np.uint8))
carray('disc_tex', rgb555(disc_img, (r > 1.0) | (r < 0.11)), 'uint16_t')

def text_sprite(text, size, font, fill_top, fill_bottom, outline=(16, 8, 40), shadow=3, pad=6):
    f = ImageFont.truetype(font, size)
    bbox = f.getbbox(text)
    w, h = bbox[2] - bbox[0] + pad * 2 + shadow, bbox[3] - bbox[1] + pad * 2 + shadow
    mask = Image.new('L', (w, h), 0)
    ImageDraw.Draw(mask).text((pad - bbox[0], pad - bbox[1]), text, font=f, fill=255)
    m = np.asarray(mask) > 127
    from scipy import ndimage
    ring = ndimage.binary_dilation(m, iterations=2) & ~m
    sh = np.zeros_like(m); sh[shadow:, shadow:] = ndimage.binary_dilation(m, iterations=2)[:-shadow, :-shadow]
    col = np.zeros((h, w, 3), np.float32)
    t = np.linspace(0, 1, h)[:, None, None]
    grad = np.array(fill_top) * (1 - t) + np.array(fill_bottom) * t
    col[...] = grad
    col[ring] = outline
    out_img = np.where(m[..., None], col, np.where(ring[..., None], np.array(outline), np.array([10, 4, 24])))
    key = ~(m | ring | sh)
    return Image.fromarray(out_img.astype(np.uint8)), key, w, h

logo, key, lw, lh = text_sprite('SNES-CD', 52, FONT_OBL, (255, 236, 160), (240, 90, 190), shadow=4)
carray('logo_tex', rgb555(logo, key), 'uint16_t')
out.append(f'#define LOGO_W {lw}\n#define LOGO_H {lh}')

# ship: rear chase view, 48 x 28
SW, SH = 48, 28
ship = Image.new('RGB', (SW, SH), (0, 0, 0)); sd = ImageDraw.Draw(ship)
keym = Image.new('L', (SW, SH), 0); kd = ImageDraw.Draw(keym)
shapes = [
    ([(2, 20), (24, 12), (46, 20), (24, 17)], (90, 110, 160)),        # wings
    ([(14, 18), (24, 4), (34, 18), (24, 22)], (220, 226, 240)),       # body
    ([(20, 13), (24, 6), (28, 13)], (80, 200, 255)),                  # canopy
    ([(4, 20), (10, 17), (12, 21)], (240, 90, 120)), ([(44, 20), (38, 17), (36, 21)], (240, 90, 120)),
]
for poly, c in shapes:
    sd.polygon(poly, fill=c, outline=(20, 24, 40)); kd.polygon(poly, fill=255, outline=255)
sd.ellipse([20, 18, 28, 26], fill=(255, 200, 90)); kd.ellipse([20, 18, 28, 26], fill=255)
sd.ellipse([22, 20, 26, 24], fill=(255, 255, 230))
carray('ship_tex', rgb555(ship, np.asarray(keym) < 128), 'uint16_t')
out.append(f'#define SHIP_W {SW}\n#define SHIP_H {SH}')
shadow = Image.new('L', (SW, 10), 0); ImageDraw.Draw(shadow).ellipse([4, 1, 43, 8], fill=255)
carray('shadow_tex', rgb555(Image.new('RGB', (SW, 10), (30, 40, 36)), np.asarray(shadow) < 128), 'uint16_t')

# torus texture: 32 x 16 panel, 8 shade levels stacked
TW, TH = 32, 16
panel = Image.new('RGB', (TW, TH), (90, 60, 200)); pd = ImageDraw.Draw(panel)
pd.rectangle([0, 0, TW - 1, TH - 1], outline=(255, 214, 110))
pd.rectangle([2, 2, TW - 3, TH - 3], outline=(150, 110, 255))
pd.rectangle([6, 5, 13, 10], fill=(80, 240, 210)); pd.rectangle([18, 5, 25, 10], fill=(255, 110, 170))
base = np.asarray(panel).astype(np.float32)
shades = [Image.fromarray(np.clip(base * (0.32 + 0.85 * k / 7) + (k == 7) * 25, 0, 255).astype(np.uint8)) for k in range(8)]
carray('torus_tex', np.concatenate([rgb555(s_).ravel() for s_ in shades]), 'uint16_t')

# ----------------------------------------------------------------- font: ASCII 32..126, white with dark outline
f = ImageFont.truetype(str(Path(sys.argv[2]) / 'DejaVuSansCondensed-Bold.ttf'), 11)
asc, desc = f.getmetrics()
GH = asc + desc + 2
glyph_data, offsets, widths = [], [], []
pos = 0
for code in range(32, 127):
    ch = chr(code)
    adv = int(math.ceil(f.getlength(ch)))
    gw = max(adv + 2, 3)
    m = Image.new('L', (gw, GH), 0)
    ImageDraw.Draw(m).text((1, 1), ch, font=f, fill=255)
    a = np.asarray(m) > 110
    from scipy import ndimage
    ring = ndimage.binary_dilation(a, iterations=1) & ~a
    img = np.zeros((GH, gw), np.uint16)
    img[:] = 0x8000
    img[ring] = (2) | (2 << 5) | (6 << 10)
    img[a] = 31 | (31 << 5) | (31 << 10)
    offsets.append(pos); widths.append(gw)
    glyph_data.append(img.ravel()); pos += img.size
carray('font_px', np.concatenate(glyph_data), 'uint16_t')
carray('font_off', offsets, 'uint32_t')
carray('font_w', widths, 'uint8_t')
out.append(f'#define FONT_H {GH}')

# sine table, 1024 entries, Q14
carray('sin_tab', [int(round(math.sin(i * 2 * math.pi / 1024) * 16384)) for i in range(1024)], 'int16_t')

open(sys.argv[1], 'w').write('#include <stdint.h>\n' + '\n'.join(out) + '\n')
print('ok')
