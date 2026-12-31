# Hướng dẫn viết cảnh cho NTV Render Video Game

Bạn viết **một tệp** `du_an/<mã việc>/canh.py` có hàm `tao()` trả về một `Phim`, hoặc danh sách `Doan` khi phim qua nhiều nơi (mục 6b). App tự render. Người xem không rành kỹ thuật: họ cần một cảnh vui, rõ, đẹp ngay từ khung đầu.

## 0. Quy trình
1. Đọc `app/DAO_DIEN.md` (cách nghĩ của đạo diễn) rồi tệp này. Đủ để viết cảnh; chỉ mở `nguon/phim.py` khi thật sự cần.
2. Lập bảng phân cảnh, rồi viết `du_an/<mã việc>/canh.py` với bảng đó ở đầu tệp. Mỗi cú máy một dòng chú thích, đúng khuôn `# CÚ số | giây đầu-giây cuối | cỡ cảnh | máy làm gì | kể gì`. App đọc các dòng này để cho người dùng xem, nên cột cuối viết như kể chuyện, không dùng từ chuyên môn. Giây phải khớp `tu`, `den` của cú máy.
3. Chạy đúng lệnh `node app/xem_thu.mjs <mã việc> dai`: mỗi hàng một cú máy, ba ảnh lúc vào, lúc giữa, lúc ra. Muốn soi kỹ một khoảnh khắc thì `node app/xem_thu.mjs <mã việc> <giây>` ra một ảnh lớn. Lệnh thường mất dưới nửa phút, không ghép thêm lệnh khác. Máy báo không xem được nhiều cú thì dùng lệnh theo giây.
4. Đọc các dòng `CẢNH BÁO`, dùng Read mở `du_an/<mã việc>/xem_dai.png` (hoặc `xem_thu.png`), soi theo mục 9. Chỉ sửa và xem lại khi có lỗi thật, tối đa 3 lần.
5. Trả lời người dùng tối đa 4 câu tiếng Việt, không nhắc đến mã.

## 1. Khung bắt buộc

```python
from phim import Phim

# CÚ 1 | 0-3 | toàn cảnh | từ cao hạ xuống | Hổ chạy trong rừng
# CÚ 2 | 3-8 | cận mặt | tiến vào | Hổ cười chào cả nhà
def tao():
    p = Phim('rung', giay=8)                         # 'rung' hoặc 'pho'
    ho = p.them('ho', s=50, lan=-1.6, toc_do=12)
    ho.cam_xuc(0, 'cuoi')
    ho.noi(3.4, 'Chào cả nhà!')
    p.quay('cau_xuong', ho, tu=0)                    # từ trên cao hạ xuống
    p.quay('day_vao', ho, tu=3, co='can')            # tiến vào mặt
    return p
```

- `giay` phải đúng bằng độ dài được giao, nếu lệch app báo lỗi.
- Chỉ được import `Phim`, `Doan`, `Vector`, `CAM_XUC` từ `phim`, cùng `math` và `random`. App từ chối mọi import khác, `open`, `exec`, `eval`, `getattr` và thuộc tính bắt đầu bằng dấu gạch dưới.
- Chỉ viết `canh.py`. Không sửa `nguon/` và `app/`. Không gọi `p.xuat()`, `p.anh()`, `p.hoan_tat()`: app làm việc đó.
- Không dùng tên hàm, tên nhân vật hay tham số không có trong tài liệu này.
- Phim đi qua nhiều nơi, hoặc nhảy thời gian: chia thành nhiều đoạn (mục 6b). 24 hình mỗi giây. Tiếng động, nhạc, giọng đọc: mục 10.
- Mẫu chạy được nằm trong `app/mau/`: `ruot_duoi_rung.py`, `tro_chuyen_pho.py`, `cuoi_xe_noi.py`, `can_canh_noi.py`, `hanh_dong_pho.py` (15 giây nhiều hành động), `dua_xe_tet.py` (mẫu hay nhất cho phim 15 giây; mã `nv_`, `bc_` trong đó chỉ là ví dụ, thay bằng mã được giao hoặc nhân vật có sẵn), `rung_ra_pho.py` (hai bối cảnh, có chuyển cảnh), `nhieu_goc_may.py` (hành động, tám kiểu máy khác nhau), `co_am_thanh.py` (có tiếng động, nhạc, âm tự tạo). Đọc mẫu gần ý người dùng nhất rồi sửa theo.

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

Mỗi mã nhân vật chỉ dùng một lần trong một cảnh. Từ 1 đến 3 nhân vật là đẹp nhất; 4 chỉ khi người dùng đã chọn đủ 4.

