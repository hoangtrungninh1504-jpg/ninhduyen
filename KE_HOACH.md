# Sổ kế hoạch

Cập nhật 01/01/2027. Trạng thái: **Xong** (đã ở nhánh chính, đạt bài kiểm), **Chờ ghép** (phiên làm báo xong, chưa vào nhánh chính), **Đang làm**, **Chưa làm**, **Cần anh** (chỉ người dùng làm được).

## A. Bản kế tiếp, gửi ngay khi đạt
| Việc | Nhánh | Trạng thái | Thế nào là xong |
|---|---|---|---|
| Mưa, tuyết rơi, trời u ám | claude/ntv-nhan-vat-dong-tac | Xong | |
| Ca sĩ giữ micro khi hát, nhảy, đi lại | claude/ntv-cam-xuc | Xong | |
| Lời hát app tự hát rõ hơn | claude/ntv-nhay-hat | Xong | Người dùng nghe thử còn góp ý thì sửa tiếp |
| Mặt nhân vật sáng rõ trong bóng nhà | claude/ntv-nguoi | Xong | |
| Chọn card đồ họa, đo tốc độ | claude/ntv-cover-giao-dien | Xong | Chưa thử card thật |
| Máy yếu: chờ đúng mức, luôn thấy app đang làm gì | claude/ntv-cover-giao-dien | Xong | |
| Claude bị từ chối ghi cảnh khi gõ cd | claude/ntv-thu-app-that | Xong | |
| Xuất nét xem chỗ trống trước khi vẽ | claude/ntv-con-vat | Xong | |
| Hướng dẫn đúng về biển | claude/ntv-bien | Xong | |
| Bắt tay êm, ngón tay và nét mặt từ tệp động tác | claude/ntv-cam-xuc, claude/ntv-nhan-vat-dong-tac | Xong | |
| Cover cả video dài | claude/ntv-cover-video | Đang làm | Ra trọn một phim cover trên 1 phút bằng Claude thật, tắt app làm tiếp được |
| Cover chọn được 26 nhân vật, 18 bối cảnh mẫu và 118 diễn viên | claude/ntv-cover-video | Đang làm | Bài kiểm chọn từng món trang đang hiện |
| Cover theo đúng động tác người trong video | claude/ntv-cover-video | Đang làm | Tệp động tác tự sang phim, không phải tải tay |
| Cover: thứ tiếng chưa đọc được thì báo rõ, giữ giọng gốc | claude/ntv-cover-video | Đang làm | Thử tiếng Thái hoặc Khmer |
| Cover: câu thoại hết gọi tên người thật | claude/ntv-cover-video | Đang làm | |
| Mang video cover từ bản app cũ sang | claude/ntv-cover-video | Đang làm | Có bài kiểm |
| Bắt chuyển động người thật | claude/ntv-cover-dong-tac | Chờ ghép (13d6fb2) | Giữ cả phần sửa của phiên nhân vật |
| Cover: góc máy, cận mặt giống mẫu hơn | claude/ntv-cover-hinh | Đang làm | Điểm máy quay tăng trên 5 mẫu, không sửa thước đo |
| Cover: nghe đủ câu khi nhạc nền to | claude/ntv-cover-tieng | Đang làm | Có số trước, sau |
| Claude viết cảnh nhanh hơn: xem thử ít lần hơn | claude/ntv-thu-app-that | Đang làm | So 2 phim mỗi bên, chất lượng không giảm |
| Dựng cảnh bằng Python nhanh hơn | agent trong phiên chính | Đang làm | Đầu ra giống hệt trước khi sửa |
| Đóng gói đủ bản nặng, bản nhẹ, mã nguồn | nhánh chính | Đang làm | Lượt kiểm ra đủ ba gói |

