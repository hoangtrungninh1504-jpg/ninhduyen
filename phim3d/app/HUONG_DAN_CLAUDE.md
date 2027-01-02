# Hướng dẫn viết cảnh cho NTV Render Video Game

Bạn viết **một tệp** `du_an/<mã việc>/canh.py`. App tự vẽ, tự ghép tiếng, phụ đề, logo. Đọc `app/DAO_DIEN.md` trước (cách nghĩ), rồi tệp này (cách viết). `app/TRA_CUU.md` mở khi phim có hành động từ 10 giây trở lên (các pha đã thử rất ăn hình), khi đặt máy bằng tọa độ, hoặc khi tạo âm mới.

## 1. Thứ tự làm việc
1. Đọc một mẫu gần nhất trong `app/mau/` để học cấu trúc. **Mẫu chỉ để học cách viết**: phim của bạn phải có cốt chuyện, cú lật và lời thoại khác hẳn mẫu, nảy ra từ chính lời kể của người dùng. Thấy câu chuyện của mình trùng cái kết của mẫu thì nghĩ lại.

| Phim | Mẫu |
|---|---|
| rượt đuổi, hiểu lầm | `1_ruot_duoi.py` |
| nói chuyện, hài | `2_tro_chuyen_hai.py` |
| chúc mừng, lễ, sinh nhật | `3_chuc_tet.py` |
| đua, nhảy | `4_dua_xe_nhay.py` |
| tình cảm, buồn, ru ngủ, bài học | `5_dem_trang.py` |
| giới thiệu, bán hàng, khung dọc | `6_san_pham_doc.py` |
| hành động dồn dập, va chạm, nổ | `7_hanh_dong_tet.py` |
| đi qua nhiều nơi, qua thời gian | `8_hai_noi.py` |
| xin nhiều tiếng động | `9_am_thanh.py` |

2. Viết `canh.py`. Đầu tệp là chuyện trong một câu, khoảnh khắc đáng nhớ, rồi bảng phân cảnh đúng khuôn dưới đây. App cho người dùng xem bảng này, nên cột cuối kể như kể chuyện, không từ chuyên môn. Giây khớp `tu`, `den` của cú máy.
3. Chạy `node app/xem_thu.mjs <mã việc> dai`, dùng Read mở `du_an/<mã việc>/xem_dai.png`: mỗi hàng một cú máy, ba ảnh lúc vào, giữa, ra. Muốn soi kỹ vài lúc thì ghi thêm giây vào **cùng lệnh đó**: `dai 4.5 12.8`, ảnh soi ra ở `xem_thu.png`. Không ghép thêm lệnh khác, không dùng `cd`.
4. Mỗi lần xem phải dựng lại cả cảnh, mất chừng nửa phút, nên **xem ít lần mà mỗi lần sửa nhiều**:
   - Soi hết mọi cú, đọc hết `CẢNH BÁO`, rồi sửa tất cả trong một lượt trước khi xem lại. Không sửa một chỗ rồi xem ngay, không gọi hai lệnh xem cùng lúc.
   - Cần biết động tác xong lúc nào thì đọc dòng `GIỜ THẬT` mà lệnh xem in ra, và dùng giá trị trả về (`x = p.tuong_tac(...)`, `x = nv.noi(...)`, lệnh `di` của diễn viên cũng vậy) để xếp việc sau. Không làm hỏng cảnh để đo giờ.
   - Một cú thử hai góc máy vẫn vướng thì đổi hẳn cách: đặt máy đứng yên ở khoảng trống, hoặc bỏ bớt người khỏi cú đó.
   - Đích là 3 tới 5 bản, nhiều nhất 8. Dừng khi hết `LỖI`, hết `CẢNH BÁO` chữa được, không còn lỗi ở mục 10, và khoảnh khắc đáng nhớ nhìn là thấy. Chỗ chỉ mình bạn thấy chưa ưng thì để yên.
5. Trả lời người dùng tối đa 4 câu tiếng Việt: phim kể gì, có gì phải đổi so với yêu cầu. Không nhắc tới mã. Con vật, đồ vật nào người dùng nhắc mà phải thay bằng thứ khác thì **bắt buộc** nói tên cả hai, ví dụ: "App chưa có thú mỏ vịt nên mình cho vịt vàng đóng vai đó." Kho có sẵn thì không được bỏ, không được nói là app chưa có. Không bao giờ lặng lẽ thay hay bớt.

```python
"""Một câu: Hổ định dọa cả rừng, ai ngờ tự giật mình vì giọng của chính mình.
Đáng nhớ nhất: giây 4,5, Hổ giật nảy."""
# CÚ 1 | 0-2.5 | toàn cảnh | từ cao hạ xuống | Hổ oai vệ đi giữa rừng
# CÚ 2 | 2.5-6 | cận mặt | tiến vào | Hổ hô to rồi tự giật mình
# ĐỦ: hổ = ho
from phim import Phim

def tao():
    p = Phim('rung', giay=6)
    ho = p.them('ho', s=50, lan=-1.6, toc_do=6)
    ho.cam_xuc(0, 'nham_hiem', trong=.1)
    ho.noi(2.8, 'Nghe ta gầm đây!')
    ho.giat_minh(4.5)
    p.quay('cau_xuong', ho, tu=0, den=2.5)
    p.quay('day_vao', ho, tu=2.5, den=6, co=('trung', 'can'))
    return p
```

**Luật cứng.** `giay` đúng bằng độ dài được giao. Chỉ import `Phim`, `Doan`, `Vector`, `CAM_XUC` từ `phim`, và `math`, `random`. Không `open`, `exec`, `getattr`, `match`, không thuộc tính bắt đầu bằng `_`, không gọi `xuat`, `anh`, `hoan_tat`. Không dùng lệnh, mã, tham số ngoài tài liệu và lời nhắc. Lời thoại người dùng nhập giữ đúng từng chữ.

