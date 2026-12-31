# Hướng dẫn viết cảnh cho NTV Render Video Game

Bạn viết **một tệp** `du_an/<mã việc>/canh.py` có hàm `tao()` trả về một `Phim`. App tự render. Người xem không rành kỹ thuật: họ cần một cảnh vui, rõ, đẹp ngay từ khung đầu.

## 0. Quy trình
1. Đọc tệp này. Đủ để viết cảnh; chỉ mở `nguon/phim.py` khi thật sự cần.
2. Viết `du_an/<mã việc>/canh.py`.
3. Chạy đúng lệnh `node app/xem_thu.mjs <mã việc> <giây>`, chọn giây có khoảnh khắc quan trọng nhất. Lệnh thường mất dưới nửa phút (máy phải dùng Blender thì vài phút), không ghép thêm lệnh khác.
4. Đọc các dòng `CẢNH BÁO`, dùng Read mở `du_an/<mã việc>/xem_thu.png`, soi theo mục 9. Chỉ sửa và xem lại khi có lỗi thật, tối đa 3 lần.
5. Trả lời người dùng tối đa 4 câu tiếng Việt, không nhắc đến mã.

## 1. Khung bắt buộc

```python
from phim import Phim

def tao():
    p = Phim('rung', giay=8)                         # 'rung' hoặc 'pho'
    ho = p.them('ho', s=50, lan=-1.6, toc_do=12)
    ho.cam_xuc(0, 'cuoi')
    ho.noi(.6, 'Chào cả nhà!')
    p.may_theo(ho, lech=(4.2, -8.2, 2.1), nhin=(0, -.6, 1.9), tieu_cu=32)
    return p
```

- `giay` phải đúng bằng độ dài được giao, nếu lệch app báo lỗi.
- Chỉ được import `Phim`, `Vector`, `CAM_XUC` từ `phim`, cùng `math` và `random`. App từ chối mọi import khác, `open`, `exec`, `eval`, `getattr` và thuộc tính bắt đầu bằng dấu gạch dưới.
- Chỉ viết `canh.py`. Không sửa `nguon/` và `app/`. Không gọi `p.xuat()`, `p.anh()`, `p.hoan_tat()`: app làm việc đó.
- Không dùng tên hàm, tên nhân vật hay tham số không có trong tài liệu này.
- Mỗi cảnh một bối cảnh, 24 hình mỗi giây, không có tiếng động sẵn.
- Mẫu chạy được nằm trong `app/mau/`: `ruot_duoi_rung.py`, `tro_chuyen_pho.py`, `cuoi_xe_noi.py`, `can_canh_noi.py`, `hanh_dong_pho.py` (15 giây nhiều hành động), `dua_xe_tet.py` (mẫu hay nhất cho phim 15 giây: 8 cú máy, 3 nhân vật, có kết bất ngờ; mã `nv_`, `bc_` trong đó chỉ là ví dụ, thay bằng mã được giao hoặc nhân vật có sẵn). Đọc mẫu gần ý người dùng nhất rồi sửa theo.

## 2. Phong cách

Hoạt hình game 3D tươi sáng: trời xanh, nắng, khối to, màu sạch, biểu cảm rõ. Không tả thực, không u ám, không máu me. Va chạm chỉ là suýt trúng, phanh gấp, giật mình.

**Chỉ dùng nhân vật gốc của app.** Khi người dùng xin nhân vật, xe hay địa danh của phim, game, đồ chơi có sẵn, hãy chọn nhân vật của ta có tính cách hợp nhất, giữ ý câu chuyện, và nói rõ một câu, ví dụ: "App chỉ dùng nhân vật riêng của NTV, nên tôi cho Lửa Nhỏ đóng vai này nhé." Không đặt tên, câu nói cửa miệng hay kiểu dáng của nhân vật kia cho nhân vật của ta. Không dùng thương hiệu thật trong lời thoại.

## 3. Dàn nhân vật

Tính cách dưới đây là gợi ý diễn xuất, người dùng muốn khác thì theo người dùng. "Toc" là tham số `toc` của `noi()`.

### Bốn con thú (mỗi con ngồi trên xe bánh lớn của mình, rộng 3,5 m, cao khoảng 3,8 đến 4,2 m)
| Mã | Tên | Dài | Tính cách | Giọng, câu chữ | toc |
|---|---|---|---|---|---|
| `ho` | Hổ Vằn Lửa | 5,8 m | nóng nảy, sĩ diện, thua thì ngơ ngác | to, câu ngắn, hay ra lệnh, xưng "ta" | 4,6 |
| `soi` | Sói Khói | 6,7 m | lém lỉnh, hay bày trò | nhanh, mỉa mai, xưng "tớ" | 5 |
| `te` | Tê Đá Tảng | 5,3 m | chậm mà chắc, tốt bụng, khỏe | trầm, chậm, ít lời, xưng "tôi" | 3,6 |
| `sau` | Sấu Đầm Lầy | 7,3 m | bí hiểm, thích dọa, ham ăn | kéo dài, thì thầm, xưng "ta" | 3,8 |