### Đồ vật và hình ảnh của người dùng
Chỉ dùng mã `dv_...`, `ha_...` có trong lời nhắc; lời nhắc ghi sẵn cỡ. Không có mã nào thì không gọi hai hàm này.
```python
p.do_vat('dv_ab12cd', 194, 6)                          # bên trái đường, ở mét 194
p.do_vat('dv_ab12cd', -.5, 0, cao=3, theo=buyt)         # chở trên nóc xe buýt
giua = p.tam_anh('ha_ab12cd', 176, -8, 6)              # biển rộng 6 m bên phải đường
p.tam_anh('ha_ab12cd', 230, 0, 8)                      # băng rôn vắt qua đường
```
- `p.do_vat(ma, s, ngang, cao=0, co=1, xoay=0, theo=None)`: `s`, `ngang` tính như xe (âm là bên phải). Vật tự đứng trên mặt đất, `cao` là nâng thêm. `co` nhân với cỡ người dùng đã chỉnh, nên thường để 1. `xoay` tính bằng độ: 0 thì mặt trước quay theo chiều chạy (máy nhìn tới chỉ thấy lưng), 180 thì quay về phía xe đang tới và máy nhìn tới; quay vào đường thì -90 ở bên trái, 90 ở bên phải.
- `theo=nhân vật` gắn vật vào xe, nhún theo xe: `s` dương là lên phía mũi, `ngang` dương là bên trái, `cao` tính từ mặt đường nên chở trên nóc thì đặt bằng chiều cao của xe biết nói (bảng mục 3). Bốn xe thú không có nóc: món sẽ lơ lửng trên đầu thú, nên đặt bên đường hoặc cho xe biết nói chở.
- `p.tam_anh(ma, s, ngang, rong=4, cao=None, xoay=0)`: `rong` là mét, chiều cao tự theo ảnh, hai mặt đều đọc được. `ngang=0` thì thành băng rôn cao trên 6 m cho xe chui qua. Ảnh nền trong suốt (nhãn dán, logo) tự cắt theo hình, không có khung.
- Bên đường: `|ngang|` ít nhất bằng 5 cộng nửa bề ngang. Trên đường: chỉ đặt ở làn không có xe chạy qua, xe không tự tránh.
- Cả hai hàm trả về tọa độ giữa món, dùng làm `nhin` cho `p.may_dung` khi muốn quay cận.
- Máy đi trước nhìn ngược lại (`lech` có y âm) chỉ thấy vật ở **phía sau máy theo chiều chạy**: đặt món ở `s` nhỏ hơn vị trí máy lúc cần thấy nó.
- Cây nhỏ mọc trúng chỗ đặt thì tự ẩn. Dòng `CẢNH BÁO` nói xe đâm vào món, món cắm vào xe hoặc lấn vào nhà thì phải sửa.
- Tối đa 80 món trong một phim, đặt vài món rõ ràng vẫn đẹp hơn rải nhiều.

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
- Giọng đọc BẬT (lời nhắc ghi rõ): `noi()` phát ra tiếng nói thật bằng giọng riêng của từng nhân vật, miệng khớp theo tiếng, giá trị trả về là giây nói xong thật. Luôn đặt câu sau, nét mặt, cắt máy theo giá trị đó. Đọc thật không vừa chỗ thì app tự đọc nhanh hơn và in `CẢNH BÁO`: bớt chữ hoặc lùi câu sau cho hết cảnh báo.
- Giọng đọc TẮT: `noi()` chỉ làm miệng cử động.
- File tiếng người dùng đã thu, nằm cạnh `canh.py`: `nv.noi_theo_tieng(t, 'giong_1.wav')`, miệng khớp theo tiếng. Chỉ dùng file có ghi trong lời nhắc, và không gọi cả `noi` lẫn `noi_theo_tieng` cho cùng một câu.

## 6. Máy quay

Chọn cú theo **điều muốn kể**, app tự tính khoảng cách, ống kính, bố cục, độ trễ, tránh nhà cây và không che mặt. Không cần tính tọa độ.

```python
p.quay('day_vao', ho, tu=0)                       # bỏ den: quay tới cú sau
p.quay('hai_nguoi', [te, ho], tu=2.2)             # hai nhân vật cùng khung
p.quay('ngang_mat', te, co='can', tu=4)           # cỡ cảnh: 'dai_canh' 'toan' 'trung' 'can' 'dac_ta'
p.rung_may(6.3, manh=1)                           # rung mạnh rồi tắt dần: phanh gấp, suýt đâm
```

