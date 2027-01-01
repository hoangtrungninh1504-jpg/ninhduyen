# Cover video: khảo sát công cụ và cách làm

Mục "Cover video" mổ một video mẫu thành số liệu, rồi dựng phim mới bằng nhân vật và bối cảnh trong kho.

## 1. Công cụ đã chọn

Tải riêng một lần trong Cài đặt, khoảng 940 MB, chia bốn phần, thêm phần tách giọng 59 MB để tắt sẵn, thiếu phần nào thì chỉ mất phần đó. Tất cả chạy bằng bộ xử lý, nên card NVIDIA, AMD, Intel hay không có card đều như nhau. Đổi lại, máy có card mạnh cũng không nhanh hơn.

| Phần | Công cụ | Giấy phép | Tải | Đo thật |
|---|---|---|---|---|
| Chung | sherpa-onnx 2.0.4 (chạy cả nghe, tách, đọc) | Apache-2.0 | 17 đến 21 MB | |
| Nghe lời | Whisper large-v3-turbo bản int8, cắt câu bằng Silero VAD | MIT, MIT | 564 MB | 14,4 giây tiếng mất 4,4 giây |
| Nghe rõ hơn, thêm cho phần nghe lời | VietASR Zipformer bản 2025-04-20 cho tiếng Việt; Spleeter 2 stems lọc nhạc trước khi nghe; CED mini nhận tiếng người | Apache-2.0; MIT (xem lưu ý); Apache-2.0 | 60, 35 và 48 MB | 10 giây tiếng mất khoảng 0,2 giây và 0,6 giây |
| Tách giọng khỏi nhạc | UVR-MDX-NET Inst HQ 4 | MIT, phải ghi công UVR (xem lưu ý) | 59 MB | 14,4 giây tiếng mất 7,4 giây |
| Đọc 31 thứ tiếng, có tiếng Việt | Supertonic 3 bản int8, 10 giọng | mã MIT, mô hình OpenRAIL-M | 129 MB | 3,8 giây tiếng mất 1,1 giây |
| Bắt thân, tay, mặt | LiteRT 2.5.1 chạy bốn mô hình của Google (tìm người, thân, tay, mặt) | Apache-2.0 | 20 MB và 65 MB | 1,5 giây video mất 10,7 giây |

Đo ngày 31/12/2026 trên máy đám mây 4 nhân Xeon 2,1 GHz, Linux, Python 3.13, không có card. **Chưa đo trên Windows.** Số của Whisper đo bằng đúng tệp gốc sẽ tải về; máy đám mây có sẵn cách đổi sang tệp nhẹ hơn, mình đã tắt đi khi đo.

Không cần tải thêm gì cho: chỗ cắt, cỡ và chuyển động máy, tông màu, âm lượng, nhịp nhạc. Phần đó là mã riêng bằng numpy, scipy đã có trong bộ dựng hình. Chữ trên màn hình do Claude đọc từ ảnh.

### Nghe lời: trước và sau khi thêm phần Nghe rõ hơn
Đo ngày 1/1/2027 bằng giọng người thật của bộ FLEURS (Google, CC BY 4.0): 18 đoạn chừng 25 tới 42 giây, mỗi đoạn 4 câu, tiếng Việt 6 đoạn, sáu tiếng Anh, Tây Ban Nha, Pháp, Trung, Nhật, Hàn mỗi tiếng 2 đoạn. Trộn với nhạc app tự soạn ở bốn mức, thành 72 bài. Nghe thẳng tiếng của video, không có UVR, như mặc định. Số là phần trăm phải sửa, tính theo từ; Trung, Nhật, Hàn theo chữ, phồn thể coi như giản thể.

