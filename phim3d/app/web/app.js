const $ = (s, g = document) => g.querySelector(s), $$ = (s, g = document) => [...g.querySelectorAll(s)];
/* Dựng phần tử bằng textContent nên tên phim và lời thoại không bao giờ thành HTML. */
const el = (the, tt = {}, ...con) => {
  const e = document.createElement(the);
  for (const [k, v] of Object.entries(tt)) if (v === undefined || v === null || v === false) continue; else if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else if (k === 'value') e.value = v; else e.setAttribute(k, v === true ? '' : v);
  e.append(...con.flat(9).filter((c) => c !== null && c !== undefined && c !== false)); return e;
};
const NET = {
  dung: 'm5 12 5 5L20 7', x: 'M18 6 6 18M6 6l12 12', play: 'm7 4 13 8-13 8z', tieng: 'M12 3v18M7 8v8M2 10v4M17 7v10M22 10v4', luu: 'M12 3v12m-5-5 5 5 5-5M4 21h16',
  thu: 'M7 11a2 2 0 1 0 0-4 2 2 0 0 0 0 4M17 11a2 2 0 1 0 0-4 2 2 0 0 0 0 4M12 7a2 2 0 1 0 0-4 2 2 0 0 0 0 4M8 17c0-3 2-5 4-5s4 2 4 5-2 3-4 3-4 0-4-3', xe: 'M4 16V8l3-3h9l4 5v6zM4 16h16M8 19a2 2 0 1 0 0-4 2 2 0 0 0 0 4M16 19a2 2 0 1 0 0-4 2 2 0 0 0 0 4M4 10h16', than: 'M12 6v7M12 17.500v.01',
};
const ic = (ten) => { const n = 'http://www.w3.org/2000/svg', s = document.createElementNS(n, 'svg'), p = document.createElementNS(n, 'path'); s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('class', 'ic'); s.setAttribute('aria-hidden', 'true'); p.setAttribute('d', NET[ten]); s.append(p); return s; };
const nut = (chu, onclick, lop = '', tt = {}) => el('button', { type: 'button', class: `nut ${lop}`, onclick, ...tt }, chu);

async function goi(duong, than, tinHieu) {
  let r;
  try { r = await fetch(duong, than === undefined ? {} : { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(than), signal: tinHieu }); } catch { throw new Error('App đã dừng. Mở lại tệp NTVRenderVideoGame.'); }
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(d.loi || 'Có lỗi, thử lại sau.');
  return d;
}
let henBao;
const bao = (s) => { $('#bao').textContent = s; clearTimeout(henBao); henBao = setTimeout(() => { $('#bao').textContent = ''; }, 5000); };
const lam = async (f) => { try { await f(); } catch (e) { bao(e.message); } finally { capNhat(); } };

let KHO = null, TT = { viec: [], moi_truong: null };
const chon = [];               // [{ ten, cuoi }]
const rieng = (nhom, loai) => KHO.rieng.filter((x) => x.nhom === nhom && (!loai || x.loai === loai));
const dsThu = () => [...KHO.thu, ...rieng('nhan_vat', 'thu')], dsXe = () => [...KHO.xe, ...rieng('nhan_vat', 'xe')];
const ten = (ma) => [...dsThu(), ...dsXe()].find((x) => x.ma === ma).ten;
const laXe = (ma) => dsXe().some((x) => x.ma === ma);
const anhRieng = (x) => `/anh-rieng/${x.ma}.png?l=${x.luc}`;

/* ── Nền sáng, tối ── */
const nhoNen = (v) => { try { if (v === undefined) return localStorage.ntvNen; localStorage.ntvNen = v; } catch { /* trình duyệt chặn lưu */ } };
const datNen = (toi) => { document.documentElement.dataset.nen = toi ? 'toi' : 'sang'; $('#doi-nen').setAttribute('aria-pressed', toi); };
datNen(nhoNen() === 'toi');
$('#doi-nen').onclick = () => { const toi = document.documentElement.dataset.nen !== 'toi'; datNen(toi); nhoNen(toi ? 'toi' : 'sang'); };

/* ── Chuyển màn hình ── */
function doiTrang(e) {
  const t = ['tao', 'tu-tao', 'thu-vien', 'cai-dat'].includes(location.hash.slice(1)) ? location.hash.slice(1) : 'tao';
  for (const s of $$('main>section')) s.hidden = s.id !== `trang-${t}`;
  for (const a of $$('nav a')) if (a.dataset.trang === t) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
  document.title = `${{ tao: 'Làm phim', 'tu-tao': 'Tự tạo', 'thu-vien': 'Thư viện', 'cai-dat': 'Cài đặt' }[t]} · NTV Render Video Game`;
  if (e) { scrollTo(0, 0); $('main').focus({ preventScroll: true }); }
}
addEventListener('hashchange', doiTrang); doiTrang();

/* ── Chọn nhân vật ── */
function veKho() {
  for (const [o, ds, k] of [['#kho-thu', KHO.thu, 'thu'], ['#kho-xe', KHO.xe, 'xe'], ['#kho-rieng', rieng('nhan_vat'), null]]) {
    $(o).replaceChildren(...ds.map((x) => {
      const kieu = k ?? x.loai, hinh = el('span', { class: 'hinh' }, ic(kieu));
      if (x.anh) { const i = el('img', { src: k ? `/anh/${x.ma}.png` : anhRieng(x), alt: '', onerror: () => hinh.replaceChildren(ic(kieu)) }); hinh.replaceChildren(i); }
      return el('button', { type: 'button', class: 'nv', 'data-ma': x.ma, 'aria-pressed': 'false', onclick: () => bamNv(x.ma) }, hinh, el('b', {}, x.ten), el('small', {}, x.tinh), el('span', { class: 'dau-chon' }, ic('dung')));
    }));
  }
  $('#h-rieng').hidden = !rieng('nhan_vat').length;
  const bc = rieng('boi_canh'), s = $('#bc-chon'), cu = s.value; $('#bc-rieng').hidden = !bc.length;
  s.replaceChildren(el('option', { value: '' }, 'Không dùng'), ...bc.map((x) => el('option', { value: x.ma }, x.ten))); s.value = bc.some((x) => x.ma === cu) ? cu : ''; moBc();
}
const moBc = () => $('#boi-canh').classList.toggle('mo-di', !!$('#bc-chon').value);
$('#bc-chon').onchange = moBc;
for (const r of $$('[name=boi_canh]')) r.onclick = () => { $('#bc-chon').value = ''; moBc(); };
function bamNv(ma) {
  const i = chon.findIndex((c) => c.ten === ma), cuoi = chon.find((c) => c.cuoi === ma);
  if (i >= 0) chon.splice(i, 1); else if (cuoi) cuoi.cuoi = null; else if (chon.length >= KHO.nhieu_nhat) return bao(`Mỗi cảnh tối đa ${KHO.nhieu_nhat} nhân vật. Bỏ bớt một nhân vật trước.`); else chon.push({ ten: ma, cuoi: null });
  veChon();
}
function veChon() {
  const co = new Set(chon.flatMap((c) => [c.ten, c.cuoi]).filter(Boolean)), day = chon.length >= KHO.nhieu_nhat;
  for (const b of $$('.nv')) { const c = co.has(b.dataset.ma); b.setAttribute('aria-pressed', c); if (day && !c) b.setAttribute('aria-disabled', 'true'); else b.removeAttribute('aria-disabled'); }
  const d = $('#doi'), giu = document.activeElement?.dataset?.giu; d.hidden = !chon.length;
  d.replaceChildren(...chon.map((c) => el('li', {}, el('b', {}, ten(c.ten)),
    laXe(c.ten) && el('label', {}, 'Ai ngồi lên', el('select', { 'data-giu': c.ten, onchange: (e) => { c.cuoi = e.target.value || null; veChon(); } },
      el('option', { value: '' }, 'Không ai'), dsThu().filter((t) => t.ma === c.cuoi || !co.has(t.ma)).map((t) => el('option', { value: t.ma, selected: t.ma === c.cuoi }, t.ten)))),
    el('button', { type: 'button', class: 'nut tron', 'aria-label': `Bỏ ${ten(c.ten)}`, onclick: () => { chon.splice(chon.indexOf(c), 1); veChon(); $(`.nv[data-ma=${c.ten}]`).focus(); } }, ic('x')))));
  if (giu) $(`#doi [data-giu=${giu}]`)?.focus();
  for (const s of $$('.cau select')) dienAi(s);
}

