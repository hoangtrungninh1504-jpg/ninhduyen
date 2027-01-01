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
| Cover cả video dài | claude/ntv-cover-video | Xong phần đã ghép, còn Đang làm | Ra trọn một phim cover trên 1 phút bằng Claude thật, tắt app làm tiếp được |
| Cover chọn được 26 nhân vật, 18 bối cảnh mẫu và 118 diễn viên | claude/ntv-cover-video | Xong | Bài kiểm chọn từng món trang đang hiện |
| Cover theo đúng động tác người trong video | claude/ntv-cover-video | Xong | Phim thật 2 diễn viên 97 điểm, Linux; chưa vẽ trên Windows |
| Cover: thứ tiếng chưa đọc được thì báo rõ, giữ giọng gốc | claude/ntv-cover-video | Xong | Thử tiếng Thái hoặc Khmer |
| Cover: câu thoại hết gọi tên người thật | claude/ntv-cover-video | Xong | Có bài kiểm; dùng giọng gốc thì giữ tên |
| Mang video cover từ bản app cũ sang | claude/ntv-cover-video | Xong | Có bài kiểm; chưa thử thư mục cũ thật của người dùng |
| Bắt chuyển động người thật | claude/ntv-cover-dong-tac | Xong (13d6fb2) | Giữ cả phần sửa của phiên nhân vật |
| Cover: góc máy, cận mặt giống mẫu hơn | claude/ntv-cover-hinh, đã gộp ở claude/ntv-cover-video | Đã gộp ở nhánh ban-ke, chờ kiểm | Phim thật: xe 40 giây 3 chương 56 lên 94, 2 diễn viên 11 giây 100; không sửa thước đo |
| Cover: mẫu quay cận tay, cận chân thì phim không thành cận mặt; không nhấc nhân vật để bù cho máy | claude/ntv-cover-video | Đã gộp ở nhánh ban-ke, chờ kiểm | Bài kiểm đạt; phim thật có cú cận chân đã xem hình, đúng mẫu; cận tay chưa thử phim thật |
| Cover: máy quăng đầu cú khi diễn viên đổi sang động tác bắt được | claude/ntv-cover-hinh, đã gộp ở claude/ntv-cover-video | Đã gộp ở nhánh ban-ke, chờ kiểm | Máy dời 0 m; vẽ lại phim thật 28 lên 100 điểm máy quay |
| Cover: tự sửa lỗi hoạt ảnh một lần sau khi vẽ xong | claude/ntv-cover-video | Xong ở claude/ntv-ghep | Chạy thật một lần trên phim 9 giây: sửa được, thêm khoảng 3 phút; phim nhiều chương chưa thử thật |
| Cover ca thật của người dùng (ếch, heo, sói): khung khẩu hiệu không in ở mọi cú; mẫu ít câu thì phim ít câu; một cú đủ 5, 6 con; ô dặn riêng luôn hiện | claude/ntv-cover-video | Chờ ghép, bản sau | Mẫu tự tạo 44 giây 32 cú vẽ trọn bằng Claude thật 95 điểm, đã xem hình; chưa thử các con nằm đè, tựa lên nhau |
| Cover: cận mặt cả nhóm 2, 3 con bị quay rộng thành toàn thân | claude/ntv-cover-hinh | Xong ở de976ee, đã gộp | Cú 3, 7, 24 của mẫu tự tạo ra đúng cỡ cận |
| Cover: chạy trọn đường "Làm thử 15 giây đầu" rồi "Lấy cả video" trên mẫu tự vẽ trên 2 phút, có khẩu hiệu suốt | claude/ntv-cover-video | Tạm dừng: bản thử 15 giây xong 95 điểm; phim 132 giây dừng ở chương 5 trên 5, chưa ra phim | Claude thật ra trọn phim, xem hình, đo thời gian |
| Các con nằm tựa vào nhau; con nhỏ đi trên lưng, bụng con lớn | Chờ phiên chính chia: động tác mới cần phiên nhân vật, động tác; phần nhận ra từ mẫu và dặn Claude thì claude/ntv-cover-video | Chưa làm, đã đề xuất | Hình thật: thân chạm nhau, không xuyên, không lơ lửng |
| Ôm, bắt tay đặt ở giây 0: khung đầu người thứ hai ngồi thụp rồi bật dậy, tóc văng xuyên nón; ôm khi người thứ nhất quay lưng lại thì người thứ hai đi xuyên qua, app không báo (lỗi cũ) | claude/ntv-cam-xuc | Đã gộp ở nhánh ban-ke (6bf366e), phiên soi: đạt bản b5f4f7f, chờ kiểm bản gộp | Cảnh tái hiện: anh_tuan ngang=3.9 quay=90, co_lan ngang=2.9 quay=-90, om ở giây 0 và 0,7 |
| Cầm ô: trước, sau động tác toàn thân ô biến mất rồi hiện lại đột ngột | claude/ntv-cam-xuc | Đã gộp ở nhánh ban-ke (6bf366e), phiên soi: đạt | Xem khung chạy liền |
| Tới chỗ làm chung mà có người thứ ba chắn: người thứ hai đi xuyên qua; giờ đã có câu báo cho Claude (6bf366e), chưa tự tránh. Đồ vật chắn cũng chỉ báo | claude/ntv-cam-xuc | Chưa làm phần tự tránh | Chọn phía trống, tâm hai người cách trên 0,5 m |
| Cover: nút cất động tác bắt được vào Kho | claude/ntv-cover-video | Xong, chờ ghép | Bấm ở trang Cover, thấy món trong ngăn Động tác |
| Cover: máy quăng đầu cú khi diễn viên đổi sang động tác bắt được | claude/ntv-cover-hinh, đã gộp ở claude/ntv-cover-video | Chờ ghép, bản sau | Máy dời 0 m; vẽ lại phim thật 28 lên 100 điểm máy quay |
| Gộp trang Cover mới (49ad63f), cận mặt cả nhóm (de976ee) và nhánh ghép 18ec1ba vào một commit sẵn cho phiên ghép | claude/ntv-cover-video | Xong ở 53d29ca, phiên ghép đã lấy | Trọn bộ trên Linux và GitHub đạt, phiên Giao diện đồng ý cách giữ cover.js (đã đồng ý) |
| Cover, lỗi lộ ra khi chạy thật: bấm Vẽ lúc đang bắt động tác bị từ chối; mẫu chỉ kêu vài tiếng bị đoán sai thứ tiếng; góc hơi cao thành nhìn thẳng đỉnh đầu; bảng dựng cắt nhanh bị báo quá dài; vai cả nhóm chỉ ra một con | claude/ntv-cover-video | Đang kiểm | Có bài kiểm cho từng lỗi, phim thật không còn |
| Cover: video nhiều cú mất bảng tên gọi (ten_goi) lúc gộp các phần nên lời còn gọi tên của mẫu | claude/ntv-cover-video | Xong, đang kiểm trọn bộ | Bài kiểm mẫu nhiều phần: tên còn đủ, không trùng |
| Cover: đoạn dưới 30 giây nhận 8 vai thay vì 4 | Phiên Cover dài sửa cover_viet.mjs; claude/ntv-cover-video sửa suaNguoi và nút Thêm người nói | Xong, đang kiểm trọn bộ | Mẫu 6 con làm thử 15 giây đủ 6 |
| Cover: bấm Vẽ phim lúc còn bắt động tác thì xếp hàng rồi tự vẽ | claude/ntv-cover-video | Xong ở e87568c, chờ ghép | Có bài kiểm |
| Cover: tiếng hát la la, đồ rê không chép thành lời thoại | claude/ntv-cover-video | Xong, đang kiểm trọn bộ | Bài kiểm nhiều kiểu hát và câu nói thật không bị bỏ nhầm |
| Cover: làm thử 15 giây xong phải chỉ cách làm cả video | claude/ntv-cover-video | Xong, đang kiểm trọn bộ | Bài kiểm trang: có nút, bấm là đổi đoạn |
| Cover: nút Hoàn tác sau khi xóa cú rồi sang màn khác phải có tác dụng | claude/ntv-cover-video | Xong, đang kiểm trọn bộ | Bài kiểm trang |
| Cover: app tắt giữa lúc viết kịch bản thì có nút Viết tiếp, nói rõ đã xong mấy phần | claude/ntv-cover-video | Xong, đang kiểm trọn bộ | Bài kiểm: gửi lại đúng lựa chọn cũ, phần cất dở dùng lại |
| Cover: làm thử rồi lấy cả video thì nhân vật không được đổi người đóng; đoạn thử cắt từ bản đã xem, khỏi gọi Claude lại | claude/ntv-cover-video | Xong, chờ kiểm trọn bộ | Bài kiểm: cùng vai, cùng người đóng, không thêm lượt Claude |
| Cover: đã sang đoạn khác hay viết kịch bản mới thì thôi tự sửa phim cũ; kịch bản viết dở thì mở ngay bước Kịch bản | claude/ntv-cover-video | Xong, chờ kiểm trọn bộ | Có bài kiểm |
| Cover: bắt động tác chạy song song lúc Claude viết kịch bản, khỏi chờ thêm khi bấm Vẽ | claude/ntv-cover-video | Xong, chờ kiểm trọn bộ | Bài kiểm: chạy một lần, lúc đang viết; dừng viết thì dừng theo |
| Cover: đổi đoạn lúc đang bắt động tác thì dừng việc cũ rồi làm luôn; bản mới cần thêm công cụ thì ghi còn thiếu, không ghi tạm dừng tải | claude/ntv-cover-video | Xong, chờ kiểm trọn bộ | Có bài kiểm |
| Cover: cú dưới 5 khung do tìm nhầm chỗ cắt thì nhập vào cú bên cạnh | claude/ntv-cover-video | Dở, mới qua bài cover 54/54, chưa kiểm trọn bộ | Phim không chớp hình đầu |
| App chết đột ngột thì tiến trình Claude còn chạy tiếp | Chưa giao, phiên chính quyết | Chưa làm | Tắt ngang app thì không còn tiến trình Claude nào của app |
| Cover: nghe đủ câu khi nhạc nền to | claude/ntv-cover-tieng | Xong; chưa thử phim thật | Số trước, sau ở COVER.md; chưa thử phim thật, chưa chạy Windows |
| Cover: phim không lời hay rất ít lời, nghe không được bịa ra câu | claude/ntv-cover-tieng | Chờ ghép | Bài không lời 0 câu, 72 bài người thật không đổi; phiên phim dài thử trên tieng.wav đã sai; chưa chạy Windows |
| Claude viết cảnh nhanh hơn: xem thử ít lần hơn | claude/ntv-thu-app-that | Xong; chưa đo lại bằng Claude thật sau khi gộp | So 2 phim mỗi bên, chất lượng không giảm |
| Dựng cảnh bằng Python nhanh hơn | agent trong phiên chính | Xong (981ccef, kho_tinh đạt) | Đầu ra giống hệt trước khi sửa |
| Đóng gói đủ bản nặng, bản nhẹ, mã nguồn | nhánh chính | Xong, lượt 53111451292 (18ec1ba) ra đủ ba gói, đã gửi; lượt trước 53094743332 (68d4e7d) | Lượt kiểm ra đủ ba gói |
| Phim 3 phút không lời, kịch bản kịch tính, nhiều hiệu ứng, nhạc sôi động cho trẻ em | claude/ntv-phim-3-phut | Đang làm | Đủ 180 giây, người xem độc lập kể lại được chuyện, đã gửi người dùng |
| Nhạc thiếu nhi sôi động, hay hơn nhạc mẫu đang có | claude/ntv-nhay-hat | Đang làm | Người dùng nghe thấy hay hơn nhạc mẫu |

