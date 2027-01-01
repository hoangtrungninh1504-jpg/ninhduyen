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
| Cover cả video dài | claude/ntv-cover-video | Đã ghép phần đạt (39fad82) ở claude/ntv-ghep, còn Đang làm | Ra trọn một phim cover trên 1 phút bằng Claude thật, tắt app làm tiếp được |
| Cover chọn được 26 nhân vật, 18 bối cảnh mẫu và 118 diễn viên | claude/ntv-cover-video | Đang làm | Bài kiểm chọn từng món trang đang hiện |
| Cover theo đúng động tác người trong video | claude/ntv-cover-video | Đang làm | Tệp động tác tự sang phim, không phải tải tay |
| Cover: thứ tiếng chưa đọc được thì báo rõ, giữ giọng gốc | claude/ntv-cover-video | Đang làm | Thử tiếng Thái hoặc Khmer |
| Cover: câu thoại hết gọi tên người thật | claude/ntv-cover-video | Đang làm | |
| Mang video cover từ bản app cũ sang | claude/ntv-cover-video | Đang làm | Có bài kiểm |
| Bắt chuyển động người thật | claude/ntv-cover-dong-tac | Xong ở claude/ntv-ghep, chờ vào nhánh chính (13d6fb2) | Giữ cả phần sửa của phiên nhân vật |
| Cover: góc máy, cận mặt giống mẫu hơn | claude/ntv-cover-hinh | Tạm hoãn: 48d3ec4 làm máy trôi theo người khi có diễn viên tay chân, chờ sửa | Điểm máy quay tăng trên 5 mẫu, không sửa thước đo |
| Cover: nghe đủ câu khi nhạc nền to | claude/ntv-cover-tieng | Đang làm | Có số trước, sau |
| Claude viết cảnh nhanh hơn: xem thử ít lần hơn | claude/ntv-thu-app-that | Đang làm | So 2 phim mỗi bên, chất lượng không giảm |
| Dựng cảnh bằng Python nhanh hơn | agent trong phiên chính | Đang làm | Đầu ra giống hệt trước khi sửa |
| Đóng gói đủ bản nặng, bản nhẹ, mã nguồn | nhánh chính | Đang làm | Lượt kiểm ra đủ ba gói |

