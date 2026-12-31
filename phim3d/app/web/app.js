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

async function goi(duong, than) {
  let r;
  try { r = await fetch(duong, than === undefined ? {} : { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(than) }); } catch { throw new Error('App đã dừng. Mở lại tệp NTVRenderVideoGame.'); }
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(d.loi || 'Có lỗi, thử lại sau.');
  return d;
}
let henBao;
const bao = (s) => { $('#bao').textContent = s; clearTimeout(henBao); henBao = setTimeout(() => { $('#bao').textContent = ''; }, 5000); };
const lam = async (f) => { try { await f(); } catch (e) { bao(e.message); } finally { capNhat(); } };

let KHO = null, TT = { viec: [], moi_truong: null };
const chon = [];               // [{ ten, cuoi }]
const ten = (ma) => [...KHO.thu, ...KHO.xe].find((x) => x.ma === ma).ten;
const laXe = (ma) => KHO.xe.some((x) => x.ma === ma);

/* ── Nền sáng, tối ── */
const nhoNen = (v) => { try { if (v === undefined) return localStorage.ntvNen; localStorage.ntvNen = v; } catch { /* trình duyệt chặn lưu */ } };
const datNen = (toi) => { document.documentElement.dataset.nen = toi ? 'toi' : 'sang'; $('#doi-nen').setAttribute('aria-pressed', toi); };
datNen(nhoNen() === 'toi');
$('#doi-nen').onclick = () => { const toi = document.documentElement.dataset.nen !== 'toi'; datNen(toi); nhoNen(toi ? 'toi' : 'sang'); };

/* ── Chuyển màn hình ── */
function doiTrang(e) {
  const t = ['tao', 'thu-vien', 'cai-dat'].includes(location.hash.slice(1)) ? location.hash.slice(1) : 'tao';
  for (const s of $$('main>section')) s.hidden = s.id !== `trang-${t}`;
  for (const a of $$('nav a')) if (a.dataset.trang === t) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
  document.title = `${{ tao: 'Làm phim', 'thu-vien': 'Thư viện', 'cai-dat': 'Cài đặt' }[t]} · NTV Render Video Game`;
  if (e) { scrollTo(0, 0); $('main').focus({ preventScroll: true }); }
}
addEventListener('hashchange', doiTrang); doiTrang();

/* ── Chọn nhân vật ── */
function veKho() {
  for (const [o, ds, k] of [['#kho-thu', KHO.thu, 'thu'], ['#kho-xe', KHO.xe, 'xe']]) {
    $(o).replaceChildren(...ds.map((x) => {
      const hinh = el('span', { class: 'hinh' }, ic(k));
      if (x.anh) { const i = el('img', { src: `/anh/${x.ma}.png`, alt: '', onerror: () => hinh.replaceChildren(ic(k)) }); hinh.replaceChildren(i); }
      return el('button', { type: 'button', class: 'nv', 'data-ma': x.ma, 'aria-pressed': 'false', onclick: () => bamNv(x.ma) }, hinh, el('b', {}, x.ten), el('small', {}, x.tinh), el('span', { class: 'dau-chon' }, ic('dung')));
    }));
  }
}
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
      el('option', { value: '' }, 'Không ai'), KHO.thu.filter((t) => t.ma === c.cuoi || !co.has(t.ma)).map((t) => el('option', { value: t.ma, selected: t.ma === c.cuoi }, t.ten)))),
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

