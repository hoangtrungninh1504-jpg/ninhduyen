# NTV Render Video Game: phân công

Mục tiêu: app chạy trên máy người dùng. Gõ prompt, Claude Code viết cảnh từ kho nhân vật và bối cảnh gốc, app render và lưu video.

## Phong cách (áp dụng cho mọi phần)
- Hoạt hình **game 3D** tươi sáng, KHÔNG tả thực kiểu Unreal: trời xanh, nắng trưa, bóng gọn, màu phẳng sạch, khối to dễ đọc. Không sương mù, vết bẩn, nứt nẻ, nhiễu hạt. Mẫu: `anh/ho.png`, `anh/te.png`.
- **Chỉ dùng thiết kế gốc.** Không dựng lại hay làm na ná nhân vật, xe, bối cảnh của phim, game, đồ chơi có sẵn; không dùng thương hiệu thật.

## Mỗi phiên một mảng, chỉ sửa file của mình
| Mảng | File được sửa | Nhánh |
|---|---|---|
| Đường rừng | `nguon/duong_rung.py`, `anh/rung_*.png` | `claude/phim3d-rung` |
| Thành phố | `nguon/thanh_pho.py`, `anh/pho_*.png` | `claude/phim3d-pho` |
| Xe biết nói | `nguon/xe_song.py`, `anh/<tên xe>.png` | `claude/phim3d-xe` |
| App | `app/`, `NTVRenderVideoGame.bat` | `claude/phim3d-app` |
| Điều phối, thú, công cụ phim, ghép nối | `nguon/chung.py`, `thu.py`, `phim.py`, tài liệu này | `claude/trusting-ptolemy-jna3zj` |

Cần đổi file của mảng khác thì ghi vào báo cáo cuối, không tự sửa. Không mở pull request.

## Giao ước kỹ thuật
- Đơn vị mét, Z lên, xe hướng về -Y, gốc xe ở mặt đất.
- Bối cảnh: `dung(col) -> {'duong': fn, 'dai': 600}`, `fn(s) -> (Vector tâm đường, góc hướng rad)` với s từ 0 đến 600; vật thể mặt hướng -Y có `rotation_euler.z = góc` thì chạy theo chiều s tăng. Có curve `DUONG`. Làn |lệch| <= 3 m luôn trống. `.blend` dưới 25 MB, dựng dưới 10 giây.
- Xe: `dung(ten, col) -> root`; nút trên root: `quang_duong lai nhun nghieng chui ham cuoi tron nham_mat may nhin_x nhin_z sang`; Empty `<ten>_GHE` có `co` là tỉ lệ thú ngồi. Đáy thú rộng 1,6 m khi co = 1.
- Render qua `chung.render()`; biến môi trường `PHIM_MAY_VE` = `EEVEE` (có card đồ họa) hoặc `CYCLES` (mặc định).

## Cài môi trường dựng hình (Linux, Python 3.13)
```bash
python3.13 -m venv /tmp/v && /tmp/v/bin/pip install -q bpy==5.3.1 numpy scipy scikit-image pillow
```
Trong máy đám mây không có GPU nên EEVEE không chạy, dùng CYCLES. Ảnh thử 640x360, tối đa 16 mẫu.

## Máy người dùng (đo thật, 31/12)
- Windows 11, **AMD Radeon 780M** (card tích hợp, bộ nhớ riêng chỉ 419 MB, dùng chung tối đa 15,6 GB), RAM 31 GB, DirectX 12 FL 12.2.
- App đang chạy **EEVEE** trên card này: 640x360, 8 mẫu, cảnh `pho` với Tê trên Bến Út và Hổ: **6,8 giây mỗi khung**, card bận 95-100% phần lớn thời gian mỗi khung. Nghẽn ở card đồ họa, không phải CPU.
- Mục tiêu: phim 15 giây (360 khung) xong trong 3 phút. Máy vẽ nhanh phải nhẹ với card tích hợp: ngân sách dưới 60 ms mỗi khung ở 1080p, texture và bóng đổ dưới khoảng 300 MB, ít lượt vẽ, có giảm chi tiết theo khoảng cách.