| | Không nhạc | Nhạc nhỏ | Nhạc gần bằng giọng | Nhạc to hơn giọng | Chung | Câu bị sót |
|---|---|---|---|---|---|---|
| Tất cả, trước | 9,2% | 10,2% | 15,0% | 45,6% | 20,0% | 27/288 |
| Tất cả, sau | 5,8% | 7,2% | 9,8% | 15,6% | 9,6% | 1/288 |
| Tiếng Việt, trước | 12,8% | 14,0% | 20,7% | 65,7% | 28,3% | 16/96 |
| Tiếng Việt, sau | 4,7% | 6,7% | 8,4% | 15,8% | 8,9% | 0/96 |

Nửa số đoạn để riêng, không dùng khi chỉnh: tiếng Việt 35,0% còn 12,3%; sáu tiếng kia 16,7% còn 11,4% (lỗi lặp câu tiếng Nhật, Trung được vá sau khi xem nửa này). Có UVR: 24 bài, 13,5% còn 7,8% (đo trước lần chỉnh ghép chữ cuối).
Phim không lời: Whisper hay đoán tiếng kêu thành "Whoa!", "Oh, oh", "She passed.". CED chấm từng khúc giống tiếng nói, tiếng hát tới đâu (`_la_loi`): khúc dài từ 1,8 giây cần 0,18, khúc ngắn 0,03, và cả video phải có ít nhất một khúc rõ là tiếng người (nói từ 0,5 hay hát từ 0,45), không thì coi là không có lời. Ngưỡng lấy từ 420 khúc người nói thật và 108 khúc tiếng động, nhạc. Đo lại: 26 bài không lời đều ra 0 câu, gồm phim 180 giây của nhánh claude/ntv-phim-3-phut (trước ra 7 câu) và 10 bài dựng mới sau khi chốt ngưỡng; 10 bài chỉ hai câu nói thật chen giữa tiếng động, nhạc thì đủ 20 câu; 72 bài trên ra giống hệt từng dòng. Giới hạn: người chỉ thì thầm, hay hát bị nhạc che suốt cả video, có thể bị coi là không lời; tiếng cười to trong phim có lời vẫn có khi thành một câu. Máy chưa tải CED thì chỉ dọn được chữ kiểu "Mmmmmm".
Với giọng máy rõ, nhạc vừa (8 bài, 16 câu) hai bản ngang nhau, 2,5%: bộ tiếng Việt thỉnh thoảng nhầm một dấu hay một vần gần giống (Hổ thành Hồ, trả thành chà) mà Whisper nghe đúng. Đã thử ưu tiên Whisper khi bộ kia kém chắc, và cho bỏ phiếu ba bản nghe: không hơn, hoặc làm giọng người thật sai nhiều hơn.
Đổi lại: bài 36 giây tiếng Việt mất 18 giây thay vì 14; bộ nhớ không tăng. Tiếng Việt 30 phút, nhạc to suốt, 16 kHz: 748 giây thay vì 491, bộ nhớ cao nhất 2,3 GB thay vì 3,0 GB; bản cũ nhanh hơn một phần vì bỏ sót nhiều câu (199 dòng so với 336). Lúc đo bản mới máy còn chạy bài kiểm khoảng hơn một phút. Chưa đo với nhạc có người hát, phim ảnh thật, giọng vùng miền.

### Lưu ý về giấy phép
- **Supertonic 3** cho dùng để kiếm tiền, nhưng kèm điều cấm: không giả giọng người khác khi họ chưa đồng ý, không lừa dối, và khi đăng phải nói rõ tiếng là do máy tạo. App nhắc điều này cạnh chỗ chọn giọng.
- **VietASR**: trang của tác giả (`zzasdf/viet_iter3_pseudo_label`) ghi Apache-2.0. Đừng đổi sang `sherpa-onnx-zipformer-vi-30M`: bản đó lấy từ mô hình CC BY-NC-ND, cấm kinh doanh, dù vài trang khác ghi nhầm.
- **Spleeter**: bài báo của Deezer ghi mã và mô hình đều MIT; một câu hỏi về giấy phép riêng của mô hình trên GitHub (issue 898) được bên thứ ba ghi là chưa ai trả lời.
- **UVR**: README của dự án cho ứng dụng khác dùng mã và mô hình nếu ghi công theo MIT. Bản thân tệp mô hình HQ 4 không có tờ giấy phép riêng, dữ liệu dạy nó cũng không được công bố. Đây là chỗ yếu nhất trong danh sách. Vì vậy phần này để tắt sẵn (`chon_them` trong `PHAN`): người dùng đọc một câu giải thích rồi tự bấm tải. Không có nó thì phần nghe tự lọc nhạc bằng Spleeter trong bộ nhớ, cover vẫn chạy trọn, chỉ không dùng lại được nhạc gốc.
- Giấy phép công cụ cho phép kiếm tiền từ video làm ra **không** cho quyền với nhạc, lời, hình của video mẫu.