## 2. Nhân vật
`nv = p.them('mã', s=50, lan=-1.6, toc_do=12)`. Mỗi mã một lần trong một cảnh. Câu chuyện kể bao nhiêu thì đủ bấy nhiêu, tới 6 xe (tính cả thú lái xe) một cảnh: "3 chiếc xe" là ba mã xe khác nhau. Không kể số thì 1 đến 3 là đẹp. Số sau cùng là `toc` khi nói.

**Thú, mỗi con ngồi xe bánh lớn của mình** (rộng 3,5 m, cao khoảng 4 m; xe không có mặt):
`ho` Hổ Vằn Lửa (dài 5,8 m; nóng nảy, sĩ diện, xưng "ta"; 4,6) · `soi` Sói Khói (6,7; lém lỉnh, xưng "tớ"; 5) · `te` Tê Đá Tảng (5,3; chậm, tốt bụng, xưng "tôi"; 3,6) · `sau` Sấu Đầm Lầy (7,3; bí hiểm, ham ăn, xưng "ta"; 3,8).

**Xe biết nói** (dài x rộng x cao):
`dom_dom` Đom Đóm (2,4x1,3x1,2; bọ tí hon gan dạ, líu lo; 5,2) · `lam_lam` Lam Lam (3,8x1,7x2; hay chuyện, tò mò; 4,8) · `bac_buyt` Bác Buýt (6,9x2,7x3; già, hiền, gọi "cháu"; 4) · `cuu_hoa` Lửa Nhỏ (6,8x2,7x2,9; hăng hái, dõng dạc; 4,8) · `ben_ut` Bến Út (5,9x2,5x2,7; cau có mà tốt, cộc lốc; 4,2) · `gio` Gió (4,2x2,1x1,2; xe thể thao điệu đà; 4,8).
· `xe_may` Bé Ga (2,1x0,8x1,4; tay ga nhí nhảnh; 5) · `xe_dap` Cút Kít (1,9x0,8x1,2; hiền lành, chạy 3 đến 6 m/giây, không có tiếng máy; 4,6) · `canh_sat` Chú Tuần Tra (4,4x2,3x2,3; nghiêm mà tốt bụng; 4,8) · `cuu_thuong` Cô Cứu Thương (5,7x2,7x2,8; ân cần, vội; 5) · `may_xuc` Bác Máy Xúc (4,2x2,6x3,3; thật thà; 4) · `tau_hoa` Xình Xịch (6,7x2,6x3,3; vui tính, đúng giờ, chạy trên đường không cần ray; 4,2) · `may_bay` Bồng Bềnh (5,4x4,3x2,5; mơ mộng, sải cánh rộng nên để làn 0, không xe nào đi cạnh; 4,8) · `thuyen` Lướt Sóng (6,4x2,7x3,4; cưỡi con sóng riêng chạy trên đường; 4).
**Xe quái vật khổng lồ** (to gấp 2 đến 3 lần xe thường, không cần ai nhắc): `quai_thu` Quái Lửa (7,7x6,5x5,9; bánh lớn, nanh nhọn, sừng, động cơ lộ; gầm to há miệng thì ống xả phụt lửa; 5) · `quai_buyt` Buýt Ác Mộng (11,5x9,9x6,5; buýt ba cầu, hai tay cưa đĩa, tay vuốt, lưỡi dài; cười khùng khục, dọa nạt; 4,2) · `quai_ham_doc` Hàm Độc (8,2x7,2x6,2; cả đầu là cái hàm há, răng xanh; háu ăn, rít lên; 5) · `quai_cop` Võ Sĩ Cọp (8,4x7,3x6,4; xe cẩu sọc cọp, nanh mọc ngược, treo chùy gai; lì lợm, thật thà, nói cộc; 3,6) · `quai_bac_do` Bác Đỏ (7,7x6,4x6,9; bán tải cũ bạc màu, mắt to trong kính lái; gắt gỏng mà tốt bụng; 4).
**Quái vật khổng lồ đi hai chân**: `p.dien_vien('qv_nui_gam', ...)` Núi Gầm (đá nứt kẽ lửa) · `qv_rong_lua` Rồng Vai Đỏ · `qv_vuc_sau` Vực Sâu (quái biển) · `qv_tuyet_ru` Tuyết Rú (lông tuyết): cao 4 đến 5 m. Dùng `qv_` khác làm quái vật đáng sợ thì đặt `co=2.6`; chỉ để nhỏ khi lời kể nói quái vật con, tí hon, bạn nhỏ dễ thương. Máy quay thấp, ngước lên, có người hoặc xe thường đứng cạnh để thấy cỡ.
Luật cỡ: quái vật chiếm gần hết lòng đường nên để `lan=0`; xe thường muốn đứng cạnh thì quái vật `lan=-1.8`, xe kia `lan=3` (riêng `quai_buyt` không xe nào đứng cạnh được, để xe khác đứng trước hoặc sau cách 12 m). Hai quái vật gặp nhau thì đối đầu hoặc chạy nối đuôi, không chạy song song. Nên có người hoặc xe thường trong khung để thấy nó to. Chỉ khi lời kể nói quái vật nhỏ, quái vật con mới thu nhỏ: `p.them('quai_bac_do', s=40, co=.45)`. `quai_buyt` có nút `cua`: số vòng lưỡi cưa đã quay, để trống thì tự quay chậm.
Nút riêng: `may_xuc` `gau` 0 gập, 1 vươn lên · `may_bay` `bay` 0 lăn bánh, 1 bay cao 6 m: `mb.dat(3, bay=0); mb.dat(6, bay=1)`, máy quay và người ngồi tự theo · `thuyen` `song` 1 có sóng, 0 cất sóng. Đèn cảnh sát, cứu thương nháy: `dat(t, sang=1)`, `dat(t+.25, sang=.2)` xen nhau. Còi: `coi_cap_cuu`, `coi_tau`, `coi_tau_thuy`, `chuong_xe_dap`.

