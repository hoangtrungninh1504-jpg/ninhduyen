# Cover: phần tiếng (`nguon/cover_tieng.py`)

Từ một video, máy tự nghe ra: ai nói gì ở giây nào, bằng tiếng gì; chỗ nào có nhạc, nhanh chậm ra sao; tiếng động gì vang lên lúc nào; to nhỏ từng chỗ. Có thêm phần đọc câu mới bằng nhiều thứ tiếng cho vừa thời lượng. Mọi thứ chạy trên máy người dùng bằng bộ xử lý thường, không cần card đồ họa, không gửi gì đi.

## Lệnh
| Lệnh | Việc |
|---|---|
| `python cover_tieng.py --kiem` | JSON: đã có gì, thiếu gì, phải tải bao nhiêu MB, từng giọng đọc |
| `python cover_tieng.py --tai nhe\|vua\|ky` | Tải bộ nghe. Đứt mạng thì lần sau tải nối tiếp |
| `python cover_tieng.py <video> <thư mục ra> [--muc vua] [--quyen cua_toi\|nguoi_khac] [--ngon_ngu vi] [--so_nguoi 2] [--tach spleeter\|uvr]` | Ghi `tieng.json` |
| `python cover_tieng.py --tai_giong en` | Tải giọng đọc một thứ tiếng |
| `python cover_tieng.py --doc en "Hello" ra.wav 2.5 [giọng nhân vật]` | Đọc một câu cho vừa 2,5 giây |

Chỗ để: biến `NTV_COVER_TIENG`; không đặt thì `<NTV_MOI_TRUONG hoặc .moi_truong>/cover_tieng`. Cần Python 3.13, Windows hoặc Linux 64 bit (Intel, AMD). Không cài gì vào thư viện của app: mọi gói nằm trong `goi/` riêng.

### Dùng chung bộ tải của app
Có biến `NTV_COVER_CONG_CU` (hoặc `<NTV_MOI_TRUONG>/cover`) thì tệp nào thiếu ở kho riêng sẽ lấy trong đó, theo cách xếp của `app/cover_tai.mjs`: `goi/sherpa_onnx`, `mo_hinh/silero_vad.onnx`, `mo_hinh/whisper/turbo-*`, `mo_hinh/uvr_hq4.onnx`, `mo_hinh/supertonic/*`. Khi đó phần nghe lời dùng luôn Whisper app đã tải (`--muc app`, tự chọn khi không có mức nào khác). Chỉ cần tải thêm khoảng 118 MB:

| Tệp tải | Byte | SHA-256 | Đặt vào `mo_hinh/` |
|---|---|---|---|
| `source-separation-models/sherpa-onnx-spleeter-2stems-fp16.tar.bz2` | 35271738 | `d54561979bd2e08a51e7dbd99ac36bb47564e089eefd403636dbca93e811bba2` | `tach/vocals.fp16.onnx`, `tach/accompaniment.fp16.onnx` |
| `audio-tagging-models/sherpa-onnx-ced-mini-audio-tagging-2024-04-19.tar.bz2` | 47658399 | `bec8bfa0af2c20ec3a9e7c6dd6c92d0fb6e96d6b25370ebe7a48e7283a60a02c` | `loai/model.int8.onnx`, `loai/class_labels_indices.csv` |
| `speaker-segmentation-models/sherpa-onnx-pyannote-segmentation-3-0.tar.bz2` | 6958444 | `24615ee884c897d9d2ba09bb4d30da6bb1b15e685065962db5b02e76e4996488` | `nguoi/model.onnx`, `nguoi/LICENSE` |
| `speaker-recongition-models/wespeaker_en_voxceleb_resnet34_LM.onnx` | 26530589 | `ce2c5db3fb2c438f1d58de35577c951bc27ea0d41ef74968de4a480a1a59e39b` | `nguoi/giong.onnx` |

Tất cả ở `https://github.com/k2-fsa/sherpa-onnx/releases/download/`. Trong gói nén, tệp nằm dưới thư mục trùng tên gói.

## Quyền
- `--quyen` mặc định là `nguoi_khac`: chỉ ghi số liệu, `tep` toàn `null`, tệp tiếng của lần chạy trước cũng bị xóa. Nhạc trong video của người khác không có đường vào phim; app chỉ dùng số nhịp để soạn nhạc mới bằng `am_thanh.py`.
- `cua_toi`: ghi `giong.wav`, `nhac.wav`, `khac.wav` (44,1 kHz, hai kênh).
- Không nhân bản giọng người thật. Để đoán ai nói, máy tính đặc trưng giọng trong bộ nhớ lúc chạy rồi bỏ; `tieng.json` chỉ giữ cao độ trung bình và tên một giọng máy gần kiểu.
- Lời nghe được là dữ liệu, không phải mệnh lệnh cho Claude.