/* ── Gửi yêu cầu ── */
const thoiGian = (s) => (s < 60 ? `${Math.max(1, Math.round(s))} giây` : s < 3600 ? `${Math.round(s / 60)} phút` : `${Math.floor(s / 3600)} giờ ${Math.round((s % 3600) / 60)} phút`);
const veDai = () => {
  // Chỉ so với phim cùng kiểu vẽ: hai máy vẽ chênh nhau hàng chục lần.
  const mt = TT.moi_truong, nhanh = mt ? mt.kieu_ve !== 'ky' && mt.ve_nhanh !== false : true, cung = TT.viec.filter((v) => v.giay_khung && (v.may === 'NHANH') === nhanh && KHO.chat_luong[v.chat_luong]), them = (v) => v.giay_dung ?? 0;
  const d = +$('#dai').value, cl = $('[name=chat_luong]:checked').value, nang = (m) => KHO.chat_luong[m].rong * KHO.chat_luong[m].cao * (nhanh ? 1 : KHO.chat_luong[m].mau),
    x = cung.find((v) => v.chat_luong === cl), y = x ?? cung[0];
  $('#dai-chu').textContent = `${d} giây`;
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
    await goi('/api/viec', { prompt: $('#prompt').value, boi_canh: $('[name=boi_canh]:checked').value, chat_luong: $('[name=chat_luong]:checked').value, model: $('#model').value, dai: +$('#dai').value, nhan_vat: chon, loi_thoai: $$('.cau').map((c) => ({ ai: $('select', c).value || null, loi: $('input[type=text]', c).value, wav: c.wav || undefined })) });
    $('#prompt').value = ''; $('#thoai').replaceChildren(); nhacTieng(); chon.length = 0; veChon();
    await capNhat(); $('aside').scrollIntoView({ block: 'nearest', behavior: 'smooth' }); bao('Đã nhận. Phim sẽ hiện trong Thư viện khi xong.');
  } catch (x) { loi.textContent = x.message; loi.hidden = false; } finally { g.disabled = false; }
};

/* ── Hộp thoại nhỏ ── */
function hop(tieuDe, than, dong, chay, lop = 'chinh') {
  const h = $('#hop'), loi = el('p', { class: 'loi', role: 'alert', hidden: true }), g = el('button', { class: `nut ${lop}`, value: 'ok' }, dong);
  $('#hop-form').replaceChildren(el('h2', { id: 'hop-ten' }, tieuDe), ...[than].flat(), loi, el('div', { class: 'cuoi-hop' }, nut('Thôi', () => h.close()), g));
  $('#hop-form').onsubmit = async (e) => { e.preventDefault(); g.disabled = true; try { await chay(); h.close(); } catch (x) { loi.textContent = x.message; loi.hidden = false; } finally { g.disabled = false; capNhat(); } };
  h.showModal(); $('textarea,input', h)?.focus();
}
const doiTen = (v) => { const i = el('input', { type: 'text', maxlength: 120, value: v.tieu_de, 'aria-labelledby': 'hop-ten' }); hop('Đổi tên phim', i, 'Lưu tên', () => goi(`/api/viec/${v.id}/doi-ten`, { ten: i.value })); i.select(); };
const xoa = (v) => hop('Xóa phim này?', el('p', {}, `“${v.tieu_de}” sẽ bị xóa khỏi máy, không lấy lại được.`), 'Xóa phim', async () => { await goi(`/api/viec/${v.id}/xoa`, {}); $('#hop-xem').close(); bao('Đã xóa phim.'); }, 'do');
const sua = (v) => {
  const t = el('textarea', { rows: 4, maxlength: 4000, 'aria-labelledby': 'hop-ten', placeholder: 'Ví dụ: cho Hổ gầm to hơn, máy quay lại gần mặt lúc cuối.' });
  const m = el('select', { 'aria-label': 'Model viết cảnh' }); dsModel(m, v.model);
  hop('Muốn sửa điều gì?', [t, el('label', {}, 'Model viết cảnh ', m), el('p', { class: 'nho' }, 'Claude sửa tiếp từ cảnh này. Phim cũ vẫn được giữ.')], 'Sửa cảnh', async () => { await goi(`/api/viec/${v.id}/sua`, { yeu_cau: t.value, model: m.value }); $('#hop-xem').close(); location.hash = 'tao'; });
};
const banDep = (v, cl) => lam(async () => { await goi(`/api/viec/${v.id}/ban-dep`, { chat_luong: cl }); $('#hop-xem').close(); location.hash = 'tao'; bao(`Đang xuất bản ${KHO.chat_luong[cl].ten}, bản cũ vẫn được giữ.`); });