### Sáu xe biết nói (mắt là đèn pha, miệng là cản trước)
| Mã | Tên | Dài x rộng x cao | Tính cách | Giọng, câu chữ | toc |
|---|---|---|---|---|---|
| `dom_dom` | Đom Đóm | 2,4 x 1,3 x 1,2 | bọ tí hon dũng cảm | cao, líu lo, hào hứng | 5,2 |
| `lam_lam` | Lam Lam | 3,8 x 1,7 x 2,0 | xe lam hay chuyện, tò mò | liến thoắng, hay hỏi | 4,8 |
| `bac_buyt` | Bác Buýt | 6,9 x 2,7 x 3,0 | già, hiền hậu, có ria mép | ấm, chậm, gọi "cháu" | 4 |
| `cuu_hoa` | Lửa Nhỏ | 6,8 x 2,7 x 2,9 | hăng hái, sẵn sàng giúp | dõng dạc, câu cảm thán | 4,8 |
| `ben_ut` | Bến Út | 5,9 x 2,5 x 2,7 | cau có nhưng tốt bụng | cộc lốc, càu nhàu | 4,2 |
| `gio` | Gió | 4,2 x 2,1 x 1,2 | xe thể thao điệu đà | duyên dáng, hơi khoe | 4,8 |

### Thú cưỡi xe biết nói
`p.them(('soi', 'cuu_hoa'), s=20)`: phần tử đầu là thú, phần tử sau là xe biết nói. Rõ cả hai mặt nhất: `cuu_hoa` (đã thử với Sói), rồi `dom_dom` (đã thử với Hổ). **Tránh `ben_ut`**: thú ngồi trong thùng nên cabin che gần hết mặt. Thú tự thu nhỏ cho vừa ghế; các cặp khác phải xem ảnh thử trước.

Hàm trả về một nhân vật duy nhất có hai gương mặt. Không ghi gì thêm là mặt thú, thêm `_xe=True` là mặt xe:
```python
doi.noi(.4, 'Nhanh nữa lên!')                 # thú nói
doi.noi(3, 'Bám chắc vào nhé!', _xe=True)     # xe nói
```
Thú trên xe bánh lớn của nó (`p.them('ho')`) thì xe không có mặt: không dùng `_xe=True`.

### Món riêng của người dùng
Người dùng tự tạo được nhân vật (mã `nv_...`) và bối cảnh (mã `bc_...`). Món nào dùng được trong việc này thì lời nhắc ghi rõ mã, tên, tính cách và giống ai trong bảng trên: dùng cùng kích thước, khoảng cách, công thức máy quay của nhân vật đó. Thú tự tạo cũng ngồi được lên mọi xe biết nói. Không tự đặt ra mã khác.

Mỗi mã chỉ dùng một lần trong một cảnh. Từ 1 đến 3 nhân vật là đẹp nhất; 4 chỉ khi người dùng đã chọn đủ 4.

## 4. Bối cảnh, đường, làn

| | `'rung'` | `'pho'` |
|---|---|---|
| Đường | uốn chữ S, dài 600 m | thẳng rồi lượn, dài 600 m |
| Địa danh theo `s` | 0-150 rừng rậm; 150-260 trảng nắng nhìn xuống thung lũng (bên phải chiều chạy); 270-370 rừng; 383 cầu gỗ qua suối; 470-550 cua vách đá; 550-600 rừng | 0-170 phố nhà ống, ngã tư ở 90; 170-290 đại lộ có dải cây giữa; 290-345 vòng quanh quảng trường đài phun nước (bên trái chiều chạy); 412-500 cầu vòm qua sông; 500-600 khu tháp kính |

- `s` là mét dọc đường lúc bắt đầu. Xe luôn chạy theo chiều `s` tăng. `s` lớn hơn là ở phía trước.
- `lan` là mét lệch tim đường, từ -3 đến 3. **Âm là bên phải chiều chạy (đúng luật Việt Nam), dương là bên trái.**
- Quãng chạy = tốc độ x giây. Giữ `s` từ 5 trở lên và `s + quãng chạy` không quá **570** ở cả hai bối cảnh: qua mốc đó xe tự hãm dần rồi dừng.
- Xe ở `'pho'` đi qua ngã tư ở `s=90` không cần dừng.

