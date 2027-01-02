# Tiến độ NTV Render Video Game

Cập nhật: 02/01/2027. Repo `ninhduyen`, hai nhánh:
- **`claude/ntv-ghep`**: bản để đóng gói. Lấy về: `git fetch origin claude/ntv-ghep && git checkout -B claude/ntv-ghep FETCH_HEAD`.
- **`claude/cool-cori-5mibqt`**: việc nâng hình 3D đang làm (= ntv-ghep + phần 3D). Làm tiếp phần 3D ở đây, xong nhóm nào đạt kiểm thì gộp vào `claude/ntv-ghep`.

## Dự án là gì
App Windows làm phim hoạt hình 3D từ lời kể: Claude viết cảnh, app dựng hình, tiếng, ghép phim. Mã ở `phim3d/` (`app/` giao diện và hàng đợi, `nguon/` nhân vật, xe, tiếng, `app/web3d/ve.js` máy vẽ).
Máy người dùng: Windows, Ryzen 7 H 255, Radeon 780M, 31 GB RAM.

## Đã xong
- Gói mới nhất người dùng có: **6571866** (lượt 53309741290 đạt hết): vá chữ trắng nền trắng màn Đang vẽ. Trước đó 78cfa48: thêm tạo nhân vật từ lời tả, ảnh, PDF, tệp 3D; kho Nhân vật chia thư mục phong cách. Trước đó 0bef911, a75adca.

## Đang chờ
- Bản nặng gửi người dùng thì chia 10 phần. Gói sau sẽ có việc 2 bên dưới. Khi tạo, người dùng sẽ nêu rõ phong cách 3D và chất lượng trong lời: phải làm đúng theo lời.

## Đang làm, theo thứ tự (kiểm kê 02/01, 11:17)
1. Đã giao gói vá 6571866.
1b. Kho chia thư mục theo ý người dùng 02/01: màn đầu là các thư mục phong cách, bấm vào mới ra nhân vật, bối cảnh, đồ vật... của phong cách đó; mọi tài nguyên có sẵn gộp MỘT thư mục. Đang làm giao diện mẫu ở nhánh viec-3d-anh, người dùng ĐÃ DUYỆT, đã làm thật: màn đầu dạng thẻ, trong thư mục sáu mục dạng hàng, rồi tới món; mọi loại món xếp, chuyển được thư mục (`tu_tao/xep_thu_muc.json`). Chờ lượt Windows rồi giao. Tông 'buon' từng làm xám phim: nay không đổi màu, buồn kể bằng nét mặt, nước mắt (`nuoc_mat` tự hiện), nhạc, máy quay. Còn nhỏ: cú máy mặc định theo xe Bác Đỏ đứng quá gần, chỉ thấy bánh.
2. Tạo nhân vật theo lời tả và ảnh mẫu (`nguon/nan_mau.py`, `app/nan_mau.mjs`, `tu_tao.mjs theoAnh`, `web/js/nan.js`). Chỉ con vật, quái vật, thú xe; KHÔNG làm người. Luật: không chọn thư mục thì chỉ theo lời và ảnh, không theo phong cách nào của app; chọn thư mục thì theo phong cách thư mục đó.
   XONG cả ba: hai chân, bốn chân (`gia_tri.dang`), thú xe (`nguon/xe_nan.py`, `nan_xe`). Thử Claude thật 6 con, 2 tới 4 phút mỗi con; cáo, sói đi trong phim tốt. Bài kiểm: nan_mau, nan_mau_dung. Chưa thử: người cưỡi xe nặn, card thật.
   Thêm 02/01: tải ảnh (8), PDF, tệp 3D (`nguon/nv_tep.py`, `tep` trong công thức; lưới cất ở `tu_tao/_luoi/`). Tệp 3D mặc định dùng đúng hình trong tệp, Claude chỉ đặt khớp trên ảnh soi kẻ ô. Xe trong tệp 3D chưa tách được bánh.
3. Đóng gói có việc 2: XONG.

