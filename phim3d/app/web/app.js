const $ = (s, g = document) => g.querySelector(s), $$ = (s, g = document) => [...g.querySelectorAll(s)];
/* Dựng phần tử bằng textContent nên tên phim và lời thoại không bao giờ thành HTML. */
const el = (the, tt = {}, ...con) => {
  const e = document.createElement(the);
  for (const [k, v] of Object.entries(tt)) if (v === undefined || v === null || v === false) continue; else if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else if (k === 'value') e.value = v; else e.setAttribute(k, v === true ? '' : v);
  e.append(...con.flat(9).filter((c) => c !== null && c !== undefined && c !== false)); return e;
};
const NET = {
  dung: 'm5 12 5 5L20 7', x: 'M18 6 6 18M6 6l12 12', dung_lai: 'M7 6h10v12H7z', play: 'm7 4 13 8-13 8z', tieng: 'M12 3v18M7 8v8M2 10v4M17 7v10M22 10v4', luu: 'M12 3v12m-5-5 5 5 5-5M4 21h16',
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

/* ── Nghe thử: mỗi lúc một âm ── */
const loa = new Audio(); let dangNghe = null;
const veNghe = () => { for (const b of $$('.nghe')) { const c = b.dataset.nghe === dangNghe; if ((b.getAttribute('aria-pressed') === 'true') === c) continue; b.setAttribute('aria-pressed', c); b.replaceChildren(ic(c ? 'dung_lai' : 'play')); } };
function tatNghe() { dangNghe = null; loa.pause(); veNghe(); }
async function phat(src) { dangNghe = src; loa.src = src; veNghe(); try { await loa.play(); } catch (e) { if (dangNghe !== src || e.name === 'AbortError') return; tatNghe(); if (e.name !== 'NotAllowedError') bao('Không phát được âm này.'); } }
loa.onended = tatNghe;
const nutNghe = (src, ten) => el('button', { type: 'button', class: 'nut nghe', 'data-nghe': src, 'aria-pressed': String(src === dangNghe), 'aria-label': `Nghe ${ten}`, onclick: () => (dangNghe === src ? tatNghe() : phat(src)) }, ic(src === dangNghe ? 'dung_lai' : 'play'));

/* ── Chuyển màn hình ── */
function doiTrang(e) {
  const t = ['tao', 'tu-tao', 'am-thanh', 'thu-vien', 'cai-dat'].includes(location.hash.slice(1)) ? location.hash.slice(1) : 'tao';
  for (const s of $$('main>section')) s.hidden = s.id !== `trang-${t}`;
  for (const a of $$('nav a')) if (a.dataset.trang === t) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
  document.title = `${{ tao: 'Làm phim', 'tu-tao': 'Tự tạo', 'am-thanh': 'Âm thanh', 'thu-vien': 'Thư viện', 'cai-dat': 'Cài đặt' }[t]} · NTV Render Video Game`;
  tatNghe();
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
function nhacTieng() { const ds = $$('.cau'); $('#nhac-tieng').hidden = !ds.length || boPhim?.doc().giong || ds.every((c) => c.wav); }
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
    await goi('/api/viec', { prompt: $('#prompt').value, boi_canh: $('#bc-chon').value || $('[name=boi_canh]:checked').value, chat_luong: $('[name=chat_luong]:checked').value, model: $('#model').value, dai: +$('#dai').value, am_thanh: boPhim.doc(), nhan_vat: chon, loi_thoai: $$('.cau').map((c) => ({ ai: $('select', c).value || null, loi: $('input[type=text]', c).value, wav: c.wav || undefined })) });
    $('#prompt').value = ''; hoiTenAm(); $('#thoai').replaceChildren(); nhacTieng(); chon.length = 0; veChon(); $('[name=boi_canh][value=tu_chon]').checked = true; $('#bc-chon').value = ''; moBc(); boPhim.boChon();
    await capNhat(); $('aside').scrollIntoView({ block: 'nearest', behavior: 'smooth' }); bao('Đã nhận. Phim sẽ hiện trong Thư viện khi xong.');
  } catch (x) { loi.textContent = x.message; loi.hidden = false; } finally { g.disabled = false; }
};