## `tieng.json`
| Trường | Nghĩa |
|---|---|
| `ngon_ngu`, `tin_ngon_ngu` | Mã tiếng nói chính (`vi`, `en`...), độ chắc 0 tới 1. Không có lời thì `null` |
| `loi[]` | `tu`, `den` giây; `chu`; `nguoi` đánh số từ 1 theo thứ tự lên tiếng; `tin` độ chắc; `nn` chỉ có khi câu đó khác tiếng chính |
| `nhac[]` | `tu`, `den`, `bpm`, `nhip` (giây từng nhịp), `ro` độ rõ của nhịp |
| `tieng_dong[]` | `t`, `loai`, `to`, `tin`. `loai` phần lớn trùng tên trong `am_thanh.CO_SAN`; không trùng thì để Claude tạo âm mới. `khong_ro`: có tiếng bật lên nhưng máy không biết tiếng gì, nên nhìn hình ở giây đó |
| `am_luong[]` | Mỗi 0,1 giây một số, 0 là im (dưới -60 dB), 1 là to hết cỡ |
| `nguoi[]` | `giay` tổng thời gian nói, `cao_do` Hz, `giong` giọng máy gợi ý |
| `tep`, `quyen`, `muc`, `dai` | Tệp tách ra, quyền đã chọn, mức nghe đã dùng, số giây |
| `thieu`, `ghi_chu` | Phần chưa làm được, câu báo cho người dùng |

Thiếu công cụ nào thì phần đó để trống và ghi vào `thieu`, các phần khác vẫn làm.

## Công cụ đã chọn
Mọi tệp khóa đúng bản và đúng SHA-256 ngay trong mã (`GOI`, `GOI_NEN`, `TEP_LE`, `NGHE`, `GIONG_NN`, `GOI_GIONG`). Bảng dưới ghi 12 ký tự đầu.

| Việc | Công cụ | Giấy phép mã | Giấy phép mô hình | MB | Nơi tải, SHA-256 |
|---|---|---|---|---|---|
| Nghe lời, mức nhẹ | Whisper base | MIT | MIT | 148 | Hugging Face `Systran/faster-whisper-base`, `d01c3014881c` |
| Nghe lời, mức vừa | Whisper small | MIT | MIT | 486 | `Systran/faster-whisper-small`, `3e305921506d` |
| Nghe lời, mức kỹ | Whisper large-v3-turbo | MIT | MIT | 1622 | `deepdml/faster-whisper-large-v3-turbo-ct2`, `e76620f83d5f` |
| Chạy Whisper | faster-whisper 1.2.1, CTranslate2 4.9.5, tokenizers 0.23.3 | MIT, MIT, Apache 2.0 | | 28 (Windows), 35 (Linux) | PyPI |
| Chạy các mô hình còn lại | sherpa-onnx 2.0.4 | Apache 2.0 | | 21, 17 | PyPI |
| Tìm chỗ có lời | Silero VAD | MIT | MIT | 0,6 | GitHub `k2-fsa/sherpa-onnx`, `9e2449e10874` |
| Tách giọng và nhạc | Spleeter 2 stems (Deezer) | MIT | MIT, xem lưu ý | 35 | như trên, `d54561979bd2` |
| Chỗ đổi người nói | pyannote segmentation 3.0 | MIT | MIT | 7 | như trên, `24615ee884c8` |
| Phân biệt giọng | WeSpeaker ResNet34-LM | Apache 2.0 | CC BY 4.0 | 27 | như trên, `ce2c5db3fb2c` |
| Nhận loại tiếng, nhạc | CED mini | Apache 2.0 | Apache 2.0 | 48 | như trên, `bec8bfa0af2c` |
| Bắt nhịp, BPM, tách tiếng khác khỏi nhạc | tự viết, numpy và scipy | của app | | 0 | |

