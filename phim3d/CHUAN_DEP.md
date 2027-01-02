# Chuẩn đẹp cho nhân vật, xe, đồ vật (người dùng đã chọn, lấy từ chiếc xe quái thú mẫu)

**Phong cách: Stylized 3D Cartoon, chất liệu bóng như đồ chơi cao cấp (glossy toy look).** Người dùng chốt ngày 02/01/2027: áp dụng cho TOÀN app, mọi thứ thấy trong phim: xe, thú, người, con vật, robot, đồ vật, phố, rừng, đường, trời, hiệu ứng, chữ. Không bắt buộc giữ nét hiền; nhân vật đa dạng, tạo tự do theo mô tả.
Làm theo nhóm, mỗi nhóm một mẫu cho người dùng duyệt trước khi làm cả nhóm. Mã và tên nhân vật giữ nguyên.

## Quy tắc chung, áp dụng cho MỌI thứ trong phim
1. **Vật liệu cao cấp, phân biệt được ngay:** sơn bóng, kim loại, cao su, nhựa, vải, da, lông, gỗ, kính, đá mỗi thứ phản chiếu một kiểu. Số đo ở mục 2.
2. **Khối mịn:** cạnh cứng nào cũng vát, không thấy mặt gãy, không vỡ nét ở cú cận.
3. **Màu sạch:** ít màu, tươi, mỗi màu một việc; không ám màu trời, không bệt, không nhòe.
4. **Ánh sáng có chủ ý:** đèn mảng để phản chiếu, đèn viền tách khỏi nền (mục 1).
5. **Dáng cách điệu, dễ đọc:** phóng đại đúng nét riêng của từng nhân vật, nhìn từ xa biết là ai.
6. **Đa dạng:** hiền, dữ, ngộ nghĩnh, sang trọng đều được, tùy câu chuyện. KHÔNG biến mọi thứ thành xe bánh lớn, răng nanh, sừng.

Mục 1, 2, 3 và 7 dưới đây dùng chung. Mục 4, 5, 6 CHỈ dành cho xe quái thú, là mẫu thử đầu tiên.

Mã dựng gốc: `xe_goc.py` (bpy 4.2, chạy `python xe_goc.py`, ra `xe_quai_thu.glb`, `lua.png` và 4 ảnh). Nên lấy số đo và hàm trong đó, đừng dựng phỏng theo ảnh. Đường dẫn lưu ảnh trong `chup()` cần sửa lại. Cả xe là hình nguyên bản, dựng bằng mã.

## 1. Ánh sáng và phản chiếu (khác biệt lớn nhất khi nhìn cùng một mẫu)
Kim loại và sơn bóng chỉ đẹp khi có thứ để phản chiếu. Nền xanh phẳng làm crôm thành xám nhựa.
- Trong Blender, `xe_goc.py` dùng 4 đèn mảng: chính ấm phía trước trái (1300 W, cỡ 3 m), phụ bên phải (550 W), viền phía sau (1500 W), đèn thấp trước mũi (120 W). Nền trời chỉ .55.
- Trên WebGL, trang xem dùng `RoomEnvironment` của three.js làm ảnh môi trường đã lọc mờ theo độ nhám (cường độ .65), cộng nắng chính 2.5 và đèn viền ấm phía sau 1.6.
- Với `ve.js`: thay màu phản chiếu phẳng bằng môi trường có vài mảng sáng lớn trên nền tối, chân trời rõ, mặt đất màu ấm; mờ dần theo độ nhám. Thêm đèn viền phía sau xe.
- Màu: Blender dùng AgX Punchy, trang xem dùng ACES. `chung.py` đang dùng Standard, dễ cháy vùng sáng. Nên thử đường cong nén vùng sáng, so ảnh trước và sau trên vài cảnh cũ rồi mới đổi.

## 2. Chất liệu
| | Màu | Nhám | Kim loại | Phủ bóng |
|---|---|---|---|---|
| Sơn | #c8141b | .30 | 0 | 1 (nhám lớp phủ .08) |
| Crôm | #b9bec8 | .22 | 1 | 0 |
| Thép tối | #3a3d46 | .38 | .9 | 0 |
| Lốp | #1d1d21 | .80 | 0 | 0 |
| Răng | #f6ecd2 | .35 | 0 | .5 |
| Kính | #0c1422 | .06 | 0 | 1 |

Ít màu, mỗi màu một việc: đỏ là thân, đen là khung và lốp, vàng chỉ ở mâm, mắt, lò xo, máy. Nền khác tông với xe.

## 3. Hình khối
- Mọi cạnh cứng đều vát 2 đến 7 cm, 3 đoạn, pháp tuyến chỉnh theo mặt lớn (`harden_normals`). Vệt sáng chạy theo cạnh là thứ làm xe trông mịn.
- Thân là loft siêu elip (số mũ 5): hộp bo, không tròn như trứng, không vuông như hộp.
- Lửa là ảnh 2048 x 1024 gồm 3 lớp: viền sẫm, cam, vàng; đầu lưỡi lửa bo tròn, đuôi nhọn, dài ngắn so le.

## 4. Nét dữ
- Mày là khối dày, xếch khoảng 27 độ, đè lên phần trên của mắt. Mắt không lộ tròn trọn vẹn: đây là khác biệt giữa dữ và hiền.
- Mắt dẹt nằm trong hốc đen, nghiêng cùng chiều mày; con ngươi khe dọc, lệch vào giữa. Cần chớp mắt thì hạ khối mày cùng một mí, đừng đổi sang mắt cầu lồi.
- Miệng rộng gần bằng thân, khóe cong lên, lòng miệng tối. Răng dài ngắn khác nhau, mỗi bên một nanh trên và một nanh dưới dài gần gấp đôi.
- Kính lái có mép trên chúc vào giữa: cặp "mày" thứ hai.

## 5. Tỉ lệ
Bánh cao 2,2 m trên xe cao 4,26 m: khoảng một nửa. Lốp rộng khoảng 1 m, thò ra ngoài vè. Vè chỉ ôm phần trên (góc 33 đến 147 độ), để lộ bánh.

## 6. Ghép ra con khác
Giữ mục 1, 2, 3 và 5; đổi mày, mắt, răng, sừng, hình sơn và bảng màu theo con vật.

## 7. Kiểm
Vẽ cùng góc, cùng cỡ: mẫu .glb bên trái, xe của app bên phải, ở 4 góc trước, mặt, hông, sau. Còn thấy thua ở đâu thì sửa chỗ đó rồi mới nhân ra con khác.