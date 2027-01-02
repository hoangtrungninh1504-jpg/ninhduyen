# Diễn viên có tay chân: người, con vật, robot, đồ vật sống

Dùng khi câu chuyện cần **đi, chạy, nhảy múa, ôm, bắt tay, cầm đồ, ngồi, hát**. Xe và thú trên xe (`p.them`) vẫn dùng như cũ, hai loại chung một cảnh được.
Tên lệnh, tên mẫu, tên động tác chỉ lấy trong tệp này. Tên gõ có dấu hay không dấu đều được.

## 1. Đặt nhân vật
```python
na = p.dien_vien('be_na', s=200, ngang=.8)              # quay=180: quay mặt lại phía đầu đường
meo = p.dien_vien('Mèo Vàng', s=203, ngang=-.6, quay=180)
```
`s` mét dọc đường, `ngang` lệch tim đường (dương là bên trái chiều đường, đi quá 5,5 là lên vỉa hè hoặc bãi cỏ), `quay` độ: 0 nhìn theo chiều đường, 90 quay trái, 180 quay lại. Người cao 1,1 đến 1,8 m, nhỏ hơn xe nhiều: hai người nói chuyện đứng cách 1,2 đến 2 m, đứng hàng cách nhau 1,3 m.

**Người**: `be_bong` em bé 1 tuổi · `cu_ti` bé trai 5 tuổi · `be_na` bé gái 6 tuổi buộc hai chùm, váy liền · `ban_bin` nam sinh 9 tuổi · `ban_mai` nữ sinh 11 tuổi tóc hai bím · `co_lan` cô giáo áo dài · `anh_tuan` `chi_linh` `bac_si_minh` `dau_bep_tam` `ca_si_vy` `nhac_cong_duy` `cong_nhan_hung` `cau_thu_long` `sieu_nhan_lua` `chu_nam_nong_dan` `ba_ngoai` `ong_noi` `giam_doc_khoa` `cong_chua_sen` `chi_hoa_the_thao` `anh_kiet_da_mau` `chu_bo_doi_thang` `chi_canh_sat_ha` `co_thom_ve_sinh` công nhân vệ sinh `di_bay_hang_rong` gánh hàng rong `co_dau_ngoc` `chu_re_phong` `be_mit_tap_bo` em bé tập bò
**Thú đứng hai chân**: Hổ Lửa, Sói Khói, Tê Đá, Sấu Đầm Lầy, Gấu Nâu Bự, Thỏ Bông, Mèo Mướp, Cún Đốm, Heo Hồng, Sư Tử Con, Gấu Trúc Non, Cáo Lém, Khỉ Leo Trèo, Bò Sữa Tươi, Voi Con, Ếch Thể Thao, Rồng Nhí, Kỳ Lân Mơ, Chuột Nhắt Anh Hùng, Dê Núi, Hươu Cao Ráo, Khủng Long Bạo Chúa Nhí, Chuột Túi Mẹ Bế Con, Sóc Nâu Đuôi Xù
**Thú bốn chân**: Chó Đốm, Mèo Vàng, Ngựa Nâu, Bò Sữa Đồng Cỏ, Hươu Sao, Voi Xám, Sói Rừng, Hổ Rừng, Trâu Đồng Làng, Hươu Cao Cổ Ngó Mây, Ngựa Vằn Sọc Sọc, Lạc Đà Hai Bướu, Cừu Bông Mây, Lợn Ủn Ỉn, Sư Tử Đồng Cỏ, Thỏ Ngọc, Chuột Nhí Gặm Phô Mai, Dê Râu Trắng, Gấu Rừng Mê Mật, Hà Mã Bụng Bự, Cáo Đuôi Bông, Nhím Gai Mềm, Rùa Đủng Đỉnh, Tắc Kè Hoa, Cá Sấu Sông, Khủng Long Ba Sừng, Khủng Long Cổ Dài, Ếch Cốm, Cóc Tía
**Chim**: Gà Trống Gáy, Vịt Vàng, Chim Cánh Cụt, Vẹt Xanh, Cú Đêm, Gà Mái Ấp Trứng, Gà Con Chiếp Chiếp, Chim Sẻ Nâu, Bồ Câu Đưa Thư, Đại Bàng Đầu Trắng, Công Xoè Đuôi, Cò Trắng Lặn Lội, Thiên Nga Hồ Gương, Đà Điểu Chạy Nhanh, Ngỗng Quàng Quạc, Dơi Đêm Tinh Nghịch · **Cá**: Cá Cảnh Sọc Vàng, Cá Heo Xanh, Cá Mập Răng Khểnh, Cá Voi Bự · **Khác**: Bạch Tuộc Tím, Rắn Lục, Hổ Mang Con, Sâu Non Tròn, Ong Mật, Bướm Xuân, Kiến Thợ, Bọ Rùa Đỏ, Nhện Tơ Tím, Nhện Nâu Bụng Tim, Ốc Sên Chậm Rãi, Chuồn Chuồn Ớt, Châu Chấu Xanh, Dế Mèn Gáy Đêm, Bọ Cánh Cứng Biếc · **Biển**: Cua Càng Đỏ, Còng Gió Xanh, Ốc Mượn Hồn, Rùa Biển Xanh, Hải Cẩu Tròn, Sao Biển Cam, Tôm Búng, Mực Ống Phun Mực, Sứa Mộng Mơ, Cá Ngựa Vàng
**Robot, quái vật, người ngoài hành tinh**: `rb_ti_tach` `rb_tho_han` `rb_tivi` `rb_lan_banh` `rb_mot_mat` `rb_dua_hau` `qv_bong_xu` `qv_mot_mat` `qv_bon_tay` `qv_sung_bo` `qv_khung_long` `qv_tho_ma` `nh_sao_xanh` `nh_ba_mat` `nh_phi_hanh` · **Quái vật khổng lồ** (cao 4 đến 5 m, người chỉ cao tới gối, bụng): `qv_nui_gam` Núi Gầm (đá nứt kẽ lửa) `qv_rong_lua` Rồng Vai Đỏ `qv_vuc_sau` Vực Sâu (quái biển) `qv_tuyet_ru` Tuyết Rú (lông tuyết). Lời kể nói quái vật mà không nói cỡ thì luôn to gấp 2 đến 3 lần nhân vật thường: dùng bốn con này, hoặc đặt `co=2.6` cho `qv_` khác; chỉ để nhỏ khi lời kể nói quái vật con, tí hon, bạn nhỏ dễ thương. Máy quay đặt thấp, ngước lên, cho người hay xe thường đứng cạnh để thấy cỡ.
**Đồ vật biết đi**: `dv_tra_sua` `dv_ca_phe` `dv_nuoc` `dv_lon` `dv_sua` `dv_dien_thoai` `dv_sach` `dv_qua` `dv_mi` `dv_pho` `dv_cam` `dv_tao` `dv_dau` `dv_dua_hau` `dv_thanh_long` `dv_dua` `dv_chuoi` `dv_banh_mi` `dv_banh_kem` `dv_banh_quy` `dv_banh_chung` `dv_kem` `dv_sao` `dv_tim` `dv_but` `dv_tui` `dv_den` `dv_ca_rot` `dv_ot` `dv_ngo` `dv_ca_chua` `dv_bi_ngo` `dv_nam` `dv_trung` `dv_cay` `dv_may` `dv_mat_troi` `dv_mat_trang` `dv_dong_ho` `dv_bong` `dv_bong_bay` `dv_am_tra` `dv_den_long` `dv_ban_chai` `dv_ba_lo` `dv_nha` `dv_o` `dv_nguoi_tuyet` `td_noi_com` `td_ong_vang`

