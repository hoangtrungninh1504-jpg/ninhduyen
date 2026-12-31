# Động tác nhân vật: hợp đồng giữa các phần

Phần 1 là định dạng tệp để phiên khác đưa động tác bắt từ video vào app. Phần này **đã chốt**; thêm trường mới thì được, không đổi nghĩa trường cũ.
Mã đọc: `nguon/dong_tac_ngoai.py` (đang làm). Bài kiểm: `app/test/dong_tac.test.mjs` (đang làm).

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
`tin` từ 0 đến 1. App coi trọng khớp theo độ tin; dưới 0,3 là không thấy và được nội suy từ khung trước, sau. Khung nào mất cả hai vai hoặc cả hai hông thì cả dáng được nội suy; mất liền hơn 2 giây thì app báo và cắt bỏ ở đó.
Bên bắt động tác **không cần** làm mượt mạnh tay, chống trượt chân hay sửa tay chân dài ngắn thất thường: app làm việc đó. Chỉ cần không bỏ khung, không đổi thứ tự khớp.

### App sẽ làm gì với tệp này
1. Kiểm khuôn tệp, báo lỗi bằng tiếng Việt, không chạy gì trong tệp.
2. Bù khớp khuất, làm mượt, giữ độ dài xương không đổi.
3. Đổi thành **góc xương và đích tay chân tính theo tỉ lệ**, nên đưa sang được nhân vật cao, lùn, đầu to, tay ngắn, robot, và thú đứng hai chân.
4. Tìm lúc bàn chân chạm đất rồi giữ yên bàn chân, sửa xuyên thân, khớp quá tầm, chìm đất.

### Quy tắc nội dung
Chỉ nhận dáng chuyển động, không nhận mặt hay danh tính. Tệp không kèm hình, tên người hay đường dẫn trên máy người dùng.

## 2. Nhân vật có tay chân (mốc 1, còn thay đổi)
```python
na = p.dien_vien('na', s=94, ngang=.6)      # na (người), tho (thú hai chân), cun (bốn chân), bip (robot)
na.di(0, s=97)                              # đi tới mét 97; kieu='chay', 'ron_ren', 'nhun_nhay', 'hung_dung', 'met'
na.quay(3, 90); na.lam(3.5, 'lac_hong', den=8, bpm=120); na.cam_xuc(3.5, {'vui': .7, 'ngac_nhien': .4})
na.lam(8, {0: dict(tay_P=(.4, .2, .7), ngon_P='xoe'), 1: dict(tay_P='hong')}, nhip=2, den=10)      # động tác tự viết theo nhịp
```
Tên kênh tư thế và đơn vị: đầu tệp `nguon/xuong.py`. Thư viện: `nguon/thu_vien_dt.py`. Nét mặt: `nguon/net_mat.py`.
Da theo xương: `nguon/da_xuong.py` ghi, `app/web3d/ve.js` (nhánh `XUONG`) vẽ.