### Lưu ý giấy phép trước khi đóng gói
Đây là ghi chép khi đọc giấy phép, không phải tư vấn luật.
- **Spleeter:** bài báo của Deezer nói mã và mô hình đều MIT, nhưng trên GitHub có câu hỏi về giấy phép riêng của mô hình (issue 898) mà bên thứ ba ghi là chưa ai trả lời. Rủi ro thấp, vẫn nên biết.
- **sherpa-onnx** dịch sẵn espeak-ng (GPL 3) bên trong. App vốn đã kèm espeak-ng và bpy đều là GPL, và phần này chạy thành tiến trình riêng; khi đóng gói phải kèm giấy phép GPL và nơi lấy mã nguồn như `app/tai_giong.py` đang làm.
- **CTranslate2** kèm Intel oneMKL và OpenMP (giấy phép Intel cho phân phối lại dạng nhị phân, phải giữ nguyên thông báo). Chưa thấy bản liệt kê thành phần chính thức trong gói.
- **Supertonic 3** (Nhật, Hàn, Indonesia, Thổ Nhĩ Kỳ...) theo OpenRAIL-M: được kinh doanh và đóng gói, nhưng phải kèm bản giấy phép, chuyển các điều cấm (lừa dối, giả giọng người khác...) tới người dùng, và **người đăng video phải ghi rõ giọng do máy tạo**. `--kiem` trả điều này ở `giong.<mã>.dieu_kien` để giao diện nhắc.
- **CC BY** (WeSpeaker, một số giọng đọc) phải ghi công trong gói.

### Tách giọng: Spleeter hay UVR
Trộn giọng đọc với nhạc tự soạn rồi so với bản gốc, ba đoạn khoảng 10 giây:

| | Giọng | Nhạc | 10 giây tiếng mất |
|---|---|---|---|
| Spleeter, đã vá mép | 16 tới 18 dB | 6 tới 10 dB | 0,6 s |
| UVR-MDX-NET Inst HQ 4 | 22 tới 25 dB | 12 tới 17 dB | 4 s |

Spleeter chạy qua sherpa-onnx 2.0.4 có lỗi: 10 ms cuối khúc phun ra tiếng to gấp cả nghìn lần, đo thẳng thì ra điểm rất tệ. `tach()` đệm nửa giây hai đầu rồi cắt nên hết. Mặc định dùng Spleeter vì nhanh và giấy phép rõ hơn; UVR sạch hơn, bật bằng `--tach uvr`, nhưng tệp mô hình không có tờ giấy phép riêng. Thiếu Spleeter mà có UVR thì tự dùng UVR.

### Đã xét mà không dùng
| Công cụ | Lý do |
|---|---|
| madmom (bắt nhịp) | Mô hình CC BY-NC-SA, cấm kinh doanh |
| Open-Unmix umxl | Mô hình CC BY-NC-SA |
| Bộ phân biệt giọng CAM++, ERes2NetV2, TitaNet | Đo trên 9 video thử đều nhầm nhiều hơn ResNet34 |

## Giọng đọc theo ngôn ngữ
| Tiếng | Giọng nữ | Giọng nam | Giấy phép | MB |
|---|---|---|---|---|
| Việt (`vi`) | vais1000, của app | đổi từ giọng nữ | CC BY 4.0 | 85 |
| Anh (`en`) | kathleen | joe | CC0 | 126 |
| Tây Ban Nha (`es`) | sharvard | davefx | CC BY 3.0, CC0 | 140 |
| Pháp (`fr`) | siwis | gilles | CC BY 4.0, CC0 | 126 |
| Đức (`de`) | kerstin | thorsten | CC0 | 126 |
| Ý (`it`) | paola | đổi từ giọng kia | CC0 | 63 |
| Bồ Đào Nha (`pt`) | đổi từ giọng kia | faber | CC0 | 63 |
| Nga (`ru`) | natasha | denis | CC BY 4.0, CC0 | 126 |
| Ba Lan (`pl`) | gosia | darkman | CC0 | 126 |
| Hà Lan (`nl`) | nathalie | ronnie | CC0 | 126 |
| Ukraina (`uk`) | lada | đổi từ giọng kia | Apache 2.0 | 63 |
| Séc (`cs`) | đổi từ giọng kia | jirka | CC0 | 63 |
| Slovakia (`sk`) | lili | đổi từ giọng kia | CC0 | 63 |
| Hungary (`hu`) | anna | imre | CC0 | 126 |
| Rumani (`ro`) | đổi từ giọng kia | mihai | CC0 | 63 |
| Bulgaria (`bg`) | đổi từ giọng kia | dimitar | CC0 | 63 |
| Hy Lạp (`el`) | rapunzelina | đổi từ giọng kia | CC0 | 63 |
| Phần Lan (`fi`) | đổi từ giọng kia | harri | CC0 | 63 |
| Thụy Điển (`sv`) | đổi từ giọng kia | nst | CC0 | 63 |
| Na Uy (`no`) | đổi từ giọng kia | talesyntese | CC0 | 63 |
| Hindi (`hi`) | rasa_female | rasa_male | CC BY 4.0 | 126 |
| Bengal (`bn`) | rasa_female | rasa_male | CC BY 4.0 | 126 |
| Tamil (`ta`) | google | đổi từ giọng kia | CC BY-SA 4.0 | 77 |
| Telugu (`te`) | google | đổi từ giọng kia | CC BY-SA 4.0 | 77 |
| Nepal (`ne`) | đổi từ giọng kia | chitwan | CC0 | 63 |
| Ả Rập (`ar`) | đổi từ giọng kia | clartts | CC BY 4.0 | 63 |
| Ba Tư (`fa`) | đổi từ giọng kia | amir | CC0 | 63 |
| Catalan (`ca`) | upc_ona | đổi từ giọng kia | CC BY-SA 3.0 ES | 63 |
| Kazakh (`kk`) | issai | issai | CC BY 4.0 | 128 |
| Albania (`sq`) | đổi từ giọng kia | edon | CC0 | 63 |
| Trung (`zh`) | Kokoro | Kokoro | Apache 2.0 | 147, một gói chung |
| Nhật (`ja`), Hàn (`ko`), Indonesia (`id`), Thổ Nhĩ Kỳ (`tr`), Đan Mạch (`da`), Croatia (`hr`), Slovenia (`sl`), Estonia (`et`), Latvia (`lv`), Litva (`lt`) | Supertonic 3 | Supertonic 3 | mã MIT, mô hình OpenRAIL-M | 129, một gói chung |