**Người dùng tự tạo**: mã `nv_` kèm 6 ký tự ghi trong lời nhắc, gọi y như mẫu: `p.dien_vien('nv_a1b2c3', s=60)`.
**Không có con cần tìm**: đọc lại các dòng trên trước, tên có thể khác. Vẫn không có thì chọn con cùng dáng, cùng cỡ, đổi màu cho gần, trong phim đừng gọi tên con không giống. Câu trả lời phải nói rõ: app chưa có con gì, đã dùng con gì thay.
**Đồ vật thường**: mọi mẫu `dv_` ở dòng **Đồ vật biết đi** đều **có mắt, tay, chân**: chỉ dùng khi lời kể cho món đồ ấy nói, đi hoặc có cảm xúc. Còn lại là đồ bình thường: món đứng yên thì đặt bằng `p.do_vat` từ danh sách ĐỒ VẬT CÓ SẴN trong lời nhắc; món phải di chuyển mà nhân vật cầm, đánh rơi, đuổi theo (quả bóng bay của bé, cái diều) thì dựng mẫu `tu_do` không mặt, không tay chân rồi cho nó đi bằng `di`, `lam`. Bóng bay buộc dây, chép được ngay: `bong = p.dien_vien({'loai': 'tu_do', 'ma': 'bong_do', 'ten': 'Quả bóng đỏ', 'gia_tri': {'tay_chan': False, 'co_mat': False, 'cao': 1.0, 'mau_chinh': '#e8202c'}, 'khoi': [{'hinh': 'cau', 'co': [.48, .48, .56], 'khop': 'hong', 'vi_tri': [0, 0, 1.19], 'mau': '#e8202c', 'nham': .15}, {'hinh': 'non', 'co': [.07, .07, .07], 'khop': 'hong', 'vi_tri': [0, 0, .9], 'mau': '#b3121e'}, {'hinh': 'tru', 'co': [.014, .014, .52], 'khop': 'hong', 'vi_tri': [0, 0, .63], 'mau': '#ffffff'}]}, s=200, ngang=.9)`

