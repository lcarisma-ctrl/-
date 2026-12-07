import pathlib
from PIL import Image, ImageDraw, ImageFont

ATT = pathlib.Path('/workspace/attachments/2026-12-07')
OURS = pathlib.Path('/workspace/downloads/ttokttok-v84')
OUT = OURS / 'compare-daonthecare.png'

DAON = [
    (pathlib.Path('/workspace/attachments/2026-12-07/IMG_8580-54cf62ef5be34313a542ea276dfd521f.jpg'), '다온더케어 · 홈'),
    (pathlib.Path('/workspace/attachments/2026-12-07/IMG_8582-b221bbf7d002443bb82c4bd3d478ab8c.jpg'), '다온더케어 · 전문가 카드'),
    (pathlib.Path('/workspace/attachments/2026-12-07/IMG_8574-5f0d1d1dcfea4e548ede6afbc6a076e8.jpg'), '다온더케어 · 평가 리포트'),
]
MINE = [
    (OURS / 'v84-live-390-home.png', '똑똑쌤 v84 · 홈'),
    (OURS / 'v84-live-390-booking-schedule.png', '똑똑쌤 v84 · 정기 스케줄이 예약 슬롯을 정한다'),
    (OURS / 'v84-live-390-schedule-form.png', '똑똑쌤 v84 · 선생님 정기 스케줄 등록'),
]

H = 1180          # 각 폰 이미지 높이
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
fs = font(15)

y = PAD
for r, labels in zip(rows, [DAON, MINE]):
    x = PAD
    for im, (_, label) in zip(r, labels):
        d.text((x + 2, y + 10), label, fill=INK, font=f)
        canvas.paste(im, (x, y + LABEL_H))
        x += im.width + GAP
    y += H + LABEL_H + 18

canvas.save(OUT, 'PNG')
print(OUT, canvas.size)