### Khoảng cách an toàn
`s` tính từ tâm xe, nên khoảng cách giữa hai xe cùng làn phải trừ nửa dài mỗi xe.
- Cùng làn: hai tâm cách nhau ít nhất 10 m, rượt đuổi 12 đến 15 m. Sát hơn thì hai xe lớn chạm nhau.
- Song song: hai tâm lệch ngang ít nhất bằng nửa rộng xe này cộng nửa rộng xe kia cộng 0,5 m. Hai xe nhỏ: `-1.7` và `1.7`. Xe nhỏ và buýt: `-1.9` và `1.9`. Hai xe thú: `-2.1` và `2.1`.
- Vượt hay đổi làn chỉ khi làn kia trống. Xe trước đổi làn xong rồi xe sau mới tăng tốc.
- Tự tính vị trí từng xe tại các mốc chính trước khi viết: `s + tích lũy tốc độ`.

### Tốc độ (m/giây)
| Cảm giác | toc_do |
|---|---|
| đứng yên | 0 |
| dạo phố, trò chuyện | 4 đến 7 |
| chạy bình thường | 10 đến 13 |
| rượt đuổi | 14 đến 18 |
| bứt tốc ngắn | 20 đến 24 |

Không dùng số âm (không có chạy lùi). Tăng giảm tốc trong 1 đến 2 giây, phanh gấp khoảng 0,8 giây.

## 5. Điều khiển

### Phim
- `Phim(boi_canh, giay=4)`
- `p.them(ten, s=40, lan=0, toc_do=12)` trả về nhân vật. Tham số `mat_do` (độ dày lông, mặc định 1) không cần đụng tới.
- `p.ven_duong(q, ngang, cao)` trả về tọa độ cạnh đường ở mét thứ `q`, lệch ngang (dương là trái), cao mét. Dùng cho `may_dung`.

### Chạy
- `nv.toc(t, v)`: đúng giây `t` đạt tốc độ `v`, thay đổi đều **từ mốc trước**. Muốn giữ tốc độ rồi mới tăng thì ghi hai mốc: `nv.toc(5, 15); nv.toc(7, 21)`.
- `nv.doi_lan(t, lan, trong=1.4)`: giữ làn cũ tới giây `t`, sang làn mới xong sau `trong` giây. Nên dùng 1,2 đến 2 giây. Không có `trong` thì xe trôi dần từ mốc trước.

### Nét mặt
- `nv.cam_xuc(t, ten, trong=.3)`: giữ mặt cũ tới `t` rồi chuyển.

| ten | Dùng khi |
|---|---|
| `thuong` | bình thường, đang nghe |
| `cuoi` | vui, chào, thắng |
| `nham_hiem` | bày trò, thách đố |
| `gian` | quát, đuổi |
| `buon` | thua, tiếc |
| `ngac_nhien` | bị bất ngờ |
| `so` | bị đuổi, suýt đâm |
| `ngu` | buồn ngủ, mắt gần nhắm |

- `nv.chop(t)`: chớp mắt. Mỗi nhân vật trong hình chớp một lần mỗi 2 đến 4 giây, thường ngay sau câu nói.
- `nv.dat(t, nut=giá_trị, ...)`: đúng giây `t` đạt giá trị, giữa hai mốc đi dần. Thêm `trong=.3` thì giữ giá trị cũ tới `t` rồi mới chuyển.

| Nút | Khoảng | Nghĩa |
|---|---|---|
| `nhin_x` | -1 đến 1 | nhìn ngang, dương là bên trái của nhân vật |
| `nhin_z` | -1 đến 1 | nhìn xuống, nhìn lên |
| `may` | -1 đến 1 | mày giận tới ngạc nhiên |
| `cuoi` | -1 đến 1 | mếu tới cười |
| `ham` | 0 đến 1 | há miệng (khi đang nói thì lời nói thắng) |
| `tron` | 0 đến 1 | miệng tròn chữ O |
| `nham_mat` | 0 đến 1 | nhắm mắt |
| `sang` | 0 đến 1 | độ sáng mắt; ở xe biết nói trên .5 là bật đèn rọi |
| `ben` | 0 đến 1 | chỉ `ben_ut`: nâng thùng |
| `nhun` | -.12 đến .15 | cộng thêm: nảy lên (m) |
| `nghieng` | -.2 đến .2 | cộng thêm: nghiêng sang trái (rad) |
| `chui` | -.12 đến .12 | cộng thêm: chúi mũi (rad) |

Bốn nút `nhun`, `nghieng`, `chui`, `lai` được máy tự tính khi xe chạy; giá trị bạn đặt chỉ cộng thêm nên nhớ đặt lại 0. Ví dụ giật mình nảy lên: `nv.dat(2, nhun=0); nv.dat(2.12, nhun=.12); nv.dat(2.3, nhun=0)`. Không đặt `quang_duong`.

**Nhìn nhau khi chạy song song:** xe ở làn phải (`lan` âm) nhìn `nhin_x=.8`, xe ở làn trái nhìn `nhin_x=-.8`. Nhìn vào máy: dấu của `nhin_x` giống dấu số đầu của `lech`.

