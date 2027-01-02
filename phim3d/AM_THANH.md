# Bộ công cụ âm thanh: hợp đồng giữa các phần

Người dùng cần: (1) kho âm thanh trong app, bỏ tệp ngoài vào; (2) trong lời kể gọi tên âm nào thì phim dùng âm đó; (3) tả bằng lời thì app tạo ra âm mới; (4) nhân vật nói thành tiếng Việt. Mọi thứ chạy ngay trên máy, không cần mạng, không gửi tệp âm thanh đi đâu. Không bắt chước giọng người thật, không chép giai điệu có chủ.

## Âm thanh trong phim
- Mọi âm là WAV PCM 16-bit. Cuối cùng Python trộn tất cả thành MỘT tệp `tieng_phim.wav` (48 kHz, stereo, dài đúng bằng phim) cạnh canh.py và đặt `p.tieng = [(0., tệp đó)]`, nên máy vẽ nhanh và Blender ghép như cũ.
- App ghi `du_an/<phim>/am_thanh.json`: `{"giong": true, "tu_dong": true, "mon": {"am_ab12cd": {"ten":"Tiếng còi tàu","loai":"tieng_dong","dai":2.1,"tep":"am_ab12cd.wav"}}}` và chép các tệp wav đó cạnh canh.py, để phim cũ không hỏng khi kho đổi. Thiếu tệp này: coi như `giong=false, tu_dong=false`, phim chạy y như trước.

## `nguon/am_thanh.py` (numpy, scipy; không bpy)
- `tao(ct, hz=48000) -> np.ndarray (n, 2) float32`: dựng âm từ công thức; tất định theo công thức. `ghi_wav(tep, a, hz)`, `doc_wav(tep) -> (a, hz)`, `ve_chuan(a, dich_db)`.
- `CO_SAN`: tên có sẵn -> công thức (`coi_xe`, `phanh_gap`, `dong_co`, `vut_qua`, `boing`, `tieng_no`, `vo_tay`, `mua`, `rung_chim`, `pho_xa`, `nhac_vui`...).
- Dòng lệnh: `python nguon/am_thanh.py <cong_thuc.json> <ra.wav>`.
- `nguon/tuy_chon_am.json`: bảng tùy chọn cùng khuôn TU_TAO.md, loại `tieng_dong`, `moi_truong`, `nhac`; thêm loại `tu_do` cho Claude ghép lớp: `gia_tri.lop` là danh sách lớp tổng hợp (tối đa 12), mô tả đầy đủ trong trường `huong_dan` của loại đó. Công thức: `{"nhom":"am_thanh","loai":...,"ten":...,"gia_tri":{...}}`.

## `nguon/giong_noi.py`
- `noi(chu, giong='nu', toc=1., cao=0., ra=tep) -> giây`: đọc tiếng Việt bằng Piper đi kèm (`bo_chay/giong/`, hoặc biến NTV_GIONG), đổi cao độ và âm sắc theo nhân vật. `co_giong() -> bool`. `GIONG`: mỗi nhân vật có sẵn một giọng riêng; nhân vật tự tạo lấy giọng theo trường `giong` của công thức, thiếu thì suy từ mã. Cất đệm theo nội dung.

## `Phim` (cảnh do Claude viết gọi được)
- `p.am(ten, t, to=1, dai=None, toc=1, nv=None)`: một tiếng tại giây t; `nv` thì to nhỏ, trái phải theo nhân vật.
- `p.nen(ten, tu=0, den=None, to=.35)`: tiếng nền lặp mượt. `p.nhac(ten, tu=0, den=None, to=.3)`: nhạc nền, tự nhỏ lại khi có người nói.
- `p.tao_am(ten, cong_thuc)`: tạo âm mới ngay trong cảnh rồi gọi bằng tên đó.
- `ten` là tên trong CO_SAN, mã `am_...` trong am_thanh.json, hoặc tên vừa tao_am.
- `nv.noi(...)`: khi `giong` bật và có Piper thì phát ra tiếng, miệng khớp theo tiếng, trả về giây nói xong thật.
- `tu_dong` bật: tự thêm tiếng động cơ theo tốc độ, phanh, vút qua và nền hợp bối cảnh nếu cảnh chưa tự đặt.

## App
- Kho ở `kho_am/<am_xxxxxx>/{am.json,am.wav}` (NTV_KHO_AM). `app/am_thanh.mjs`: lớp KhoAm (nhập tệp ngoài mọi định dạng qua ffmpeg đi kèm, tạo từ công thức, nhờ Claude tả thành công thức, đổi tên, xóa, nghe).
- Trang "Âm thanh" và ô chọn âm, bật tắt giọng đọc, bật tắt tiếng tự động trong "Làm phim".

