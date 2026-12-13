# 라이카 RAW(.RWL)·파나소닉 RAW 안에 들어 있는 미리보기 JPG(보통 1920x1280)를 꺼낸다. 고화질 변환 도구 없이 쓸 수 있다.
# 사용: python -I -X utf8 raw_preview.py <RAW 폴더> <저장 폴더> [시작번호] [끝번호]
#   번호는 파일 이름 끝 숫자(L1030627 → 1030627). 범위를 빼면 폴더 전부.
# 끝나면 저장 폴더에 「_모아보기.jpg」(번호 표시 썸네일 묶음)를 만든다 → 이 그림을 보고 사진을 고른다.
import sys, os, io, re
from PIL import Image, ImageDraw

def embedded(path):
    b = open(path, 'rb').read(); best = None; i = 0
    while True:
        s = b.find(b'\xff\xd8\xff', i)
        if s < 0: break
        j = s
        while True:
            e = b.find(b'\xff\xd9', j + 2)
            if e < 0 or e - s > 20_000_000: break
            try:
                im = Image.open(io.BytesIO(b[s:e + 2])); im.load()
                if best is None or im.width > best.width: best = im
                if im.width > 1000: break
            except Exception:
                pass
            j = e
        i = s + 3
    return best

def main():
    src, out = sys.argv[1], sys.argv[2]
    lo = int(sys.argv[3]) if len(sys.argv) > 3 else None
    hi = int(sys.argv[4]) if len(sys.argv) > 4 else None
    os.makedirs(out, exist_ok=True)
    names = []
    for f in sorted(os.listdir(src)):
        if not f.upper().endswith(('.RWL', '.RW2', '.DNG')): continue
        m = re.search(r'(\d+)\.', f); n = int(m.group(1)) if m else None
        if lo is not None and (n is None or n < lo or (hi is not None and n > hi)): continue
        im = embedded(os.path.join(src, f))
        if im is None: print('미리보기 없음', f); continue
        o = os.path.join(out, os.path.splitext(f)[0] + '.jpg'); im.convert('RGB').save(o, quality=92); names.append(o)
    # 모아보기
    W, Hh, cols = 240, 160, 8
    if names:
        sheet = Image.new('RGB', (W * cols, Hh * ((len(names) + cols - 1) // cols)), 'white'); d = ImageDraw.Draw(sheet)
        for k, p in enumerate(names):
            im = Image.open(p); im.thumbnail((W, Hh)); x, y = (k % cols) * W, (k // cols) * Hh
            sheet.paste(im, (x, y)); d.text((x + 3, y + 3), os.path.basename(p)[-8:-4], fill='red')
        sheet.save(os.path.join(out, '_모아보기.jpg'), quality=85)
    print('꺼낸 사진', len(names), '장 →', out)

if __name__ == '__main__':
    main()
