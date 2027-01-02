// Đồ nghề dùng chung: dựng phần tử (chỉ bằng textContent), biểu tượng, thông báo, hộp hỏi, cách ghi giờ giấc.
export const $ = (s, g = document) => g.querySelector(s), $$ = (s, g = document) => [...g.querySelectorAll(s)];

const DAT = new Set(['value', 'checked', 'disabled', 'selected', 'hidden', 'indeterminate', 'muted', 'loop', 'autoplay', 'playsInline', 'tabIndex', 'multiple', 'required', 'open']);
/** el('p', { class: 'mo', onclick }, 'chữ', phầnTử, [danh sách]). Chữ luôn vào trang dưới dạng chữ, không bao giờ thành mã. */
export function el(the, tt = {}, ...con) {
  const e = document.createElement(the);
  for (const [k, v] of Object.entries(tt)) {
    if (v === undefined || v === null || v === false && !DAT.has(k)) continue;
    if (k === 'style') for (const [a, b] of Object.entries(v)) e.style.setProperty(a, b);
    else if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (k === 'class') e.className = v;
    else if (DAT.has(k)) continue;
    else e.setAttribute(k, v === true ? '' : v);
  }
  if (e.classList.contains('can-mang') && document.body?.hasAttribute('data-mat')) e.setAttribute('aria-disabled', 'true'); // nút dựng ra trong lúc mất kết nối
  e.append(...con.flat(9).filter((c) => c !== null && c !== undefined && c !== false && c !== ''));
  for (const [k, v] of Object.entries(tt)) if (DAT.has(k) && v !== undefined) { if (k === 'value' && 'defaultValue' in e) e.defaultValue = v; e[k] = v; } // sau khi có con, để select nhận đúng giá trị
  return e;
}
const SVG = 'http://www.w3.org/2000/svg';
export function svg(the, tt = {}, ...con) { const e = document.createElementNS(SVG, the); for (const [k, v] of Object.entries(tt)) e.setAttribute(k, v); e.append(...con); return e; }