**Mẫu có sẵn**, tính cách ghi trong lời nhắc khi người dùng để bạn chọn:
- Như thú: `mau_gau_nau` `mau_tho` `mau_meo` `mau_cun` `mau_gau_truc` `mau_cao` `mau_heo` `mau_bo` `mau_ech` `mau_rong` `mau_su_tu` `mau_vit` `mau_huou` `mau_ky_lan` `mau_gau_meo` `mau_cuu`
- Xe: `mau_buyt_bien` `mau_ong_buyt` (cỡ `bac_buyt`), `mau_bo_rua` (`dom_dom`), `mau_xe_kem` `mau_lam_miet_vuon` (`lam_lam`), `mau_cuu_ho_tuyet` `mau_tuan_loc` (`cuu_hoa`), `mau_ben_bo_tot` (`ben_ut`), `mau_cong_chua_may` `mau_xe_dua` (`gio`), `mau_quai_tim` `mau_quai_bang` `mau_quai_dem` `mau_quai_dam_lay` (`quai_thu`)

**Màu xe**: người dùng tả màu xe nào thì sơn đúng màu đó: `p.them('bac_buyt', s=40, mau='#2f6fd6')`, dùng được cho mọi xe biết nói, xe mẫu và xe bánh lớn của thú. Mã dùng chung để đoạn nào, chương nào cũng ra một màu: đỏ `#d8262c`, cam `#f08a24`, vàng `#f2c21a`, xanh lá `#2e9e4f`, xanh dương `#2f6fd6`, xanh ngọc `#1fb5b0`, tím `#7a3fb5`, hồng `#e0559a`, nâu `#7a4a28`, trắng `#f5f5f5`, xám `#8a9099`, đen `#22242a`. "Xanh" mà không nói rõ là xanh dương. Không tả màu xe thì bỏ trống.

**Món riêng của người dùng** `nv_...`, `bc_...`: chỉ dùng mã có trong lời nhắc.

**Thú cưỡi xe**: `doi = p.them(('soi', 'cuu_hoa'), s=20)`. Mặc định là mặt thú, thêm `_xe=True` là mặt xe, kể cả trong `p.quay`. Đẹp nhất trên `cuu_hoa`, `dom_dom`. Tránh `ben_ut`, cabin che mặt.

**Người, thú, robot, đồ vật có tay chân** biết đi, chạy, nhảy múa, ôm, bắt tay, cầm đồ, hát: `na = p.dien_vien('be_na', s=200, ngang=.8)`. Họ ngồi lái, ngồi sau xe biết nói được: `na.len_xe(1, xe)`, `na.xuong_xe(8)`. Chuyện nào cần thì đọc `app/DIEN_VIEN.md` (tên mẫu, động tác, cách đặt máy) trước khi viết.

Không dùng nhân vật, câu cửa miệng, thương hiệu của phim, game, đồ chơi có thật. Người dùng xin thì chọn nhân vật của app hợp tính nhất và nói rõ một câu.

## 3. Bối cảnh và đường
`Phim('mã', giay=...)`. Mọi nơi đều là một con đường 600 m; `s` là mét dọc đường, xe chạy theo chiều `s` tăng, trừ khi dùng lệnh ở mục 5b.

| Loại | Địa danh theo `s` | Mã |
|---|---|---|
| rừng | 0-150 cây dày; 150-260 trảng thoáng; 270-370 đồng cỏ; 383 cầu gỗ; 470-550 cua vách đá | `rung` (ngày xanh), `mau_rung_dao` (xuân), `mau_rung_thu` (thu, chiều), `mau_rung_tuyet` (Giáng sinh), `mau_sa_mac`, `mau_xu_keo`, `mau_rung_nam` (cổ tích), `mau_dao_dua` (hè, **có biển**), `mau_dem_trang` (Trung thu, đêm), `mau_pha_le` (hành tinh lạ, đêm), `mau_hoi_xuan` (lễ hội) |
| phố | 0-170 nhà ống, ngã tư ở 90; 170-290 đại lộ có cây; 290-345 quảng trường đài phun nước; 412-500 cầu qua sông; 500-600 tháp kính | `pho` (ngày), `mau_pho_tet`, `mau_pho_dem` (pháo hoa), `mau_pho_tuyet` (Giáng sinh), `mau_hoang_hon`, `mau_pho_keo`, `mau_pho_dao`, `mau_pho_bien` (nhà trắng, dừa, **có biển**), `mau_halloween` (đêm) |

- Người dùng nói mùa, giờ, dịp nào thì chọn mã đó, trừ mã lời nhắc ghi là đã ẩn. Đừng lấy `rung`, `pho` cho qua chuyện, đừng mặc định đứng ở `s=50`: chọn địa danh hợp cảnh.
- **Biển** nằm bên phải chiều chạy (`ngang` âm), có bãi cát, sóng, thuyền, đảo. `mau_dao_dua`: thấy biển từ mét 0 đến 460, rộng và thoáng nhất ở 190-310; 470-540 vách đá che hết. `mau_pho_bien`: chỉ thấy khi ở trên cầu, mét 412-500, hoặc máy bay cao; trong phố nhà che hết. Xe để `lan` âm thì máy tự đứng phía trái và lấy biển làm nền; `lan` dương thì ghi `ben='trai'`. Kèm `p.nen('bien')`. Chơi trên bãi cát, lội nước: dùng người, thú có tay chân, xem mục 7 của `app/DIEN_VIEN.md`.
- `lan` từ -3 đến 3, **âm là bên phải chiều chạy** (đúng luật Việt Nam).
- `s` lúc đầu từ 5, `s` lúc hết phim không quá 570.
- Xe ngang nhau: hai tâm lệch ngang ít nhất nửa rộng hai xe cộng 0,5 m (hai xe nhỏ ±1,7; xe nhỏ và xe lớn ±1,9; hai xe lớn ±2,1). Cùng làn: hai tâm cách từ 10 m, rượt đuổi 12 đến 15 m, cộng quãng của `tang_toc`.
- Vượt: sang làn trống xong rồi mới tăng tốc. Tự cộng vị trí từng xe ở các mốc trước khi viết.
- Tốc độ (m/giây): đứng 0; trò chuyện 4 đến 7; chạy 10 đến 13; đuổi 14 đến 18; vọt ngắn 20 đến 24. Không có số âm: lùi thì dùng `nv.lui`.

