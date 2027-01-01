// Chỉ cho lượt kiểm trên Windows: bài thử gọi require('playwright') thì chạy bằng Edge có sẵn của máy, không tải trình duyệt.
const pw = require('playwright-core'), mo = pw.chromium.launch.bind(pw.chromium);
pw.chromium.launch = (o = {}) => mo({ channel: 'msedge', ...o });
module.exports = pw;