## B. Bản sau nữa
| Việc | Nhánh | Trạng thái | Thế nào là xong |
|---|---|---|---|
| 14 dáng bàn tay | claude/ntv-dong-tac | Xong ở claude/ntv-ghep, chờ vào nhánh chính (4c0cac5); mới xem hình hát, nhảy hip hop, vẫy, ôm, bắt tay | Xem lại hình mọi điệu nhảy, cầm đồ, ôm, bắt tay |
| 21 đồ vật mới, hình xem thử trong xưởng to hơn | claude/ntv-may-moc | Xong ở claude/ntv-ghep, chờ vào nhánh chính (a746144) | |
| Con vật mới: cua, rùa biển, nhện, ốc sên, trâu, hươu cao cổ... | claude/ntv-may-moc | Xong ở claude/ntv-ghep đợt 3, chờ Windows và nhánh chính | Xem hình từng con |
| Claude nói rõ khi phải thay con vật, đồ vật | claude/ntv-may-moc | Xong ở claude/ntv-ghep, chờ vào nhánh chính; chưa thử Claude thật | |
| Xe rẽ, lùi, quay đầu, ngược chiều, va chạm vui | claude/ntv-xe-re | Xong ở claude/ntv-ghep đợt 3, chờ Windows và nhánh chính | Cảnh cũ không đổi |
| Người, thú, robot lên xe lái, xuống xe | claude/ntv-them-xe | Xong ở claude/ntv-ghep đợt 3, chờ Windows và nhánh chính | Tay đúng vô lăng, không lún |
| Xe máy, xe đạp, cảnh sát, cứu thương, máy xúc, tàu hỏa, máy bay, thuyền | claude/ntv-them-xe | Đang làm | Chọn được trong Kho |
| Biển có sóng, bọt, bãi cát để chơi | claude/ntv-bien | Xong ở claude/ntv-ghep đợt 3, chờ Windows và nhánh chính | |
| Động tác đời thường: vẽ, câu cá, chụp ảnh, chèo thuyền, ăn, ngủ... | claude/ntv-bien | Xong ở claude/ntv-ghep đợt 3, chờ Windows và nhánh chính | |
| Máy 8 GB RAM không tràn bộ nhớ; trang Đang mở app; app không đứng khi chép tệp | claude/ntv-cover-giao-dien | Xong ở claude/ntv-ghep đợt 3, chờ Windows và nhánh chính | |
| Chân hết trượt khi đi theo tệp động tác | claude/ntv-nhan-vat-dong-tac | Xong ở claude/ntv-ghep, chờ vào nhánh chính (908860e), phần còn nợ ở ba dòng dưới | |
| Chạy theo tệp động tác chân còn trượt khoảng 20 cm/s khi dữ liệu nhiễu | claude/ntv-nhan-vat-dong-tac | Chưa làm | Đo và xem hình trên video người thật |
| Nằm, gập bụng theo tệp động tác: chân có lúc giật | claude/ntv-nhan-vat-dong-tac | Chưa làm | Đo và xem hình trên video người thật |
| Động tác kết thúc ở tư thế ngồi thì đứng lên đột ngột | claude/ntv-nhan-vat-dong-tac | Chưa làm | Đo và xem hình trên video người thật |
| Người mặc váy, nhất là trẻ em: váy lật ở động tác ngồi, đá, nhảy | claude/ntv-nguoi | Đang làm, CHẶN bản gửi người dùng | Bài kiểm quét mọi mẫu mặc váy; người khác đo lại bằng số và hình |
| Hát khi cầm lồng đèn, muôi: đồ che mặt | claude/ntv-cam-xuc | Đang làm | Xem hình trước, sau |
| Cô Lan ngồi ghế: tóc văng ra trước, quấn cằm | claude/ntv-cam-xuc | Đang làm | Xem hình trước, sau |
| Tương tác dua: tay không chạm hông | claude/ntv-cam-xuc | Đang làm | Xem hình trước, sau |
| Ôm: vành mũ đầu bếp cấn đầu người kia | claude/ntv-cam-xuc | Đang làm | Xem hình trước, sau |
| Soi lỗi độc lập | claude/ntv-soi-loi | Đang làm | |
| Phim 3 phút bằng Claude thật | claude/ntv-thu-app-that | Đang làm | Xem hết chỗ nối, tiếng |

| Ngăn Động tác trong Kho tài nguyên | claude/ntv-cam-xuc | Xong ở claude/ntv-ghep đợt 3, chờ Windows và nhánh chính | Xem thử, thêm, xóa, gọi được trong phim |
| Xuất 2K, 4K phim nhiều chương | claude/ntv-con-vat | Đang làm | |
| Nâng mức 100 câu thoại cho phim rất dài | claude/ntv-con-vat | Xong ở claude/ntv-ghep đợt 3, chờ Windows và nhánh chính | |
| Ô chờ ở màn Đang vẽ hiện đúng bối cảnh của phim | claude/ntv-con-vat | Xong ở claude/ntv-ghep đợt 3, chờ Windows và nhánh chính | |
| Ánh sáng bù khi vẽ bằng Blender | claude/ntv-nguoi | Xong ở claude/ntv-ghep đợt 3, chờ Windows và nhánh chính | |
| Thêm kiểu người: bộ đội, cảnh sát, bán hàng rong, cô dâu chú rể, em bé bò... | claude/ntv-nguoi | Đã ghép 7 người mới ở claude/ntv-ghep đợt 3; chưa soi lại hình từng người | Xem hình từng người |
| Soi lại 14 điệu nhảy, cầm đồ, ôm sau khi sửa hướng bàn tay phải | claude/ntv-nguoi, claude/ntv-nhay-hat | Đang làm | Người soi khác người làm |
| Gói nhẹ cho Linux chưa có Python 3.13 | claude/ntv-nhay-hat | Xong ở claude/ntv-ghep đợt 3, chờ Windows và nhánh chính | |
| Nhép miệng đúng chỗ có giọng với bài hát của người dùng | claude/ntv-nhay-hat | Đang làm | Có số đo |

