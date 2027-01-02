# Chuẩn nhân vật quái vật: luôn to như Buýt Ác Mộng

Người dùng chốt ngày 02/01/2027, và đã đính chính: cái làm chuẩn là CỠ, không phải kiểu dáng.

## Quy tắc duy nhất bắt buộc
**Cứ là nhân vật quái vật (xe hay không phải xe) thì phải to áp đảo, gấp 2 đến 3 lần nhân vật, xe thường cùng loại**, như Buýt Ác Mộng đứng cạnh xe con (`mau/buyt_pho.jpg`). Người dùng không cần nhắc lại cỡ mỗi lần. Chỉ làm nhỏ khi người dùng nói rõ.
- Buýt Ác Mộng dài 13 m, cao 9 m; xe con 4,4 m.
- Kiểm bằng ảnh có xe con hoặc người thường đứng cạnh.

## Kiểu dáng: tự do
Mặt, màu, vũ khí, lốp, độ dữ làm theo mô tả hoặc ảnh người dùng gửi. KHÔNG bắt con nào cũng có cưa, gai, lưỡi dài, sơn gỉ như Buýt Ác Mộng. Các con phải khác nhau.

## Không được
- Chép nguyên nhân vật, lô gô, chữ của phim, kênh, trường học có thật.
- Dùng lại nguyên cái mặt, bộ lốp của xe đã có rồi chỉ đổi màu.

## Cách dựng
Cần Python 3.11 và `bpy==4.2.0`, `numpy`. Chạy trong thư mục này:
- `python xe_thuong.py` trước, ra `xe_thuong.glb` (cảnh phố cần tệp này).
- `python xe_buyt.py trang` hoặc `pho`: bản nháp vào `nhap/`. Thêm `dep`: ảnh nét cao vào `dep/`. Thêm `glb`: chỉ ra tệp 3D.
- Các xe khác: `python xe_ham_doc.py`, thêm `dep` để ra ảnh nét cao.
- `tv2.py`: hàm chung (khối, lốp, mâm, vết bẩn, cảnh, chụp).
- `index.html`: trang xem 3D, đặt cạnh các tệp .glb và `lua.png` (chỉ xe Quái Lửa cần).

Quy ước khối rời: `Banh_truoc/giua/sau_P/T`, `Ham_duoi`, `Cua_P/T`, `Than_xe`. Nút gốc `Xe`: tệp .glb ra ở cỡ dựng, nhân 1,5 để được cỡ thật.

## Ảnh chụp
Màu: đặt `TUOI=True` (kiểu Standard) cho vàng, đỏ tươi như mẫu. Góc chính: chéo trước, máy thấp, ngước lên để xe trông khổng lồ.
