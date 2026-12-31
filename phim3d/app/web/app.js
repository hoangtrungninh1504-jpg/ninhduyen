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
  vat: 'M12 2.500 20.500 7v10L12 21.500 3.500 17V7zM3.500 7 12 11.500 20.500 7M12 11.500v10', anh: 'M4 4h16v16H4zM4 16l5-5 4 4 3-3 4 4M15.500 9.500a1 1 0 1 0 0-2 1 1 0 0 0 0 2', rac: 'M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v5M14 11v5',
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
  if (location.hash === '#tu-tao') return location.replace('#kho');   // địa chỉ cũ
  const t = ['tao', 'kho', 'thu-vien', 'cai-dat'].includes(location.hash.slice(1)) ? location.hash.slice(1) : 'tao';
  for (const s of $$('main>section')) s.hidden = s.id !== `trang-${t}`;
  for (const a of $$('nav a')) if (a.dataset.trang === t) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
  document.title = `${{ tao: 'Làm phim', kho: 'Kho tài nguyên', 'thu-vien': 'Thư viện', 'cai-dat': 'Cài đặt' }[t]} · NTV Render Video Game`;
  if (e) { scrollTo(0, 0); $('main').focus({ preventScroll: true }); }
}
addEventListener('hashchange', doiTrang); doiTrang();

/* ── Chọn nhân vật ── */
function veKho() {
  for (const [o, ds, k] of [['#kho-thu', KHO.thu.filter((x) => !tnAn(x.ma)), 'thu'], ['#kho-xe', KHO.xe.filter((x) => !tnAn(x.ma)), 'xe'], ['#kho-rieng', rieng('nhan_vat'), null]]) {
    $(o).replaceChildren(...ds.map((x) => {
      const kieu = k ?? x.loai, hinh = el('span', { class: 'hinh' }, ic(kieu));
      if (x.anh) { const i = el('img', { src: k ? `/anh/${x.ma}.png` : anhRieng(x), alt: '', onerror: () => hinh.replaceChildren(ic(kieu)) }); hinh.replaceChildren(i); }
      return el('button', { type: 'button', class: 'nv', 'data-ma': x.ma, 'aria-pressed': 'false', onclick: () => bamNv(x.ma) }, hinh, el('b', {}, x.ten), el('small', {}, x.tinh), el('span', { class: 'dau-chon' }, ic('dung')));
    }));
  }
  $('#h-thu').hidden = !$('#kho-thu').children.length; $('#h-xe').hidden = !$('#kho-xe').children.length; $('#h-rieng').hidden = !rieng('nhan_vat').length;
  for (const r of $$('[name=boi_canh]')) { r.closest('label').hidden = tnAn(r.value); if (r.checked && tnAn(r.value)) $('[name=boi_canh][value=tu_chon]').checked = true; }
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
      el('option', { value: '' }, 'Không ai'), dsThu().filter((t) => t.ma === c.cuoi || (!co.has(t.ma) && !tnAn(t.ma))).map((t) => el('option', { value: t.ma, selected: t.ma === c.cuoi }, t.ten)))),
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
    await goi('/api/viec', { prompt: $('#prompt').value, boi_canh: $('#bc-chon').value || $('[name=boi_canh]:checked').value, chat_luong: $('[name=chat_luong]:checked').value, model: $('#model').value, dai: +$('#dai').value, nhan_vat: chon, tai_nguyen: TN.phim, loi_thoai: $$('.cau').map((c) => ({ ai: $('select', c).value || null, loi: $('input[type=text]', c).value, wav: c.wav || undefined })) });
    $('#prompt').value = ''; $('#thoai').replaceChildren(); nhacTieng(); chon.length = 0; veChon(); TN.phim = []; veTnPhim(); $('[name=boi_canh][value=tu_chon]').checked = true; $('#bc-chon').value = ''; moBc();
    await capNhat(); $('aside').scrollIntoView({ block: 'nearest', behavior: 'smooth' }); bao('Đã nhận. Phim sẽ hiện trong Thư viện khi xong.');
  } catch (x) { loi.textContent = x.message; loi.hidden = false; } finally { g.disabled = false; }
};

/* ── Tự tạo nhân vật, bối cảnh ── */
const NHOM = { nhan_vat: 'nhân vật', boi_canh: 'bối cảnh' };
const taiKho = async () => { [KHO] = await Promise.all([goi('/api/kho'), taiTn()]); for (let i = chon.length - 1; i >= 0; i--) { const c = chon[i], thu = (m) => !tnAn(m) && dsThu().some((x) => x.ma === m); if (!thu(c.ten) && (tnAn(c.ten) || !laXe(c.ten))) chon.splice(i, 1); else if (c.cuoi && !(laXe(c.ten) && thu(c.cuoi))) c.cuoi = null; } veKho(); veChon(); veTn(); };
const macDinh = (nhom, loai) => Object.fromEntries(KHO.bang[nhom].loai[loai].truong.map((t) => [t.ma, t.mac_dinh]));
let SUA = null;            // món đang sửa: { ma, nhom, loai, ten, tinh, gia_tri, chuaLuu, dung }
const dongSua = () => { SUA?.dung?.abort(); SUA = null; $('#tt-sua').hidden = true; $('#tt-kho').hidden = false; $('#t-tt').focus(); };
const quayLai = () => (SUA?.chuaLuu ? hop('Bỏ phần chưa lưu?', el('p', {}, 'Những gì bạn vừa điền chưa được lưu vào kho. Bấm Thôi để ở lại rồi bấm Lưu vào kho.'), 'Bỏ, không lưu', () => dongSua, 'do') : dongSua());
addEventListener('beforeunload', (e) => { if (SUA?.chuaLuu) { e.preventDefault(); e.returnValue = true; } });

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

/* ── Kho tài nguyên ── */
/* Dữ liệu và lệnh của kho đi qua /api/kho-tn, hợp đồng ghi ở đầu app/kho_tai_nguyen.mjs. */
const TN = { muc: 'tat_ca', tim: '', nguon: '', rac: false, chon: new Set(), phim: [], moi: new Set(), D: { muc: [], mon: [], rac: [], gioi_han: {} } };
/* Chỗ cắm cho loại mới (âm thanh, logo): camMuc('am_thanh', { ten, ic, mon, tao, the, nut, lam }).
   mon(): các món dạng của /api/kho-tn khi máy chủ chưa trả kèm; tao: [[chữ nút, hàm]]; the(x): phần tử thay ảnh (nút nghe...); nut(x): nút riêng trong khung xem to;
   lam: { xoa, 'khoi-phuc', 'xoa-han', sua } khi loại đó có API riêng; mỗi hàm nhận danh sách mã, riêng sua nhận (mã, thay đổi). */
const CAM = {
  nhan_vat: { ten: 'Nhân vật', ic: 'thu', trong: 'Chưa có nhân vật nào ở đây. Tạo một nhân vật riêng rồi chọn trong mục Làm phim.', tao: [['Tạo nhân vật', () => moSua({ nhom: 'nhan_vat', loai: 'thu' })]] },
  boi_canh: { ten: 'Bối cảnh', ic: 'anh', trong: 'Chưa có bối cảnh nào ở đây.', tao: [['Tạo bối cảnh', () => moSua({ nhom: 'boi_canh', loai: 'rung' })]] },
  do_vat: { ten: 'Đồ vật 3D', ic: 'vat', trong: 'Chưa có đồ vật nào. Kéo tệp 3D (GLB, GLTF, OBJ, FBX, STL, PLY) vào đây, hoặc bấm Thêm từ máy.' },
  hinh_anh: { ten: 'Hình ảnh', ic: 'anh', trong: 'Chưa có hình nào. Kéo ảnh vào đây để dựng biển hiệu, băng rôn trong phim.' },
};
const camMuc = (ma, x) => { CAM[ma] = { ...CAM[ma], ...x }; if (KHO) veTn(); };
const DUOI_3D = ['glb', 'gltf', 'obj', 'fbx', 'stl', 'ply'], DUOI_ANH = ['png', 'jpg', 'jpeg', 'webp', 'bmp', 'gif', 'tif', 'tiff', 'heic', 'heif', 'avif'];
const tnMon = () => { const co = new Set(TN.D.mon.map((x) => x.ma)); return [...TN.D.mon, ...Object.entries(CAM).flatMap(([muc, c]) => (c.mon?.() ?? []).filter((x) => !co.has(x.ma)).map((x) => ({ nguon: 'rieng', ...x, muc })))]; };
const tnLay = (ma) => tnMon().find((x) => x.ma === ma), tnAn = (ma) => TN.D.mon.some((x) => x.ma === ma && x.an);
const boDau = (s) => String(s ?? '').normalize('NFD').replace(/\p{M}/gu, '').replace(/[đĐ]/g, 'd').toLowerCase();
const met = (n) => `${n.toLocaleString('vi-VN', { maximumFractionDigits: n < 1 ? 2 : 1 })} m`;
const tnTa = (x) => x.muc === 'do_vat' && x.kich ? `Cao ${met(x.kich[2])}` : x.muc === 'hinh_anh' && x.rong ? `${x.rong} × ${x.cao} điểm ảnh` : x.tinh ?? '';
/* Thêm dấu theo lần sửa để ảnh vừa chụp lại không lấy bản cũ trong trình duyệt. */
const tnAnh = (x) => `${x.anh}${x.anh.includes('?') ? '&' : '?'}s=${encodeURIComponent([x.luc, ...Object.values(x.chinh ?? {})].join('_'))}`;
/* Đồ vật, hình ảnh hiện trọn trong khung, không cắt mép. */
const tnVua = (x) => ['do_vat', 'hinh_anh'].includes(x.muc);
const tnHinh = (x, alt = '') => { const o = CAM[x.muc]?.the?.(x); if (o) return o; const i = ic(CAM[x.muc]?.ic ?? 'vat'); if (x.loai === 'xe') i.replaceWith(ic('xe')); return x.anh ? el('img', { src: tnAnh(x), alt, class: tnVua(x) && 'vua', loading: 'lazy', onerror: (e) => e.target.replaceWith(i) }) : i; };

