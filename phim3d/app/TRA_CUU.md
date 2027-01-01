# Tra cứu thêm (chỉ mở khi cần)

## Pha hành động đã thử, rất ăn hình
Đọc cùng mẫu `7_hanh_dong_tet.py`. `lech` là chỗ đặt máy của `p.may_theo`, xem phần dưới.
- **Mở phim bằng xe thú bay qua đầu máy:** xe đầu làn 2.2, tốc độ 14, `x.nhay(0, cao=2.3)`; xe sau làn -2.1, cách sau 11 đến 15 m, `nhay` ở giây 0,45. Máy trước chỗ nhảy 10 m, sát đất: `may_dung(ven_duong(s+10, 1.7, .45), ven_duong(s+3, .5, 2.4), 22, tu=0, den=1.3)`. Tên phim `p.chu(.5, ..., cho=(.55, .62), dai=1.5, to=.75)` nằm ở khoảng trời bên phải mà xe đầu vừa bay khỏi. Để mặc định 2,4 giây hoặc đặt trùng phía xe sau thì app dời chữ xuống đáy khung, vì nó tránh mặt ở cả cú kế tiếp. Xe nhỏ: làn -1.6 và 1.7, `cao=1.6`, máy `ven_duong(s+7, .2, 1.1)` nhìn `ven_duong(s, -1.6, 1.4)`, tieu_cu 30.
- **Bứt tốc, hai cú:** cú một trước mặt tới khi nói xong, `lech=(2, -9, .8), lech2=(1.9, -7.2, 2)`, tieu_cu 30; cú hai bắt đầu đúng lúc `tang_toc`, vòng từ hông ra đuôi thấy lửa, `lech=(7.6, -3.5, .8), lech2=(5.6, 8, 2.2)`, tieu_cu 24.
- **Va chạm vui, nổ, máy giật lùi:** `cham_ve`, 0,02 giây sau `'no'` đặt giữa hai xe bằng `lech` (`to=1.3`), `cham_lai(…, .6, .3)`, chữ trễ hơn nổ 0,12 giây, `tieng_no` cùng giây. Cắt máy đúng lúc nổ, cả hai cú `tieu_cu=24`, gắn theo xe làn phải: cú trước `lech=(6.8, -13, 2.4), lech2=(4.6, -7.4, .7), nhin=(2.1, 0, 1.9)`; cú sau bật ra xa hẳn, `lech=(5, -13, 1.3), lech2=(5.4, -16.5, 1.8), nhin=(2.1, 0, 2.2)`. Hai xe phải song song tới lúc đụng: ghi mốc giữ tốc độ `toc(t+.05, 14)` cho cả hai rồi mới giảm. Hết quay chậm mới đổi làn; hai xe thú cùng `xoay` phải lệch dọc từ 5 m.
- **Húc vui:** xe sau mải nhìn bên đường, `a.va(b, 3, roi='trai_cay')`, `p.cham_lai(3, .6, .3)`; `hai_nguoi` cắt vào trước lúc húc 0,5 giây, rồi cận mặt từng người. Hai xe tới gần nhau 5 đến 10 m/giây là vừa.
- **Rượt đuổi, quay đầu văng đuôi:** `nv.quay_dau(3, drift=True)` trong một cú `bay` hoặc `cau_xuong` dài 3 giây, kẻ đuổi chạy vụt qua rồi `phanh`, `lui`.
- **Lùi rồi mới rẽ:** `xong = nv.lui(2)`, `nv.toc(xong+.6, 8)`, `nv.re(xong+2, 'phai')`.
- **Say xe sau khi xoay:** 0,25 giây đảo dấu `nhin_x`, 0,5 giây đảo dấu `nghieng` (0,17) và `dau_nghieng`, thêm `ham=.35`, `bieu_tuong` `sao`.
- **Xe nhỏ lách giữa hai xe lớn:** hai xe thú ở làn -3 và 3, xe nhỏ ở làn 0, máy trước mũi sát đất: `lech=(.6, -4.4, .6), lech2=(-.6, -4.8, .7)`, tieu_cu 22, kèm `vach_toc`.
- **Thấy lửa `tang_toc`, khói `truot`:** `p.quay('bam_sau', ...)`, `goc=120`, hoặc `lech=(4.5, 6, 1.8)`.
- **Kết ăn mừng:** nhân vật chính gần máy, hai bạn sau hai bên, pháo giấy bắn từ hai mép vào `lech=(-4.6, -1, .3)` và `(4.6, -1, .3)`, giữa hình trống cho mặt; nhún lệch nhịp nhau 0,1 giây.
- **Trước cao trào** có một cú lặng 1,5 giây: cận mặt một nhân vật nhỏ, không hành động.