/* ── Tự tạo nhân vật, bối cảnh ── */
const NHOM = { nhan_vat: 'nhân vật', boi_canh: 'bối cảnh' };
const taiKho = async () => { KHO = await goi('/api/kho'); for (let i = chon.length - 1; i >= 0; i--) { const c = chon[i], thu = (m) => dsThu().some((x) => x.ma === m); if (!thu(c.ten) && !laXe(c.ten)) chon.splice(i, 1); else if (c.cuoi && !(laXe(c.ten) && thu(c.cuoi))) c.cuoi = null; } veKho(); veChon(); veTuTao(); veAm(); };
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
/* Một ô trong bảng chỉnh, dựng theo kiểu của trường. */
function oTruong(t, v, dat, dau = 'tt') {
  const id = `${dau}-${t.ma}`;
  if (t.kieu === 'bat') return el('label', { class: 'tt-bat' }, el('input', { type: 'checkbox', id, checked: v, onchange: (e) => dat(e.target.checked) }), el('span', {}, t.ten));
  let o, so = null;
  if (t.kieu === 'chon') o = el('select', { id, onchange: (e) => dat(e.target.value) }, t.chon.map((c) => el('option', { value: c.ma, selected: c.ma === v }, c.ten)));
  else if (t.kieu === 'so') { const chu = (n) => n.toLocaleString('vi-VN', { maximumFractionDigits: 2 }); so = el('output', { for: id }, chu(v)); o = el('input', { type: 'range', id, min: t.min, max: t.max, step: t.buoc ?? 'any', value: v, oninput: (e) => { so.textContent = chu(+e.target.value); dat(+e.target.value); } }); o.value = v; }
  else if (t.kieu === 'mau') o = el('input', { type: 'color', id, value: v, oninput: (e) => dat(e.target.value) });
  else o = el('input', { type: 'text', id, maxlength: t.dai ?? 20, value: v, oninput: (e) => dat(e.target.value) });
  return el('div', { class: `tt-o tt-${t.kieu}` }, el('div', { class: 'tt-nhan' }, el('label', { for: id }, t.ten), so), o, t.ta && el('small', { class: 'nho' }, t.ta));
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

  const oNhap = (t) => oTruong(t, S.gia_tri[t.ma], (x) => { S.gia_tri[t.ma] = x; daTa = true; doi(); });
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

/* ── Âm thanh: kho ── */
const giayChu = (d) => (d < 60 ? `${d.toLocaleString('vi-VN', { maximumFractionDigits: 1 })} giây` : `${Math.floor(d / 60)} phút ${Math.round(d % 60)} giây`.replace(' 60 giây', ' 59 giây'));
const nangChu = (b) => (b < 1e5 ? `${Math.max(1, Math.round(b / 1e3))} KB` : b < 1e9 ? `${(b / 1e6).toLocaleString('vi-VN', { maximumFractionDigits: 1 })} MB` : `${(b / 1e9).toLocaleString('vi-VN', { maximumFractionDigits: 1 })} GB`);
const amSrc = (x) => `/am/${x.ma}.wav?l=${x.luc}`, khongDau = (t) => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/gi, 'd').toLowerCase();
const timAm = (chu, ngan) => KHO.am.ds.filter((x) => (!ngan || x.loai === ngan) && khongDau(x.ten).includes(khongDau(chu.trim())));
let nganAm = '', AM_MOI = new Set();
/* Dưới ô kể chuyện: âm nào trong kho sẽ được dùng, tên nào không thấy. */
function theoTenAm(o, noi) {
  let hen = null, lan = 0, truoc = null;
  const hoi = async () => {
    const ke = o.value, khoa = JSON.stringify([ke, KHO?.am.ds.map((x) => x.ten)]); if (khoa === truoc || !KHO) return; truoc = khoa; const l = ++lan;
    let g = { dung: [], gan: [], thieu: [] }; if (ke.trim() && (KHO.am.ds.length || /kho|\.\w{3,4}/i.test(ke))) try { g = await goi('/api/am-thanh/goi-ten', { ke }); } catch { return; }
    if (l !== lan) return;
    const q = (ds) => ds.map((t) => `“${t}”`).join(', ');
    const dong = [g.dung.length > 0 && el('span', {}, `Sẽ dùng từ kho: ${q(g.dung)}.`), g.thieu.length > 0 && el('span', { class: 'thieu' }, `Không thấy ${q(g.thieu)} trong kho.${g.gan.length ? ` Có tên gần giống: ${q(g.gan)}, Claude sẽ tự xem có đúng ý không.` : ' Claude sẽ tự tạo tiếng này.'}`)].filter(Boolean);
    noi.hidden = !dong.length; noi.replaceChildren(...dong);
  };
  o.addEventListener('input', () => { clearTimeout(hen); hen = setTimeout(hoi, 450); });
  return () => { clearTimeout(hen); return hoi(); };
}
const hoiTenAm = theoTenAm($('#prompt'), $('#am-goi'));
const taiAm = async () => { KHO.am = (await goi('/api/kho')).am; veAm(); };
function veAm() {
  const A = KHO.am, hd = document.activeElement, giu = hd?.dataset?.giu;
  $('#am-loc').hidden = !A.ds.length;
  $('#am-ngan').replaceChildren(...[['', 'Tất cả'], ...Object.entries(A.loai)].map(([k, t]) => { const n = A.ds.filter((x) => !k || x.loai === k).length; return nut(`${t} ${n}`, () => { nganAm = k; veAm(); }, 'nhe', { 'aria-pressed': String(k === nganAm), 'data-giu': `ngan ${k}` }); }));
  const ds = timAm($('#am-tim').value, nganAm);
  $('#am-nang').textContent = A.ds.length ? `Kho có ${A.ds.length} âm, chiếm ${nangChu(A.byte)} trên máy.${ds.length === A.ds.length ? '' : ` Đang hiện ${ds.length}.`}` : '';
  $('#am-ds').replaceChildren(...(ds.length ? ds.map(dongAm) : [el('li', { class: 'trong' }, A.ds.length ? 'Không có âm nào khớp.' : 'Kho đang trống. Thêm tệp từ máy, hoặc tạo một tiếng rồi lưu vào đây.')]));
  if (giu && !document.contains(hd)) $$('[data-giu]').find((o) => o.dataset.giu === giu)?.focus({ preventScroll: true });
  boPhim?.capNhat(); hoiTenAm();
}
const dongAm = (x) => el('li', { class: `am-dong${AM_MOI.has(x.ma) ? ' moi' : ''}`, 'data-am': x.ma }, nutNghe(amSrc(x), x.ten), el('div', {}, el('b', {}, x.ten), el('small', { class: 'nho' }, `${giayChu(x.dai)}, ${nangChu(x.byte)}`)),
  el('select', { 'aria-label': `Loại của ${x.ten}`, 'data-giu': `loai ${x.ma}`, onchange: async (e) => { try { await goi(`/api/am-thanh/${x.ma}/sua`, { loai: e.target.value }); await taiAm(); bao(`Đã chuyển ${x.ten} sang ${KHO.am.loai[e.target.value]}.`); } catch (l) { bao(l.message); veAm(); } } }, Object.entries(KHO.am.loai).map(([k, t]) => el('option', { value: k, selected: k === x.loai }, t))),
  el('div', { class: 'nut-ds' }, x.cong_thuc && nut('Chỉnh lại', () => TAO_AM.mo(x), 'nhe', { 'aria-label': `Chỉnh lại ${x.ten}` }),
    nut('Đổi tên', () => { const i = el('input', { type: 'text', maxlength: 60, value: x.ten, 'aria-labelledby': 'hop-ten' }); hop('Đổi tên âm', [i, el('p', { class: 'nho' }, 'Viết đúng tên này trong lời kể thì phim dùng âm này.')], 'Lưu tên', async () => { await goi(`/api/am-thanh/${x.ma}/sua`, { ten: i.value }); await taiAm(); }); i.select(); }, 'nhe', { 'aria-label': `Đổi tên ${x.ten}`, 'data-giu': `ten ${x.ma}` }),
    nut('Xóa', () => hop(`Xóa ${x.ten}?`, el('p', {}, 'Phim đã làm với âm này vẫn giữ nguyên.'), 'Xóa', async () => { if (dangNghe === amSrc(x)) tatNghe(); await goi(`/api/am-thanh/${x.ma}/xoa`, {}); TAO_AM.quen(x.ma); await taiAm(); bao(`Đã xóa ${x.ten}.`); return () => $('#t-at-kho').focus(); }, 'do'), 'nhe xoa', { 'aria-label': `Xóa ${x.ten}` })));
