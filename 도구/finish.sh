#!/usr/bin/env bash
# 마무리 한 번에: 배경음악 고르기 → 나레이션+음악 섞기 → 완성본·올리기용(10MB 이하) 사본 → 장면 모음 그림 → 검토 화면
# 사용: bash finish.sh "<편 폴더>" <편번호> <파일이름_제목> [음악분위기] [채널]
#   예: bash finish.sh "H:/.../2026-12-13_07편_판테온의하늘창" 07 판테온의하늘창 밝은_팝 개인인스타
# 음악 분위기: 밝은_팝·경쾌_정보·힙합_트렌디(신나고 경쾌) / 여행_감성·감동_따뜻·웅장_시네마·미스터리_반전 등 (bgm.py 목록)
set -eu
EP="$1"; NO="$2"; NAME="$3"; MOOD="${4:-밝은_팝}"; CH="${5:-개인인스타}"
W="$EP/2_작업파일"; O="$EP/1_최종본"; cd "$W"
PY="/c/Users/windo/AppData/Local/Programs/Python/Python313/python.exe"
TOT=$("$PY" -I -c "import json;print(round(json.load(open('timing.json'))['total'],2))")
"$PY" -I -X utf8 "H:/홍보 마케팅 운영/배경음악_창고/bgm.py" 고르기 --대본 대본.txt --초 "$TOT" --출력 music.wav --채널 "$CH" --분위기 "$MOOD" | tail -1
ffmpeg -y -loglevel error -threads 3 -i video_silent.mp4 -i narration.wav -i music.wav -filter_complex \
 "[1:a]highpass=f=70,acompressor=threshold=-20dB:ratio=3,volume=1.5,asplit=2[vo][vk];[2:a]volume=0.32[mu];[mu][vk]sidechaincompress=threshold=0.03:ratio=5:attack=20:release=350[duck];[duck][vo]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5[a]" \
 -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -t "$TOT" -movflags +faststart "$O/${NO}편_${NAME}.mp4"
# 올리기용 사본: 길이에 맞춰 9MB 안쪽 비트레이트
VB=$("$PY" -I -c "print(int(min(2000, 9*8*1024/float('$TOT') - 140)))")
ffmpeg -y -loglevel error -threads 3 -i "$O/${NO}편_${NAME}.mp4" -c:v libx264 -b:v ${VB}k -maxrate $((VB*12/10))k -bufsize $((VB*2))k -preset slow -c:a aac -b:a 128k -movflags +faststart "$O/${NO}편_올리기용_용량축소.mp4"
# 장면 모음(16장) — 직접 열어 글씨 겹침·얼굴·하얗게 날아간 화면 확인
rm -f _f_*.jpg
for k in $(seq 0 15); do t=$("$PY" -I -c "print(round(($k+0.5)*float('$TOT')/16,2))"); ffmpeg -y -loglevel error -ss "$t" -i video_silent.mp4 -frames:v 1 -vf scale=200:-1 "_f_$(printf %02d $k).jpg"; done
"$PY" -I -c "
from PIL import Image
import glob
fs=sorted(glob.glob('_f_*.jpg'));s=Image.new('RGB',(200*8,356*2))
for i,f in enumerate(fs): s.paste(Image.open(f),((i%8)*200,(i//8)*356))
s.save('장면모음.jpg')"; rm -f _f_*.jpg
"$PY" -I -X utf8 "C:/Users/windo/bosangwon_tools/make_review.py" "$O" "윤경식 쇼츠 ${NO}편 — ${NAME}" | tail -1
ls -l "$O" | awk '{print $5,$9}'
echo "다음: 2_작업파일\\장면모음.jpg 를 열어 확인 → 검토.html 을 preview_server.py(빈 포트)로 열어 내부창에 띄우기"