## Đặt máy bằng tọa độ
Khi người dùng tả góc mà `p.quay` không có, hoặc cho các pha trên. Trộn được với `p.quay`.
- `p.may_theo(nv, lech=(x, y, z), nhin=(x, y, z), tieu_cu=32, tu=0, den=None, lech2=None, rung=None)`: gắn theo xe. **y âm là phía trước mặt**, x dương là bên trái xe. `lech2` là chỗ máy trượt tới, phải ghi `den`. Bỏ trống `rung`: app tự rung nhẹ, càng gần càng bớt; chỉ ghi số khi chuyện cần máy rung thật.
- `p.may_dung(vi_tri, nhin, tieu_cu=35, tu=0, den=None)`: máy đứng yên; `nhin` là tọa độ hoặc nhân vật. `vi_tri = p.ven_duong(q, ngang, cao)`.

| Cú | lech | nhin | tieu_cu |
|---|---|---|---|
| Thú, toàn thân | `(4.2, -8.2, 2.1)` | `(0, -.6, 1.9)` | 32 |
| Thú, cận mặt | `(2.2, -7.2, 2.5)` | `(0, -1.2, 2.4)` | 40 |
| Tê, cận mặt (sừng giữa mặt) | `(.6, -8.2, 2.2)` | `(0, -1, 2.3)` | 36 |
| Xe thấp (`dom_dom`, `gio`, `xe_may`, `xe_dap`) | `(2.6, -5, 1.3)` | `(0, 0, .8)` | 32 |
| `lam_lam` | `(1.4, -5.8, 1.3)` | `(0, -.8, 1.05)` | 35 |
| Xe lớn (buýt, cứu hỏa, ben, cứu thương, tàu, thuyền, máy bay) | `(1.8, -9, 1.9)` | `(0, -2.5, 1.5)` | 35 |
| Thú cưỡi xe lớn | `(4, -11, 2.8)` | `(0, -1, 2.5)` | 32 |
| Hai xe song song, theo xe làn phải | `(1.9, -11, 2.2)` | `(1.9, 0, 1.4)` | 32 |
| Xe vụt qua | `may_dung(p.ven_duong(q, 5.5, 1.2), nv, 28)`, `q` là chỗ xe tới giữa cú | | 28 |

- Khung ngang thấy rộng `36/tieu_cu x d`, cao `20/tieu_cu x d`; khung dọc ngược lại; vuông cả hai `36/tieu_cu x d`.
- Giữ một dấu x của `lech` cho cả phim, |x| dưới 6, z từ 0,4. Cách tâm xe thú từ 6 m; máy ngang hông thì |x| từ 5, không thì mất bánh. Máy cao ngang mắt: thú 2 đến 2,6 m, xe nhỏ 0,9 đến 1,4 m.
- Xe chạy trước 10 đến 13 m cùng làn có thể lọt vào ống kính: giữ |x| từ 4, hoặc quay về phía làn trống.
- Góc đẹp trong rừng: trảng nắng `may_dung(ven_duong(172, 6, 4.2), ven_duong(214, -30, -3), 22)`, xe ở mét 180 đến 215; cầu gỗ `may_dung(ven_duong(362, 1.5, 2.4), ven_duong(384, 0, .6), 28)`, xe ở 372 đến 395; vách đá `may_dung(ven_duong(560, 1.5, 9), ven_duong(512, -6, 3), 26)`, xe ở 500 đến 545. Hai góc đầu chỉ thấy lưng xe, không dùng khi có lời.
- Góc thấy biển: `mau_dao_dua` `may_dung(ven_duong(s, 2, 2), ven_duong(s, -60, -1), 24)`, `s` từ 190 đến 310; `mau_pho_bien` `may_dung(ven_duong(440, 3, 20), ven_duong(440, -200, -5), 24)` nhìn từ trên cầu ra khơi, hoặc `ven_duong(445, 3, 3)` nhìn `ven_duong(445, -60, 0)` ngang tầm xe. Góc trên bãi cát ở mục 7 của `app/DIEN_VIEN.md`.

