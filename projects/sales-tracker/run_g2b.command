#!/bin/bash
# Collect public tender notices for the sales tracker.
# Asks for your data.go.kr API key without showing it; the key is not saved anywhere.
cd "$(dirname "$0")"
while true; do
  read -s -p "공공데이터포털 인증키(일반 인증키, Decoding)를 붙여넣고 Enter: " NARA_API_KEY; echo
  [ ${#NARA_API_KEY} -ge 20 ] && break
  echo "키가 너무 짧습니다. 다시 붙여넣어 주세요."
done
export NARA_API_KEY
python3 src/g2b.py --days ${1:-30}
unset NARA_API_KEY
echo "완료. 이 창은 닫으셔도 됩니다."
