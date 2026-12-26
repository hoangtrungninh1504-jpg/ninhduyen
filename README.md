# Nghiên cứu sản phẩm

Nhập từ khóa và quốc gia, app quét quảng cáo đang chạy trên Facebook/Instagram (Meta Ad Library), sản phẩm trên Tiki rồi tạo báo cáo.

## Cài đặt (Windows hoặc Mac)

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

## Giới hạn

- Nên nhập nhiều cách gọi của sản phẩm ("bát", "chén"). Quảng cáo chỉ nhắc sản phẩm trong hình hoặc video có thể bị sót.
- Khi Facebook giới hạn tốc độ hoặc Tiki chặn, app dừng nguồn đó và ghi rõ trong báo cáo. Hãy đợi rồi chạy lại.
- Đặt biến môi trường `HIEN_TRINH_DUYET=1` để nhìn thấy trình duyệt khi chạy.