**Tả một người riêng**: `p.dien_vien({'mau': 'ban_bin', 'ten': 'Bạn Tí', 'tuoi': 8, 'mau_ao': '#3fa7ff'}, s=60)`: lấy một mẫu rồi đổi vài trường. Trường: `gioi` `'nu'` hoặc `'nam'` (luôn ghi: quyết định dáng người và giọng nói, giọng hát), `tuoi` 1 đến 80, `beo` -1 đến 1, `mau_da` `mau_toc` `mau_ao` `mau_ao2` `mau_quan` `mau_giay` là mã màu; `toc` (`hai_bim` `hai_chum` `duoi_ngua` `bob` `dai_thang` `ngan_re_ngoi` `troc`), `ao` (`ao_thun` `so_mi` `len` `vay_lien` `yem` `ao_dai` `ba_ba` `vest`). Thú đứng hai chân thì đổi trong `gia_tri`: `p.dien_vien({'mau': 'Thỏ Bông', 'gia_tri': {'trang_phuc': 'yem', 'mau_quan': '#3f7fd6', 'mau_phu_kien': '#ffffff'}}, s=60)`, `trang_phuc`: `khong ao_thun ao_quan yem ba_ba khoac vay`, màu ở `mau_ao` `mau_quan`; áo trong của yếm là `mau_phu_kien`. Váy là `mau_quan`, áo là `mau_ao`: kể "váy hồng" thì đặt cả hai màu hồng; con không mặc được món đã chọn thì app in CẢNH BÁO nêu tên con, hãy báo lại người dùng. Người dùng tả áo, tóc thế nào thì đổi đúng thế. Không dựng người có thật hay nhân vật có chủ.

