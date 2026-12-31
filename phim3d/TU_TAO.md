# Tự tạo nhân vật và bối cảnh: hợp đồng giữa các phần

Người dùng tạo nhân vật, bối cảnh riêng ngay trong app. Mỗi món là **một công thức JSON (chỉ dữ liệu, không có mã)**.
Phong cách: game 3D tươi sáng. Chỉ hình dáng gốc, không mô phỏng nhân vật, xe, địa danh có chủ.

## Bảng tuỳ chọn: `nguon/tuy_chon_nv.json`, `nguon/tuy_chon_bc.json`
App dựng bảng chỉnh, kiểm tra công thức và viết lời nhắc cho Claude hoàn toàn từ hai tệp này.
```json
{"loai": {"thu": {"ten": "Thú trên xe bánh lớn", "ta": "một câu",
   "truong": [{"ma": "tai", "ten": "Kiểu tai", "nhom": "Đầu", "kieu": "chon", "chon": [{"ma":"tron","ten":"Tròn"}], "mac_dinh": "tron", "ta": "tuỳ chọn, ngắn"}],
   "mau_san": [{"ten": "Gấu nâu", "gia_tri": {"tai": "tron"}}]}}}
```
`kieu`: `chon` (có `chon`), `so` (`min`,`max`,`buoc`), `mau` (chuỗi `#rrggbb` sRGB), `bat` (true/false), `chu` (`dai` = số chữ tối đa).
Loại: nhân vật `thu`, `xe`; bối cảnh `rung`, `pho`. `mau_san` là các mẫu bấm một cái là có, phải thật khác nhau. Chữ tiếng Việt có dấu, người không rành kỹ thuật đọc hiểu ngay.

## Công thức: `tu_tao/<ma>/cong_thuc.json`
`{"ma":"nv_ab12cd","loai":"thu","ten":"Gấu Mật","tinh":"...","gia_tri":{...}}`; bối cảnh có mã `bc_...`. App đã kiểm tra kiểu và khoảng trước khi lưu, đã điền đủ mặc định; mã Python vẫn phải chịu được trường thiếu (lấy mặc định từ bảng).

## Mã dựng (Python, bpy)
- `nguon/tu_tao_nv.py`: `thu(ct, col, mat_do=1.)` → root thú; `xe_thu(ct, col, mat_do=1.)` → `(root xe, root thú)`; `xe(ct, col)` → root xe biết nói. Trả về đúng như `thu.dung_thu`, `thu.dung_xe_thu`, `xe_song.dung`: cùng nút điều khiển, cùng quy ước, thú tự tạo ngồi được lên mọi xe biết nói và ngược lại. Tên vật thể, vật liệu theo `ct['ma']` để hai món cùng cảnh không lẫn nhau, kể cả khi dùng chung gốc với nhân vật có sẵn.
- `nguon/tu_tao_bc.py`: `dung(ct, col)` → cùng kiểu trả về với `kho_dem.boi_canh(...)` (`duong`, `dai`...).
- Phải chạy đúng qua cả máy vẽ nhanh (`xuat_nhanh.py` đọc vật liệu, màu theo đỉnh, trời, nắng từ bpy) lẫn EEVEE/Cycles.
