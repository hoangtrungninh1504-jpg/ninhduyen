#!/bin/sh
# Mở app trên macOS hoặc Linux: sh phim3d/app/chay.sh
cd "$(dirname "$0")/.." || exit 1
if ! command -v node >/dev/null 2>&1; then
  echo "Chưa có Node.js. Tải bản LTS tại https://nodejs.org, cài xong chạy lại tệp này."
  exit 1
fi
if ! node -e 'process.exit(Number(process.versions.node.split(".")[0]) >= 18 ? 0 : 1)'; then
  echo "Node.js trên máy đã cũ. Cần bản 18 trở lên, tải tại https://nodejs.org."
  exit 1
fi
exec node app/server.mjs