## 2. Đi lại
- `xong = nv.di(t, s=206, ngang=1, kieu='di')`: từ giây `t` đi tới chỗ đó, trả về giây tới nơi. Thêm `den=` để tới đúng giây, `toc=` mét mỗi giây. Chân tự bước khớp quãng đường.
- `kieu`: `di` `chay` `ron_ren` `nhun_nhay` `hung_dung` `met`; hoặc `'đi vui'` `'đi buồn'` `'đi già'` `'đi giận'` `'đi đều bước'` `'đi tập tễnh'` `'chạy trốn'` `'nhảy chân sáo'`. Bốn chân: `'4 đi'` `'4 nước kiệu'` `'4 phi'` `'4 rình'`. Bướm, ong: `'côn trùng bay'`. Chim: `'chim vỗ cánh'` `'chim đi'`. Cá: `'cá bơi'`.
- Cua, còng, ốc mượn hồn gọi `di` là tự bò ngang, mặt giữ gần hướng đang nhìn; hai càng nhận mọi động tác tay (vẫy, reo mừng...) và tự ngậm lại khi nắm tay. Rùa biển, hải cẩu gọi `di` là trườn bằng vây trên cát; ở dưới nước thì `n.di(t, s=..., kieu='boi_cheo')` để bơi lơ lửng. Tôm, mực, sứa, cá ngựa bơi như cá.
- Đi bộ chừng 1 đến 1,5 m/giây, chạy 3 đến 4. Đừng bắt người đi 20 mét trong 3 giây.
- `nv.quay(t, goc=90)` hoặc `nv.quay(t, nhin=ban)`. Đang đi thì mặt tự hướng theo đường đi.

## 3. Động tác
- `nv.lam(t, 'vẫy', den=3)`. Bỏ `den` thì làm một lượt. Trả về giây xong.
- Có sẵn: đứng thở, nhảy lên, nhảy xa, ngồi, đứng dậy, cúi, nhặt, ném, bắt, đẩy, kéo, leo, ngã, lăn, nhào lộn, lộn trên không, đánh võ vui, đá bóng, vẫy, chỉ, vỗ tay, gật, lắc, khoanh tay, nấu ăn, nếm thử, gõ máy, uống nước, bơi, bò, reo mừng, nhún vai, suy nghĩ, chào khán giả. Bốn chân: `4 ngồi` `4 nằm` `4 vẫy đuôi` `4 thu mình` `4 lắc mình` `4 vồ`. Chim: `chim đậu` `chim lượn`.
- `4 thu mình`: sợ thì hạ sát đất, cúi đầu, cúi sâu hay ít tùy con; chưa con nào cuộn tròn thành quả bóng được.
- Lộn nhào, nhảy xa hay vồ xong thì nhân vật đứng lại ở chỗ vừa tới (xa chừng hai lần chiều dài chân), lệnh sau tính từ chỗ đó.
- **Việc đời thường, đồ đi kèm tự hiện rồi tự cất** (đừng thêm đồ): `vẽ` (giá tranh, tranh hiện dần) `viết` (bàn, vở) `câu cá` (cần, phao, cuối cú giật được cá) `chụp ảnh` `đạp xe tại chỗ` `chèo thuyền` (ngồi trong thuyền, đứng một chỗ) `quét nhà` `rửa bát` (bồn, đĩa) `ăn` (ghế, bát cơm, đũa) `ngủ` (nệm, gối, chăn) `đọc sách` `chơi đàn` (ghi ta) `thả diều`. Gọi `na.lam(2, 'vẽ', den=6)`, từ 3 giây trở lên cho kịp thấy, người có hai tay hai chân; chừa quanh người 1,5 m trống. Không kèm tiếng, tự thêm `p.am`, `p.nen`.
  Máy: đặt phía trước bên trái người, `lech=(1.8, -3, 1.1)`; `câu cá` lấy ngang hông `lech=(3.4, -2.4, 1.1), nhin=(0, -.8, .8)`; `ngủ` nhìn từ trên xuống `lech=(2, -.4, 1.8), nhin=(0, .3, .2)`; `thả diều` lùi xa, diều bay cao phía trước bên trái `lech=(2.8, -4.8, .9), nhin=(.6, 0, 1.8), tieu_cu=24`.
  Thú bốn chân: `giơ chân trước` `cọ đầu` `dụi`, và `ngủ` `ăn` theo kiểu của nó. Muốn cọ vào ai thì cho con thú đứng sát người đó, quay mặt tới.
