# Bàn giao cho phiên mới (01/01/2027, 17h50)

Đọc tệp này trước. Chỉ mở KE_HOACH.md khi cần tra; không đọc lại lịch sử phiên cũ, không gọi lại phiên cũ.

## Đang ở đâu
- Bản người dùng đã nhận: 68ddf6f (claude/ntv-ghep, lượt 53123735213, đạt Windows và Linux).
- Máy người dùng: Windows, Ryzen 7 H 255, Radeon 780M, 31 GB RAM. Phim 12 giây chờ 4 phút 29, Claude chiếm 4 phút 22, vẽ 7 giây. Phim 300 giây, 14 chương mất 2 giờ 32.
- Mọi phiên cũ đã dừng để tiết kiệm hạn mức.

## Việc 1: đóng gói bản kế
Nền: claude/ntv-ghep-do 1b147ab. Cây tệp là 8fe9dec (7d39927, mí mắt, hát). 7b5d420 nằm trong lịch sử, có thêm pháo hoa, trang Làm phim, giữ ô. Lời ghi của commit 1b147ab nêu bài nào đạt, bài nào chưa chạy.
- Lỗi phải sửa trước: giọng nói con vật mẫu còn ngược (Mèo Mướp trầm hơn Hổ Lửa); d464b4a là bản sửa dở.
- Pháo hoa 110f7f6 còn lỗi lơ lửng ở Phố Tết (claude/ntv-phim-3-phut, phim_3_phut/SOI_110f7f6.md): sửa hoặc để lại.
- f9121c7 soi không có lỗi chặn; ca3739b là bản sửa tiếp, dở, chưa kiểm.
- Kiểm: chạy nốt bài thiếu, python phim3d/dong_goi.py, đẩy claude/ntv-ghep, bấm .github/workflows/ntv-windows.yml (khoảng 30 phút). Đạt thì gửi đủ ba gói theo CLAUDE.md mục 5.

## Việc 2: tốc độ
- claude/ntv-toc-do ce8db06: bản xem trước và nút "Giữ bản này", dựng cảnh nhanh, màn kết quả tách giờ, vẽ nhiều luồng (chỉ lợi cho máy không card). Chưa đo chính thức, chưa thử với Claude thật đủ. Vẽ nhiều luồng còn sót trình duyệt chạy ngầm 2/24 lượt khi hai cái cùng sập; bản vá ghi trong claude/ntv-thu-app-that, THU_APP_DO_DANG.md.
- claude/ntv-phim-dai-song-song a4c80f2: viết 3 chương cùng lúc (người dùng đã chốt: mặc định 3, chọn 1 tới 5, ít RAM tự giảm, hết lượt thì giữ chương đã xong). Dở, chưa kiểm.
- claude/ntv-windows b4c8991: app chết thì Claude dừng theo; chưa thử trên Windows. Bài cover_giao_dien còn trượt ngẫu nhiên.

## Việc 3: lỗi xe
- claude/ntv-may-moc 12623f4: hết lỗi người thứ ba bay xuyên xe; CÒN người lớn teo lại khi lên xe có mui, rô bốt đầu hộp nhào lộn chìm đầu. Phần sửa dở (15c1675) chỉ có trong máy phiên Robot, có thể mất.
- claude/ntv-them-xe c69ec87: cửa xe mở, đóng; cửa còn quét qua người đứng cạnh; dở, chưa kiểm. Cảnh dựng lại: claude/ntv-soi-loi-2.

## Gác lại
- 4bad4b7 (claude/ntv-nguoi): váy khi ngồi xổm CHƯA kín khi nhìn từ trước, không gộp khi chưa sửa. Hỏi lại claude/ntv-soi-loi 6ceecf9.
- claude/ntv-con-vat e15b7a5: cầm, tung, sút, trao quà, đồ tự lăn; chưa chạy đủ bộ, chưa soi.
- claude/ntv-dong-tac (nằm tựa nhau), claude/ntv-cam-xuc, claude/ntv-cover-*: xem lời ghi commit cuối của từng nhánh.
- 12 chuyện thử còn lại (claude/ntv-thu-24), cover trọn phim 3 phút (claude/ntv-cover-dai).

## Vì sao đợt trước lâu, tốn hạn mức mà việc không xong: đừng lặp lại

Kết quả thật ngày 01/01: gửi được bốn bản (13h, 15h41, 16h50, 17h38), nhưng lúc dừng còn hơn mười nhánh dở, chưa vào app.

| Nguyên nhân | Bằng chứng | Phiên sau làm thế nào |
|---|---|---|
| Mở hơn 25 phiên cùng lúc | Nhiều phiên cùng sửa dien_vien.py, viec.mjs, mặt đất; mất công hỏi nhau, gộp lại | Một phiên, một việc. Tối đa 2 agent, chỉ khi hai phần không chung tệp |
| Phiên quá dài | Nhiều phiên giữ 300 tới 780 nghìn token; phiên Robot đọc lại khoảng 365 triệu token, viết ra 1,5 triệu | Xong một việc thì cập nhật tệp này rồi mở phiên mới. Lọc nhật ký, chỉ đọc đoạn cần |
| Nhắn tin liên tục | Mỗi tin đánh thức một phiên dài; phiên điều phối trả lời từng tin và báo người dùng từng chút | Không báo giữa chừng. Chờ lượt kiểm bằng một lệnh nền, không hỏi lặp |
| Phạm vi cứ phình ra | Soi ra lỗi nhỏ là giao sửa ngay, sửa xong lại sinh lỗi mới (sửa đợi cửa xe 2f0b417 gây lỗi người bay xuyên xe) | Chốt danh sách trước khi làm. Lỗi mới ghi vào mục Gác lại. Chỉ sửa ngay lỗi làm hỏng phim, mất dữ liệu, hở hang |
| Làm nhiều, gộp ít | Chỉ một phiên ghép, mỗi lượt kiểm khoảng 30 phút; nhánh nằm chờ rồi cũ đi, phải gộp lại | Không bắt đầu việc mới khi việc trước chưa vào bản gửi |
| Bấm kiểm khi chưa thử ở máy | a5761b3 trượt ở bước đóng gói; ebdbb67 bị hủy vì thiếu bản sửa nút | Trước khi đẩy: chạy bài liên quan và dong_goi.py. Gom đủ rồi mới bấm một lượt |
| Báo xong quá sớm | Nút Làm phim sửa ba lần; hát báo đạt rồi lại lộ giọng con vật sai | Dựng lại đúng lỗi, sửa, thử lại đúng lỗi đó bằng thao tác thật rồi mới nói xong |
| Tối ưu sai chỗ | Lo tốc độ vẽ trong khi máy người dùng mất 97% thời gian chờ Claude. Có tệp hỗ trợ mới biết | Xin số đo từ máy người dùng trước. Cần thì nhờ gửi tệp ở Cài đặt, Lưu tệp hỗ trợ |
| Hứa giờ sát quá | Nhiều lần trễ, phải báo lại | Tính cả 30 phút lượt kiểm và một lần trượt |
| Máy tạm đầy đĩa, nhiều bài nặng chạy chung | Bài kiểm trượt hoặc hết giờ giả, mất công dò | Xem ổ đĩa trước, chạy từng nhóm bài |

Dấu hiệu phải dừng và hỏi người dùng: sửa cùng một lỗi tới lần thứ ba; một việc quá 2 giờ chưa có gì gộp được; sắp cần mở thêm agent; việc mới không nằm trong danh sách đã chốt.
