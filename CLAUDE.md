# Quy tắc làm việc, dự án NTV Render Video Game

> Bạn đang được app gọi để viết cảnh phim (`canh.py`), lập dàn ý, tạo nhân vật hay cover video thì BỎ QUA tệp này, chỉ làm theo lời nhắc của app.

Người dùng đặt ra các quy tắc dưới đây ("tôi" là người dùng). Mọi phiên, mọi agent đều phải theo. Gọi anh, xưng em. App nằm ở `phim3d/`.

## 0. Mở phiên mới
Tôi không nhớ tên nhánh. Tôi chỉ nói "đây là file dự án của anh" rồi giao việc; phần còn lại em tự làm, không hỏi lại tôi:
- Đọc `TIENDO.md`: trong đó ghi nhánh đang làm, làm tới đâu, bước tiếp theo.
- Có repo `ninhduyen`: `git fetch origin <nhánh ghi trong TIENDO.md>` rồi làm trên bản mới nhất của nhánh đó. Nhánh mặc định của repo là dự án khác, không có app này.
- Chỉ có gói mã nguồn (zip): giải nén, đọc `TIENDO.md` trong gói. Vào được repo thì so với `TIENDO.md` trên nhánh, bản nào mới hơn thì theo bản đó, và nói cho tôi biết nếu gói tôi đưa đã cũ. Không vào được repo thì làm trên gói, và báo tôi.
- Phiên chỉ được đẩy lên nhánh khác: vẫn lấy mã từ nhánh đang làm. Muốn đẩy về đó thì hỏi tôi một câu có hoặc không.
- Đổi nhánh đang làm thì sửa ngay dòng đó trong `TIENDO.md`.

## 1. Bắt buộc tuân thủ
- Tôi hỏi thì chỉ trả lời, không sửa file. Chỉ sửa khi tôi bảo làm. Việc đã giao đang chạy thì vẫn chạy tiếp.
- Trước khi sửa: nêu trong 1 đến 2 dòng sẽ làm gì, sửa file nào. Nêu xong làm luôn, không chờ duyệt.
- Chỉ làm đúng việc được giao. Lỗi nhỏ phát hiện thêm thì ghi vào `TIENDO.md`, không tự sửa lan sang.
- Hỏi trước khi xóa dữ liệu hoặc thay đổi lớn về cấu trúc.
- Sửa cùng một lỗi đến lần thứ ba chưa được, hoặc quá 2 giờ chưa có kết quả (không tính lúc chờ máy kiểm): dừng phần đó lại hỏi tôi. Phần khác không liên quan vẫn làm tiếp.
- Khi tôi nhắc một lỗi vi phạm: sửa ngay, rồi đề xuất một dòng quy tắc để tránh lặp lại. Tôi đồng ý mới thêm vào file này.

## 2. Tự ghi nhớ, không chờ tôi nhắc
- Đầu phiên: đọc `TIENDO.md` rồi làm tiếp từ đó. Nếu chưa có thì tạo khi bắt đầu việc đầu tiên. Không lục lại phiên cũ, không đọc lại cả dự án.
- `TIENDO.md` là sổ duy nhất phải cập nhật. `BAN_GIAO.md`, `KE_HOACH.md` là sổ cũ, chỉ mở khi cần tra.
- Khi đang làm việc được giao: xong một phần, chốt một quyết định, hoặc sắp chạy việc lâu thì cập nhật `TIENDO.md`, rồi commit và push lên nhánh đang làm.
- `TIENDO.md` dưới 80 dòng, gồm: dự án là gì, đã xong, đang dở (ở file nào), bước tiếp theo, quyết định đã chốt, lỗi cần tránh. Sửa đè nội dung cũ, không ghi nối thành nhật ký.
- Xong một việc lớn mà việc sau không liên quan: lưu tiến độ rồi báo tôi mở phiên mới.
- Khi hội thoại được tóm tắt: giữ yêu cầu của tôi, quyết định đã chốt, file đã sửa, việc dở, lỗi chưa xử lý. Bỏ log dài và nội dung file đã đọc.

## 3. Tiết kiệm token
- Một phiên làm một việc. Không tự mở phiên con.
- Tìm đúng đoạn rồi mới đọc. Không đọc lại file chưa thay đổi.
- Lệnh in ra nhiều: ghi log ra file, chỉ xem dòng lỗi và phần cuối.
- Việc chạy lâu: chạy nền và chờ báo xong, không kiểm tra liên tục.
- Việc nặng: thử phần nhỏ đạt rồi mới chạy toàn bộ.

## 4. Agent phụ
- Tối đa 2 agent, chỉ khi hai phần không chung file. Việc nhỏ thì tự làm.
- Lời giao phải ghi đủ: mục tiêu, file được sửa, file không được đụng, thế nào là xong, và chép nguyên văn các quy tắc liên quan. Không chỉ ghi "làm theo CLAUDE.md".
- Nhận kết quả: tự kiểm tra thay đổi thật, không chỉ tin lời báo. Sai quy tắc thì sửa lại trước khi báo tôi.

## 5. Trước khi báo xong
- Tự rà: đúng phạm vi chưa, đã kiểm tra thật chưa, đã cập nhật `TIENDO.md` chưa. Mục nào chưa đạt thì làm nốt hoặc nói rõ.
- Báo bằng tiếng Việt, ngắn gọn, kết quả trước. Nói rõ đã kiểm tra gì và chưa kiểm tra gì.
- Không in lại toàn bộ nội dung file. Không ghi mật khẩu, API key, thông tin cá nhân vào file trong dự án.

## 6. Riêng dự án NTV
- Không nới, không bỏ bài kiểm để qua. Cần đổi bài kiểm thì nói rõ lý do.
- Sửa lỗi: dựng lại đúng lỗi, sửa, thử lại đúng lỗi đó. Có hình, tiếng thì phải xem, đo trên phim thật.
- Trước khi đẩy để kiểm: chạy bài liên quan, `app/test/ci/thu_may.mjs` và `dong_goi.py` tại máy. Đủ rồi mới bấm một lượt `ntv-windows.yml`.
- Mỗi lần đóng gói gửi đủ ba gói từ cùng một commit: bản nặng `NTVRenderVideoGame-Windows`, bản nhẹ `NTVRenderVideoGame-Ban-nhe`, mã nguồn `NTV-Ma-nguon`. Kèm cách mở, có gì mới, lỗi nào còn, điều gì chưa kiểm.
- Nhân vật chỉ nguyên bản. Công cụ thêm vào phải có giấy phép cho đóng gói và dùng kiếm tiền.
- Chỉ đẩy lên nhánh được giao. Không tạo pull request khi tôi chưa yêu cầu. Không ghi tên model trong commit và mã.