- **Cử chỉ bàn tay**: `ok` `ngón cái lên` `ngón cái xuống` `chữ V` `trái tim hai tay` `tim ngón tay` `chỉ trỏ` `đếm 1` ... `đếm 5` `đếm 1 tới 5` `nắm đấm` `vẫy ngón` `suỵt` `gọi điện` `chắp tay` `khoanh tay`. Ví dụ `na.lam(2, 'ok', den=5)`; mặc định tay phải, thêm `guong=True` là tay trái. Muốn khán giả thấy rõ thì cho máy quay gần, từ ngực lên.
  Thú, robot, đồ vật bốn ngón làm được hết (đếm 5 dùng hai tay). Chim không có ngón cái: không làm được ok, ngón cái, tim, gọi điện. Con bốn chân, cá, rắn không làm được. Gọi nhầm thì app báo rõ.
- **Động tác bất kỳ**: viết dáng ở từng nhịp, app tự nối êm, tự giữ chân:
```python
na.lam(2, [(0, dict(tay_P='giơ cao', hong=(.1, 0, 0))), (1, dict(tay_P='hông', tay_T='giơ cao', hong=(-.1, 0, 0))), (2, dict(tay='trước thấp'))], bpm=110, den=5)
```
  Từ dùng cho tay: `buông` `giơ cao` `dang ngang` `ra trước` `trước thấp` `trước cao` `thu` `hông` `gối` `miệng` `má` `đầu`, thêm `nắm` `xoè` `chỉ` `cầm` `ok` `ngón cái` `chữ v` `tim ngón tay` `một ngón` `ba ngón` `bốn ngón` `năm ngón` `gọi điện`; giơ cạnh mặt là `khoe`; bàn tay hướng đâu: `lòng trước`, `ngón tay lên`. Ví dụ `tay_P='khoe, lên 0.15, chữ v'`. Danh sách nhịp có `den` thì lặp lại tới giây đó. `than='cúi 15'`, `dau='nghiêng trái 10'`, `dang='ngồi xổm'`, `chan_P='co gối'`.

## 4. Mặt, lời, cảm xúc
- `nv.cam_xuc(t, tên)`: `thuong vui cuoi cuoi_tit nham_hiem tu_tin gian buon khoc ngac_nhien so ngu met nghi_ngo suy_nghi ghet ngai yeu treu phung_phiu quyet_tam`. Trộn được: `nv.cam_xuc(2, {'vui': .6, 'ngac_nhien': .5})`.
- `nv.dien(t, tên, den=5, muc=.8)`: đứng tại chỗ diễn cả mặt, tay, thân: `hao_hung cuoi_lan hanh_phuc xuc_dong nguong tu_hao thanh_than to_mo nghi_ngo ghen_ti chan met buon that_vong khoc gian tuc_dien so lo_lang hoang ngac_nhien ghe dau say buon_ngu boi_roi`. Đang đi thì dùng `cam_xuc`.
- `nv.noi(t, 'Lời')`, `nv.chop(t)`, `nv.dat(t, nhin_x=.6)`, `nv.bieu_tuong(t, 'tim')` như nhân vật xe.