## 4. Diễn xuất
| Lệnh | Việc |
|---|---|
| `nv.toc(t, v)` | đúng giây `t` đạt tốc độ `v`, đổi đều từ mốc trước. Muốn giữ rồi mới đổi thì ghi hai mốc: `nv.toc(5, 15); nv.toc(7, 5)` |
| `nv.doi_lan(t, lan, trong=1.4)` | giữ làn tới `t` rồi sang làn |
| `nv.cam_xuc(t, tên, trong=.3)` | `thuong cuoi nham_hiem gian buon ngac_nhien so ngu` |
| `nv.dat(t, nút=giá trị)` | đi dần từ mốc trước, đạt ở giây `t`. Thêm `trong=.3` thì giữ giá trị cũ tới `t` rồi mới đổi |
| `nv.chop(t)` | chớp mắt đúng lúc cần diễn. Bình thường nhân vật tự chớp mắt, liếc nhìn người đang nói, gật đầu theo lời, vẫy đuôi; chỉ đặt khi muốn khác |

| Nút | Nghĩa |
|---|---|
| `nhin_x` `nhin_z` | liếc ngang (dương là bên trái của nhân vật), liếc xuống, lên; -1..1 |
| `dau_xoay` `dau_gat` `dau_nghieng` | **chỉ thú**, -1..1, 0 là yên: quay đầu (dương là sang trái nó), cúi (dương) hay ngẩng (âm), ngả đầu. Biên độ nhỏ: hết cỡ chỉ quay khoảng 14 độ, cúi và ngả 9 độ, ngẩng 13 độ |
| `duoi_vay` | **chỉ thú**, -1..1: vẫy đuôi thêm, đuôi vốn tự vẫy nhẹ |
| `ham` | há miệng 0..1; lúc nói thì tự khớp |
| `sang` | đèn 0..1; ở xe trên .5 là rọi |
| `ben` | chỉ `ben_ut`: nâng thùng (xe khác có nút riêng ghi ở mục 2) |
| `nhun` `nghieng` `chui` | cả thân nảy, nghiêng, chúi; nhìn thấy từ .08; nhớ trả về 0 |

- Đi song song: xe làn phải nhìn bạn `nhin_x=.8`, xe làn trái nhìn `-.8`. Nhìn vào máy: khoảng `.3` khi máy ở bên trái xe, `-.3` khi ở bên phải.
- Thú diễn bằng cả đầu: mắt liếc trước 0,15 giây rồi đầu mới quay theo, `nv.dat(2, trong=.2, nhin_x=.8); nv.dat(2.15, trong=.4, dau_xoay=1)`. **Động tác đầu nhỏ nên dùng hết cỡ, đi cùng mắt và thân**, và chỉ kể được chuyện ở cú `trung` hoặc `can`; ở cú hai người, toàn thân thì dùng thân, biểu tượng, lời. Gật là `dau_gat=1, chui=.1, nhin_z=-.6` rồi về 0 trong 0,5 giây, hai lần; lắc là `dau_xoay` và `nhin_x` cùng đổi dấu 1, -1 mỗi 0,25 giây; tò mò là `dau_nghieng=1, nghieng=.12`; ngẩng gầm là `dau_gat=-1, chui=-.1, ham=.9`; buồn là `dau_gat=1, nhin_z=-.7, chui=.08`; mừng là `duoi_vay` đảo dấu mỗi 0,2 giây. Xe không có đầu: dùng `nhun`, `nghieng`, `chui`.

**Lời**: `xong = nv.noi(t, 'Lời thoại!', toc=4.6, luc=1)` trả về giây nói xong. `toc` là tiếng mỗi giây (mục 2); vội 5,2; buồn 3,4. `luc`: thì thầm .6, hét 1.3.
- Thời lượng = số tiếng / `toc` + 0,28 giây mỗi dấu `, . ! ? …`. Câu 3 đến 8 tiếng; tổng lời không quá 60% phim.
- Không ai nói chồng. Giọng đọc BẬT thì câu thật dài hơn vài phần mười giây và app trả về giây xong thật: chừa ít nhất 0,3 giây tới câu sau và chỗ cắt máy, xếp câu sau bằng `max(6.4, xong+.4)`. App đọc nhanh hơn để kịp thì có `CẢNH BÁO`: bớt chữ hoặc lùi câu sau.
- Viết số thành chữ. Câu cuối xong trước khi hết phim 0,8 giây.
- Lời nhắc ghi **PHIM NÓI TIẾNG ANH** thì mọi lời trong `noi` là tiếng Anh ngắn, tự nhiên; `toc` tính theo âm tiết ("little tiger" là 4); lời trong `p.hat` cũng viết tiếng Anh, mỗi câu 5 đến 7 âm tiết.
- Tệp giọng người dùng thu: `nv.noi_theo_tieng(t, 'giong_1.wav')`, thay cho `noi`.
- **Hát** (người, thú, xe, hay cả nhóm): `xong = p.hat(nv, t, bai='câu một / câu hai', den=None, kieu=None)`, có giai điệu, nhạc đệm, miệng khớp. Nhóm thì đưa danh sách. `kieu`: `vui em ru soi_dong`. Mỗi câu 5 đến 7 chữ, khoảng 4 giây; thêm 3 giây dạo đầu và kết. `noi` không hát được.

## 5. Pha hành động và hiệu ứng
**Phim từ 6 giây phải có pha hành động và hiệu ứng**, chỉ xe chạy đều và nói chuyện thì rất nhạt. Bụi, khói, vệt bánh, rung máy khi phanh, nhòe, chớp nắng, lá hay tuyết bay theo nơi chốn, biểu tượng khi đổi nét mặt: app tự thêm, nhiều ít theo mức người dùng chọn.