async function taiTn() { TN.D = await goi('/api/kho-tn'); const co = new Set(tnMon().filter((x) => !x.an).map((x) => x.ma)); for (const m of TN.chon) if (!co.has(m)) TN.chon.delete(m); TN.phim = TN.phim.filter((m) => co.has(m)); }
/* Gọi lệnh cho nhiều món, món của loại cắm thêm có API riêng thì đi đường riêng. */
async function tnLam(viec, ma, monCua = tnLay) {
  const nhom = Map.groupBy(ma, (m) => (CAM[monCua(m)?.muc]?.lam?.[viec] ? monCua(m).muc : ''));
  for (const [k, ds] of nhom) if (k) await CAM[k].lam[viec](ds); else await goi(`/api/kho-tn/${viec}`, { ma: ds });
}

function tnLoc() {
  const t = boDau(TN.tim).split(/\s+/).filter(Boolean);
  return tnMon().filter((x) => !x.an && (TN.muc === 'tat_ca' || x.muc === TN.muc) && (!TN.nguon || x.nguon === TN.nguon) && t.every((c) => boDau(`${x.ten} ${x.tinh ?? ''}`).includes(c)))
    .sort((a, b) => (a.nguon === 'san') - (b.nguon === 'san') || (b.luc ?? 0) - (a.luc ?? 0));
}
const tnThe = (x) => el('article', { class: `tn${x.moi ? ' moi' : ''}`, 'data-id': x.ma },
  el('label', { class: 'tn-tick' }, el('input', { type: 'checkbox', checked: TN.chon.has(x.ma), 'aria-label': `Chọn ${x.ten}`, onchange: (e) => { if (e.target.checked) TN.chon.add(x.ma); else TN.chon.delete(x.ma); veChonTn(); } })),
  CAM[x.muc]?.the ? el('div', { class: 'tn-hinh' }, tnHinh(x)) : null,
  el('button', { type: 'button', class: 'tn-mo', 'aria-label': `Xem ${x.ten}`, onclick: () => xemTn(x.ma) }, CAM[x.muc]?.the ? null : el('span', { class: 'tn-hinh' }, tnHinh(x)), el('b', {}, x.ten), el('small', {}, tnTa(x)), x.nguon === 'san' && el('small', { class: 'tn-san' }, 'Có sẵn')),
  x.moi && el('div', { class: 'nut-ds' }, nut('Đổi tên', () => doiTenTn(tnLay(x.ma)), 'nhe', { 'aria-label': `Đổi tên ${x.ten}` }), x.muc === 'do_vat' && nut('Chỉnh', () => chinhTn(x.ma), 'nhe', { 'aria-label': `Chỉnh cỡ, xoay, màu ${x.ten}` })), x.moi && el('span', { class: 'tn-moi' }, 'Mới'));
/* Chọn hết chỉ lấy món của người dùng; mục toàn món có sẵn thì mới lấy món có sẵn. */
const tnHet = () => { const ds = tnLoc(), cua = ds.filter((x) => x.nguon !== 'san'); return cua.length || TN.muc === 'tat_ca' ? cua : ds; };
function veChonTn() {
  for (const a of $$('#tn-ds .tn')) { const c = TN.chon.has(a.dataset.id); a.classList.toggle('co', c); $('input', a).checked = c; }
  const n = TN.chon.size, an = [...TN.chon].filter((m) => tnLay(m)?.nguon === 'san').length, xoa = n - an; $('#tn-thanh').hidden = !n || TN.rac;
  $('#tn-so').textContent = `Đã chọn ${n} món`; $('#tn-xoa').textContent = !an ? 'Xóa' : !xoa ? 'Ẩn khỏi kho' : `Xóa ${xoa}, ẩn ${an}`; $('#tn-het').textContent = tnHet().every((x) => x.nguon !== 'san') ? 'Chọn hết món của tôi' : 'Chọn hết';
}
function veTn() {
  if (!KHO) return;
  const mon = tnMon().filter((x) => !x.an), an = tnMon().filter((x) => x.an), nRac = TN.D.rac.length + an.length;
  const muc = [['tat_ca', 'Tất cả'], ...[...new Set([...TN.D.muc.map((m) => m.ma), ...Object.keys(CAM)])].map((m) => [m, CAM[m]?.ten ?? TN.D.muc.find((x) => x.ma === m).ten])], hd = document.activeElement?.dataset?.muc;
  $('#tn-muc').replaceChildren(...muc.map(([m, t]) => el('button', { type: 'button', 'data-muc': m, 'aria-pressed': String(!TN.rac && TN.muc === m), onclick: () => { TN.muc = m; TN.rac = false; veTn(); } }, t, el('span', {}, m === 'tat_ca' ? mon.length : mon.filter((x) => x.muc === m).length))),
    el('button', { type: 'button', class: 'tn-rac', 'data-muc': 'rac', 'aria-pressed': String(TN.rac), onclick: () => { TN.rac = true; veTn(); } }, ic('rac'), 'Thùng rác', el('span', {}, nRac)));
  if (hd) $(`#tn-muc [data-muc=${hd}]`)?.focus();
  const tao = TN.muc === 'tat_ca' ? Object.values(CAM).flatMap((c) => c.tao ?? []) : CAM[TN.muc]?.tao ?? [];
  $('#tn-tao').replaceChildren(...tao.map(([t, f]) => nut(t, f)));
  $('#tn-loc').hidden = TN.rac; $('#tn-kho').hidden = TN.rac; $('#tn-o-rac').hidden = !TN.rac;
  const ds = tnLoc(), o = $('#tn-ds');
  $('#tn-trong').hidden = !!ds.length; $('#tn-dem').textContent = TN.tim && !TN.rac ? `${ds.length} món` : '';
  if (ds.length) veDs(o, ds.map((x) => ({ ...x, id: x.ma, moi: TN.moi.has(x.ma) })), tnThe); else {
    o.replaceChildren();
    const loc = TN.tim || TN.nguon; $('#tn-trong').replaceChildren(el('p', {}, loc ? 'Không có món nào khớp.' : CAM[TN.muc]?.trong ?? 'Chưa có món nào.'), ...(loc ? [nut('Bỏ lọc', () => { TN.tim = TN.nguon = ''; $('#tn-tim').value = $('#tn-nguon').value = ''; veTn(); $('#tn-tim').focus(); }, 'nhe')] : []));
  }
  veChonTn(); veRac(an); veTnPhim(); veXong();
}
function veRac(an) {
  const the = (x, ...n) => el('article', { class: 'tn', 'data-id': x.ma }, el('div', { class: 'tn-hinh' }, tnHinh(x)), el('b', {}, x.ten), x.con_ngay !== undefined && el('small', {}, x.con_ngay > 0 ? `Tự xóa hẳn sau ${x.con_ngay} ngày` : 'Sắp xóa hẳn'), el('div', { class: 'nut-ds' }, n));
  const lai = async (ma, chu) => { await tnLam('khoi-phuc', ma, tnBat); await taiKho(); bao(chu); $('#tn-muc [data-muc=rac]').focus(); };
  const han = (ds) => hop(ds.length > 1 ? `Xóa hẳn ${ds.length} món?` : `Xóa hẳn ${ds[0].ten}?`, el('p', {}, 'Không lấy lại được nữa. Phim đã làm vẫn giữ nguyên.'), 'Xóa hẳn', async () => { await tnLam('xoa-han', ds.map((x) => x.ma), tnBat); await taiKho(); bao('Đã xóa hẳn.'); return () => $('#tn-muc [data-muc=rac]').focus(); }, 'do');
  const R = TN.D.rac;
  $('#tn-o-rac').replaceChildren(
    el('div', { class: 'tn-dau-rac' }, el('div', {}, el('h2', {}, 'Món đã xóa'), el('p', { class: 'nho' }, 'Giữ 30 ngày rồi mới xóa hẳn. Phim đã làm không bị ảnh hưởng.')), R.length > 0 && nut('Dọn sạch thùng rác', () => han(R), 'nhe xoa')),
    R.length ? el('div', { class: 'tn-luoi' }, R.map((x) => the(x, nut('Khôi phục', () => lam(() => lai([x.ma], `Đã khôi phục ${x.ten}.`)), 'nhe', { 'aria-label': `Khôi phục ${x.ten}` }), nut('Xóa hẳn', () => han([x]), 'nhe xoa', { 'aria-label': `Xóa hẳn ${x.ten}` })))) : el('p', { class: 'trong' }, 'Thùng rác trống.'),
    ...(an.length ? [el('div', { class: 'tn-dau-rac' }, el('div', {}, el('h2', {}, 'Món có sẵn đang ẩn'), el('p', { class: 'nho' }, 'Claude sẽ không tự chọn những món này.')), an.length > 1 && nut('Hiện lại tất cả', () => lam(() => lai(an.map((x) => x.ma), 'Đã hiện lại tất cả.')), 'nhe')),
      el('div', { class: 'tn-luoi' }, an.map((x) => the(x, nut('Hiện lại', () => lam(() => lai([x.ma], `Đã hiện lại ${x.ten}.`)), 'nhe', { 'aria-label': `Hiện lại ${x.ten}` }))))] : []));
}
const tnBat = (ma) => tnLay(ma) ?? TN.D.rac.find((x) => x.ma === ma);