| Muốn kể | Kiểu | Ghi chú |
|---|---|---|
| đang ở đâu | `bay` (lượn từ trên cao ra trước mặt), `cau_xuong`, `cau_len`, `tren_cao` | cú mở, cú thở; cần từ 2 giây. `tren_cao` thêm `toi=` để giữ trọn hai xe; đặt ở cuối phim thì máy bay lên |
| tốc độ, đuổi nhau | `sat_banh`, `bam_ngang`, `bam_sau`, `vut_qua`, `vuot_dau`, `ne_xe` (xe lao vào máy, máy né), `gan_xe` | 1,3 đến 2 giây; `ne_xe`, `vuot_dau` cần từ 1,8 giây, ngắn hơn thì máy bị quất. Xe đổi làn: `hai_nguoi`, `vuot_dau`, `bam_sau` cho thấy vạch đường. Sau `vut_qua` là cú thấy mặt, đừng dùng `bam_sau` |
| người nói | `day_vao` (tiến vào mặt), `ngang_mat`, `cam_tay`, `gan_xe`, `nghieng` | luôn thấy mặt |
| ra oai, giới thiệu | `vong_quanh`, `nghieng` | `vong_quanh` cần 2,5 giây mới đủ vòng |
| giật mình, chợt nhận ra | `zoom_nhanh` (phóng to đột ngột), `chong_mat` (mặt giữ nguyên, nền giãn ra) | cả phim nhiều nhất 1 đến 2 lần. `zoom_nhanh` tự phóng ngay sau lúc mặt `ngac_nhien`, `so`, `rung_may` hoặc phanh trong cú: cắt sang trước lúc đó 0,1 đến 0,2 giây; muốn giờ khác thì `giay_phong=7.8` |
| hai nhân vật | `hai_nguoi`, `qua_vai` (vai `nv`, mặt `toi`), `lia_nhanh` (từ `nv` quất sang `toi`), `doi_net` | thêm `toi=`; `hai_nguoi` cần từ 1,5 giây, hai xe cách nhau dưới 15 m thì mới đọc được cả hai mặt; `qua_vai` cần `toi` ở **phía sau**, chạy ngang nhau thì app tự đổi sang cú thấy mặt `toi` |
| nhân vật đang nhìn gì | `goc_nhin` | thêm `toi=` là nhìn về người đó; chạy ngang nhau thì thành cú chính diện mặt `toi` |
| kết | `keo_ra`, `cau_len`, `day_vao`, `tren_cao` | cần từ 2 giây; app tự giữ yên khoảng 0,4 giây cuối |

Tham số thêm khi cần: `co=('toan', 'can')` là cỡ đầu và cỡ cuối; `ben='trai'` hoặc `'phai'` của xe; `manh` từ .3 (nhẹ) tới 1.5; `goc` (0 trước mặt, 90 ngang hông, 180 sau lưng); `cao` (độ nâng thêm); `tieu_cu`; `rung='cam_tay'`; `nghieng=6`; `_xe=True` để lấy mặt xe của thú cưỡi xe.

- Từ người dùng hay nói: "lia" là `lia_nhanh` hoặc `vut_qua`, "bay vòng" là `vong_quanh`, "flycam" là `bay`, "phóng to" là `zoom_nhanh`, "đi theo" là `bam_sau` hoặc `bam_ngang`.
- Cả phim đứng một phía của xe để hướng chạy không bị đảo: đừng đặt `ben` nếu không có lý do. Muốn sang phía kia thì xen `vong_quanh`, `ne_xe`, `tren_cao` hoặc `bam_sau`.
- Hai cú liền nhau quay cùng một người thì khác cỡ cảnh, hoặc khác `goc` ít nhất 30 (bạn không đặt `co`, `goc` thì app tự tránh). Cú mở phim nên quay nhân vật ở **phía sau** trong đoàn để thấy luôn người chạy trước.
- Nghĩ không ra chuỗi cú thì để dòng cuối `p.dao_dien('tu_dong')`: app tự cắt theo lời thoại, phanh, đổi làn, cảm xúc **đã đặt trước đó** và trả về các giây cắt máy. Bỏ trống thì theo kiểu quay người dùng chọn. Kiểu khác: `'kich_tinh'`, `'dien_anh'`, `'hai_nhanh'`, `'tro_chuyen'`. Tự chọn cú khoảnh khắc chính rồi giao phần còn lại cũng được: `p.quay('ne_xe', ho, tu=0, den=2); p.dao_dien(tu=2)`.
- `CẢNH BÁO` của máy quay ghi giây và cách sửa: thường chỉ cần đổi `kieu`, `ben` hoặc `goc`.

### Đặt máy bằng tọa độ
Chỉ dùng khi người dùng tả góc mà bảng trên không có. Trộn được với `p.quay`.

