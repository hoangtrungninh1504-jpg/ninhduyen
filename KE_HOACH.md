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
| Cover chọn được 26 nhân vật, 18 bối cảnh mẫu và 118 diễn viên | claude/ntv-cover-video | Xong ở claude/ntv-ghep đợt 4, chờ Windows và nhánh chính | Bài kiểm chọn từng món trang đang hiện |
| Cover theo đúng động tác người trong video | claude/ntv-cover-video | Xong ở claude/ntv-ghep (3b60a05) | Phim thật 2 diễn viên 97 điểm, Linux; chưa vẽ trên Windows |
| Cover: thứ tiếng chưa đọc được thì báo rõ, giữ giọng gốc | claude/ntv-cover-video | Xong ở claude/ntv-ghep đợt 4, chờ Windows và nhánh chính | Thử tiếng Thái hoặc Khmer |
| Cover: câu thoại hết gọi tên người thật | claude/ntv-cover-video | Xong ở claude/ntv-ghep (3b60a05) | Có bài kiểm; dùng giọng gốc thì giữ tên |
| Mang video cover từ bản app cũ sang | claude/ntv-cover-video | Xong ở claude/ntv-ghep (3b60a05) | Có bài kiểm; chưa thử thư mục cũ thật của người dùng |
| Bắt chuyển động người thật | claude/ntv-cover-dong-tac | Xong ở claude/ntv-ghep, chờ vào nhánh chính (13d6fb2) | Giữ cả phần sửa của phiên nhân vật |
| Cover: góc máy, cận mặt giống mẫu hơn | claude/ntv-cover-hinh, đã gộp ở claude/ntv-cover-video | Chờ ghép, bản sau | Phim thật: xe 40 giây 3 chương 56 lên 94, 2 diễn viên 11 giây 100; không sửa thước đo |
| Cover: mẫu quay cận tay, cận chân thì phim không thành cận mặt; không nhấc nhân vật để bù cho máy | claude/ntv-cover-video | Chờ ghép, bản sau | Bài kiểm đạt; phim thật có cú cận chân đã xem hình, đúng mẫu; cận tay chưa thử phim thật |
| Cover: tự sửa lỗi hoạt ảnh một lần sau khi vẽ xong | claude/ntv-cover-video | Xong ở claude/ntv-ghep | Chạy thật một lần trên phim 9 giây: sửa được, thêm khoảng 3 phút; phim nhiều chương chưa thử thật |
| Cover: máy quăng đầu cú khi diễn viên đổi sang động tác bắt được | claude/ntv-cover-hinh, đã gộp ở claude/ntv-cover-video | Chờ ghép, bản sau | Máy dời 0 m; vẽ lại phim thật 28 lên 100 điểm máy quay |
| Cover ca thật của người dùng (ếch, heo, sói): khung khẩu hiệu không in ở mọi cú; mẫu ít câu thì phim ít câu; một cú đủ 5, 6 con; ô dặn riêng luôn hiện | claude/ntv-cover-video | Chờ ghép, bản sau | Mẫu tự tạo 44 giây 32 cú vẽ trọn bằng Claude thật 95 điểm, đã xem hình; chưa thử các con nằm đè, tựa lên nhau |
| Cover: cận mặt cả nhóm 2, 3 con bị quay rộng thành toàn thân | claude/ntv-cover-hinh | Chưa làm | Cú 3, 7, 24 của mẫu tự tạo ra đúng cỡ cận |
| Cover: chạy trọn đường "Làm thử 15 giây đầu" rồi "Lấy cả video" trên mẫu tự vẽ trên 2 phút, có khẩu hiệu suốt | claude/ntv-cover-video | Chờ phiên ghép gộp 49ad63f với 4484661 | Claude thật ra trọn phim, xem hình, đo thời gian |
| Các con nằm tựa vào nhau; con nhỏ đi trên lưng, bụng con lớn | Chờ phiên chính chia: động tác mới cần phiên nhân vật, động tác; phần nhận ra từ mẫu và dặn Claude thì claude/ntv-cover-video | Chưa làm, đã đề xuất | Hình thật: thân chạm nhau, không xuyên, không lơ lửng |
| Cover: nút cất động tác bắt được vào Kho | claude/ntv-cover-video | Chưa làm | Bấm ở trang Cover, thấy món trong ngăn Động tác |
| Cover: nghe đủ câu khi nhạc nền to | claude/ntv-cover-tieng | Xong ở claude/ntv-ghep đợt 4, chờ Windows và nhánh chính; chưa thử phim thật | Số trước, sau ở COVER.md; chưa thử phim thật, chưa chạy Windows |
| Claude viết cảnh nhanh hơn: xem thử ít lần hơn | claude/ntv-thu-app-that | Xong ở claude/ntv-ghep đợt 4, chờ Windows và nhánh chính; chưa đo lại bằng Claude thật sau khi gộp | So 2 phim mỗi bên, chất lượng không giảm |
| Dựng cảnh bằng Python nhanh hơn | agent trong phiên chính | Xong ở claude/ntv-ghep đợt 4, chờ Windows và nhánh chính (981ccef, kho_tinh đạt) | Đầu ra giống hệt trước khi sửa |
| Đóng gói đủ bản nặng, bản nhẹ, mã nguồn | nhánh chính | Đang làm | Lượt kiểm ra đủ ba gói |
| Phim 3 phút không lời, kịch bản kịch tính, nhiều hiệu ứng, nhạc sôi động cho trẻ em | claude/ntv-phim-3-phut | Đang làm | Đủ 180 giây, người xem độc lập kể lại được chuyện, đã gửi người dùng |
| Nhạc thiếu nhi sôi động, hay hơn nhạc mẫu đang có | claude/ntv-nhay-hat | Đang làm | Người dùng nghe thấy hay hơn nhạc mẫu |

