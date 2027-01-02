# Chuẩn xe quái thú: lấy Buýt Ác Mộng làm mẫu

Người dùng chốt ngày 02/01/2027. Ảnh mẫu: `mau/buyt_*.jpg`. Mã mẫu: `xe_buyt.py`.
Chuẩn này là về CHẤT (cỡ, độ dữ, chi tiết, vật liệu). Mỗi xe mới vẫn phải khác dáng, khác mặt, khác lốp: người dùng từng chê các xe giống nhau một kiểu.

## Bắt buộc
1. **Cỡ:** dài gấp 2 đến 3 lần xe con thường (4,4 m). Luôn chụp một ảnh có `xe_thuong.glb` đứng cạnh. Buýt dài 13 m, cao 9 m.
2. **Gốc là một loại xe thật** nhận ra ngay (buýt, cứu hỏa, xe bồn, xe trộn...), rồi mới biến thành quái thú. Giữ biển hiệu, đèn, cửa sổ, màu đặc trưng của loại xe đó.
3. **Mặt dữ:** mắt phát sáng nhiều lớp (đỏ, cam, vàng, con ngươi đen), nằm sâu dưới mày thép chữ V dày. Miệng há, răng thép dài ngắn so le có chân đế, lưỡi hoặc lửa thò hẳn ra ngoài.
4. **Vũ khí, tay máy** hợp với loại xe: cưa, càng, búa, vòi... Có khớp, pít tông, giáp nhiều lớp. Ít nhất một món chuyển động được.
5. **Nhiều lớp chi tiết:** thân, nẹp, đinh tán, giáp, ống xả, khung gầm, lò xo. Nhìn gần vẫn có thứ để xem.
6. **Vật liệu:** sơn đậm tươi, tróc lộ thép đen và gỉ, cạnh mòn, bụi phía dưới. Thép xám có gỉ loang. Không bóng trơn kiểu đồ chơi nhựa.
7. **Bánh khổng lồ**, gai lốp sâu, mâm cùng màu xe, có gai hoặc nét riêng.
8. **Ít màu:** một màu chính, thép đen, thép xám, đỏ phát sáng làm điểm nhấn.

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
