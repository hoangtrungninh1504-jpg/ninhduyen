#!/bin/sh
# Chép đạo cụ, công thức chung vào mọi chương. Chạy lại bao nhiêu lần cũng được.
cd "$(dirname "$0")/.." || exit 1
for d in chuong_*; do cp chung/hieu_ung.json chung/am_thanh.json chung/tu_tao.json "$d/"; "${NTV_PYTHON:-python3}" cong_cu/do_choi.py "$d"; done