$('#am-tim').oninput = () => veAm();

/* Gửi thẳng tệp, lần lượt từng cái; tệp hỏng không làm dừng các tệp sau. */
const guiTep = (tep, loai, tien) => new Promise((ok, hong) => {
  const q = new XMLHttpRequest(); q.open('POST', '/api/am-thanh/nhap'); q.responseType = 'json';
  q.setRequestHeader('content-type', 'application/octet-stream'); q.setRequestHeader('x-ten', encodeURIComponent([...tep.name.normalize('NFC').toWellFormed?.() ?? tep.name].slice(-120).join(''))); if (loai) q.setRequestHeader('x-loai', loai);
  q.upload.onprogress = (e) => e.lengthComputable && tien(e.loaded / e.total);
  q.onload = () => (q.status < 300 ? ok(q.response) : hong(new Error(q.response?.loi || 'Có lỗi, thử lại sau.')));
  q.onerror = () => hong(new Error('Không gửi được tệp này. Tệp có thể đã bị đổi hoặc app đã dừng.')); q.send(tep);
});
let hangNap = Promise.resolve();
function napTep(ds) {
  const loai = nganAm, them = []; $$('#am-nap .hong').forEach((o) => o.remove()); // lỗi của lần trước đã đọc rồi
  for (const tep of ds) {
    const chu = el('span', { class: 'nho' }, 'Đang chờ'), o = el('li', {}, el('span', {}, tep.name), chu); $('#am-nap').append(o);
    const hong = (s) => { chu.remove(); $('.thanh', o)?.remove(); o.classList.add('hong'); o.append(el('button', { type: 'button', class: 'nut tron', 'aria-label': `Ẩn thông báo về ${tep.name}`, onclick: () => o.remove() }, ic('x')), el('p', { class: 'loi' }, s)); };
    hangNap = hangNap.then(async () => {
      if (tep.size > KHO.am.nang_nhat) return hong('Tệp này nặng hơn 100 MB. Cắt ngắn hoặc lưu thành MP3 rồi thêm lại.');
      const t = thanh(0, `Đang thêm ${tep.name}`); o.append(t); chu.textContent = 'Đang thêm';
      try { const x = await guiTep(tep, loai, (p) => { t.firstChild.style.width = `${Math.max(1, p * 100)}%`; t.setAttribute('aria-valuenow', Math.round(p * 100)); if (p === 1) chu.textContent = 'Đang chuyển đổi'; }); o.remove(); them.push(x); $('#am-tim').value = ''; AM_MOI = new Set(them.map((y) => y.ma)); await taiAm(); } catch (e) { hong(e.message); }
    });
  }
  hangNap = hangNap.then(() => {
    if (!them.length) return;
    bao(them.length === 1 ? `Đã thêm ${them[0].ten} vào nhóm ${KHO.am.loai[them[0].loai]}. Chưa đúng thì đổi ngay trên dòng đó.` : `Đã thêm ${them.length} âm vào kho. Nhóm nào chưa đúng thì đổi ngay trên dòng đó.`);
    if (!$('#trang-am-thanh').hidden) $(`[data-am=${them[0].ma}]`)?.scrollIntoView({ block: 'nearest' });
  }).catch((e) => console.error(e));
}
$('#am-tep').onchange = (e) => { const ds = [...e.target.files]; e.target.value = ''; napTep(ds); };
{ // Thả tệp ở bất cứ đâu cũng không làm trình duyệt rời khỏi app; ở trang Âm thanh thì thêm vào kho.
  const coTep = (e) => [...(e.dataTransfer?.types ?? [])].includes('Files'), trang = $('#trang-am-thanh');
  addEventListener('dragover', (e) => { if (!coTep(e)) return; e.preventDefault(); if (!trang.hidden) trang.classList.add('am-keo'); });
  addEventListener('dragleave', (e) => { if (!e.relatedTarget) trang.classList.remove('am-keo'); });
  addEventListener('drop', (e) => { if (!coTep(e)) return; e.preventDefault(); trang.classList.remove('am-keo'); if (!trang.hidden && e.dataTransfer.files.length) napTep([...e.dataTransfer.files]); });
}

