# Thử cover trọn video dài: ghi chép dở

Tạm dừng ngày 01/01/2027 lúc 10:41 UTC theo yêu cầu người dùng. **Chưa có phim cover dài nào ra trọn.** Thử bằng Claude thật, Linux, 4 nhân, không card. Bản chạy: 1be5c13.

## Mẫu thử
| Mẫu | Là gì | Ở đâu |
|---|---|---|
| 180 giây | Phim của nhánh claude/ntv-phim-3-phut, 360p, không lời, 112 cú, in thêm khẩu hiệu hai dòng suốt phim | Phiên Cover dài |
| 130 giây | Tự viết, 63 cú, 35 câu tiếng Anh, 5 vai, 5 nơi | Phiên con, máy khác |

Dựng lại mẫu 180 giây: trong `phim_3_phut/` chạy `khoi_tao.sh`, `ve_phim.sh 360 <khung> 4 1 2 3 4 5 6 7` (22 phút), `ghep.py tieng`, `nhac_mau/dom_dom.py`, `ghep.py tron`, `ghep.py phim`, rồi in chữ bằng ffmpeg drawtext.
Không đặt `NTV_DU_AN` ra ngoài `phim3d/`: Claude ghi cảnh vào `phim3d/du_an`, app tìm chỗ khác, hỏng ngay chương 1.

## Đã làm, mẫu 180 giây
| Việc | Kết quả |
|---|---|
| Mổ | 7 phút 40 giây, gồm một lần tắt ngang. Đúng 106 trên 111 chỗ cắt, không thừa. 9 vai, 4 nơi, kể đúng chuyện |
| Làm thử 15 giây đầu | Ra phim trọn sau khoảng 12 phút rưỡi. Bảng phân cảnh 100 điểm, phim đã vẽ 88 điểm vì báo nhầm chữ bay vào |
| Lấy cả video, Làm luôn theo gợi ý | Kịch bản 107 cú đúng giây cắt, khẩu hiệu hiện một lần, 7 chương trùng chỗ đổi nơi |
| Tắt ngang lúc mổ | Đạt, chạy tiếp từ phần 3 trên 4 |
| Tắt ngang lúc viết kịch bản | Đạt, chạy tiếp từ phần 4 trên 7, ba phần đầu giữ nguyên |
| Viết cảnh | Chương 1 xong sau 14 phút (6 lượt xem thử, mỗi lượt 65 tới 90 giây). Chương 2 đang dở. Chưa vẽ |
| Bộ nhớ, đĩa | App và tiến trình con cao nhất 3,8 GB tới lúc dừng; cover/ 87 MB, du_an/ 34 MB |

Mẫu 130 giây: mổ 4 phút 42 giây, nghe đủ 35 trên 35 câu và gán đúng người nói. Tắt ngang lúc viết kịch bản phần 3 trên 5: đạt. Lần báo cuối đang viết cảnh chương 4 trên 5, chưa vẽ.

## Lỗi tìm ra
| Lỗi | Trạng thái |
|---|---|
| Đoạn dưới 30 giây chỉ nhận 4 vai, mất con thứ 5, 6 | Đã sửa 1be5c13; cover.test 45/45, cover_giao_dien.test 17/17 |
| Phim không lời nghe ra 7 câu bịa | Phiên Nghe lời sửa de8628e; thử lại trên đúng tệp: 0 câu, mẫu 35 câu vẫn đủ 35. Chưa thử Windows |
| Nhân vật đổi người đóng giữa bản thử và cả video | Phiên Cover sửa e6cc0fb; thử bằng Claude thật: đạt |
| Phim dài mất bảng tên riêng lúc gộp | Phiên Cover sửa b0cd358; chưa tự thử |
| Tắt ngang xong không có nút Viết tiếp, trang mở nhầm bước | Phiên Cover sửa e6cc0fb; chưa thử bằng Claude thật |
| Nút Vẽ, Làm cả video bị từ chối lúc đang bắt động tác | Phiên Cover báo đã sửa, chưa đẩy |
| Chữ khẩu hiệu bay vào bị chấm là nhấp nháy, app tự vẽ lại phim không hỏng | Đã gửi phiên Mổ hình, chưa có trả lời |
| Máy quay vụt 6 khung đầu khi diễn viên có `quay` khác 0 (may_quay.py, Vet) | Phiên Mổ hình nhận. Chỉ thấy ở phim thường; ba chương cover đã đo không bị |
| Chỗ cắt nhầm tạo cú dài 2 khung ở đầu phim | Đã đề nghị phiên Cover gộp cú quá ngắn |
| claude vẫn chạy khi app chết đột ngột | Giao phiên Windows |

## Còn phải làm
1. Mở lại app, vào phim đang dở, bấm Làm tiếp: chương 2 tới 7, duyệt bảng phân cảnh, vẽ.
2. Tắt ngang lần hai lúc đang vẽ một chương giữa phim, cho cả hai mẫu.
3. Sửa một cú ở chương giữa, kiểm chương khác không vẽ lại.
4. Người khác soi chỗ nối chương: nhân vật, màu, tiếng, phụ đề; ghi bảng điểm cả phim.
5. Thử bản mới của phiên Cover bằng Claude thật: nút Viết tiếp, phim cả video không phải chờ bản tự sửa của đoạn thử.

Phim dở, mẫu và công cụ thử nằm trên máy của phiên, ngoài kho. Máy bị thu hồi thì phải dựng lại mẫu và chạy lại từ đầu.