## 5. Nhảy, hát, làm chung
```python
nhom = p.doi_hinh(['co_lan', 'be_na', 'rb_ti_tach'], s=228, kieu='chu_v', cach=1.4)      # hang_ngang hai_hang chu_v vong_tron so_le
p.nhac('nhac_vui', to=.6)
p.nhay('hip_hop', nhom, t=1, den=9, nhac='nhac_vui')      # đúng nhịp bài nhạc; lech=.5: người sau trễ nửa nhịp
xong = p.hat(co_lan, 1, bai='Trăng lên cao soi sáng / Đường em về vui ghê')      # app soạn giai điệu, nhạc đệm, tự hát bằng giọng của người đó, miệng khớp; trả về giây xong
xong = p.hat([co_lan, be_na, bo], 0, bai='...', den=14, kieu='soi_dong')      # cả nhóm cùng hát; kieu: vui em ru soi_dong; xe và thú (p.them) cũng hát được
p.nhay('nhay_vui', [co_lan, be_na], t=0, den=xong, nhac=xong.nhip)      # vừa hát vừa nhảy, t giống lúc hát; xong.cau = [(từ, tới, câu)] để cắt cú đúng câu
p.hat(co_lan, 1, tep='am_...')                            # hát nhép theo bài trong Kho âm thanh hoặc tệp cạnh canh.py; nhảy theo thì nhac='am_...'
p.tuong_tac('om', 4, bo, be)                               # người đầu đứng tại chỗ, người sau tự đi tới; trả về giây xong
```
- Hát thì dùng `p.hat`, không dùng `nv.noi` (chỉ là giọng nói, không có giai điệu). Mỗi câu 5 đến 7 chữ, khoảng 4 giây một câu (`em`, `ru` khoảng 5 giây), thêm 3 giây dạo đầu và kết; thừa câu thì app bỏ câu cuối và báo. Lời mới viết, không chép bài có thật. Đang hát thì `p.nhac` tự im. Giọng tự theo tuổi, giới, loài của người hát; muốn khác mới thêm `giong='nu'` (`nam be ong ba ti_hon khong_lo`). Giờ từng câu hát xem ở dòng GIỜ THẬT: cú cận mặt đặt lúc có giọng, lúc dạo nhạc thì quay toàn cảnh.
- Người cầm micro (`ca_si_vy`, hoặc mẫu riêng có `cam_phai`/`cam_trai` là `mic`): `p.hat` tự giữ micro trước miệng suốt bài, tay kia diễn. Gọi `p.nhay` giữa bài thì vẫn giữ micro, tay kia và chân nhảy. Chỉ `p.tuong_tac` (bắt tay, ôm) mới cất micro rồi lấy lại.
- Điệu: `nhay_vui hien_dai hip_hop mua_mem dan_gian co_dong lac_lu robot the_duc thieu_nhi an_mung`, bốn chân: `bon_chan`. Không chép bài nhảy có thật.
- Hai người: `bat_tay` `dap_tay` `om` `khoac_vai` `dat_tay` `cong` `khieu_vu` `dua_nhan`. Một người: `cam` `uong` `go_cua` `ngoi_ghe` `lai_xe` `dua` `day_xe` (đồ vật tự hiện ra). Chỉ dành cho nhân vật có hai tay hai chân.
- Động tác bắt từ video: tệp `1.dongtac.json` nằm cạnh `canh.py` thì gọi `nv.lam(0, '1.dongtac.json')`, có cả ngón tay và nét mặt. Nhân vật phải có hai tay hai chân. App in ra giây nào video đổi góc máy thì đổi chỗ đặt máy ở giây đó.
- Đồ cầm sẵn trong tay (gậy, đèn lồng) tự cất đi lúc diễn bằng tay, nhảy, bắt tay, ôm. Riêng mic giữ cả khi nhảy, lúc `hat` tự đưa lên trước miệng; chỉ cất khi bắt tay, ôm. Xong khiêu vũ, ôm thì hai người tự lùi nửa bước.
- Đặt người sau cách người đầu khoảng 1,5 đến 3 m và chừa 2 giây để đi tới.

**Nằm tựa nhau ngủ, đi trên bụng nhau** (người, thú hai chân, bốn chân đều được):
```python
p.tua_nhau(0, [heo, ech1, ech2, ech3], kieu='goi_dau')     # 2 đến 5 con, con to nhất ghi đầu; thân chạm thật, bụng phập phồng, tự nhắm mắt ngủ
p.tua_nhau(3, [gau, be, meo], kieu='dua_vai', den=7)        # t > 0: tự đi lại gần, ngồi xuống; tới den thì đứng dậy. Trả về giây xong
gau.nam(2, 'nghiêng', den=8)                                # nằm một mình: ngửa nghiêng sấp ngồi
meo.di_tren(2, heo, den=8, tu='chân', toi='ngực')           # con nhỏ nhảy lên đi trên mình con đang nằm, den thì nhảy xuống; cho='bụng': đứng yên một chỗ
```
- `kieu`: `'dua_vai'` ngồi sát cạnh, ngả đầu vào nhau; `'goi_dau'` gối đầu lên bụng con đầu; `'gac_len'` nằm sấp gác nửa mình lên. `mat=None` để tự đặt nét mặt, hoặc gọi `cam_xuc`, `noi` như thường sau khi đã nằm.
- `tua_nhau` để `t` ít nhất 3 giây nếu muốn thấy đi lại rồi nằm; con nằm phải nằm suốt lúc con khác đứng trên. Con đi trên nên nhỏ bằng nửa con nằm trở xuống: `p.dien_vien('Mèo Vàng', co=.45)`. Chỗ: chân hông bụng lưng ngực vai đầu.
- Máy nên đặt cao 1,5 đến 2 m nhìn xuống: `p.may_dung(p.ven_duong(97, -1.2, 1.9), p.ven_duong(94, 0, .25), 38)`.

