# Cover video: khảo sát công cụ và cách làm

Mục "Cover video" mổ một video mẫu thành số liệu, rồi dựng phim mới bằng nhân vật và bối cảnh trong kho.

## 1. Công cụ đã chọn

Tải riêng một lần trong Cài đặt, khoảng 825 MB, chia bốn phần, thiếu phần nào thì chỉ mất phần đó. Tất cả chạy bằng bộ xử lý, nên card NVIDIA, AMD, Intel hay không có card đều như nhau. Đổi lại, máy có card mạnh cũng không nhanh hơn.

| Phần | Công cụ | Giấy phép | Tải | Đo thật |
|---|---|---|---|---|
| Chung | sherpa-onnx 2.0.4 (chạy cả nghe, tách, đọc) | Apache-2.0 | 17 đến 21 MB | |
| Nghe lời | Whisper large-v3-turbo bản int8, cắt câu bằng Silero VAD | MIT, MIT | 564 MB | 14,4 giây tiếng mất 4,4 giây |
| Tách giọng khỏi nhạc | UVR-MDX-NET Inst HQ 4 | MIT, phải ghi công UVR (xem lưu ý) | 59 MB | 14,4 giây tiếng mất 7,4 giây |
| Đọc 31 thứ tiếng, có tiếng Việt | Supertonic 3 bản int8, 10 giọng | mã MIT, mô hình OpenRAIL-M | 129 MB | 3,8 giây tiếng mất 1,1 giây |
| Bắt thân, tay, mặt | MediaPipe **0.10.32**, ba mô hình của Google | Apache-2.0 | 10 đến 15 MB và 42 MB | thân 58, tay 15, mặt 14 phần nghìn giây mỗi khung |

Đo ngày 31/12/2026 trên máy đám mây 4 nhân Xeon 2,1 GHz, Linux, Python 3.13, không có card. **Chưa đo trên Windows.** Số của Whisper đo bằng đúng tệp gốc sẽ tải về; máy đám mây có sẵn cách đổi sang tệp nhẹ hơn, mình đã tắt đi khi đo.

Không cần tải thêm gì cho: chỗ cắt, cỡ và chuyển động máy, tông màu, âm lượng, nhịp nhạc. Phần đó là mã riêng bằng numpy, scipy đã có trong bộ dựng hình. Chữ trên màn hình do Claude đọc từ ảnh.

### Lưu ý về giấy phép
- **Supertonic 3** cho dùng để kiếm tiền, nhưng kèm điều cấm: không giả giọng người khác khi họ chưa đồng ý, không lừa dối, và khi đăng phải nói rõ tiếng là do máy tạo. App nhắc điều này cạnh chỗ chọn giọng.
- **UVR**: README của dự án cho ứng dụng khác dùng mã và mô hình nếu ghi công theo MIT. Bản thân tệp mô hình HQ 4 không có tờ giấy phép riêng, dữ liệu dạy nó cũng không được công bố. Đây là chỗ yếu nhất trong danh sách. Phần này tách rời, bỏ đi thì app vẫn chạy.
- Giấy phép công cụ cho phép kiếm tiền từ video làm ra **không** cho quyền với nhạc, lời, hình của video mẫu.

## 2. Đã thử hoặc xem mà không chọn

| Công cụ | Vì sao không |
|---|---|
| MediaPipe 0.10.35 và 1.x | Mỗi lần mở mô hình là gọi mạng gửi thống kê về Google. Theo dõi bằng strace: 0.10.35 và 1.5.0 đều mở 4 kết nối, 0.10.32 không mở kết nối nào. Bản Windows của 0.10.32 cũng không nạp thư viện mạng. App đã hứa không gửi gì đi, nên **không được tự nâng bản này** |
| Spleeter | Nhẹ và nhanh gấp mười, nhưng tách kém hẳn trên cùng một đoạn: giọng đạt 4,4 dB, UVR đạt 19,2 dB; nhạc UVR đạt 23,7 dB |
| Demucs, beat_this | Cần PyTorch, thêm hàng trăm MB tới vài GB |
| madmom | Mô hình chỉ cho dùng phi thương mại (CC BY-NC-SA) |
| librosa | ISC, tốt, nhưng kéo theo numba và scikit-learn chỉ để bắt nhịp |
| faster-whisper | Chỉ tăng tốc bằng card NVIDIA |
| whisper.cpp Vulkan | MIT, chạy được cả ba loại card. Đáng làm sau nếu người dùng thấy nghe lời chậm |
| onnxruntime-directml | MIT, chạy mọi card trên Windows, nhưng Linux không có, phải nuôi hai đường chạy |
| Kokoro | Apache-2.0, hay, nhưng bản gốc không có tiếng Việt |
| Nhân bản giọng | Không làm, theo yêu cầu |
| Tách nền: BiRefNet (MIT), MediaPipe selfie (Apache-2.0, 16 MB) | Giấy phép đều được. Chưa cho vào vì phim mới dựng toàn bộ bằng 3D, không dán người của video gốc vào |
| RapidOCR | Apache-2.0, nhưng kéo theo OpenCV và nhiều gói; Claude đã đọc chữ từ ảnh |