| Lệnh | Hình | Chú ý |
|---|---|---|
| `nv.tang_toc(t, dai=1.6, them=8)` | phụt lửa vọt đi | chạy thêm khoảng `them x dai` mét, chừa chỗ |
| `nv.phanh(t, trong=.8, con=0)` | cháy lốp, chúi mũi, bật lại | còn tốc độ `con`; đi tiếp bằng `nv.toc` |
| `nv.truot(t, 'trai', dai=1.3)` | văng đuôi | hai bên trống 1 m |
| `xuong = nv.nhay(t, cao=1.2)` | bay qua dốc app tự đặt | tốc độ 12 trở lên, trống 30 m phía trước; trả về giây chạm đất. `doc=False` là nhảy cẫng tại chỗ. Hai xe cùng làn thì chỉ gọi cho xe trước |
| `nv.xoay(t)` · `nv.giat_minh(t)` | quay tít (trống 4 m) · nảy lên, mắt tròn | |
| `nv.lac_lu(t, den)` · `a.cham_ve(b, t)` | nhún theo nhạc · cụng vè thay bắt tay | cụng vè cần chạy song song, cùng `s` |
| `nv.bieu_tuong(t, 'tim')` | `tim sao cham_than cham_hoi mo_hoi bong_den not_nhac gian ngu nuoc_mat` | |
| `p.hieu_ung(t, tên, tai=nv, to=1)` | `no tia_lua khoi bui nuoc lua phao_giay lap_lanh` | `lech=(x, y, z)` để lệch khỏi xe |
| `p.hieu_ung(t, 'phao_hoa', dai=4, mau=None, to=1)` | pháo hoa trên trời, mọi bối cảnh, ngày lẫn đêm; bông đầu nở đúng giây `t`, kèm tiếng nổ khi tiếng tự động bật (tắt mà người dùng xin thì thêm `p.am('tieng_no', t, to=.4)`) | app tự tìm khoảng trời trong khung, nên quay từ sau lưng ngước lên: `p.quay('bam_sau', nv, co='toan', cao=-12)`, rồi cắt sang mặt người xem. Không cần `tai`; `mau=(1, .3, .6)` nếu xin một màu |
| `p.hieu_ung(t, tên)` | bay khắp cảnh: `la canh_hoa tuyet bong_bong dom_sang phao_giay`; màn hình: `loe_sang rung_may vach_toc` | thứ bay khắp cảnh: cả phim một thứ |
| `p.thoi_tiet('mua')` | `mua` (mưa rơi, đường ướt), `tuyet` (tuyết rơi, đường phủ trắng), `u_am` (trời xám, không mưa) | cả cảnh một thời tiết, mọi bối cảnh; `manh` từ .4 lất phất đến 1.6 to; kèm tiếng `p.nen('mua')` |
| `p.cham_lai(t, dai=.8, toc=.35)` | quay chậm | một lần, đúng khoảnh khắc đáng nhớ, không có lời; ghi trước `nhay` |
| `p.mau_sac(t, tên)` | `thuong ruc_ro am mat vui cang_thang mo_mong` | chọn một tông tươi cho cả phim; đoạn buồn giữ nguyên tông đang có |
| `p.chu(t, 'BOOM!', kieu='no', cho='tren_phai', mau='cam', to=1)` | chữ nảy; `kieu`: `no vut ten phu`; `cho`: `giua tren duoi trai phai tren_trai tren_phai` | app tự dời khỏi mặt; `duoi` là chỗ phụ đề; không emoji |

- Mỗi 15 giây nhiều nhất: 1 tên phim, 3 chữ hô, 1 `cham_lai`, 2 `no`. Mỗi lúc một chữ lớn, hai hiệu ứng lớn. Hai pha của cùng một xe cách nhau 0,5 giây sau khi pha trước xong (riêng `tang_toc` rồi `nhay` thì nối liền được).
- Cao trào là nhiều thứ cùng một giây: `giat_minh`, `no`, chữ, `cham_lai`, tiếng nổ. Ngay trước đó để một cú lặng.
- **Đoạn buồn không làm xám, không làm nhạt màu phim.** Kể bằng diễn xuất: `nv.cam_xuc(t, 'buon')` (nước mắt tự hiện), thú cúi đầu `dau_gat=1, nhin_z=-.7, chui=.08`, xe `nhin_z=-.7, chui=.08, nhun=-.08` và chạy chậm lại, nói `toc=3.4`, nhạc `nhac_buon` hoặc `nhac_nhi_buon`, cú `can` giữ lâu; có bạn lại gần an ủi thì càng rõ. Hết buồn thì nét mặt, nhạc trở lại vui.
- Phim tình cảm: chỉ màu, đèn, `dom_sang`, biểu tượng.
- **Chữ trên hình dùng cho người xem nhiều nước:** tiếng động, chữ hô, tên phim viết kiểu quốc tế, ngắn, không dấu tiếng Việt: `BOOM! CRASH! SCREECH! WHOOSH! VROOM! POW! SPLASH! HONK! GO! WOW! WIN!`. Không viết BÙM, KÉT, RẦM, VÚT, VỀ NHẤT. Chỉ ghi chữ Việt khi người dùng yêu cầu hiện đúng chữ đó. Lời thoại vẫn theo thứ tiếng của lời kể, trừ khi lời nhắc ghi phim nói tiếng Anh.
- Khung dọc: chữ tối đa 9 ký tự.

### 5b. Lái xe tự do
Mọi lệnh trả về giây xong. Giờ của việc sau tính từ giây đó, cách ít nhất 0,5 giây.

| Lệnh | Hình | Chú ý |
|---|---|---|
| `p.them('gio', s=150, lan=1.8, toc_do=10, nguoc=True)` | chạy ngược chiều, `s` giảm dần | `lan` luôn tính theo đường: xe ngược chiều đi **lan dương** |
| `nv.lui(t, met=5, trong=2)` | dừng, lùi thẳng, bíp bíp | xong đứng yên, đi tiếp bằng `nv.toc` |
| `nv.quay_dau(t, trong=2.2, drift=False)` | vòng sang làn bên kia, chạy ngược lại | đường trống 8 m hai phía |
| `nv.re(t, 'phai', drift=False)` | rẽ vào đường nhánh, `t` là lúc vào cua | chỉ ở chỗ rẽ (bảng dưới). Đặt `s` sao cho ở giây `t` xe còn cách chỗ rẽ 7 m; lệch ít app tự chỉnh tốc độ |
| `nv.tap_le(t, ben='phai')` | tấp lề rồi dừng | `trai`, `phai` tính theo xe |
| `nv.drift(t, 'trai', dai=2)` · `vong=2` | văng đuôi khói mù · quay vòng tròn | `dai=3` trở lên thì văng qua văng lại; quay vòng cần lòng đường trống |
| `a.va(b, t, roi='hop_qua')` | húc vui: bẹp, nảy, bật phồng, sao, đồ rơi | `roi`: `trai_cay hop_qua oc_vit bong non banh_keo` hoặc `None`. Hai xe cùng làn hoặc đối đầu; app canh cho chạm đúng giây `t` |