/* Xóa không hỏi lại vì luôn hoàn tác được: nút Hoàn tác, Ctrl+Z, hoặc Thùng rác. */
let henTac; const cacTac = [];           // các lần xóa trong phiên này, mới nhất ở cuối
const dongTac = () => { clearTimeout(henTac); const o = $('#tn-tac'); if (o.contains(document.activeElement)) $('#t-tt').focus({ preventScroll: true }); o.hidden = true; };
const hienTac = (chu) => { $('#tn-tac-chu').textContent = chu; $('#bao').textContent = ''; $('#tn-tac').hidden = false; $('#tn-hoan').focus({ preventScroll: true }); clearTimeout(henTac); const het = () => { henTac = setTimeout(() => ($('#tn-tac').matches(':hover') ? het() : dongTac()), 12000); }; het(); };
/* Món đang được chọn cho phim mà bị xóa thì Hoàn tác trả lại cả lựa chọn đó. */
const nhoPhim = (ma) => { const bc = $('#bc-chon').value || $('[name=boi_canh]:checked').value; return { vat: TN.phim.filter((m) => ma.includes(m)), nv: chon.filter((c) => ma.includes(c.ten) || ma.includes(c.cuoi)).map((c) => ({ ...c })), bc: ma.includes(bc) ? bc : null }; };
function traPhim({ vat, nv, bc }) {
  let co = false; const dung = (m) => chon.some((c) => c.ten === m || c.cuoi === m);
  for (const m of vat) if (tnLay(m) && !tnAn(m) && !TN.phim.includes(m) && TN.phim.length < TN_NHIEU) { TN.phim.push(m); co = true; }
  for (const c of nv) {
    const cu = chon.find((x) => x.ten === c.ten), cuoi = c.cuoi && !dung(c.cuoi) ? c.cuoi : null;
    if (cu) { if (cuoi && !cu.cuoi) { cu.cuoi = cuoi; co = true; } } else if (!dung(c.ten) && chon.length < KHO.nhieu_nhat) { chon.push({ ten: c.ten, cuoi }); co = true; }
  }
  if (bc && !$('#bc-chon').value && $('[name=boi_canh]:checked').value === 'tu_chon') { const r = $(`[name=boi_canh][value="${bc}"]`); if (r) r.checked = true; else $('#bc-chon').value = bc; moBc(); co = true; }
  if (co) { veChon(); veTnPhim(); } return co;
}
const hoanTac = () => lam(async () => {
  let t; do { t = cacTac.pop(); if (t) t.ma = t.ma.filter((m) => tnAn(m) || TN.D.rac.some((x) => x.ma === m)); } while (t && !t.ma.length);   // bỏ qua lần đã khôi phục hay đã xóa hẳn
  dongTac(); if (!t) return bao('Không còn gì để hoàn tác.');
  try { await tnLam('khoi-phuc', t.ma, (m) => t.mon.get(m)); } catch (e) { cacTac.push(t); throw e; }
  await taiKho(); const co = traPhim(t.phim), chu = `Đã lấy lại ${t.ma.length > 1 ? `${t.ma.length} món` : t.mon.get(t.ma[0]).ten}${co ? ', cả trong phim đang soạn' : ''}.`;
  if (cacTac.length) hienTac(`${chu} Còn ${cacTac.length} lần xóa trước đó.`); else bao(chu);
});
async function xoaTn(ma) {
  const mon = new Map(ma.map((m) => [m, tnLay(m)])), an = [...mon.values()].filter((x) => x.nguon === 'san').length, xoa = ma.length - an, phim = nhoPhim(ma), ten = (dem, nguon) => (dem === 1 && ma.length === 1 ? mon.get(ma[0]).ten : `${dem} món${nguon}`);
  try { await tnLam('xoa', ma); } finally { await taiKho(); }
  if ($('#hop-xem').open) $('#hop-xem').close();
  for (const m of ma) TN.chon.delete(m); veChonTn(); cacTac.push({ ma, mon, phim }); if (cacTac.length > 30) cacTac.shift();
  hienTac(!xoa ? `Đã ẩn ${ten(an, ' có sẵn')}. Món vẫn còn trong Thùng rác.` : `Đã xóa ${ten(xoa, '')}${an ? `, ẩn ${an} món có sẵn` : ''}. Còn trong Thùng rác 30 ngày.`);
}
$('#tn-hoan').onclick = hoanTac; $('#tn-tac-dong').onclick = dongTac;
addEventListener('keydown', (e) => {
  if ($('#trang-kho').hidden || $('dialog[open]') || e.target.closest?.('textarea,select,input:not([type=checkbox])')) return;
  if ((e.ctrlKey || e.metaKey) && !e.shiftKey && e.key.toLowerCase() === 'z' && cacTac.length) { e.preventDefault(); hoanTac(); }
  if (e.key === 'Delete' && TN.chon.size && !TN.rac && !$('#tt-kho').hidden) { e.preventDefault(); lam(() => xoaTn([...TN.chon])); }
  if (e.key === 'Escape' && TN.chon.size) { TN.chon.clear(); veChonTn(); }
});
$('#tn-xoa').onclick = () => lam(() => xoaTn([...TN.chon]));
$('#tn-xuat').onclick = () => lam(() => xuatTn([...TN.chon]));
$('#tn-bo').onclick = () => { TN.chon.clear(); veChonTn(); $('#t-tt').focus({ preventScroll: true }); };
$('#tn-het').onclick = () => { const ds = tnHet(); if (!ds.length) return bao('Ở đây chỉ có món có sẵn của app.'); TN.chon = new Set(ds.map((x) => x.ma)); veChonTn(); };
$('#tn-tim').oninput = (e) => { TN.tim = e.target.value; veTn(); }; $('#tn-nguon').onchange = (e) => { TN.nguon = e.target.value; veTn(); };

async function xuatTn(ma) {
  const ds = ma.filter((m) => tnLay(m)?.nguon !== 'san'), bo = ma.length - ds.length;
  if (!ds.length) return bao('Món có sẵn thì máy nào cài app cũng có, không cần xuất.');
  const r = await goi('/api/kho-tn/xuat', { ma: ds }), a = el('a', { href: r.tep, download: '' }); document.body.append(a); a.click(); a.remove();
  bao(`Đang tải tệp .ntv có ${ds.length} món. Trên máy khác, kéo tệp đó vào Kho tài nguyên.${bo ? ` Bỏ qua ${bo} món có sẵn.` : ''}`);
}

/* ── Xem to, đổi tên ── */
function xemTn(ma) {
  const x = tnLay(ma), r = KHO.rieng.find((c) => c.ma === ma), dong = () => $('#hop-xem').close();
  const dungDuoc = ['nhan_vat', 'boi_canh', 'do_vat', 'hinh_anh'].includes(x.muc);
  $('#xem').replaceChildren(dauHop(x.ten), el('div', { class: `tn-to ${x.muc}` }, tnHinh(x, `Hình ${x.ten}`)), ...[x.tinh && el('p', {}, x.tinh),
    x.muc === 'do_vat' && x.kich && el('p', { class: 'mo' }, `Ngang ${met(x.kich[0])}, dài ${met(x.kich[1])}, cao ${met(x.kich[2])}${x.tam_giac ? `. ${x.tam_giac.toLocaleString('vi-VN')} mặt tam giác` : ''}`), x.muc === 'hinh_anh' && el('p', { class: 'mo' }, tnTa(x)), x.nhac && el('p', { class: 'nho' }, x.nhac)].filter(Boolean),
    el('div', { class: 'nut-ds' }, dungDuoc && nut('Dùng trong phim', () => { dong(); dungTn(x); }, 'chinh'), CAM[x.muc]?.nut?.(x),
      x.muc === 'do_vat' && x.nguon !== 'san' && nut('Chỉnh cỡ, xoay, màu', () => { dong(); chinhTn(ma); }),
      r && [nut('Sửa', () => { dong(); moSua(r); }), nut('Tạo bản khác', () => { dong(); moSua({ ...r, ma: undefined, ten: '' }, r); })],
      x.nguon !== 'san' && [nut('Đổi tên', () => doiTenTn(x)), nut('Xuất ra tệp', () => lam(() => xuatTn([ma])))],
      nut(x.nguon === 'san' ? 'Ẩn khỏi kho' : 'Xóa', () => lam(() => xoaTn([ma])), 'xoa')));
  $('#hop-xem').showModal();
}
const doiTenTn = (x) => { const i = el('input', { type: 'text', maxlength: ['nhan_vat', 'boi_canh'].includes(x.muc) ? 40 : 60, value: x.ten, 'aria-labelledby': 'hop-ten' }); hop('Đổi tên', i, 'Lưu tên', async () => {
  const t = i.value.trim(); if (!t) throw new Error('Hãy nhập tên.'); await (CAM[x.muc]?.lam?.sua?.(x.ma, { ten: t }) ?? goi(`/api/kho-tn/${x.ma}/sua`, { ten: t })); await taiKho(); if ($('#hop-xem').open) $('#xem-ten').textContent = tnLay(x.ma)?.ten ?? t;
}); i.select(); };
function dungTn(x) {
  if (x.muc === 'boi_canh') { const r = $(`[name=boi_canh][value="${x.ma}"]`); if (r) { r.checked = true; $('#bc-chon').value = ''; } else $('#bc-chon').value = x.ma; moBc(); }
  else if (x.muc === 'nhan_vat') { if (!chon.some((c) => c.ten === x.ma || c.cuoi === x.ma)) { if (chon.length >= KHO.nhieu_nhat) return bao(`Mỗi cảnh tối đa ${KHO.nhieu_nhat} nhân vật. Bỏ bớt một nhân vật trước.`); bamNv(x.ma); } }
  else if (!batTnPhim(x.ma, true)) return;
  location.hash = 'tao'; bao(`Đã chọn ${x.ten}. Kể cảnh phim rồi bấm Làm phim.`);
}

