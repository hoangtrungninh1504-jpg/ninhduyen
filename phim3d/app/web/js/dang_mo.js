// Trang Đang mở app: hỏi app vài lần mỗi giây, app đọc xong kho thì tải lại đúng địa chỉ này (giữ phần sau dấu #) là vào app.
// App tắt giữa chừng thì nói rõ, không quay mãi. Tệp thường, chạy ngay ở đầu trang để lấy nền tối đã chọn trước khi vẽ.
(() => {
  try { const n = localStorage.getItem('ntv-nen'); if (n === 'toi' || n === 'sang') document.documentElement.dataset.nen = n; } catch { /* trình duyệt chặn lưu */ }
  const NHIP = 500, MAT = 4, LAU = 12e3, IM = 60e3, BO = 300e3, $ = (id) => document.getElementById(id), dau = Date.now();
  let luong, mat = 0, nghe = dau;
  const doi = (id, chu) => { if ($(id).textContent !== chu) $(id).textContent = chu; }; // chỉ đổi khi khác, để trình đọc màn hình không đọc lại
  function hong(ten, chu) { doi('ten', ten); doi('chu', chu); $('thanh').hidden = $('so').hidden = true; }
  function dangDoc({ xong = 0, tong = 0 }) {
    const im = Date.now() - nghe > IM; $('thanh').hidden = $('so').hidden = false; doi('ten', 'Đang mở app');
    doi('chu', im ? 'App chưa trả lời đã hơn một phút, có thể ổ đĩa đang rất bận. Chờ thêm vài phút nhé.' : Date.now() - dau > LAU ? 'Nhiều phim hoặc ổ đĩa chậm thì lâu hơn một chút. Cứ để cửa sổ này mở, app sẽ tự hiện ra.' : 'Đang đọc kho phim của bạn.');
    if (tong < 30) return; // kho nhỏ đọc xong ngay, khỏi đếm
    $('thanh').classList.add('dem'); $('thanh').style.setProperty('--p', Math.round(xong / tong * 100)); $('thanh').setAttribute('aria-valuenow', Math.round(xong / tong * 100)); doi('so', xong < tong ? `Đã đọc ${xong} trong ${tong} phim` : 'Đã đọc hết phim, sắp xong');
  }
  let tien = {};
  async function hoi() {
    const a = new AbortController(), h = setTimeout(() => a.abort(), 15e3);
    try {
      const m = await (await fetch('/api/mo-app', { cache: 'no-store', signal: a.signal })).json(); mat = 0; nghe = Date.now();
      if (!m.dang_nap) return location.reload();
      tien = m.dang_nap;
    } catch { if (!a.signal.aborted) mat++; } finally { clearTimeout(h); } // bị từ chối kết nối là app đã tắt; chờ lâu không trả lời thì có thể chỉ là ổ đĩa bận
    if (mat >= MAT) { luong.close(); return hong('App chưa mở được', 'App đã dừng giữa chừng. Đóng cửa sổ này rồi bấm đúp NTVRenderVideoGame để mở lại. Vẫn không được thì gửi tệp app.log trong thư mục .moi_truong của app cho người giúp bạn.'); }
    if (Date.now() - nghe > BO) hong('App không trả lời', 'App đã đứng yên hơn năm phút. Khởi động lại máy rồi mở app. App trả lời lại thì cửa sổ này tự vào app.'); else dangDoc(tien);
    setTimeout(hoi, NHIP);
  }
  addEventListener('DOMContentLoaded', () => { luong = new EventSource('/api/cua-so'); hoi(); }); // luồng nối dài: app đếm được cửa sổ này nên không mở thêm cái nữa
})();