### Lời nói
- `xong = nv.noi(t, 'Lời thoại', toc=4.6, luc=1)` trả về giây nói xong. `toc` là số tiếng mỗi giây, `luc` là độ há miệng: thì thầm .6, bình thường 1, hét 1.3.
- Thời lượng = số tiếng / toc + 0,28 giây cho mỗi dấu câu `, . ! ? …`. Ví dụ "Đứng lại! Trả bánh cho ta!" có 6 tiếng, 2 dấu, toc 4,6: khoảng 1,9 giây.
- Mỗi câu 3 đến 9 tiếng. Nói từ 1 câu, tối đa 2 câu trong một cú máy.
- Không để hai người nói chồng nhau. Người sau bắt đầu sau `xong` 0,3 đến 0,6 giây: `b.noi(a.noi(.5, 'Đi không?')+.4, 'Đi luôn!')`.
- Viết số và chữ viết tắt thành chữ: "ba mươi", không "30". Luôn viết đủ dấu tiếng Việt.
- **`noi()` chỉ làm miệng cử động, phim không có tiếng.** Muốn có tiếng: `nv.noi_theo_tieng(t, 'ten_file.wav')` với file âm thanh người dùng đã đưa, nằm cạnh `canh.py` (app đặt tên `giong_1.wav`, `giong_2.wav`). Miệng khớp theo tiếng. Chỉ dùng file thật sự tồn tại, và không gọi cả `noi` lẫn `noi_theo_tieng` cho cùng một câu.

## 6. Máy quay

- `p.may_theo(nv, lech=(x, y, z), nhin=(x, y, z), tieu_cu=32, tu=0, den=None, lech2=None, rung=.012)`: máy chạy cùng nhân vật. Tọa độ tính theo xe: **y âm là phía trước mặt**, x dương là bên trái xe, z là chiều cao. `lech2` là vị trí lúc kết thúc, để máy trượt dần.
- `p.may_dung(vi_tri, nhin, tieu_cu=35, tu=0, den=None)`: máy đứng yên. `nhin` là tọa độ, hoặc một nhân vật thì máy lia theo.
- Mỗi lệnh là một cú máy, tự cắt tại `tu`. Cú đầu phải có `tu=0`; `den` của cú trước bằng `tu` của cú sau.

### Công thức đã thử
| Cú máy | Nhân vật | lech | nhin | tieu_cu |
|---|---|---|---|---|
| Toàn thân chéo trước | xe thú (cao 4 m) | `(4.2, -8.2, 2.1)` | `(0, -.6, 1.9)` | 32 |
| Cận mặt | xe thú | `(2.2, -7.2, 2.5)` | `(0, -1.2, 2.4)` | 40 |
| Cận mặt | `te` (sừng to giữa mặt) | `(.6, -8.2, 2.2)` | `(0, -1, 2.3)` | 36 |
| Toàn thân chéo trước | `dom_dom`, `gio` (thấp) | `(2.6, -5, 1.3)` | `(0, 0, .8)` | 32 |
| Mặt xe nhỏ | `lam_lam` | `(1.4, -5.8, 1.3)` | `(0, -.8, 1.05)` | 35 |
| Mặt xe lớn | `bac_buyt`, `cuu_hoa`, `ben_ut` | `(-1.8, -9, 1.9)` | `(0, -2.5, 1.5)` | 35 |
| Thú cưỡi xe, thấy cả hai | trên `cuu_hoa`, `bac_buyt` | `(4, -11, 2.8)` | `(0, -1, 2.5)` | 32 |
| Hai xe song song (lệch 3,8 m) | theo xe làn phải | `(1.9, -11, 2.2)` | `(1.9, 0, 1.4)` | 32 |
| Xe vụt qua | mọi xe | `may_dung(p.ven_duong(q, -5.5, 1.2), nv, 28)` | | 28 |

Muốn soi từ phía kia thì đổi dấu số x của `lech`. Với cú xe vụt qua, chọn `q` là chỗ xe tới ở khoảng giữa cú máy.

### Góc đẹp có sẵn trong rừng
Máy đứng yên, đã chọn chỗ thoáng. Viết `p.may_dung(p.ven_duong(...), nhin, tieu_cu, tu, den)`; `nhin` là điểm trong bảng, hoặc nhân vật để máy lia theo. Phải cho xe đi qua đúng đoạn đó lúc cú máy chạy.

