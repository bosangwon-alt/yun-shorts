#!/usr/bin/env bash
# 대본.txt(한 줄 = 한 문장)를 문장별 vNN.wav로 녹음 → 잡음완전제거 → 말앞뒤무음 까지 한 번에.
# 사용: bash record_vox.sh "<편 폴더>/2_작업파일"   (그 안의 대본.txt를 읽어 vox/ 에 만든다)
# 목소리: 마이크로소프트 인준(단단한 자연 음성), 빠르기 +22% — 일레븐랩스는 쓰지 않는다(2026-12-13 대표님).
set -u
W="$1"; V="$W/vox"; mkdir -p "$V"; cd "$V" || exit 1
PY="/c/Users/windo/AppData/Local/Programs/Python/Python313/python.exe"
VOICE="${VOICE:-ko-KR-InJoonNeural}"; RATE="${RATE:-+22%}"
i=0
while IFS= read -r line || [ -n "$line" ]; do
  [ -z "$line" ] && continue
  i=$((i+1)); n=$(printf "%02d" $i); ok=0
  for t in 1 2 3 4 5 6; do
    "$PY" -m edge_tts --voice "$VOICE" --rate="$RATE" --text "$line" --write-media "v$n.mp3" 2>/dev/null
    if ffmpeg -y -loglevel error -i "v$n.mp3" -ar 44100 -ac 1 "v$n.wav" 2>/dev/null; then ok=1; break; fi
    sleep 4
  done
  echo "$n 녹음=$ok $(ffprobe -v error -show_entries format=duration -of csv=p=0 v$n.wav 2>/dev/null)초  $line"
done < "$W/대본.txt"
rm -f ./*.mp3
VP="H:/ls_work/tts/venv/Scripts/python.exe"
"$VP" "H:/ls_work/tts/잡음완전제거.py" "$V" | tail -1
"$VP" "H:/ls_work/tts/말앞뒤무음.py" "$V" | tail -1
# 따로 튀는 짧은 소리 검사(이름을 NN.wav로 바꾼 사본에서)
T="$W/_scan"; rm -rf "$T"; mkdir -p "$T"; for f in "$V"/v*.wav; do b=$(basename "$f"); cp "$f" "$T/${b#v}"; done
"$VP" "H:/ls_work/tts/scan_lines.py" "$T"; rm -rf "$T"
echo "녹음·잡음 처리 끝 (위에 scan 줄이 있으면 그 문장을 들어 보고 낱말이면 그대로, 잡음이면 다시 녹음)"
