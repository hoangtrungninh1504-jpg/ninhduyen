# Bắt chuyển động từ video (`nguon/cover_dong_tac.py`)

Đưa vào một video, lấy ra mỗi người một tệp `dong_tac/<số>.dongtac.json` (33 khớp, 24 hình mỗi giây, đúng `DONG_TAC.md`) và `dong_tac/bao_cao.json`.
Chạy bằng CPU, nên máy có card NVIDIA, AMD, Intel hay không card đều như nhau. Không gửi gì ra mạng (đã theo dõi bằng `strace`: 0 lần gọi mạng).
Chỉ lấy dáng: không nhận danh tính, không ghi hình hay mốc khuôn mặt ra tệp. Người trong cùng video được phân biệt bằng chỗ đứng và màu quần áo; màu đó chỉ nằm trong bộ nhớ lúc chạy.

```
python cover_dong_tac.py --tai [thư mục]     tải mô hình (75 MB; bỏ bản vừa thì 65 MB), đối chiếu SHA-256
python cover_dong_tac.py --kiem [thư mục]    in {"buoc":"kiem","thieu":[...]}; mã thoát 1 nếu còn thiếu
python cover_dong_tac.py <video> <cover/mã> [--chat nhanh|chuan|ky] [--nguoi 4] [--goc_nhin 58] [--tu giây] [--den giây] [--khong_tay] [--khong_mat] [--mo_hinh thư mục]
```
Chỗ để mô hình: `--mo_hinh`, hoặc biến `NTV_DANG_NGUOI`, hoặc `bo_chay/dang_nguoi`. Tệp để nguyên tên gốc, không cần giải nén `.task`; `pose_landmarker_full.task` chỉ cần khi chọn `--chat nhanh`.
Cần thêm một gói `ai-edge-litert==2.5.1`: giải nén tệp `.whl` vào một thư mục rồi trỏ `PYTHONPATH` tới đó là đủ, không cần pip và không cần gói đi kèm nào khác (numpy, scipy, ffmpeg app đã có; đã thử trên Linux). Đường dẫn tải: Windows `https://files.pythonhosted.org/packages/41/6e/7f6061a59175adb5473c66e68dfa67a50ec6e554a7b18f46a978fad0a43c/ai_edge_litert-2.5.1-cp313-cp313-win_amd64.whl`, Linux `https://files.pythonhosted.org/packages/a0/b8/a3e0d6fd9e80f8ffdf3bfc879cac57c86b547cbd485f6023ef25e1923470/ai_edge_litert-2.5.1-cp313-cp313-manylinux_2_27_x86_64.whl`.
Có `<cover/mã>/hinh.json` thì dùng chỗ cắt trong đó, không thì tự tìm.

## Trường thêm trong tệp động tác
Không đổi nghĩa trường cũ; phần đọc nào không biết thì bỏ qua được.

| Trường | Nghĩa |
|---|---|
| `bat_dau` | khung đầu của tệp nằm ở giây nào trong video |
| `cu` | các cú máy của người này: `{tu, den, may, ngua, chac_dung, ngang_hinh}`, giây của video. `ngang_hinh`: lúc mới vào cú người đứng ở đâu trên hình, 0 mép trái, 1 mép phải. `may`: `dung_yen`, `lia` (máy xoay), `di_theo` (máy chạy theo), `phong`, `khong_ro`. **Qua chỗ cắt, `goc` bắt đầu lại từ (0, 0)** và hướng người tính theo máy quay mới, nên đừng nối `goc` hay làm mượt qua ranh giới cú |
| `khong_dung` | `{tu, den, ly_do}`: đoạn không dùng được |
| `nua_tren` | `{tu, den}`: chỉ thấy nửa người trên, chân là đoán. Ở các đoạn này hông được nâng tin lên 0,35 và khớp khuất trong hình lên 0,31 để bên nhận dùng chỗ đoán thay vì bỏ trống |
| `ngon` | `{"T": [...], "P": [...]}`, mỗi khung `[cái, trỏ, giữa, nhẫn, út, tin]` hoặc `null`; 0 duỗi, 1 nắm |
| `net_mat` | `{nut: [may, cuoi, ham, tron, nham_mat, nhin_x, nhin_z, buon], gia_tri: [mỗi khung 8 số hoặc null]}`. `nhin_x` dương là nhìn về bên trái của nhân vật, `nhin_z` dương là nhìn lên |

