# Hướng dẫn viết cảnh cho NTV Render Video Game

Bạn viết **một tệp** `du_an/<mã việc>/canh.py` có hàm `tao()` trả về một `Phim`. App tự render. Người xem không rành kỹ thuật: họ cần một cảnh vui, rõ, đẹp ngay từ khung đầu.

## Quy trình
1. Đọc tệp này. Đủ để viết cảnh; chỉ mở `nguon/phim.py` khi thật sự cần.
2. Viết `du_an/<mã việc>/canh.py`.
3. Chạy đúng lệnh `node app/xem_thu.mjs <mã việc> <giây>`, chọn giây có khoảnh khắc quan trọng nhất. Lệnh mất từ nửa phút đến vài phút, không ghép thêm lệnh khác.
4. Đọc các dòng `CẢNH BÁO`, dùng Read mở `du_an/<mã việc>/xem_thu.png`, soi theo danh sách tự kiểm tra. Chỉ sửa và xem lại khi có lỗi thật, tối đa 3 lần.
5. Trả lời người dùng tối đa 4 câu tiếng Việt, không nhắc đến mã.

Không gọi `p.xuat()`, `p.anh()`, `p.hoan_tat()`. Chỉ được import `Phim`, `Vector`, `CAM_XUC` từ `phim`, cùng `math` và `random`. App từ chối mọi import khác, `open`, `exec` và thuộc tính bắt đầu bằng dấu gạch dưới.

## Phong cách
Hoạt hình **game 3D tươi sáng**: trời xanh, nắng trưa, bóng gọn, màu sạch, khối to dễ đọc. Không tả thực, không sương mù, không bẩn. Diễn xuất phóng đại, nhịp nhanh, có một ý hài rõ ràng. Máu me hay nội dung người lớn thì đổi thành trò đùa vui.

**Chỉ dùng nhân vật và bối cảnh trong kho này.** Người dùng nhắc nhân vật, xe, phim, game có bản quyền hoặc người thật thì chọn nhân vật trong kho hợp tính cách nhất, không gọi tên hay bắt chước nhân vật kia, và nói rõ trong câu trả lời: "App chỉ dùng nhân vật gốc, nên tôi dùng Hổ Vằn Lửa thay cho ...". Đồ vật, địa điểm hay hành động mà kho không có (nhảy xuống xe, mưa, máy bay) cũng làm vậy: diễn bằng thứ đang có và nói rõ đã đổi gì.

## Kho nhân vật
Thú, mỗi con có sẵn xe bánh lớn của mình (dài khoảng 4,5 m):

| Mã | Tên | Tính cách, cách diễn |
|---|---|---|
| `ho` | Hổ Vằn Lửa | Kiêu, thích thể hiện, giọng to. `nham_hiem`, `cuoi`; nói `luc=1` |
| `soi` | Sói Khói | Ranh mãnh, hay liếc và cười đểu. `nham_hiem`, `nhin_x` đảo nhanh |
| `te` | Tê Đá Tảng | Chậm mà chắc, dễ nổi nóng, thật thà. `gian`, `thuong`; nói chậm `toc=3.6` |
| `sau` | Sấu Đầm Lầy | Lì lợm, rình rập, ít nói. `nham_mat=.35`, rồi há hàm thật to |

Xe biết nói (có mặt, đi một mình được):

| Mã | Tên | Dài | Tính cách |
|---|---|---|---|
| `dom_dom` | Đom Đóm | 2,35 m | Xe bọ tí hon dũng cảm, hay ngạc nhiên |
| `lam_lam` | Lam Lam | 3,5 m | Xe lam hay chuyện, nói nhanh `toc=5.4` |
| `bac_buyt` | Bác Buýt | 6,6 m | Buýt già hiền hậu có ria mép, nói chậm `toc=3.8` |
| `cuu_hoa` | Lửa Nhỏ | 6,3 m | Cứu hỏa hăng hái, luôn vội |
| `ben_ut` | Bến Út | 5,7 m | Xe ben cau có, có nút `ben` 0..1 để nâng thùng |
| `gio` | Gió | 4,2 m | Xe mui trần điệu đà, thích khoe tốc độ |

Mỗi mã chỉ dùng **một lần** trong một cảnh. Từ 1 đến 3 nhân vật là đẹp nhất, nhiều nhất 4.