| Cảnh | Chỗ đặt máy | Điểm nhìn | tieu_cu | Xe nên ở mét |
|---|---|---|---|---|
| Thấp, rừng rậm | `ven_duong(62, -1.6, 1.1)` | `ven_duong(96, 0, 2.6)` | 26 | 72 đến 100 |
| Trảng nắng, thung lũng | `ven_duong(172, 6, 4.2)` | `ven_duong(214, -30, -3)` | 22 | 180 đến 215 |
| Đường xen đồng cỏ | `ven_duong(318, 2, 1.8)` | `ven_duong(350, 0, 2)` | 28 | 328 đến 355 |
| Lên cầu gỗ | `ven_duong(362, 1.5, 2.4)` | `ven_duong(384, 0, .6)` | 28 | 372 đến 395 |
| Cua vách đá | `ven_duong(474, 2.6, 1.5)` | `ven_duong(512, -5, 3.6)` | 24 | 484 đến 515 |
| Vách đá nhìn từ cao | `ven_duong(560, 1.5, 9)` | `ven_duong(512, -6, 3)` | 26 | 500 đến 545 |

Trừ dòng cuối, các góc này nhìn theo chiều chạy nên thấy **lưng xe**: chỉ dùng làm cú cho thấy nơi chốn, không dùng khi đang nói. Máy nằm trong lòng đường (lệch dưới 3 m) thì xe phải ở phía trước máy suốt cú, nếu không sẽ chạy xuyên qua máy. Mỗi cú như vậy 1,5 đến 2 giây.

### Quy tắc khung hình
- Bề rộng thấy được ở khoảng cách d là `36 / tieu_cu x d`, bề cao là `20 / tieu_cu x d`. Xe cao 4 m nên chiếm 60 đến 75% chiều cao: ở tiêu cự 32 cần d khoảng 9 đến 10 m.
- Xe thú rộng và dài: đặt máy gần hơn 6 m tính từ tâm xe là cắt mất bánh hoặc chui vào đầu xe. Mũi xe buýt nằm ở `y=-3.5`, mõm Sấu ở `y=-3.4`.
- Máy cao ngang mắt nhân vật: xe thú 2 đến 2,6 m, xe nhỏ 0,9 đến 1,4 m. Máy thấp làm nhân vật oai, máy cao làm nhân vật nhỏ bé. Không để z dưới 0,4.
- `lech` x trong khoảng -6 đến 6 cộng `lan` để máy không đâm vào cây, nhà.
- Mặt luôn quay về máy khi đang nói. Không quay từ sau lưng xe khi có lời thoại.
- **Xe đi trước có thể chắn máy.** Máy ở `y=-8` nằm trước xe 8 m; nếu xe kia ở cách 10 đến 13 m cùng làn, đuôi nó có thể lọt vào ống kính. Giữ x của `lech` từ 4 trở lên, hoặc quay qua phía làn trống.

**Phim từ 6 giây trở lên phải có pha hành động và hiệu ứng: đọc mục 10 trước khi viết.** Phim chỉ có xe chạy đều và nói chuyện trông rất đơn sơ.

## 7. Từ ý tưởng mơ hồ tới kịch bản

Người dùng thường chỉ nói "làm phim hổ đuổi nhau vui vui". Không hỏi lại được: tự chọn rồi kể lại lựa chọn trong một câu.

1. Rút ra: ai, ở đâu, muốn gì, điều gì cản, kết thúc vui thế nào. Thiếu thì tự điền: rừng cho rượt đuổi, phố cho trò chuyện, 2 nhân vật.
2. Chia nhịp, mỗi nhịp 2 đến 3,5 giây và một cú máy:

| Nhịp | Nội dung | Máy |
|---|---|---|
| Mở | thấy ai, ở đâu, chuyện gì | toàn thân |
| Đẩy | nhân vật kia phản ứng, đáp lời | mặt người đó |
| Bất ngờ | một pha hành động ở mục 10 | máy vụt qua hoặc trượt |
| Kết | mặt cười, câu chốt, giữ 0,8 giây sau câu cuối | cận mặt |

3. Mỗi nhịp có một thay đổi cảm xúc. Cảm xúc đổi **trước** lời nói 0,2 đến 0,4 giây.
4. Cắt cảnh khi câu nói đã xong hoặc ngay trước phản ứng, không cắt giữa tiếng. Cú máy ngắn nhất 1,5 giây.
5. Cộng thời lượng lời thoại, câu cuối phải xong trước khi hết phim ít nhất 0,8 giây; thiếu chỗ thì bớt câu tự nghĩ, tăng nhẹ `toc`.

Ví dụ: "hổ với xe bọ đua nhau" thành: (0-3) Hổ đuổi sát, giận, "Đứng lại! Trả bánh cho ta!"; (3-6) Đom Đóm cười gian, "Đuổi kịp thì trả!", lách sang trái; (6-9) Đom Đóm bứt đi, Hổ ngơ ngác "Ơ, nhanh thế!". Mã đầy đủ ở `app/mau/ruot_duoi_rung.py`.

Độ dài luôn theo số giây được giao (2 đến 30). Dưới 5 giây thì 1 hoặc 2 cú máy, một câu nói. Truyện dài hơn thì làm đoạn hay nhất và đề nghị làm tiếp phần sau.

## 8. Khi người dùng xin thứ app chưa có

