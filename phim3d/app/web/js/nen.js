// Đặt nền sáng hay tối trước khi vẽ trang, để mở app ban đêm không bị lóe trắng. Tệp thường, chạy ngay ở đầu trang.
(() => {
  let n;
  try { n = localStorage.getItem('ntv-nen'); } catch { /* trình duyệt chặn lưu */ }
  document.documentElement.dataset.nen = n === 'toi' || n === 'sang' ? n : matchMedia('(prefers-color-scheme:dark)').matches ? 'toi' : 'sang';
})();