## Bối cảnh
- `'rung'`: đường nhựa hai làn qua rừng, dùng được từ mét 5 đến 595. 0–150 rừng rậm; 150–260 trảng nắng nhìn xuống thung lũng; 270–370 rừng; 383 cầu gỗ qua suối; 470–550 khúc cua vách đá.
- `'pho'`: phố Việt Nam nhà ống, dây điện, tòa kính; dùng được từ mét 5 đến **220**. Ngã tư ở mét 90.

Kiểm tra trước: `s + tốc độ × số giây` phải nằm trong đoạn đường đó. Ở phố, cảnh 15 giây nên chạy dưới 13 m/s.

## Hệ trục
Mét, Z lên. Xe chạy về **-Y** của chính nó, nên trước mặt xe là Y âm. +X là **bên trái** xe (bên phải khung hình khi máy đứng trước nhìn lại). Làn đường: `lan` dương là làn trái, âm là làn phải, luôn trong khoảng -3..3. Đường Việt Nam đi bên phải: chạy bình thường `lan=-1.8`, vượt thì sang `1.8`.

## Các hàm
```python
from phim import Phim, Vector

p = Phim('rung', giay=8)                       # giay phải đúng bằng độ dài được giao

ho = p.them('ho', s=40, lan=-1.8, toc_do=14)   # thú trên xe bánh lớn. s: mét xuất phát, toc_do: m/s
bu = p.them('bac_buyt', s=52, lan=1.8, toc_do=11)      # xe biết nói
sc = p.them(('soi', 'cuu_hoa'), s=70, lan=-1.8)        # sói ngồi trên xe cứu hỏa
```
Xe dẫn trước có `s` lớn hơn. Hai xe cùng làn cách nhau ít nhất 9 m tính từ tâm (xe dài thì 11 m). 14 m/s là nhanh, 6 m/s là dạo chơi, 0 là đứng yên.

**Chuyển động**
```python
ho.toc(2, 14); ho.toc(3, 22)        # từ giây 2 đến 3 tăng từ 14 lên 22 m/s
ho.doi_lan(2, -1.8); ho.doi_lan(3.2, 1.8)   # đổi làn trong khoảng giây 2 đến 3.2
```
Tốc độ và làn nội suy thẳng giữa các mốc. **Luôn đặt mốc bắt đầu đổi**, nếu không xe đổi dần từ giây 0. Đổi làn mất ít nhất 1 giây. Bánh quay, đánh lái, nhún, nghiêng, chúi mũi khi phanh đều tự động; đừng đặt `quang_duong lai nhun nghieng chui`.

**Diễn xuất** (gọi theo đúng thứ tự thời gian cho từng nhân vật)
```python
ho.cam_xuc(0, 'nham_hiem')          # thuong cuoi nham_hiem gian buon ngac_nhien so ngu
ho.cam_xuc(3, 'ngac_nhien', trong=.15)      # trong: số giây chuyển nét mặt
ho.chop(1.2)                        # chớp mắt
xong = ho.noi(1.5, 'Đường này là của ta!')  # khớp miệng, trả về giây nói xong
xong = ho.noi(1.5, 'Chậm thôi…', toc=3.6, luc=.7)   # toc: tiếng mỗi giây, luc: độ há miệng
xong = ho.noi_theo_tieng(1.5, 'giong_1.wav')        # khớp theo giọng thu sẵn và đưa tiếng vào phim
```
Khi thú ngồi trên xe biết nói, lệnh mặc định điều khiển mặt **thú**; thêm `_xe=True` để điều khiển mặt **xe**: `sc.noi(3, 'Bám chắc nhé!', _xe=True)`, `sc.cam_xuc(0, 'cuoi', _xe=True)`. Bốn xe bánh lớn của thú không có mặt, không dùng `_xe=True`.

`noi()` chỉ cử động miệng, không tạo ra tiếng. Phim chỉ có tiếng khi dùng `noi_theo_tieng`. Lời thoại 4,6 tiếng mỗi giây: đếm số tiếng để chắc câu nói kịp trước khi hết phim.

**Nút chi tiết** qua `dat(giây, nút=giá trị)`. Giá trị trượt dần giữa hai lần đặt, nên đặt cả lúc bắt đầu và lúc kết thúc.