## Yêu cầu người dùng nói rõ thêm (bắt buộc, ưu tiên hơn chỗ nào khác ở trên)
Hai phần tách riêng, nhìn vào app là thấy hai phần:
1. **Công cụ tạo âm thanh.** Khi kể cảnh phim, người dùng viết luôn âm muốn có: "kèm tiếng ô tô chạy, tiếng bíp còi, tiếng nổ, tiếng động cơ, tiếng hành động...". Claude tự tạo và đặt đúng giây xảy ra trong hình (xe tăng tốc thì động cơ rú theo, phanh thì két, xe vụt qua thì tiếng vụt), không cần chọn gì trong kho. Trong trang "Âm thanh" có mục "Tạo âm thanh" để tạo lẻ một tiếng, nghe rồi lưu vào kho.
2. **Kho âm thanh.** Bỏ tệp ngoài vào sẵn; lời kể gọi tên tệp nào thì phim dùng đúng tệp đó.
Lời nhắc gửi Claude phải tách hai trường hợp này: có tên trong kho thì dùng mã kho, không có thì tạo. Khi soi: thử ít nhất 10 câu kể có xin âm khác nhau và xem âm có đúng loại, đúng giây.

## Gọi tên, thiếu tiếng, âm bị quên
- `amGoiTen()` trong `app/kho.mjs` dò tên âm trong lời kể: bỏ qua khác biệt có dấu hay không dấu, `_`, `-`, dấu cách. Tên một tiếng hoặc toàn số chỉ nhận khi rõ là nói về âm (sau "tiếng", "âm", "tệp"..., trong ngoặc kép, có đuôi tệp, hoặc "trong kho"). Trả về `dung`, `gan` (tên gần giống, Claude tự xét) và `thieu`. Trang Làm phim hiện kết quả ngay dưới ô kể chuyện qua `/api/am-thanh/goi-ten`.
- Trong `am_thanh.json` mỗi âm có thể kèm `chon` (tự tay chọn), `goi` (gọi đúng tên) hoặc `gan`. `p.am_kho()` cho biết âm nào thật sự có trong phim. Thiếu âm `chon`: app nhờ Claude sửa một lần; vẫn thiếu thì phim vẫn ra và báo "Chưa đưa được ... vào phim".
- `p.thieu_tieng`: máy trục trặc nên phim thiếu tiếng. Cảnh đó chỉ dùng cho lần này, lần sau dựng lại. Lỗi kỹ thuật chỉ vào nhật ký, dòng `CHI TIẾT ÂM THANH:`.
- Tệp nhập vào được cắt khoảng lặng hai đầu, để đặt ở giây nào thì vang đúng giây đó. Mọi định dạng nghĩa là: MP3, WAV, M4A/MP4, OGG, OPUS, FLAC, AAC, AIFF, WMA, AMR, WEBM, MKV.
- `tieng_no`, `va_cham`, `sam` tự to hơn 5,5 dB và làm nhạc, nền, tiếng máy lùi 6 dB trong nửa giây.

## Bộ giọng đọc và kiểm tra
- `nguon/giong_can.json`: các tệp bộ giọng bắt buộc phải có, dùng chung cho Python và app. Thiếu một tệp thì coi như chưa có giọng.
- `app/tai_giong.py`: tải và đối chiếu bộ giọng. Bản đầy đủ để ở `bo_chay/giong`; bản nhẹ tải về `.moi_truong/giong` khi bấm Cài đặt. `thuMucGiong()` trong `app/moi_truong.mjs` chọn chỗ và báo cho Python qua NTV_GIONG.
- Phim nói tiếng Anh: `am_thanh.json` có thêm `"ngon_ngu": "en"` (tiếng Việt thì không ghi). Giọng gốc `en_US-ljspeech-medium` của Piper, phạm vi công cộng, đổi cao độ và âm sắc y như giọng Việt. Bản đầy đủ để chung `bo_chay/giong`; bản nhẹ bấm nút ở trang Làm phim thì tải về `.moi_truong/giong_anh` (`POST /api/cai-dat` với `phan: 'giong_anh'`, `python tai_giong.py anh ...`), báo cho Python qua NTV_GIONG_ANH. Câu người dùng gõ bằng tiếng Việt vẫn đọc giọng Việt. `p.hat(bai=...)` hát tiếng Anh: `hat.am_anh` tách từ thành âm tiết, mỗi âm tiết một nốt; lời có dấu tiếng Việt thì vẫn hát giọng Việt.
- `node app/test/ci/thu_may.mjs am_thanh`: tạo âm, nhập mp3, đọc tiếng Việt, làm phim 4 giây bằng cả hai cách vẽ rồi đo lại tiếng trong phim. Chạy trên cả Windows và Linux ở GitHub.

## Nghe giọng trong bài hát người dùng đưa vào (`nguon/hat.py`, `app/tach_giong.mjs`)