## 2. Đã thử hoặc xem mà không chọn

| Công cụ | Vì sao không |
|---|---|
| Gói `mediapipe` | Từ 0.10.35 trở lên, mỗi lần mở mô hình là gọi mạng gửi thống kê về Google. Theo dõi bằng strace: 0.10.35 và 1.5.0 đều mở 4 kết nối, 0.10.32 không mở kết nối nào. App đã hứa không gửi gì đi, nên dùng thẳng các mô hình đó qua LiteRT; đo lại bằng strace: không mở kết nối nào |
| Spleeter để lấy nhạc dùng lại | Giọng sạch 16 tới 18 dB, UVR 22 tới 25 dB, nên chỉ dùng để nghe lời. Số 4,4 dB ghi trước đây có thể do lỗi: qua sherpa-onnx 2.0.4, 10 ms cuối khúc phun tiếng nổ to gấp nghìn lần, phải đệm hai đầu rồi cắt (`_tach_nghe`) |
| Demucs, beat_this | Cần PyTorch, thêm hàng trăm MB tới vài GB |
| madmom | Mô hình chỉ cho dùng phi thương mại (CC BY-NC-SA) |
| librosa | ISC, tốt, nhưng kéo theo numba và scikit-learn chỉ để bắt nhịp |
| faster-whisper | Chỉ tăng tốc bằng card NVIDIA |
| whisper.cpp Vulkan | MIT, chạy được cả ba loại card. Đáng làm sau nếu người dùng thấy nghe lời chậm |
| onnxruntime-directml | MIT, chạy mọi card trên Windows, nhưng Linux không có, phải nuôi hai đường chạy |
| Kokoro | Apache-2.0, hay, nhưng bản gốc không có tiếng Việt |
| Nhân bản giọng | Không làm, theo yêu cầu |
| Tách nền: BiRefNet (MIT), MediaPipe selfie (Apache-2.0, 16 MB) | Giấy phép đều được. Chưa cho vào vì phim mới dựng toàn bộ bằng 3D, không dán người của video gốc vào |
| RapidOCR | Apache-2.0, nhưng kéo theo OpenCV và nhiều gói; Claude đã đọc chữ từ ảnh |

## 3. Đường đi của một video

| Bước | Tệp làm | Ghi ra `cover/<mã>/` |
|---|---|---|
| Nạp, đổi sang mp4 24 hình mỗi giây rồi bỏ bản gốc | `app/cover.mjs` | `xem.mp4`, `tieng.wav` |
| Tách giọng, nghe lời | `app/cover_ai.py` | `giong.wav`, `nhac.wav`, `loi.json` |
| Chỗ cắt, máy quay, màu, âm lượng, nhịp | `app/cover_do.py`, rồi `nguon/cover_hinh.py` tính lại chỗ cắt và máy quay cho chắc | `so_lieu.json` |
| Ba ảnh mỗi cú, ảnh ghép cho Claude | `app/cover.mjs` | `anh/` |
| Claude xem và phân tích | `app/cover_viet.mjs` | `phan_tich.json` |
| Claude viết bản dựng, người dùng sửa | `app/cover_viet.mjs` | `ban_dung.json` |
| Làm phim | hàng đợi có sẵn, `app/viec.mjs` | `du_an/<phim>/` |
| Chấm điểm, tự sửa | `app/cover_diem.mjs` | trong `thong_tin.json` |
| Bắt chuyển động, theo `DONG_TAC.md` | `nguon/cover_dong_tac.py` | `dong_tac/1.dongtac.json` |