## B. Bản sau nữa
| Việc | Nhánh | Trạng thái | Thế nào là xong |
|---|---|---|---|
| 14 dáng bàn tay | claude/ntv-dong-tac | Chờ ghép (4c0cac5) | Xem lại hình mọi điệu nhảy, cầm đồ, ôm, bắt tay |
| 21 đồ vật mới, hình xem thử trong xưởng to hơn | claude/ntv-may-moc | Chờ ghép | |
| Con vật mới: cua, rùa biển, nhện, ốc sên, trâu, hươu cao cổ... | claude/ntv-may-moc | Chờ ghép | Xem hình từng con |
| Claude nói rõ khi phải thay con vật, đồ vật; hiện khung báo ở Đang vẽ, Phân cảnh, Phòng chiếu | claude/ntv-may-moc | Chờ ghép | 6 phim Claude thật: gọi đúng con mới, báo đúng món thay |
| Chim, dơi vỗ cánh đập thật; thú bốn chân vẫy đuôi | claude/ntv-may-moc | Chờ ghép | Bài kiểm kiem_dap_canh.py, xem hình |
| Soi hình mọi thứ khác người (8 xe, con vật, robot, đồ vật, chim, cá): lún chân, mảng đen, quay ngược, xuyên, méo | claude/ntv-may-moc, 5 agent mỗi người một nhóm | Xong, chờ ghép (va_gop/) | Trả lời trước 04:55 UTC: đã soi gì, chưa soi gì; lỗi nhỏ sửa luôn, lỗi lớn nêu mẫu cần ẩn |
| Soi lúc lên, xuống xe; phim chạy liền (giật, nhấp nháy) | claude/ntv-may-moc | Đang làm | Đo bằng số mọi khung và xem hình |
| Bé lái xe đạp hụt tay lái; Khủng Long Ba Sừng thiếu một sừng; nhào lộn xong trượt lùi | claude/ntv-may-moc | Đang làm | Xem hình trước, sau; bài kiểm |
| Thỏ Bông, Kỳ Lân Mơ, Bướm Xuân: váy lật thì có lớp quần trong | claude/ntv-may-moc | Đang làm | Theo cách của 3ff7309; xem hình lúc lộn, ngồi |
| Xe rẽ, lùi, quay đầu, ngược chiều, va chạm vui | claude/ntv-xe-re | Đang làm | Cảnh cũ không đổi |
| Người, thú, robot lên xe lái, xuống xe | claude/ntv-them-xe | Đang làm | Tay đúng vô lăng, không lún |
| Xe máy, xe đạp, cảnh sát, cứu thương, máy xúc, tàu hỏa, máy bay, thuyền | claude/ntv-them-xe | Đang làm | Chọn được trong Kho |
| Biển có sóng, bọt, bãi cát để chơi | claude/ntv-bien | Đang làm | |
| Động tác đời thường: vẽ, câu cá, chụp ảnh, chèo thuyền, ăn, ngủ... | claude/ntv-bien | Đang làm | |
| Máy 8 GB RAM không tràn bộ nhớ; trang Đang mở app; app không đứng khi chép tệp | claude/ntv-cover-giao-dien | Đang làm | |
| Chân hết trượt khi đi theo tệp động tác | claude/ntv-nhan-vat-dong-tac | Đang làm | |
| Soi lỗi độc lập | claude/ntv-soi-loi | Đang làm | |
| Phim 3 phút bằng Claude thật | claude/ntv-thu-app-that | Đang làm | Xem hết chỗ nối, tiếng |

| Ngăn Động tác trong Kho tài nguyên | claude/ntv-cam-xuc | Đang làm | Xem thử, thêm, xóa, gọi được trong phim |
| Xuất 2K, 4K phim nhiều chương | claude/ntv-con-vat | Đang làm | |
| Nâng mức 100 câu thoại cho phim rất dài | claude/ntv-con-vat | Đang làm | |
| Ô chờ ở màn Đang vẽ hiện đúng bối cảnh của phim | claude/ntv-con-vat | Đang làm | |
| Ánh sáng bù khi vẽ bằng Blender | claude/ntv-nguoi | Đang làm | |
| Thêm kiểu người: bộ đội, cảnh sát, bán hàng rong, cô dâu chú rể, em bé bò... | claude/ntv-nguoi | Đang làm | Xem hình từng người |
| Soi lại 14 điệu nhảy, cầm đồ, ôm sau khi sửa hướng bàn tay phải | claude/ntv-nguoi, claude/ntv-nhay-hat | Đang làm | Người soi khác người làm |
| Gói nhẹ cho Linux chưa có Python 3.13 | claude/ntv-nhay-hat | Đang làm | |
| Nhép miệng đúng chỗ có giọng với bài hát của người dùng | claude/ntv-nhay-hat | Đang làm | Có số đo |

## C. Chờ người dùng quyết
| Việc | Ghi chú |
|---|---|
| Tạo nhân vật từ hình trong video mẫu | Có cần không? Chỉ làm được nhân vật nguyên bản gợi theo, không làm y hệt |
| Chia đôi màn hình, khung đen điện ảnh | Gợi ý của người rà soát |

## D. Chỉ người dùng kiểm được
Tốc độ trên card thật và mốc 15 giây trong 3 phút; cảnh báo của Windows, phần mềm diệt virus; nghe bằng tai giọng đọc, giọng hát; video mẫu thật anh hay dùng.
