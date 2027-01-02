# Bộ quy tắc dựng nhân vật, xe, quái vật của NTV

Người dùng chốt 02/01/2027. **Phong cách: Stylized 3D Cartoon, vật liệu cao cấp như đồ chơi xịn.** Áp dụng mọi thứ thấy trong phim. Học từ xe quái thú mẫu và 4 xe người dùng làm thêm (`xe_quai_thu_3d/` ở nhánh `claude/wizardly-bohr-ei6mqf`: mã dựng `tv2.py`, `xe_buyt.py`, `xe_ham_doc.py`, `xe_can_cau.py`, `xe_co_gia.py`).
Mẫu là để học CHẤT LƯỢNG và CÁCH DỰNG. Không biến mọi nhân vật thành xe bánh lớn, sừng, nanh.

## A. Luật bắt buộc
1. **Nét, căng, mịn, không vỡ nét ở 1080p.** Xem ở đúng 1920x1080, cả cú cận mặt: không thấy mặt gãy trên đường cong, không răng cưa ở mép sơn, không nhòe hình dán, không nhấp nháy khi chuyển động.
2. **Quái vật, xe hay không phải xe, mặc định to gấp 2 đến 3 lần nhân vật thường cùng loại.** Người dùng không phải nhắc. Chỉ làm nhỏ khi lời kể nói rõ (quái vật con, quái vật tí hon, bạn nhỏ dễ thương).
3. **Mỗi con một dáng, một mặt.** Không lấy lại nguyên mặt, bộ lốp của con cũ rồi đổi màu.
4. **Nguyên bản.** Không chép nhân vật, lô gô, chữ của phim, hãng, trường học có thật.
5. **Vật liệu nhìn là biết:** sơn, crôm, cao su, kính, da, vải, lông, xương, gỉ mỗi thứ một kiểu phản chiếu.
6. **Màu sạch:** 2 đến 4 màu, mỗi màu một việc; không ám màu cảnh, không bệt, không xỉn.
7. Mã, tên nhân vật đã có giữ nguyên. Mỗi nhóm một mẫu cho người dùng duyệt.

## B. Chọn hướng theo câu chuyện
| | Hiền, vui | Quái vật khổng lồ |
|---|---|---|
| Cỡ | bằng đồng loại | gấp 2 đến 3 lần |
| Khối chính | tròn, mập, mép bo lớn | nêm, góc xếch, vai rộng, nặng phía trước |
| Mắt | to, tròn, lộ gần hết tròng, 2 đốm sáng | dẹt, xếch, mày dày đè lên; con ngươi khe hoặc nhỏ; có thể phát sáng |
| Mày | cong, cách xa mắt | xếch 20 đến 30 độ, chúc vào giữa |
| Miệng | nhỏ tới vừa, khóe cong, răng đều | rộng gần bằng mặt, lòng tối sâu, răng dài ngắn so le |
| Màu | sáng, ấm | một màu mạnh + đen hoặc thép + một màu phát sáng |
| Bề mặt | sơn mới, bóng | được phép xước, gỉ, bùn ở mép và gầm |
| Chuyển động | nảy, nhún | nặng, chậm, trễ; đất rung, khói, bụi |
| Máy quay | ngang mắt | thấp, ngước lên; có người hoặc xe thường đứng cạnh để thấy cỡ |
Ở giữa hai hướng vẫn có: dữ mà buồn cười, to mà hiền, nhỏ mà láu. Lấy cột nào theo tính cách ghi trong lời kể.

