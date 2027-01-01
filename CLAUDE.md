# Repo này có hai dự án

Người dùng không nhớ tên nhánh. Gọi anh, xưng em, trả lời tiếng Việt dễ hiểu. Tự chọn đúng dự án, không hỏi lại tên nhánh:

- **NTV Render Video Game** (app làm phim hoạt hình 3D; còn gọi NTV, ntv render, phim3d; nhân vật, xe, giọng nói, Cover video): mã KHÔNG nằm ở nhánh này. Chạy lệnh dưới, rồi đọc `CLAUDE.md` và `TIENDO.md` ở đó và làm theo:

```bash
git fetch origin claude/ntv-ghep && git checkout -B claude/ntv-ghep FETCH_HEAD
```

  Nếu `TIENDO.md` ghi nhánh đang làm là nhánh khác thì theo nhánh đó. Đang có việc dở chưa commit thì commit trước khi chuyển.

- **App quét quảng cáo Facebook, TikTok, YouTube**: mã nằm ngay ở nhánh này, trong `src/`. Xem `README.md`.

Người dùng chỉ nói "dự án của anh" mà không rõ dự án nào: việc được giao thường cho biết. Vẫn không rõ thì hỏi một câu: NTV hay app quét quảng cáo.