- Chỗ rẽ ở phố: trái 90, 170, 396, 528; phải 90, 170, 396, 528. Mét 90 là ngã tư có đèn.
- Chỗ rẽ ở rừng: trái 93, 141, 184, 288, 403, 454, 547; phải 29, 72, 249, 333, 454, 569. Đường đất nhỏ, dài 50 m.
- Trái, phải ở trên tính theo chiều `s` tăng; xe ngược chiều thì đổi bên. Đường nhánh ngắn: rẽ ở 3 giây cuối, hoặc vào nhánh rồi chậm lại 4 đến 6 m/giây.
- Quay các pha này bằng `cau_xuong`, `bay`, `bam_ngang`, `keo_ra`, `co='toan'`, trọn pha trong một cú. Sau `quay_dau`, cắt sang cú thấy mặt. Hai xe chạy ngược chiều nhau: đợi cách dưới 25 m mới dùng `hai_nguoi`.
- Húc nhau: mỗi phim một lần, vì lý do vui (mải nhìn, trượt vỏ chuối), sau đó hai bên xin lỗi hoặc cười. Nhân vật tự giật mình, không gọi thêm `giat_minh`.
- `nv.nhay` khi chạy ngược chiều hoặc ở đường nhánh chỉ là nhảy cẫng, không có dốc.

## 6. Máy quay
`p.quay(kiểu, nv, tu=0, den=3, co=None, toi=None, manh=1)`. Chọn theo điều muốn kể; app lo khoảng cách, bố cục, tránh vật che.

| Muốn kể | Kiểu |
|---|---|
| đang ở đâu (từ 2 giây) | `cau_xuong` `bay` `cau_len` `tren_cao` |
| tốc độ (1,3 đến 2,2 giây) | `sat_banh` `bam_ngang` `bam_sau` `vut_qua` `vuot_dau` `ne_xe` (xe lao vào máy) `gan_xe`; `ne_xe`, `vuot_dau` cần từ 1,8 giây |
| người đang nói | `day_vao` `ngang_mat` `cam_tay` `gan_xe` `nghieng` `keo_ra` |
| hai người, cách nhau dưới 15 m | `p.quay('hai_nguoi', [a, b], ...)`; `lia_nhanh` (từ `nv` sang `toi`); `doi_net`; `qua_vai` (vai `nv`, mặt `toi=`, `toi` phải ở phía sau) |
| giật mình, chợt hiểu (nhiều nhất 2 lần) | `zoom_nhanh` (cắt sang trước lúc đó 0,15 giây, máy tự phóng đúng lúc) `chong_mat` |
| oai, khoe | `vong_quanh` (từ 2,5 giây; có xe sát bên thì lấy cả hai) `nghieng` |
| thấy như nhân vật | `goc_nhin`, thêm `toi=` |

- `co`: `'dai_canh' 'toan' 'trung' 'can' 'dac_ta'`, hoặc cặp đầu, cuối `('toan', 'can')`. `manh` .3 nhẹ tới 1.5 mạnh. Còn có `ben`, `goc` (0 trước mặt, 90 ngang hông, 180 sau lưng), `cao`, `tieu_cu`, `nghieng`, `rung`, `giay_phong`, `_xe`.
- Cú đầu `tu=0`, cú sau nối đúng `den` của cú trước. Cú ngắn nhất 1,3 giây, dài nhất 4,5; cú có lời trọn câu.
- Cả phim đứng một phía của xe: **đừng ghi `ben`** nếu không có lý do.
- Hai cú liền nhau của cùng một người: khác cỡ cảnh, hoặc `goc` lệch từ 30. Sau `vut_qua` là cú thấy mặt.
- Phim đuổi nhau: cú mở quay người **phía sau** để thấy luôn người chạy trước.
- Phanh, suýt đâm: `p.rung_may(t, manh=1)`; nổ và nhảy dốc thì đã rung sẵn.
- Bí thì `p.dao_dien('tu_dong')` ở dòng cuối (`kich_tinh dien_anh hai_nhanh tro_chuyen`): app tự cắt theo lời và hành động. Nên tự chọn khoảnh khắc chính, phần còn lại giao app: `p.quay('ne_xe', ho, tu=0, den=2); p.dao_dien(tu=2)`.
- Người dùng nói "flycam" là `bay`, "lia" là `lia_nhanh`, "phóng to" là `zoom_nhanh`, "đi theo" là `bam_sau`, "bay vòng" là `vong_quanh`.
- **Khung dọc**: mỗi cú một người ở giữa, hai người thì xếp trước sau; bớt `hai_nguoi`. Đáy khung để trống một phần năm cho phụ đề, khung ngang một phần sáu.

## 7. Đổi nơi, đổi giờ
**Trong một hành động luôn cắt thẳng, không ghi gì.** Chỉ dùng hiệu ứng khi đổi nơi, qua thời gian, mở phim, kết phim, hoặc chốt trò đùa: cả phim 1 đến 3 lần, cùng một nhóm.

`p.chuyen(t, kiểu, trong=None, mau=None, huong='trai', tam=None)`, `t` là chỗ cắt, 0 hoặc `giay`.
Êm: `'hoa'`, `'quet'` (cùng lúc ở chỗ khác). Qua thời gian, lắng: `'den'`. Nhớ lại, bừng tỉnh: `'trang'`. Vui: `'son'`, `'soc'`, `'sao'`. Gấp: `'lia'`. Chốt hài, kết phim: `'tron'` (khép vào mặt; đặt ở cú toàn thân cho rõ vòng tròn). Không ai nói trong nửa giây hai bên. Người dùng chọn kiểu chuyển cảnh trong lời nhắc thì theo.