## C. Thư viện phong cách (trộn bộ phận được, không chép nguyên con)
| Phong cách | Nhận ra nhờ | Học được gì |
|---|---|---|
| **Quái Lửa**: xe đua quỷ | sơn đỏ bóng, hình lửa 3 lớp, động cơ lộ, sừng, lốp gai | sơn bóng đi với crôm; kính lái là cặp mày thứ hai |
| **Buýt Ác Mộng**: máy móc nổi loạn | buýt 3 cầu, mũi xe là hàm trên, tay cơ khí cầm cưa đĩa, tay cẩu có vuốt, lưỡi dài, cửa sổ đỏ rực có song, vây gai dọc nóc | lấy công năng của xe (mũi, cửa, tay máy) biến thành mặt, tay; giáp xếp lớp, khớp tròn có xi lanh |
| **Hàm Độc**: thú săn mồi | cả thân trước là cái hàm há, mắt nhỏ nằm cao, răng nhựa trong ngả xanh, khung sườn hở thấy ruột phát sáng, sơn loang hai màu | một bộ phận chiếm nửa hình; hai màu tương phản + màu độc; ống xả thành kèn |
| **Võ Sĩ Cọp**: to xác buồn cười | cabin nhỏ trên bánh máy cày khổng lồ, mặt lim dim, môi dày, nanh mọc ngược, sọc vằn, cần cẩu đồng treo chùy gai | lệch tỉ lệ cực mạnh tạo hài; mặt ít răng vẫn dữ |
| **Bác Đỏ**: cổ xưa gắt gỏng | bán tải đời cũ sơn bạc màu, mắt trong kính lái, răng mạ crôm là lưới tản nhiệt, gương cổ lò xo | kể tuổi bằng vết mòn; biến chi tiết có sẵn thành nét mặt |
| **Xe biết nói hiền** (Bác Buýt) | thân bo tròn, viền crôm, mắt đèn to, ria, gioăng kính | sạch, ấm, chi tiết kim loại nhỏ làm sang |
| **Đá, núi sống** | khối đá xếp lớp, kẽ nứt phát sáng, rêu, tay dài chấm đất | khối lớn ít chi tiết, khe sáng dẫn mắt |
| **Biển sâu** | da trơn ướt bóng, đèn lồng trước trán, răng kim mảnh, bụng nhạt | phủ bóng mạnh, phát sáng chấm nhỏ |
| **Côn trùng giáp** | vỏ cứng óng, nhiều chân, hàm kìm, mắt kép | vỏ bóng chia mảnh, khớp mảnh bên trong |
| **Rồng, khủng long** | vảy lớn ở lưng, da mịn ở bụng, sừng ngà, cánh màng | vảy to nhỏ dần, không rải đều |
| **Thạch, nhớt** | trong mờ, có vật trôi bên trong, nhỏ giọt | trong suốt + viền sáng, hình luôn đổi |
| **Cây, rừng quái** | vỏ cây nứt, rễ thành chân, lá là tóc, mắt hốc phát sáng | thớ dọc theo thân, rêu chỗ ẩm |
| **Lông khổng lồ** | lông dài xõa che nửa mắt, tay to, sừng cùn | lông thành mảng lớn, ngọn sáng gốc tối |

**Công thức ra con mới:** 1 khung (buýt, bán tải, cẩu, xe bồn, xe ủi, tàu, người khổng lồ, bốn chân, bò sát, bay) + 1 kiểu mặt + 1 vũ khí hoặc nét riêng nhìn xa nhận ra + 1 bộ màu + 1 mức cũ mới + 1 tính cách. Đổi ít nhất 4 trong 6 so với con gần giống nhất.