/* ── Lời thoại ── */
function dienAi(s) {
  const cu = s.value, ds = chon.flatMap((c) => [c.cuoi, c.ten]).filter(Boolean);
  s.replaceChildren(el('option', { value: '' }, 'Claude chọn người nói'), ...ds.map((m) => el('option', { value: m }, ten(m))));
  s.value = ds.includes(cu) ? cu : '';
}
function themCau() {
  const s = el('select', { 'aria-label': 'Người nói' }), i = el('input', { type: 'text', maxlength: 400, placeholder: 'Câu nói', 'aria-label': 'Câu nói' });
  const chu = el('span', {}, 'Thêm giọng nói'), nhan = el('label', { class: 'nut giong' }, ic('tieng'), chu), f = el('input', { type: 'file', class: 'an', accept: 'audio/*,.wav' });
  const c = el('div', { class: 'cau' }, s, i, nhan, el('button', { type: 'button', class: 'nut tron', 'aria-label': 'Xóa câu thoại này', onclick: () => { c.remove(); nhacTieng(); $('#them-thoai').focus(); } }, ic('x')));
  nhan.append(f); dienAi(s);
  f.onchange = async () => {
    const t = f.files[0]; if (!t) return;
    chu.textContent = 'Đang đọc tệp';
    try { c.wav = await sangWav(t); chu.textContent = t.name; nhan.classList.add('co'); nhan.title = t.name; } catch { c.wav = null; chu.textContent = 'Thêm giọng nói'; nhan.classList.remove('co'); bao('Không đọc được tệp này. Hãy dùng tệp WAV hoặc MP3.'); }
    nhacTieng();
  };
  $('#thoai').append(c); nhacTieng(); i.focus();
}
function nhacTieng() { const ds = $$('.cau'); $('#nhac-tieng').hidden = !ds.length || ds.every((c) => c.wav); }
$('#them-thoai').onclick = () => ($$('.cau').length < 12 ? themCau() : bao('Tối đa 12 câu thoại.'));

/* Đổi mọi tệp tiếng thành WAV 16-bit một kênh ngay trên máy, vì bộ khớp miệng chỉ đọc loại đó. */
async function sangWav(tep) {
  const HZ = 44100, ctx = new OfflineAudioContext(1, 1, HZ), a = await ctx.decodeAudioData(await tep.arrayBuffer());
  if (a.duration > 60) throw new Error('dài');
  const n = a.length, b = new DataView(new ArrayBuffer(44 + n * 2)), chu = (o, s) => [...s].forEach((c, i) => b.setUint8(o + i, c.charCodeAt(0))), kenh = Array.from({ length: a.numberOfChannels }, (_, i) => a.getChannelData(i));
  chu(0, 'RIFF'); b.setUint32(4, 36 + n * 2, true); chu(8, 'WAVEfmt '); b.setUint32(16, 16, true); b.setUint16(20, 1, true); b.setUint16(22, 1, true); b.setUint32(24, HZ, true); b.setUint32(28, HZ * 2, true); b.setUint16(32, 2, true); b.setUint16(34, 16, true); chu(36, 'data'); b.setUint32(40, n * 2, true);
  for (let i = 0; i < n; i++) { let v = 0; for (const k of kenh) v += k[i]; b.setInt16(44 + i * 2, Math.max(-1, Math.min(1, v / kenh.length)) * 32767, true); }
  const u = new Uint8Array(b.buffer); let s = ''; for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode(...u.subarray(i, i + 32768));
  return btoa(s);
}

/* ── Khung hình, phụ đề, logo, kiểu quay ── */
const nho = { doc: () => { try { return JSON.parse(localStorage.getItem('ntv-dao-dien')) ?? {}; } catch { return {}; } }, ghi: (x) => { try { localStorage.setItem('ntv-dao-dien', JSON.stringify({ ...nho.doc(), ...x })); } catch { /* trình duyệt chặn lưu */ } } };
const DD = { phu_de: true, kieu_quay: 'tu_dong' };
const oBat = (chu, chon, doi, tt = {}) => el('label', { class: 'tt-bat' }, el('input', { type: 'checkbox', checked: chon, onchange: (e) => doi(e.target.checked), ...tt }), el('span', {}, chu));
/* Đổi ảnh người dùng chọn thành PNG gọn: bỏ viền trong suốt, nhỏ hơn 1024 điểm, đo xem logo sáng hay tối để chọn nền màn mở đầu. */
async function docLogo(tep) {
  const b = await createImageBitmap(tep), k = Math.min(1, 1024 / Math.max(b.width, b.height)), w = Math.max(1, Math.round(b.width * k)), h = Math.max(1, Math.round(b.height * k)), ve = (rong, cao, ...o) => { const c = el('canvas', { width: rong, height: cao }); c.getContext('2d').drawImage(...o); return c; };
  const c = ve(w, h, b, 0, 0, w, h), p = c.getContext('2d').getImageData(0, 0, w, h).data; let x0 = w, y0 = h, x1 = -1, y1 = -1, sang = 0, day = 0;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const o = (y * w + x) * 4, a = p[o + 3]; if (a < 12) continue; x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); day += a; sang += a * (p[o] * .3 + p[o + 1] * .59 + p[o + 2] * .11); }
  if (x1 < 0) throw new Error('trống');
  const rw = x1 - x0 + 1, rh = y1 - y0 + 1; if (rw < 16 || rh < 16) throw new Error(Math.min(b.width, b.height) < 16 || Math.max(rw, rh) < 64 ? 'nhỏ' : 'mảnh');
  return { png: ve(rw, rh, c, x0, y0, rw, rh, 0, 0, rw, rh).toDataURL('image/png').split(',')[1], sang: day / 255 < w * h * .97 && sang / day > 185 };
}
/* Ô chọn logo, dùng chung cho màn Làm phim và cho phim đã xong. x = { goc, mo_dau, ket }; doi() được gọi sau mỗi lần đổi. */
function oLogo(x, doi, cuaPhim) {
  const o = el('div', { class: 'logo-o' }), id = `lg-${Math.random().toString(36).slice(2, 7)}`;
  const ve = () => {
    const co = KHO.logo, f = el('input', { type: 'file', class: 'an', accept: 'image/png,image/jpeg,image/webp', 'aria-label': co ? 'Đổi ảnh logo' : 'Chọn ảnh logo' });
    f.onchange = async () => {
      if (!f.files[0]) return;
      try { let d; try { d = await docLogo(f.files[0]); } catch (e) { throw new Error(e.message === 'mảnh' ? 'Logo quá dài và mảnh. Hãy dùng ảnh ít dẹt hơn.' : e.message === 'nhỏ' ? 'Logo quá nhỏ. Hãy dùng ảnh có cạnh từ 16 điểm trở lên.' : e.message === 'trống' ? 'Ảnh này trong suốt hoàn toàn, không có gì để in.' : 'Không đọc được ảnh này. Hãy dùng ảnh PNG hoặc JPG.'); } const cu = KHO.logo; KHO.logo = await goi('/api/logo', d); if (!cu) Object.assign(x, { goc: 'phai' }); ve(); doi(); $('input[type=file]', o).focus(); } catch (e) { bao(e.message); }
    };
    o.replaceChildren(...[
      el('div', { class: 'logo-hang' }, co ? el('img', { src: `/logo-rieng.png?l=${co.luc}`, alt: 'Logo của bạn', class: co.sang ? 'toi' : '' }) : null, el('label', { class: 'nut nhe giong' }, co ? 'Đổi logo' : 'Chọn ảnh logo', f), co && (!cuaPhim || x.goc !== 'khong' || x.mo_dau || x.ket) && nut(cuaPhim ? 'Bỏ logo khỏi phim này' : 'Bỏ logo', async () => { if (cuaPhim) { Object.assign(x, { goc: 'khong', mo_dau: false, ket: false }); ve(); doi(); return $('select', o).focus(); } try { await goi('/api/logo', { xoa: true }); KHO.logo = null; ve(); doi(); $('input[type=file]', o).focus(); } catch (e) { bao(e.message); } }, 'nhe')),
      co ? el('div', { class: 'logo-cach' }, el('label', { for: id }, 'Trong phim'), el('select', { id, onchange: (e) => { x.goc = e.target.value; doi(); if (cuaPhim) { ve(); $('select', o).focus(); } } }, [['phai', 'Góc trên bên phải'], ['trai', 'Góc trên bên trái'], ['khong', 'Không để ở góc']].map(([m, t]) => el('option', { value: m, selected: m === x.goc }, t)))) : el('p', { class: 'nho' }, 'Chọn một lần, phim sau tự dùng lại.'),
      co && oBat('Màn mở đầu có logo', x.mo_dau, (v) => { x.mo_dau = v; doi(); }), co && oBat('Màn kết có logo', x.ket, (v) => { x.ket = v; doi(); }),
    ].filter(Boolean));
  };
  ve(); return o;
}
const cachLogo = () => (KHO.logo ? { goc: KHO.logo.goc, mo_dau: KHO.logo.mo_dau, ket: KHO.logo.ket } : undefined);
function veHoan() {
  const l = KHO.logo, tom = () => { const c = KHO.logo; $('#hoan-tom').textContent = [DD.phu_de ? 'có phụ đề' : 'không phụ đề', c && (c.goc !== 'khong' || c.mo_dau || c.ket) ? 'có logo' : 'không logo', DD.kieu_quay !== 'tu_dong' && KHO.kieu_quay[DD.kieu_quay].ten.toLowerCase()].filter(Boolean).join(', '); };
  const x = { goc: l?.goc ?? 'phai', mo_dau: l?.mo_dau ?? false, ket: l?.ket ?? false };
  $('#hoan-than').replaceChildren(
    el('div', { class: 'hoan-cot' }, oBat('In phụ đề tiếng Việt từ lời thoại', DD.phu_de, (v) => { DD.phu_de = v; nho.ghi({ phu_de: v }); tom(); }, { id: 'phu-de' }),
      el('div', { class: 'tt-o' }, el('label', { for: 'kieu-quay' }, 'Kiểu quay'), el('select', { id: 'kieu-quay', onchange: (e) => { DD.kieu_quay = e.target.value; nho.ghi({ kieu_quay: DD.kieu_quay }); tom(); } }, Object.entries(KHO.kieu_quay).map(([m, k]) => el('option', { value: m, selected: m === DD.kieu_quay }, k.ten))))),
    el('div', { class: 'hoan-cot' }, el('b', {}, 'Logo của bạn'), oLogo(x, () => { if (KHO.logo) Object.assign(KHO.logo, x); tom(); })));
  tom();
}
function moDaoDien() {
  const n = nho.doc(); DD.phu_de = n.phu_de !== false; if (Object.hasOwn(KHO.kieu_quay, n.kieu_quay ?? '')) DD.kieu_quay = n.kieu_quay;
  if (Object.hasOwn(KHO.ti_le, n.ti_le ?? '')) $(`[name=ti_le][value=${n.ti_le}]`).checked = true; $('#duyet').checked = n.duyet === true;
  for (const r of $$('[name=ti_le]')) r.onchange = () => { nho.ghi({ ti_le: r.value }); veDai(); }; $('#duyet').onchange = (e) => nho.ghi({ duyet: e.target.checked });
  veHoan();
}