## 6. Lên xe, lái xe, xuống xe
```python
xe = p.them('gio', s=100, toc_do=0); na = p.dien_vien('be_na', s=97, ngang=-3); bo = p.dien_vien('anh_tuan', s=98, ngang=3)
xong = max(bo.len_xe(.5, xe), na.len_xe(.3, xe, 'ben'))     # tự đi tới cửa rồi nhảy lên, trả về giây ngồi yên; len_xe(0, xe) là ngồi sẵn từ đầu phim
xe.toc(xong, 0); xe.toc(xong+1.5, 9); xe.toc(9, 9); xe.toc(10, 0)      # xe đứng yên lúc lên, lúc xuống
bo.xuong_xe(10.2)                                            # nhảy xuống cạnh cửa, trả về giây chạm đất, rồi di, lam như thường
```
- Lên được mọi xe biết nói, kể cả xe mẫu và xe tự tạo. Xe bánh lớn của thú (Hổ, Sói, Tê, Sấu, thú tự tạo) chở được hai khách ngồi trên hai chắn bùn sau, mặt quay ra ngoài: `len_xe(1, ho, 'sau')` bên trái xe, `'sau_2'` bên phải; đặt máy cùng bên với khách mới thấy mặt. Người, thú hai chân, robot, đồ vật có hai tay hai chân đều ngồi được. Đặt người cách cửa 1 đến 3 m để khỏi đi lâu. **Nên đặt người đứng cùng bên với cửa**: khác bên thì app tự cho đi vòng qua đầu hoặc đuôi xe, lâu hơn chừng 4 đến 8 giây (đọc giờ `len_xe` trả về), và chỉ vòng được khi xe đang đỗ; xe đang chạy thì app `CẢNH BÁO`. Cửa `lai` mọi xe ở bên trái (`ngang` lớn hơn `lan` của xe); cửa `ben` ở bên phải (`ngang` nhỏ hơn). Cửa `sau`: bên trái với dom_dom, xe_may, xe_dap, canh_sat, cuu_thuong, tau_hoa, may_bay, thuyen; bên phải với gio, bac_buyt, cuu_hoa, ben_ut; sau đuôi xe với lam_lam. `sau_2`: bên trái với cuu_hoa, thuyen; bên phải với bac_buyt, ben_ut, canh_sat, tau_hoa. Xe chạy ngược chiều thì đổi bên.
- Cửa xe tự mở trước khi người tới, tự đóng khi đã ngồi vào hay đã đi khỏi, khỏi viết gì thêm. Cho xe chạy sau khi ngồi yên ít nhất 0,3 giây để cửa kịp đóng. Ai đứng yên trong tầm cánh thì tự lùi một bước; người vừa xuống còn sát cửa thì cho xe chờ ít nhất 1 giây rồi hãy chạy.
- Bỏ trống chỗ thì lấy ghế lái trước. Chỗ: `lai` `ben` `sau` `sau_2`...: dom_dom lai, sau · lam_lam lai, sau đến sau_4 (ngồi quay ngang) · bac_buyt, cuu_hoa, ben_ut lai, ben, sau... · gio lai, ben, sau · xe_may, xe_dap, may_bay lai, sau (xe đạp: người lái tự đạp) · canh_sat lai, ben, sau, sau_2 · cuu_thuong lai, ben, sau · may_xuc lai · tau_hoa lai, ben, sau, sau_2 · thuyen lai, sau, sau_2.
- Trẻ em, thú chân ngắn lái `xe_dap`, `xe_may`: app tự hạ yên, kéo ghi đông lại gần, nâng bàn đạp cho vừa (em bé, thú chân ngắn có trục bàn đạp trẻ em riêng). Xe giữ cỡ đó cả phim, nên đừng cho trẻ em và người lớn thay nhau lái một chiếc; người lớn ngồi `sau` thì được. Trên `xe_may`, bé dưới 9 tuổi buông chân trước yên, chưa chạm sàn. Trẻ em ngồi `sau` xe hai bánh có gác chân vừa tầm, app tự lắp. Mẫu quá nhỏ (Gà Con Chiếp Chiếp) chỉnh hết cỡ vẫn không với tới, app `CẢNH BÁO` tay ngắn: cho ngồi `sau`.
- Trên xe vẫn `noi` `cam_xuc` `nhin_x` `lam` bằng tay và đầu (`'vẫy'`, `'chỉ'`); người lái chỉ rời tay phải. Xe nhảy, lách, phanh, nói cười thì người bám theo; cửa kính xe tự mở trống cho thấy mặt. Người quá cao so với cabin giữ nguyên cỡ, tự cúi lưng, cúi đầu; cúi hết mức mà vẫn chạm nóc thì app `CẢNH BÁO`, khi đó đổi xe cao hơn, xe mui trần hoặc ghế khác.
- Quay mặt người trên xe: `p.quay('ngang_mat', na, ...)` `'day_vao'` như thường, app tự ngắm qua cửa. Hai người: `p.quay('hai_nguoi', [bo, na], ...)`. Thấy cả xe thì quay xe.