Câu chuyện có hai nơi, hoặc "một lúc sau", "hôm sau", thì trả về danh sách đoạn, mỗi đoạn giờ riêng từ 0:
```python
from phim import Phim, Doan

def tao():
    return [Doan('mau_rung_thu', 5, trong_rung), Doan('mau_pho_dem', 7, ra_pho, vao='son')]

def trong_rung(p):          # p đã mở sẵn; không tạo Phim, không return
    ...
```
- Các đoạn cộng đúng độ dài, tròn nửa giây, mỗi đoạn từ 2,5 giây, tối đa 3 đoạn. Nhân vật phải `them` lại ở mỗi đoạn, cùng chiều chạy trên màn hình.
- Hiệu ứng giữa hai đoạn ghi ở `vao` (kèm `trong`, `mau`, `huong` nếu cần), không gọi `p.chuyen` ở đó.
- `tu`, `den`, `noi`, tiếng trong hàm tính theo giờ của đoạn. Bảng phân cảnh và `xem_thu` tính theo giờ của cả phim.
- Nhạc xuyên suốt: gọi `p.nhac` cùng tên ở mọi đoạn, app nối liền.

## 8. Đồ vật và ảnh
Chỉ dùng mã có trong lời nhắc: món của người dùng, và mục ĐỒ VẬT CÓ SẴN của app (tự đặt khi câu chuyện nhắc hay cần). Món ghi "bắt buộc" phải thấy rõ ít nhất 1,5 giây.
- `p.do_vat('dv_...', s, ngang, cao=0, co=1, xoay=0, theo=None)`: cạnh đường thì `|ngang|` từ 5 cộng nửa bề ngang món đồ ở đường rừng, từ 7 cộng nửa bề ngang ở phố để nằm trọn trên vỉa hè; trên cầu phố (mét 412-500) 6,5 đến 9, cầu gỗ (mét 377-390) không có lề, đừng đặt đồ to; `theo=nv` là gắn vào xe, khi đó `s`, `ngang`, `cao` tính từ xe (chở trên nóc xe biết nói thì `cao` bằng chiều cao xe; xe thú không có nóc). Trả về tọa độ để đưa vào `nhin` của `p.may_dung`.
- `p.tam_anh('ha_...', s, ngang, rong=4)`: biển cạnh đường; `ngang=0` là băng rôn trên cao.
- Máy quay mặt nhân vật thì nhìn ngược chiều chạy: đặt món ở `s` của xe lúc nhắc tới nó **trừ** 5 đến 10 m, `xoay=0`. Quay từ sau lưng thì **cộng** 6 đến 10 m, `xoay=180`.
- Không có mã thì đừng gọi. Người dùng nhắc món không có trong cả hai danh sách thì bảo họ thêm ở Kho tài nguyên.

## 9. Âm thanh
Lời nhắc ghi giọng đọc và tiếng tự động đang bật hay tắt.
- **Người dùng xin tiếng gì thì phải có đúng tiếng đó**, kể cả khi tiếng tự động tắt.
- **Tiếng tự động bật**: động cơ, phanh, vụt, nền đã có, không đặt lại. Thêm một bản nhạc và 2 đến 4 tiếng điểm cho mỗi 10 giây.
- **Tắt và người dùng không xin**: không thêm tiếng gì.

`p.am(tên, t, to=1, dai=None, toc=1, nv=None)` một tiếng, `nv` là tiếng của ai · `p.nen(tên, tu=0, den=None, to=.35, nv=None)` nền · `p.nhac(tên, tu=0, den=None, to=.3)` nhạc, tự nhỏ khi có lời · `p.tu_dong(dong_co=True, phanh=True, vut=True, nen=True)` chỉ ghi thứ muốn đổi.

| Loại | Tên |
|---|---|
| Còi, xe | `coi_xe coi_tai coi_vui coi_cap_cuu coi_tau coi_tau_thuy chuong_xe_dap dong_co dong_co_to xe_may no_may tang_toc phanh_gap phanh_hoi vut_qua xi_nhan` |
| Ngộ nghĩnh | `boing lo_xo pop nhay roi vut truot_len truot_xuong chong_mat coc_dau` |
| Nổ, vỡ | `tieng_no bum_khoi va_cham loang_xoang kinh_vo sam` |
| Trò chơi | `nhat_xu nang_cap phep_thuat dung sai trong_don ta_da` |
| Đời thường | `nuoc_ban giot_nuoc buoc_chan go_cua chuong chuong_cua dien_thoai dong_ho cua_ket vo_tay reo_ho cuoi ngay hit_ha` |
| Con vật | `ho_gam gau_gam meo_keu cho_sua bo_keu vit_keu ga_gay ech_keu chuot_chit voi_keu chim_hot` |
| Lạ | `robot_noi dia_bay tia_nang_luong lua_chay` |
| Nền | `rung_chim suoi mua mua_giong gio pho_xa dem_de bien le_hoi cho_dong nong_trai hang_dong trong_xe san_van_dong` |
| Nhạc | `nhac_vui nhac_ruot_duoi nhac_hoi_hop nhac_diu_dang nhac_buon nhac_chien_thang nhac_bi_an nhac_le_hoi nhac_hai_huoc nhac_phieu_luu nhac_hu_ngu`; đầy đặn hơn, hợp phim trẻ em: `nhac_nhi_mo_man nhac_nhi_chu_de nhac_nhi_duoi nhac_nhi_ron_ren nhac_nhi_buon nhac_nhi_mung` |

| Người dùng xin | Viết |
|---|---|
| xe chạy, rú ga, động cơ | `p.tu_dong(dong_co=True)`, xe tăng tốc thật; một xe thôi thì `p.nen('dong_co', nv=ho, to=.8)` |
| phanh két, vụt qua | `p.tu_dong(phanh=True, vut=True)` cùng `nv.phanh`, cú `vut_qua` |
| bíp còi | `p.am('coi_xe', 2, nv=lam)`; người kia giật mình sau 0,2 giây |
| nổ | cùng một giây: `p.am('tieng_no', 3)`, `p.hieu_ung(3, 'no', tai=...)`, `giat_minh` |
| gầm | `p.am('ho_gam', 1, nv=ho)` cùng `ham=.9`, `dau_gat=-1` |