- `p.may_theo(nv, lech=(x, y, z), nhin=(x, y, z), tieu_cu=32, tu=0, den=None, lech2=None, rung=.012)`: máy gắn cứng theo nhân vật. Tọa độ tính theo xe: **y âm là phía trước mặt**, x dương là bên trái xe, z là chiều cao. `lech2` là vị trí lúc kết thúc, để máy trượt dần.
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
- Khung ngang 16:9: bề rộng thấy được ở khoảng cách d là `36 / tieu_cu x d`, bề cao là `20 / tieu_cu x d`. Khung dọc 9:16 thì ngược lại: rộng `20 / tieu_cu x d`, cao `36 / tieu_cu x d`; mỗi cú một nhân vật chính ở giữa, hai người thì trước sau. Khung vuông: cả hai đều `36 / tieu_cu x d`. Lời nhắc ghi phim dùng khung nào.
- Đáy khung là chỗ của phụ đề: để trống khoảng một phần sáu, khung dọc một phần năm. Xe cao 4 m nên chiếm 60 đến 75% chiều cao: ở tiêu cự 32 cần d khoảng 9 đến 10 m.
- Xe thú rộng và dài: đặt máy gần hơn 6 m tính từ tâm xe là cắt mất bánh hoặc chui vào đầu xe. Mũi xe buýt nằm ở `y=-3.5`, mõm Sấu ở `y=-3.4`.
- Máy cao ngang mắt nhân vật: xe thú 2 đến 2,6 m, xe nhỏ 0,9 đến 1,4 m. Máy thấp làm nhân vật oai, máy cao làm nhân vật nhỏ bé. Không để z dưới 0,4.
- `lech` x trong khoảng -6 đến 6 cộng `lan` để máy không đâm vào cây, nhà.
- Mặt luôn quay về máy khi đang nói. Không quay từ sau lưng xe khi có lời thoại.
- **Xe đi trước có thể chắn máy.** Máy ở `y=-8` nằm trước xe 8 m; nếu xe kia ở cách 10 đến 13 m cùng làn, đuôi nó có thể lọt vào ống kính. Giữ x của `lech` từ 4 trở lên, hoặc quay qua phía làn trống.

**Phim từ 6 giây trở lên phải có pha hành động và hiệu ứng: đọc mục 11 trước khi viết.** Phim chỉ có xe chạy đều và nói chuyện trông rất đơn sơ.

## 6b. Chuyển cảnh và phim nhiều đoạn

**Cắt thẳng là mặc định.** Trong một hành động liền mạch (đuổi nhau, đối đáp) luôn cắt thẳng. Hiệu ứng chỉ dùng khi có điều gì đổi: đổi chỗ, qua thời gian, đổi không khí, mở phim, kết phim. Phim dưới 10 giây dùng 1 đến 3 lần là đủ; hai hiệu ứng liền nhau thì chọn hai kiểu cùng nhóm.

| Ý muốn | Kiểu | Ghi chú |
|---|---|---|
| Đang trong một hành động | không ghi gì | cắt thẳng |
| Sang nơi khác, vui | `'son'` (vệt sơn), `'soc'` (sọc màu), `'sao'` | màu tự hợp với bối cảnh sắp tới |
| Sang nơi khác, êm | `'hoa'` (hòa mờ), `'quet'` (quét) | |
| Một lúc sau, hôm sau | `'hoa'`, dài hơn thì `'den'` | là một `Doan` mới, kể cả cùng bối cảnh |
| Cùng lúc ở chỗ khác | `'quet'` | như lật trang truyện |
| Nhanh, gấp, bất ngờ | `'lia'` (lia nhòe) | cũng cứu được chỗ xe đổi hướng chạy |
| Hồi hộp, lắng xuống | `'den'` | |
| Chói lóa, nhớ lại, bừng tỉnh | `'trang'` | |
| Hài, chốt trò đùa | `'tron'` (vòng tròn khép vào mặt nhân vật) | |
| Mở phim | `p.chuyen(0, 'den')`, `'tron'`, `'son'` | tùy ý, không bắt buộc |
| Kết phim | `p.chuyen(giay, 'tron')` hoặc `'den'` | lời cuối phải xong trước đó |

`p.chuyen(t, kieu, trong=None, mau=None, huong='trai', tam=None)`
- `t` là đúng giây cắt máy (`tu` của một cú), 0 là mở phim, `giay` là kết phim.
- `trong` là số giây của hiệu ứng, 0,2 đến 2. Bỏ trống thì máy chọn độ dài hợp với kiểu (0,5 đến 1 giây). Hiệu ứng nằm đều hai bên chỗ cắt, không làm phim dài thêm.
- `mau='#ff7043'` đổi màu chính. `huong`: `'trai'`, `'phai'`, `'len'`, `'xuong'` cho `quet`, `lia`, `soc`, `son`. `tam=nhan_vat` cho `tron`, `sao`; bỏ trống thì máy nhắm vào mặt nhân vật chính lúc lỗ nhỏ nhất: người máy đang theo, không thì người to và gần giữa hình nhất. Lỗ tự nới cho vừa cả mắt lẫn miệng, nên cận mặt quá thì lỗ gần bằng cả hình: muốn thấy rõ vòng tròn thì dùng cỡ toàn thân.
- Không để ai nói trong lúc hiệu ứng che hình: lời nói cách chỗ chuyển nửa giây.