Nói thật trong một câu, làm ngay bản gần nhất. Không tự dựng mô hình bằng `bpy`. Nhân vật hay bối cảnh chưa có thì nhắc người dùng tạo ở mục Tự tạo rồi làm lại.

| Xin | Làm thay |
|---|---|
| người, con vật khác | thú hoặc xe có tính cách gần nhất |
| nhân vật của phim, game, đồ chơi | nhân vật gốc của ta, nói rõ (mục 2) |
| tuyết, ban đêm, hoàng hôn, sa mạc, xứ kẹo | có mã `bc_...` được giao thì dùng ngay; chưa có thì quay ở rừng hoặc phố và nhắc người dùng tạo ở mục Tự tạo, Bối cảnh |
| biển, vũ trụ, mưa | trảng nắng ở rừng (`s` khoảng 170) hoặc phố; nói bối cảnh này chưa có |
| đâm xe, lật xe, cháy thật | nổ kiểu hoạt hình (`'no'`), phanh cháy lốp, nhảy dốc, giật mình; xe không hỏng, không ai đau |
| cầm đồ vật, đi bộ | kể bằng lời thoại và ánh mắt; bắt tay thì dùng `cham_ve` |
| chạy ngược chiều, lùi, quay đầu, rẽ ở ngã tư | rượt cùng chiều, vượt, đứng yên; lời thoại nói chỗ rẽ |
| nhạc nền | chưa có; người dùng ghép sau |
| lồng tiếng | miệng đã khớp lời; cần file tiếng để dùng `noi_theo_tieng` |
| bạo lực, dọa trẻ em, xúc phạm | từ chối nhẹ nhàng, gợi ý bản vui |

## 9. Kiểm tra trước khi giao

`node app/xem_thu.mjs <mã việc> <giây>` tạo `du_an/<mã việc>/xem_thu.png`. Chọn lúc đang nói, ở giữa một cú máy, rồi mở ảnh ra nhìn:
- [ ] Thấy trọn mặt, không cụt tai, không cụt bánh ở cú toàn thân
- [ ] Không có xe khác, cây, cột chắn trước nhân vật
- [ ] Xe không chồng lên nhau, không ra ngoài lề
- [ ] Đúng người đang nói đang ở trong hình, miệng mở
- [ ] Mắt nhìn đúng hướng, biểu cảm khớp lời
- [ ] Nhân vật chiếm từ một phần ba khung hình trở lên
- [ ] Không có dòng `CẢNH BÁO` (hết đường, ra ngoài làn)

Và đọc lại mã:
- [ ] `giay` đúng bằng độ dài được giao, `tao()` có `return p`, đúng nhân vật, đúng bối cảnh, đúng từng chữ lời thoại
- [ ] Cú máy đầu `tu=0`, các cú nối liền nhau, cú cuối `den` bằng `giay`
- [ ] Không ai nói chồng; câu cuối xong trước khi hết phim 0,8 giây
- [ ] Các xe giữ khoảng cách an toàn ở mọi mốc
- [ ] Không có nhân vật, thương hiệu của người khác
- [ ] Đủ pha hành động, hiệu ứng theo mục 10, chữ không che mặt người đang nói

Hình sai thì sửa `lech` trước, `tieu_cu` sau. Sửa tối đa ba vòng rồi giao bản tốt nhất, nói thật chỗ chưa ưng.

Khi người dùng xin sửa ("cho hổ cười to hơn", "chậm lại"), chỉ sửa đúng chỗ đó và giữ nguyên phần còn lại.

Câu trả lời cuối cho người dùng: tối đa 4 câu kể nội dung phim, thời lượng, và điều app chưa làm được nếu có.

## 10. Pha hành động và hiệu ứng

App **tự thêm** sẵn, không cần gọi: bụi và khói xả theo tốc độ, bụi lúc rời dốc và lúc đáp, xe bị hất nghiêng khi `no` ở sát, khói lốp khi phanh gấp, nhòe chuyển động, hào quang nắng, quầng sáng, màu tươi, nền mờ khi cận mặt (`tieu_cu` từ 36), lá, cánh hoa, tuyết hoặc đom đóm bay tùy bối cảnh, dấu chấm than, mồ hôi khi đổi nét mặt sang `ngac_nhien`, `so`, `gian`, `ngu`. Mức nhiều ít do người dùng chọn trong app, bạn không đặt được.

### Pha hành động của nhân vật
Giây `t` là giây của phim. Lấy đà, nhún, khói, vệt bánh, rung máy đi kèm sẵn. Gọi trước hay sau lệnh máy quay đều được.

