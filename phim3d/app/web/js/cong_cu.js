// Ô "Công cụ Cover video" trong Cài đặt: tải riêng một lần, từng phần hay tất cả, tạm dừng rồi tải tiếp được.
import { api } from './api.js';
import { $, el, ic, lam, nang, nut } from './chung.js';

export function phanCongCu() {
  const than = el('div', {}, el('div', { class: 'go' })), o = el('section', { id: 'cd-cover' }, el('h2', {}, 'Công cụ Cover video'), than); let khoa = '', hen = null;
  const hoi = async () => {
    clearTimeout(hen); let c = null; try { c = (await api.goi('/api/cover')).cong_cu; } catch { /* mất kết nối: lượt sau hỏi lại */ }
    if (c) { const k = JSON.stringify([c.trang_thai, c.loi, c.phan.map((p) => p.xong)]); if (k !== khoa) { khoa = k; ve(c); } const t = $('.cc-tai', than); if (t) { $('p', t).textContent = `${c.buoc ?? 'Đang tải'}, ${nang(c.da_tai)} trên ${nang(c.byte)}`; $('.thanh', t).style.setProperty('--p', c.byte ? c.da_tai / c.byte * 100 : 0); } }
    if (o.isConnected) hen = setTimeout(hoi, c?.trang_thai === 'dang' ? 1000 : 5000);
  };
  const goi = (viec, phan) => (e) => lam(async () => { await api.goi(`/api/cover/cong-cu/${viec}`, phan ? { phan } : {}); await hoi(); }, e.currentTarget);
  const ve = (c) => { const dang = c.trang_thai === 'dang', thieu = c.phan.filter((p) => !p.xong && !p.chon_them), con = c.byte - c.da_tai;
    than.replaceChildren(...[el('p', { class: 'mo' }, c.dung_duoc ? 'Tải riêng một lần. Mạng đứt thì app tự nối lại, tắt app rồi mở lại vẫn tải tiếp được. Chạy ngay trên máy bạn.' : 'Phần này chỉ có cho Windows và Linux 64-bit.'), c.loi && el('p', { class: 'loi-khoi', role: 'alert' }, c.loi),
      dang && el('div', { class: 'cc-tai' }, el('p', { role: 'status' }, 'Đang tải'), el('div', { class: 'thanh' }, el('i')), nut('Tạm dừng', goi('dung'), { kieu: 'can-mang' })),
      el('ul', {}, c.phan.map((p) => el('li', { class: p.xong ? '' : 'nhe' }, ic(p.xong ? 'v' : 'xuat'), el('div', { class: 'cc-ten' }, el('b', {}, p.ten), el('small', { class: 'mo' }, p.ta, !p.xong && p.chon_them && `. ${p.chon_them}`)), p.xong ? el('span', {}, 'Đã có') : dang || !c.dung_duoc ? el('span', {}, nang(p.byte)) : nut(p.da_tai > 0 ? 'Tải tiếp' : 'Tải', goi('tai', [p.ma]), { kieu: 'can-mang', 'aria-label': `Tải ${p.ten}` })))),
      thieu.length > 0 && !dang && c.dung_duoc && nut(`${c.da_tai > 0 ? 'Tải nốt' : 'Tải các phần cần có'}, ${nang(con)}`, goi('tai'), { kieu: 'chinh can-mang' })].filter(Boolean)); };
  setTimeout(() => { hoi(); if (location.hash === '#cai-dat/cover') o.scrollIntoView({ block: 'start' }); }); return o;
}