## 7. Máy quay
Người nhỏ hơn xe ba lần nên máy phải gần hơn: `p.may_theo(na, lech=(1.8, -3, 1.1), nhin=(0, 0, .8))`, `p.may_dung(p.ven_duong(206, 1.5, 1.2), na, 38)`. Mọi `p.quay('day_vao', na, ...)` tự tính theo cỡ người. Có xe và người chung hình thì đặt người gần máy.

## 7. Chơi ở bãi biển
Bãi cát thoáng, có dù, khăn, lâu đài cát, xô, bóng, phao bày sẵn. Chân tự đứng trên cát, xuống nước thì tự có vòng nước, giọt bắn; sóng, bọt tự chạy.

| Nơi | `s` | Cát khô | Nước nông, tới mắt cá rồi tới gối | Đừng đi quá |
|---|---|---|---|---|
| `mau_dao_dua` | 185 đến 215 | `ngang` -18 đến -42 | -47 đến -56 | -60 |
| `mau_pho_bien` | 175 đến 225 | `ngang` -285 đến -308 | -316 đến -323 | -326 |

- `quay=-90` là nhìn ra biển, `quay=90` là nhìn vào bờ. Lâu đài cát (chiếm chừng 1 m, đừng đặt người trùng chỗ) của `mau_dao_dua` ở `s=204, ngang=-39`; của `mau_pho_bien` ở `s=183, ngang=-307`.
- Biển làm nền, thấy mặt người đang nhìn vào bờ: `p.may_dung(p.ven_duong(208, -41, -1.2), p.ven_duong(204.5, -51, -2.6), 32)`. Nhìn vào bờ, thấy bãi và hàng dừa: `p.may_dung(p.ven_duong(207, -52, -1.6), p.ven_duong(204.5, -44, -2.3), 30)`. Mặt nước `mau_dao_dua` thấp hơn đường khoảng 3,8 m nên `cao` của máy là số âm; ở `mau_pho_bien` thấp hơn khoảng 3,6 m.
- `chèo thuyền` ở chỗ nước nông thì thuyền nổi trên sóng; `câu cá` đứng chỗ nước nông, `quay=-90`, thì phao nổi ngoài khơi. `thả diều`, `vẽ`, `chụp ảnh` đứng trên cát khô.
- Từ đường xuống bãi xa, đừng bắt đi bộ cả quãng: đặt người ở bãi từ đầu cảnh. Xe không xuống bãi được.
