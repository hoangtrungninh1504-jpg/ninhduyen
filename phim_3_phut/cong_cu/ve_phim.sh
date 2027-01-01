#!/bin/bash
# Vẽ các chương thành khung hình, nhiều tiến trình cùng lúc, đứt thì chạy lại là vẽ tiếp.
#   ve_phim.sh <cao> <thư mục khung> <số tiến trình> <chương...>      (NTV_VE_THEM=nhe=0: chất lượng đầy đủ)
cao=$1; ra=$2; n=$3; shift 3; G="$(cd "$(dirname "$0")/.." && pwd)"
for c in "$@"; do dai=$(python3 -c "import json;print(json.load(open('$G/chuong_$c/viec.json'))['dai']*24)")
  for ((k=0; k<dai; k+=96)); do echo "$c $k $((k+95))"; done; done |
xargs -P "$n" -L 1 bash -c 'for lan in 1 2 3; do node "$0/cong_cu/chuong.mjs" ve "$0/chuong_$3" "$1" "$4" "$5" "$2/c$3" 2>&1 | grep -v "CẢNH BÁO" && [ "${PIPESTATUS[0]}" = 0 ] && exit 0; done; echo "HỎNG $3 $4"' "$G" "$cao" "$ra"