## B. Bản sau nữa
| Việc | Nhánh | Trạng thái | Thế nào là xong |
|---|---|---|---|
| 14 dáng bàn tay | claude/ntv-dong-tac | Xong (4c0cac5); mới xem hình hát, nhảy hip hop, vẫy, ôm, bắt tay | Xem lại hình mọi điệu nhảy, cầm đồ, ôm, bắt tay |
| 21 đồ vật mới, hình xem thử trong xưởng to hơn | claude/ntv-may-moc | Xong (a746144) | |
| Con vật mới: cua, rùa biển, nhện, ốc sên, trâu, hươu cao cổ... | claude/ntv-may-moc | Xong | Xem hình từng con |
| Claude nói rõ khi phải thay con vật, đồ vật | claude/ntv-may-moc | Xong, có khung báo; chưa thử Claude thật | |
| Xe rẽ, lùi, quay đầu, ngược chiều, va chạm vui | claude/ntv-xe-re | Xong | Cảnh cũ không đổi |
| Người, thú, robot lên xe lái, xuống xe | claude/ntv-them-xe | Xong | Tay đúng vô lăng, không lún |
| Xe máy, xe đạp, cảnh sát, cứu thương, máy xúc, tàu hỏa, máy bay, thuyền | claude/ntv-them-xe | Xong | Chọn được trong Kho |
| Biển có sóng, bọt, bãi cát để chơi | claude/ntv-bien | Xong | |
| Động tác đời thường: vẽ, câu cá, chụp ảnh, chèo thuyền, ăn, ngủ... | claude/ntv-bien | Xong | |
| Máy 8 GB RAM không tràn bộ nhớ; trang Đang mở app; app không đứng khi chép tệp | claude/ntv-cover-giao-dien | Xong | |
| Chân hết trượt khi đi theo tệp động tác | claude/ntv-nhan-vat-dong-tac | Xong (908860e), phần còn nợ ở ba dòng dưới | |
| Chạy theo tệp động tác chân còn trượt khoảng 20 cm/s khi dữ liệu nhiễu | claude/ntv-nhan-vat-dong-tac | Chưa làm | Đo và xem hình trên video người thật |
| Nằm, gập bụng theo tệp động tác: chân có lúc giật | claude/ntv-nhan-vat-dong-tac | Chưa làm | Đo và xem hình trên video người thật |
| Động tác kết thúc ở tư thế ngồi thì đứng lên đột ngột | claude/ntv-nhan-vat-dong-tac | Chưa làm | Đo và xem hình trên video người thật |
| Người mặc váy, nhất là trẻ em: váy lật ở động tác ngồi, đá, nhảy | claude/ntv-nguoi | Xong. Đo lại bằng hai bộ đo riêng: không thấy da hở ở nửa trên đùi, cả khi ngồi xe; váy còn phồng nhẹ khi trồng chuối, lăn, nhặt. Chưa quét mọi mẫu với mọi động tác ở phiên ghép | Bài kiểm quét mọi mẫu mặc váy; người khác đo lại bằng số và hình |
| Hát khi cầm lồng đèn, muôi: đồ che mặt | claude/ntv-cam-xuc | Xong, vào nhánh chính ở 18ec1ba | Xem hình trước, sau |
| Cô Lan ngồi ghế: tóc văng ra trước, quấn cằm | claude/ntv-cam-xuc | Xong, vào nhánh chính ở 18ec1ba | Xem hình trước, sau |
| Tương tác dua: tay không chạm hông | claude/ntv-cam-xuc | Xong, vào nhánh chính ở 18ec1ba | Xem hình trước, sau |
| Ôm: vành mũ đầu bếp cấn đầu người kia | claude/ntv-cam-xuc | Xong, vào nhánh chính ở 18ec1ba | Xem hình trước, sau |
| Soi lỗi độc lập | claude/ntv-soi-loi | Đã ghép tới f6e7d5e, còn Đang làm | |
| LỖI NGƯỜI DÙNG: kể hổ, gấu, 3 xe mà phim bỏ gấu, chỉ một xe, lại báo "app chưa có" | claude/ntv-soi-loi | Đã ghép. Phim Claude thật đạt khi có chọn sẵn Hổ, Bến Út (bản cũ cùng lựa chọn: bỏ gấu, một xe); không chọn sẵn ai cũng đạt | du_nguoi.test.mjs; phim đúng lời kể đó đủ hổ, gấu, 3 xe, không thoại, cả khi chọn sẵn và không chọn |
| Màu xe theo lời kể (mọi xe biết nói, xe mẫu, xe bánh lớn của thú) | claude/ntv-soi-loi | Xong, phiên GHÉP xác nhận đã gộp và vẽ thử đúng màu | mau_xe.test.mjs, phim Claude thật "xe buýt xanh" |
| Nhắc phim đang dở ở trang chính; bấm Làm tiếp thì phim dở chạy trước phim chờ | claude/ntv-soi-loi | Xong, phiên GHÉP báo đã gộp | Bài kiểm, ảnh 1366x768 và màn hẹp |
| Gõ không dấu nhận đồ vật trong kho, siết tên âm | claude/ntv-soi-loi | Xong, phiên GHÉP báo đã gộp | Tên từ hai tiếng, không trùng món khác; tên một tiếng vẫn phải có dấu |
| Nút Dừng lúc Claude viết kịch bản Cover | claude/ntv-soi-loi | Xong, phiên GHÉP báo đã gộp | Dừng rồi viết lại với lựa chọn cũ và mới |
| Soi hình độc lập 3b528eb: lên xuống xe, trẻ đi xe đạp, ba sừng, lộn nhào, ba con thú mặc váy | claude/ntv-soi-loi (hai agent con) | Soi xong 3b528eb, bcf187b, 12da53f. e5cd172: xuống xe chồng nhau đã hết, váy thủng đã đổi yếm. Còn chặn: câu nhắc sai bên cửa không tới xem_thu; Cún, Mèo, Bò, Gấu Trúc nhào lộn rách váy, đề nghị mặc yếm. Chờ quyết: ba mẫu váy có sẵn hở gót khi chạy, nhào lộn; Tê Đá ngồi lơ lửng (lỗi cũ). Chưa soi: vỉa hè, dốc rõ, khổ dọc. 14f78aa: Chị Linh ngồi, phim 8 xe, khung phải bớt và nút Làm lại cho đủ (6 thành 12 xe) đều đạt bằng Claude thật. 2f0b417: câu nhắc bên cửa và đợi lượt ở cửa xe đạt | Ảnh từng mục, xếp loại |
| Phim 3 phút bằng Claude thật | claude/ntv-thu-app-that | Đang làm | Xem hết chỗ nối, tiếng |
| Ngăn Động tác trong Kho tài nguyên | claude/ntv-cam-xuc | Xong | Xem thử, thêm, xóa, gọi được trong phim |
| Xuất 2K, 4K phim nhiều chương | claude/ntv-con-vat | Đã đo, sửa bộ nhớ. Xong, vào nhánh chính ở 18ec1ba | |
| Nâng mức 100 câu thoại cho phim rất dài | claude/ntv-con-vat | Xong | |
| Ô chờ ở màn Đang vẽ hiện đúng bối cảnh của phim | claude/ntv-con-vat | Xong | |
| Ánh sáng bù khi vẽ bằng Blender | claude/ntv-nguoi | Xong | |
| Thêm kiểu người: bộ đội, cảnh sát, bán hàng rong, cô dâu chú rể, em bé bò... | claude/ntv-nguoi | Xong 7 người mới; chưa soi lại hình từng người | Xem hình từng người |
| Soi lại 14 điệu nhảy, cầm đồ, ôm sau khi sửa hướng bàn tay phải | claude/ntv-nguoi, claude/ntv-nhay-hat | Đang làm | Người soi khác người làm |
| Gói nhẹ cho Linux chưa có Python 3.13 | claude/ntv-nhay-hat | Xong | |
| Nhép miệng đúng chỗ có giọng với bài hát của người dùng | claude/ntv-nhay-hat | Xong; chưa chạy bộ nghe Spleeter thật ở phiên ghép | Có số đo |
| Lên, xuống xe hết nhảy cóc, xe đỗ hết nháy; trẻ lái xe đạp vừa tầm; ba sừng; lộn xong đứng lại | claude/ntv-may-moc | Xong, vào nhánh chính ở 18ec1ba. Thêm bcf187b: hết nhắc nhầm đâm nhau khi lên xuống xe, tàu hỏa có bậc lên | len_xe, xe_tre_em, con_vat; xem hình |
| Màu xe theo lời kể (xe buýt xanh ra cam); nhắc phim dở ở trang chính | claude/ntv-soi-loi | Đang làm | Xem hình trước, sau; bài kiểm |
| Người dùng kể "hổ và gấu đuổi theo 3 chiếc xe" mà phim bỏ gấu, chỉ có một xe, app báo "chưa có" (lỗi người dùng gặp trên 68d4e7d) | claude/ntv-soi-loi | Xong, vào nhánh chính ở 18ec1ba (996cddb); phim Claude thật đạt ở nhánh Soi lỗi | Kể lại đúng câu đó: đủ hổ, gấu, ba xe; không báo nhầm; có bài kiểm |
| Người dùng không tìm thấy chỗ chọn nhân vật, bối cảnh, âm thanh từ kho ở trang Làm phim | claude/ntv-cover-giao-dien | Xong, vào nhánh chính ở 18ec1ba (b5d1a71) | Nhìn vào trang thấy ngay chỗ chọn; gộp giữ cả phần nhắc phim dở efe9c6f; có bài kiểm, xem hình |
| Vạt váy Bé Na chĩa nhọn | claude/ntv-nguoi | Đang làm | Xem hình trước, sau; bài kiểm |
| Thú mặc váy: mặc lại váy kín, ảnh Kho khớp phim | claude/ntv-may-moc | Xong, vào nhánh chính ở 18ec1ba | vay_thu.test.mjs, xem hình |
| Chim vỗ cánh, bốn con vẫy đuôi, bốn con thu mình | claude/ntv-may-moc | Xong, vào nhánh chính ở 18ec1ba | |
| Tông màu nối giữa các chương | claude/ntv-thu-app-that | Xong, vào nhánh chính ở 18ec1ba | |
| Xe thú chở hai khách | claude/ntv-nhan-vat-dong-tac | Xong, vào nhánh chính ở 18ec1ba | |
| Nhạc phim thiếu nhi | claude/ntv-nhay-hat | Xong, vào nhánh chính ở 18ec1ba | Thêm nhac_phim.test.mjs vào lượt kiểm |
| Tuyết ban ngày ra màu nâu xám | claude/ntv-phim-3-phut | Xong, vào nhánh chính ở 18ec1ba | Xem hình trước, sau |
| Nhiều người xuống cùng một cửa xe đứng chồng nhau; đi xuyên xe khi đứng khác bên cửa (lỗi có từ 68d4e7d) | claude/ntv-may-moc | Xong, vào nhánh chính ở 18ec1ba (e5cd172): xuống xe cách nhau, sai bên thì nhắc; tự đi vòng để bản kế | len_xe.test, xem hình |
| Tê Đá ngồi hoặc ngã thì lơ lửng trên đuôi; app tự cho người đi vòng quanh xe; trẻ ngồi sau xe đạp | claude/ntv-may-moc | Bản kế, ưu tiên 1 | Đo thân cách sàn, xem hình |
| Váy Bé Na ngồi xổm còn vạt tam giác; ống chân Bạn Mai chọc qua vải | claude/ntv-nguoi | Bản kế | Xem hình 4 góc |
| Tuyết ban đêm: bông xám, bụi bánh xe sẫm hơn đường (hieu_ung.py) | claude/ntv-phim-3-phut | Bản kế | Xem hình trước, sau |
| "4 thu mình": thú không cúi đầu, không nhắm mắt nên không ra dáng sợ | claude/ntv-may-moc | Bản kế | Chân vẫn chạm đất, xem hình |
| Thú mặc váy: mở thêm các con đã soi đạt ngoài 7 con đầu | claude/ntv-may-moc | Bản kế | Soi đủ góc, đủ dáng |
| Hát cầm ô quét qua mặt; dựa tường còn cách tường | claude/ntv-cam-xuc | Chờ ghép, bài kiểm và khung chạy liền đã xem | Xem hình trước, sau |
| Hai người đều đội mũ ôm nhau: tay không vòng ra lưng | claude/ntv-cam-xuc | Chờ ghép, bài kiểm và khung chạy liền đã xem | Phép đo hai_mu, xem phim chạy liền |
| Tương tác đặt ở giây 0: người thứ hai ngồi thụp, bật dậy, tóc văng xuyên nón | claude/ntv-cam-xuc | Xong ở nhánh, chờ ghép | dang_nguoi.test phần toi, xem khung chạy liền |
| Người thứ nhất quay lưng: người thứ hai đi xuyên qua, app không báo | claude/ntv-cam-xuc | Xong ở nhánh, chờ ghép | Đi vòng; không kịp giờ thì báo Claude; đo khoảng cách hai người |
| Ô biến mất, hiện lại đột ngột quanh động tác toàn thân | claude/ntv-cam-xuc | Xong ở nhánh, chờ ghép | Cụp tán, thu cán; xem khung chạy liền |
| Làm chung: nhắc Claude khi app dời chỗ đứng quá 0,5 m, lối tới bị người, con vật, đồ vật chắn, đang ngồi mà được ôm; chỗ dời tới có người thì chọn chỗ khác | claude/ntv-cam-xuc | Xong ở nhánh, chờ ghép | dang_nguoi.test phần nhac; chạy qua chay_canh xem |
| Cõng, ôm với máy quay tự đặt có lúc dừng hẳn vì KeyError co0 (may_quay.py, lỗi ẩn từ trước) | claude/ntv-cam-xuc | Xong ở nhánh, chờ ghép | dang_nguoi.test phần nhac, may_quay.test |
| Tự tránh người thứ ba; đứng dậy rồi mới ôm | claude/ntv-cam-xuc | Bản kế nữa | Hiện mới nhắc, chưa tự làm |
| Cõng khi cả hai đội nón lá thì bé lơ lửng (lỗi mới của e328faa) | claude/ntv-cam-xuc | Xong, vào nhánh chính ở 18ec1ba (c2056e1) | Xem hình, dang_nguoi.test |
| Lượt kiểm trên GitHub về dưới 30 phút: bài nặng ra 7 máy Windows, 7 máy Linux song song; ôm khi đội mũ chia nhỏ; ve_nhanh.test chạy một mình | phiên ghép | Xong: lượt 53111451292 đạt 20 job trong 29 phút | Không bớt bài nào; đóng gói vẫn chờ mọi job đạt |
| Bài có trình duyệt thật (khoảng 14 tệp) và một phần bài dựng hình trên Windows trước giờ tự bỏ qua trên GitHub, chỉ chạy ở máy ghép: cài trình duyệt ở Ubuntu, trỏ Python có bpy ở Windows | phiên ghép | Đã viết ở nhánh ban-ke, chưa chạy thử | Nhật ký không còn bỏ qua các bài đó vì thiếu trình duyệt, thiếu bpy |
| Bài trình duyệt chạy thật trên Windows bằng Edge có sẵn (không tải trình duyệt), nhóm riêng; mỗi job in số bài bỏ qua, bỏ qua ngoài danh sách bo_qua_cho_phep.json thì job trượt | phiên ghép | Đã viết, thử ở Linux, chờ lượt 53115214408 xong rồi bấm CI | Nhóm trinh_duyet trên Windows đạt, 0 bài bỏ qua ngoài danh sách |
| Kho chừng 40 đồ vật 3D có sẵn (nguon/do_san.py) | claude/ntv-con-vat | Đã gộp ở máy ghép cho bản kế (nhánh ban-ke), chờ kiểm: 55 món, c4351ec | Xem hình từng món, giấy phép |
| Bắt chuyển động dừng hẳn với "max() iterable argument is empty" (cover_dong_tac.py dòng 550, 565); người chạy về phía máy bị xoay lưng dần | claude/ntv-cover-dong-tac | Đã gộp ở máy ghép cho bản kế (nhánh ban-ke), chờ kiểm (4ba389a), phiên Mổ hình đã thử đúng tệp gốc | Đoạn video tái hiện của phiên Mổ hình chạy hết, hướng người không trôi |
| Hướng người, góc máy theo mẫu cover | claude/ntv-cover-hinh | Đã gộp ở máy ghép cho bản kế (nhánh ban-ke), chờ kiểm (5f38f1c) | Đo trên video người thật |

