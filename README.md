# Nghiên cứu sản phẩm

Nhập từ khóa và quốc gia, app quét quảng cáo đang chạy trên Facebook/Instagram (Meta Ad Library) rồi tạo báo cáo.

## Cài đặt (Windows hoặc Mac)

**Windows:** giải nén rồi bấm đúp `ChayApp.bat`. File này tự cài những thứ cần thiết và mở app. Các bước dưới dành cho Mac hoặc khi muốn cài tay.

Cài [Node.js](https://nodejs.org) bản 20 trở lên, mở terminal trong thư mục này rồi chạy lần lượt:

```bash
npm install
```
```bash
npx playwright install chromium
```
```bash
npm start
```

Mở http://localhost:3000. Báo cáo lưu trong thư mục `data/` (HTML để xem, JSON để xử lý tiếp).

## TikTok

App dùng [yt-dlp](https://github.com/yt-dlp/yt-dlp/releases/latest) để đọc video của kênh. Tạo thư mục `bin` cạnh file `package.json`, rồi tải về để vào đó:

- Windows: tải `yt-dlp.exe`, đặt vào `bin/yt-dlp.exe`
- Mac: tải `yt-dlp_macos`, đổi tên thành `bin/yt-dlp`, rồi chạy lệnh dưới

```bash
chmod +x bin/yt-dlp
```

Kiểm tra trên Mac (hiện ra số phiên bản là được):

```bash
bin/yt-dlp --version
```

Nếu Mac chặn, mở System Settings, Privacy & Security, bấm Open Anyway rồi chạy lại lệnh trên. Trên Windows, kiểm tra bằng:

```bash
bin\yt-dlp.exe --version
```

Kênh đến từ ba nơi: anh tự nhập, kênh ghi trong quảng cáo Facebook đã quét, và tìm theo từ khóa. Tìm theo từ khóa sẽ mở một cửa sổ TikTok để anh tự đăng nhập, nên dùng tài khoản phụ. Phiên đăng nhập lưu ở `data/tiktok-trinh-duyet`, đừng gửi thư mục này cho ai.

Quảng cáo TikTok ở Việt Nam không có thư viện công khai đầy đủ nên app chưa lấy. Muốn dùng lại video của người khác thì cần xin phép chủ video.

## YouTube

Mục YouTube tìm chủ đề mới nổi, kênh lớn và video nhiều view, trên toàn thế giới hoặc từng nước.

- **Có từ khóa:** tìm video đăng trong khoảng ngày đã chọn theo từng từ khóa.
- **Để trống từ khóa:** đọc bảng thịnh hành và video nhiều view nhất của 14 thể loại. Chọn toàn thế giới thì đọc bảng của hơn 100 nước.

App dùng API chính thức của YouTube, cần một mã API miễn phí:

1. Mở [YouTube Data API v3](https://console.cloud.google.com/apis/library/youtube.googleapis.com), đăng nhập Google, tạo project nếu được hỏi, bấm **Enable**.
2. Vào [Credentials](https://console.cloud.google.com/apis/credentials), chọn **Create credentials**, **API key**.
3. Dán mã vào mục YouTube trong app. Mã lưu ở `data/youtube-api.txt` trên máy, đừng gửi cho ai.

Chạy bằng lệnh (để `""` là quét xu hướng, `ALL` là toàn thế giới, số cuối là số ngày):

```bash
npm run youtube -- "pickleball, cầu lông" VN 7
```

Cách đọc số liệu:

- **Chủ đề mới nổi** là cụm từ trong tiêu đề, hashtag và tag mà ít nhất 2 kênh cùng dùng (3 kênh nếu có từ 150 video mới trở lên), xếp theo số kênh và tốc độ lên view. Nhãn **Mới** nghĩa là các lần quét trước cùng từ khóa, khu vực và khoảng ngày chưa thấy.
- **View mỗi giờ** là lượt xem chia cho số giờ từ lúc đăng. Số xanh `+` là phần tăng thật giữa các lần quét, nên quét lại sau vài giờ hoặc mỗi ngày sẽ rõ hơn.
- **So với đăng ký** là lượt xem chia số người đăng ký. Số cao ở kênh nhỏ là dấu hiệu nội dung đang bật lên.

Giới hạn của YouTube:

- Mặc định 100 lượt tìm mỗi ngày, tính lại vào 0 giờ giờ Thái Bình Dương (14 hoặc 15 giờ Việt Nam).
- Từ tháng 7/2025, bảng thịnh hành chỉ gồm nhạc, phim và game. Các thể loại khác lấy bằng tìm kiếm.
- Tìm theo nước trả về video xem được và hợp ngôn ngữ ở nước đó, có thể lẫn kênh nước ngoài. Dùng bộ lọc "Kênh mọi nước" để chỉ giữ kênh của một nước; nhiều kênh không ghi nước.
- App xóa dữ liệu YouTube quá 30 ngày theo điều khoản API.

## Giới hạn

- Nên nhập nhiều cách gọi của sản phẩm ("bát", "chén"). Quảng cáo chỉ nhắc sản phẩm trong hình hoặc video có thể bị sót.
- App chia nhỏ tìm kiếm theo ngày, loại và nền tảng, rồi quét từng page bán hàng. Bị giới hạn tốc độ thì app nghỉ, bị liên tục thì dừng.
- Dữ liệu cộng dồn trong `data/kho-<quốc gia>.json`. Chạy lại cùng từ khóa sẽ quét tiếp phần còn thiếu. Báo cáo chỉ tính quảng cáo vừa thấy trong 36 giờ. Đặt số phút là 0 để dựng báo cáo từ dữ liệu đã lưu.
- Đặt biến môi trường `HIEN_TRINH_DUYET=1` để nhìn thấy trình duyệt khi chạy.

## Xem thử giao diện

Lệnh dưới đóng gói giao diện cùng báo cáo mới nhất thành `data/dung-thu-app.html`, mở thẳng bằng trình duyệt. Phần quét trong file này chỉ là mô phỏng.

```bash
npm run dung-thu
```
