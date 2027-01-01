// Chỉ cho lượt kiểm trên Windows: bài thử gọi require('playwright') thì chạy bằng Edge có sẵn của máy, không tải trình duyệt.
const pw = require('playwright-core'), mo = pw.chromium.launch.bind(pw.chromium); let daNoi = false;
pw.chromium.launch = async (o = {}) => {
  const b = await mo({ channel: 'msedge', ...o }); if (daNoi) return b; daNoi = true;
  const c = await b.newPage(), ten = await c.evaluate(() => navigator.userAgent); await c.close(); // ghi vào nhật ký để biết chắc đã chạy bằng Edge
  if (!/ Edg\//.test(ten)) { await b.close(); throw new Error(`Không phải Edge: ${ten}`); } console.log(`TRÌNH DUYỆT: Microsoft Edge ${b.version()}`); return b;
};
module.exports = pw;
