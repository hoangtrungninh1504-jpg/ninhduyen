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