/* ── Bảng phân cảnh ── */
const giay1 = (x) => x.toLocaleString('vi-VN', { maximumFractionDigits: 1 });
async function xemPhanCanh(v) {
  let b; try { b = await goi(`/api/viec/${v.id}/phan-canh`); } catch (e) { return bao(e.message); }
  $('#xem').replaceChildren(dauHop('Bảng phân cảnh'), el('p', { class: 'mo' }, b.cho_duyet ? 'Đây là từng cú máy của phim. Ưng thì bấm Vẽ phim, cú nào chưa ưng thì nhờ sửa riêng cú đó.' : 'Từng cú máy của phim. Nhờ sửa cú nào thì app làm bản mới, phim này vẫn được giữ.'),
    el('ol', { class: `cu-ds cu-${b.ti_le}` }, b.cu.map((c, i) => el('li', {}, el('img', { src: `/api/viec/${v.id}/cu/${String(i + 1).padStart(2, '0')}?l=${b.luc}`, alt: `Cú ${i + 1}${c.ke ? `: ${c.ke}` : ''}`, loading: 'lazy' }),
      el('div', { class: 'cu-than' }, el('p', {}, el('b', {}, `Cú ${i + 1}`), el('span', { class: 'nho' }, ` giây ${giay1(c.tu)} đến ${giay1(c.den)}`)), el('p', {}, c.ke || `${c.co}${c.ai.length ? `: ${c.ai.join(', ')}` : ''}`), c.loi.map((l) => el('p', { class: 'cu-loi' }, el('b', {}, l.ai), `${l.noi ? ' (nói tiếp)' : ''}: ${l.chu}`)), nut('Sửa cú này', () => sua(v, i + 1), 'nhe', { 'aria-label': `Sửa cú ${i + 1}` }))))),
    b.cho_duyet ? el('div', { class: 'cuoi-hop dinh' }, nut('Nhờ sửa cả cảnh', () => sua(v)), nut('Vẽ phim', () => vePhim(v), 'chinh')) : '');
  if (!$('#hop-xem').open) $('#hop-xem').showModal(); $('#hop-xem').scrollTop = 0;
}
const vePhim = (v) => lam(async () => { await goi(`/api/viec/${v.id}/ve`, {}); $('#hop-xem').close(); bao('Đang vẽ phim.'); });
/* Bật tắt phụ đề, logo của phim đã xong: ghép lại vài giây, không vẽ lại. */
const doiLop = (v) => {
  const x = { goc: v.logo?.goc ?? 'khong', mo_dau: v.logo?.mo_dau ?? false, ket: v.logo?.ket ?? false }; let pd = v.phu_de === true && v.co_srt;
  hop('Phụ đề và logo', [oBat(v.co_srt ? 'In phụ đề lên phim' : 'Phim này không có lời thoại để làm phụ đề', pd, (c) => { pd = c; }, { disabled: !v.co_srt }), oLogo(x, () => {}, true), el('p', { class: 'nho' }, 'Chỉ ghép lại, không phải vẽ lại phim.')], 'Ghép lại', async () => {
    const vd = $('#xem video'); if (vd) { vd.removeAttribute('src'); vd.load(); }   // Windows không cho thay tệp đang mở
    try { await goi(`/api/viec/${v.id}/hoan-thien`, { phu_de: pd, logo: KHO.logo || v.logo ? x : null }); } finally { veHoan(); await capNhat(); const m = TT.viec.find((k) => k.id === v.id); if ($('#hop-xem').open && m) xemPhim(m); }
    bao('Đã ghép lại phim.');
  });
};
const datBia = (v) => lam(async () => { const t = $('#xem video').currentTime; await goi(`/api/viec/${v.id}/bia`, { giay: t }); bao(`Đã lấy khung ở giây ${giay1(t)} làm ảnh bìa.`); });
const xuatKhac = (v) => {
  const cao = KHO.chat_luong[v.chat_luong]?.cao ?? 0, cl = el('select', { id: 'xk-cl' }, Object.entries(KHO.chat_luong).filter(([m]) => m !== 'nhap').map(([m, c]) => el('option', { value: m }, c.ten))), tl = el('select', { id: 'xk-tl' }, Object.entries(KHO.ti_le).map(([m, c]) => el('option', { value: m, selected: m === (v.ti_le ?? 'ngang') }, `${c.ten} (${c.ta})`)));
  cl.value = Object.entries(KHO.chat_luong).find(([m, c]) => m !== 'nhap' && c.cao > cao)?.[0] ?? v.chat_luong;
  hop('Xuất bản khác', [el('div', { class: 'tt-o' }, el('label', { for: 'xk-cl' }, 'Độ phân giải'), cl), el('div', { class: 'tt-o' }, el('label', { for: 'xk-tl' }, 'Khung hình'), tl), el('p', { class: 'nho' }, 'Vẽ lại đúng cảnh này, không cần Claude. Đổi khung hình thì góc máy giữ nguyên nên nhân vật ở rìa có thể bị cắt; bản cũ vẫn được giữ.')], 'Xuất phim', async () => { await goi(`/api/viec/${v.id}/ban-dep`, { chat_luong: cl.value, ti_le: tl.value }); $('#hop-xem').close(); location.hash = 'tao'; bao(`Đang xuất bản ${KHO.chat_luong[cl.value].ten}.`); });
};