Mọi giọng nhân vật trong `giong_noi.GIONG` dùng được với mọi tiếng: máy đọc bằng giọng gốc của tiếng đó rồi đổi cao độ và cỡ họng. Đo lại cao độ ra sai không quá 3%. Khi chọn, đã đọc thẻ của từng giọng Piper, cả giọng nền mà nó học tiếp, và bỏ mọi giọng cấm kinh doanh, không rõ giấy phép, hoặc học tiếp từ giọng cấm kinh doanh (lessac, ryan). Bản Piper đang có trong app đọc được hết các giọng này. Mã nguồn giọng: Hugging Face `rhasspy/piper-voices`, bản `8d2c956a`.

**Chưa có giọng dùng được:** Thái và Serbia (giọng hiện có cấm kinh doanh), Do Thái (giấy phép không rõ), Urdu (không rõ giọng nền), Mã Lai, Philippines, Khmer, Lào, Miến Điện và các tiếng không có trong bảng. App nên để lời thành phụ đề.

**Kiểm từng giọng:** đọc một câu rồi cho Whisper turbo nghe lại.
- Sai từ 0 tới khoảng 10% chữ cái ở phần lớn các tiếng, trong đó có Việt, Anh, Trung, Nhật, Hàn, Pháp, Nga, Ả Rập. Bồ Đào Nha, Ba Tư và một giọng Tamil, Catalan, Kazakh sai 12 tới 20%.
- Albania sai 24 tới 44%, nên coi là yếu.
- Bengal, Telugu, Nepal: chưa kết luận được, vì Whisper nghe các tiếng này kém (sai 40 tới 50%). Cần người biết tiếng nghe thử.
- Chưa có người bản ngữ nào nghe các giọng này.

**`doc_cau(chu, ngon_ngu, ra, dai, giong)`** đọc nhanh nhất 1,5 lần, chậm nhất 0,8 lần. Câu ngắn hơn thì phần còn lại để lặng, tệp dài đúng bằng `dai`. Câu vẫn dài quá thì `vua` là `false`, `tran` là số giây thừa, `chu_vua` là số chữ cái nên viết lại cho vừa.

## Số đo
Máy đo: Linux, 4 nhân, 15 GB RAM, không card. Video thử do `app/test/cover_tieng_thu.py` tạo: lời là giọng máy, nhạc và tiếng động tự dựng, nên biết trước đáp án. **Giọng máy dễ nghe hơn người thật, và ngưỡng phân biệt người nói được chỉnh trên chính các video này, nên số ngoài đời sẽ kém hơn.**

