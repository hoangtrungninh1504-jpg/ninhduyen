# Tiến độ NTV Render Video Game

**Nhánh đang làm: `claude/ntv-ghep`** (repo `ninhduyen`). Cập nhật: 01/01/2027.
Lấy bản mới nhất: `git fetch origin claude/ntv-ghep && git checkout -B claude/ntv-ghep FETCH_HEAD` (commit việc dở trước khi chạy).

## Dự án là gì
App Windows làm phim hoạt hình 3D từ lời kể: Claude viết cảnh, app dựng hình, tiếng, ghép phim. Mã ở `phim3d/` (`app/` giao diện và hàng đợi, `nguon/` nhân vật, xe, tiếng).
Máy người dùng: Windows, Ryzen 7 H 255, Radeon 780M, 31 GB RAM. Bản cũ: phim 12 giây chờ 4 phút 29, Claude chiếm 4 phút 22; phim 300 giây, 14 chương mất 2 giờ 32.

## Đã xong
- Gói mới nhất người dùng có: 6e38105 (lượt 53181480894, đạt Windows và Linux): tốc độ, lỗi xe, giao diện Làm phim hai cột.
- Việc 1: giọng con vật đúng loài (`nguon/kho_nv.py`, `giong_noi.py`, bài `kiem_giong_con_vat.py`), gộp pháo hoa, trang Làm phim, Kho, Cover.
- Việc 2, tốc độ: đã gộp vào `claude/ntv-ghep` (8e3389f), đạt trên Linux. Claude giả: phim 15 giây xem được sau 159 đến 199 giây (trước 306 đến 392); phim 120 giây còn khoảng 95 giây (trước 197).

- Việc 3, lỗi xe: đã gộp. Người lên xe giữ nguyên cỡ và cúi vào, rô bốt nhào lộn không chìm đầu, cửa xe không quét qua người. Đã xem ảnh trước và sau.

## Đang dở
- Đã gửi gói 388bdd7 (bỏ chữ Việt trong phim).
- Gói tiếp trên `claude/ntv-ghep`: Cover luôn ra phim, câu báo không che nút, các phần Cover dở, người mặc váy từ chối động tác nằm bắt từ video, phim nói tiếng Anh (giọng Piper en_US-ljspeech-medium, phạm vi công cộng). Chờ kiểm Windows rồi gửi đủ ba gói.

## Bước tiếp theo
1. Soi bằng mắt người mặc váy ở mọi động tác nằm, ngồi xổm, co gối CÓ SẴN trong kho (`dong_tac.py`, `thu_vien_dt.py`): bài kiểm váy đo số đạt nhưng hình vẫn có thể hở. Cách chặn đã có: `ho_vay` trong `dong_tac_ngoai.py`.
2. Nhờ người dùng thử Cover thật bằng video 10 đến 15 giây, thử một phim tiếng Anh: chưa chạy bằng Claude thật, chưa nghe bằng tai.
3. Để ý `chon_kho` bài "bấm Làm phim bằng chuột thật" (màn 936x1068, ngừng 1100 ms): trượt một lần lúc máy nặng, chưa rõ nguyên nhân.

## Quyết định đã chốt
- Người dùng cho tự sắp xếp việc song song khi không đè tệp, tối đa 2 agent.
- Phim làm cho người xem nhiều nước: chữ hiệu ứng trên hình theo kiểu quốc tế (BOOM!, SCREECH!), không Việt hóa. Mã tự đổi ở `tieng_quoc_te` trong `nguon/hieu_ung.py`. Chỉ ghi chữ Việt khi lời kể yêu cầu. Biển hiệu, mặt đường, tên xe, nhãn đồ vật, cổng chào cũng viết tiếng Anh; thêm món mới có chữ thì viết tiếng Anh. Giao diện app và tên nhân vật vẫn tiếng Việt.
- Sửa `nguon/do_san.py` thì phải dựng lại `do_san/` (`python do_san.py dung`, `chup`).
- Phim dài viết cùng lúc: mặc định 3 chương, chọn 1 tới 5, ít RAM tự giảm, hết lượt Claude thì giữ chương đã xong.
- Việc 2 và 3 chạy song song bằng 2 agent, chia theo `app/` và `nguon/`.
- App coi là hoàn chỉnh khi: Việc 2, 3 vào gói đạt Windows; người dùng làm 5 phim không hỏng; chờ ngắn hơn trước; lỗi khó chịu đã sửa. (Em đề nghị, chưa được xác nhận.)
- Đề nghị bộ 10 lời kể mẫu để so các gói: chờ người dùng gửi.

## Chưa kiểm được
- Claude thật: tốc độ, bản xem trước (cần dòng `# ĐỦ:`), độ liền mạch giữa các chương viết cùng lúc.
- Giọng con vật mới đo độ cao, chưa nghe bằng tai. Bộ nhớ thật khi viết 3 chương cùng lúc.

## Lỗi nhỏ gác lại
- Váy chưa kín khi ngồi xổm, nhìn từ trước (`claude/ntv-nguoi` 4bad4b7, chưa gộp).
- Pháo hoa Phố Tết: cắt sang cận mặt thì bông nở lơ lửng ngang đầu.
- Con vật tự tạo mà tên không nhắc loài ("Miu") thì giọng chọn theo cỡ người; chọn giọng trong xưởng là được.
- Một trình duyệt vẽ sập đúng lúc hết khung thì lùi về vẽ một trình duyệt, phim đúng nhưng chậm.
- Viết 3 chương có thể mở tới 6 trình duyệt ngắn hạn: để ý máy 14 đến 16 GB.
- Chưa gộp: cầm, tung, trao đồ (`ntv-con-vat`), nằm tựa nhau (`ntv-dong-tac`), `ntv-cam-xuc`, `ntv-cover-*`, 12 chuyện thử (`ntv-thu-24`).

- Claude hỏng lúc bản xem trước chưa vẽ xong thì bỏ luôn bản đó, phim báo lỗi; có thể vẽ nốt để cứu phim.
- Xe: người lớn sau Lam Lam cúi rất thấp; Hươu Cao Ráo lòi sừng 4 cm; đổi cỡ nhân vật thì lệch ghế 4 đến 7 cm; app nhắc nhầm trà sữa, dưa hấu chìm đất lúc nhào lộn; đuôi ba con vung gắt lúc nhào lộn.

- CSS cũ của trang Làm phim (`.the5`, `.dien-vien`, `.chon-kho`...) trong `lam_phim.css`, `man_hep.css` không còn dùng, chưa dọn.

## Lỗi cần tránh
- Windows dùng lại số tiến trình rất nhanh: bài kiểm phải xem dòng lệnh trước khi tắt, kẻo tắt nhầm bài khác.
- Claude giả phải chờ sự kiện, không chờ số giây cố định.
- Không mở nhiều phiên cùng sửa một tệp; xong phần nào gộp ngay phần đó.
- Không đẩy khi chưa chạy `thu_may.mjs kho`: lượt đầu Việc 1 trượt vì vậy.
- Bài kiểm trên Windows: tách dòng bằng `/\r?\n/`; không xóa thư mục đang đứng trong đó.
- Bài kiểm sinh `nhac_hat_*.wav` trong `phim3d/`: không `git add` nhầm.
- Sửa chỗ đợi cửa xe từng sinh lỗi người bay xuyên xe: chạy lại đủ bài xe.
