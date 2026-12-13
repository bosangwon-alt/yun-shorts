import os, subprocess, wave, json
# ── 윤경식 쇼츠 제작 틀 (07편 「왕은 왜 성당에 묻혔을까」에서 만든 것) ──
# 이 파일을 편 폴더의 2_작업파일 에 render.py 로 복사하고, 아래 「편마다 바꾸는 곳」만 고친 뒤 실행한다.
#   python -I -X utf8 render.py   → video_silent.mp4, narration.wav, timing.json, 1_최종본\<편>_표지.jpg
# 필요한 것: 2_작업파일\vox\v01.wav… (record_vox.sh 결과), 3_소스\원본미리보기\L103xxxx.jpg 등 사진
# ===================== 편마다 바꾸는 곳 =====================
EPNO = '07'                       # 편 번호
CITY = '로마'                     # 왼쪽 위 작은 금색 글자(도시)
HOOK = ['왕은 왜', '성당에 묻혔을까']   # 첫 문장 동안 크게 뜨는 후크 질문(두 줄, 나레이션 받아쓰기 아님)
# 문장 번호(0부터) → (큰 숫자 또는 None, 아래 설명. '|' 는 줄바꿈)
CARDS_CFG = {1: ('1870', '교황의 나라가 무너지다'), 2: ('1929', '바티칸, 나라가 되다'), 3: (None, '이탈리아 첫 국왕|비토리오 에마누엘레 2세'), 4: ('609', '신들의 신전 → 성당')}
END_TITLE = '판테온'
END_SUB = '신과 교황, 그리고 왕이 한 지붕 아래'
HERO = os.path.join('3_소스', 'L1030627.JPG')   # 'hero' 로 부를 고화질 대표 사진(편 폴더 기준), 없으면 None
TEASE = (1.7, 2.5)                # 후크 동안 정답 장면을 미리 번쩍 보여 주는 구간(초) — 이 두 시각에 흰 번쩍임
# SHOTS 는 아래 「2) 화면」에서 문장 시작 시각 S0[i] 에 맞춰 적는다.
# =========================================================
# 나레이션 문장 파일을 한 타임라인으로 이어 붙이고, 문장 시작 시각에 맞춰 카메라 움직임을 바꾼다. 나레이션 자막은 넣지 않는다.
import numpy as np
from PIL import Image, ImageOps, ImageDraw, ImageFont, ImageFilter

WORK = os.path.dirname(os.path.abspath(__file__))
EP = os.path.dirname(WORK)
OUT = os.path.join(EP, '1_최종본')
VOX = os.path.join(WORK, 'vox')
W, H, FPS = 1080, 1920, 30
SR = 44100
LEAD, GAP, TAIL = 0.5, 0.18, 2.6   # 시작 여유, 문장 사이 쉼, 끝 카드

# 1) 나레이션 이어 붙이기 (말 앞뒤 무음 처리된 파일, 앞뒤 무음은 잘라서 쉼을 짧게)
def load_wav(p):
    with wave.open(p) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        if w.getnchannels() == 2: a = a.reshape(-1, 2).mean(1)
        return a, w.getframerate()
def trim(a, th=0.012):
    idx = np.where(np.abs(a) > th)[0]
    if len(idx) == 0: return a
    s = max(0, idx[0] - int(0.04 * SR)); e = min(len(a), idx[-1] + int(0.08 * SR))
    return a[s:e]
files = sorted(f for f in os.listdir(VOX) if f.startswith('v') and f.endswith('.wav'))
parts, starts, t = [], [], LEAD
for f in files:
    a, sr = load_wav(os.path.join(VOX, f))
    if sr != SR:
        n = int(len(a) * SR / sr); a = np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a)
    a = trim(a); starts.append(t); parts.append((t, a)); t += len(a) / SR + GAP
SPEECH_END = t - GAP
TOTAL = SPEECH_END + TAIL
vo = np.zeros(int(TOTAL * SR) + SR)
for st, a in parts:
    i = int(st * SR); vo[i:i + len(a)] += a
vo = vo[:int(TOTAL * SR)]
with wave.open(os.path.join(WORK, 'narration.wav'), 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(vo, -1, 1) * 32767).astype(np.int16).tobytes())
json.dump({'starts': starts, 'speech_end': SPEECH_END, 'total': TOTAL}, open(os.path.join(WORK, 'timing.json'), 'w'))

# 2) 화면: 판테온 바깥 → 로마 거리 → 바티칸 담장 → 판테온 정면·입구 → 내부 → 돔·구멍 (문장 시각에 맞춘 사진 무빙)
PV = os.path.join(EP, '3_소스', '원본미리보기')
_img = {}
def P(no):
    if no not in _img:
        f = os.path.join(EP, HERO) if no == 'hero' else (no if os.path.isabs(no) else os.path.join(PV, f'L1030{no}.jpg' if no.isdigit() and len(no) == 3 else no))
        im = ImageOps.exif_transpose(Image.open(f)).convert('RGB')
        _img[no] = im
    return _img[no]