/* ── Xem phim, xem kịch bản ── */
$('#hop-xem').addEventListener('close', () => $('#xem').replaceChildren());
for (const h of $$('dialog')) h.addEventListener('click', (e) => { if (e.target === h) h.close(); });
async function xemKichBan(v) {
  let k; try { k = await goi(`/api/viec/${v.id}/kich-ban`); } catch (e) { return bao(e.message); }
  $('#xem').replaceChildren(dauHop('Kịch bản cảnh'), k.ghi_chu && el('p', { class: 'doan-chu' }, k.ghi_chu), el('div', {}, el('h3', {}, 'Bạn đã viết'), el('p', { class: 'doan-chu' }, k.prompt), k.yeu_cau && el('p', { class: 'doan-chu' }, `Lần sửa: ${k.yeu_cau}`)), el('details', { open: !k.ghi_chu }, el('summary', {}, 'Tệp cảnh Claude viết'), el('pre', { tabindex: 0 }, k.ma)));
  if (!$('#hop-xem').open) $('#hop-xem').showModal();
}
const dauHop = (t) => el('div', { class: 'dau-hop' }, el('h2', { id: 'xem-ten' }, t), el('button', { type: 'button', class: 'nut tron', 'aria-label': 'Đóng', onclick: () => $('#hop-xem').close() }, ic('x')));
const nutPhim = (v) => [el('a', { class: 'nut', href: `/api/viec/${v.id}/tai`, download: '' }, ic('luu'), 'Tải về'), nut('Sửa cảnh này', () => sua(v)), ...Object.entries(KHO.chat_luong).filter(([, c]) => c.cao >= 1080 && c.cao > (KHO.chat_luong[v.chat_luong]?.cao ?? 0)).map(([m, c]) => nut(`Xuất ${c.ten}`, () => banDep(v, m))), nut('Kịch bản', () => xemKichBan(v)), nut('Đổi tên', () => doiTen(v)), nut('Xóa', () => xoa(v), 'xoa')];
function xemPhim(v) {
  $('#xem').replaceChildren(dauHop(v.tieu_de), el('video', { src: `/api/viec/${v.id}/phim`, controls: true, autoplay: true, playsinline: true, poster: `/api/viec/${v.id}/bia` }), v.ghi_chu ? el('p', { class: 'doan-chu' }, v.ghi_chu) : '', v.nhac_ve || v.giay_lam ? el('p', { class: 'nho' }, v.nhac_ve ?? `Dựng và vẽ trong ${thoiGian(v.giay_lam)} bằng ${v.card ?? 'máy vẽ nhanh'}.`) : '', el('div', { class: 'nut-ds' }, nutPhim(v)));
  $('#hop-xem').showModal();
}