`bao_cao.json`: `{so_khung, dai, cu, ghi_chu, nguoi: [{so, tep, bat_dau, dai, tin, chac_dung_nguoi, dung_duoc, khong_dung, nua_tren, cu, ...}]}`. `ghi_chu` là câu tiếng Việt để hiện thẳng cho người dùng.

## Công cụ đã chọn
| Thứ | Giấy phép | Nơi tải | Cỡ | SHA-256 |
|---|---|---|---|---|
| ai-edge-litert 2.5.1, Windows, Python 3.13 | Apache 2.0 | PyPI | 19,5 MB | `647a829f5b201d4056ea8b975c587dbfbbc621dc060fb5f40668c81665dcab3c` |
| ai-edge-litert 2.5.1, Linux x86_64 | Apache 2.0 | PyPI | 20,4 MB (52 MB khi giải nén) | `e342ed1246b72c7bf449c8618b2ac01ba8fd4469f0b68afe70f4fd81436b14b1` |
| Dáng người, bản lớn `pose_landmarker_heavy.task` | Apache 2.0 (1) | `pose_landmarker/pose_landmarker_heavy/float16/1/` | 30,7 MB | `64437af838a65d18e5ba7a0d39b465540069bc8aae8308de3e318aad31fcbc7b` |
| Dáng người, bản vừa `pose_landmarker_full.task` | Apache 2.0 (1) | `pose_landmarker/pose_landmarker_full/float16/1/` | 9,4 MB | `5134a3aad27a58b93da0088d431f366da362b44e3ccfbe3462b3827a839011b1` |
| Bàn tay `hand_landmarker.task` | Apache 2.0 (2) | `hand_landmarker/hand_landmarker/float16/1/` | 7,8 MB | `fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1` |
| Nét mặt `face_landmarker.task` | Apache 2.0 (2) | `face_landmarker/face_landmarker/float16/1/` | 3,8 MB | `64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff` |
| Tìm người `efficientdet_lite2.tflite` | Apache 2.0 (3) | `object_detector/efficientdet_lite2/float32/1/` | 23,1 MB | `ad2abbf2b4e10585e15176fd7b5ef03c28dda959ae26fc142549fdd1814db91d` |

Đường dẫn mô hình nối sau `https://storage.googleapis.com/mediapipe-models/`. Apache 2.0 cho đóng gói kèm app bán hay kiếm tiền, phải kèm chữ giấy phép. (Cài bằng pip thì còn kéo theo flatbuffers, protobuf, ml_dtypes, tqdm, typing-extensions, backports.strenum; phần app dùng không nạp tới chúng.)

Độ chắc của giấy phép mô hình, nói đúng như tìm được:
1. Người của Google trả lời trong mediapipe issue #6306 rằng tệp `pose_landmarker_full.task` phát hành theo Apache 2. Thẻ mô hình BlazePose GHUM 3D (gồm cả bản lớn) cũng ghi Apache 2.0.
2. Thẻ mô hình Hand Tracking, Face Mesh V2, Blendshape V2 ghi Apache 2.0.
3. **Chưa có câu nào của Google nói riêng cho tệp này.** Căn cứ: mô hình gốc nằm trong kho `google/automl`, kho đó theo Apache 2.0. Nếu cần chắc hơn, thay bằng YOLOX (Megvii, kho Apache 2.0), đã tải thử chạy được nhưng phải thêm onnxruntime.
Đây là đọc giấy phép của người làm phần mềm, không phải ý kiến luật sư.