/* ── Gửi yêu cầu ── */
const thoiGian = (s) => (s < 60 ? `${Math.max(1, Math.round(s))} giây` : s < 3600 ? `${Math.round(s / 60)} phút` : `${Math.floor(s / 3600)} giờ ${Math.round((s % 3600) / 60)} phút`);
const veDai = () => {
  // Chỉ so với phim cùng kiểu vẽ: hai máy vẽ chênh nhau hàng chục lần.
  const mt = TT.moi_truong, nhanh = mt ? mt.kieu_ve !== 'ky' && mt.ve_nhanh !== false : true, cung = TT.viec.filter((v) => v.giay_khung && (v.may === 'NHANH') === nhanh && KHO.chat_luong[v.chat_luong]), them = (v) => (v.giay_dung ?? 0) + (v.giay_hau ?? 0) * d / v.dai;   // dựng cảnh, rồi ảnh bìa, phụ đề, logo
  const d = +$('#dai').value, cl = $('[name=chat_luong]:checked').value, nang = (m) => KHO.chat_luong[m].rong * KHO.chat_luong[m].cao * (nhanh ? 1 : KHO.chat_luong[m].mau),
    x = cung.find((v) => v.chat_luong === cl), y = x ?? cung[0];
  $('#dai-chu').textContent = `${d} giây`; $('#nhac-tl').textContent = `Cho ${KHO.ti_le[$('[name=ti_le]:checked').value].ta}`;
  $('#nhac-dai').textContent = `${d * 24} khung hình. ${x ? `Theo phim gần nhất trên máy này, dựng mất khoảng ${thoiGian(them(x) + d * 24 * x.giay_khung)}.` : y ? `Ước chừng tối đa ${thoiGian(them(y) + d * 24 * y.giay_khung * Math.max(1, nang(cl) / nang(y.chat_luong)))} trên máy này.` : ''} ${cl === 'nhap' ? 'Bản nháp hình nhỏ để duyệt, ưng rồi xuất 1080p, 2K hoặc 4K từ Thư viện.' : 'Nên làm bản nháp trước, ưng rồi mới xuất độ phân giải này.'}`;
};
$('#dai').oninput = veDai; for (const r of $$('[name=chat_luong]')) r.onchange = veDai;
/* Nhớ model đã chọn trên trình duyệt này. */
const nhoModel = { doc: () => { try { return localStorage.getItem('ntv-model'); } catch { return null; } }, ghi: (m) => { try { localStorage.setItem('ntv-model', m); } catch { /* trình duyệt chặn lưu */ } } };
const dsModel = (o, chon) => {
  const nhom = {};
  o.replaceChildren(...Object.entries(KHO.model).flatMap(([ma, x]) => {
    const l = el('option', { value: ma }, x.ten);
    if (!x.nhom) return [l];
    if (nhom[x.nhom]) { nhom[x.nhom].append(l); return []; }
    return [nhom[x.nhom] = el('optgroup', { label: x.nhom }, l)];
  }));
  o.value = Object.hasOwn(KHO.model, chon ?? '') ? chon : 'tu_dong';
};
const veModel = () => { const o = $('#model'); if (!KHO?.model) return; if (o.options.length < 2) dsModel(o, nhoModel.doc()); $('#nhac-model').textContent = KHO.model[o.value].ta; };
$('#model').onchange = () => { nhoModel.ghi($('#model').value); veModel(); };
const tenModel = (v) => { const t = v.model_that ?? '', m = /^claude-([a-z]+)-(\d+)(?:-(\d{1,2}))?(?!\d)/.exec(t); return m ? `${m[1][0].toUpperCase()}${m[1].slice(1)} ${m[2]}${m[3] ? `.${m[3]}` : ''}` : t; };
$('#prompt').onkeydown = (e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) $('#form').requestSubmit(); };
$('#form').onsubmit = async (e) => {
  e.preventDefault();
  const loi = $('#loi-form'), g = $('#gui'); loi.hidden = true;
  if (!$('#prompt').value.trim()) { loi.textContent = 'Hãy viết vài dòng kể cảnh phim bạn muốn.'; loi.hidden = false; return $('#prompt').focus(); }
  g.disabled = true;
  try {
    await goi('/api/viec', { prompt: $('#prompt').value, boi_canh: $('#bc-chon').value || $('[name=boi_canh]:checked').value, chat_luong: $('[name=chat_luong]:checked').value, ti_le: $('[name=ti_le]:checked').value, kieu_quay: DD.kieu_quay, phu_de: DD.phu_de, duyet: $('#duyet').checked, logo: cachLogo(), model: $('#model').value, dai: +$('#dai').value, nhan_vat: chon, loi_thoai: $$('.cau').map((c) => ({ ai: $('select', c).value || null, loi: $('input[type=text]', c).value, wav: c.wav || undefined })) });
    $('#prompt').value = ''; $('#thoai').replaceChildren(); nhacTieng(); chon.length = 0; veChon(); $('[name=boi_canh][value=tu_chon]').checked = true; $('#bc-chon').value = ''; moBc();
    await capNhat(); $('aside').scrollIntoView({ block: 'nearest', behavior: 'smooth' }); bao('Đã nhận. Phim sẽ hiện trong Thư viện khi xong.');
  } catch (x) { loi.textContent = x.message; loi.hidden = false; } finally { g.disabled = false; }
};

/* ── Tự tạo nhân vật, bối cảnh ── */
const NHOM = { nhan_vat: 'nhân vật', boi_canh: 'bối cảnh' };
const taiKho = async () => { const l = KHO.logo; KHO = await goi('/api/kho'); if (l && KHO.logo) Object.assign(KHO.logo, { goc: l.goc, mo_dau: l.mo_dau, ket: l.ket });   // giữ cách đặt logo vừa chọn mà chưa bấm Làm phim
  for (let i = chon.length - 1; i >= 0; i--) { const c = chon[i], thu = (m) => dsThu().some((x) => x.ma === m); if (!thu(c.ten) && !laXe(c.ten)) chon.splice(i, 1); else if (c.cuoi && !(laXe(c.ten) && thu(c.cuoi))) c.cuoi = null; } veKho(); veChon(); veTuTao(); veHoan(); };
const macDinh = (nhom, loai) => Object.fromEntries(KHO.bang[nhom].loai[loai].truong.map((t) => [t.ma, t.mac_dinh]));
function veTuTao() {
  const o = $('#tt-ds');
  o.replaceChildren(...Object.keys(NHOM).flatMap((n) => {
    const ds = rieng(n), t = n === 'nhan_vat' ? 'Nhân vật' : 'Bối cảnh';
    return [el('h2', {}, t), ds.length ? el('div', { class: 'luoi tt-luoi' }, ds.map((x) => el('article', { class: 'phim' },
      el('div', { class: 'tt-anh' }, x.anh ? el('img', { src: anhRieng(x), alt: `Hình ${x.ten}`, loading: 'lazy' }) : ic(x.loai === 'xe' ? 'xe' : 'thu')),
      el('h3', { class: 'tt-ten' }, x.ten), x.tinh && el('p', { class: 'nho' }, x.tinh),
      el('div', { class: 'nut-ds' }, nut('Sửa', () => moSua(x), 'nhe', { 'aria-label': `Sửa ${x.ten}` }), nut('Tạo bản khác', () => moSua({ ...x, ma: undefined, ten: '' }, x), 'nhe', { 'aria-label': `Tạo bản khác từ ${x.ten}` }),
        nut('Xóa', () => hop(`Xóa ${x.ten}?`, el('p', {}, 'Phim đã làm với món này vẫn giữ nguyên. Không lấy lại được công thức.'), 'Xóa', async () => { await goi(`/api/tu-tao/${x.ma}/xoa`, {}); await taiKho(); bao(`Đã xóa ${x.ten}.`); return () => $('#t-tt').focus(); }, 'do'), 'nhe xoa', { 'aria-label': `Xóa ${x.ten}` })))))
      : el('p', { class: 'trong' }, n === 'nhan_vat' ? 'Chưa có nhân vật riêng. Tả bằng lời hoặc chọn một mẫu rồi chỉnh theo ý bạn.' : 'Chưa có bối cảnh riêng. Đổi mùa, giờ trong ngày, màu sắc và đồ trang trí hai bên đường.')];
  }));
}
let SUA = null;            // món đang sửa: { ma, nhom, loai, ten, tinh, gia_tri, chuaLuu, dung }
const dongSua = () => { SUA?.dung?.abort(); SUA = null; $('#tt-sua').hidden = true; $('#tt-kho').hidden = false; $('#t-tt').focus(); };
const quayLai = () => (SUA?.chuaLuu ? hop('Bỏ phần chưa lưu?', el('p', {}, 'Những gì bạn vừa điền chưa được lưu vào kho. Bấm Thôi để ở lại rồi bấm Lưu vào kho.'), 'Bỏ, không lưu', () => dongSua, 'do') : dongSua());
addEventListener('beforeunload', (e) => { if (SUA?.chuaLuu) { e.preventDefault(); e.returnValue = true; } });
$('#tt-nv').onclick = () => moSua({ nhom: 'nhan_vat', loai: 'thu' }); $('#tt-bc').onclick = () => moSua({ nhom: 'boi_canh', loai: 'rung' });

