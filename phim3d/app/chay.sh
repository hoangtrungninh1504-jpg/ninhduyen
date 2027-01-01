#!/bin/sh
# Mở app trên Linux: sh phim3d/app/chay.sh
# Máy chưa có Node.js 18 trở lên thì tự tải bản chính thức từ nodejs.org (giấy phép MIT) về .moi_truong/node, không cần quyền quản trị.
cd "$(dirname "$0")/.." || exit 1
MT="${NTV_MOI_TRUONG:-$PWD/.moi_truong}"
BAN=v22.24.0
du() { node -e 'process.exit(Number(process.versions.node.split(".")[0]) >= 18 ? 0 : 1)' >/dev/null 2>&1; }
het() { echo "$1"; echo "Cách khác: tải bản LTS tại https://nodejs.org, cài xong chạy lại tệp này."; exit 1; }

[ -x bo_chay/node/bin/node ] && PATH="$PWD/bo_chay/node/bin:$PATH"
if ! du && [ -x "$MT/node/bin/node" ]; then PATH="$MT/node/bin:$PATH"; fi
if ! du; then
  case "$(uname -s)-$(uname -m)" in
    Linux-x86_64) TEN=node-$BAN-linux-x64; MA=041b90ba23e6cdf953295aa9eb437e4eba1e161eb492d52b63c1860ae428a463 ;;
    Linux-aarch64) TEN=node-$BAN-linux-arm64; MA=c43161714546e5d65752727747aa2cec49248b03429bc26d406a8c1b097cee85 ;;
    *) het "Chưa có Node.js 18 trở lên, và app chưa tự cài được trên loại máy này." ;;
  esac
  URL="${NTV_NODE_NGUON:-https://nodejs.org/dist/$BAN}/$TEN.tar.gz"
  echo "Máy chưa có Node.js 18 trở lên. Đang tải bản dùng riêng cho app, khoảng 55 MB..."
  mkdir -p "$MT" && TAM=$(mktemp -d "$MT/node_tam_XXXXXX") || het "Không ghi được vào $MT."
  trap 'rm -rf "${TAM:?}"' EXIT; trap 'exit 1' INT TERM HUP
  if command -v curl >/dev/null 2>&1; then curl -fL -# --retry 3 --connect-timeout 30 -o "$TAM/node.tar.gz" "$URL"
  elif command -v wget >/dev/null 2>&1; then wget --tries=3 --timeout=60 -O "$TAM/node.tar.gz" "$URL"
  else het "Máy thiếu cả curl và wget nên app chưa tự tải được Node.js."; fi || het "Không tải được Node.js. Kiểm tra mạng rồi chạy lại tệp này."
  [ "$(sha256sum "$TAM/node.tar.gz" | cut -d' ' -f1)" = "$MA" ] || het "Tệp Node.js tải về không đúng mã kiểm tra nên app không dùng. Chạy lại tệp này để tải lại."
  tar -xzf "$TAM/node.tar.gz" -C "$TAM" --no-same-owner || het "Không giải nén được Node.js."
  "$TAM/$TEN/bin/node" -e 0 || het "Node.js vừa tải không chạy được trên máy này."
  rm -rf "${MT:?}/node"; mv "$TAM/$TEN" "$MT/node" || het "Không ghi được vào $MT."
  rm -rf "${TAM:?}"; trap - EXIT INT TERM HUP
  PATH="$MT/node/bin:$PATH"; du || het "Node.js vừa tải không chạy được trên máy này."
fi
export PATH
exec node app/server.mjs