## Việc nâng hình 3D (nhánh claude/cool-cori-5mibqt)
| Nhóm | Tình trạng |
|---|---|
| 0. Bộ quy tắc `phim3d/CHUAN_DEP.md` | Xong 02/01: nét ở 1080p, quái vật mặc định to gấp 2 đến 3 lần, 13 phong cách, hiền và quái. Học từ 4 xe người dùng làm ở nhánh `claude/wizardly-bohr-ei6mqf` (`xe_quai_thu_3d/`) |
| 1. Ánh sáng, độ nét (`ve.js`, `hieu_ung.js`) | Xong, bài kiểm đạt |
| 2. Người (`nguoi.py`) | XONG, đã kiểm đủ (dáng 10/10, váy đạt). Người dùng bảo không làm thêm |
| 3. Xe biết nói, thú cưỡi xe | Xong cả nhóm |
| 4. Xe quái thú | Xong: Quái Lửa, 4 mẫu, và quai_buyt, quai_ham_doc, quai_cop, quai_bac_do; luật cỡ 2 đến 3 lần (`co=` để thu nhỏ) |
| 5. Quái vật không phải xe (`may_moc.py`) | Xong 4 con: qv_nui_gam, qv_rong_lua, qv_vuc_sau, qv_tuyet_ru. Chưa kiểm trong phim chuyển động |
| 6. Con vật, robot · 7. Đồ vật · 8. Phố, rừng · ảnh trong app | Xong |
| 9. Hiệu ứng, chữ | Đã đạt sẵn, không sửa |
- Bài kiểm đạt: giao_dien, app, mau_xe, kiem_xe_moi, kiem_mi_mat. Còn phải chạy: khong_dung, kho_tinh, len_xe, ve_nhanh, tu_tao, dong_goi, rồi trọn bộ trước khi gộp.
- Hình mẫu phải vẽ với `NTV_VE_THEM="nhe=0"`: máy này không có card nên mặc định vẽ chế độ nhẹ, hình răng cưa, thiếu phản chiếu, KHÔNG phải chất lượng máy người dùng.
- Ảnh giới thiệu xe: `NTV_VE_THEM=nhe=0 node app/test/anh_xe.mjs <thư mục tạm> <mã>`. Thêm mẫu .glb tách mảnh: `python nguon/nap_xe_mau.py xe.glb nguon/xe_quai.npz`.
- Còn nợ người dùng: phim đua xe quái thú 8 giây có tiếng.

## Bước tiếp theo
1. Chờ người dùng thử gói a75adca trên máy thật. 2. Việc nhỏ để dành, khi được bảo mới làm: lông Hổ, Sói cận mặt giống vảy; khe hàm Bé Ga; kẽ nứt Núi Gầm; gỉ, vân lốp xe quái thú; dựng xe lần đầu 5 tới 7 giây; lốp Bồng Bềnh, Lướt Sóng như bị mặt đường cắt.
4. Nhờ người dùng thử trên máy thật: màn hình tự tắt lúc làm phim, Cover video 10 đến 15 giây, phim tiếng Anh có hát, gõ mô tả tạo xe quái thú.

## Quyết định đã chốt
- Người dùng cho tự sắp xếp việc song song khi không đè tệp, tối đa 2 agent.
- Phim làm cho người xem nhiều nước: chữ hiệu ứng trên hình theo kiểu quốc tế (BOOM!, SCREECH!), không Việt hóa. Mã tự đổi ở `tieng_quoc_te` trong `nguon/hieu_ung.py`. Chỉ ghi chữ Việt khi lời kể yêu cầu. Biển hiệu, mặt đường, tên xe, nhãn đồ vật, cổng chào cũng viết tiếng Anh; thêm món mới có chữ thì viết tiếng Anh. Giao diện app và tên nhân vật vẫn tiếng Việt.
- Sửa `nguon/do_san.py` thì phải dựng lại `do_san/` (`python do_san.py dung`, `chup`).
- Phim dài viết cùng lúc: mặc định 3 chương, chọn 1 tới 5, ít RAM tự giảm, hết lượt Claude thì giữ chương đã xong.
- PHONG CÁCH TOÀN APP (chốt 02/01/2027): **Stylized 3D Cartoon, chất liệu bóng như đồ chơi**. Áp dụng mọi thứ thấy trong phim. Không buộc giữ nét hiền; nhân vật đa dạng, tạo tự do theo mô tả. Bề mặt mịn, không vỡ nét, màu sạch. Chuẩn chi tiết: `phim3d/CHUAN_DEP.md` (nhánh 3D). Xe quái thú bánh lớn CHỈ là một mẫu thử chất lượng, không phải kiểu dáng chung: nhân vật, xe, đồ vật đủ mọi dáng, mọi tính cách; cái chung là chất lượng 3D và vật liệu.
- Mỗi nhóm nhân vật làm MỘT mẫu gửi người dùng duyệt rồi mới làm cả nhóm. Giữ nguyên mã và tên nhân vật.
- KHÔNG thêm quần dài dưới váy.

## Chưa kiểm được
- Claude thật: Cover từ đầu tới cuối, phim tiếng Anh, tạo xe quái thú bằng mô tả. Giọng mới đo bằng máy, chưa nghe bằng tai.
- Máy ngủ thật trên Windows (mới thử đóng băng tiến trình). Thời gian vẽ hình 3D mới trên card thật.
- Nằm, đá chân cao, ngã, leo trèo: còn thấy quần trong ngắn dưới váy (không lộ da). Thú mặc váy chưa có kiểu rủ mới.

## Lỗi nhỏ gác lại
- Con vật tự tạo mà tên không nhắc loài ("Miu") thì giọng chọn theo cỡ người; chọn giọng trong xưởng là được.
- Một trình duyệt vẽ sập đúng lúc hết khung thì lùi về vẽ một trình duyệt, phim đúng nhưng chậm.
- Viết 3 chương có thể mở tới 6 trình duyệt ngắn hạn: để ý máy 14 đến 16 GB.
- Chưa gộp: cầm, tung, trao đồ (`ntv-con-vat`),  `ntv-cam-xuc`, 12 chuyện thử (`ntv-thu-24`).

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