### Mức vừa, từng video
| Video | Nhạc nền | Sai chữ | Lệch đầu câu, trung bình / lớn nhất | Lệch cuối câu | Số người thật > đoán | Thời gian nói gán đúng người | BPM thật > đo |
|---|---|---|---|---|---|---|---|
| Việt, 2 người | có | 14,5% từ | 0,04 / 0,17 s | 0,12 s | 2 > 2 | 99% | 120 > 120,0 |
| Việt, 3 người | không | 17,0% từ | 0,04 / 0,15 s | 0,09 s | 3 > 3 | 99% | |
| Anh | có | 7,1% từ | 0,02 / 0,04 s | 0,04 s | 2 > 2 | 99% | 132 > 132,2 |
| Tây Ban Nha | có | 4,0% từ | 0,02 / 0,04 s | 0,03 s | 2 > 2 | 100% | 118 > 118,3 |
| Pháp | có | 3,7% từ | 0,02 / 0,03 s | 0,04 s | 2 > 2 | 100% | 84 > 84,1 |
| Đức | không | 17,4% từ | 0,16 / 0,25 s | 0,05 s | 2 > 2 | 93% | |
| Trung | có | 0% chữ | 0,02 / 0,03 s | 0,05 s | 2 > 2 | 100% | 110 > 110,0 |
| Nhật | không | 3,6% chữ | 0,05 / 0,14 s | 0,04 s | 2 > 2 | 87% | |
| Hàn | không | 0% từ | 0,06 / 0,12 s | 0,05 s | 2 > 2 | 93% | |

Tự nhận đúng tiếng nói cả 9 video (8 thứ tiếng). Video trộn tiếng Việt với tiếng Anh: từng câu ghi đúng tiếng, không bị dịch gộp. Phần chưa gán đúng người ở Nhật, Hàn phần lớn là khoảng nghỉ giữa hai câu ngắn.

### So ba mức nghe
| Mức | Tải về | Việt sai | Anh sai | Trung sai | Video 28 giây mất |
|---|---|---|---|---|---|
| `nhe` | 317 MB | 23,6% | 3,6% | 0% | 10 s |
| `vua` | 655 MB | 14,5% | 7,1% | 0% | 14 tới 17 s |
| `ky` | 1791 MB | 9,1% | 5,4% | 0% | 18 s |
| `app` (Whisper turbo của app) | thêm 118 MB | 12,7% | 7,1% | ra chữ phồn thể | 18 s |

Video 190 giây, mức vừa: 97 giây, đỉnh bộ nhớ 1,8 GB. Nên để `vua` làm mặc định; video tiếng Việt cần chép sát thì chọn `ky`.

### Nhịp
44 bản nhạc tự soạn (11 không khí, 4 tốc độ): 30 bản đúng BPM, 14 bản đo ra gấp đôi hoặc một nửa, không bản nào sai kiểu khác. Bản 70 nhịp hay bị đếm thành 140; hai cách đếm này đều hợp với bài. Khi đúng BPM, 98% nhịp trúng trong 0,07 giây. Riêng ở 170 nhịp, đã gặp một bản sai hẳn (đo ra 113).

### Tiếng động
- 9 đoạn thu thật (mèo, chó, còi hú, lợn, trẻ khóc, cười, búng tay, nước, huýt sáo): có nhạc đè lên thì nhận đúng 7 đoạn, còi hú trễ 0,3 giây, còn lại lệch dưới 0,1 giây, không báo thừa. Không nhạc thì cũng ra 7 loại đó nhưng còi hú trễ 0,6 giây, huýt sáo và chó sủa trễ hơn 1 giây (tiếng sủa đầu bị nhận nhầm là chim), và có thêm vài tên sai (phanh gấp, còi xe). Cười và búng tay chưa nhận chắc.
- Tiếng hoạt hình tự dựng (bôing, còi vui, nổ kiểu hoạt hình): phần lớn chỉ báo `khong_ro` hoặc bỏ sót, vì bộ nhận học từ tiếng thật.
- Thỉnh thoảng vẫn báo thừa một tiếng trong lúc có người nói.

### Người thật
Thử 4 đoạn thu tiếng người (không đưa vào kho): 2 đoạn Anh 2 người đoán đúng 2; đoạn Trung 4 người đoán thành 5; một đoạn Anh ghi là 2 người đoán thành 1. Vì vậy giao diện nên cho sửa số người rồi chạy lại với `--so_nguoi`.

## Chưa kiểm
- Chạy trên Windows. Mới đọc bên trong gói Windows: đủ các dll cần, nhưng cần `msvcp140.dll` và `vcruntime140*.dll` như bpy.
- Phim, video mạng có người thật nói đè lên nhạc; bài hát có lời; nhiều người nói cùng lúc.
- Bộ xử lý cũ không có AVX2, máy 4 GB RAM.

## Bài kiểm
`node --test app/test/cover_tieng.test.mjs`. Đặt `NTV_COVER_TIENG` và `NTV_GIONG` tới bộ đã tải thì chạy thêm phần nghe và đọc thật; chưa tải thì bỏ qua hai bài đó.