## Đã xem và không dùng
- **Gói `mediapipe` của Python**: từ 0.10.35 tự gửi số liệu sử dụng về Google, không có nút tắt; bản Linux còn đòi EGL. App chỉ lấy mô hình, tự viết phần cắt ô, giải mã, theo người. Đã so với gói gốc 1.5.0 (chạy trong vùng ngắt mạng) trên 12 hình: sai 4,7 điểm ảnh so với 5,0 của gói gốc; nét mặt lệch trung bình 0,02 tới 0,035.
- **RTMPose, RTMW3D**: mã Apache 2.0 nhưng học từ nhiều bộ dữ liệu, có Human3.6M; chưa xác nhận được quyền dùng kiếm tiền.
- **WHAM, GVHMR, TRAM, 4DHumans** và các thứ xuất ra SMPL: khuôn người SMPL cấm dùng kiếm tiền nếu không mua giấy phép riêng.

## Sai số đo được
Video thử tự dựng bằng bpy (`app/test/cover_dong_tac/dung_video.py`), 640x360, người hình khối có khớp thật biết trước. Sai khớp: trung bình 12 khớp lớn, trừ giữa hông, chỉnh một tỉ lệ chung. Mức `chuan`.

| Đoạn | Sai khớp (cm) | Hướng xương (độ) | Hướng mặt (độ) | Sai đường đi (cm) | Quãng đo / thật (m) |
|---|---|---|---|---|---|
| Đi ngang, máy yên | 7,1 | 9,7 | 5,2 | 5,0 | 3,07 / 3,25 |
| Đi chéo về phía máy | 5,5 | 7,2 | 4,1 | 9,0 | 2,89 / 3,25 |
| Nhảy cao | 7,3 | 10,0 | 12,3 | 3,2 | 0,68 / 0,71 |
| Xoay trọn 360 độ | 7,6 | 12,9 | 4,8 | 3,8 | đứng tại chỗ, đo 0,16 |
| Ngồi xuống ghế rồi đứng lên | 5,5 | 10,6 | 5,7 | 4,7 | 0,74 / 0,58 |
| Múa, máy trên cao chúc 31 độ | 8,4 | 14,3 | 5,5 | 1,7 | 0,23 / 0,24 |
| Nửa người trên, vẫy tay | 8,6 (chân là đoán) | 14,7 | 4,8 | 0,5 | đứng tại chỗ |
| Máy xoay theo người đi | 7,7 | 10,6 | 4,6 | 7,8 | 3,10 / 3,25 |
| Máy chạy song song người đi | 7,0 | 9,8 | 4,4 | 10,4 | 2,88 / 3,25 |
| Hai người đi qua nhau rồi cắt máy, người 1 | 7,3 | 9,6 | 6,6 | 6,2 | 2,99 / 3,17; 1,70 / 1,75 |
| Hai người, người 2 | 8,0 | 15,3 | 7,9 | 5,5 | 3,03 / 3,17; 1,47 / 1,75 |
| **Trung bình** | **7,3** | **11,3** | **6,0** | **4,9** | |

- Nhầm người: 0 khung ở đoạn hai người, qua cả lúc che nhau và chỗ cắt máy. Đoạn này hai người mặc khác màu.
- Rung thêm so với động tác thật: khoảng 0,2 cm mỗi khung.
- Trên sáu đoạn một người, máy đứng yên: `nhanh` 7,2 cm, `chuan` 6,9 cm, `ky` 6,6 cm.
- Góc nhìn ống kính app không biết nên lấy 58 độ, gần bằng video thử (58,7). Đoán sai thành 40 hoặc 75 độ thì dáng gần như không đổi, chỉ quãng đi **về phía máy** sai: 3,25 m thành 3,73 hoặc 2,52 m.

Ca khó:

| Ca | Kết quả |
|---|---|
| Đi khuất sau cột 1 giây | cùng một người; đoạn khuất ghi `khong_dung`, tin 0 |
| Người cao 55 điểm ảnh | sai 14 cm, quãng đi sai nhiều (1,69 / 0,71 m); tin 0,48, có câu báo |
| Nhòe mạnh (trộn 5 khung) | sai 14 cm, hướng xương 29 độ. Tin chỉ hạ từ 0,95 xuống 0,75: **độ tin chưa phản ánh đủ khi nhòe suốt đoạn** |
| Hình vẽ phẳng 2D, con hổ của app | không ra người nào, có câu báo chọn động tác có sẵn |
| Cắt nhảy trong cùng khung cảnh, ba lần | vẫn một người, tách thành ba cú |