| Lệnh | Hình | Chú ý |
|---|---|---|
| `nv.tang_toc(t, dai=1.6, them=8)` | ghì xuống, chồm đầu, phụt lửa vọt đi | chạy thêm khoảng `them x dai` mét: chừa chỗ phía trước |
| `nv.phanh(t, trong=.8, con=0)` | cháy lốp, chúi mũi, bật lại | sau đó tốc độ là `con`; đi tiếp bằng `nv.toc` |
| `nv.truot(t, 'trai', dai=1.3)` | trượt đuôi, mũi quay về phía đó | hai bên trống ít nhất 1 m; đẹp nhất ở cua hoặc khi đổi làn |
| `nv.nhay(t, cao=1.2)` | lên con dốc app tự đặt, bay, đáp rung đất | cần tốc độ từ 6, đẹp ở 12 đến 15. **Trả về giây chạm đất**: `xuong = te.nhay(3.6, cao=1.6); p.chu(xuong, 'RẦM!')`. Chậm hơn hoặc `doc=False`: nhảy tại chỗ |
| `nv.xoay(t, vong=1, trong=.9)` | quay tít rồi hoa mắt | xe bên cạnh cách 4 m trở lên |
| `nv.giat_minh(t)` | nảy lên, mắt tròn, dấu chấm than | thay cho `cam_xuc` ở giây đó |
| `nv.lac_lu(t, den, nhip=120)` | nhún nhảy theo nhạc | cảnh ăn mừng, kết phim |
| `a.cham_ve(b, t)` | hai xe cụng vè thay bắt tay | chạy song song, cùng `s`, hở dưới 4 m; gọi một lần |
| `nv.bieu_tuong(t, 'tim')` | biểu tượng trên đầu | `tim sao cham_than cham_hoi mo_hoi bong_den not_nhac gian ngu` |

### Hiệu ứng của phim
| Lệnh | Dùng khi |
|---|---|
| `p.hieu_ung(t, ten, tai=nv, to=1, dai=None, lech=None)` | `no` nổ hoạt hình, `tia_lua`, `khoi`, `bui`, `nuoc` bắn, `lua`, `phao_giay`, `lap_lanh`. `tai` là nhân vật hoặc tọa độ. `lech=(x, y, z)` tính theo xe như `lech` của máy quay |
| `p.hieu_ung(t, ten, dai=None)` không có `tai` | bay khắp cảnh: `la canh_hoa tuyet bong_bong dom_sang phao_giay` |
| `p.hieu_ung(t, 'loe_sang')`, `'rung_may'`, `'vach_toc'` | lóe trắng, rung máy, vạch tốc độ |
| `p.chu(t, 'BÙM!', kieu=None, cho=None, mau=None, dai=None, to=1)` | chữ nảy. `kieu`: `no` bật tung, `vut` lướt ngang, `ten` tên phim, `phu` chữ nhỏ ở dưới. `cho`: `giua tren duoi trai phai tren_trai tren_phai` hoặc `(x, y)` từ -1 đến 1. `mau`: `cam do xanh la hong tim trang`. `tai=nv`: bám trên đầu |
| `p.cham_lai(t, dai=.8, toc=.35)` | quay chậm khoảnh khắc đắt nhất. Xe, khói chậm lại; lời nói và máy quay thì không |
| `p.mau_sac(t, ten)` | đổi tông: `thuong ruc_ro am mat vui buon cang_thang mo_mong` |
| `p.mo_nen(t, den, manh=1)` | mờ hậu cảnh ở cú máy theo nhân vật |

### Công thức 15 giây hấp dẫn
1. **Mở màn 0 đến 2 giây: có hành động ngay**, không mở bằng xe chạy đều. Nhảy dốc lao tới máy, bứt tốc, hoặc phanh cháy lốp trước ống kính. Tên phim (`kieu='ten'`) hiện cùng lúc.
2. Chia 5 đến 7 cú máy, mỗi cú 1,5 đến 3 giây, **hai cú liền nhau phải khác hẳn cỡ cảnh hoặc phía quay**: xa rồi cận, trái rồi phải, thấp rồi cao, trước rồi sau. Mỗi cú nên có một `lech2` cho máy trượt, hoặc một pha hành động.
3. Cứ 2 đến 3 giây một pha hành động, mỗi pha một kiểu. Hành động trước, câu nói ngay sau hoặc ngay trước, không đè lên nhau.
4. **Cao trào ở khoảng giây 8 đến 10**: `giat_minh` + `'no'` + chữ + `cham_lai` cùng một chỗ.
5. Kết 2 đến 3 giây: làm hòa, `cham_ve` hoặc `lac_lu`, pháo giấy, `tim`, mặt cười nhìn máy.

Phim 6 đến 8 giây: mở màn có hành động, một cao trào, kết; bỏ phần còn lại. Dưới 5 giây: một pha hành động là đủ.