Trang: `app/web/js/cover.js`, `app/web/css/cover.css`; ô tải trong Cài đặt: `app/web/js/cong_cu.js`. Mọi việc nặng xếp hàng, mỗi lúc một việc (`xep` trong `app/cover.mjs`). Bộ tải: `app/cover_tai.mjs`, `app/cover_bung.py`, cất ở `.moi_truong/cover/`.
Bước nào đã có tệp thì lần Làm tiếp bỏ qua. Đổi đoạn cover thì phân tích và bản dựng cũ bị bỏ.
Công cụ đang tải dở thì bước tách tiếng, nghe lời đứng chờ. Mổ lúc chưa có công cụ thì trang có nút Nghe lại (`ngheLai`), nghe xong Claude phân tích lại từ đầu.

## 4. Quy tắc không được phá
- Tệp người dùng nạp chỉ ffmpeg được đọc, khóa ở `KHOA`: chỉ tệp trên máy, chỉ hộp đựng video. Mọi bước sau dùng `xem.mp4` do app ghi lại.
- Claude xem ảnh bằng `thamSoXemAnh`: chỉ đọc được `anh/` của đúng video đó, không ghi, không chạy lệnh. Lời và chữ trong video nằm trong thẻ `du_lieu_video`, đã gỡ dấu `<` `>`.
- Giây cắt do app giữ (`docBanDung`), Claude và người dùng không đổi được khi chọn cover cách edit hoặc kịch bản.
- Video của người khác: `chepBanDung` so tên phim, chuyện, lời từng câu, chữ trên hình với mọi lời của cả video, gồm bản máy nghe được chưa ai sửa (`loi_nghe.json`). Giống quá thì Claude viết lại, vẫn giống thì bỏ. Lúc làm phim kiểm lại lần nữa, vì người dùng có thể đổi câu trả lời video của ai. Không cho dùng tiếng gốc, nhạc gốc. So câu chỉ bắt được chép chữ, không bắt được chép ý.
- Không có đường nào nhân bản giọng. Supertonic dùng 10 giọng có sẵn.

## Sửa lời máy nghe
Bộ nghe hay sai chữ tiếng Việt, nhất là khi có nhạc nền. App xử lý ba lớp: `_gon_chu` bỏ nhãn tiếng động và vòng lặp; `BIA` nhận câu bịa quen thuộc (xin đăng ký kênh, cảm ơn đã xem), nghe lại bằng bản tiếng kia, vẫn vậy thì bỏ; rồi Claude nhìn hình đúng lúc từng câu (`ghepAnhLoi`) và sửa theo phụ đề. Câu người dùng đã sửa thì Claude không đụng. Bản nghe được và bản Claude sửa đều giữ trong `loi_nghe.json` để so chống chép.
Có mấy người nói và ai nói câu nào chỉ là đoán: trang cho đổi tên, thêm, gộp (`suaNguoi`).

## Cover cả video dài (`app/cover_dai.mjs`)
Mặc định cover cả video, người dùng thu lại một đoạn được.
1. Claude xem từng khúc tối đa 28 cú (`chiaKhuc`). Vai và nơi của khúc trước đưa sang khúc sau để giữ đúng mã. Xong khúc nào cất vào `phan_tich_do.json`.
2. Claude viết từng khúc chừng 24 giây (`khucViet`). Khúc đầu nghĩ mạch cả phim, khúc sau được đọc mạch đó và hai khúc ngay trước. Cất vào `ban_dung_do.json`.
3. Khi vẽ, `chiaChuong` chọn chỗ chia chương trong các chỗ cắt của bản dựng: tối đa 30 giây, tránh cắt giữa câu nói và chỗ hòa mờ, tối đa 3 nơi mỗi chương. Cú dài quá 28 giây thì bẻ, nên có thêm chỗ cắt mà mẫu không có. Độ dài chương lẻ khung, viết dạng `539/24`.
4. App ghi thẳng `dan_y.json` rồi giao cho `phim_dai.mjs` viết, vẽ, làm tiếp, sửa từng chương. Mỗi chương có `bang` (bảng dựng riêng) và `khoa` (dấu của bảng, lời, giọng). Vẽ bản mới thì chương trùng `khoa` lấy lại cảnh và hình cũ.
5. Ở bảng phân cảnh, chương nào lệch hẳn thì app nhờ Claude sửa riêng chương đó, mỗi chương một lần (`suaChuong`).

