import pathlib
from PIL import Image, ImageDraw, ImageFont

ATT = pathlib.Path('/workspace/attachments/2026-12-07')
OURS = pathlib.Path('/workspace/downloads/ttokttok-v85')
OUT = OURS / 'compare-daonthecare.png'

DAON = [
    (ATT / 'IMG_8580-54cf62ef5be34313a542ea276dfd521f.jpg', '다온더케어 · 홈'),
    (ATT / 'IMG_8582-b221bbf7d002443bb82c4bd3d478ab8c.jpg', '다온더케어 · 전문가 카드'),
    (ATT / 'IMG_8574-5f0d1d1dcfea4e548ede6afbc6a076e8.jpg', '다온더케어 · 운동평가'),
]
MINE = [
    (OURS / 'v85-live-390-home.png', '똑똑쌤 v85 · 홈(가격 34px)'),
    (OURS / 'v85-live-390-teachers.png', '똑똑쌤 v85 · 찾기(필터 접기→첫 카드)'),
    (OURS / 'v85-live-390-pass.png', '똑똑쌤 v85 · 회차권 가격(20px)'),
]

H = 1180
GAP = 22
PAD = 26
LABEL_H = 46
BG = (232, 234, 238)
INK = (24, 27, 33)


def font(size):
    for p in ['/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf',
              '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf']:
        if pathlib.Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def load(path):
    im = Image.open(path).convert('RGB')
    w = int(im.width * H / im.height)
    return im.resize((w, H), Image.LANCZOS)


rows = [[load(p) for p, _ in DAON], [load(p) for p, _ in MINE]]
row_w = [sum(i.width for i in r) + GAP * (len(r) - 1) for r in rows]
W = max(row_w) + PAD * 2
Ht = PAD * 2 + len(rows) * (H + LABEL_H) + 18
canvas = Image.new('RGB', (W, Ht), BG)
d = ImageDraw.Draw(canvas)
f = font(20)

y = PAD
for r, labels in zip(rows, [DAON, MINE]):
    x = PAD
    for im, (_, label) in zip(r, labels):
        d.text((x + 2, y + 10), label, fill=INK, font=f)
        canvas.paste(im, (x, y + LABEL_H))
        x += im.width + GAP
    y += H + LABEL_H + 18

canvas.save(OUT)
print('saved', OUT, canvas.size)
