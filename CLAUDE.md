# Quy tắc bắt buộc của dự án NTV Render Video Game

> Bạn đang được app gọi để viết cảnh phim (`canh.py`), lập dàn ý, tạo nhân vật hay cover video thì BỎ QUA tệp này, chỉ làm theo lời nhắc của app.

Người dùng đặt ra các quy tắc dưới đây. Mọi phiên, mọi agent làm việc trên dự án đều phải theo. App nằm ở `phim3d/`.

## 1. Lập kế hoạch trước khi làm
- Mỗi lần nhận việc: ghi vào `KE_HOACH.md` từng việc một, rõ làm gì, nhánh nào, thế nào là xong. Ghi xong mới làm.
- Đọc lại nguyên văn lời người dùng rồi mới ghi; mỗi ý trong lời nhắn phải có một dòng. Không gộp, không lờ đi ý nhỏ.
- Việc xong, hỏng, hoãn hay đổi người đều cập nhật ngay. Trước khi đóng gói: rà lại `KE_HOACH.md` với lời người dùng, việc nào chưa xong phải nói ra, không giấu.

## 2. Một phiên, một việc
- Phiên chính tự làm trong phiên đó: không mở phiên con, không gọi lại phiên cũ. Người dùng cần tiết kiệm hạn mức.
- Xong một việc thì cập nhật `BAN_GIAO.md` rồi dừng, hỏi người dùng trước khi sang việc kế.
- Lỗi nhỏ tìm thêm thì ghi vào mục Gác lại của `BAN_GIAO.md`, không tự sửa lan.
- Chỉ báo người dùng khi có gói hoặc cần người dùng quyết.

## 3. Tối đa 2 agent, chỉ khi thật cần
- Mặc định không dùng agent. Cần lắm mới dùng, không quá 2 agent cùng lúc, và hai agent không sửa chung tệp.
- Lời giao việc phải có đủ: mục tiêu; tệp được sửa, tệp không được đụng; nhánh; cách kiểm; thế nào là xong. Thiếu một mục thì chưa giao.
- Nhận kết quả phải tự kiểm lại bằng chứng (bài kiểm, hình, phim), không chỉ tin lời báo.

## 4. Chất lượng
- Bài kiểm trượt thì không đẩy. Không nới, không bỏ bài kiểm để qua.
- Phần nào có hình, có tiếng thì phải xem, phải đo trên phim thật.
- Báo cho người dùng bằng tiếng Việt dễ hiểu, đúng sự thật: đã kiểm gì, chưa kiểm gì.

## 5. Mỗi lần đóng gói gửi đủ ba thứ
1. **Bản nặng**: `NTVRenderVideoGame-Windows`, có sẵn mọi công cụ.
2. **Bản nhẹ**: `NTVRenderVideoGame-Ban-nhe`, khoảng 25 MB, mở lên app tự tải phần còn thiếu.
3. **Toàn bộ mã nguồn**: `NTV-Ma-nguon`, kèm `MA_NGUON.md` chỉ cách chạy và tự đóng gói.

Cả ba tạo từ cùng một commit, do `.github/workflows/ntv-windows.yml` làm sau khi mọi bài kiểm Windows và Linux đạt. Gửi kèm: cách mở app, có gì mới, việc nào chưa xong, điều gì chưa kiểm được.

## 6. Giữ an toàn
- Không đưa thông tin cá nhân của người dùng vào mã, commit hay dịch vụ ngoài. Nhân vật chỉ nguyên bản. Công cụ thêm vào phải có giấy phép cho phép đóng gói và dùng kiếm tiền.
- Chỉ đẩy lên nhánh được giao. Không tạo pull request khi người dùng chưa yêu cầu. Không ghi tên model trong commit và mã.