## E. Phim mẫu 3 phút cho trẻ em (nhánh claude/ntv-phim-3-phut)
Lời người dùng: "Phim 3 phút đó em không cần thêm voice việt đâu, hãy thêm các hiệu ứng và kịch bản kịch tính dẫn dắt người xem và âm nhạc sôi động thu hút trẻ em thích thú vui vẻ".
| Việc | Ai làm | Trạng thái | Thế nào là xong |
|---|---|---|---|
| Không giọng Việt: không đọc, không thoại, không phụ đề lời | Phiên đạo diễn | Xong | Không canh.py nào gọi `noi`, `hat` |
| Kịch bản kịch tính: 3 ý tưởng, 3 người chấm, chọn 1 | Phiên đạo diễn và 3 agent chấm | Xong, chọn Chiếc bánh chạy trốn | Có bảng điểm, lý do chọn trong `phim_3_phut/KICH_BAN.md` |
| Bảng thời gian gửi cho người soạn nhạc | Phiên đạo diễn | Xong | Phiên Nhảy hát nhận đủ giây, cảm xúc, điểm nhấn |
| Nhạc sôi động, nguyên bản, liền cả phim | Phiên Nhảy hát | Xong (df832b9), chưa ai nghe bằng tai | Một tệp wav 180 giây, điểm nhấn đúng cú cắt |
| Viết canh.py từng chương, nhiều hiệu ứng | 4 agent: chương 1-2, 3-4, 5-6, 7 | Xong | Xem dải khung từng cú, hết cảnh báo nặng |
| Giữ mạch chung: chỗ nối, chiều chạy, nét mặt, màu | Phiên đạo diễn | Xong | Xem trọn phim nháp |
| Soi độc lập: người không biết kịch bản kể lại được chuyện | Agent soi | Xong trên dải khung bản nháp; agent đóng vai, không phải trẻ em thật | Kể đúng mong muốn, lúc thất bại, cú lật, kết |
| Đo: 180 giây, khoảng -16 LUFS, không vỡ, không chớp, không xuyên | Agent soi, phiên đạo diễn | Xong: 180,0 giây, -16,1 LUFS, đỉnh -1,8 dBTP, không chớp; lỗi xuyên đã thấy đều sửa | Có số đo |
| Bản nháp 480p gửi người dùng | Phiên đạo diễn | Xong 01/01/2027 | Dưới 30 MB |
| Bản 1080p gửi người dùng | Phiên đạo diễn | Xong 01/01/2027, 167 MB | Xem lại sau khi vẽ |
| Phim 3 phút bản 2: thổi nến, động tác chỉ đường, tay che mặt khi múa, tiệc mở màn, Cánh Cụt | Phiên đạo diễn, agent chương 3-4 và 7 | Xong, đã gửi 1080p bản 2 ngày 01/01/2027; người dùng chưa góp ý, chưa ai nghe bằng tai | Người khác soi không có lỗi chặn |
| Hiệu ứng tuyết: bông tuyết, tuyết bánh xe, khói xả trắng cả ngày lẫn đêm | Phiên đạo diễn | Xong ở nhánh này, chờ ghép | Bài kiểm màu, ảnh trước sau |

## C. Chờ người dùng quyết
| Việc | Ghi chú |
|---|---|
| Tạo nhân vật từ hình trong video mẫu | Có cần không? Chỉ làm được nhân vật nguyên bản gợi theo, không làm y hệt |
| Chia đôi màn hình, khung đen điện ảnh | Gợi ý của người rà soát |

## D. Chỉ người dùng kiểm được
Tốc độ trên card thật và mốc 15 giây trong 3 phút; cảnh báo của Windows, phần mềm diệt virus; nghe bằng tai giọng đọc, giọng hát; video mẫu thật anh hay dùng.
