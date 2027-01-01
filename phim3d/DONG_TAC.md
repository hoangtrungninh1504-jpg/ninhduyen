# Động tác nhân vật: hợp đồng giữa các phần

Phần 1 là định dạng tệp để phiên khác đưa động tác bắt từ video vào app. Phần này **đã chốt**; thêm trường mới thì được, không đổi nghĩa trường cũ.
Mã đọc: `nguon/dong_tac_ngoai.py`. Bài kiểm: `app/test/dong_tac.test.mjs`, `app/test/kiem_ghep.py tep`.

## 1. Tệp động tác 33 khớp: `*.dongtac.json`

Một người trong một tệp. UTF-8, chỉ dữ liệu.

```json
{
  "loai": "ntv_dong_tac", "phien_ban": 1,
  "ten": "Vẫy tay chào",
  "fps": 24,
  "he_truc": "app",
  "khop": [ [[x, y, z, tin], ... 33 khớp], ... mỗi khung một dòng ],
  "goc": [[x, y, z], ... mỗi khung],
  "bpm": 120, "nhip_dau": 0.35,
  "lap": false,
  "guong": false,
  "nguon": "tự quay"
}
```

| Trường | Bắt buộc | Nghĩa |
|---|---|---|
| `loai`, `phien_ban` | có | đúng `"ntv_dong_tac"` và `1` |
| `fps` | có | luôn là `24`. Video 25, 30, 60 hình: bên bắt động tác nội suy về 24 trước khi ghi |
| `he_truc` | có | `"app"` hoặc `"anh"`, xem dưới |
| `khop` | có | `N` khung x 33 khớp x 4 số `[x, y, z, tin]`. `N` từ 2 đến 7200 (5 phút). Khớp không thấy: `null` cho cả khớp, hoặc `tin` = 0. Không ghi NaN |
| `goc` | không | chỗ của **giữa hai khớp hông** trong không gian ở mỗi khung, cùng hệ trục, mét. Có thì nhân vật đi lại đúng như video; vắng thì app tự suy từ bàn chân đang chạm đất |
| `ten`, `nguon` | không | tên cho người xem; động tác lấy ở đâu |
| `bpm`, `nhip_dau` | không | nhạc của đoạn: số nhịp mỗi phút và giây rơi vào nhịp đầu tiên, để app co giãn cho khớp nhạc khác |
| `lap` | không | `true`: khung cuối nối êm về khung đầu, app lặp được |
| `ngon` | không | ngón tay: `{"T": [...], "P": [...]}`, mỗi khung `[cái, trỏ, giữa, áp út, út, tin]` hoặc `null`; 0 duỗi, 1 nắm |
| `net_mat` | không | `{nut: [tên...], gia_tri: [mỗi khung một dãy số hoặc null]}`; nhân vật diễn theo luôn khi gọi `lam` |
| `bat_dau`, `cu`, `nua_tren` | không | giây của video: đầu tệp, các cú máy, quãng chỉ thấy nửa người trên (app cho chân đứng yên) |
| `guong` | không | `true`: video đã bị lật gương (camera trước), app đổi trái phải lại |

### Đơn vị và hệ trục
Khớp tính bằng **mét, cỡ người thật** (chiều cao bao nhiêu cũng được, app tự đo rồi quy về nhân vật). Tỉ lệ phải giữ nguyên suốt tệp.

- `"app"`: giống mọi thứ trong app. **Z lên, người đứng yên quay mặt về -Y, tay TRÁI của người ở phía +X.** Không cần đặt chân đúng z = 0, app tự tìm mặt đất.
- `"anh"`: số thô kiểu "world landmarks" của bộ nhận dáng: **x sang phải ảnh, y xuống dưới, z ra xa máy quay**, gốc ở giữa hai hông. App đổi thành `(x, z, -y)`. Người quay mặt vào máy thì tay trái ở phía phải ảnh, nên phép đổi này cho đúng hệ `"app"` mà không phải lật.
  Không dùng tọa độ điểm ảnh 0..1 của ảnh: chúng bị méo theo khung hình và không có chiều sâu thật.

### Thứ tự 33 khớp
Trái, phải là của **người trong video**.

