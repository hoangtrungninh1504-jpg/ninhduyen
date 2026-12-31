# Tự tạo nhân vật và bối cảnh: hợp đồng giữa các phần

Người dùng tạo nhân vật, bối cảnh riêng ngay trong app. Mỗi món là **một công thức JSON (chỉ dữ liệu, không có mã)**.
Phong cách: game 3D tươi sáng. Chỉ hình dáng gốc, không mô phỏng nhân vật, xe, địa danh có chủ.

## Bảng tuỳ chọn: `nguon/tuy_chon_nv.json`, `nguon/tuy_chon_bc.json`
App dựng bảng chỉnh, kiểm tra công thức và viết lời nhắc cho Claude hoàn toàn từ hai tệp này.
```json
{"loai": {"thu": {"ten": "Thú trên xe bánh lớn", "ta": "một câu",
   "truong": [{"ma": "tai", "ten": "Kiểu tai", "nhom": "Đầu", "kieu": "chon", "chon": [{"ma":"tron","ten":"Tròn"}], "mac_dinh": "tron", "ta": "tuỳ chọn, ngắn"}],
   "mau_san": [{"ma": "mau_gau_nau", "ten": "Gấu nâu", "tinh": "ấm áp, mê ăn", "gia_tri": {"tai": "tron"}}]}}}
```
`kieu`: `chon` (có `chon`), `so` (`min`,`max`,`buoc`), `mau` (chuỗi `#rrggbb` sRGB), `bat` (true/false), `chu` (`dai` = số chữ tối đa).
Loại: nhân vật `thu`, `xe`; bối cảnh `rung`, `pho`. `mau_san` là các mẫu bấm một cái là có, phải thật khác nhau. Cảnh gọi thẳng được bằng `ma` (`mau_...`, `app/mau_san.mjs`), nên đã đặt thì đừng đổi; `tinh` là câu cho Claude biết khi nào dùng. Chữ tiếng Việt có dấu, người không rành kỹ thuật đọc hiểu ngay.

## Công thức: `tu_tao/<ma>/cong_thuc.json`
`{"ma":"nv_ab12cd","loai":"thu","ten":"Gấu Mật","tinh":"...","gia_tri":{...}}`; bối cảnh có mã `bc_...`. App đã kiểm tra kiểu và khoảng trước khi lưu, đã điền đủ mặc định; mã Python vẫn phải chịu được trường thiếu (lấy mặc định từ bảng).

## Mã dựng (Python, bpy)
- `nguon/tu_tao_nv.py`: `thu(ct, col, mat_do=1.)` → root thú; `xe_thu(ct, col, mat_do=1.)` → `(root xe, root thú)`; `xe(ct, col)` → root xe biết nói. Trả về đúng như `thu.dung_thu`, `thu.dung_xe_thu`, `xe_song.dung`: cùng nút điều khiển, cùng quy ước, thú tự tạo ngồi được lên mọi xe biết nói và ngược lại. Tên vật thể, vật liệu theo `ct['ma']` để hai món cùng cảnh không lẫn nhau, kể cả khi dùng chung gốc với nhân vật có sẵn.
- `nguon/tu_tao_bc.py`: `dung(ct, col)` → cùng kiểu trả về với `kho_dem.boi_canh(...)` (`duong`, `dai`...).
- Phải chạy đúng qua cả máy vẽ nhanh (`xuat_nhanh.py` đọc vật liệu, màu theo đỉnh, trời, nắng từ bpy) lẫn EEVEE/Cycles.

# Kho tài nguyên

Trang `#kho` gom mọi thứ dùng được trong phim: nhân vật, bối cảnh (có sẵn và tự tạo), đồ vật 3D, hình ảnh. Tự tạo là nút Tạo nhân vật, Tạo bối cảnh trong trang này. Máy chủ: `app/kho_tai_nguyen.mjs` (danh sách API ở đầu tệp). Mã dựng: `nguon/do_vat.py`.