## D. Cách dựng
1. **Thân:** loft siêu elip số mũ 3 đến 5,5 (hộp bo), 64 đến 110 lát, 120 đến 180 điểm mỗi vòng, bo hai đầu. Không ghép thân từ khối hộp thô.
2. **Mọi cạnh cứng đều vát** 2 đến 7 cm, 2 đến 3 đoạn, pháp tuyến theo mặt lớn. Vệt sáng chạy theo cạnh là thứ làm vật trông mịn và đắt.
3. **Chi tiết dán theo mặt cong thật** (bắn tia xuống thân rồi nhô ra 4 đến 50 mm): nẹp, sọc, kính, đinh tán, khung cửa. Không để hở, không chìm.
4. **Ba tầng chi tiết:** khối lớn đọc từ xa, khối vừa (giáp, vè, mâm), chi tiết nhỏ (đinh, ốc, mối nối, gioăng). Chỗ nhiều chi tiết nằm cạnh chỗ trơn để mắt nghỉ; dồn chi tiết về mặt.
5. **Lốp có gai thật** đùn từ mặt lốp, hai hàng so le, gai ôm xuống hông. Mỗi loại xe một kiểu gai và mâm: máy cày, đường trường, khổng lồ; mâm dập, lỗ, gai, thùng, nan.
6. **Máy móc có lý:** tay máy gồm khớp tròn, lõi đen, giáp bọc ngoài, xi lanh; xe cao thì thấy cầu, giảm xóc lò xo, khung gầm.
7. **Răng, sừng, vuốt:** ống thon 5 đoạn, gốc phình, ngọn cong, có lợi hoặc đế kim loại ở chân. Dài ngắn không đều.
8. **Hình dán, sơn nhiều màu:** chẻ lưới theo nét hoặc hình từ 2048 trở lên. Không tô màu theo đỉnh trên lưới thưa.
9. **Vết cũ có luật:** xước ở cạnh lồi, gỉ loang từ mối nối, bùn từ dưới lên; không rải đều. Nhân vật hiền thì sạch.

## E. Vật liệu
| | Màu mẫu | Nhám | Kim loại | Phủ bóng |
|---|---|---|---|---|
| Sơn bóng | #c8141b | .30 | 0 | 1 (nhám lớp phủ .08) |
| Sơn cũ | #f0b400 | .42 tới .55 | 0 | .1 tới .3 |
| Crôm | #b9bec8 | .20 | 1 | 0 |
| Thép tối | #3a3d46 | .38 | .9 | 0 |
| Thép gỉ | #a8a9ac, gỉ #7d4a30 | .36 tới .55 | .6 tới .85 | 0 |
| Lốp | #1d1d21, mặt lăn ám bùn #3a3532 | .80 | 0 | 0 |
| Răng, ngà | #f6ecd2 | .35 | 0 | .5 |
| Răng nhựa độc | #dfe8a0 | .30 | 0 | .6 |
| Kính | #0c1422 | .06 | 0 | 1 |
| Lưỡi, lợi | #d01420 | .28 | 0 | .7 |
| Mắt phát sáng | #ff6a08 tới #ffd23a | .3 | 0 | phát sáng, nhiều vòng màu lồng nhau |
| Da người | theo nhân vật | .44 | 0 | .16 |
| Tóc | theo nhân vật | .46 | 0 | .22 |
| Vải | theo nhân vật | .80 tới .85 | 0 | 0 |

## F. Ánh sáng và màu
- Kim loại, sơn bóng cần thứ để soi: đèn mảng mềm + đèn viền phía sau (đã có trong `ve.js`: mangDen, phongChup).
- Da, vải, sơn sáng chỉ nhận độ sáng tối của cảnh, không nhận màu cảnh.
- Nền khác tông với nhân vật. Cảnh quái vật: chiều muộn, đêm, khói; nhân vật vẫn đủ sáng để đọc mặt.

## G. Kiểm trước khi giao
1. Chụp `NTV_VE_THEM="nhe=0"` ở **1920x1080**: toàn thân, cận mặt, cận chi tiết, lúc há miệng, lúc chớp mắt. Soi ở cỡ thật 100%, không xem ảnh thu nhỏ.
2. Quái vật: một ảnh có người hoặc xe thường đứng cạnh, đo được từ 2 đến 3 lần.
3. Một đoạn phim ngắn chuyển động: không nhấp nháy, không rách lưới, không xuyên nhau.
4. Đặt cạnh ba con gần giống nhất: nhìn bóng đen cũng phân biệt được.
5. Xe thường dưới 250 nghìn tam giác, quái vật khổng lồ dưới 400 nghìn; cú xa dùng bản nhẹ.