S0 = starts
SHOTS = [  # (사진, 시작, 끝, (cx,cy,세로비율) 시작 → 끝)
    ('610', 0.0, 1.7, (0.50, 0.55, 1.00), (0.50, 0.45, 0.78)),
    ('627', 1.7, 2.5, (0.507, 0.446, 0.72), (0.507, 0.446, 0.56)),
    ('609', 2.5, S0[1], (0.62, 0.50, 1.00), (0.55, 0.42, 0.86)),
    ('602', S0[1], 6.6, (0.35, 0.60, 1.00), (0.60, 0.55, 0.90)),
    ('601', 6.6, S0[2], (0.50, 0.50, 1.00), (0.62, 0.45, 0.86)),
    ('658', S0[2], 12.8, (0.28, 0.55, 1.00), (0.68, 0.50, 1.00)),
    ('660', 12.8, S0[3], (0.55, 0.50, 1.00), (0.55, 0.45, 0.80)),
    ('612', S0[3], 18.8, (0.33, 0.50, 1.00), (0.55, 0.45, 0.86)),
    ('616', 18.8, S0[4], (0.50, 0.62, 1.00), (0.50, 0.35, 0.80)),
    ('624', S0[4], 24.5, (0.25, 0.40, 0.82), (0.75, 0.40, 0.82)),
    ('626', 24.5, S0[5], (0.55, 0.45, 0.90), (0.50, 0.40, 0.74)),
    ('617', S0[5], 31.5, (0.50, 0.75, 1.00), (0.50, 0.33, 0.78)),
    ('623', 31.5, S0[6], (0.50, 0.50, 1.00), (0.50, 0.45, 0.68)),
    ('hero', S0[6], S0[7], (0.507, 0.55, 1.00), (0.507, 0.446, 0.45)),
    ('628', S0[7], 1e9, (0.50, 0.45, 0.80), (0.50, 0.55, 1.00)),
]
XF = 0.25
def ease(k): return k * k * (3 - 2 * k)
def lerp(a, b, k): return a + (b - a) * k
def shot_img(sh, t):
    no, t0, t1, A, B = sh
    t1e = min(t1, SPEECH_END)
    k = ease(min(1, max(0, (t - t0) / max(0.3, t1e - t0))))
    cx, cy, hr = (lerp(A[j], B[j], k) for j in range(3))
    im = P(no); IW, IH = im.size
    ch = hr * IH; cw = ch * W / H
    if cw > IW: cw = IW; ch = cw * H / W
    x0 = min(max(cx * IW - cw / 2, 0), IW - cw); y0 = min(max(cy * IH - ch / 2, 0), IH - ch)
    return im.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.LANCZOS if ch < 1400 else Image.BILINEAR)
def frame(t):
    t = min(t, SPEECH_END)
    for i, sh in enumerate(SHOTS):
        if sh[1] <= t < sh[2] or i == len(SHOTS) - 1:
            f = shot_img(sh, t)
            if i > 0 and t - sh[1] < XF:
                f = Image.blend(shot_img(SHOTS[i - 1], t), f, (t - sh[1]) / XF)
            return f
times = starts[:]

F_SER = ImageFont.truetype('C:/Windows/Fonts/HANBatangB.ttf', 92)
F_SM = ImageFont.truetype('C:/Windows/Fonts/malgun.ttf', 34)
F_LAB = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 30)
GOLD = (226, 186, 110)
F_HOOK = ImageFont.truetype('C:/Windows/Fonts/HANBatangB.ttf', 104)
F_YEAR = ImageFont.truetype('C:/Windows/Fonts/HANBatangB.ttf', 230)
F_MID = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 50)
CARDS = CARDS_CFG
def band(lay, y0, y1, k):
    g = np.zeros((H, 1), np.float32); yy = np.arange(H)
    m = np.clip(np.minimum((yy - y0) / 120, (y1 - yy) / 120), 0, 1)
    al = Image.fromarray((m * 175 * k).astype(np.uint8).reshape(H, 1)).resize((W, H))
    dark = Image.new('RGBA', (W, H), (0, 0, 0, 255)); dark.putalpha(al)
    lay.alpha_composite(dark)