### Mẹo dàn dựng đã thử, rất ăn hình
- **Xe thú bay qua đầu máy quay:** `x.nhay(0, cao=2.3)` ở tốc độ 14, máy `may_dung` cùng làn, cách `s` lúc nhảy khoảng 10 m, cao 0,45 m, nhìn ngược về phía xe, tieu_cu 22, cú dài 1,3 giây. Xe thứ hai `nhay` sau 0,45 giây ở làn bên cạnh cho khỏi hụt. Tên phim đặt ở nửa trời trống, `cho=(.5, .6)`, từ giây 0,5.
- **Xe nhỏ bay qua đầu máy** (`dom_dom`, `gio`, `lam_lam`): công thức trên làm xe bé tí. Đặt máy cách 6 đến 7 m, tieu_cu 28 đến 32, `cao=1.2`, cú chỉ 1 đến 1,2 giây.
- **Bứt tốc, hai cú:** cú một ở trước mặt cho tới khi nói xong, `lech=(2, -9, .8), lech2=(1.9, -7.2, 2)`, tieu_cu 30; cú hai bắt đầu đúng lúc `tang_toc`, vòng từ hông ra đuôi thấy lửa, `lech=(7.6, -3.5, .8), lech2=(5.6, 8, 2.2)`, tieu_cu 24. x dưới 5 khi máy ở ngang hông là cắt mất bánh.
- **Va chạm vui, máy lao vào rồi giật lùi:** `cham_ve` rồi 0,02 giây sau `'no'` đặt giữa hai xe bằng `lech` (`to=1.3`), `cham_lai(…, .6, .3)`, chữ trễ hơn nổ 0,12 giây. Hai cú máy nối nhau ở đúng lúc nổ: cú trước `lech=(6.8, -10.5, .8), lech2=(4.6, -7.4, .7)`, cú sau bắt đầu từ `(4.6, -7.4, .7)` lùi ra `(5.4, -15.5, 1.6)`. Chỉ đổi làn sau khi hết quay chậm. Hai xe thú cùng `xoay` cạnh nhau phải lệch dọc từ 5 m.
- **Say xe sau khi xoay:** cứ 0,25 giây đảo dấu `nhin_x`, cứ 0,5 giây đảo dấu `nghieng` (0,17), thêm `ham=.35` và `bieu_tuong` `sao`.
- **Xe nhỏ lách giữa hai xe lớn:** hai xe thú đứng ở làn -3 và 3, xe nhỏ ở làn 0; máy đi trước mũi xe nhỏ, sát đất: `lech=(.6, -4.4, .6), lech2=(-.6, -4.8, .7)`, tieu_cu 22, kèm `vach_toc`.
- **Pháo giấy cuối phim:** bắn từ hai mép vào, `lech=(-4.6, -1, .3)` và `(4.6, -1, .3)`, để giữa hình trống cho mặt và chữ.
- **Trước cao trào có một cú lặng** 1,5 giây: cận mặt một nhân vật nhỏ, không hành động.
- Cú kết: nhân vật chính ở gần máy, hai bạn phía sau hai bên, chữ sát đáy.

### Để khỏi rối mắt
- Mỗi lúc chỉ một chữ lớn. Cả phim 15 giây: nhiều nhất 1 tên phim, 3 chữ hô, 1 lần `cham_lai`, 2 lần `no`, 1 thứ bay khắp cảnh.
- Chữ: ghi góc bạn muốn, app tự dời hoặc thu nhỏ khi nó đè lên mặt nhân vật; hết chỗ mới in `CẢNH BÁO`. Chỉ dùng chữ, số, dấu câu; không dùng emoji (báo lỗi), muốn trái tim, ngôi sao thì gọi `bieu_tuong`.
- Đừng chồng hai pha hành động của cùng một xe: chờ pha trước xong (thêm 0,5 giây). Riêng `tang_toc` rồi `nhay` thì được.
- Lệnh `phanh`, `toc` chậm lại đặt lúc xe đang bay sẽ được dời tới lúc đáp. Gọi `cham_lai` trước `nhay` nếu muốn giây chạm đất tính đúng cả đoạn quay chậm.
- Hai xe cùng làn đuổi nhau: chỉ xe trước cần gọi `nhay`, xe sau tới dốc tự bay theo.
- `cham_lai` chỉ một lần, đúng khoảnh khắc nổ hoặc bay; đừng để lời nói rơi vào đoạn đó.
- Muốn thấy lửa của `tang_toc` và khói của `truot`, đặt máy chéo sau hoặc bên hông: `lech=(4.5, 6, 1.8)`.
- Đuổi nhau có `tang_toc` thì xe trước phải cách thêm `them x dai` mét, và máy quay đặt trước xe sau không được chui vào xe trước. App in `CẢNH BÁO` khi hai xe chạm nhau, quẹt dốc hoặc máy chui vào xe: phải sửa hết.
- Cảnh trò chuyện, tình cảm: giảm hành động, dùng biểu tượng, `mo_nen`, `p.mau_sac(t, 'am')`.