## Hiệu ứng, chi tiết
- `p.hieu_ung(..., dai=giây, lech=(x, y, z), mau=(đỏ, lục, lam) từ 0 đến 1)`. `tai` cũng nhận tọa độ.
- `p.thoi_tiet('mua', t=2, den=6, manh=1)`: mưa từ giây 2, tạnh ở giây 6, đường còn ướt. Trời xám suốt cả cảnh, nên đang nắng rồi đổ mưa thì tách hai `Doan`. Mỗi cảnh gọi một lần, trước `return p`. Mưa to thêm `p.nen('mua_giong')`. Mưa đã rơi khắp cảnh thì thôi `hieu_ung` bay khắp cảnh khác.
- `p.chu(..., tai=nv)`: chữ bám trên đầu. `cho=(x, y)` từ -1 đến 1. `mau`: `cam do xanh la hong tim trang`. Tối đa 40 ký tự.
- `p.mo_nen(t, den, manh=1)`: mờ hậu cảnh; cận mặt thì app đã tự mờ.
- `nv.xoay(t, vong=1, trong=.9)`, số âm là chiều ngược lại; `nv.truot(..., goc=.55)`; `nv.lac_lu(t, den, nhip=120)`.
- Các nút mặt còn lại của `nv.dat`: `may` (mày -1 giận, 1 ngạc nhiên), `cuoi` (-1 mếu, 1 cười), `tron` (miệng chữ O), `nham_mat`.
- `phanh`, `toc` chậm lại đặt lúc xe đang bay thì được dời tới lúc đáp.

## Đồ vật, chi tiết
`xoay` tính bằng độ: 0 thì mặt trước quay theo chiều chạy, 180 quay về phía xe đang tới, quay vào đường là -90 ở bên trái và 90 ở bên phải. `co` nhân với cỡ người dùng đã chỉnh, thường để 1. Trên đường thì đặt ở làn không có xe, xe không tự tránh. Cây nhỏ trúng chỗ đặt tự ẩn. `p.tam_anh(..., cao=None, xoay=0)`: hai mặt đều đọc được, `cao` là mép dưới cách đất.

## Âm thanh, chi tiết
- `to`: khẽ .4, thường 1, rất to 1.4. `toc` trên 1 là nhanh và cao hơn. App tự cân to nhỏ, tiếng nổ tự nổi trên nhạc. `p.tu_dong(False)` tắt hết tiếng tự động.
- Âm động cơ trong kho muốn rú theo xe: `p.nen('am_...', nv=ho, theo_toc=True)`.

**Tạo âm mới**: `p.tao_am('ten_ngan', công thức)` trước dòng dùng nó, rồi gọi bằng tên trong `p.am`, `p.nen`, `p.nhac`. Tên chỉ chữ thường không dấu, số, gạch dưới. Phim nhiều đoạn thì gọi ở đoạn dùng nó.

`{'loai': 'tu_do', 'gia_tri': {'dai': giây, 'vang': 0..1, 'lap': False, 'lop': [1 đến 12 lớp]}}`, mỗi lớp:
- `song`: `sin tam_giac vuong rang_cua` (gắt dần), `on_trang on_hong on_nau` (xì tới ầm), `fm` (kim loại), `chuong`, `day` (dây gảy), `giong` (tiếng thú, thêm `am_tiet`), `co_san` (kèm `co_san='tên'`)
- `bat_dau`, `dai`, `tan_so` (Hz), `to` (0..1), `tat` (giây tắt dần: .05 cụt, .5 ngân), `vao`, `ra`; `loc` (`thap cao dai`) kèm `loc_hz`; `lap`, `cach`; `nhay_nhanh`, `nhay_sau`
- `tan_so`, `to`, `loc_hz` nhận đường thay đổi `[[0, 300], [1, 900]]`, vị trí 0..1 trong lớp

```python
p.tao_am('tinh_tang', {'loai': 'tu_do', 'gia_tri': {'dai': 1.4, 'vang': .2, 'lop': [
    {'song': 'chuong', 'dai': .8, 'tan_so': 880, 'tat': .3},
    {'song': 'chuong', 'bat_dau': .16, 'dai': 1.2, 'tan_so': 1320, 'tat': .4}]}})
```
Va đập = một lớp ồn rất ngắn cộng `chuong` hoặc `sin` trầm có `tat`. Máy móc = `rang_cua` tần số 70, `nhay_nhanh` 9, lọc `thap` 600. Gió, nước = lớp ồn có `loc_hz` là đường. Chỉ đổi cao thấp, nhanh chậm: `{'loai': 'tieng_dong', 'gia_tri': {'kieu': 'coi_xe', 'cao': -5, 'nhanh': .8}}`.