### Nhiều đoạn
Mỗi đoạn là một nơi hoặc một thời điểm, có giờ riêng bắt đầu từ 0. `tao()` trả về danh sách `Doan`:

```python
from phim import Phim, Doan

def tao():
    return [Doan('rung', 4, trong_rung), Doan('pho', 4, ra_pho, vao='son')]

def trong_rung(p):                       # p đã mở sẵn đúng bối cảnh, dài 4 giây
    ho = p.them('ho', s=50, lan=-1.6, toc_do=12)
    ho.noi(.5, 'Ra phố chơi thôi!')
    p.may_theo(ho, lech=(4.2, -8.2, 2.1), nhin=(0, -.6, 1.9), tieu_cu=32)

def ra_pho(p):
    ho = p.them('ho', s=30, lan=-1.6, toc_do=6)
    p.may_theo(ho, lech=(4.2, -8.2, 2.1), nhin=(0, -.6, 1.9), tieu_cu=32)
    p.chuyen(4, 'tron')                  # kết phim, tính theo giờ của đoạn cuối
```

- `Doan(boi_canh, giay, ham, vao=None, trong=None, mau=None, huong=None)`. `vao` là hiệu ứng bước vào đoạn; bỏ trống là cắt thẳng; ở đoạn đầu tiên thì `vao` là hiệu ứng mở phim. Các `giay` cộng lại phải đúng độ dài được giao; dùng số tròn nửa giây.
- Trong hàm của đoạn dùng `p` như bình thường (`them`, `may_theo`, `chuyen`...), không tạo `Phim` mới, không cần `return`. Nhân vật phải `them` lại ở mỗi đoạn, và có thể ở vị trí khác hẳn.
- Hiệu ứng giữa hai đoạn chỉ ghi ở `vao`, không gọi `p.chuyen` ở đầu hay cuối đoạn giữa.
- `tu`, `den`, `noi`, `chuyen` trong hàm tính theo giờ của đoạn, không phải giờ của cả phim: cú đầu của đoạn nào cũng `tu=0`.
- Mỗi đoạn dài ít nhất 2,5 giây, tối đa 3 đoạn: mỗi đoạn thêm một lần dựng. Người dùng chọn nhiều nơi mà phim ngắn thì chia đều, vẫn đủ các nơi. `node app/xem_thu.mjs` nhận giây của cả phim, ví dụ giây 5 ở phim trên là giây 1 của đoạn phố.
- Giữ cho người xem nhận ra: cùng nhân vật, cùng chiều chạy trên màn hình (cùng dấu x của `lech`) ở hai bên chỗ chuyển.

### Cắt máy cho mượt
Máy tự soi và in `CẢNH BÁO` khi: cú quá ngắn; hai cú nối nhau gần giống nhau; xe đang chạy sang trái bỗng chạy sang phải; nhân vật bị che hoặc ở ngoài hình lúc mở cú; cắt giữa câu nói. Gặp cảnh báo nào thì sửa đúng chỗ đó. Tự tránh trước:
- Hai cú liền nhau về cùng một nhân vật: lệch góc trên 30 độ, hoặc đổi hẳn cỡ (toàn thân sang cận mặt).
- Cả đoạn rượt đuổi giữ máy một bên: cùng dấu x của `lech`.
- Cú có `lech2` phải ghi `den` bằng `tu` của cú sau để máy dừng êm trước khi cắt.

## 7. Từ ý tưởng mơ hồ tới kịch bản

Người dùng thường chỉ nói "làm phim hổ đuổi nhau vui vui". Không hỏi lại được: tự chọn rồi kể lại lựa chọn trong một câu.

1. Rút ra: ai, ở đâu, muốn gì, điều gì cản, kết thúc vui thế nào. Thiếu thì tự điền: rừng cho rượt đuổi, phố cho trò chuyện, 2 nhân vật.
2. Chia nhịp, mỗi nhịp 2 đến 3,5 giây và một cú máy:

| Nhịp | Nội dung | Máy |
|---|---|---|
| Mở | thấy ai, ở đâu, chuyện gì | `bay`, `cau_xuong`, `sat_banh` |
| Đẩy | nhân vật kia phản ứng, đáp lời | `day_vao`, `ngang_mat`, `qua_vai` |
| Bất ngờ | một pha hành động ở mục 11 | `ne_xe`, `zoom_nhanh`, `vut_qua` |
| Kết | mặt cười, câu chốt, giữ 0,8 giây sau câu cuối | `day_vao`, `keo_ra` |

3. Mỗi nhịp có một thay đổi cảm xúc. Cảm xúc đổi **trước** lời nói 0,2 đến 0,4 giây.
4. Cắt cảnh khi câu nói đã xong hoặc ngay trước phản ứng, không cắt giữa tiếng. Cú máy ngắn nhất 1,5 giây.
5. Cộng thời lượng lời thoại, câu cuối phải xong trước khi hết phim ít nhất 0,8 giây; thiếu chỗ thì bớt câu tự nghĩ, tăng nhẹ `toc`.

