// Đồng hồ không tính lúc máy ngủ. Máy ngủ dậy thì giờ hệ thống nhảy vọt: hạn chờ nào tính theo giờ thường đều tưởng đã quá hạn, app tự tắt hoặc báo hỏng oan.
let truoc = Date.now(), ngu = 0, lan = 0, nguong = 15000;
/** Giờ (mili giây) chỉ chạy khi máy thức. Hai lần nhìn cách nhau quá nguong thì quãng đó là ngủ. */
export function gioThuc() { const n = Date.now(), d = n - truoc; truoc = n; if (d > nguong || d < 0) { ngu += d; if (d > 0) lan++; } return n - ngu; }
setInterval(gioThuc, 2000).unref();
/** Máy đã ngủ mấy lần từ lúc mở app. */
export const lanNgu = () => { gioThuc(); return lan; };
/** Chỉ để thử: quãng đứng dài bao nhiêu thì coi là ngủ. */
export const datNguong = (ms) => { nguong = ms; };
/** Như setTimeout nhưng chỉ đếm lúc máy thức. Thôi chờ bằng clearTimeout. */
export function henThuc(f, ms) { const het = gioThuc() + ms, h = setInterval(() => { if (gioThuc() >= het) { clearInterval(h); f(); } }, Math.max(5, Math.min(1000, ms / 10))); return h; }
/** Gọi Claude mà giữa chừng máy ngủ thì đường mạng đứt: gọi lại, tối đa ba lần. hong(kq): lần gọi này hỏng vì lý do gọi lại được. */
export async function quaNgu(goi, hong, { dung = () => false, cho = 5000 } = {}) {
  for (let i = 0; ; i++) { const n = lanNgu(), kq = await goi(i); if (i >= 3 || lanNgu() === n || dung() || !hong(kq)) return kq; await new Promise((r) => setTimeout(r, cho)); if (dung()) return kq; }
}