/* ── Thêm tệp từ máy ── */
const duoiTep = (t) => /\.([^.]+)$/.exec(t.name)?.[1].toLowerCase() ?? '';
let hangNhap = Promise.resolve();
/* Tệp chưa thêm xong: hỏi lại khi rời trang, và nếu vẫn rời thì lần mở sau nói rõ tệp nào còn thiếu. */
const dangNhap = new Set(), nhoNhap = () => { try { if (dangNhap.size) sessionStorage.ntvNhap = JSON.stringify([...dangNhap].map((d) => d.ten)); else sessionStorage.removeItem('ntvNhap'); } catch { /* trình duyệt chặn lưu */ } };
addEventListener('beforeunload', (e) => { if (dangNhap.size) { e.preventDefault(); e.returnValue = true; } });
async function nhapTep(files, xong) {
  const NHAN = [...DUOI_3D, ...DUOI_ANH, 'ntv', 'zip'], nhom = await gomNhom([...files]), nhan = (n) => NHAN.includes(duoiTep(n.tep));
  const viec = nhom.filter(nhan), la = nhom.filter((n) => !nhan(n));
  const cach = (n) => TN.D.gioi_han?.cach?.[duoiTep(n.tep)], khong = la.filter((n) => !cach(n));
  for (const n of la.filter(cach)) dongNhap(n.ten).loi(cach(n));
  if (khong.length) dongNhap(khong.length > 3 ? `${khong.length} tệp` : khong.map((n) => n.ten).join(', ')).loi('Không dùng được loại tệp này. Kho nhận tệp 3D (GLB, GLTF, OBJ, FBX, STL, PLY, ZIP), ảnh (PNG, JPG, WebP) và gói .ntv.');
  for (const { ten, tep: t, thieu, chet } of viec) {
    const d = dongNhap(ten);
    if (chet) { d.loi(`Còn thiếu tệp đi kèm: ${thieu.join(', ')}. Hãy kéo tất cả các tệp vào cùng một lúc.`); continue; }
    dangNhap.add(d); nhoNhap();
    const them = async (van) => {
      if (d.bo) return;
      try {
        if (!t.size) throw new Error('Tệp trống.');
        const mb = TN.D.gioi_han?.mb; if (mb && t.size > mb * 1048576) throw new Error(`Tệp lớn quá ${mb} MB.`);
        const r = await guiTep('/api/kho-tn/nhap', t, d, van); for (const m of r.mon ?? []) TN.moi.add(m); await taiKho();
        const mon = (r.mon ?? []).map(tnLay).filter(Boolean), trung = van ? [] : r.trung ?? []; if (!mon.length && !trung.length) throw new Error('Không thêm được tệp này.');
        d.xong(mon, [r.nhac, thieu.length && `Thiếu ảnh bề mặt ${thieu.join(', ')} nên màu có thể khác.`].filter(Boolean).join(' '), trung, () => { d.lai(); xep(() => them(trung.map((x) => x.i).join(','))); }); xong?.([...mon, ...trung.map((x) => tnLay(x.ma)).filter(Boolean)]);
      } catch (e) { d.loi(e.message); }
    };
    const xep = (f) => { dangNhap.add(d); nhoNhap(); hangNhap = hangNhap.then(f).finally(() => { dangNhap.delete(d); nhoNhap(); }); }; xep(them);
  }
}
const guiTep = (duong, t, d, van) => new Promise((duoc, hong) => {
  const q = new XMLHttpRequest(); q.open('POST', duong); q.responseType = 'json'; q.setRequestHeader('content-type', 'application/octet-stream'); q.setRequestHeader('x-ten-tep', encodeURIComponent(t.name)); if (van) q.setRequestHeader('x-van-them', van);
  q.upload.onprogress = (e) => e.lengthComputable && d.phan(e.loaded / e.total);
  q.onload = () => (q.status < 300 ? duoc(q.response ?? {}) : hong(new Error(q.response?.loi ?? 'Không thêm được tệp này.'))); q.onerror = () => hong(new Error('App đã dừng. Mở lại tệp NTVRenderVideoGame.')); q.onabort = () => hong(new Error('Đã dừng.'));
  d.huy = () => q.abort(); q.send(t);
});
function dongNhap(ten) {
  const o = el('li', {}), chu = el('span', { class: 'nho' }, 'Đang chờ'), tt = el('div'), dong = el('button', { type: 'button', class: 'nut tron', 'aria-label': `Dừng thêm ${ten}`, onclick: () => { d.bo = true; d.huy?.(); if (!d.huy || d.het) { o.remove(); donNhap(); } } }, ic('x'));
  const het = () => { d.het = true; d.huy = null; tt.replaceChildren(); dong.setAttribute('aria-label', `Đóng dòng ${ten}`); };
  const trongHop = (s) => { if ($('#tn-hop-chu')) $('#tn-hop-chu').textContent = s; }; trongHop(`Đang thêm ${ten}.`);
  const d = { ten, bo: false, huy: null, het: false,
    lai: () => { d.het = false; tt.replaceChildren(); chu.textContent = 'Đang chờ'; },
    phan: (p) => { chu.textContent = p < 1 ? 'Đang chép vào kho' : 'Đang đọc và làm sạch'; tt.replaceChildren(thanh(p < 1 ? p : null, `Đang thêm ${ten}`)); },
    loi: (s) => { het(); chu.textContent = s; chu.className = 'loi'; trongHop(`${ten}: ${s}`); },
    /* Xong thì gộp vào một dòng chung; chỉ giữ dòng riêng khi có lời nhắc hoặc món đã có sẵn trong kho. */
    xong: (mon, nhac, trung, van) => {
      het(); gopXong(mon); if (!nhac && !trung.length) { o.remove(); return donNhap(); }
      chu.textContent = [trung.length && (trung.length > 1 ? `${trung.length} món này đã có trong kho.` : `Món này đã có trong kho, tên là ${trung[0].ten}.`), nhac].filter(Boolean).join(' '); trongHop(`${ten}: ${chu.textContent}`);
      if (trung.length) tt.replaceChildren(nut('Vẫn thêm', van, 'nhe'));
    } };
  o.append(el('b', {}, ten), chu, dong, tt); $('#tn-nhap').append(o); donNhap(); return d;
}
const donNhap = () => { $('#tn-nhap').hidden = !$('#tn-nhap').children.length; };
/* Một dòng cho mọi món vừa thêm. Tên lấy từ tệp thường không dấu, nên mời đặt lại ngay để khi kể chuyện app nhận ra. */
function gopXong(moi) {
  if (!moi.length) return; let o = $('#tn-xong'); if (!o) { o = el('li', { id: 'tn-xong' }); o.ma = []; $('#tn-nhap').prepend(o); } o.ma.push(...moi.map((x) => x.ma)); donNhap(); veXong();
}
const boXong = () => { TN.moi.clear(); $('#tn-xong')?.remove(); donNhap(); veTn(); };
function veXong() {
  const o = $('#tn-xong'); if (!o || o.contains(document.activeElement) && document.activeElement.matches('input')) return;
  const mon = o.ma.map(tnLay).filter(Boolean); if (!mon.length) return boXong();
  const x = mon.length === 1 ? mon[0] : null, khongDau = (y) => tnVua(y) && y.ten.normalize('NFC').toLowerCase() === boDau(y.ten), can = mon.some(khongDau), i = x && can && el('input', { type: 'text', maxlength: 60, value: x.ten, 'aria-label': `Tên của ${x.ten}` });
  o.replaceChildren(...[el('b', {}, x ? `Đã thêm ${x.ten}` : `Đã thêm ${mon.length} món vào kho`), el('span', { class: 'nho' }, can ? `Nên đặt tên có dấu, ví dụ “Xe nước mía”, để khi kể chuyện app nhận ra.${x ? '' : ' Bấm Đổi tên ở từng món bên dưới.'}` : 'Món mới nằm đầu danh sách bên dưới.'), el('button', { type: 'button', class: 'nut tron', 'aria-label': 'Đóng dòng này', onclick: boXong }, ic('x')),
    i && el('form', { class: 'tn-dat', onsubmit: (e) => { e.preventDefault(); lam(async () => { const t = i.value.trim(); if (!t) throw new Error('Hãy nhập tên.'); await goi(`/api/kho-tn/${x.ma}/sua`, { ten: t }); i.blur(); await taiKho(); bao(`Đã đặt tên ${t}.`); }); } }, i, el('button', { class: 'nut nhe', type: 'submit' }, 'Lưu tên'))].filter(Boolean));
}
try { const cu = JSON.parse(sessionStorage.ntvNhap ?? '[]'); sessionStorage.removeItem('ntvNhap'); if (cu.length) dongNhap(cu.length > 3 ? `${cu.length} tệp` : cu.join(', ')).loi('Trang bị đóng khi chưa thêm xong. Hãy thêm lại.'); } catch { /* trình duyệt chặn lưu */ }
const chonTep = (xong) => { const f = $('#tn-tep'); f.value = ''; f.onchange = () => nhapTep(f.files, xong); f.click(); };
const hienMon = (mon) => { if (mon.length && TN.muc !== 'tat_ca' && !mon.some((x) => x.muc === TN.muc)) TN.muc = mon[0].muc; TN.rac = false; TN.tim = TN.nguon = ''; $('#tn-tim').value = $('#tn-nguon').value = ''; veTn(); };
$('#tn-them').onclick = () => chonTep(hienMon);
{
  const trang = $('#trang-kho'), coTep = (e) => [...(e.dataTransfer?.types ?? [])].includes('Files'); let sau = 0;
  const duoc = () => !trang.hidden && !$('#tt-kho').hidden && !$('dialog[open]');
  addEventListener('dragenter', (e) => { if (coTep(e) && ++sau && duoc()) trang.classList.add('tha'); });
  addEventListener('dragleave', (e) => { if (coTep(e) && --sau <= 0) { sau = 0; trang.classList.remove('tha'); } });
  addEventListener('dragover', (e) => { if (coTep(e)) { e.preventDefault(); e.dataTransfer.dropEffect = duoc() ? 'copy' : 'none'; } });
  addEventListener('drop', (e) => { if (!coTep(e)) return; e.preventDefault(); sau = 0; trang.classList.remove('tha'); if (duoc()) tepTuKeo(e.dataTransfer).then((ds) => nhapTep(ds, hienMon)).catch(() => bao('Không đọc được thư mục này.')); });
}

