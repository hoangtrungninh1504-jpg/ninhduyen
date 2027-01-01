# Thử 24 chuyện như người dùng thật

Chạy bản gói nhẹ đóng từ commit 1b2dcb9 (claude/ntv-ghep), giải nén ngoài kho mã, bấm trên trang thật, Claude thật, phim Nháp 15 giây 640x360, tối đa hai phim cùng lúc. Lời kể: `loi_ke.json`; mã lẻ chỉ gõ chữ, mã chẵn bấm chọn món.
Cách soi: người soi không làm phim, xem 5 khung mỗi giây suốt phim, chỗ nghi ngờ cắt khung cỡ thật. Chưa ai nghe bằng tai: mục tiếng chỉ dựa vào số đo và mã cảnh. Máy Linux 4 nhân không card đồ họa, nên phần vẽ chậm hơn máy người dùng.

Dấu: Đ đạt, C chưa, – không xét.

| Phim | Chuyện | Chờ | Claude viết | Nhân vật | Số lượng | Màu | Nơi, thời tiết | Hành động | Xuyên, lơ lửng | Chớp, nhảy | Máy quay | Chữ | Tiếng | Ghi chú thật |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 01 | mèo chó giành cá (không dấu) | 6:04 | 4:19 | Đ | Đ | – | – | C | C | C | Đ | Đ | Đ | C |
| 02 | sinh nhật bé Na | 15:53 | 11:12 | Đ | Đ | – | – | C | Đ | C | C | Đ | Đ | C |
| 03 | 4 xe cảnh sát, 2 xe đỏ | 13:21 | 9:37 | Đ | Đ | Đ | Đ | Đ | C | Đ | C | Đ | Đ | C |
| 04 | lì xì, pháo hoa Tết | 8:07 | 5:25 | Đ | Đ | – | Đ | C | Đ | C | C | Đ | C | C |
| 05 | gấu chúc, chà sữa, mưa | 9:01 | 6:00 | Đ | Đ | – | Đ | Đ | C | C | Đ | C | Đ | Đ |
| 06 | hai bạn che ô đi học | 8:36 | 5:41 | Đ | Đ | – | Đ | Đ | C | C | C | Đ | Đ | C |

## Lỗi chung, nên sửa trước
| Số | Mức | Lỗi | Dựng lại | Nghi ở đâu |
|---|---|---|---|---|
| L1 | NẶNG | Chọn đồ vật Cây ô, Ba lô thì đồ treo cạnh người: nhảy lên ô đứng yên, đầu chui vào tán ô, ba lô tụt khỏi lưng | Phim 06, giây 8,75 và 12,1. `p.do_vat('dv_cayooo', theo=nv)` rồi `nv.lam(t, 'nhảy lên')` | `do_vat(theo=)` bám thân gốc, không bám tay, lưng; hướng dẫn mục 8 chỉ tả gắn vào xe |
| L2 | NẶNG | Quà không mở, không thấy trao quà: cắt cảnh hoặc lóe trắng là xong | Phim 02 giây 11 đến 12,6; phim 04 giây 4,4 đến 7,6 | Hộp quà không có dáng mở; cảnh không dùng lệnh đưa và nhận |
| L3 | NẶNG | Chọn Phố Tết thì không có pháo hoa; phim thay bằng pháo giấy, tia trắng | Phim 04 giây 12,6 đến 15 | `tuy_chon_bc.json`: chỉ `mau_pho_dem` có `phao_hoa`; `hieu_ung.py:855` bỏ qua `mau` của `tia_lua` |
| L4 | VỪA | Khói, bụi dưới mưa ra màu đen: phanh xe như cháy, nhảy vũng nước có khói đen | Phim 05 giây 6,4 đến 7,5; phim 06 giây 12,8 đến 13,6 | `hieu_ung.py`, màu bụi khi trời mưa; cùng họ với lỗi tuyết đêm đã sửa |
| L5 | VỪA | Đồ cầm sẵn tự hiện, tự mất giữa phim: sách Bin, gậy Ông nội, lồng đèn Bé Na. 12 nhân vật có đồ cầm sẵn | Phim 02 giây 10,2 đến 12,9; phim 04 giây 7,6 đến 13; phim 06 giây 6 và 13,2 | `dien_vien.py:67` cất đồ mỗi lần diễn bằng tay rồi lấy lại |
| L6 | VỪA | Thổi nến xong lửa vẫn cháy | Phim 02 giây 8,4 đến 8,8 | `dv_banhkm` dính liền lửa |
| L7 | VỪA | Ghi chú kể chuyện không có trên hình: "giằng co con cá", "mở hộp quà", "được ông bà trao quà" | Phim 01, 02, 04 | Lời nhắc viết ghi chú |
| L8 | VỪA | Mặt Gấu Trúc, Cún buồn mà vẫn cười nhe răng | Phim 05 giây 9,3 đến 11,2; phim 01 giây 13 đến 14,4 | Mặt `cv_truc`, `cv_cun` với cảm xúc buồn |
| L9 | VỪA | Bắt đầu chạy thì người hạ sát đất, chân duỗi ngang như trượt | Phim 05 giây 7,6 đến 8,3, Gấu Trúc | `di(kieu='chạy')` ở thú chân ngắn; chưa dựng lại riêng |

## Lỗi riêng từng phim
- 01 VỪA 0 đến 2: cá treo giữa hai bạn, không ai chạm. VỪA 4,6 đến 7,2: đánh nhau mà đứng cách nhau. VỪA 12,6: giọt nước to bật ra 4 khung.
- 02 NHẸ 9,2: cắt đỉnh đầu bé Na. NHẸ 12,2: ngôi sao lấp lánh che Cu Tí. NHẸ: lời hát không có phụ đề.
- 03 VỪA 2,3 đến 3: mũi xe cảnh sát lún vào đuôi xe đỏ. VỪA 7,25: "đâm nhau" mà thân xe chưa chạm. VỪA 10,7 đến 15: hai xe đỏ dính lồng nhau.
- 04 VỪA 4,4 đến 7,5: ba người đứng im 3 giây. NHẸ 7,5: nhạc phát lại từ đầu ở đoạn hai. NHẸ 7,6 đến 9: ông bà mất đầu ở mép hình.
- 05 NHẸ 0 đến 7,5: gấu đứng lái, không ngồi yên. NHẸ 2,8: trái tim đè vùng phụ đề.
- 06 NHẸ 6,2: đuôi bím tóc Mai xuyên áo. NHẸ 8,9 và 12,3: ô che mắt.

## Lỗi của trang
- VỪA: màn xem phim ghi "làm trong 1 phút 42 giây", người dùng thật ra chờ 6 phút 4 giây; `giay_lam` không tính lúc Claude viết (`viec.mjs:607`, `phong_chieu.js:107`).
- NHẸ: gõ không dấu thì hàng "Có trong kho" trống dù kho có mèo, chó, cá (`lam_phim.js`, `timGoi` so chữ có dấu).
- NHẸ: lời giải thích của Claude (bỏ gì, chưa như ý chỗ nào) nằm trong Việc khác, mở phim ra không thấy.