/* ── Âm thanh: tạo một tiếng ── */
const TAO_AM = {}, KIEU = { tieng_dong: 'kieu', moi_truong: 'kieu', nhac: 'khong_khi' }; // trường quyết định đây là tiếng gì
function dungTaoAm() {
  const f = $('#am-tao'), B = KHO.am.bang, LOAI = Object.keys(B.loai);
  if (!KHO.am.tao_duoc) { f.replaceChildren(el('p', { class: 'trong' }, 'Bản app này chưa có phần tạo âm thanh. Bạn vẫn thêm được tệp vào kho.')); TAO_AM.mo = TAO_AM.quen = () => {}; return; }
  const md = (k) => ({ ...Object.fromEntries((B.loai[k].truong ?? []).map((t) => [t.ma, t.mac_dinh])), ...(k === 'tu_do' ? B.loai[k].mau_san?.[0]?.gia_tri : {}) }), S = { ma: null, loai: LOAI[0], gia_tri: null, ngan: null }, theo = new Map(); S.gia_tri = md(S.loai); S.mau = null;
  let ban = 0, dung = null, daChon = false, tenTuDong = '';
  const loiTa = el('p', { class: 'loi', role: 'alert', hidden: true }), loi = el('p', { class: 'loi', role: 'alert', hidden: true }), chu = el('p', { class: 'nho', role: 'status' }), nghe = el('span'), dau = el('p', { class: 'nho', hidden: true }), bang = el('div', { class: 'tt-bang' });
  const baoLoi = (e, o) => { o.textContent = e.message; o.hidden = false; };
  const ta = el('textarea', { rows: 3, maxlength: 2000, id: 'am-ta', placeholder: 'Ví dụ: tiếng còi tàu hỏa kéo dài vọng qua thung lũng' }), iTen = el('input', { type: 'text', maxlength: 60, id: 'am-ten' });
  const nhoLoai = () => theo.set(S.loai, { gia_tri: S.gia_tri, mau: S.mau, daChon, ten: iTen.value === tenTuDong ? tenTuDong : '' });
  const datTen = (t) => { if (!iTen.value.trim() || iTen.value === tenTuDong) iTen.value = tenTuDong = t; };
  const gui = () => ({ loai: S.loai, ngan: S.ngan, gia_tri: S.gia_tri, ten: iTen.value });
  const cu = () => { nghe.replaceChildren(); chu.textContent = 'Bấm Nghe thử để nghe.'; };
  const doi = () => { daChon = true; cu(); veNut(); };
  /* Chưa chọn hay tả gì thì chưa có gì để nghe, để lưu. */
  const veNut = () => { for (const b of [nXem, nLuu, nKhac]) b.disabled = !!dung || !daChon; nTa.disabled = !!dung; nKhac.hidden = !S.ma; if (!daChon) chu.textContent = 'Tả bằng lời hoặc chọn một mẫu trước.'; };
  /* Đang chỉnh một âm mà chuyển hẳn sang tiếng khác: làm thành âm mới, âm trong kho giữ nguyên. */
  const tach = () => { if (!S.ma) return; const cuTen = KHO.am.ds.find((x) => x.ma === S.ma)?.ten ?? ''; S.ma = null; if (iTen.value === cuTen) iTen.value = tenTuDong = ''; dau.hidden = false; dau.replaceChildren(`Đang làm âm mới. “${cuTen}” trong kho vẫn giữ nguyên.`); };
  /* Mỗi lúc một việc; việc mới thay việc cũ. */
  const cho = async (n, c, oLoi, viec, khoa) => {
    dung?.abort(); const a = dung = new AbortController(), lan = ++ban, con = () => lan === ban, t0 = Date.now(), tieu = document.activeElement === n; loi.hidden = loiTa.hidden = true;
    for (const [b, t] of nutViec) { b.disabled = true; b.textContent = t; } bang.inert = !!khoa;
    const ve = () => { const s = Math.round((Date.now() - t0) / 1000); n.textContent = s ? `${c} ${s} giây` : c; }; ve(); const dh = setInterval(() => con() && ve(), 1000);
    try { await viec({ con, th: a.signal, doiChu: (x) => { c = x; ve(); } }); } catch (e) { if (con()) baoLoi(e, oLoi); } finally { clearInterval(dh); if (con()) { dung = null; for (const [b, t] of nutViec) b.textContent = t; veNut(); bang.inert = false; if (tieu && document.activeElement === document.body) n.focus({ preventScroll: true }); } }
  };
  const xem = async ({ con, th }) => {
    const g = gui(), d = JSON.stringify([S.loai, S.gia_tri]), r = await goi('/api/am-thanh/xem', g, th); if (!con() || JSON.stringify([S.loai, S.gia_tri]) !== d) return;
    const src = `/am-thu/${r.khoa}.wav`; nghe.replaceChildren(nutNghe(src, 'lại âm vừa tạo')); chu.textContent = `Dài ${giayChu(r.dai)}.`; if (!$('#trang-am-thanh').hidden) phat(src);
  };
  const nTa = nut('Để Claude tạo', () => { if (!ta.value.trim()) { baoLoi(new Error('Hãy tả vài chữ trước.'), loiTa); return ta.focus(); } return cho(nTa, 'Claude đang nghĩ', loiTa, async (v) => {
    const r = await goi('/api/am-thanh/goi-y', { ...gui(), mo_ta: ta.value, sua: daChon, model: $('#model').value }, v.th); if (!v.con()) return;
    nhoLoai(); Object.assign(S, { loai: r.loai, gia_tri: r.gia_tri, ngan: r.ngan, mau: null }); if (r.ten) datTen(r.ten); veBang(); doi(); v.doiChu('Đang tạo âm'); await xem(v); if (v.con() && r.loi_nhan) chu.textContent += ` ${r.loi_nhan}`;
  }, true); }, 'chinh');
  const nXem = nut('Nghe thử', () => cho(nXem, 'Đang tạo âm', loi, xem)), nLuu = el('button', { type: 'submit', class: 'nut chinh' }, 'Lưu vào kho'), nKhac = nut('Lưu thành âm mới', () => luu(nKhac, null), '', { hidden: true }), nutViec = new Map([nTa, nXem, nLuu, nKhac].map((b) => [b, b.textContent]));
  const nutMau = (m) => nut(m.ten, () => { tach(); S.gia_tri = { ...md(S.loai), ...m.gia_tri }; S.ngan = null; S.mau = m.ten; datTen(m.ten); veBang(); doi(); cho(nXem, 'Đang tạo âm', loi, xem); }, 'nhe', { 'data-giu': `mau ${m.ten}`, 'aria-pressed': String(S.mau === m.ten) });
  /** Tiếng động có nhiều mẫu nên chia theo nhóm; loại ít mẫu thì để liền một dãy. */
  function veMau(ds) {
    const n = new Map(); for (const m of ds) (n.get(m.nhom) ?? n.set(m.nhom, []).get(m.nhom)).push(m);
    return el('div', { class: 'am-mau' }, [...n].map(([k, x]) => el('div', {}, n.size > 1 && k && el('h3', {}, k), el('div', { class: 'tt-mau' }, x.map(nutMau)))));
  }
  function veBang() {
    const L = B.loai[S.loai], tuDo = S.loai === 'tu_do', nhom = new Map(); for (const t of L.truong ?? []) (nhom.get(t.nhom) ?? nhom.set(t.nhom, []).get(t.nhom)).push(t);
    const hd = bang.contains(document.activeElement) ? document.activeElement.dataset.giu : null, mo = $('details', bang)?.open, cuon = $('.am-mau', bang)?.scrollTop ?? 0, loaiCu = bang.dataset.loai; bang.dataset.loai = S.loai;
    bang.replaceChildren(...[
      el('fieldset', {}, el('legend', {}, 'Hoặc chọn một mẫu'), el('div', { class: 'doan' }, LOAI.map((k) => el('label', {}, el('input', { type: 'radio', name: 'am-loai', value: k, 'data-giu': `loai ${k}`, checked: k === S.loai, onchange: () => { nhoLoai(); tach(); const t = theo.get(k); if (iTen.value === tenTuDong) iTen.value = tenTuDong = t?.ten ?? ''; Object.assign(S, { loai: k, gia_tri: t?.gia_tri ?? md(k), mau: t?.mau ?? null, ngan: null }); daChon = !!t?.daChon; veBang(); cu(); veNut(); } }), el('span', {}, KHO.am.loai[k] ?? 'Tiếng lạ'))))),
      tuDo && el('p', { class: 'nho' }, 'Tiếng lạ ghép từ nhiều lớp. Muốn đổi thì tả thêm ở ô trên rồi bấm Để Claude tạo.'), veMau(L.mau_san ?? []),
      nhom.size && el('details', { class: 'tt-nhom', open: !!mo }, el('summary', {}, 'Chỉnh chi tiết'), [...nhom].map(([k, ds]) => el('div', {}, nhom.size > 1 && k && el('h3', {}, k), el('div', { class: 'tt-luoi-o' }, ds.map((t) => oTruong(t, S.gia_tri[t.ma], (x) => { if (t.ma === KIEU[S.loai]) { tach(); datTen(t.chon.find((c) => c.ma === x)?.ten ?? ''); } S.gia_tri = { ...S.gia_tri, [t.ma]: x }; if (S.mau) { S.mau = null; for (const b of $$('.am-mau .nut', bang)) b.setAttribute('aria-pressed', 'false'); } doi(); }, 'amt')))))),
    ].filter(Boolean));
    if (loaiCu === S.loai) $('.am-mau', bang).scrollTop = cuon; // vẽ lại sau khi bấm mẫu thì danh sách không nhảy về đầu
    if (hd) $$('[data-giu]', bang).find((o) => o.dataset.giu === hd)?.focus({ preventScroll: true });
  }
  const moi = () => { dung?.abort(); dung = null; ban++; for (const [b, t] of nutViec) b.textContent = t; theo.clear(); bang.inert = false; Object.assign(S, { ma: null, loai: LOAI[0], gia_tri: md(LOAI[0]), ngan: null, mau: null }); daChon = false; ta.value = iTen.value = tenTuDong = ''; dau.hidden = true; loi.hidden = loiTa.hidden = true; veBang(); cu(); veNut(); };
  TAO_AM.quen = (ma) => { if (S.ma === ma) { S.ma = null; dau.hidden = true; veNut(); } };
  TAO_AM.mo = (x) => { moi(); Object.assign(S, { ma: x.ma, loai: x.cong_thuc.loai, gia_tri: { ...x.cong_thuc.gia_tri }, ngan: x.loai }); daChon = true; iTen.value = x.ten; dau.hidden = false; dau.replaceChildren(`Đang chỉnh “${x.ten}”. `, nut('Tạo âm mới', () => { moi(); ta.focus(); }, 'nhe')); veBang(); cu(); veNut(); $('#t-at-tao').scrollIntoView({ block: 'center' }); $('#t-at-tao').focus({ preventScroll: true }); };
  f.onsubmit = (e) => { e.preventDefault(); if (!nLuu.disabled) luu(nLuu, S.ma); };
  const luu = (n, ma) => { if (!iTen.value.trim()) { baoLoi(new Error('Hãy đặt tên trước khi lưu.'), loi); return iTen.focus(); }
    cho(n, 'Đang lưu', loi, async ({ con, th }) => { const r = await goi('/api/am-thanh/luu', { ...gui(), ma: ma ?? undefined }, th); await taiAm(); if (!con()) return; const c = r.ten; moi(); bao(`Đã lưu ${c} vào kho.`); }, true); };
  f.replaceChildren(dau, el('div', { class: 'tt-loi' }, el('label', { for: 'am-ta' }, 'Tả bằng lời'), ta, nTa, loiTa), bang,
    el('div', { class: 'am-kq' }, el('div', { class: 'nut-ds' }, nXem, nghe), chu, el('div', { class: 'tt-o' }, el('label', { for: 'am-ten' }, 'Tên âm'), iTen), loi, el('div', { class: 'nut-ds' }, nLuu, nKhac)));
  veBang(); cu(); veNut();
}