## C. Chờ người dùng quyết
| Việc | Ghi chú |
|---|---|
| Tạo nhân vật từ hình trong video mẫu | Có cần không? Chỉ làm được nhân vật nguyên bản gợi theo, không làm y hệt |
| Chia đôi màn hình, khung đen điện ảnh | Gợi ý của người rà soát |

## D. Chỉ người dùng kiểm được
Tốc độ trên card thật và mốc 15 giây trong 3 phút; cảnh báo của Windows, phần mềm diệt virus; nghe bằng tai giọng đọc, giọng hát; video mẫu thật anh hay dùng.

## Đ. Đợt mở rộng chiều 01/01 (người dùng: "Mở thêm các phiên con xử lý cho xong")
Bản kế chỉ lấy việc đạt và được người khác soi; việc chưa kịp để bản sau, không giữ cả bản để chờ.
| Việc | Ai làm | Nhánh | Thế nào là xong |
|---|---|---|---|
| Sửa do_san.test trượt trên Windows (lượt 53115214408) | Phiên ghép đã làm | claude/ntv-ghep fe776a4 | Đã sửa ở bài kiểm, tái hiện đúng Node 26.15.1; lượt 53118705874 đạt trên Windows |
| LỖI CHẶN trang Làm phim: lấy cảnh mẫu, kể chuyện khác rồi bấm Làm phim thì không gửi (màn 1366x650 câu báo đè nút; cỡ khác mất cú bấm đầu) | Soi lỗi 2 tìm ra, phiên ghép sửa | claude/ntv-ghep | Bài chuột thật ở ba cỡ màn trong chon_kho.test; phiên khác soi lại |
| Bài bấm nút chạy thật trên Windows bằng Edge; đọc và sửa lỗi Windows | Phiên mới: Windows | claude/ntv-windows | Lượt Windows đạt, danh sách bỏ qua có lý do từng bài |
| Phim 15 giây xong trong 3 phút | Phiên mới: Tốc độ | claude/ntv-toc-do | 5 lượt Claude thật, trung bình dưới 180 giây cả viết và vẽ, điểm hình không thấp hơn bản hiện tại |
| Cover video trên 2 phút, trọn phim | Phiên mới: Cover dài | claude/ntv-cover-dai | Hai phim trên 2 phút bằng Claude thật, tắt giữa chừng làm tiếp được |
| 24 lời kể kiểu người dùng thật, tìm lỗi | Phiên mới: Thử 24 chuyện | claude/ntv-thu-24 | Bảng 24 phim, lỗi kèm cách dựng lại |
| Soi lỗi độc lập, người thứ hai | Phiên mới: Soi lỗi 2 | claude/ntv-soi-loi-2 | Kết luận đạt hay chưa cho từng commit được giao |
| Tránh người thứ ba chắn đường; đang ngồi thì đứng dậy rồi mới ôm | Cảm xúc | claude/ntv-cam-xuc | Có phép đo, người khác soi đạt |
| Người tự đi vòng đầu, đuôi xe; trẻ ngồi sau xe đạp như đứng; ông nội lòi giày, lòi đầu | Thêm xe | claude/ntv-them-xe | Có phép đo, người khác soi đạt |
| Tê Đá ngồi lơ lửng; váy Cún, Mèo, Bò, Gấu Trúc; thú thu mình | Robot | claude/ntv-may-moc | Đo thân chạm đất mọi thú |
| Vải váy Bé Na, Bạn Mai khi ngồi xổm; dải vải ngang cẳng chân | Người | claude/ntv-nguoi | Ảnh bốn góc, người khác soi đạt |
| Động tác bắt từ video: chân trượt khi chạy, giật khi nằm, kết thúc ở tư thế ngồi | Bắt chuyển động | claude/ntv-cover-dong-tac | Đo trước, sau trên video người thật |
| Nhân vật hát trong phim ngắn phải có giai điệu | Nhảy hát | claude/ntv-nhay-hat | Claude thật xin hát thì ra bài hát, đo được nốt |
| Phim 3 phút: bốn chỗ chưa ưng | Phim 3 phút | claude/ntv-phim-3-phut | Người khác soi đạt, gửi lại người dùng |
| Đồ vật có sẵn đặt ở sườn đồi, sát nhà lún quá 30 cm (4/110 lượt) | Con vật | claude/ntv-con-vat | Đo lại 110 lượt, không lượt nào lún |
| Kho đồ vật dùng được trong Cover và bảng phân cảnh | Con vật | claude/ntv-con-vat | Chọn được, có bài kiểm |
| Nhân vật cầm, ném, đá đồ vật (bóng, hoa, quà, bóng bay) | Con vật, hỏi Cảm xúc trước khi đụng dien_vien.py | claude/ntv-con-vat | Xem phim chạy, người khác soi đạt |
| Cửa xe mở, đóng khi người lên xuống; mí mắt xe loang đen lúc chớp | Thêm xe | claude/ntv-them-xe | Ảnh trước, sau; người khác soi đạt |
| Chép, xóa trong kho tài nguyên, hủy và duyệt phim dài không làm đứng trang; việc Cover xếp hàng chung trên máy ít RAM | Giao diện, phần cover.mjs hỏi Cover | claude/ntv-cover-giao-dien | Đo trang vẫn bấm được lúc chép 2 GB |