function moSua(x, goc) {
  const B = KHO.bang[x.nhom], S = SUA = { ten: '', tinh: '', ...x, gia_tri: { ...macDinh(x.nhom, x.loai), ...x.gia_tri }, chuaLuu: false, dung: null }, laNv = S.nhom === 'nhan_vat', f = $('#tt-sua');
  let ban = 0, daTa = !!x.gia_tri, anhMoi = false;
  const theoLoai = {}, cuaClaude = { ten: '', tinh: '' };   // giá trị đã chỉnh của từng loại; chữ do Claude điền lần trước
  const gui = () => ({ ma: S.ma, nhom: S.nhom, loai: S.loai, ten: iTen.value, tinh: iTinh.value, gia_tri: S.gia_tri });
  const khung = el('div', { class: 'tt-khung', role: 'img', 'aria-label': 'Ảnh xem thử' }), chuKhung = el('p', { class: 'nho', role: 'status' });
  const datAnh = (src) => khung.replaceChildren(src ? el('img', { src, alt: '' }) : el('p', { class: 'mo' }, 'Bấm Xem thử để thấy hình.'));
  const nen = goc ?? x; datAnh(nen.ma && nen.anh ? anhRieng(nen) : null);
  const suaChu = () => { S.chuaLuu = true; };
  const iTen = el('input', { type: 'text', maxlength: 40, value: S.ten, id: 'tt-ten', oninput: suaChu }), iTinh = el('input', { type: 'text', maxlength: 120, value: S.tinh, id: 'tt-tinh', oninput: suaChu, placeholder: laNv ? 'Ví dụ: nhút nhát nhưng tốt bụng' : 'Ví dụ: thị trấn kẹo ngọt buổi sáng' });
  const loi = el('p', { class: 'loi', role: 'alert', hidden: true }), loiTa = el('p', { class: 'loi', role: 'alert', hidden: true });
  const baoLoi = (e, o = loi) => { o.textContent = e.message; o.hidden = false; };
  const DOI = 'Bạn vừa đổi vài nét. Bấm Xem thử để cập nhật hình.';
  const doi = () => { anhMoi = false; S.chuaLuu = true; if (khung.querySelector('img')) { khung.classList.add('cu'); chuKhung.textContent = DOI; } };
  const khoa = (co) => { for (const o of [bang, hopTen, ta]) o.inert = co; f.classList.toggle('khoa', co); };
  /* Mỗi lúc một việc: việc mới thay việc cũ, và việc đã bị thay không được báo lỗi hay mở khóa nữa. */
  const cho = async (n, chu, viec, { khoaO = false, oLoi = loi } = {}) => {
    S.dung?.abort(); const a = S.dung = new AbortController(), lan = ++ban, con = () => lan === ban && SUA === S, coTieuDiem = document.activeElement === n, t0 = Date.now();
    loi.hidden = loiTa.hidden = true; f.classList.add('ban'); for (const [b, t] of nutViec) { b.disabled = true; b.textContent = t; } khoa(khoaO);
    const ve = () => { if (!con()) return; const s = Math.round((Date.now() - t0) / 1000); n.textContent = s ? `${chu} ${s} giây` : chu; }; ve();
    const dh = setInterval(ve, 1000);
    try { await viec({ con, tinHieu: a.signal, doiChu: (c) => { chu = c; ve(); } }); } catch (e) { if (con()) baoLoi(e, oLoi); } finally {
      clearInterval(dh);
      if (lan === ban) { S.dung = null; f.classList.remove('ban'); for (const [b, t] of nutViec) { b.disabled = false; b.textContent = t; } khoa(false); if (coTieuDiem && SUA === S && document.activeElement === document.body) n.focus({ preventScroll: true }); }
    }
  };
  /* Màn hẹp: khung ảnh nằm trên, cuộn tới để thấy app đang làm. */
  const hienKhung = () => { if (matchMedia('(max-width:900px)').matches) khung.scrollIntoView({ block: 'center', behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth' }); };
  const xem = async ({ con, tinHieu }) => {
    const g = gui(), dau = JSON.stringify([g.loai, g.gia_tri]), cu = chuKhung.textContent; chuKhung.textContent = 'Đang dựng hình.'; hienKhung();
    let r; try { r = await goi('/api/tu-tao/xem', g, tinHieu); } catch (e) { if (con()) chuKhung.textContent = khung.classList.contains('cu') ? cu : ''; throw e; }
    if (!con()) return;
    datAnh(`/anh-thu/${r.khoa}.png`); anhMoi = JSON.stringify([S.loai, S.gia_tri]) === dau; khung.classList.toggle('cu', !anhMoi); chuKhung.textContent = anhMoi ? '' : DOI;
  };
  const nXem = nut('Xem thử', () => cho(nXem, 'Đang dựng hình', xem)), nLuu = el('button', { class: 'nut chinh', type: 'submit' }, 'Lưu vào kho');
  const ta = el('textarea', { rows: 3, maxlength: 2000, id: 'tt-ta', oninput: suaChu, placeholder: laNv ? 'Ví dụ: chú gấu trúc béo tròn, đội mũ đỏ, lái xe bánh lớn màu xanh lá' : 'Ví dụ: đường rừng mùa đông phủ tuyết, hoàng hôn, hai bên có người tuyết và đèn lồng' });
  /* Tên và tính cách người dùng tự gõ thì giữ, chỉ thay ô trống hoặc ô chính Claude đã điền. */
  const dien = (i, k, v) => { if (!i.value.trim() || i.value === cuaClaude[k]) i.value = cuaClaude[k] = v; };
  const nTa = nut('Để Claude tạo', () => { if (!ta.value.trim()) { baoLoi(new Error('Hãy tả vài chữ trước.'), loiTa); return ta.focus(); } return cho(nTa, 'Claude đang nghĩ', async (v) => {
    const r = await goi('/api/tu-tao/goi-y', { ...gui(), mo_ta: ta.value, sua: daTa, model: $('#model').value }, v.tinHieu); if (!v.con()) return;
    if (r.loai !== S.loai) theoLoai[S.loai] = S.gia_tri;
    S.loai = r.loai; S.gia_tri = r.gia_tri; dien(iTen, 'ten', r.ten); dien(iTinh, 'tinh', r.tinh); if (r.ten && iTen.value.trim() !== r.ten) r.loi_nhan = `${r.loi_nhan ? `${r.loi_nhan} ` : ''}Claude gợi ý tên “${r.ten}”, muốn dùng thì gõ vào ô tên.`; daTa = true; veBang(); doi(); khoa(false);
    v.doiChu('Đang dựng hình');
    try { await xem(v); if (v.con() && r.loi_nhan) chuKhung.textContent = r.loi_nhan; } catch (e) { if (v.con()) { chuKhung.textContent = `Claude đã điền xong. ${r.loi_nhan ? `${r.loi_nhan} ` : ''}Bấm Xem thử để dựng hình.`; baoLoi(e); loi.scrollIntoView({ block: 'nearest' }); } }
  }, { khoaO: true, oLoi: loiTa }); }, 'chinh');
  const nutViec = new Map([nXem, nLuu, nTa].map((b) => [b, b.textContent])), bang = el('div', { class: 'tt-bang' });

  const oNhap = (t) => {
    const id = `tt-${t.ma}`, v = S.gia_tri[t.ma], dat = (x) => { S.gia_tri[t.ma] = x; daTa = true; doi(); };
    if (t.kieu === 'bat') return el('label', { class: 'tt-bat' }, el('input', { type: 'checkbox', id, checked: v, onchange: (e) => dat(e.target.checked) }), el('span', {}, t.ten));
    let o, so = null;
    if (t.kieu === 'chon') o = el('select', { id, onchange: (e) => dat(e.target.value) }, t.chon.map((c) => el('option', { value: c.ma, selected: c.ma === v }, c.ten)));
    else if (t.kieu === 'so') { const chu = (n) => n.toLocaleString('vi-VN', { maximumFractionDigits: 2 }); so = el('output', { for: id }, chu(v)); o = el('input', { type: 'range', id, min: t.min, max: t.max, step: t.buoc ?? 'any', value: v, oninput: (e) => { so.textContent = chu(+e.target.value); dat(+e.target.value); } }); o.value = v; }
    else if (t.kieu === 'mau') o = el('input', { type: 'color', id, value: v, oninput: (e) => dat(e.target.value) });
    else o = el('input', { type: 'text', id, maxlength: t.dai ?? 20, value: v, oninput: (e) => dat(e.target.value) });
    return el('div', { class: `tt-o tt-${t.kieu}` }, el('div', { class: 'tt-nhan' }, el('label', { for: id }, t.ten), so), o, t.ta && el('small', { class: 'nho' }, t.ta));
  };
  const doiLoai = (k) => { theoLoai[S.loai] = S.gia_tri; S.loai = k; S.gia_tri = theoLoai[k] ?? macDinh(S.nhom, k); veBang(); doi(); };
  /* Dựng lại bảng nhưng giữ nhóm đang mở và chỗ bàn phím đang đứng. */
  function veBang() {
    const L = B.loai[S.loai], nhom = new Map(); for (const t of L.truong) (nhom.get(t.nhom) ?? nhom.set(t.nhom, []).get(t.nhom)).push(t);
    const cu = $$('details', bang), mo = new Set(cu.filter((d) => d.open).map((d) => d.dataset.nhom)), hd = bang.contains(document.activeElement) ? document.activeElement : null, dau = hd && (hd.id || hd.dataset.giu);
    const giuMo = cu.some((d) => nhom.has(d.dataset.nhom));
    bang.replaceChildren(...[
      // Món đã lưu có thể đang được dùng làm người cưỡi hoặc xe, nên không đổi loại.
      !S.ma && el('fieldset', {}, el('legend', {}, laNv ? 'Loại nhân vật' : 'Dựa trên'), el('div', { class: 'doan' }, Object.entries(B.loai).map(([k, l]) => el('label', {}, el('input', { type: 'radio', name: 'tt-loai', value: k, 'data-giu': `loai ${k}`, checked: k === S.loai, onchange: () => doiLoai(k) }), el('span', {}, l.ten))))),
      el('fieldset', {}, el('legend', {}, 'Bắt đầu từ mẫu'), el('div', { class: 'tt-mau' }, L.mau_san.map((m) => nut(m.ten, () => { S.gia_tri = { ...macDinh(S.nhom, S.loai), ...m.gia_tri }; daTa = true; veBang(); doi(); cho(nXem, 'Đang dựng hình', xem); }, 'nhe', { 'data-giu': `mau ${m.ten}` })))),
      ...[...nhom].map(([k, ds], i) => el('details', { class: 'tt-nhom', 'data-nhom': k, open: giuMo ? mo.has(k) : i === 0 }, el('summary', { 'data-giu': `nhom ${k}` }, k), el('div', { class: 'tt-luoi-o' }, ds.map(oNhap)))),
    ].filter(Boolean));
    if (dau) $$('[id],[data-giu]', bang).find((o) => (o.id || o.dataset.giu) === dau)?.focus({ preventScroll: true });
  }
  veBang();
  const hopTen = el('div', { class: 'tt-ten-tinh' }, el('div', { class: 'tt-o' }, el('label', { for: 'tt-ten' }, laNv ? 'Tên nhân vật' : 'Tên bối cảnh'), iTen), el('div', { class: 'tt-o' }, el('label', { for: 'tt-tinh' }, laNv ? 'Tính cách' : 'Mô tả ngắn'), iTinh));
  f.classList.remove('ban', 'khoa');
  f.replaceChildren(el('div', { class: 'tt-dau' }, nut('Quay lại', quayLai, 'nhe'), el('h1', { tabindex: -1 }, S.ma ? `Sửa ${S.ten}` : goc ? `Tạo bản khác từ ${goc.ten}` : `Tạo ${NHOM[S.nhom]}`)),
    el('div', { class: 'tt-hai' },
      el('div', { class: 'tt-trai' }, khung, chuKhung, hopTen, loi, el('div', { class: 'nut-ds' }, nXem, nLuu)),
      el('div', { class: 'tt-phai' }, el('div', { class: 'tt-loi' }, el('label', { for: 'tt-ta' }, 'Tả bằng lời'), ta, nTa, loiTa), bang)));
  f.onsubmit = (e) => {
    e.preventDefault(); if (nLuu.disabled) return;
    if (!iTen.value.trim()) { baoLoi(new Error('Hãy đặt tên trước khi lưu.')); return iTen.focus(); }
    cho(nLuu, anhMoi ? 'Đang lưu' : 'Đang dựng hình và lưu', async ({ tinHieu }) => {
      try { await goi('/api/tu-tao/luu', gui(), tinHieu); } finally { if (SUA !== S) await taiKho(); }   // đã rời đi: vẫn cho kho hiện đúng thứ đang có
      if (SUA !== S) return;
      const t = iTen.value.trim(); S.chuaLuu = false; if ($('#hop-ten')?.textContent === 'Bỏ phần chưa lưu?') $('#hop').close(); await taiKho(); dongSua(); bao(`Đã lưu ${t}. Chọn được trong mục Làm phim.`);
    }, { khoaO: true });
  };
  $('#tt-kho').hidden = true; f.hidden = false; scrollTo(0, 0); $('h1', f).focus({ preventScroll: true });
}

/* ── Hộp thoại nhỏ ── */
function hop(tieuDe, than, dong, chay, lop = 'chinh') {
  const h = $('#hop'), loi = el('p', { class: 'loi', role: 'alert', hidden: true }), g = el('button', { class: `nut ${lop}`, value: 'ok' }, dong);
  $('#hop-form').replaceChildren(el('h2', { id: 'hop-ten' }, tieuDe), ...[than].flat(), loi, el('div', { class: 'cuoi-hop' }, nut('Thôi', () => h.close()), g));
  $('#hop-form').onsubmit = async (e) => { e.preventDefault(); g.disabled = true; try { const sau = await chay(); h.close(); if (typeof sau === 'function') sau(); } catch (x) { loi.textContent = x.message; loi.hidden = false; } finally { g.disabled = false; capNhat(); } };
  h.showModal(); $('textarea,input', h)?.focus();
}
const doiTen = (v) => { const i = el('input', { type: 'text', maxlength: 120, value: v.tieu_de, 'aria-labelledby': 'hop-ten' }); hop('Đổi tên phim', i, 'Lưu tên', () => goi(`/api/viec/${v.id}/doi-ten`, { ten: i.value })); i.select(); };
const xoa = (v) => hop('Xóa phim này?', el('p', {}, `“${v.tieu_de}” sẽ bị xóa khỏi máy, không lấy lại được.`), 'Xóa phim', async () => { await goi(`/api/viec/${v.id}/xoa`, {}); $('#hop-xem').close(); bao('Đã xóa phim.'); }, 'do');
const sua = (v, cu) => {
  const duyet = v.trang_thai === 'duyet';
  const t = el('textarea', { rows: 4, maxlength: 4000, 'aria-labelledby': 'hop-ten', placeholder: cu ? 'Ví dụ: máy thấp hơn, bay vòng ra trước mặt Hổ.' : 'Ví dụ: cho Hổ gầm to hơn, máy quay lại gần mặt lúc cuối.' });
  const m = el('select', { 'aria-label': 'Model viết cảnh' }); dsModel(m, v.model);
  hop(cu ? `Sửa cú ${cu} thế nào?` : 'Muốn sửa điều gì?', [t, el('label', {}, 'Model viết cảnh ', m), el('p', { class: 'nho' }, (duyet ? 'Sửa xong app cho bạn xem lại bảng phân cảnh.' : 'Claude sửa tiếp từ cảnh này. Phim cũ vẫn được giữ.') + ' Muốn thêm món tự tạo thì viết hoa đúng tên của nó.')], cu ? 'Sửa cú này' : 'Sửa cảnh', async () => { await goi(`/api/viec/${v.id}/sua`, { yeu_cau: t.value, model: m.value, cu }); $('#hop-xem').close(); location.hash = 'tao'; });
};

/* ── Xem phim, xem kịch bản ── */
$('#hop-xem').addEventListener('close', () => $('#xem').replaceChildren());
for (const h of $$('dialog')) h.addEventListener('click', (e) => { if (e.target === h) h.close(); });
async function xemKichBan(v) {
  let k; try { k = await goi(`/api/viec/${v.id}/kich-ban`); } catch (e) { return bao(e.message); }
  $('#xem').replaceChildren(dauHop('Kịch bản cảnh'), k.ghi_chu && el('p', { class: 'doan-chu' }, k.ghi_chu), el('div', {}, el('h3', {}, 'Bạn đã viết'), el('p', { class: 'doan-chu' }, k.prompt), k.yeu_cau && el('p', { class: 'doan-chu' }, `Lần sửa: ${k.yeu_cau}`)), el('details', { open: !k.ghi_chu }, el('summary', {}, 'Tệp cảnh Claude viết'), el('pre', { tabindex: 0 }, k.ma)));
  if (!$('#hop-xem').open) $('#hop-xem').showModal();
}
const dauHop = (t) => el('div', { class: 'dau-hop' }, el('h2', { id: 'xem-ten' }, t), el('button', { type: 'button', class: 'nut tron', 'aria-label': 'Đóng', onclick: () => $('#hop-xem').close() }, ic('x')));
const taiVe = (v) => el('a', { class: 'nut chinh', href: `/api/viec/${v.id}/tai`, download: '' }, ic('luu'), 'Tải về');
const nutPhim = (v) => [taiVe(v), nut('Sửa cảnh này', () => sua(v)), v.co_phan_canh && nut('Bảng phân cảnh', () => xemPhanCanh(v)), nut('Phụ đề, logo', () => doiLop(v)), nut('Xuất bản khác', () => xuatKhac(v))];
const nutPhu = (v) => [v.co_srt && el('a', { class: 'nut nhe', href: `/api/viec/${v.id}/srt`, download: '' }, 'Tải phụ đề .srt'), v.co_bia && el('a', { class: 'nut nhe', href: `/api/viec/${v.id}/tai-bia`, download: '' }, 'Tải ảnh bìa'), nut('Kịch bản', () => xemKichBan(v), 'nhe'), nut('Đổi tên', () => doiTen(v), 'nhe'), nut('Xóa', () => xoa(v), 'nhe xoa')];
function xemPhim(v) {
  $('#xem').replaceChildren(dauHop(v.tieu_de), el('video', { 'data-tl': v.ti_le ?? 'ngang', src: `/api/viec/${v.id}/phim?l=${v.phim_luc ?? 0}`, controls: true, autoplay: true, playsinline: true, poster: `/api/viec/${v.id}/bia?l=${v.bia_luc ?? 0}` }), el('div', { class: 'duoi-phim' }, nut('Lấy khung này làm ảnh bìa', () => datBia(v), 'nhe'), el('span', { class: 'nho' }, 'Dừng phim ở chỗ đẹp rồi bấm.')), v.ghi_chu ? el('p', { class: 'doan-chu' }, v.ghi_chu) : '', v.nhac_ve || v.giay_lam ? el('p', { class: 'nho' }, v.nhac_ve ?? `Dựng và vẽ trong ${thoiGian(v.giay_lam)} bằng ${v.card ?? 'máy vẽ nhanh'}.`) : '', v.nhac_hau ? el('p', { class: 'nho' }, v.nhac_hau) : '', el('div', { class: 'nut-ds' }, nutPhim(v)), el('div', { class: 'nut-ds' }, nutPhu(v)));
  if (!$('#hop-xem').open) $('#hop-xem').showModal();
}

/* ── Vẽ trạng thái ── */
const thanh = (p, nhan) => { const i = el('i'); if (p !== null) i.style.width = `${Math.max(1, p * 100)}%`; return el('div', { class: `thanh${p === null ? ' khong' : ''}`, role: 'progressbar', 'aria-label': nhan, 'aria-valuemin': 0, 'aria-valuemax': 100, 'aria-valuenow': p === null ? null : Math.round(p * 100) }, i); };
const viecMoi = (v) => {
  const api = (l) => lam(() => goi(`/api/viec/${v.id}/${l}`, {})), dang = v.trang_thai === 'claude' || v.trang_thai === 'render';
  const o = el('article', { class: `viec${dang ? ' chay' : ''}`, 'data-id': v.id });
  if (v.trang_thai === 'duyet') o.append(el('img', { 'data-tl': v.ti_le, src: `/api/viec/${v.id}/cu/01?l=${v.cu_luc}`, alt: 'Cú máy đầu tiên' }));
  if (v.co_bia && dang) o.append(el('img', { src: `/api/viec/${v.id}/bia?${v.buoc.length}`, alt: 'Ảnh xem thử của cảnh' }));
  o.append(el('p', { class: 'ten' }, v.tieu_de));
  if (dang) {
    const n = v.trang_thai === 'claude' ? 0 : v.khung >= v.tong ? 2 : 1;
    o.append(el('ol', { class: 'chang', style: 'list-style:none;margin:0;padding:0' }, ['Viết cảnh', 'Dựng hình', 'Ghép video'].map((t, i) => el('li', { class: i < n ? 'qua' : i === n ? 'nay' : '', 'aria-current': i === n ? 'step' : null }, t))));
    if (tenModel(v)) o.append(el('p', { class: 'nho' }, `Cảnh viết bằng ${tenModel(v)}${v.model_vi ? ` (${v.model_vi})` : ''}`));
    o.append(el('p', { class: 'buoc' }, v.buoc), thanh(n === 1 && v.khung ? v.khung / v.tong : null, 'Tiến độ'));
    if (n === 1 && v.tong) o.append(el('p', { class: 'so-lieu' }, el('span', {}, el('b', {}, `${v.khung}/${v.tong}`), ' khung hình'), el('span', {}, v.con_lai ? `còn khoảng ${thoiGian(v.con_lai)}` : 'đang đo thời gian')));
    if (v.trang_thai === 'render' && v.nhac_ve) o.append(el('p', { class: 'nho' }, v.nhac_ve)); else if (n && v.card) o.append(el('p', { class: 'nho' }, `Vẽ bằng ${v.card}`));
    o.append(el('div', { class: 'nut-ds' }, nut('Hủy', () => api('huy'), 'nhe', { disabled: v.buoc === 'Đang dừng' })));
  } else if (v.trang_thai === 'duyet') o.append(el('p', { class: 'buoc' }, v.buoc), el('div', { class: 'nut-ds' }, nut('Xem bảng phân cảnh', () => xemPhanCanh(v), 'nhe chinh'), nut('Vẽ luôn', () => vePhim(v), 'nhe'), nut('Xóa', () => xoa(v), 'nhe xoa')));
  else if (v.trang_thai === 'cho') o.append(el('p', { class: 'mo' }, `Đang chờ, thứ ${v.cho_thu} trong hàng`), el('div', { class: 'nut-ds' }, nut('Hủy', () => api('huy'), 'nhe')));
  else o.append(v.trang_thai === 'loi' ? el('p', { class: 'loi' }, v.loi) : el('p', { class: 'mo' }, v.buoc), el('div', { class: 'nut-ds' }, nut(v.trang_thai === 'gian_doan' ? 'Làm tiếp' : 'Làm lại', () => api('lam-lai'), 'nhe chinh'), v.co_canh && nut('Kịch bản', () => xemKichBan(v), 'nhe'), nut('Xóa', () => xoa(v), 'nhe xoa')));
  return o;
};
const phimMoi = (v) => el('article', { class: 'phim', 'data-id': v.id },
  el('button', { type: 'button', class: 'mo-xem', 'data-tl': v.ti_le, 'aria-label': `Xem phim ${v.tieu_de}`, onclick: () => xemPhim(v) }, v.co_bia && el('img', { src: `/api/viec/${v.id}/bia?l=${v.bia_luc ?? 0}`, alt: '', loading: 'lazy' }), el('span', { class: 'play' }, ic('play')), el('span', { class: 'giay' }, `${v.dai} giây`)),
  el('h2', {}, v.tieu_de), el('p', { class: 'nho' }, `${KHO.chat_luong[v.chat_luong].ten}${v.ti_le && v.ti_le !== 'ngang' ? ` · ${KHO.ti_le[v.ti_le].ten}` : ''} · ${new Date(v.xong_luc).toLocaleString('vi-VN', { dateStyle: 'short', timeStyle: 'short' })}${tenModel(v) ? ` · ${tenModel(v)}` : ''}`),
  el('div', { class: 'nut-ds' }, nut('Sửa cảnh này', () => sua(v), 'nhe'), el('a', { class: 'nut nhe', href: `/api/viec/${v.id}/tai`, download: '' }, 'Tải về'), nut('Đổi tên', () => doiTen(v), 'nhe'), nut('Xóa', () => xoa(v), 'nhe xoa')));

/* Chỉ thay phần tử có dữ liệu đổi và giữ tiêu điểm, để người dùng bàn phím không bị mất chỗ. */
function veDs(o, ds, moi, trong) {
  const cu = new Map([...o.children].map((c) => [c.dataset.id, c])), hd = document.activeElement, boc = hd?.closest?.('[data-id]'), viTri = boc && o.contains(boc) ? [boc.dataset.id, $$('button,a', boc).indexOf(hd), hd.textContent] : null;
  const ra = ds.map((v) => { const k = JSON.stringify(v), c = cu.get(v.id); if (c?.khoa === k) return c; const m = moi(v); m.khoa = k; return m; });
  const dich = ra.length ? ra : [trong()];
  if (dich.length !== o.children.length || dich.some((x, i) => x !== o.children[i])) { if (!ra.length && o.children.length === 1 && !o.firstElementChild.dataset.id) return; o.replaceChildren(...dich); }
  if (viTri && document.activeElement !== hd) { const m = $(`[data-id="${viTri[0]}"]`, o), n = m && $$('button,a', m); (n?.find((b) => b.textContent === viTri[2]) ?? n?.[viTri[1]])?.focus(); }
}
let khoaMt = '', docTruoc = '';
function veCai() {
  const m = TT.moi_truong, c = TT.cai, k = JSON.stringify([m, c, TT.dang_kiem]); if (k === khoaMt) return; khoaMt = k;
  const thieu = m?.muc.filter((x) => !x.tot) ?? [], tu = thieu.some((x) => x.tuCai);
  $('#cham-cai').hidden = !m || m.san;
  const n = $('#nhac-cai'); n.hidden = !m || m.san; n.textContent = c.chay ? 'Đang cài bộ dựng hình. Xem tiến độ trong Cài đặt.' : `App chưa sẵn sàng, còn thiếu: ${thieu.map((x) => x.ten).join(', ')}. Mở Cài đặt.`;
  $('#tong-cai').textContent = !m ? 'Đang kiểm tra máy…' : m.loi ?? (c.chay ? 'Đang cài. Bạn có thể để cửa sổ này mở và làm việc khác.' : m.san ? 'Máy đã sẵn sàng làm phim.' : tu ? 'Bấm Cài đặt, app sẽ tự tải những phần còn thiếu.' : 'Còn mục phải tự làm theo hướng dẫn bên dưới.');
  $('#cai').hidden = !tu && !c.chay; $('#cai').disabled = c.chay; $('#cai').textContent = c.chay ? 'Đang cài' : 'Cài đặt'; $('#kiem').disabled = c.chay || TT.dang_kiem; $('#kiem').textContent = TT.dang_kiem ? 'Đang kiểm tra' : 'Kiểm tra lại';
  if (m?.kieu_ve && !$('#kieu-ve').contains(document.activeElement)) $(`[name=kieu_ve][value=${m.kieu_ve}]`).checked = true;
  const t = c.tien_do;
  $('#cai-tien-do').replaceChildren(...(c.chay && t ? [el('p', { class: 'buoc' }, t.phan ? `${t.buoc}: ${Math.round(t.phan * 100)}%` : t.buoc), thanh(t.phan ?? null, t.buoc), t.chu ? el('p', { class: 'nho' }, t.chu) : ''] : c.loi ? [el('p', { class: 'loi doan-chu' }, c.loi)] : []));
  $('#muc').replaceChildren(...(m?.muc ?? []).map((x) => el('li', {}, el('span', { class: `dau-muc${x.tot ? ' tot' : ''}` }, ic(x.tot ? 'dung' : 'than')), el('div', { class: 'than' }, el('b', {}, x.ten, el('span', { class: 'an' }, x.tot ? ', đã xong' : ', cần làm')), el('p', { class: 'mo' }, x.chu),
    x.nut && nut(x.nut.chu, () => lam(async () => { await goi(`/api/claude/${x.nut.viec}`, {}); bao('Làm theo cửa sổ vừa mở, xong thì bấm Kiểm tra lại.'); })),
    x.cachLam && [el('p', {}, x.cachLam.buoc), x.cachLam.lenh && el('div', { class: 'lenh' }, el('code', { tabindex: 0 }, x.cachLam.lenh), nut('Chép', async () => { try { await navigator.clipboard.writeText(x.cachLam.lenh); bao('Đã chép lệnh.'); } catch { bao('Không chép được, hãy bôi đen lệnh rồi chép.'); } })), x.cachLam.link && el('a', { href: x.cachLam.link, target: '_blank', rel: 'noreferrer' }, 'Mở trang tải')]))));
}
function ve() {
  const lamDo = TT.viec.filter((v) => v.trang_thai !== 'xong').sort((a, b) => ({ claude: 0, render: 0, duyet: 1, cho: 2 }[a.trang_thai] ?? 3) - ({ claude: 0, render: 0, duyet: 1, cho: 2 }[b.trang_thai] ?? 3) || (a.cho_thu ?? 0) - (b.cho_thu ?? 0)), xong = TT.viec.filter((v) => v.trang_thai === 'xong');
  veDs($('#hang'), lamDo, viecMoi, () => el('p', { class: 'trong' }, 'Chưa có phim nào đang làm. Kể một cảnh rồi bấm Làm phim.')); $('aside').classList.toggle('rong-khong', !lamDo.length);
  veDs($('#ds-phim'), xong, phimMoi, () => el('p', { class: 'trong', style: 'margin-top:22px' }, 'Phim làm xong sẽ nằm ở đây. ', el('a', { href: '#tao' }, 'Làm phim đầu tiên'))); $('#ds-phim').className = xong.length ? 'luoi' : '';
  $('#so-phim').hidden = !xong.length; $('#so-phim').textContent = xong.length;
  const d = lamDo.find((v) => v.trang_thai === 'claude' || v.trang_thai === 'render'), noi = d ? d.buoc : ''; if (noi !== docTruoc) { docTruoc = noi; $('#doc-tien-do').textContent = noi; }
  veCai(); veDai(); veModel();
}
let truoc = null, dangHoi = false;
async function capNhat() {
  if (dangHoi) return; dangHoi = true;
  try {
    const m = await goi('/api/trang-thai');
    if (truoc) for (const v of m.viec) if (v.trang_thai === 'xong' && truoc.has(v.id) && truoc.get(v.id) !== 'xong') bao(`Đã xong phim “${v.tieu_de}”.`); else if (v.trang_thai === 'duyet' && truoc.has(v.id) && truoc.get(v.id) !== 'duyet') bao('Bảng phân cảnh đã sẵn sàng, mời bạn xem.');
    truoc = new Map(m.viec.map((v) => [v.id, v.trang_thai])); TT = m; $('#mat-ket-noi').hidden = true; ve();
  } catch (e) { if (/đã dừng/.test(e.message)) $('#mat-ket-noi').hidden = false; else console.error(e); } finally { dangHoi = false; }
}
for (const r of $$('[name=kieu_ve]')) r.onchange = () => lam(async () => { await goi('/api/kieu-ve', { kieu: r.value }); bao(r.value === 'ky' ? 'Phim sau sẽ vẽ kiểu Tả kỹ, lâu hơn nhiều.' : 'Phim sau sẽ dùng máy vẽ nhanh.'); });
$('#cai').onclick = () => lam(() => goi('/api/cai-dat', {})); $('#kiem').onclick = () => lam(() => goi('/api/kiem-tra', {}));
(async () => { try { KHO = await goi('/api/kho'); } catch (e) { $('#mat-ket-noi').hidden = false; return; } $('#dai').min = KHO.dai.min; $('#dai').max = KHO.dai.max; veKho(); veChon(); veTuTao(); moDaoDien(); await capNhat(); setInterval(capNhat, 1000); })();