Ví dụ: "hổ với xe bọ đua nhau" thành: (0-3) Hổ đuổi sát, giận, "Đứng lại! Trả bánh cho ta!"; (3-6) Đom Đóm cười gian, "Đuổi kịp thì trả!", lách sang trái; (6-9) Đom Đóm bứt đi, Hổ ngơ ngác "Ơ, nhanh thế!". Mã đầy đủ ở `app/mau/ruot_duoi_rung.py`.

Độ dài luôn theo số giây được giao (2 đến 30). Dưới 5 giây thì 1 hoặc 2 cú máy, một câu nói. Truyện dài hơn thì làm đoạn hay nhất và đề nghị làm tiếp phần sau.

## 8. Khi người dùng xin thứ app chưa có

Nói thật trong một câu, làm ngay bản gần nhất. Không tự dựng mô hình bằng `bpy`. Nhân vật hay bối cảnh chưa có thì nhắc người dùng tạo ở mục Kho tài nguyên rồi làm lại. Đồ vật, biển, ảnh chưa có thì nhắc người dùng bấm Thêm từ máy trong Kho tài nguyên.

| Xin | Làm thay |
|---|---|
| người, con vật khác | thú hoặc xe có tính cách gần nhất |
| nhân vật của phim, game, đồ chơi | nhân vật gốc của ta, nói rõ (mục 2) |
| tuyết, ban đêm, hoàng hôn, sa mạc, xứ kẹo | có mã `bc_...` được giao thì dùng ngay; chưa có thì quay ở rừng hoặc phố và nhắc người dùng tạo ở mục Tự tạo, Bối cảnh |
| biển, vũ trụ, mưa | trảng nắng ở rừng (`s` khoảng 170) hoặc phố; nói bối cảnh này chưa có |
| đâm xe, lật xe, cháy thật | nổ kiểu hoạt hình (`'no'`), phanh cháy lốp, nhảy dốc, giật mình; xe không hỏng, không ai đau |
| cầm đồ vật, đi bộ | kể bằng lời thoại và ánh mắt; bắt tay thì dùng `cham_ve` |
| đồ vật tự lăn, bay, biến hình | đồ vật chỉ đứng yên hoặc đi theo xe |
| chạy ngược chiều, lùi, quay đầu, rẽ ở ngã tư | rượt cùng chiều, vượt, đứng yên; lời thoại nói chỗ rẽ |
| phụ đề, logo, màn mở đầu, màn kết | app tự ghép theo lựa chọn của người dùng trên màn hình; phụ đề lấy đúng chữ trong `noi()` |
| lồng tiếng | bật Giọng đọc trong app, hoặc đưa file tiếng để dùng `noi_theo_tieng` |
| bài hát, giọng người có thật, nhạc phim nổi tiếng | nhạc app tự soạn cùng không khí, giọng nhân vật của app, nói rõ một câu |
| chữ khác trên màn hình | dùng `p.chu` ở mục 11 |
| bạo lực, dọa trẻ em, xúc phạm | từ chối nhẹ nhàng, gợi ý bản vui |

## 9. Kiểm tra trước khi giao

`node app/xem_thu.mjs <mã việc> dai` tạo `xem_dai.png` với mọi cú máy. Mở ảnh ra nhìn từng hàng:
- [ ] Hai hàng liền nhau khác hẳn cỡ cảnh hoặc góc, không có hàng nào ba ảnh giống hệt nhau quá 3 giây
- [ ] Nhìn riêng dải ảnh vẫn hiểu câu chuyện
- [ ] Thấy trọn mặt, không cụt tai, không cụt bánh ở cú toàn thân
- [ ] Không có xe khác, cây, cột chắn trước nhân vật
- [ ] Xe không chồng lên nhau, không ra ngoài lề
- [ ] Đúng người đang nói đang ở trong hình, miệng mở
- [ ] Mắt nhìn đúng hướng, biểu cảm khớp lời
- [ ] Nhân vật chiếm từ một phần ba khung hình trở lên
- [ ] Món người dùng chọn (đồ vật, hình ảnh) thấy rõ, đứng trên mặt đất, không chắn mặt nhân vật
- [ ] Không có dòng `CẢNH BÁO` (hết đường, ra ngoài làn, đâm vào đồ vật, người nói không trong hình, nói chồng, cú máy quá dài)