Tốc độ, 4 nhân Xeon 2,1 GHz không card: khoảng 14 khung mỗi giây cho một người, tức 1 phút video khoảng 1 phút 45 giây. Đoạn hai người khoảng 9 khung mỗi giây; mức `ky` khoảng 10. Bộ nhớ khoảng 410 MB.

## Thử trên người thật quay
15 đoạn, 4 tới 10 giây, mỗi đoạn bắt dáng rồi đưa sang `p.dien_vien` bằng `lam(..., 'n.dongtac.json')`, vẽ bằng máy vẽ nhanh và xem cạnh video gốc. Không có đáp án bằng số cho người thật; đánh giá bằng mắt, cộng với số đo trượt, lật, giật trên nhân vật.
Video không nằm trong kho mã. Nguồn đều ghi phạm vi công cộng hoặc CC0 trên archive.org, người trong hình không phải người nổi tiếng:

| Video | Đoạn đã thử (giây) |
|---|---|
| Không quân Mỹ, 2011, `https://archive.org/details/gov.dod.dimoc.614892` | 341 nhảy dang chân, nâng gối; 350 hai người lướt qua nhau; 362 chạy về phía máy; 367 chạy ngang, máy lia; 430 hít đất; 538 gập bụng |
| Centron, 1953, đen trắng, `https://archive.org/details/HealthYo1953` | 218 hai người đi sát nhau, máy lia |
| Bộ Tư pháp Mỹ, `https://archive.org/details/gov.doj.ncj.212894` | 485 hai người ngồi nói; 573 ngồi sau bàn, máy lia vào |
| Bộ Nông nghiệp Mỹ, 1983, `https://archive.org/details/gov.ntis.a09529vnb1` | 368 quần vợt; 484 hai người chạy cùng; 1094 ngồi nói cận nửa người; 1105 nấu ăn; 1185 vung tay, rồi chuyển cảnh mờ dần |
| C. E. Price, 2007, `https://archive.org/details/CEP_00_070` | 0 đi sau hàng cây |

**Dùng được** (trượt chân trung bình 0 tới 0,75 cm mỗi khung, không lật tay chân): một người thấy trọn thân, đứng, đi, nhảy, nâng gối, vung tay; hai người ngồi nói, kể cả chân khuất sau bàn; cận nửa người vung tay nói; quỳ, hít đất; hai người không che nhau nhiều; máy yên hoặc lia êm.

**Dùng được nhưng phải xem lại**: chạy (dáng đúng; chạy thẳng về phía máy thì quãng đường ngắn hơn bản gốc, app ưu tiên không trượt chân); gập bụng nhìn ngang (đúng dáng, chân bị che thì là đoán); hai người lướt qua nhau; nhân vật ngồi vẫn cần đặt ghế trong cảnh.

**Chưa dùng được**: nằm ngửa hẳn (hết giật nhưng vẫn sai dáng: người thật nằm phẳng co gối, nhân vật nửa nằm nửa ngồi, chân gần duỗi; sai từ lúc bắt dáng); người bị người khác hay cây che phần lớn thời gian (người đi phía trong ở đoạn 1953, người sau hàng cây: nhầm trước với sau lưng, app có câu báo); cảnh cắt liên tục, người ra vào hình như đoạn quần vợt; cận chỉ thấy chân hoặc tay.

Đo với phần đọc ở nhánh claude/ntv-nhan-vat-dong-tac, commit 675c381: 19 đoạn, 32 tệp người, 23 tệp không có lần lật tay chân nào (xoay trên 45 độ trong một khung), 9 tệp còn lại cộng 29 lần, nhiều nhất là đoạn nằm ngửa và người sau hàng cây.

Đo lại sau khi sửa phần đọc động tác, cùng 34 tệp người, trước và sau:

| Số đo | Trước | Sau |
|---|---|---|
| Chân trượt khi chạm sàn, trung bình 34 tệp | 4,2 cm/giây | 1,8 cm/giây |
| Chạy, hai người ở cảnh có cắt máy | 9,2 và 5,5 | 1,5 và 0,4 |
| Chạy về phía máy, hai người | 5,4 và 3,9 | 1,1 và 0,5 |
| Người sau hàng cây | 16,8 | 2,2 |
| Gập bụng: cú giật chân lớn nhất | 104 cm mỗi khung bình phương | 28 |
| Lật tay chân, cộng 34 tệp | 29 | 21 |
| Nằm rồi đứng dậy làm việc khác, hông nhanh nhất | 1,2 tới 1,4 m/giây | 0,8 tới 1,0 m/giây, có ngả người lấy đà |

Còn lại: người bị che gần hết (đoạn 1953, người đi phía trong) vẫn trượt 13 cm/giây; lúc vào tư thế chống đẩy chân lết khoảng nửa giây.

**Chưa thử**: điệu nhảy thật (nguồn CC0 ở Wikimedia không tải được lúc làm), video dọc quay điện thoại, đám đông trên 2 người, trẻ nhỏ.

**Ai là ai qua chỗ cắt máy**: mỗi cú được xét một lượt, so dải màu áo, màu quần và giữ bên trái phải của hai người. Thử bốn đoạn thật có cắt máy (phim Bộ Tư pháp giây 479, 498, 536; phim không quân giây 359, hai người cùng đồng phục): đúng người ở mọi cú, kiểm bằng mắt. Trước khi sửa thì hai người cùng đồng phục bị tráo, và người mặc áo trắng bị tách làm hai. Cùng đồng phục thì chỉ còn dựa vào bên trái phải, `chac_dung_nguoi` khoảng 0,5 và có câu báo; máy quay vòng sang phía bên kia hai người mặc giống nhau thì vẫn có thể tráo.
Tệp khớp mẫu từ video thật (chỉ toạ độ, không hình): `app/test/cover_dong_tac/mau_that/`.

Chuyển cảnh mờ dần thì app không thấy chỗ cắt, nhưng vẫn tách đúng người theo màu áo; có `hinh.json` thì chắc hơn.
Tốc độ trên video thật, 4 nhân không card: 1 giây video mất khoảng 2 giây với một người, 4 giây với hai người đi sát nhau.

## Giới hạn và phần chưa kiểm
- Bảng sai số bằng xăng-ti-mét đo trên người dựng 3D; video người thật mới xem bằng mắt và đo độ trượt, lật (mục trên).
- **Chưa chạy trên Windows.** Bộ chạy có bản cài cho Windows, mã không dùng gì riêng của Linux.
- Hai người mặc giống nhau: dựa vào chỗ đứng và đà đi, `chac_dung_nguoi` thấp thì phải nhờ người dùng xem lại.
- Người hơi xoay (dưới 30 độ) thường bị đo thành xoay ít hơn.
- Máy chạy lùi trước người đang chạy, đi: nhận ra nhờ nền thu nhỏ mà người giữ nguyên cỡ, ghi `may: di_theo` và giữ hướng người so với máy. Không biết máy đi bao xa nên `goc` gần như đứng tại chỗ.
- Máy tiến lại gần một người đứng yên thì vẫn bị hiểu là phóng. Cảnh chuyển mờ dần nên lấy chỗ cắt từ `hinh.json`.
- Nét mặt trên người thử chỉ kiểm là khớp gói gốc, chưa có đáp án để đo.
- Tối đa 5 phút đầu video. Không bắt được thú bốn chân.

## Bài kiểm
`node --test app/test/cover_dong_tac.test.mjs`: 19 bài không cần mô hình (ghép dáng, máy xoay, máy theo, phóng, che khuất, giật, mặt đất, che người bên cạnh, nhầm trước sau, nối người, cắt nhảy, báo lỗi), thêm 2 bài diễn trên nhân vật theo tệp `mau_that/` khi có bpy, và 1 bài chạy trọn trên `di_ngang.mp4` khi máy có mô hình.
Đo lại cả bảng: `dung_video.py <vid>` (cần bpy, scikit-image), chạy `cover_dong_tac.py` ra `<kq>/<tên đoạn>`, rồi `do_sai_so.py <vid> <kq>`.