/* ── Âm thanh trong một phim: dùng chung cho Làm phim và Sửa cảnh ── */
const nhoAm = { doc: () => { try { return JSON.parse(localStorage.getItem('ntv-am')) ?? {}; } catch { return {}; } }, ghi: (x) => { try { localStorage.setItem('ntv-am', JSON.stringify(x)); } catch { /* trình duyệt chặn lưu */ } } };
function boAm(dau, khiDoi = () => {}) {
  let chon = [], giong = dau.giong; const nhacG = el('span', { class: 'nho' }), the = el('div', { class: 'am-chon' });
  const iG = el('input', { type: 'checkbox', onchange: () => { giong = iG.checked; khiDoi(doc()); } }), iT = el('input', { type: 'checkbox', checked: dau.tu_dong, onchange: () => khiDoi(doc()) });
  const doc = () => ({ giong: giong && (iG.disabled ? dau.giongCu === true : true), tu_dong: iT.checked, chon });
  const capNhat = () => { const g = TT.giong; iG.disabled = !g?.co; iG.checked = !!g?.co && giong; const c = g ? (g.co ? 'Nhân vật nói thành tiếng Việt, miệng khớp theo.' : g.ly_do) : 'Đang xem máy có giọng đọc không.'; if (nhacG.textContent !== c) nhacG.textContent = c; const n = chon.length; chon = chon.filter((m) => KHO.am.ds.some((x) => x.ma === m)); if (n !== chon.length) ve(); };
  const nChon = nut('Chọn từ kho', () => chonAm(chon, (ds) => { chon = ds; ve(); }), 'nhe');
  const ve = () => { the.replaceChildren(...chon.map((m) => { const x = KHO.am.ds.find((y) => y.ma === m); return el('span', { class: 'am-the' }, x.ten, el('button', { type: 'button', 'aria-label': `Bỏ ${x.ten}`, onclick: () => { chon = chon.filter((y) => y !== m); ve(); nChon.focus(); } }, ic('x'))); }), nChon); };
  capNhat(); ve();
  return { doc, capNhat, boChon: () => { chon = []; ve(); }, o: el('div', { class: 'am-bo' },
    el('label', { class: 'am-bat' }, iG, el('span', {}, el('b', {}, 'Giọng đọc'), nhacG)), el('label', { class: 'am-bat' }, iT, el('span', {}, el('b', {}, 'Tiếng tự động'), el('span', { class: 'nho' }, 'Tự thêm tiếng động cơ, phanh, vút qua và nền hợp cảnh.'))),
    dau.nhac && el('p', { class: 'nho' }, dau.nhac), the) };
}
let boPhim = null, boSua = null;
function chonAm(cu, xong) {
  const h = $('#hop-am'), co = new Set(cu), ds = el('ul', { class: 'am-ds-chon' }), tim = el('input', { type: 'text', placeholder: 'Tìm theo tên', 'aria-label': 'Tìm trong kho', autocomplete: 'off' });
  const ve = () => { const x = timAm(tim.value, ''); ds.replaceChildren(...(x.length ? x.map((a) => el('li', {}, el('label', {}, el('input', { type: 'checkbox', checked: co.has(a.ma), onchange: (e) => { if (!e.target.checked) co.delete(a.ma); else if (co.size >= 12) { e.target.checked = false; bao('Mỗi lần chọn tối đa 12 âm.'); } else co.add(a.ma); } }), el('span', {}, a.ten, el('small', { class: 'nho' }, `${KHO.am.loai[a.loai]}, ${giayChu(a.dai)}`))), nutNghe(amSrc(a), a.ten))) : [el('li', {}, el('span', { class: 'mo' }, 'Không có âm nào khớp.'))])); };
  const dong = el('div', { class: 'cuoi-hop' }, nut('Thôi', () => h.close()), nut('Xong', () => { xong([...co]); h.close(); }, 'chinh'));
  $('#hop-am-than').replaceChildren(el('h2', { id: 'hop-am-ten' }, 'Chọn âm từ kho'), ...(KHO.am.ds.length ? [tim, ds, dong] : [el('p', {}, 'Kho đang trống. Vào mục Âm thanh để thêm tệp của bạn hoặc tạo tiếng mới.'), el('div', { class: 'cuoi-hop' }, nut('Thôi', () => h.close()), nut('Mở mục Âm thanh', () => { for (const d of $$('dialog[open]')) d.close(); location.hash = 'am-thanh'; }, 'chinh'))]));
  tim.oninput = ve; if (KHO.am.ds.length) ve(); h.showModal();
}
$('#hop-am').addEventListener('close', () => tatNghe());
function dungBoPhim() {
  const n = nhoAm.doc();
  boPhim = boAm({ giong: n.giong !== false, tu_dong: n.tu_dong !== false, nhac: 'Muốn tiếng gì thì viết luôn vào lời kể, ví dụ “kèm tiếng bíp còi, tiếng nổ”: Claude tự tạo và đặt đúng lúc. Viết đúng tên một âm trong kho thì phim dùng âm đó.' }, (d) => { if (TT.giong?.co) nhoAm.ghi({ giong: d.giong, tu_dong: d.tu_dong }); else nhoAm.ghi({ ...nhoAm.doc(), tu_dong: d.tu_dong }); nhacTieng(); });
  $('#am-tao-phim').replaceChildren(boPhim.o);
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
  const noi = el('p', { class: 'nho am-goi', role: 'status', hidden: true }); theoTenAm(t, noi);
  const m = el('select', { 'aria-label': 'Model viết cảnh' }); dsModel(m, v.model);
  const a = v.am_thanh ?? {}; boSua = boAm({ giong: a.giong === true, giongCu: a.giong === true, tu_dong: a.tu_dong === true });
  hop('Muốn sửa điều gì?', [t, noi, el('fieldset', {}, el('legend', {}, 'Âm thanh'), boSua.o), el('label', {}, 'Model viết cảnh ', m), el('p', { class: 'nho' }, 'Claude sửa tiếp từ cảnh này. Phim cũ vẫn được giữ. Muốn thêm món tự tạo hay âm trong kho thì viết đúng tên của nó. Chỉ đổi phần âm thanh thì để trống ô trên.')], 'Sửa cảnh', async () => { await goi(`/api/viec/${v.id}/sua`, { yeu_cau: t.value, model: m.value, am_thanh: boSua.doc() }); $('#hop-xem').close(); location.hash = 'tao'; });
};
const banDep = (v, cl) => lam(async () => { await goi(`/api/viec/${v.id}/ban-dep`, { chat_luong: cl }); $('#hop-xem').close(); location.hash = 'tao'; bao(`Đang xuất bản ${KHO.chat_luong[cl].ten}, bản cũ vẫn được giữ.`); });

