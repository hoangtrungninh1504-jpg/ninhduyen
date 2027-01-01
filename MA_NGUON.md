# Mã nguồn NTV Render Video Game

Gói này là toàn bộ mã nguồn của app. Bản thân app nằm trong thư mục `phim3d/`.

## Chạy thẳng từ mã nguồn
- Windows: bấm đúp `phim3d\NTVRenderVideoGame.bat`. Chưa có Node.js thì tệp này tự cài; trong app bấm "Cài phần còn thiếu" để tải Python, Blender, ffmpeg, giọng đọc.
- Linux: cần Node.js 18 trở lên và Python 3.13, chạy `sh phim3d/app/chay.sh`.

## Tự đóng gói
Chạy trong thư mục `phim3d/`, cần Python 3.13:

Bản nhẹ:
```bash
python dong_goi.py --ra ban-nhe.zip
```
Bản nặng cho Windows (tải thêm khoảng 700 MB công cụ):
```bash
python gop_bo_chay.py bo_chay tam
```
```bash
python dong_goi.py --bo_chay bo_chay --ra ban-nang.zip
```

## Thư mục
| Chỗ | Là gì |
|---|---|
| `phim3d/app/*.mjs` | Máy chủ của app, gọi Claude, xếp hàng phim, hậu kỳ, cover |
| `phim3d/app/web/` | Giao diện |
| `phim3d/app/web3d/` | Máy vẽ phim nhanh bằng card đồ họa |
| `phim3d/nguon/` | Bộ dựng nhân vật, bối cảnh, động tác, máy quay, âm thanh bằng Python |
| `phim3d/app/*.md` | Hướng dẫn cho Claude viết cảnh |
| `phim3d/app/test/` | Bài kiểm |

Mã nguồn của Blender, ffmpeg, x264, espeak-ng (giấy phép GPL) nằm trong gói riêng `ma-nguon-gpl` của cùng lượt đóng gói.