/* ── Đồ vật, hình ảnh trong Làm phim ── */
const TN_NHIEU = 8;
function batTnPhim(ma, chi) {
  const i = TN.phim.indexOf(ma); if (i >= 0) { if (!chi) TN.phim.splice(i, 1); } else if (TN.phim.length >= TN_NHIEU) { bao(`Mỗi cảnh tối đa ${TN_NHIEU} đồ vật và hình ảnh.`); return false; } else TN.phim.push(ma);
  veTnPhim(); return true;
}
function veTnPhim() {
  $('#tn-phim').hidden = !TN.phim.length; $('#tn-phim-nhac').hidden = !TN.phim.length;
  $('#tn-phim').replaceChildren(...TN.phim.map(tnLay).map((x) => el('li', {}, el('span', { class: 'tn-nho' }, tnHinh(x)), el('b', {}, x.ten), el('button', { type: 'button', class: 'nut tron', 'aria-label': `Bỏ ${x.ten}`, onclick: () => { batTnPhim(x.ma); $('#tn-chon-phim').focus(); } }, ic('x')))));
}
/* Lưới chọn đồ vật, hình ảnh, dùng ở Làm phim và Sửa cảnh. co(mã), bam(mã). */
function luoiChon(co, bam, bo = () => false) {
  const luoi = el('div', { class: 'tn-chon' }), tim = el('input', { type: 'text', placeholder: 'Tìm theo tên', 'aria-label': 'Tìm đồ vật, hình ảnh', oninput: () => ve() });
  const ve = () => {
    const tat = tnMon().filter((x) => !x.an && tnVua(x) && !bo(x.ma)), ds = tat.filter((x) => boDau(x.ten).includes(boDau(tim.value.trim()))); tim.hidden = tat.length < 7;
    luoi.replaceChildren(...(ds.length ? ds.map((x) => el('button', { type: 'button', class: 'nv', 'aria-pressed': String(co(x.ma)), onclick: (e) => { const b = e.currentTarget; bam(x.ma); b.setAttribute('aria-pressed', co(x.ma)); } }, el('span', { class: 'hinh' }, tnHinh(x)), el('b', {}, x.ten), el('small', {}, tnTa(x)), el('span', { class: 'dau-chon' }, ic('dung'))))
      : [el('p', { class: 'trong' }, tat.length ? 'Không có món nào khớp.' : 'Kho chưa có đồ vật hay hình ảnh nào để chọn thêm.')]));
  };
  ve(); return { tim, luoi, ve };
}
$('#tn-chon-phim').onclick = () => {
  const h = $('#hop-xem'), { tim, luoi, ve: ve1 } = luoiChon((m) => TN.phim.includes(m), (m) => batTnPhim(m));
  $('#xem').replaceChildren(dauHop('Chọn đồ vật, hình ảnh'), tim, luoi, el('p', { class: 'nho', role: 'status', id: 'tn-hop-chu' }), el('div', { class: 'cuoi-hop' }, nut('Thêm từ máy', () => chonTep((mon) => { for (const x of mon) if (tnVua(x) && TN.phim.length < TN_NHIEU && !TN.phim.includes(x.ma)) TN.phim.push(x.ma); veTnPhim(); ve1(); if ($('#tn-hop-chu')) $('#tn-hop-chu').textContent = `Đã chọn ${mon.map((x) => x.ten).join(', ')}.`; })), nut('Xong', () => h.close(), 'chinh')));
  h.showModal();
};

/* ── Tệp 3D có tệp đi kèm: gói cả nhóm thành một zip không nén ── */
const tenCuoi = (s) => s.split(/[\\/]/).pop();
const canKem = (loai, chu) => {
  if (loai === 'gltf') { const j = JSON.parse(chu); return [...(j.buffers ?? []), ...(j.images ?? [])].map((x) => x.uri).filter((u) => u && !u.startsWith('data:')).map((u) => { try { return decodeURIComponent(u); } catch { return u; } }); }
  return [...chu.matchAll(loai === 'obj' ? /^\s*mtllib\s+(.+?)\s*$/gm : /^\s*(?:map_\w+|bump|norm)\s+(?:-\w+\s+(?:[\d.+-]+\s+)*)*(.+?)\s*$/gm)].map((m) => m[1]);
};
async function gomNhom(ds) {
  const theo = new Map(ds.map((t) => [tenCuoi(t.name).toLowerCase(), t])), dung = new Set(), ra = [];
  for (const t of ds) {
    const loai = duoiTep(t); if (!['gltf', 'obj'].includes(loai)) continue;
    const kem = new Map(), thieu = []; let can = [];
    const lay = (uri) => { const f = theo.get(tenCuoi(uri).toLowerCase()); if (f) { kem.set(uri.replace(/\\/g, '/').replace(/^(\.?\/)+/, ''), f); dung.add(f); } else thieu.push(tenCuoi(uri)); return f; };
    try { can = canKem(loai, await t.text()); } catch { /* tệp hỏng: để máy chủ báo */ }
    for (const u of can) { const f = lay(u); if (f && duoiTep(f) === 'mtl') for (const v of canKem('mtl', await f.text())) lay(v); }
    dung.add(t); ra.push({ t, kem, thieu, loai });
  }
  const nhom = await Promise.all(ra.map(async ({ t, kem, thieu, loai }) => ({ ten: t.name, tep: kem.size ? await goiZip([[tenCuoi(t.name), t], ...kem], `${t.name.replace(/\.[^.]+$/, '')}.zip`) : t, thieu: thieu.filter((x) => !/\.mtl$/i.test(x)), chet: loai === 'gltf' && thieu.some((x) => !/\.(png|jpe?g|webp|bmp|tga|tiff?|ktx2)$/i.test(x)) })));
  return [...nhom, ...ds.filter((t) => !dung.has(t)).map((t) => ({ ten: t.name, tep: t, thieu: [] }))];
}
const BANG_CRC = Uint32Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? (n >>> 1) ^ 0xedb88320 : n >>> 1; return n; });
async function goiZip(ds, ten) {
  const than = [], muc = []; let o = 0; const co = new Set();
  for (const [duong, f] of ds) {
    if (co.has(duong) || duong.split('/').includes('..')) continue; co.add(duong);
    const b = new Uint8Array(await f.arrayBuffer()), n = new TextEncoder().encode(duong); let c = ~0; for (const x of b) c = (c >>> 8) ^ BANG_CRC[(c ^ x) & 255]; c = ~c >>> 0;
    const dau = (giua) => { const d = new DataView(new ArrayBuffer(giua ? 46 : 30)), k = giua ? 2 : 0; d.setUint32(0, giua ? 0x02014b50 : 0x04034b50, true); if (giua) d.setUint16(4, 20, true); d.setUint16(4 + k, 20, true); d.setUint16(6 + k, 0x800, true); d.setUint16(12 + k, 0x21, true); d.setUint32(14 + k, c, true); d.setUint32(18 + k, b.length, true); d.setUint32(22 + k, b.length, true); d.setUint16(26 + k, n.length, true); if (giua) d.setUint32(42, o, true); return d; };
    muc.push(dau(true), n); than.push(dau(false), n, b); o += 30 + n.length + b.length;
  }
  const dai = muc.reduce((s, x) => s + x.byteLength, 0), het = new DataView(new ArrayBuffer(22)); het.setUint32(0, 0x06054b50, true); het.setUint16(8, co.size, true); het.setUint16(10, co.size, true); het.setUint32(12, dai, true); het.setUint32(16, o, true);
  return new File([...than, ...muc, het], ten);
}
/* Kéo cả thư mục vào cũng được. */
async function tepTuKeo(dt) {
  const goc = [...dt.items].map((i) => i.webkitGetAsEntry?.()).filter(Boolean), ra = [];
  if (!goc.some((e) => e.isDirectory)) return [...dt.files];
  const di = async (e) => { if (ra.length >= 500) return; if (e.isFile) ra.push(await new Promise((a, b) => e.file(a, b))); else { const r = e.createReader(); for (let k; (k = await new Promise((a, b) => r.readEntries(a, b))).length;) for (const c of k) await di(c); } };
  for (const e of goc) await di(e); return ra;
}

