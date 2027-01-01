# Sổ tay cho người dựng chương
Đọc theo thứ tự: `KICH_BAN.md`, tệp này, `../phim3d/app/HUONG_DAN_CLAUDE.md`, `../phim3d/app/DIEN_VIEN.md`, `../phim3d/app/TRA_CUU.md`, mẫu `../phim3d/app/mau/7_hanh_dong_tet.py`.

## Luật của phim
- Không `noi`, `hat`, không `p.nhac` (nhạc ghép sau). Không nhân vật mặc váy, không người.
- Tổng độ dài chương đúng `viec.json`. Giờ trong canh.py tính từ 0 của chương. Nhạc 120 nhịp/phút: **cắt cú ở mốc .0 hoặc .5 giây**; việc mạnh rơi đúng mốc .0 hoặc .5.
- Một chiều chạy cho cả phim: máy luôn ở bên trái xe, tức `lech` có x dương. Xe chạy `lan` -1.7 là chính.
- Mỗi cú 1,5 đến 4 giây; rượt đuổi 1,5 đến 2; đoạn lắng 3 đến 5. Hai cú liền nhau đổi cỡ cảnh rõ. Mặt người đang diễn to ít nhất một phần ba khung ở cú diễn.
- Chữ hô: cả phim chỉ ở các chỗ ghi trong phần việc, tối đa 4 ký tự.
- Vui, hồi hộp, không dọa, không ai bị trêu ác. Bánh Kem luôn tươi, mong được đuổi theo.
- Hiệu ứng nhiều (`ruc_ro`) nhưng có lý do; mỗi lúc nhiều nhất hai thứ lớn; không che mặt. Không chớp trắng liên tiếp.
- Tiếng động là giọng của phim: Ếch `ech_keu`, Robot `robot_noi`, Gió `coi_vui`, Bọ Tí `coi_xe` với `toc=1.5` (tiếng tin tin nhỏ), cười `cuoi`, bật `boing`, `pop`. Tiếng của Bánh: `p.am('tinh_tang', t)` định nghĩa ở dưới, chỉ dùng ở manh mối và lúc nó cười lần đầu.

## Vai và đạo cụ: dán `cong_cu/vai.py` lên đầu canh.py, rồi
```python
bo = p.them('nv_boti01', s=..., lan=-1.7, toc_do=...)                     # Bọ Tí, cỡ dom_dom: dài 2,4 m, cao 1,2 m, mắt cao khoảng 0,95 m
p.do_vat('dv_musn01', .44, -.3, cao=.93, co=.34, xoay=0, theo=bo)          # mũ sinh nhật, đội cả phim (cảnh báo "cắm vào thân" thì bỏ qua)
gio = p.them('gio', s=..., lan=-1.7, toc_do=...)                          # xe tím chở Bánh
banh = p.dien_vien(BANH, s=<s của gio>, ngang=-4); banh.len_xe(0, gio, 'sau')    # ngồi sẵn từ đầu (cảnh báo đâm nhau ở giây 0 thì bỏ qua)
ech = p.dien_vien(ECH, ...); ech.len_xe(0, bo, 'lai'); rb = p.dien_vien(ROBOT, ...); rb.len_xe(0, bo, 'sau')
p.tao_am('tinh_tang', {'loai': 'tu_do', 'gia_tri': {'dai': 1.6, 'vang': .25, 'lop': [{'song': 'chuong', 'dai': .8, 'tan_so': 784, 'tat': .3}, {'song': 'chuong', 'bat_dau': .25, 'dai': .8, 'tan_so': 988, 'tat': .3}, {'song': 'chuong', 'bat_dau': .5, 'dai': 1.1, 'tan_so': 1319, 'tat': .45}]}})
```
- Bánh Kem: đừng dùng `cuoi_tit`, `ngu` hay nét mặt nhắm mắt lâu (mi mắt màu hồng trông như lỗi). Dùng `vui cuoi cuoi ngac_nhien treu lo_lang hao_hung`. Cao 1,35 m, thêm nến thành khoảng 2 m: máy chừa chỗ trên đầu cho ngọn lửa.
- Trên xe chỉ tay và đầu diễn: `lam(t, 'vẫy', den=)`, `lam(t, 'chỉ', den=)`, `cam_xuc`.
- Dáng manh mối, giống hệt ở mọi chương: Bánh quay lại phía sau nhìn Bọ Tí, `lam(t,'vẫy',den=t+1.2)` rồi `lam(t+1.3,'chỉ',den=t+2.5)` về phía trước, `p.am('tinh_tang', t+1.3)`, `cam_xuc 'hao_hung'` hoặc `vui`.
- Máy đã thử đẹp: Bọ Tí có khách `p.may_theo(bo, lech=(1.8,-4.2,1.5), nhin=(0,0,1), tieu_cu=28)`; Bánh trên xe Gió, thấy Bọ Tí đuổi phía sau `p.may_theo(gio, lech=(1.6,-3.2,1.9), nhin=(0,.5,1.5), tieu_cu=30)`; bay dốc ngang hông `p.may_theo(bo, lech=(5,-4,.8), nhin=(0,0,1.2), tieu_cu=28)` với `p.cham_lai(1.2,1.5,.35); bo.nhay(.5,cao=2.2)`, tốc độ 14; Bọ Tí một mình cận mặt `lech=(1.1,-3,1.2), nhin=(0,0,.85), tieu_cu=35`.
- `p.may_theo`, `p.may_dung`, `p.quay` trộn được; cú nối khít nhau từ 0 tới hết chương.
- Nhảy múa đúng nhịp nhạc: `NHIP = {'bpm': 120, 'nhip': [i*.5 for i in range(80)], 'i_dau': 0, 'phach': 4, 'cao_trao': [], 'nang': [.8]*80, 'tin': 1, 'dai': 40, 'deu': True}` rồi `p.nhay('nhay_vui', ds, t=<mốc tròn giây chẵn>, den=..., nhac=NHIP)`.
- Dùng ít nhân vật có tay chân: mỗi người thêm vài giây dựng. Chỉ thêm khi họ có mặt trong hình.

## Cách làm
```sh
export NTV_PYTHON=/opt/ntv/v/bin/python
node phim_3_phut/cong_cu/chuong.mjs xem phim_3_phut/chuong_N 3        # dai.png: mỗi hàng một cú, vào / giữa / ra; thêm <tu> <den> để xem một đoạn
node phim_3_phut/cong_cu/chuong.mjs khung phim_3_phut/chuong_N 3.5,8   # khung.png: ảnh to
```
Máy chỉ có 4 nhân và nhiều người cùng dùng: mỗi người chạy **một lệnh một lúc**, chạy nền nếu quá 2 phút. Sửa chữ trong canh.py là phải dựng lại (40 đến 90 giây), nên gom nhiều sửa rồi mới chạy.
Xem ảnh bằng Read, sửa cho tới khi: nhìn dải ảnh không cần chữ vẫn hiểu chuyện; mặt rõ; không xuyên, không chìm, không vật che; hết `CẢNH BÁO` thật (trừ các cảnh báo ghi ở trên và "quá ngắn" với cú 1 đến 1,5 giây có chủ ý). Đầu tệp có docstring một câu chuyện và bảng `# CÚ n | tu-den | cỡ | máy | kể gì`.
**Không sửa** gì ngoài `canh.py` của chương mình. Không git add, commit, push. Lỗi của app thì ghi vào lời báo cáo.