- Bộ mặc định là Spleeter. Không nằm trong gói và không nằm trong "Cài phần còn thiếu": chỉ khi người dùng thêm một bài vào ngăn Nhạc của Kho, app mới hỏi, và chỉ tải khi họ bấm đồng ý. Không tải thì `hat.nhep()` đoán chỗ có người hát theo cách cũ.
- UVR chỉ được dùng khi người dùng đã tự tải nó trong phần Cover. Có cả hai thì dùng UVR.
- Tiếng đã tách chỉ để biết lúc nào mở miệng. Phim vẫn dùng bài gốc.
- API: `GET /api/tach-giong`, `POST /api/tach-giong/tai`, `POST /api/tach-giong/dung`. Thư mục chung với Cover nên hai bên không tải cùng lúc.

| Thành phần | Giấy phép | Chỗ còn chưa chắc |
| --- | --- | --- |
| Spleeter, mã nguồn và mô hình 2 phần (Deezer) | MIT | Học từ kho nhạc riêng của Deezer, không có danh sách bài. Giấy phép MIT không nói gì về các bài đó. |
| Bản ONNX của Spleeter (dự án sherpa-onnx chuyển đổi) | Theo bản gốc, MIT | Gói tải về không kèm tờ giấy phép riêng cho mô hình. |
| UVR-MDX-NET Inst HQ 4 | Trang của Ultimate Vocal Remover ghi MIT, yêu cầu ghi công | Không có tờ giấy phép riêng cho tệp mô hình, không rõ học từ nhạc nào. Vì vậy app không tự tải, người dùng chọn trong Cover. |
| sherpa-onnx | Apache-2.0 | |
| ONNX Runtime | MIT | |

Tách giọng không cho thêm quyền gì với bài hát. Spleeter cũng nhắc: dùng với nhạc có bản quyền thì phải được chủ bài hát cho phép. Đây là điều đọc được trên trang của các dự án, chưa có luật sư xem.

## Nhạc phim thiếu nhi (`nguon/nhac_phim.py`)

- Một chủ đề nguyên bản 8 ô nhịp (`CAU_A`), một câu đáp (`CAU_B`) và các kiểu chặng nối được với nhau: `mo_man`, `chu_de`, `duoi`, `ron_ren`, `buon`, `mung`, kết bằng `ket` hoặc `ket_em`. Giọng chỉ hát "na na".
- `phim([{'kieu': 'mo_man', 'den': 21.4}, {'kieu': 'duoi', 'den': 58, 'nhan': [43.2], 'nghi': [[50, 52]]}, ...])` cho ra bản nhạc -16 LUFS, mỗi chặng kết đúng giây đã hẹn. `nhan`: cú nhấn trùng hình. `nghi`: im hẳn.
- Trong kho nhạc của app là sáu lựa chọn `nhi_*` của trường Không khí (`nhac_nhi_mung`...), dùng được mọi lựa chọn khác như các bản cũ.
- Nhạc cụ là mẫu thu thật của bộ Fluid (R3) GM, tác giả Frank Wen, giấy phép MIT: được đóng gói, sửa và dùng kiếm tiền, phải kèm `nguon/mau_nhac_giay_phep.txt`. `nguon/mau_nhac.bin` nặng 3,8 MB, đã cắt ngắn và nén. Huýt sáo, đệm điện tử và một phần trầm, trống tổng hợp bằng toán. Bản riêng cho một phim: xem `nhac_mau/dom_dom.py`.

## Nhân vật hát trong phim (`nguon/hat_phim.py`, `nguon/hat.py`)

- `xong = p.hat(nv hoặc [a, b, c], t, bai='câu một / câu hai', den=None, kieu=None)`: app soạn giai điệu theo dấu thanh của lời, hát bằng giọng của từng người (Piper đọc rồi uốn lên nốt), nhạc đệm bằng nhạc cụ của `nhac_phim.py`, miệng khớp từng chữ, lời lên phụ đề. Người, thú, xe đều hát được. `xong.cau`, `xong.nhip` để cắt cú và nhảy theo.
- Bài tự co cho vừa thời gian: bớt dạo đầu, nhanh hơn trong mức của từng kiểu, rồi mới bỏ câu cuối và báo. `kieu`: `vui`, `em`, `ru`, `soi_dong`.
- Đang hát thì `p.nhac` im, tiếng nền và tiếng động lùi (`HAT_LUI` trong `phim.py`). Chưa có bộ giọng thì nhạc đệm vẫn chạy, mộc cầm đánh thay giai điệu.
- Lời kể có "hát" (`coHat` trong `app/kho.mjs`) thì lời nhắc gửi Claude có mục HÁT; cảnh viết xong mà không có `p.hat` thì app nhờ Claude đổi đúng một lần.
- Đo độ rõ lời: `app/test/cham_loi_hat.py`.