Và đọc lại mã:
- [ ] `giay` đúng bằng độ dài được giao, `tao()` có `return p` hoặc trả về danh sách `Doan`, đúng nhân vật, đúng bối cảnh, đúng từng chữ lời thoại
- [ ] Trong mỗi đoạn: cú máy đầu `tu=0`, các cú nối liền nhau, cú cuối `den` bằng `giay` của đoạn
- [ ] Đổi nơi hoặc nhảy thời gian thì là `Doan` riêng, có `vao` hợp ý; trong một hành động thì cắt thẳng
- [ ] Không ai nói chồng; câu cuối xong trước khi hết phim 0,8 giây
- [ ] Các xe giữ khoảng cách an toàn ở mọi mốc
- [ ] Có đủ từng âm người dùng xin, đúng giây việc đó xảy ra, không thừa âm nào (mục 10)
- [ ] Không có nhân vật, thương hiệu của người khác
- [ ] Đủ pha hành động, hiệu ứng theo mục 11, chữ không che mặt người đang nói

Hình sai thì đổi `kieu`, `co`, `goc` của `p.quay`; với `may_theo` thì sửa `lech` trước, `tieu_cu` sau. Sửa tối đa ba vòng rồi giao bản tốt nhất, nói thật chỗ chưa ưng.

Khi người dùng xin sửa ("cho hổ cười to hơn", "chậm lại"), chỉ sửa đúng chỗ đó và giữ nguyên phần còn lại.

Câu trả lời cuối cho người dùng: tối đa 4 câu kể nội dung phim, thời lượng, và điều app chưa làm được nếu có.

## 10. Âm thanh

Chia hai trường hợp:
1. **Lời kể gọi tên một âm trong kho** (lời nhắc liệt kê tên và mã `am_...`): dùng đúng mã đó.
2. **Lời kể xin một tiếng khác** ("kèm tiếng ô tô, bíp còi, tiếng nổ"): tự làm ngay, không hỏi lại. Có trong bảng dưới thì gọi tên; không có mới `tao_am`.

### Lệnh
- `p.am(ten, t, to=1, dai=None, toc=1, nv=None)`: một tiếng bắt đầu đúng giây `t`. `nv=ho`: tiếng phát ra từ Hổ, tự to nhỏ và lệch trái phải theo máy quay. `dai`: chỉ kêu ngần ấy giây. `toc` trên 1 là nhanh và cao hơn. `to`: khẽ .4, thường 1, rất to 1.4.
- `p.nen(ten, tu=0, den=None, to=.35, nv=None, theo_toc=False)`: tiếng nền lặp liền mạch.
- `p.nhac(ten, tu=0, den=None, to=.3)`: nhạc nền, tự nhỏ lại khi có người nói.
- `p.tu_dong(dong_co=True, phanh=True, vut=True, nen=True)`: app tự làm tiếng theo hình: động cơ rú theo tốc độ, két khi phanh gấp, vụt khi xe lướt qua máy, nền rừng hoặc phố. Chỉ ghi thứ muốn bật hay tắt, thứ không ghi giữ như app đang đặt; `p.tu_dong(False)` tắt hết.
- `p.tao_am(ten, cong_thuc)`: tạo âm mới, đặt trước dòng dùng nó. `ten` chỉ gồm chữ thường không dấu, số, gạch dưới.

App tự cân to nhỏ, chống vỡ tiếng, nối êm khi cắt máy. Tiếng nổ, va chạm, sấm có sẵn đã tự nổi lên trên nhạc. Không cần chỉnh `to` chỉ vì có nhiều âm.

### Tên có sẵn
| Dùng cho | Tên |
|---|---|
| Còi | `coi_xe` `coi_tai` `coi_vui` `coi_cap_cuu` `coi_tau` `coi_tau_thuy` `chuong_xe_dap` |
| Xe | `dong_co` `dong_co_to` `xe_may` `no_may` `tang_toc` `phanh_gap` `phanh_hoi` `vut_qua` `xi_nhan` |
| Ngộ nghĩnh | `boing` `lo_xo` `pop` `nhay` `roi` `vut` `truot_len` `truot_xuong` `chong_mat` `coc_dau` |
| Va chạm, nổ | `tieng_no` `bum_khoi` `va_cham` `loang_xoang` `kinh_vo` `sam` |
| Trò chơi | `nhat_xu` `nang_cap` `phep_thuat` `dung` `sai` `trong_don` `ta_da` |
| Đời thường | `nuoc_ban` `giot_nuoc` `buoc_chan` `go_cua` `chuong` `chuong_cua` `dien_thoai` `dong_ho` `cua_ket` |
| Người, đám đông | `vo_tay` `reo_ho` `cuoi` `ngay` `hit_ha` |
| Con vật | `ho_gam` `gau_gam` `meo_keu` `cho_sua` `bo_keu` `vit_keu` `ga_gay` `ech_keu` `chuot_chit` `voi_keu` `chim_hot` |
| Lạ | `robot_noi` `dia_bay` `tia_nang_luong` `lua_chay` |
| Nền, dùng `p.nen` | `rung_chim` `suoi` `mua` `mua_giong` `gio` `pho_xa` `dem_de` `bien` `le_hoi` `cho_dong` `nong_trai` `hang_dong` `trong_xe` `san_van_dong` |
| Nhạc, dùng `p.nhac` | `nhac_vui` `nhac_ruot_duoi` `nhac_hoi_hop` `nhac_diu_dang` `nhac_buon` `nhac_chien_thang` `nhac_bi_an` `nhac_le_hoi` `nhac_hai_huoc` `nhac_phieu_luu` `nhac_hu_ngu` |