**Đo thật** (máy 4 nhân, không card đồ họa): video 30 phút, 1.080 cú: đổi video 3 phút, tìm chỗ cắt 2 đến 8 phút, nghe lời khoảng 15 phút; bộ nhớ cao nhất khoảng 3 GB (lúc nghe lời). Lượt này dùng Claude giả để thử luồng viết 65 phần, chưa vẽ thành phim 30 phút.

**Tiếng máy chưa đọc được** (Thái, Mã Lai, Philippines, Khmer, Lào...): vẫn nghe, chép, viết lời và in phụ đề đúng tiếng. Trang nói rõ máy chưa có giọng; video của mình thì mặc định dùng giọng gốc, video người khác thì nhân vật chỉ mấp máy miệng. Chữ lớn trên hình của các tiếng phải ghép nét thì bỏ. Bộ nghe chép tiếng Khmer, Lào, Miến còn kém, cần xem lại lời.

**Tên người trong mẫu**: Claude ghi tên riêng nghe thấy trong lời là của vai nào (`ten_goi`), app đổi thành tên nhân vật đóng vai đó. Dùng giọng gốc thì giữ nguyên cho khớp tiếng.

**Tự sửa hoạt ảnh**: phim vẽ xong mà bảng điểm thấy lỗi hoạt ảnh rõ (mức từ 0,45) thì app nhờ Claude sửa rồi vẽ lại đúng một lần, phim dài chỉ làm lại chương có lỗi, xong báo trên trang So hai phim. Sửa hỏng thì vẫn giữ bản đã vẽ.

**Lấy từ bản cũ**: `ban_cu.mjs` chép cả `cover/` (video mẫu đã mổ, kịch bản, công thức), bỏ thư mục nháp; phim phải đổi mã khi lấy về thì video mẫu trỏ theo mã mới. Bộ công cụ trong `.moi_truong/cover` không chép, tải lại.

**Chữ lớn trên hình** viết bằng tiếng của phim. Chữ Nhật, Trung, Hàn, Nga, Hy Lạp mượn phông đậm có sẵn trên máy; chữ Thái, Ả Rập, Hindi chưa vẽ được trên hình (phụ đề không dính hạn chế này).

## Diễn viên có tay chân (`app/cover_dien.mjs`)
Vai trong mẫu là người thì Claude gợi ý diễn viên có tay chân. Khi giữ cách edit, app bắt dáng người trong mẫu sau lúc viết kịch bản, đoán người nào là vai nào theo cú có mặt (`doanVai`), cắt động tác theo từng cú thành tệp `dt_*.dongtac.json` đặt cạnh `canh.py`, rồi dặn Claude gọi đúng tệp. Đoán sai thì người dùng chọn lại ở mục Động tác. Chỉ loại có hai tay hai chân mới theo được.

118 diễn viên đều gán được cho vai. 87 người có dáng người (hai tay, hai chân) thì nhận được động tác bắt từ mẫu; con bốn chân, cá, rắn, côn trùng thì Claude tự cho diễn.