| Số | Khớp | Số | Khớp | Số | Khớp |
|---|---|---|---|---|---|
| 0 | mũi | 11 | vai trái | 22 | ngón cái phải |
| 1 | mắt trái, góc trong | 12 | vai phải | 23 | hông trái |
| 2 | mắt trái | 13 | khuỷu trái | 24 | hông phải |
| 3 | mắt trái, góc ngoài | 14 | khuỷu phải | 25 | gối trái |
| 4 | mắt phải, góc trong | 15 | cổ tay trái | 26 | gối phải |
| 5 | mắt phải | 16 | cổ tay phải | 27 | cổ chân trái |
| 6 | mắt phải, góc ngoài | 17 | ngón út trái | 28 | cổ chân phải |
| 7 | tai trái | 18 | ngón út phải | 29 | gót trái |
| 8 | tai phải | 19 | ngón trỏ trái | 30 | gót phải |
| 9 | khóe miệng trái | 20 | ngón trỏ phải | 31 | mũi chân trái |
| 10 | khóe miệng phải | 21 | ngón cái trái | 32 | mũi chân phải |

### Độ tin
`tin` từ 0 đến 1. App coi trọng khớp theo độ tin; dưới 0,3 là không thấy và được nội suy từ khung trước, sau. Khung nào mất cả hai vai hoặc cả hai hông thì cả dáng được nội suy; mất liền hơn 2 giây thì app báo và cho đứng giữ dáng, mất tới hết tệp thì cắt ở đó.
Bên bắt động tác **không cần** làm mượt mạnh tay, chống trượt chân hay sửa tay chân dài ngắn thất thường: app làm việc đó. Chỉ cần không bỏ khung, không đổi thứ tự khớp.

### App sẽ làm gì với tệp này
1. Kiểm khuôn tệp, báo lỗi bằng tiếng Việt, không chạy gì trong tệp.
2. Bù khớp khuất, làm mượt, giữ độ dài xương không đổi.
3. Đổi thành **góc xương và đích tay chân tính theo tỉ lệ**, nên đưa sang được nhân vật cao, lùn, đầu to, tay ngắn, robot, và thú đứng hai chân.
4. Tìm lúc bàn chân chạm đất rồi giữ yên bàn chân (trôi xa thì thành một bước nhỏ), sửa xuyên thân, khớp quá tầm, chìm đất.
5. Qua chỗ cắt máy: giữ nguyên chỗ đứng và hướng người, báo giây và góc lệch để đổi chỗ đặt máy. Người khuất giữa chừng thì đứng giữ dáng, phần sau vẫn dùng.

### Quy tắc nội dung
Chỉ nhận dáng chuyển động, không nhận mặt hay danh tính. Tệp không kèm hình, tên người hay đường dẫn trên máy người dùng.

## 2. Nhân vật có tay chân: phần nào nằm ở đâu
Cách dùng trong cảnh, đủ tên mẫu và động tác: `app/DIEN_VIEN.md` (Claude đọc tệp này khi viết phim). Hợp đồng giữa các phần: `DOT_2.md`.

| Tệp | Việc |
|---|---|
| `nguon/kho_nv.py` | tìm nhân vật theo mã, tên, hoặc công thức; mẫu ở `nguoi.py`, `con_vat.py`, `may_moc.py` |
| `nguon/nv_ghep.py` | đổi nhân vật và động tác theo hợp đồng sang bộ xương, kênh tư thế chung |
| `nguon/xuong.py` | bộ xương, tay chân với tới đích, lò xo đuôi tai tóc; tên kênh và đơn vị ghi ở đầu tệp |
| `nguon/dien_vien.py` | `di`, `quay`, `lam`, `dien`, `cam_xuc`; nhảy theo nhạc, hát, làm chung; tự kiểm |
| `nguon/da_xuong.py`, `app/web3d/ve.js` nhánh `XUONG` | da uốn theo xương khi vẽ nhanh |
| `nguon/kho_dem.py` `nhan_vat()` | cất nhân vật đã nặn, lần sau nạp trong khoảng một phần tư giây |

Tệp động tác bắt từ video: đặt cạnh `canh.py` rồi gọi `nv.lam(2, 'nhay.dongtac.json')`. Nhân vật phải có hai tay hai chân.
