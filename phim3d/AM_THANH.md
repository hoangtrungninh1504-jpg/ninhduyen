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