**Ai là ai qua chỗ cắt.** Máy nối người giữa các cú bằng màu áo nên có thể nhầm khi hai người mặc giống nhau. Vì vậy Claude kể vai của mỗi cú từ trái sang phải, máy ghi chỗ đứng (`cu[].ngang_hinh`), app ghép từng cú riêng (`vaiTungCu`). Hai người đứng sát nhau, hay số người khác số vai, thì theo vai chung của tệp. Người dùng sửa được từng cảnh ở mục Động tác.

## Dáng nằm, tựa vào nhau (`app/cover_dang.mjs`)
- Bước Claude xem ảnh ghi cho từng cú: `dang` (dua_vai, goi_dau, gac_len, nam), `tren` (con nhỏ đang ở trên mình con lớn nào), `xuong` (máy chúc xuống mấy độ). Vai là cả nhóm giống nhau thì ghi `so_con`.
- App gộp các cú liền nhau cùng dáng thành một lần nằm rồi ghi sẵn lệnh `p.tua_nhau`, `nv.nam`, `p.di_tren` vào bảng dựng. Con đã nằm từ cú đầu thì nằm sẵn từ giây 0. Ở giữa có cú thấy nó đứng thì tính hai lần.
- Giới hạn: mỗi lần tựa tối đa 5 con, cả nhóm một kiểu dáng; xe biết nói và thú ngồi xe không nằm được. Bố cục từng con tựa vào ai do app tự xếp quanh con đầu tiên.
- Góc máy chúc dưới 45 độ giữ góc thường và cộng thêm độ cúi (`cao=`); từ 45 độ mới là "Từ trên cao".

## 5. Bảng điểm đo gì
Chấm hai lần: trên bảng phân cảnh (trước khi vẽ, lệch thì tự nhờ Claude sửa, tối đa hai lần, và chỉ khi người dùng chưa tự nhờ sửa) và trên phim đã vẽ.
Mười một mục, mục nào không đo được thì bỏ khỏi điểm và ghi rõ. Số cú; giây cắt lệch tối đa 2 khung; cỡ cảnh (đo từ hình thật của app, thước khá thô nên trung cảnh và cận cảnh không phân biệt chắc); hướng hình trôi; chữ trên hình; lời đúng câu, lệch tối đa 0,25 giây; câu nào cũng nghe được tiếng; người đang nói phải thấy mặt (bị nhân vật khác che, quay lưng hay ra ngoài hình từ ba phần mười câu trở lên là lỗi, nhà và cây che thì chưa tính). Phim đã vẽ thì thêm ba mục đo trên hình bằng `nguon/cover_cham.py`: máy quay, tông màu, lỗi hoạt ảnh. Bản dựng không có lời mà phim tự thêm câu nói thì bị trừ.
Điểm nói phim giống **bản dựng đã duyệt**. Nó không chấm phim hay hay dở, cũng không chấm độ giống về hình.

## 6. Giới hạn
- Mỗi cảnh máy dựng tối đa 30 giây, 3 nơi (mỗi nơi từ 2,5 giây), 4 nhân vật đi xe hoặc 8 diễn viên. Dài hơn thì chia chương, xem mục Cover cả video dài. Video nạp vào tối đa 3 giờ, 16 GB.
- Vai do thú trên xe hay xe biết nói đóng thì cử chỉ người được đổi sang việc tương đương; muốn giữ động tác thì chọn diễn viên có tay chân.
- Tiếng động lẫn trong phần nhạc sau khi tách, không tách riêng được.
- Bắt nhịp dùng cho nhạc có trống rõ; nhạc tự do thì báo không rõ.
- Hai người nói sát nhau được tách nhờ cao độ giọng khác hẳn và có khoảng lặng chừng 0,4 giây. Sát hơn, hoặc hai giọng cao gần bằng nhau, thì có thể dính thành một câu; người dùng sửa trên trang.
- `nguon/cover_tieng.py` là bộ mổ tiếng riêng, nhận thêm tiếng động và người nói (COVER_TIENG.md). Cover chưa gọi tới; phần nghe lời hơn rõ đã đưa sang `app/cover_ai.py`.
