> Sổ cũ, chỉ để tra. Tiến độ hiện tại ở `TIENDO.md`.

# Bàn giao cho phiên mới (01/01/2027, 17h50)

Đọc tệp này trước. Chỉ mở KE_HOACH.md khi cần tra; không đọc lại lịch sử phiên cũ, không gọi lại phiên cũ.

## Đang ở đâu
- Bản mới nhất: e402d9e (claude/ntv-ghep, lượt 53159320972, đạt đủ Windows và Linux, tải được tới 01/04/2027). Bản trước: 68ddf6f.
- Máy người dùng: Windows, Ryzen 7 H 255, Radeon 780M, 31 GB RAM. Phim 12 giây chờ 4 phút 29, Claude chiếm 4 phút 22, vẽ 7 giây. Phim 300 giây, 14 chương mất 2 giờ 32.
- Người dùng đã cho làm Việc 2 và Việc 3 song song, hai agent, trong hai worktree tại máy của phiên: viec-2 (chỉ sửa app/), viec-3 (chỉ sửa nguon/). Hai nhánh này CHƯA đẩy lên, mất máy là mất: xong phần nào thì gộp vào claude/ntv-ghep và đẩy.

## Việc 1: XONG
- Giọng con vật: kho_nv.dung đưa cả công thức mẫu vào t.ct (trước chỉ đưa tên, nên app chọn giọng bừa); mẫu đổi tên nhớ loài qua ten_mau. Kiểm: app/test/kiem_giong_con_vat.py, thêm chữ "nghe" để đo trên tiếng thật (Mèo Mướp 277 Hz, Hổ Lửa 115 Hz).
- Đã gộp 7b5d420: pháo hoa, trang Làm phim, Kho, Cover cho máy yếu, Cover hết câu bịa, giữ ô.
- Bài học: trước khi đẩy, chạy cả `node app/test/ci/thu_may.mjs kho <thư mục>`, không chỉ *.test.mjs. Lượt đầu trượt vì kịch bản này chưa chờ kho.xuat; hai bài khác trượt vì xuống dòng \r\n và xóa thư mục đang đứng trong đó trên Windows.

## Việc 2: tốc độ
- claude/ntv-toc-do ce8db06: bản xem trước và nút "Giữ bản này", dựng cảnh nhanh, màn kết quả tách giờ, vẽ nhiều luồng (chỉ lợi cho máy không card). Chưa đo chính thức, chưa thử với Claude thật đủ. Vẽ nhiều luồng còn sót trình duyệt chạy ngầm 2/24 lượt khi hai cái cùng sập; bản vá ghi trong claude/ntv-thu-app-that, THU_APP_DO_DANG.md.
- claude/ntv-phim-dai-song-song a4c80f2: viết 3 chương cùng lúc (người dùng đã chốt: mặc định 3, chọn 1 tới 5, ít RAM tự giảm, hết lượt thì giữ chương đã xong). Dở, chưa kiểm.
- claude/ntv-windows b4c8991: app chết thì Claude dừng theo; chưa thử trên Windows. Bài cover_giao_dien còn trượt ngẫu nhiên.

## Việc 3: lỗi xe
- claude/ntv-may-moc 12623f4: hết lỗi người thứ ba bay xuyên xe; CÒN người lớn teo lại khi lên xe có mui, rô bốt đầu hộp nhào lộn chìm đầu. Phần sửa dở (15c1675) chỉ có trong máy phiên Robot, có thể mất.
- claude/ntv-them-xe c69ec87: cửa xe mở, đóng; cửa còn quét qua người đứng cạnh; dở, chưa kiểm. Cảnh dựng lại: claude/ntv-soi-loi-2.

## Gác lại
- Pháo hoa ở Phố Tết: cắt sang cận mặt thì bông nở lơ lửng ngang đầu, trước mặt nhà (claude/ntv-phim-3-phut, phim_3_phut/SOI_110f7f6.md).
- Con vật tự tạo trong xưởng mà tên không nhắc loài ("Miu") thì app không biết là mèo, chọn giọng theo cỡ người. Tạm thời: chọn giọng trong xưởng, hoặc đặt tên có loài.
- Bài kiểm hát ghi tệp nhac_hat_*.wav vào phim3d/ (đã chặn bằng .gitignore).
- CLAUDE.md ghi gói nhẹ 25 MB, thật khoảng 35 MB.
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
