// Sau khi người dùng đưa một bài nhạc vào Kho: hỏi có tải bộ nghe giọng hát không. Không đồng ý thì không tải gì.
import { api } from './api.js';
import { $, bao, el, hoi, lam, nang, nut } from './chung.js';

let daHoi = false; // đã nói không thì thôi, mở lại app mới hỏi nữa

const ngu = (ms) => new Promise((r) => setTimeout(r, ms));
/** Thanh tiến độ nằm trong trang Kho; rời trang thì vẫn tải, xong có lời báo. */
async function theoDoi() {
  const tk = el('div', { class: 'thanh', role: 'progressbar', 'aria-label': 'Đang tải bộ nghe giọng hát', 'aria-valuemin': 0, 'aria-valuemax': 100 }, el('i')), chu = el('span', { role: 'status' }, 'Đang tải bộ nghe giọng hát');
  let dung = false; const o = el('ul', { class: 'nap-ds', id: 'tach-tai' }, el('li', {}, chu, tk, nut('Dừng tải', (e) => lam(async () => { dung = true; await api.goi('/api/tach-giong/dung', {}); }, e.currentTarget), { kieu: 'can-mang', style: { 'justify-self': 'start' } })));
  $('#tach-tai')?.remove(); $('#kho-than')?.before(o); $('.kho')?.classList.add('dang-nap');
  let t = null;
  for (;;) {
    await ngu(700); try { t = await api.goi('/api/tach-giong'); } catch { continue; } // mất kết nối: lượt sau hỏi lại
    if (t.trang_thai !== 'dang') break; const p = t.byte ? t.da_tai / t.byte * 100 : 0; tk.style.setProperty('--p', p); tk.setAttribute('aria-valuenow', Math.round(p)); chu.textContent = `${t.buoc ?? 'Đang tải'}, ${nang(t.da_tai)} trên ${nang(t.byte)}`;
  }
  o.remove(); $('.kho')?.classList.toggle('dang-nap', !!$('.nap-ds'));
  if (t.co) bao('Đã có bộ nghe giọng hát. Từ giờ nhân vật nhép đúng chỗ có người hát hơn.'); else if (!dung) hoi({ ten: 'Chưa tải xong bộ nghe giọng hát', than: el('p', {}, t.loi ?? 'Việc tải bị ngắt giữa chừng.'), nut: 'Tải lại', lam: batDau });
}
const batDau = async () => { await api.goi('/api/tach-giong/tai', {}); theoDoi(); };
export async function hoiTach(tenBai) {
  let t; try { t = await api.goi('/api/tach-giong'); } catch { return; } // không hỏi được thì thôi, bài đã vào kho rồi
  if (daHoi || t.co || !t.dung_duoc || t.trang_thai === 'dang') return; daHoi = true;
  hoi({ ten: 'Bài này có người hát không?', nut: `Đồng ý, tải ${nang(t.byte)}`, dong: 'Không cần', lam: batDau,
    than: el('p', {}, `Tải bộ nghe giọng hát (Spleeter của Deezer, chỉ tải một lần) thì nhân vật nhép theo ${tenBai} đúng chỗ có người hát hơn, không tải thì vẫn nhép nhưng có lúc mở miệng khi chỉ có nhạc.`) });
}