## Tệp của mỗi món: `kho_tn/<ma>/` (đổi chỗ bằng `NTV_KHO_TN`)
| Mã | Loại | Tệp |
|---|---|---|
| `dv_xxxxxx` | đồ vật | `tn.json`, `luoi.npz`, `anh.png`, `goc.*` (tệp người dùng đưa vào, dưới 60 MB mới giữ) |
| `ha_xxxxxx` | hình ảnh | `tn.json`, `goc.png` (đã chuẩn hóa, cạnh dài tối đa 2048), `anh.png` |

- `tn.json` của đồ vật: `{"ma","muc","ten","luc","goc":[ngang,dài,cao] mét,"chinh":{"co":1,"xoay":độ,"lat":[x,y],"mau":null},"tam_giac"}`. `lat` mỗi số 0, 90, 180, 270: lật quanh trục X, rồi trục Y, rồi mới xoay trục đứng, xong đặt lại xuống đất. Ba chỗ tính theo cùng một cách: `ap_chinh` (do_vat.py), `kichLat` (kho.mjs), `xemLuoi` (web/app.js).
- `dau` trong `tn.json`: dấu vân tay của tệp gốc, để thêm lại đúng tệp cũ thì app báo đã có và hỏi trước khi thêm bản nữa.
- `luoi.npz`: tối đa khoảng 24.000 tam giác, màu theo góc, không có ảnh bề mặt.
- Nhận: glb, gltf, obj, fbx, stl, ply, zip; png, jpg, webp, bmp, gif, tiff; `.ntv`. Mỗi tệp tối đa 200 MB. Glb nén Draco hoặc Meshopt chưa đọc được. Tệp .gltf được gom thành một khối nên khai lặp dữ liệu không tốn thêm bộ nhớ; ảnh bề mặt cộng lại tối đa 400 triệu điểm, càng nhiều ảnh thì mỗi ảnh giữ càng nhỏ.

## Xóa và ẩn
- Món của người dùng (kể cả nhân vật, bối cảnh tự tạo) vào `kho_tn/thung_rac/<ma>/`, giữ 30 ngày rồi tự dọn. Đĩa đầy vẫn xóa được: thiếu `rac.json` thì lần mở sau dựng lại từ thẻ của món.
- Món có sẵn chỉ bị ẩn (`kho_tn/an.json`), tệp của app không bị đụng tới; Claude không tự chọn món đang ẩn. Luôn còn ít nhất một nhân vật và một bối cảnh có sẵn.

## Trong phim
Phim chép món đã dùng vào `du_an/<phim>/` (`dv_xxxxxx.npz`, `ha_xxxxxx.png`) kèm `tai_nguyen.json`, nên xóa hay sửa trong kho không làm hỏng phim cũ. Muốn phim cũ dùng bản vừa chỉnh trong kho thì bấm Sửa phim, mở Tùy chọn thêm rồi chọn lại món đó. Ảnh có nền trong suốt lên phim được cắt theo hình, không có khung. Cảnh gọi `p.do_vat(...)`, `p.tam_anh(...)`: xem `app/HUONG_DAN_CLAUDE.md` mục 3.

## Tệp chia sẻ `.ntv`
8 byte `NTVKHO1\n`, 4 byte độ dài, mục lục JSON, rồi nội dung các tệp nối nhau, không nén, không có đường dẫn. Khi nhập: kiểm mã băm, vẽ lại ảnh, kiểm lưới và đo lại cỡ; món hỏng bị bỏ qua.

## Cắm thêm một loại (âm thanh, logo)
- Ngăn có thể thêm `trung(thẻ)` để nhận ra món y hệt khi nhập gói; không có thì app so tệp chính (`tep[0]`).
- Máy chủ: `kho.cam(ngăn)`; có sẵn `nganAmThanh(am, {docCongThucAm, docWav})`, `nganLogo({tepLogo, tepCai})`.
- Trang: thêm một dòng vào `NGAN` trong `app/web/js/trang_thai.js`, rồi cách vẽ món trong `veThan` và hộp xem trong `xemMon` ở `app/web/js/kho.js`.
- Loại mới có tệp riêng cho phim thì thêm vào `khoaCanh` (canh_nhanh.mjs) và `ghiTn`, `noiTiep` (viec.mjs).