const NET = { phat: 'M7 4l13 8-13 8z', tam_dung: 'M8 4v16M16 4v16', chay: 'M14 2.5a2 2 0 1 0 .01 0M6 10l4-3 4 2-3 5 4 3-1 5M11 14l-3 3H4M14 9l3 3h3', phim: 'M3 5h18v14H3zM8 5v14M16 5v14M3 12h5M16 12h5', canh: 'M3 4h8v7H3zM13 4h8v7h-8zM3 13h8v7H3zM13 13h8v7h-8z', tv: 'M4 4v16M9 4v16M14 5l5 15', kho: 'M3 8l9-5 9 5v9l-9 5-9-5zM3 8l9 5 9-5M12 13v9', cd: 'M4 7h9M17 7h3M4 17h3M11 17h9M13 4v6M7 14v6', trang: 'M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9', nang: 'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.4 1.4M17.6 17.6L19 19M5 19l1.4-1.4M17.6 6.4L19 5', them: 'M12 5v14M5 12h14', xoa: 'M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13', dong: 'M6 6l12 12M18 6L6 18', tim: 'M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14M16 16l5 5', y: 'M12 3v4M12 17v4M3 12h4M17 12h4M6 6l2.5 2.5M15.5 15.5L18 18M18 6l-2.5 2.5M8.5 15.5L6 18', lai: 'M4 12a8 8 0 1 0 3-6.2M4 4v5h5', v: 'M5 12l5 5 9-11', nguoi: 'M12 4a4 4 0 1 0 0 8 4 4 0 0 0 0-8M4 21c0-5 4-7 8-7s8 2 8 7', anh: 'M3 5h18v14H3zM3 16l5-5 5 5 3-3 5 4', loa: 'M4 9v6h4l5 4V5L8 9zM17 9c1.500 2 1.500 4 0 6', logo: 'M4 4h16v16H4zM8 16V8l8 8V8', nui: 'M3 19L10 6l4 7 2-3 5 9z', trai: 'M14 6l-6 6 6 6', phai: 'M10 6l6 6-6 6', but: 'M4 20l1-5L16 4l4 4L9 19z', xuat: 'M12 4v11M7 10l5 5 5-5M4 20h16', nhap: 'M12 16V5M7 10l5-5 5 5M4 20h16', muc: 'M3 6h7l2 3h9v10H3z', cop: 'M8 8h12v12H8zM16 8V4H4v12h4', canh_bao: 'M12 4l9 16H3zM12 10v5M12 17.500v.5', mang: 'M3 9c5-5 13-5 18 0M6 13c3.500-3.500 8.500-3.500 12 0M12 18v.5M4 4l16 16', an: 'M3 12c4-7 14-7 18 0-4 7-14 7-18 0M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6M4 4l16 16', them_vao: 'M4 5h16v14H4zM12 9v6M9 12h6', tat: 'M12 3v9M6.3 6.8a8 8 0 1 0 11.4 0', sao: 'M12 3l2.7 5.8 6.3.8-4.6 4.4 1.200 6.300L12 17.200 6.400 20.300l1.200-6.300L3 9.600l6.300-.8z', lui: 'M15 5l-7 7 7 7M5 5v14', toi: 'M9 5l7 7-7 7M19 5v14', len: 'M12 20V5M6 11l6-6 6 6', xuong: 'M12 4v15M6 13l6 6 6-6', rong: 'M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5', cam: 'M4 9v6h4l5 4V5L8 9zM17 9l5 6M22 9l-5 6' };
export const ic = (t) => svg('svg', { class: 'ic', viewBox: '0 0 24 24', 'aria-hidden': 'true' }, svg('path', { d: NET[t] }));
const dac = (d) => svg('svg', { viewBox: '0 0 24 24', 'aria-hidden': 'true' }, svg('path', { d }));
export const icPhat = () => dac('M6 3l15 9-15 9z'), icDung = () => dac('M5 4h5v16H5zM14 4h5v16h-5z');

export const nut = (chu, lam, { kieu = '', hinh, ...tt } = {}) => el('button', { type: 'button', class: `nut ${kieu}`.trim(), onclick: lam, ...tt }, hinh && ic(hinh), chu);
export const nutHinh = (hinh, nhan, lam, tt = {}) => el('button', { type: 'button', class: 'tron', 'aria-label': nhan, title: nhan, onclick: lam, ...tt }, ic(hinh));
export const congTac = (chu, ta, chon, doi, tt = {}) => el('label', { class: 'ct hang' }, el('span', {}, chu, ta && el('small', {}, ta)), el('input', { type: 'checkbox', role: 'switch', checked: !!chon, onchange: (e) => doi(e.target.checked), ...tt }));
/** Dãy ô chọn một. ds: [[mã, tên]] */
export const oDoan = (ten, ds, v, doi) => el('div', { class: 'doan' }, ds.map(([m, t]) => el('label', {}, el('input', { type: 'radio', name: ten, value: m, checked: m === v, onchange: () => doi(m) }), el('span', {}, t))));
export const oChon = (ds, v, doi, tt = {}) => el('select', { class: 'o', onchange: (e) => doi(e.target.value), ...tt, value: v }, ds.map((x) => (x.nhom ? el('optgroup', { label: x.nhom }, x.ds.map(([m, t]) => el('option', { value: m }, t))) : el('option', { value: x[0] }, x[1]))));
export const truong = (ten, o) => el('label', { class: 'truong' }, el('span', {}, ten), o);
export const keo = (o) => { o.style.setProperty('--p', ((o.value - o.min) / (o.max - o.min || 1)) * 100); return o; };