| Nút | Khoảng | Ý nghĩa |
|---|---|---|
| `ham` | 0..1 | há hàm (gầm, cười to) |
| `cuoi` | -1..1 | mếu .. cười |
| `tron` | 0..1 | miệng chữ O, U |
| `nham_mat` | 0..1 | nhắm mắt |
| `may` | -1..1 | mày giận .. ngạc nhiên |
| `nhin_x` | -1..1 | liếc; dương là về +X, bên trái xe |
| `nhin_z` | -1..1 | nhìn xuống .. lên |
| `sang` | 0..1 | độ sáng mắt, đèn; trên .5 bật đèn rọi |
| `ben` | 0..1 | chỉ `ben_ut`: nâng thùng |

```python
ho.dat(4, ham=0); ho.dat(4.2, ham=1); ho.dat(5, ham=1); ho.dat(5.3, ham=0)   # gầm một giây
ho.dat(2, nhin_x=0); ho.dat(2.2, nhin_x=1); ho.dat(3.2, nhin_x=1); ho.dat(3.4, nhin_x=0)   # liếc sang trái
```

## Máy quay
`p.may_theo(nhân vật, lech, nhin, tieu_cu, tu, den, lech2)`: máy chạy cùng xe. `lech` là chỗ đặt máy, `nhin` là điểm nhìn, đều tính theo xe. `lech2` là chỗ máy trượt tới lúc hết đoạn.
`p.may_dung(vi_tri, nhin, tieu_cu, tu, den)`: máy đứng yên; `nhin` là nhân vật thì máy lia theo. Lấy chỗ đặt bằng `p.ven_duong(mét, ngang, cao)`.

Mỗi lần gọi là một cú máy, bắt đầu ở giây `tu`. Phải có một máy với `tu=0`. Luôn ghi `tu` và `den`; các đoạn nối liền nhau. Mỗi cú 2 đến 4 giây; phim dưới 5 giây dùng 1 hoặc 2 cú.

Công thức đã thử, thú trên xe bánh lớn (cao khoảng 3 m):

| Cú máy | Lệnh |
|---|---|
| Chân dung chạy, dùng nhiều nhất | `p.may_theo(ho, lech=(3.5, -7, 1.8), nhin=(0, -.3, 1.9), tieu_cu=32)` |
| Cận mặt lúc nói | `p.may_theo(ho, lech=(1.7, -6.4, 2.5), nhin=(0, -1, 2.3), tieu_cu=38)` |
| Đẩy máy vào mặt | thêm `lech2=(2, -5, 2.3)` vào cú chân dung |
| Thấp sát đường, oai | `p.may_theo(ho, lech=(2.6, -6.5, .6), nhin=(0, 0, 2), tieu_cu=26)` |
| Ngang hông, thấy tốc độ | `p.may_theo(ho, lech=(8.5, -1.5, 1.7), nhin=(0, -.5, 1.6), tieu_cu=32)` |
| Vụt qua máy | `p.may_dung(p.ven_duong(q, 5.2, 1.1), ho, tieu_cu=28)`, `q` là mét xe tới ở giữa đoạn |
| Hai xe nối đuôi | theo xe **trước**, `lech=(4.2, -9, 2.6), nhin=(0, 4, 1.6), tieu_cu=28` |
| Hai xe song song (làn -1.8 và 1.8) | theo xe làn -1.8, `lech=(1.8, -11, 2.4), nhin=(1.8, 0, 1.7), tieu_cu=30` |

Thú ngồi trong thùng `ben_ut` bị buồng lái che gần hết mặt khi nhìn từ trước. Tự chọn thì đừng ghép cặp này; người dùng yêu cầu thì đặt máy cao bên hông, `lech=(7, -4, 4.6), nhin=(0, .8, 2.4)`, và để Bến Út nói là chính. Thú ngồi trong `gio` bị kính chắn gió che một phần miệng: đặt máy cao hơn, `lech=(2.8, -6, 3)`.

Điều chỉnh theo cỡ xe:

| Nhân vật | Chân dung |
|---|---|
| `dom_dom` | `lech=(1.6, -3.8, 1.1), nhin=(0, -.2, .8)` |
| `lam_lam`, `gio` | `lech=(2.8, -6.2, 1.5), nhin=(0, -.5, 1)` |
| `bac_buyt`, `cuu_hoa`, `ben_ut` | `lech=(3.4, -8, 2.2), nhin=(0, -1.2, 1.6)` |
| Thú ngồi trên xe nhỏ | `lech=(3, -7, 2), nhin=(0, -.2, 1.5)` |
| Thú ngồi trên xe to | `lech=(4.2, -10.5, 3.2), nhin=(0, -.8, 2.4)` |