## B. Bản sau nữa
| Việc | Nhánh | Trạng thái | Thế nào là xong |
|---|---|---|---|
| 14 dáng bàn tay | claude/ntv-dong-tac | Xong ở claude/ntv-ghep, chờ vào nhánh chính (4c0cac5); mới xem hình hát, nhảy hip hop, vẫy, ôm, bắt tay | Xem lại hình mọi điệu nhảy, cầm đồ, ôm, bắt tay |
| 21 đồ vật mới, hình xem thử trong xưởng to hơn | claude/ntv-may-moc | Xong ở claude/ntv-ghep, chờ vào nhánh chính (a746144) | |
| Con vật mới: cua, rùa biển, nhện, ốc sên, trâu, hươu cao cổ... | claude/ntv-may-moc | Xong ở claude/ntv-ghep đợt 3, chờ Windows và nhánh chính | Xem hình từng con |
| Claude nói rõ khi phải thay con vật, đồ vật | claude/ntv-may-moc | Xong ở claude/ntv-ghep đợt 4, chờ Windows và nhánh chính, có khung báo; chưa thử Claude thật | |
| Xe rẽ, lùi, quay đầu, ngược chiều, va chạm vui | claude/ntv-xe-re | Xong ở claude/ntv-ghep đợt 3, chờ Windows và nhánh chính | Cảnh cũ không đổi |
| Người, thú, robot lên xe lái, xuống xe | claude/ntv-them-xe | Xong ở claude/ntv-ghep đợt 3, chờ Windows và nhánh chính | Tay đúng vô lăng, không lún |
| Xe máy, xe đạp, cảnh sát, cứu thương, máy xúc, tàu hỏa, máy bay, thuyền | claude/ntv-them-xe | Xong ở claude/ntv-ghep đợt 4, chờ Windows và nhánh chính | Chọn được trong Kho |
| Biển có sóng, bọt, bãi cát để chơi | claude/ntv-bien | Xong ở claude/ntv-ghep đợt 3, chờ Windows và nhánh chính | |
| Động tác đời thường: vẽ, câu cá, chụp ảnh, chèo thuyền, ăn, ngủ... | claude/ntv-bien | Xong ở claude/ntv-ghep đợt 3, chờ Windows và nhánh chính | |
| Máy 8 GB RAM không tràn bộ nhớ; trang Đang mở app; app không đứng khi chép tệp | claude/ntv-cover-giao-dien | Xong ở claude/ntv-ghep đợt 3, chờ Windows và nhánh chính | |
| Chân hết trượt khi đi theo tệp động tác | claude/ntv-nhan-vat-dong-tac | Xong ở claude/ntv-ghep, chờ vào nhánh chính (908860e), phần còn nợ ở ba dòng dưới | |
| Chạy theo tệp động tác chân còn trượt khoảng 20 cm/s khi dữ liệu nhiễu | claude/ntv-nhan-vat-dong-tac | Chưa làm | Đo và xem hình trên video người thật |
| Nằm, gập bụng theo tệp động tác: chân có lúc giật | claude/ntv-nhan-vat-dong-tac | Chưa làm | Đo và xem hình trên video người thật |
| Động tác kết thúc ở tư thế ngồi thì đứng lên đột ngột | claude/ntv-nhan-vat-dong-tac | Chưa làm | Đo và xem hình trên video người thật |
| Người mặc váy, nhất là trẻ em: váy lật ở động tác ngồi, đá, nhảy | claude/ntv-nguoi | Xong ở claude/ntv-ghep đợt 4, chờ Windows và nhánh chính. Đo lại bằng hai bộ đo riêng: không thấy da hở ở nửa trên đùi, cả khi ngồi xe; váy còn phồng nhẹ khi trồng chuối, lăn, nhặt. Chưa quét mọi mẫu với mọi động tác ở phiên ghép | Bài kiểm quét mọi mẫu mặc váy; người khác đo lại bằng số và hình |
| Hát khi cầm lồng đèn, muôi: đồ che mặt | claude/ntv-cam-xuc | Đang làm | Xem hình trước, sau |
| Cô Lan ngồi ghế: tóc văng ra trước, quấn cằm | claude/ntv-cam-xuc | Đang làm | Xem hình trước, sau |
| Tương tác dua: tay không chạm hông | claude/ntv-cam-xuc | Đang làm | Xem hình trước, sau |
| Ôm: vành mũ đầu bếp cấn đầu người kia | claude/ntv-cam-xuc | Đang làm | Xem hình trước, sau |
| Soi lỗi độc lập | claude/ntv-soi-loi | Đã ghép tới f6e7d5e, còn Đang làm | |
| Màu xe theo lời kể (mọi xe biết nói, xe mẫu, xe bánh lớn của thú) | claude/ntv-soi-loi | Xong, chờ ghép | mau_xe.test.mjs, phim Claude thật "xe buýt xanh" |
| Nhắc phim đang dở ở trang chính; bấm Làm tiếp thì phim dở chạy trước phim chờ | claude/ntv-soi-loi | Xong, chờ ghép | Bài kiểm, ảnh 1366x768 và màn hẹp |
| Gõ không dấu nhận đồ vật trong kho, siết tên âm | claude/ntv-soi-loi | Xong, chờ ghép | Tên từ hai tiếng, không trùng món khác; tên một tiếng vẫn phải có dấu |
| Nút Dừng lúc Claude viết kịch bản Cover | claude/ntv-soi-loi | Xong, chờ ghép | Dừng rồi viết lại với lựa chọn cũ và mới |
| Soi hình độc lập 3b528eb: lên xuống xe, trẻ đi xe đạp, ba sừng, lộn nhào, ba con thú mặc váy | claude/ntv-soi-loi (hai agent con) | Đang làm, trước 07:30 | Ảnh từng mục, xếp loại |
| Phim 3 phút bằng Claude thật | claude/ntv-thu-app-that | Đang làm | Xem hết chỗ nối, tiếng |
| Ngăn Động tác trong Kho tài nguyên | claude/ntv-cam-xuc | Xong ở claude/ntv-ghep đợt 3, chờ Windows và nhánh chính | Xem thử, thêm, xóa, gọi được trong phim |
| Xuất 2K, 4K phim nhiều chương | claude/ntv-con-vat | Đang làm | |
| Nâng mức 100 câu thoại cho phim rất dài | claude/ntv-con-vat | Xong ở claude/ntv-ghep đợt 3, chờ Windows và nhánh chính | |
| Ô chờ ở màn Đang vẽ hiện đúng bối cảnh của phim | claude/ntv-con-vat | Xong ở claude/ntv-ghep đợt 3, chờ Windows và nhánh chính | |
| Ánh sáng bù khi vẽ bằng Blender | claude/ntv-nguoi | Xong ở claude/ntv-ghep đợt 3, chờ Windows và nhánh chính | |
| Thêm kiểu người: bộ đội, cảnh sát, bán hàng rong, cô dâu chú rể, em bé bò... | claude/ntv-nguoi | Đã ghép 7 người mới ở claude/ntv-ghep đợt 3; chưa soi lại hình từng người | Xem hình từng người |
| Soi lại 14 điệu nhảy, cầm đồ, ôm sau khi sửa hướng bàn tay phải | claude/ntv-nguoi, claude/ntv-nhay-hat | Đang làm | Người soi khác người làm |
| Gói nhẹ cho Linux chưa có Python 3.13 | claude/ntv-nhay-hat | Xong ở claude/ntv-ghep đợt 3, chờ Windows và nhánh chính | |
| Nhép miệng đúng chỗ có giọng với bài hát của người dùng | claude/ntv-nhay-hat | Xong ở claude/ntv-ghep đợt 4, chờ Windows và nhánh chính; chưa chạy bộ nghe Spleeter thật ở phiên ghép | Có số đo |
| Thú mặc váy (ba mẫu có sẵn và thú người dùng tự chọn váy) tạm đổi sang yếm vì váy thú chưa có quần trong; ảnh trong Kho còn hiện váy | claude/ntv-nguoi | Chưa làm, làm ngay bản sau | Mặc lại váy kín, ảnh Kho khớp phim |
| Chim vỗ cánh, bốn con vẫy đuôi, bốn con thu mình | claude/ntv-may-moc | Chờ ghép bản sau (43ec5a8) | |
| Tông màu nối giữa các chương | claude/ntv-thu-app-that | Chờ ghép bản sau (bef334b) | |
| Xe thú chở hai khách | claude/ntv-nhan-vat-dong-tac | Chờ ghép bản sau (4b4bb9a) | |
| Nhạc phim thiếu nhi | claude/ntv-nhay-hat | Chờ ghép bản sau (d6c5aac, df832b9) | Thêm nhac_phim.test.mjs vào lượt kiểm |
| Tuyết ban ngày ra màu nâu xám | claude/ntv-phim-3-phut | Chờ ghép bản sau (071939d) | Xem hình trước, sau |

## C. Chờ người dùng quyết
| Việc | Ghi chú |
|---|---|
| Tạo nhân vật từ hình trong video mẫu | Có cần không? Chỉ làm được nhân vật nguyên bản gợi theo, không làm y hệt |
| Chia đôi màn hình, khung đen điện ảnh | Gợi ý của người rà soát |

## D. Chỉ người dùng kiểm được
Tốc độ trên card thật và mốc 15 giây trong 3 phút; cảnh báo của Windows, phần mềm diệt virus; nghe bằng tai giọng đọc, giọng hát; video mẫu thật anh hay dùng.