/* ── Xem phim, xem kịch bản ── */
$('#hop-xem').addEventListener('close', () => $('#xem').replaceChildren());
for (const h of $$('dialog')) h.addEventListener('click', (e) => { if (e.target === h) h.close(); });
async function xemKichBan(v) {
  let k; try { k = await goi(`/api/viec/${v.id}/kich-ban`); } catch (e) { return bao(e.message); }
  $('#xem').replaceChildren(dauHop('Kịch bản cảnh'), k.ghi_chu && el('p', { class: 'doan-chu' }, k.ghi_chu), el('div', {}, el('h3', {}, 'Bạn đã viết'), el('p', { class: 'doan-chu' }, k.prompt), k.yeu_cau && el('p', { class: 'doan-chu' }, `Lần sửa: ${k.yeu_cau}`), amPhim(v).length > 0 && el('p', {}, `Âm lấy từ kho: ${amPhim(v).join(', ')}`)), el('details', { open: !k.ghi_chu }, el('summary', {}, 'Tệp cảnh Claude viết'), el('pre', { tabindex: 0 }, k.ma)));
  if (!$('#hop-xem').open) $('#hop-xem').showModal();
}
const dauHop = (t) => el('div', { class: 'dau-hop' }, el('h2', { id: 'xem-ten' }, t), el('button', { type: 'button', class: 'nut tron', 'aria-label': 'Đóng', onclick: () => $('#hop-xem').close() }, ic('x')));
const nutPhim = (v) => [el('a', { class: 'nut', href: `/api/viec/${v.id}/tai`, download: '' }, ic('luu'), 'Tải về'), nut('Sửa cảnh này', () => sua(v)), ...Object.entries(KHO.chat_luong).filter(([, c]) => c.cao >= 1080 && c.cao > (KHO.chat_luong[v.chat_luong]?.cao ?? 0)).map(([m, c]) => nut(`Xuất ${c.ten}`, () => banDep(v, m))), nut('Kịch bản', () => xemKichBan(v)), nut('Đổi tên', () => doiTen(v)), nut('Xóa', () => xoa(v), 'xoa')];
function xemPhim(v) {
  $('#xem').replaceChildren(dauHop(v.tieu_de), el('video', { src: `/api/viec/${v.id}/phim`, controls: true, autoplay: true, playsinline: true, poster: `/api/viec/${v.id}/bia` }), v.ghi_chu ? el('p', { class: 'doan-chu' }, v.ghi_chu) : '', v.nhac_am ? el('p', { class: 'nho' }, v.nhac_am) : '', v.nhac_ve || v.giay_lam ? el('p', { class: 'nho' }, v.nhac_ve ?? `Dựng và vẽ trong ${thoiGian(v.giay_lam)} bằng ${v.card ?? 'máy vẽ nhanh'}.`) : '', el('div', { class: 'nut-ds' }, nutPhim(v)));
  $('#hop-xem').showModal();
}

