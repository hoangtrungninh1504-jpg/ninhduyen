# Sổ phiên thử app: dừng giữa chừng 01/01/2027, khoảng 10:45 UTC

## Xong
- **fe776a4**: giao được, còn giật khung ở cận mặt người (đã sửa ở 59666a5, có trong 68ddf6f). Gói đã thử là mã của nó cộng các sửa trên nhánh này.
- **Phim 60 giây, viết song song với vẽ**: 1271 và 1432 giây; làm lần lượt 1738 và 1576 giây. Nhanh hơn chừng 18%, mới 2 lượt mỗi cách.
- **dc32739 (vẽ nhiều trình duyệt): chưa đạt, còn một lỗi.** Hai trình duyệt sập sát nhau thì 2/24 lượt sót một cái chạy ngầm (trình duyệt giả).
  Vá ở `ve_nhanh.mjs`, hàm `chayMot`: `if (het) return; const p = ps[k] = await mo(k); if (het) return void await p.dongLai();` Sau vá: 0/72 lượt sót, ve_nhanh và card 32 bài đạt. Đã gửi phiên Tốc độ, chưa biết đã đưa vào chưa.
  - Giống từng byte bản cũ: 15 giây có tiếng 360p; ba đoạn có hòa, quét 360p và 1080p; 3 giây 360p, 720p, 1080p.
  - 4 nhân, không card, mỗi số một lượt: 109,3 xuống 40,9 giây; 83,5 xuống 32,5; 1080p 281,9 xuống 83,2, đỉnh 3,7 GB.
  - Giả máy 8 GB, 2 nhân, trần thật 4,3 GB: đỉnh 1,9 GB ở 1080p, cảnh 3 giây, không tràn.
  - Dừng, giết ngang app, giết trình duyệt thật: sạch, phim vẫn đúng từng byte. Chưa kiểm trên Windows.

## Trên nhánh này
- 7e2b637, 680fd34: chặn Claude đọc phim khác, đồ vật thường không có mặt. Claude thật: 7e2b637 đạt phim 15 và 60 giây; cả hai đạt một phim Cover. Chưa thử luật PowerShell trên Windows.
- e4d1ad8: tài liệu `may_theo` không đưa sẵn số rung.
- 5dc16df: dặn Claude ghi cảnh bằng Write, Edit, vì ghi qua lệnh bị từ chối và phải viết lại cả tệp. Chưa báo phiên nào. d0cf21f có lời dặn tương tự trong `KE_DU` (kho.mjs), khi gộp chỉ giữ một.
- Chưa chạy bộ kiểm đầy đủ cho nhánh, chỉ chạy các tệp liên quan.

## Dở
- **d0cf21f (bản xem trước): CHƯA có kết quả.** Mới đọc mã và đóng gói, chưa phim nào được làm. Cần thử bằng Claude thật: "Giữ bản này" rồi sửa và xuất nét; để yên cho bản chỉnh tự thay; tắt app giữa chừng; cảnh đầu lỗi không hiện bản hỏng.
- **Gói 68ddf6f** (lượt 53123735213 đã đạt): chưa thử. Nên thử cả tắt app giữa chừng, nâng cấp từ bản cũ, cảnh mẫu.

## Lỗi nhỏ đã thấy, chưa sửa
- Cover chép tiếng hát, tiếng cười thành lời ("Đo, đo, đo").
- Cover: bấm Vẽ phim lúc còn bắt động tác thì người dùng phải tự quay lại bấm lần nữa.
- Cover: ông nội đang nói, giây 6,8 tới 9, bị Cu Tí che mà vẫn được 98 điểm. Phiên Mổ hình đang làm phép đo.
- `chuyen_canh.test`: bài bộ nhớ trang vẽ dễ trượt khi máy bận.
- CLAUDE.md ghi gói nhẹ 25 MB, thật khoảng 34 đến 36 MB: chờ người dùng quyết.