/* ── Vẽ trạng thái ── */
const thanh = (p, nhan) => { const i = el('i'); if (p !== null) i.style.width = `${Math.max(1, p * 100)}%`; return el('div', { class: `thanh${p === null ? ' khong' : ''}`, role: 'progressbar', 'aria-label': nhan, 'aria-valuemin': 0, 'aria-valuemax': 100, 'aria-valuenow': p === null ? null : Math.round(p * 100) }, i); };
const viecMoi = (v) => {
  const api = (l) => lam(() => goi(`/api/viec/${v.id}/${l}`, {})), dang = v.trang_thai === 'claude' || v.trang_thai === 'render';
  const o = el('article', { class: `viec${dang ? ' chay' : ''}`, 'data-id': v.id });
  if (v.co_bia && dang) o.append(el('img', { src: `/api/viec/${v.id}/bia?${v.buoc.length}`, alt: 'Ảnh xem thử của cảnh' }));
  o.append(el('p', { class: 'ten' }, v.tieu_de));
  if (dang) {
    const n = v.trang_thai === 'claude' ? 0 : v.khung >= v.tong ? 2 : 1;
    o.append(el('ol', { class: 'chang', style: 'list-style:none;margin:0;padding:0' }, ['Viết cảnh', 'Dựng hình', 'Ghép video'].map((t, i) => el('li', { class: i < n ? 'qua' : i === n ? 'nay' : '', 'aria-current': i === n ? 'step' : null }, t))));
    if (tenModel(v)) o.append(el('p', { class: 'nho' }, `Cảnh viết bằng ${tenModel(v)}${v.model_vi ? ` (${v.model_vi})` : ''}`));
    o.append(el('p', { class: 'buoc' }, v.buoc), thanh(n === 1 && v.khung ? v.khung / v.tong : null, 'Tiến độ'));
    if (n === 1) o.append(el('p', { class: 'so-lieu' }, el('span', {}, el('b', {}, `${v.khung}/${v.tong}`), ' khung hình'), el('span', {}, v.con_lai ? `còn khoảng ${thoiGian(v.con_lai)}` : 'đang đo thời gian')));
    if (v.trang_thai === 'render' && v.nhac_ve) o.append(el('p', { class: 'nho' }, v.nhac_ve)); else if (n && v.card) o.append(el('p', { class: 'nho' }, `Vẽ bằng ${v.card}`));
    o.append(el('div', { class: 'nut-ds' }, nut('Hủy', () => api('huy'), 'nhe', { disabled: v.buoc === 'Đang dừng' })));
  } else if (v.trang_thai === 'cho') o.append(el('p', { class: 'mo' }, `Đang chờ, thứ ${v.cho_thu} trong hàng`), el('div', { class: 'nut-ds' }, nut('Hủy', () => api('huy'), 'nhe')));
  else o.append(v.trang_thai === 'loi' ? el('p', { class: 'loi' }, v.loi) : el('p', { class: 'mo' }, v.buoc), el('div', { class: 'nut-ds' }, nut(v.trang_thai === 'gian_doan' ? 'Làm tiếp' : 'Làm lại', () => api('lam-lai'), 'nhe chinh'), v.co_canh && nut('Kịch bản', () => xemKichBan(v), 'nhe'), nut('Xóa', () => xoa(v), 'nhe xoa')));
  return o;
};
const phimMoi = (v) => el('article', { class: 'phim', 'data-id': v.id },
  el('button', { type: 'button', class: 'mo-xem', 'aria-label': `Xem phim ${v.tieu_de}`, onclick: () => xemPhim(v) }, v.co_bia && el('img', { src: `/api/viec/${v.id}/bia`, alt: '', loading: 'lazy' }), el('span', { class: 'play' }, ic('play')), el('span', { class: 'giay' }, `${v.dai} giây`)),
  el('h2', {}, v.tieu_de), el('p', { class: 'nho' }, `${KHO.chat_luong[v.chat_luong].ten} · ${new Date(v.xong_luc).toLocaleString('vi-VN', { dateStyle: 'short', timeStyle: 'short' })}${tenModel(v) ? ` · ${tenModel(v)}` : ''}`),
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
  const lamDo = TT.viec.filter((v) => v.trang_thai !== 'xong').sort((a, b) => ({ claude: 0, render: 0, cho: 1 }[a.trang_thai] ?? 2) - ({ claude: 0, render: 0, cho: 1 }[b.trang_thai] ?? 2) || (a.cho_thu ?? 0) - (b.cho_thu ?? 0)), xong = TT.viec.filter((v) => v.trang_thai === 'xong');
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
    if (truoc) for (const v of m.viec) if (v.trang_thai === 'xong' && truoc.has(v.id) && truoc.get(v.id) !== 'xong') bao(`Đã xong phim “${v.tieu_de}”.`);
    truoc = new Map(m.viec.map((v) => [v.id, v.trang_thai])); TT = m; $('#mat-ket-noi').hidden = true; ve();
  } catch (e) { if (/đã dừng/.test(e.message)) $('#mat-ket-noi').hidden = false; else console.error(e); } finally { dangHoi = false; }
}
for (const r of $$('[name=kieu_ve]')) r.onchange = () => lam(async () => { await goi('/api/kieu-ve', { kieu: r.value }); bao(r.value === 'ky' ? 'Phim sau sẽ vẽ kiểu Tả kỹ, lâu hơn nhiều.' : 'Phim sau sẽ dùng máy vẽ nhanh.'); });
$('#cai').onclick = () => lam(() => goi('/api/cai-dat', {})); $('#kiem').onclick = () => lam(() => goi('/api/kiem-tra', {}));
(async () => { try { KHO = await goi('/api/kho'); } catch (e) { $('#mat-ket-noi').hidden = false; return; } $('#dai').min = KHO.dai.min; $('#dai').max = KHO.dai.max; veKho(); veChon(); await capNhat(); setInterval(capNhat, 1000); })();