### Đặt đúng giây
| Người dùng xin | Viết |
|---|---|
| tiếng xe chạy, động cơ, xe rú ga | `p.tu_dong(dong_co=True)`; chỉ một xe thì `p.nen('dong_co', nv=ho)`, tiếng máy tự lên xuống theo `toc()` |
| âm động cơ trong kho | `p.nen('am_...', nv=ho, theo_toc=True)` |
| phanh két | `p.tu_dong(phanh=True)`, và xe phải giảm tốc thật nhanh: `ho.toc(3, 14); ho.toc(3.8, 0)` |
| xe vụt qua | `p.tu_dong(vut=True)` và một cú `may_dung` cạnh đường |
| bíp còi | `p.am('coi_xe', 2, nv=lam)`; nhân vật kia giật mình sau đó .2 giây |
| nổ | `p.am('tieng_no', 3)`, cùng giây 3: mặt `so`, `nhun` nảy lên |
| gầm, gừ | `p.am('ho_gam', 1, nv=ho)` cùng `ho.dat(1, ham=0); ho.dat(1.3, ham=.9); ho.dat(2.6, ham=0)` |

### Tạo âm mới
`{'loai': 'tu_do', 'gia_tri': {'dai': giây, 'vang': 0..1, 'lap': False, 'lop': [1 đến 12 lớp]}}`. Mỗi lớp chỉ ghi trường cần:
- `song`: `sin` `tam_giac` `vuong` `rang_cua` (gắt dần), `on_trang` `on_hong` `on_nau` (xì tới ầm), `fm` (kim loại), `chuong` (gõ vang), `day` (dây gảy), `giong` (giọng thú, thêm `am_tiet`), `co_san` (lấy âm trong bảng, thêm `co_san='ten'`).
- `bat_dau`, `dai` (giây), `tan_so` (Hz), `to` (0..1), `tat` (giây tắt dần: .05 cụt, .5 ngân), `vao`, `ra`.
- `tan_so`, `to`, `loc_hz` nhận đường thay đổi `[[0, 300], [1, 900]]`, vị trí 0..1 trong lớp.
- `loc` (`thap` `cao` `dai`) kèm `loc_hz`; `lap`, `cach` để lặp; `nhay_nhanh`, `nhay_sau` để rung.

```python
p.tao_am('may_bom', {'loai': 'tu_do', 'gia_tri': {'dai': 2, 'lop': [
    {'song': 'rang_cua', 'tan_so': 70, 'nhay_nhanh': 9, 'nhay_sau': .8, 'loc': 'thap', 'loc_hz': 600},
    {'song': 'on_nau', 'to': .4, 'nhay_nhanh': 9, 'nhay_sau': .9}]}})
p.am('may_bom', 2.5)
```
Va đập = một lớp ồn rất ngắn cộng `chuong` hoặc `sin` trầm có `tat`. Gió, nước = lớp ồn có `loc_hz` là đường. Chỉ đổi cao thấp, nhanh chậm của âm có sẵn: `{'loai': 'tieng_dong', 'gia_tri': {'kieu': 'coi_xe', 'cao': -5, 'nhanh': .8}}`. Cần hơn thì đọc trường `huong_dan` của loại `tu_do` trong `nguon/tuy_chon_am.json`.

### Không lạm dụng
- Người dùng xin âm nào thì phải có âm đó. Không xin và Tiếng tự động đang tắt: không tự thêm gì.
- Tiếng tự động đang bật: đừng đặt lại động cơ, phanh, vụt, nền. Tối đa thêm 1 bản nhạc và 2 đến 4 tiếng điểm cho cả phim 10 giây.
- Mỗi tiếng phải có việc xảy ra trong hình, hoặc nhân vật phản ứng với nó. Mỗi lúc chỉ một tiếng nổi bật.
- Không đặt tiếng to trùng lúc đang nói: đặt trước câu hoặc ngay sau câu.
- Một bản nhạc, một tiếng nền cho cả phim. Kết vui thì `ta_da` hoặc `nhac_chien_thang`, không dùng cả hai.
- Bạn không nghe được phim: báo người dùng đã đặt tiếng gì, ở lúc nào, để họ tự nghe.

## 11. Pha hành động và hiệu ứng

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
| `p.cham_lai(t, dai=.8, toc=.35)` | quay chậm khoảnh khắc đắt nhất. Xe, khói, đổi làn chậm lại; lời nói và máy quay thì không |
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