/* ── Chỉnh cỡ, xoay, màu đồ vật, xem thử 3D ngay trong trang ── */
/* Đọc luoi.npz (zip các tệp .npy) thẳng trong trình duyệt. */
async function docNpz(b) {
  const d = new DataView(b), ra = {}; let e = b.byteLength - 22; while (e > 0 && d.getUint32(e, true) !== 0x06054b50) e--;
  let p = d.getUint32(e + 16, true);
  for (let i = d.getUint16(e + 10, true); i > 0; i--) {
    const nen = d.getUint16(p + 10, true), dai = d.getUint32(p + 20, true), n = d.getUint16(p + 28, true), o = d.getUint32(p + 42, true), ten = new TextDecoder().decode(new Uint8Array(b, p + 46, n)).replace(/\.npy$/, '');
    const bd = o + 30 + d.getUint16(o + 26, true) + d.getUint16(o + 28, true), tho = b.slice(bd, bd + dai), a = nen ? await new Response(new Blob([tho]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer() : tho;
    const v = new DataView(a), v1 = v.getUint8(6) === 1, hd = (v1 ? 10 : 12) + (v1 ? v.getUint16(8, true) : v.getUint32(8, true)), dau = new TextDecoder().decode(new Uint8Array(a, 0, hd));
    const K = { f4: Float32Array, f8: Float64Array, i4: Int32Array, u4: Uint32Array, u1: Uint8Array, i8: BigInt64Array, u2: Uint16Array }[/'descr': '[<|=](\w\d)'/.exec(dau)?.[1]];
    if (K) ra[ten] = { so: new K(a.slice(hd)), hinh: (/'shape': \(([^)]*)\)/.exec(dau)?.[1].match(/\d+/g) ?? []).map(Number) };
    p += 46 + n + d.getUint16(p + 30, true) + d.getUint16(p + 32, true);
  }
  return ra;
}
const mauSo = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);
/* Máy vẽ nhỏ: sàn kẻ ô 1 m, một hình người cao 1,7 m để so cỡ, và đồ vật. ve({ co, xoay, mau }) vẽ lại. */
function xemLuoi(cv, npz, nhanHuong) {
  const gl = cv.getContext('webgl2', { antialias: true, alpha: true }); if (!gl) throw new Error('Máy này không xem được hình 3D trong trang.');
  const D = (npz.dinh ?? npz.V).so, M = (npz.mat ?? npz.T).so, C = (npz.mau ?? npz.C).so, nm = M.length;   // dinh (mét), mat tam giác, mau sRGB 0..255 theo góc: xem đầu nguon/do_vat.py
  const lop = (dinh, mau) => { const vao = gl.createVertexArray(); gl.bindVertexArray(vao); for (const [i, a] of [[0, dinh], [1, mau]]) { gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, a, gl.STATIC_DRAW); gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, 3, gl.FLOAT, false, 0, 0); } return [vao, dinh.length / 3]; };
  const vd = new Float32Array(nm * 3), vm = new Float32Array(nm * 3); let sang = 0;
  for (let i = 0; i < nm; i++) { for (let k = 0; k < 3; k++) { vd[i * 3 + k] = D[M[i] * 3 + k]; vm[i * 3 + k] = C[i * 3 + k] / 255; } sang += .2126 * vm[i * 3] + .7152 * vm[i * 3 + 1] + .0722 * vm[i * 3 + 2]; }
  sang = Math.max(.02, sang / Math.max(1, nm));   // cùng công thức nhuộm với ap_chinh trong nguon/do_vat.py
  const nd = [], tru = (r0, z0, r1, z1) => { for (let i = 0; i < 16; i++) { const g = (j) => (j / 16) * 2 * Math.PI, q = (r, z, j) => [r * Math.cos(g(j)), r * Math.sin(g(j)), z]; nd.push(...q(r0, z0, i), ...q(r0, z0, i + 1), ...q(r1, z1, i + 1), ...q(r0, z0, i), ...q(r1, z1, i + 1), ...q(r1, z1, i)); } };
  tru(.13, 0, .2, .75); tru(.2, .75, .23, 1.3); tru(.23, 1.3, .08, 1.42); for (let i = 0; i < 8; i++) { const a = (i / 8) * Math.PI, b = ((i + 1) / 8) * Math.PI; tru(.14 * Math.sin(a), 1.56 - .14 * Math.cos(a), .14 * Math.sin(b), 1.56 - .14 * Math.cos(b)); }
  const vat = lop(vd, vm), nguoi = lop(new Float32Array(nd), new Float32Array(nd.length).fill(.55)), S = 60, san = lop(new Float32Array([-S, -S, 0, S, -S, 0, S, S, 0, -S, -S, 0, S, S, 0, -S, S, 0]), new Float32Array(18));
  const ten3 = [[-.07, 0], [.07, 0], [.07, -.62], [-.07, 0], [.07, -.62], [-.07, -.62], [-.22, -.6], [.22, -.6], [0, -1]].flatMap(([x, y]) => [x, y, .012]), muiTen = lop(new Float32Array(ten3), new Float32Array(Array.from({ length: 9 }, () => [.12, .36, .9]).flat()));
  const pr = gl.createProgram(); for (const [k, s] of [[gl.VERTEX_SHADER, `#version 300 es
layout(location=0) in vec3 d;layout(location=1) in vec3 m;uniform mat4 P;uniform vec4 T;uniform vec2 L;uniform mat3 R;uniform vec3 J;out vec3 w;out vec3 c;
void main(){vec3 q=(R*d+J)*T.x;q=vec3(q.x*T.y-q.y*T.z,q.x*T.z+q.y*T.y,q.z)+vec3(L,0);w=q;c=m;gl_Position=P*vec4(q,1);}`], [gl.FRAGMENT_SHADER, `#version 300 es
precision highp float;in vec3 w;in vec3 c;uniform int K;uniform vec4 N;uniform float G,O;uniform vec3 E;out vec4 r;
void main(){if(K==1){vec2 g=abs(fract(w.xy/O-.5)-.5)/fwidth(w.xy/O);float a=1.-min(min(g.x,g.y),1.);a*=smoothstep(1.,.2,length(w.xy)/G);r=vec4(vec3(.35,.47,.75)*a*.7,a*.7);return;}
vec3 n=normalize(cross(dFdx(w),dFdy(w)));if(dot(n,E-w)<0.)n=-n;vec3 k=c;if(N.a>0.)k=N.rgb*clamp(dot(c,vec3(.2126,.7152,.0722))/N.a,.35,1.6);
float l=.62+.45*max(dot(n,normalize(vec3(.5,-.6,.8))),0.)+.1*n.z;r=vec4(clamp(k*l,0.,1.),1);}`]]) { const s1 = gl.createShader(k); gl.shaderSource(s1, s); gl.compileShader(s1); gl.attachShader(pr, s1); }
  gl.linkProgram(pr); if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) throw new Error('Máy này không xem được hình 3D trong trang.');
  const u = (n) => gl.getUniformLocation(pr, n); let hop = [0, 0, 0], lat = '', R = [], J = [];
  /* Lật theo góc vuông rồi đặt lại xuống sàn, giữa món nằm ở gốc: giống ap_chinh trong nguon/do_vat.py. */
  const datLat = ([a, b]) => {
    const g = (d) => [Math.round(Math.cos(d * Math.PI / 180)), Math.round(Math.sin(d * Math.PI / 180))], [cx, sx] = g(a), [cy, sy] = g(b);
    const H = [[cy, sy * sx, sy * cx], [0, cx, -sx], [-sy, cy * sx, cy * cx]], lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9];
    for (let i = 0; i < D.length; i += 3) for (let k = 0; k < 3; k++) { const v = H[k][0] * D[i] + H[k][1] * D[i + 1] + H[k][2] * D[i + 2]; if (v < lo[k]) lo[k] = v; if (v > hi[k]) hi[k] = v; }
    R = [0, 1, 2].flatMap((c) => H.map((h) => h[c])); J = [-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]]; hop = [(hi[0] - lo[0]) / 2, (hi[1] - lo[1]) / 2, hi[2] - lo[2]];
  };
  const may = { ngang: .6, doc: .28 }; let gan = null;
  const ve = (c = gan) => {
    gan = c; if (lat !== String(c.lat)) { lat = String(c.lat); datLat(c.lat); } const w = cv.clientWidth, h = cv.clientHeight, ti = Math.min(2, devicePixelRatio || 1); if (!w) return; if (cv.width !== Math.round(w * ti)) { cv.width = Math.round(w * ti); cv.height = Math.round(h * ti); }
    const ban = Math.hypot(hop[0], hop[1]) * c.co, cao = Math.max(1.75, hop[2] * c.co), lech = ban + .45, f = 2.4, tam = [-lech * .35, 0, cao / 2], xa = Math.max(cao * .62, (ban + lech * .5) * h / w * 1.15) * f + ban;
    const cd = Math.cos(may.doc), mat = [tam[0] + xa * Math.sin(may.ngang) * cd, tam[1] - xa * Math.cos(may.ngang) * cd, tam[2] + xa * Math.sin(may.doc)];
    const z = [mat[0] - tam[0], mat[1] - tam[1], mat[2] - tam[2]].map((v) => v / xa), xl = Math.hypot(z[0], z[1]), x = [-z[1] / xl, z[0] / xl, 0], y = [z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0]], ch = (a) => -(a[0] * mat[0] + a[1] * mat[1] + a[2] * mat[2]), fx = f * h / w, g0 = xa * .02, g1 = xa * 12, A = (g1 + g0) / (g0 - g1), B = 2 * g1 * g0 / (g0 - g1);
    const P = []; for (let i = 0; i < 4; i++) { const v = (a) => (i < 3 ? a[i] : ch(a)); P.push(fx * v(x), f * v(y), A * v(z) + (i === 3 ? B : 0), -v(z)); }
    gl.viewport(0, 0, cv.width, cv.height); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.enable(gl.DEPTH_TEST); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.useProgram(pr); gl.uniformMatrix4fv(u('P'), false, P); gl.uniform3fv(u('E'), mat); gl.uniform1f(u('G'), xa * 1.2); gl.uniform1f(u('O'), cao > 25 ? 10 : 1);
    const g = c.xoay * Math.PI / 180, dat = (k, [vao, n], T, L, N, lt) => { gl.uniformMatrix3fv(u('R'), false, lt ? R : [1, 0, 0, 0, 1, 0, 0, 0, 1]); gl.uniform3fv(u('J'), lt ? J : [0, 0, 0]); gl.uniform1i(u('K'), k); gl.uniform4fv(u('T'), T); gl.uniform2fv(u('L'), L); gl.uniform4fv(u('N'), N); gl.bindVertexArray(vao); gl.drawArrays(gl.TRIANGLES, 0, n); };
    dat(0, vat, [c.co, Math.cos(g), Math.sin(g), 0], [0, 0], c.mau ? [...mauSo(c.mau), sang] : [0, 0, 0, 0], true); dat(0, nguoi, [1, 1, 0, 0], [-lech, 0], [0, 0, 0, 0]);
    // Mũi tên nằm yên trên sàn, chỉ hướng mặt trước (-Y); người dùng xoay món cho khớp.
    const ria = (Math.abs(hop[0] * Math.sin(g)) + Math.abs(hop[1] * Math.cos(g))) * c.co, dai = Math.max(.35, Math.min(ban * .8, cao * .6)); dat(0, muiTen, [dai, 1, 0, 0], [0, -ria - dai * .12], [0, 0, 0, 0]);
    if (nhanHuong) { const q = [0, -ria - dai * 1.3, 0, 1], k = (i) => q.reduce((s, v, j) => s + P[j * 4 + i] * v, 0), s = k(3); nhanHuong.hidden = s <= 0; nhanHuong.style.left = `${Math.min(88, Math.max(12, (k(0) / s + 1) * 50))}%`; nhanHuong.style.top = `${Math.min(95, Math.max(5, (1 - k(1) / s) * 50))}%`; }
    gl.depthMask(false); dat(1, san, [1, 1, 0, 0], [0, 0], [0, 0, 0, 0]); gl.depthMask(true);
  };
  const xoay = (dx, dy) => { may.ngang -= dx; may.doc = Math.min(1.4, Math.max(.03, may.doc + dy)); ve(); };
  cv.onpointerdown = (e) => cv.setPointerCapture(e.pointerId); cv.onpointermove = (e) => { if (e.buttons) xoay(e.movementX * .01, e.movementY * .008); };
  cv.onkeydown = (e) => { const k = { ArrowLeft: [.15, 0], ArrowRight: [-.15, 0], ArrowUp: [0, .1], ArrowDown: [0, -.1] }[e.key]; if (k) { e.preventDefault(); xoay(...k); } };
  const theo = new ResizeObserver(() => gan && ve()); theo.observe(cv);
  return { ve, dong: () => { theo.disconnect(); gl.getExtension('WEBGL_lose_context')?.loseContext(); } };
}
function chinhTn(ma) {
  const x = tnLay(ma); if (!x) return;
  const S = { co: 1, xoay: 0, lat: [0, 0], mau: null, ...x.chinh }, goc0 = x.goc, dau = JSON.stringify(S), h = $('#hop-chinh'); let may = null, bo = false;
  const cv = el('canvas', { tabindex: 0, role: 'img', 'aria-label': `Hình 3D của ${x.ten}. Dùng phím mũi tên để đổi góc nhìn.` }), khung = el('div', { class: 'tn-3d' }, x.anh ? el('img', { src: tnAnh(x), alt: '' }) : el('p', { class: 'mo' }, 'Đang mở hình 3D')), nhac = el('p', { class: 'nho' }, 'Đang mở hình 3D.');
  const loi = el('p', { class: 'loi', role: 'alert', hidden: true }), kich = el('p', { class: 'nho', role: 'status' });
  // Thanh kéo theo thang nhân để món 20 cm và món 20 m đều chỉnh êm.
  let goc, cMin, cMax;
  const theoLat = () => { let [a, b, c] = goc0; if (S.lat[0] % 180) [b, c] = [c, b]; if (S.lat[1] % 180) [a, c] = [c, a]; goc = [a, b, c]; cMin = Math.min(.9, Math.max(.05, .02 / c)); cMax = Math.max(1.1, Math.min(20, 60 / c)); }; theoLat();
  const lat = (i) => { S.lat = S.lat.map((v, k) => (k === i ? (v + 90) % 360 : v)); theoLat(); doi(); };
  const kep = (c) => Math.min(cMax, Math.max(cMin, c)), so1 = (n) => +n.toFixed(n < 1 ? 2 : 1);
  const chuSo = (n) => String(so1(n)).replace('.', ','), docSo = (s) => { s = s.replace(/\s|m$/g, ''); if (s.includes(',')) s = s.replace(/\./g, '').replace(',', '.'); return /^\d*\.?\d+\.?$/.test(s) || /^\d+\.?$/.test(s) ? parseFloat(s) : NaN; };
  const keo = el('input', { type: 'range', id: 'tc-co', min: 0, max: 1000, 'aria-label': 'Kéo để đổi cỡ', oninput: () => { S.co = cMin * (cMax / cMin) ** (keo.value / 1000); doi(keo); } }), oCao = el('input', { type: 'text', id: 'tc-cao', maxlength: 8, inputmode: 'decimal', autocomplete: 'off', oninput: () => { const v = docSo(oCao.value); if (v > 0) { S.co = kep(v / goc[2]); doi(oCao); } }, onchange: () => doi() });
  const oXoay = el('input', { type: 'range', id: 'tc-xoay', min: 0, max: 359, step: 1, oninput: () => { S.xoay = +oXoay.value; doi(); } }), chuXoay = el('output', { for: 'tc-xoay' });
  const bat = el('input', { type: 'checkbox', checked: !!S.mau, onchange: () => { S.mau = bat.checked ? oMau.value : null; doi(); } }), oMau = el('input', { type: 'color', value: S.mau ?? '#2f62dd', 'aria-label': 'Màu', oninput: () => { S.mau = oMau.value; bat.checked = true; doi(); } });
  const doi = (tu) => { bo = false; if (/chưa lưu/.test(loi.textContent)) loi.hidden = true; if (tu !== keo) keo.value = Math.round(Math.log(S.co / cMin) / Math.log(cMax / cMin) * 1000); if (tu !== oCao) oCao.value = chuSo(goc[2] * S.co); oXoay.value = S.xoay; chuXoay.textContent = `${S.xoay}°`; oMau.disabled = !bat.checked; keo.setAttribute('aria-valuetext', `cao ${met(goc[2] * S.co)}`);
    kich.textContent = `Ngang ${met(goc[0] * S.co)}, dài ${met(goc[1] * S.co)}, cao ${met(goc[2] * S.co)}. Xe trong phim dài khoảng 4 m.`; try { may?.ve(S); } catch { /* card vẽ bận */ } };
  const thoi = () => { if (JSON.stringify(S) !== dau && !bo) { bo = true; loi.textContent = 'Bạn chưa lưu. Bấm Thôi lần nữa để bỏ thay đổi.'; loi.hidden = false; return; } h.close(); };
  h.nenBam = () => { if (JSON.stringify(S) === dau) return h.close(); loi.textContent = 'Bạn chưa lưu. Bấm Lưu để giữ, hoặc bấm Thôi hai lần để bỏ thay đổi.'; loi.hidden = false; loi.scrollIntoView({ block: 'nearest' }); };   // bấm trượt ra ngoài không bao giờ làm mất phần vừa chỉnh
  const luu = el('button', { class: 'nut chinh', type: 'submit' }, 'Lưu');
  const f = el('form', { onsubmit: async (e) => { e.preventDefault(); luu.disabled = true; luu.textContent = 'Đang lưu'; loi.hidden = true; try { await goi(`/api/kho-tn/${ma}/sua`, { chinh: { co: S.co, xoay: S.xoay, lat: S.lat, mau: S.mau } }); await taiKho(); h.close(); bao(`Đã lưu ${x.ten}.`); } catch (l) { loi.textContent = l.message; loi.hidden = false; } finally { luu.disabled = false; luu.textContent = 'Lưu'; } } },
    el('div', { class: 'dau-hop' }, el('h2', { id: 'chinh-ten' }, `Chỉnh ${x.ten}`), el('button', { type: 'button', class: 'nut tron', 'aria-label': 'Đóng', onclick: thoi }, ic('x'))),
    el('div', { class: 'tn-hai' }, el('div', { class: 'tn-trai' }, khung, nhac), el('div', { class: 'tn-phai' },
      el('div', { class: 'tt-o' }, el('label', { for: 'tc-cao' }, 'Chiều cao (mét)'), oCao, keo, kich),
      el('div', { class: 'tt-o' }, el('div', { class: 'tt-nhan' }, el('label', { for: 'tc-xoay' }, 'Xoay'), chuXoay), oXoay, el('small', { class: 'nho' }, 'Xoay cho mặt đẹp (cửa, bảng chữ, đầu xe) hướng theo mũi tên.'), el('div', { class: 'nut-ds' }, nut('Quay trái 90°', () => { S.xoay = (S.xoay + 270) % 360; doi(); }, 'nhe'), nut('Quay phải 90°', () => { S.xoay = (S.xoay + 90) % 360; doi(); }, 'nhe'))),
      x.chinh?.lat && el('div', { class: 'tt-o' }, el('b', {}, 'Bị nằm hoặc lộn ngược?'), el('div', { class: 'nut-ds' }, nut('Lật tới', () => lat(0), 'nhe'), nut('Lật sang bên', () => lat(1), 'nhe'))),
      el('div', { class: 'tn-mau' }, el('label', { class: 'tt-bat' }, bat, 'Tô một màu khác'), oMau),
      nut('Về như lúc thêm', () => { Object.assign(S, { co: 1, xoay: 0, lat: [0, 0], mau: null }); bat.checked = false; theoLat(); doi(); }, 'nhe'))),
    loi, el('div', { class: 'cuoi-hop' }, nut('Thôi', thoi), luu));
  h.replaceChildren(f); h.oncancel = (e) => { e.preventDefault(); thoi(); }; h.onclose = () => { may?.dong(); may = null; h.replaceChildren(); $(`#tn-ds [data-id=${ma}] .tn-mo`)?.focus({ preventScroll: true }); };
  h.showModal(); oCao.focus(); doi();
  (async () => { try {
    const r = await fetch(`/api/kho-tn/${ma}/luoi`); if (!r.ok) throw new Error('Chưa mở được hình 3D. Bạn vẫn chỉnh theo số đo được.');
    const npz = await docNpz(await r.arrayBuffer()); if (!h.open || !f.isConnected) return; const huong = el('span', { class: 'tn-huong' }, 'Mặt trước'); khung.replaceChildren(cv, huong); may = xemLuoi(cv, npz, huong); may.ve(S); nhac.textContent = 'Kéo để nhìn quanh. Mũi tên chỉ mặt trước: khi vào phim, mặt này quay theo chiều xe chạy, Claude sẽ xoay thêm cho hợp cảnh. Hình người bên cạnh cao 1,7 m, mỗi ô trên sàn là 1 m.';
  } catch (e) { if (!khung.querySelector('img') && x.anh) khung.replaceChildren(el('img', { src: tnAnh(x), alt: '' })); nhac.textContent = /3D/.test(e.message) ? e.message : 'Chưa mở được hình 3D. Bạn vẫn chỉnh theo số đo được.'; } })();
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
const sua = (v) => {
  const t = el('textarea', { rows: 4, maxlength: 4000, 'aria-labelledby': 'hop-ten', placeholder: 'Ví dụ: cho Hổ gầm to hơn, máy quay lại gần mặt lúc cuối.' });
  const m = el('select', { 'aria-label': 'Model viết cảnh' }); dsModel(m, v.model);
  /* Phim giữ bản chép riêng của từng món. Món đã chỉnh trong kho sau đó thì phải nói ra và cho lấy bản mới. */
  const cu = Object.values(v.tai_nguyen ?? {}), them = new Set(), dang = el('ul', { class: 'tn-dang' });
  const khac = (x) => { const k = tnLay(x.ma); return k && x.nhom === 'do_vat' && ['co', 'xoay', 'lat', 'mau'].some((c) => JSON.stringify(k.chinh?.[c] ?? null) !== JSON.stringify(x.chinh?.[c] ?? null)) ? k : null; };
  const doiGi = (x, k) => (Math.abs(k.kich[2] - x.kich[2]) > .01 ? `Phim đang dùng cỡ cao ${met(x.kich[2])}, trong kho đã chỉnh thành ${met(k.kich[2])}.` : 'Món này đã được chỉnh lại trong kho sau khi làm phim.');
  dang.append(...cu.map((x) => { const k = khac(x), co = tnLay(x.ma); return el('li', {}, el('span', { class: 'tn-nho' }, tnHinh(co ?? { muc: x.nhom })), el('div', {}, el('b', {}, x.ten), k && el('small', { class: 'nho' }, doiGi(x, k)), k && el('label', { class: 'tt-bat' }, el('input', { type: 'checkbox', onchange: (e) => { if (e.target.checked) them.add(x.ma); else them.delete(x.ma); } }), el('span', {}, 'Lấy bản mới trong kho')))); }));
  const nhac = el('p', { class: 'nho', role: 'status' }), { tim, luoi } = luoiChon((ma) => them.has(ma), (ma) => { if (them.has(ma)) them.delete(ma); else if (them.size >= TN_NHIEU) nhac.textContent = `Mỗi lần chọn tối đa ${TN_NHIEU} món.`; else { them.add(ma); nhac.textContent = ''; } }, (ma) => cu.some((x) => x.ma === ma));
  hop('Muốn sửa điều gì?', [t, cu.length && el('div', { class: 'tt-o' }, el('b', {}, 'Đồ vật, hình ảnh trong phim này'), dang), el('details', { class: 'tn-them-sua' }, el('summary', {}, 'Thêm đồ vật, hình ảnh từ kho'), tim, luoi, nhac), el('label', {}, 'Model viết cảnh ', m), el('p', { class: 'nho' }, 'Claude sửa tiếp từ cảnh này. Phim cũ vẫn được giữ. Muốn thêm nhân vật, bối cảnh tự tạo thì viết hoa đúng tên của nó.')].filter(Boolean), 'Sửa cảnh', async () => { await goi(`/api/viec/${v.id}/sua`, { yeu_cau: t.value, model: m.value, tai_nguyen: [...them] }); $('#hop-xem').close(); location.hash = 'tao'; });
};
const banDep = (v, cl) => lam(async () => { await goi(`/api/viec/${v.id}/ban-dep`, { chat_luong: cl }); $('#hop-xem').close(); location.hash = 'tao'; bao(`Đang xuất bản ${KHO.chat_luong[cl].ten}, bản cũ vẫn được giữ.`); });

/* ── Xem phim, xem kịch bản ── */
$('#hop-xem').addEventListener('close', () => $('#xem').replaceChildren());
/* Bấm ra vùng tối thì đóng, chỉ khi cả lúc nhấn lẫn lúc thả đều ở ngoài hộp. Hộp đang gõ dở thì không đóng kiểu này. */
for (const h of $$('dialog')) {
  const ngoai = (e) => { const r = h.getBoundingClientRect(); return e.target === h && (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom); }; let nhan = false;
  h.addEventListener('pointerdown', (e) => { nhan = ngoai(e); });
  h.addEventListener('click', (e) => { if (!nhan || !ngoai(e)) return; nhan = false; if (h.nenBam) h.nenBam(); else if (![...h.querySelectorAll('textarea,input[type=text]')].some((i) => i.value !== i.defaultValue && i.closest('form'))) h.close(); });
}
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
(async () => { try { [KHO] = await Promise.all([goi('/api/kho'), taiTn()]); } catch (e) { $('#mat-ket-noi').hidden = false; return; } $('#dai').min = KHO.dai.min; $('#dai').max = KHO.dai.max; veKho(); veChon(); veTn(); await capNhat(); setInterval(capNhat, 1000); })();