/* ── Chữ và số ── */
export const so = (x, le = 1) => Number(x).toLocaleString('vi-VN', { maximumFractionDigits: le });
export const nang = (b) => (b >= 1e9 ? `${so(b / 1e9)} GB` : b >= 1e6 ? `${so(b / 1e6, b < 1e7 ? 1 : 0)} MB` : `${so(Math.max(1, b / 1e3), 0)} KB`);
export const giay = (x) => `${so(x)} giây`;
/** Độ dài phim: "45 giây", "1 phút 30 giây", "1 giờ 5 phút". */
export const daiPhim = (s) => { const t = Math.round(s), g = Math.floor(t / 3600), p = Math.floor(t % 3600 / 60), l = t % 60; return t < 60 ? giay(s) : [g && `${g} giờ`, p && `${p} phút`, l && `${l} giây`].filter(Boolean).join(' '); };
export const lau = (s) => (s < 60 ? `${Math.max(1, Math.round(s))} giây` : s < 3600 ? `${Math.floor(s / 60)} phút${s < 600 && Math.round(s % 60) ? ` ${Math.floor(s % 60)} giây` : ''}` : `${Math.floor(s / 3600)} giờ ${Math.round((s % 3600) / 60)} phút`);
export const phutGiay = (t) => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}`;
export const boDau = (s) => String(s ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/gi, 'd').toLowerCase();
/** Lọc ds theo chữ người dùng gõ; chu(x) là chữ của một món. Khớp từ đầu tiếng, để "ấm trà" không ra "Lều cắm trại". Gõ có dấu thì so có dấu trước, không món nào khớp mới bỏ dấu. */
export function locTim(ds, q, chu) {
  const tieng = (s) => ` ${String(s ?? '').normalize('NFC').toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim()}`, co = tieng(q), khong = tieng(boDau(q)); if (co === ' ') return ds;
  const dung = co !== khong ? ds.filter((x) => tieng(chu(x)).includes(co)) : []; return dung.length ? dung : ds.filter((x) => tieng(boDau(chu(x))).includes(khong));
}
/** Vế đầu của một câu, để làm tên ngắn: "Trung thành, vui quá trớn" -> "Trung thành". */
/** Lời kể để cho người xem: phim cover có kèm bảng dựng dài dành riêng cho Claude, không hiện ra. */
export const keGon = (s) => String(s ?? '').split('\n\nBẢNG DỰNG ĐÃ DUYỆT')[0].trim();
export const veDau = (s) => String(s ?? '').split(/[,;.!?:]\s|[.;]$/)[0].trim();
export const hoaDau = (s) => (s ? s[0].toLocaleUpperCase('vi') + s.slice(1) : s);
export function baoGio(luc) {
  if (!luc) return '';
  const d = Date.now() - luc, a = new Date(luc), dem = new Date(); dem.setHours(0, 0, 0, 0);
  if (d < 90e3) return 'Vừa xong';
  if (d < 3600e3) return `${Math.round(d / 60e3)} phút trước`;
  if (luc >= +dem) return `${Math.round(d / 3600e3)} giờ trước`;
  if (luc >= +dem - 864e5) return 'Hôm qua';
  return `${a.getDate()} tháng ${a.getMonth() + 1}${a.getFullYear() === dem.getFullYear() ? '' : `, ${a.getFullYear()}`}`;
}
export const itDong = () => matchMedia('(prefers-reduced-motion:reduce)').matches;

/* ── Nhớ trên trình duyệt này ── */
export const nho = {
  doc: (k) => { try { return JSON.parse(localStorage.getItem(`ntv-${k}`)); } catch { return null; } },
  ghi: (k, v) => { try { if (v === null) localStorage.removeItem(`ntv-${k}`); else localStorage.setItem(`ntv-${k}`, JSON.stringify(v)); return true; } catch { return false; } },
};

/* ── Thông báo ── */
let hBao, lanBao = 0, lucBao = 0; const BAO = $('#bao'); // giữ sẵn phần tử, vì hộp chứa nó có thể được dựng lại
export const docTo = (t) => { $('#doc').textContent = t; };
/** Trả về số của thông báo; conBao(số) cho biết nó còn trên màn, để những lần xóa liền nhau dùng chung một Hoàn tác. */
export const conBao = (n) => n === lanBao && BAO.isConnected && !BAO.hidden;
/** Câu báo nằm ở đáy. Chỗ đó đang có nút hay ô nhập thì nhích lên tới chỗ trống gần nhất; kín cả màn thì ở đáy. */
function datBao() {
  BAO.style.cssText = ''; if (BAO.hidden || $('#ke') || $('.cv-thanh')) return;
  const { left, right } = BAO.getBoundingClientRect(), bottom = innerHeight - parseFloat(getComputedStyle(BAO).bottom), o = { left, right, bottom, top: bottom - BAO.offsetHeight }, de = (len) => { for (let y = o.top - len; y <= o.bottom - len; y += 10) for (let x = o.left; x <= o.right; x += 14) if (document.elementsFromPoint(x, y).some((e) => !BAO.contains(e) && e.closest('button,a,input,textarea,select,label,[tabindex="0"]'))) return true; return false; };
  for (let len = 0; len < o.top - 70; len += 12) if (!de(len)) { if (len) BAO.style.bottom = `${innerHeight - o.bottom + len}px`; return; }
}
/** Sang trang khác: câu báo đã đọc thì cất. Câu vừa hiện (việc vừa bấm tự chuyển trang) và câu có Hoàn tác thì giữ. */
export function sangTrang() { if (!BAO.hidden && Date.now() - lucBao > 1000 && !BAO.querySelector('button:not(.dong-bao)')) { clearTimeout(hBao); BAO.hidden = true; } else requestAnimationFrame(datBao); }
export function bao(chu, { xau = false, nut: chuNut, lam } = {}) {
  const b = BAO; clearTimeout(hBao); b.hidden = true; b.className = xau ? 'xau' : '';
  const tat = () => { b.hidden = true; };
  b.replaceChildren(ic(xau ? 'canh_bao' : 'v'), el('span', {}, chu), ...(chuNut ? [el('button', { type: 'button', onclick: () => { tat(); lam(); } }, chuNut)] : []), el('button', { type: 'button', class: 'dong-bao', 'aria-label': 'Đóng thông báo', onclick: tat }, ic('dong')));
  const mo = $$('dialog[open]').at(-1); (mo ?? document.body).append(b); // nằm trong hộp đang mở thì mới bấm được
  requestAnimationFrame(() => { b.hidden = false; datBao(); }); lucBao = Date.now(); docTo(chu); hBao = setTimeout(tat, xau || chuNut ? 9000 : 4000); return ++lanBao;
}
export const baoLoi = (e) => { if (e?.name !== 'AbortError') bao(e?.message ?? String(e), { xau: true }); };
/** Chạy một việc, có lỗi thì báo. Khóa nút trong lúc chờ. */
export async function lam(f, n) { if (n) n.disabled = true; try { return await f(); } catch (e) { baoLoi(e); } finally { if (n) n.disabled = false; } }

/* ── Hộp hỏi ── */
/** hoi({ ten, than, nut, lam, xau, dong, khoa }): lam ném lỗi thì hộp vẫn mở và hiện lỗi ngay trong hộp. */
export function hoi({ ten, than = [], nut: chuNut, lam: viec, xau = false, dong = 'Để sau' }) {
  const h = $('#hop'), loi = el('p', { class: 'loi', role: 'alert', hidden: true }), ok = chuNut && el('button', { class: `nut ${xau ? 'xau' : 'chinh'}` }, chuNut);
  const f = el('form', { onsubmit: async (e) => {
    e.preventDefault(); if (!viec) return h.close(); ok.disabled = true; loi.hidden = true;
    try { await viec(f); if (h.contains(f)) h.close(); } catch (x) { loi.textContent = x.message; loi.hidden = false; loi.scrollIntoView({ block: 'center' }); } finally { ok.disabled = false; }
  } }, el('h2', { id: 'hop-ten' }, ten), than, loi, el('div', { class: 'nut-hang' }, el('button', { type: 'button', class: 'nut', onclick: () => h.close() }, dong), ok));
  f.addEventListener('invalid', (e) => { const g = e.target.closest('details'); if (g) g.open = true; }, true); // ô sai nằm trong phần đã gập thì trình duyệt im lặng, bấm nút không thấy gì
  h.replaceChildren(f); if (!h.open) h.showModal(); return h;
}
/** Hộp có ô chữ đã sửa thì lỡ bấm ra ngoài không làm mất chữ. */
let xuong = null;
const dirty = (d) => $$('textarea,input[type=text],input:not([type])', d).some((o) => o.value !== o.defaultValue);
document.addEventListener('pointerdown', (e) => { xuong = e.target; });
document.addEventListener('click', (e) => {
  const d = e.target.closest?.('dialog'); if (!d) return;
  if (e.target === d && xuong === d && d.id !== 'chieu' && !(d.dataset.giu || dirty(d) && d.id === 'hop')) { if (e.offsetX < 0 || e.offsetY < 0 || e.offsetX > d.offsetWidth || e.offsetY > d.offsetHeight) d.close(); }
});
for (const d of $$('dialog')) d.addEventListener('close', () => { if (d.contains(BAO)) ($$('dialog[open]').at(-1) ?? document.body).append(BAO); });

/** Tờ trượt bên phải. */
export function moTo({ ten, than, chan = [], rong = false, khiDong }) {
  const d = $('#to'); { const f = d.khiDong; d.khiDong = null; if (d.open) d.close(); f?.(); } d.classList.toggle('rong', rong); delete d.dataset.giu;
  const t = el('div', { class: 'to-than', tabindex: -1 }, than);
  d.replaceChildren(el('div', { class: 'to-trong' }, el('div', { class: 'to-dau' }, el('h2', { id: 'to-ten' }, ten), nutHinh('dong', 'Đóng', () => dongTo())), t, el('div', { class: 'to-chan' }, chan)));
  d.khiDong = khiDong; d.showModal(); t.scrollTop = 0; return t;
}
export const dongTo = () => { const d = $('#to'); if (d.dispatchEvent(new Event('cancel', { cancelable: true }))) d.close(); };
$('#to').addEventListener('close', () => { const d = $('#to'), f = d.khiDong; if (d.open) return; d.khiDong = null; f?.(); }); // đang mở lại tờ khác thì đây là tin đóng của tờ trước, tới muộn

export const NETNEN = () => svg('svg', { class: 'net', viewBox: '0 0 1366 352', preserveAspectRatio: 'xMidYMid slice', 'aria-hidden': 'true' }, svg('path', { class: 'a', d: 'M0 0H330L683 353H0zM1366 0V352H683L1036 0z' }), svg('path', { class: 'b', d: 'M0 92H262L560 390H520L246 116H0zM1366 40L1016 390H976L1366 0z' }));
/** Khối trống có hình nhân vật. */
export const khoiTrong = (hinh, ten, ta, ...them) => el('div', { class: 'trong' }, hinh && el('img', { src: hinh, alt: '' }), el('h2', {}, ten), ta && el('p', { class: 'mo' }, ta), them);

/* ── Nghe âm: mỗi lúc một tiếng ── */
const loa = new Audio(); let nutDang = null, srcDang = '';
const veNghe = (n, co) => { n?.replaceChildren(co ? icDung() : icPhat()); n?.closest('li')?.classList.toggle('chay', co); };
export const tatNghe = () => { loa.pause(); veNghe(nutDang, false); nutDang = null; srcDang = ''; };
/** Đường dẫn của tiếng đang phát, '' khi im. */
export const dangNghe = () => srcDang;
loa.addEventListener('ended', tatNghe);
/** Danh sách vẽ lại giữa lúc đang phát: nút mới của đúng tiếng đó nhận lại dấu đang phát, kẻo tiếng chạy mà không còn nút nào để dừng. */
const nhanLai = (n, src) => { if (src && src === srcDang) queueMicrotask(() => { if (src === srcDang && !nutDang?.isConnected && n.isConnected) { nutDang = n; veNghe(n, true); } }); return n; };
export const nutNghe = (src, ten) => nhanLai(el('button', { type: 'button', class: 'nghe vat trong-clip', 'aria-label': `Nghe ${ten}`, onclick: (e) => { const n = e.currentTarget; if (nutDang === n) return tatNghe(); tatNghe(); nutDang = n; srcDang = src; veNghe(n, true); loa.src = src; loa.play().catch(() => { if (nutDang === n) { tatNghe(); bao('Không phát được âm này.', { xau: true }); } }); } }, icPhat()), src);

/* ── Tệp tiếng, ảnh logo ── */
/** Đổi mọi tệp tiếng thành WAV 16-bit một kênh ngay trên máy, vì bộ khớp miệng chỉ đọc loại đó. */
export async function sangWav(tep) {
  const HZ = 44100, ctx = new OfflineAudioContext(1, 1, HZ); let a;
  try { a = await ctx.decodeAudioData(await tep.arrayBuffer()); } catch { throw new Error('Không đọc được tệp này. Hãy dùng tệp WAV hoặc MP3.'); }
  if (a.duration > 60) throw new Error(`Tệp này dài ${Math.round(a.duration)} giây. Mỗi câu nói tối đa 60 giây, hãy cắt ngắn rồi thêm lại.`);
  const n = a.length, b = new DataView(new ArrayBuffer(44 + n * 2)), chu = (o, s) => [...s].forEach((c, i) => b.setUint8(o + i, c.charCodeAt(0))), kenh = Array.from({ length: a.numberOfChannels }, (_, i) => a.getChannelData(i));
  chu(0, 'RIFF'); b.setUint32(4, 36 + n * 2, true); chu(8, 'WAVEfmt '); b.setUint32(16, 16, true); b.setUint16(20, 1, true); b.setUint16(22, 1, true); b.setUint32(24, HZ, true); b.setUint32(28, HZ * 2, true); b.setUint16(32, 2, true); b.setUint16(34, 16, true); chu(36, 'data'); b.setUint32(40, n * 2, true);
  for (let i = 0; i < n; i++) { let v = 0; for (const k of kenh) v += k[i]; b.setInt16(44 + i * 2, Math.max(-1, Math.min(1, v / kenh.length)) * 32767, true); }
  const u = new Uint8Array(b.buffer); let s = ''; for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode(...u.subarray(i, i + 32768));
  return btoa(s);
}
/** Đổi ảnh người dùng chọn thành PNG gọn: bỏ viền trong suốt, nhỏ hơn 1024 điểm, đo xem logo sáng hay tối. */
export async function docLogo(tep) {
  const HONG = 'Không đọc được ảnh này. Hãy dùng ảnh PNG hoặc JPG, cạnh từ 16 điểm trở lên.'; let b;
  try { b = await createImageBitmap(tep); } catch { throw new Error(HONG); }
  const k = Math.min(1, 1024 / Math.max(b.width, b.height)), w = Math.max(1, Math.round(b.width * k)), h = Math.max(1, Math.round(b.height * k));
  const ve = (rong, cao, ...o) => { const c = el('canvas', { width: rong, height: cao }); c.getContext('2d').drawImage(...o); return c; };
  const c = ve(w, h, b, 0, 0, w, h), p = c.getContext('2d').getImageData(0, 0, w, h).data; let x0 = w, y0 = h, x1 = -1, y1 = -1, sang = 0, day = 0;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const o = (y * w + x) * 4, a = p[o + 3]; if (a < 12) continue; x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); day += a; sang += a * (p[o] * .3 + p[o + 1] * .59 + p[o + 2] * .11); }
  const rw = x1 - x0 + 1, rh = y1 - y0 + 1; if (x1 < 0 || rw < 16 || rh < 16) throw new Error(HONG);
  return { png: ve(rw, rh, c, x0, y0, rw, rh, 0, 0, rw, rh).toDataURL('image/png').split(',')[1], sang: day / 255 < w * h * .97 && sang / day > 185 };
}