/* ── Vẽ trạng thái ── */
const thanh = (p, nhan) => { const i = el('i'); if (p !== null) i.style.width = `${Math.max(1, p * 100)}%`; return el('div', { class: `thanh${p === null ? ' khong' : ''}`, role: 'progressbar', 'aria-label': nhan, 'aria-valuemin': 0, 'aria-valuemax': 100, 'aria-valuenow': p === null ? null : Math.round(p * 100) }, i); };
/* Khi phim đã dựng thì chỉ kể âm thật sự có trong phim; trước đó là các âm được chọn hoặc gọi đúng tên. */
const amPhim = (v) => Object.entries(v.am_thanh?.mon ?? {}).filter(([m, x]) => (v.am_dung ? v.am_dung.includes(m) : !x.gan)).map(([, x]) => x.ten);
const viecMoi = (v) => {
  const api = (l) => lam(() => goi(`/api/viec/${v.id}/${l}`, {})), dang = v.trang_thai === 'claude' || v.trang_thai === 'render';
  const o = el('article', { class: `viec${dang ? ' chay' : ''}`, 'data-id': v.id });
  if (v.co_bia && dang) o.append(el('img', { src: `/api/viec/${v.id}/bia?${v.buoc.length}`, alt: 'Ảnh xem thử của cảnh' }));
  o.append(el('p', { class: 'ten' }, v.tieu_de));
  if (dang) {
    const n = v.trang_thai === 'claude' ? 0 : v.khung >= v.tong ? 2 : 1;
    o.append(el('ol', { class: 'chang', style: 'list-style:none;margin:0;padding:0' }, ['Viết cảnh', 'Dựng hình', 'Ghép video'].map((t, i) => el('li', { class: i < n ? 'qua' : i === n ? 'nay' : '', 'aria-current': i === n ? 'step' : null }, t))));
    if (tenModel(v)) o.append(el('p', { class: 'nho' }, `Cảnh viết bằng ${tenModel(v)}${v.model_vi ? ` (${v.model_vi})` : ''}`));
    if (amPhim(v).length) o.append(el('p', { class: 'nho' }, `${v.am_dung ? 'Âm lấy từ kho' : 'Âm sẽ lấy từ kho'}: ${amPhim(v).join(', ')}`));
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
  veCai(); veDai(); veModel(); boPhim.capNhat(); boSua?.capNhat(); nhacTieng();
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
(async () => { try { KHO = await goi('/api/kho'); } catch (e) { $('#mat-ket-noi').hidden = false; return; } $('#dai').min = KHO.dai.min; $('#dai').max = KHO.dai.max; dungBoPhim(); dungTaoAm(); veKho(); veChon(); veTuTao(); veAm(); await capNhat(); setInterval(capNhat, 1000); })();