def cards(lay, t):
    d = ImageDraw.Draw(lay)
    if t < times[1]:
        k = min(1, max(0, (t - 0.15) / 0.35)); a = int(255 * k); dy = int((1 - k) * 30)
        band(lay, 1180, 1600, k)
        for j, ln in enumerate(HOOK):
            d.text((W / 2 + 4, 1300 + j * 128 + 5 + dy), ln, font=F_HOOK, fill=(0, 0, 0, int(a * 0.6)), anchor='mm')
            d.text((W / 2, 1300 + j * 128 + dy), ln, font=F_HOOK, fill=(255, 255, 255, a), anchor='mm')
        d.line((W / 2 - 80, 1555 + dy, W / 2 + 80, 1555 + dy), fill=GOLD + (a,), width=5)
        return
    for i, (yr, sub) in CARDS.items():
        if times[i] <= t < (times[i + 1] if i + 1 < len(times) else 1e9):
            k = min(1, (t - times[i]) / 0.3); a = int(255 * k); sc = 1.25 - 0.25 * k
            band(lay, 1080, 1560, k)
            y = 1250
            if yr:
                f = ImageFont.truetype('C:/Windows/Fonts/HANBatangB.ttf', int(230 * sc))
                d.text((W / 2 + 5, y + 6), yr, font=f, fill=(0, 0, 0, int(a * 0.6)), anchor='mm')
                d.text((W / 2, y), yr, font=f, fill=GOLD + (a,), anchor='mm')
                y += 170
            else:
                y = 1330
            for j, ln in enumerate(sub.split('|')):
                d.text((W / 2 + 3, y + j * 70 + 4), ln, font=F_MID, fill=(0, 0, 0, int(a * 0.6)), anchor='mm')
                d.text((W / 2, y + j * 70), ln, font=F_MID, fill=(255, 255, 255, a), anchor='mm')
            return

def label(d, t):
    a = int(255 * min(1, max(0, (t - 0.3) / 0.5)))
    d.text((70, 150), f'한 장의 세계 · {EPNO}', font=F_LAB, fill=(255, 255, 255, a))
    d.text((70, 196), CITY, font=F_SM, fill=GOLD + (a,))

def title_card(t, a_mul):
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    a = int(255 * a_mul)
    d.text((W / 2, 1460), END_TITLE, font=F_SER, fill=(255, 255, 255, a), anchor='mm')
    d.line((W / 2 - 70, 1540, W / 2 + 70, 1540), fill=GOLD + (a,), width=4)
    d.text((W / 2, 1600), END_SUB, font=F_SM, fill=(235, 235, 235, a), anchor='mm')
    d.text((W / 2, 1700), '@worldinframes.kr', font=F_SM, fill=(200, 200, 200, int(a * 0.8)), anchor='mm')
    return lay

rng = np.random.default_rng(3)
GRAIN = [Image.fromarray(rng.normal(128, 18, (H // 2, W // 2)).clip(0, 255).astype(np.uint8)).resize((W, H)).convert('RGB') for _ in range(5)]
WHITE = Image.new('RGB', (W, H), (255, 255, 255)); BLACK = Image.new('RGB', (W, H))

silent = os.path.join(WORK, 'video_silent.mp4')
p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                      '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-threads', '3', silent], stdin=subprocess.PIPE)
nfr = int(TOTAL * FPS); cover = None
END_BG = Image.blend(shot_img(SHOTS[-1], SPEECH_END), BLACK, 0.5)
for fi in range(nfr):
    t = fi / FPS
    fr = frame(min(t, SPEECH_END))
    fr = Image.blend(fr, GRAIN[fi % 5], 0.05)
    for tc in TEASE:
        if 0 <= t - tc < 0.12: fr = Image.blend(fr, WHITE, 0.6 * (1 - (t - tc) / 0.12))
    # 끝: 구멍 속 흰빛으로 빨려 들어간 뒤 다시 어두워지며 제목
    if t > SPEECH_END - 0.6:
        k = min(1, (t - (SPEECH_END - 0.6)) / 0.6); fr = Image.blend(fr, WHITE, k * 0.9)
    if t > SPEECH_END:
        k = min(1, (t - SPEECH_END) / 0.8); fr = Image.blend(fr, END_BG, k)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    if t < SPEECH_END - 0.6: label(d, t); cards(lay, t)
    fr = fr.convert('RGBA')
    fr = Image.alpha_composite(fr, lay)
    if t > SPEECH_END + 0.3: fr = Image.alpha_composite(fr, title_card(t, min(1, (t - SPEECH_END - 0.3) / 0.6)))
    fr = fr.convert('RGB')
    if fi < 6: fr = Image.blend(BLACK, fr, fi / 6)
    if t > TOTAL - 0.4: fr = Image.blend(fr, BLACK, (t - (TOTAL - 0.4)) / 0.4)
    if cover is None and t > 1.1: cover = fr.copy()
    p.stdin.write(fr.tobytes())
p.stdin.close(); p.wait()
cover.save(os.path.join(OUT, f'{EPNO}편_표지.jpg'), quality=92)
print(json.dumps({'total': TOTAL, 'starts': starts}))