Mỗi tiếng đúng giây việc xảy ra trong hình, không đè lên lời, mỗi lúc một tiếng nổi bật. Một bản nhạc cho cả phim. Chưa có tên hợp thì `p.tao_am`, xem `app/TRA_CUU.md`. Bạn không nghe được phim: nói cho người dùng biết đã đặt tiếng gì.

## 10. Soi trước khi giao
Trên `xem_dai.png`:
- [ ] Bịt chữ đi, nhìn dải ảnh vẫn hiểu chuyện
- [ ] Hàng đầu đã có hành động hoặc nét mặt mạnh
- [ ] Mỗi `giat_minh`, đổi nét mặt, `bieu_tuong`, trò đùa đều rơi vào cú đang quay đúng người đó: đối chiếu giây của từng lệnh với bảng CÚ. Ai phản ứng thì cắt sang người ấy
- [ ] Không cú nào đứng yên quá 1 giây sau câu nói mà không có gì mới, trừ chỗ lặng có chủ ý
- [ ] Hai hàng liền nhau khác hẳn; hàng dài quá 3 giây thì ba ảnh phải khác nhau
- [ ] Người nói đang ở trong hình, thấy trọn mặt, mặt cao từ một phần ba khung. Cú cho thấy nơi chốn thì nhân vật nhỏ cũng được
- [ ] Không xe chồng xe, không cây, cột, chữ che mặt; cả phim xe chạy một chiều trên màn hình, trừ lúc quay đầu, lùi có chủ ý
- [ ] Đủ nhân vật, bối cảnh, lời thoại, đồ vật, tiếng mà người dùng yêu cầu
- [ ] Khung cuối là hình đáng nhớ, không phải xe đang chạy

Hình sai: đổi `kieu`, `co` trước, rồi `goc`. Ba vòng chưa ưng thì giao bản tốt nhất và nói thật.

**Lần sửa.** Góp ý một chỗ thì chỉ sửa chỗ đó. Góp ý cả phim ("nhạt", "chậm", "chưa hay") thì phân cảnh lại từ đầu, giữ nhân vật, bối cảnh, lời thoại, cốt chuyện.

## 11. Chương của phim dài

Phim dài hơn 30 giây được chia chương, mỗi chương một canh.py. Lời nhắc có mục PHIM DÀI thì cảnh đang viết là một chương:

- Đọc kỹ dàn ý, chương trước kết ở đâu, chương này phải kết ở đâu, chương sau mở thế nào. Có ảnh cuoi.jpg của chương trước thì mở xem.
- Giờ trong cảnh tính từ 0 của chương. Đường cũng tính lại từ đầu: mọi xe nằm trong mét 5 đến 595 suốt chương.
- Nối thẳng (cắt) và cùng nơi: cú đầu khác hẳn cỡ hoặc góc so với cú cuối chương trước; nhân vật giữ làn, chiều chạy, tốc độ, nét mặt, vật đang cầm.
- Không gọi p.chuyen ở giây 0 và ở giây cuối chương: app tự đóng mở hình theo dàn ý và bỏ qua lệnh đặt ở hai chỗ đó. Chương đầu được mở phim bằng hiệu ứng, chương cuối được kết phim bằng hiệu ứng.
- Không gọi p.nhac khi lời nhắc nói app đã đặt nhạc. Nhạc và tiếng nền cùng tên ở hai chương liền nhau tự chạy tiếp không đứt; tiếng động ở cuối chương vang tối đa 5 giây sang chương sau. Lời nói phải xong trước khi hết chương.
- Không chào hỏi, giới thiệu lại nhân vật, không kết chuyện ở chương giữa.
- Mã xem thử của chương có đuôi c0001, c0002...: chép đúng mã ghi ở dòng Mã việc.
- Chương trước nối bằng hiệu ứng thì cuoi.jpg là hình lúc hiệu ứng chưa che, khoảng 1 giây trước khi hết chương.
- Nối thẳng mà cùng một xe thì tiếng máy tự chạy liền qua ranh giới; giữ đúng tốc độ như lúc hết chương trước để tiếng máy không đổi giọng đột ngột.
- Dàn ý có dòng "Sau đó đã sửa" thì phim đang có đã khác phần tả ở trước: tin dòng đó và canh.py.

## 12. Chưa làm được
Nói thật trong một câu và làm ngay bản gần nhất. Không tự dựng mô hình.

| Xin | Làm thay |
|---|---|
| người, con vật, đồ vật không có trong mẫu | dò lại đủ danh sách trong `app/DIEN_VIEN.md` (có thể mang tên khác: hà mã, trâu, cua...). Thật sự không có thì lấy mẫu cùng dáng, đổi màu, và nói rõ trong câu trả lời đã thay con gì bằng con gì; mời người dùng tạo riêng ở Kho tài nguyên. Món đồ nhỏ không biết nói (khăn, lá thư, tấm lưới...) thì kể bằng động tác, hiệu ứng, lời thoại; đừng lấy một nhân vật có mặt, có chân đóng thay |
| lặn dưới biển, vũ trụ | cảnh bên bờ biển ở `mau_dao_dua`; `mau_pha_le` |
| tai nạn, lật xe, cháy nhà | húc vui bằng `a.va(b, t)`, suýt đâm, nổ khói hoạt hình; không ai đau |
| đồ vật tự bay | đồ vật đứng yên hoặc gắn trên xe |
| phụ đề, logo, màn mở đầu | app tự ghép theo lựa chọn trên màn hình, không viết trong cảnh |
| bài hát, giọng người có thật | nhạc app, giọng nhân vật |
| bạo lực, dọa trẻ, xúc phạm | từ chối nhẹ, gợi ý bản vui |
| phim dài hơn độ dài được giao | làm đoạn hay nhất, đề nghị làm tiếp phần sau |