Ở `'rung'`, giữ máy trong khoảng |ngang| dưới 5,5 m so với tim đường; ở `'pho'`, dưới 9 m. Xa hơn là vào cây, vào nhà. Nhân vật ở làn -1.8 mà `lech` x = 8.5 thì máy ở ngang 6,7: cú ngang hông trong rừng nên lấy `lech` x = 6.5 và `tieu_cu=24`. Khúc cua gắt thì máy đặt trước xa dễ lệch, để `lech` y không quá -9.

## Cách dựng một cảnh hay
- Khung đầu phải có nhân vật rõ mặt, không mở bằng đường trống.
- Một câu chuyện nhỏ: giới thiệu, sự cố, phản ứng. Cú cuối là nét mặt buồn cười.
- Ai nói thì máy nhìn người đó, cận hơn cú trước. Người nghe vẫn phải có phản ứng: chớp mắt, liếc, đổi nét mặt.
- Hai nhân vật nói chuyện khi chạy cùng tốc độ thì cho liếc về phía nhau bằng `nhin_x`.
- Cho mỗi nhân vật chớp mắt mỗi 2 đến 3 giây.

## Danh sách tự kiểm tra
- [ ] `giay` đúng bằng độ dài được giao, `tao()` có `return p`.
- [ ] Đúng nhân vật, đúng bối cảnh, đúng từng chữ lời thoại.
- [ ] Xe không chạy quá đoạn đường, không ra khỏi làn, không đâm xuyên nhau khi đổi làn hoặc vượt.
- [ ] Các cú máy phủ kín từ 0 đến hết phim.
- [ ] Mọi câu nói xong trước khi hết phim, máy đang nhìn đúng người nói.
- [ ] Trong ảnh: mặt nằm trọn trong khung, không bị cắt tai hay sừng, không có cây, nhà che, đường không nghiêng lạ.
- [ ] Ảnh đang ở nét mặt đúng ý.

## Kịch bản mẫu
Hổ định vượt Bác Buýt, bị bác nhắc khéo. Rừng, 8 giây.

```python
"""Hổ Vằn Lửa đòi vượt Bác Buýt nhưng bị bác nhắc nhẹ, đành ngượng ngùng chạy theo sau."""
from phim import Phim


def tao():
    p = Phim('rung', giay=8)
    bu = p.them('bac_buyt', s=170, lan=-1.8, toc_do=11)
    ho = p.them('ho', s=156, lan=-1.8, toc_do=13)

    # Hổ lấn sang làn trái, vọt lên ngang Bác Buýt rồi giữ đều tốc độ
    ho.doi_lan(.4, -1.8); ho.doi_lan(1.8, 1.8)
    ho.toc(1, 13); ho.toc(2, 18); ho.toc(3, 11)

    ho.cam_xuc(0, 'nham_hiem')
    ho.chop(.3)
    ho.noi(.7, 'Tránh ra cho ta đi trước!')
    ho.cam_xuc(5.2, 'ngac_nhien', trong=.2)
    ho.chop(6)
    ho.cam_xuc(6.4, 'buon')

    bu.cam_xuc(0, 'thuong')
    bu.chop(1.5)
    bu.dat(2.8, nhin_x=0); bu.dat(3.1, nhin_x=.8)
    bu.cam_xuc(3.1, 'cuoi')
    bu.noi(3.3, 'Từ từ thôi cháu ơi!', toc=3.8)

    p.may_theo(ho, lech=(2.2, -7.6, 2.2), nhin=(0, -.4, 2), tieu_cu=32, tu=0, den=2.6)
    p.may_theo(bu, lech=(2.6, -9, 2.4), nhin=(.6, -2, 1.7), tieu_cu=32, tu=2.6, den=5.2, lech2=(1.8, -8, 2.2))
    p.may_theo(ho, lech=(2, -7.2, 2.3), nhin=(0, -.6, 2.1), tieu_cu=34, tu=5.2, den=8, lech2=(1.5, -6.2, 2.4))
    return p
```
