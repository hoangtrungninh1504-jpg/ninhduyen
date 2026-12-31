/* Thư viện và hộp xem phim. Nạp trước app.js, chỉ dùng $, el, goi, TT, KHO... của app.js lúc chạy. */
const ThuVien = (() => {
  const FPS = 24, MOI_LAN = 24;
  const HINH = { sao: 'm12 3 2.700 5.600 6.100.900-4.400 4.300 1 6.100L12 17l-5.400 2.900 1-6.100-4.400-4.300 6.100-.900z', lui: 'M15 5l-7 7 7 7M5 5v14', toi: 'm9 5 7 7-7 7M19 5v14', len: 'M12 19V5m-6 6 6-6 6 6', xuong: 'M12 5v14m-6-6 6 6 6-6' };
  const hinh = (t) => { const s = ic('x'); s.firstChild.setAttribute('d', HINH[t]); return s; };
  const nutHinh = (t, nhan, onclick, tt = {}) => el('button', { type: 'button', class: 'nut tron', 'aria-label': nhan, title: nhan, onclick, ...tt }, hinh(t));
  const so = (n, le = 0) => n.toLocaleString('vi-VN', { maximumFractionDigits: le });
  const nang = (b) => (b >= 1e9 ? `${so(b / 1e9, 1)} GB` : b >= 1e6 ? `${so(b / 1e6, b < 1e7 ? 1 : 0)} MB` : `${so(Math.max(1, b / 1e3))} KB`);
  const boDau = (s) => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[đĐ]/g, 'd').toLowerCase();
  const gui = (url, than = {}) => goi(`/api/${url}`, than);

  /* ── Gom bản ── */
  const nhomCua = (v) => v.nhom ?? v.id, doNet = (v) => KHO.chat_luong[v.chat_luong] ?? { ten: '', cao: 0 };
  const cung = (n) => TT.viec.filter((v) => nhomCua(v) === n);
  const xepBan = (ds) => [...ds].sort((a, b) => (a.ban ?? 1) - (b.ban ?? 1) || !!a.xuat - !!b.xuat || doNet(a).cao - doNet(b).cao || a.tao_luc - b.tao_luc);
  /** "Bản 2", hoặc "1080p" cho bản xuất; thêm số bản khi nó không thuộc bản sửa mới nhất. */
  function nhanBan(v, ds = cung(nhomCua(v))) {
    if (!v.xuat) return `Bản ${v.ban ?? 1}`;
    const cuoi = Math.max(...ds.map((x) => x.ban ?? 1)), trung = ds.filter((x) => x.xuat && x.chat_luong === v.chat_luong).length > 1;
    return (v.ban ?? 1) !== cuoi || trung ? `${doNet(v).ten} của Bản ${v.ban ?? 1}` : doNet(v).ten;
  }
  const tenBan = (v) => { const ds = cung(nhomCua(v)); return ds.length > 1 ? `${v.tieu_de} · ${nhanBan(v, ds)}` : v.tieu_de; };
  function gomPhim() {
    const m = new Map(); for (const v of TT.viec) { const n = nhomCua(v); if (!m.has(n)) m.set(n, []); m.get(n).push(v); }
    return [...m].map(([id, ds]) => {
      const xong = ds.filter((v) => v.trang_thai === 'xong').sort((a, b) => b.tao_luc - a.tao_luc); if (!xong.length) return null;
      const co = xong.filter((v) => v.co_bia), bia = co.filter((v) => v.bia_luc).sort((a, b) => b.bia_luc - a.bia_luc)[0] ?? co[0], dang = ds.find((v) => ['cho', 'claude', 'render'].includes(v.trang_thai));
      return { id, moi: xong[0], xong, ds, bia, dang };
    }).filter(Boolean);
  }

  /* ── Thông báo có Hoàn tác, luôn nằm trên hộp đang mở ── */
  const gon = (t) => ([...t].length > 42 ? `${[...t].slice(0, 40).join('').trimEnd()}…` : t);
  let oBao, henTat;
  /** Tiêu điểm vừa mất theo nút đã biến thì đặt về chỗ hợp lý, để người dùng bàn phím không bị đẩy lên đầu trang. */
  const veCho = (...ds) => { if (document.activeElement !== document.body) return; for (const o of [...ds, $('dialog[open] [aria-pressed=true]'), $('dialog[open] button'), $('#t-tv')]) { if (o?.isConnected && !o.disabled) o.focus(); if (document.activeElement !== document.body) return; } };
  const tatBao = () => { if (!oBao) return; clearTimeout(henTat); oBao.remove(); oBao = null; veCho(); };
  function thongBao(chu, hoanTac) {
    clearTimeout(henTat); oBao?.remove(); $('#bao').textContent = '';
    let dang = false; const s = el('span'), n = hoanTac && nut('Hoàn tác', async () => { if (dang) return; dang = true; try { await hoanTac(); tatBao(); } catch (e) { thongBao(e.message); veCho(); } }, 'nhe');
    oBao = el('div', { class: 'tv-bao', role: 'status' }, s, n); ($$('dialog[open]').at(-1) ?? document.body).append(oBao); s.textContent = chu;
    henTat = setTimeout(tatBao, hoanTac ? 8000 : 5000); return n;
  }
  /** Bấm đúp: lưới dồn lên hoặc hàng nút đổi chỗ, cú bấm thứ hai rơi trúng nút khác. Bỏ qua cú bấm sát ngay sau. */
  let vuaBam = 0; const motLan = (f) => () => { if (Date.now() - vuaBam < 800) return; vuaBam = Date.now(); return thu(f).finally(() => { vuaBam = Date.now(); }); };
  /** Đang có lượt hỏi dở thì capNhat() bỏ qua, nên chờ nó xong để chắc chắn thấy dữ liệu sau khi đổi. */
  const hoiLai = async () => { while (dangHoi) await new Promise((r) => setTimeout(r, 20)); await capNhat(); };
  const thu = async (f) => { try { await f(); } catch (e) { thongBao(e.message); } finally { await hoiLai(); veCho(); } };

  /* ── Xóa, đổi tên, đánh dấu sao, vẽ lại ── */
  const lamMoi = async () => { await hoiLai(); await taiTong(); };
  let vuaXoa = null;               // những lần xóa liền nhau dùng chung một Hoàn tác
  async function xoa(ids, chu, caNhom = false) {
    const r = await gui('thu-vien/bo', { ids, ca_nhom: caNhom }), gop = vuaXoa && vuaXoa.o === oBao ? vuaXoa : null, lan = (gop?.lan ?? 0) + 1, tat = [...(gop?.ids ?? []), ...r.ids]; await lamMoi();
    if (VIEW && !cung(VIEW.nhom).some((v) => v.trang_thai === 'xong')) $('#hop-xem').close(); else if (VIEW && r.ids.includes(VIEW.id)) xem(VIEW.nhom);
    const n = thongBao(lan > 1 ? `Đã bỏ vào Thùng rác ${lan} lần liền.` : chu, async () => { await gui('thu-vien/khoi-phuc', { ids: tat, hoan_tac: true }); vuaXoa = null; await lamMoi(); if (!$('dialog[open]')) $(`#ds-phim [data-id="${nhomCua(TT.viec.find((v) => v.id === tat[0]) ?? {})}"] button`)?.focus(); });
    vuaXoa = { o: oBao, ids: tat, lan }; n.focus();
  }
  const xoaViec = (v) => motLan(() => xoa([v.id], `Đã bỏ “${gon(v.tieu_de)}” vào Thùng rác.`))();
  const doiTen = (v) => { const i = el('input', { type: 'text', maxlength: 120, value: v.tieu_de, 'data-goc': v.tieu_de, 'aria-labelledby': 'hop-ten' }); hop('Đổi tên phim', i, 'Lưu tên', () => gui(`viec/${v.id}/doi-ten`, { ten: i.value })); i.select(); };
  const datSao = (ids, sao) => thu(() => gui('thu-vien/sao', { ids, sao }));
  const veLai = (v) => thu(async () => { await gui(`viec/${v.id}/ve-lai`); $('#hop-xem').close(); thongBao('Đang vẽ lại từ cảnh đã có, không tốn hạn mức Claude. Xong thì phim hiện lại trong Thư viện.'); });

  /* ── Màn hình Thư viện ── */
  const LOC = { '': 'Tất cả phim', sao: 'Có dấu sao', nhap: 'Mới có bản nháp', net: 'Có bản 1080p trở lên', ghep: 'Tập phim ghép', mat: 'Mất tệp video' };
  const XEP = { moi: 'Mới nhất', cu: 'Cũ nhất', ten: 'Tên A đến Z', dai: 'Dài nhất', nang: 'Nặng nhất' };
  let O = null, TONG = { dung_luong: {}, mat_tep: [], thung_rac: [], giu_ngay: 30 }, khoaTong = '', lucTong = 0, hien = MOI_LAN, CHON = null;
  const mat = (v) => TONG.mat_tep.includes(v.id), nangNhom = (g) => g.ds.reduce((n, v) => n + (TONG.dung_luong[v.id] ?? 0), 0);
  const chuTim = (g) => boDau(g.ds.map((v) => [v.tieu_de, v.prompt, v.yeu_cau, ...(v.nhan_vat ?? []).flatMap((n) => [n.ten, n.cuoi]).map((m) => [...KHO.thu, ...KHO.xe, ...KHO.rieng].find((x) => x.ma === m)?.ten)].filter(Boolean).join(' ')).join(' '));
  const HOP = {
    '': () => true, sao: (g) => g.ds.some((v) => v.sao), nhap: (g) => g.xong.every((v) => v.chat_luong === 'nhap'), net: (g) => g.xong.some((v) => doNet(v).cao >= 1080), ghep: (g) => !!g.moi.ghep, mat: (g) => g.xong.some(mat),
  };
  const SO = { moi: (a, b) => b.moi.tao_luc - a.moi.tao_luc, cu: (a, b) => a.moi.tao_luc - b.moi.tao_luc, ten: (a, b) => a.moi.tieu_de.localeCompare(b.moi.tieu_de, 'vi', { numeric: true }), dai: (a, b) => b.moi.dai - a.moi.dai, nang: (a, b) => nangNhom(b) - nangNhom(a) };
  function locPhim(tat) {
    const tu = boDau(O.tim.value).split(/\s+/).filter(Boolean);
    return tat.filter((g) => HOP[O.loc.value](g) && (!tu.length || ((c) => tu.every((t) => c.includes(t)))(chuTim(g)))).sort((a, b) => SO[O.xep.value](a, b) || SO.moi(a, b));
  }
  const chonO = (nhan, o) => el('select', { 'aria-label': nhan, onchange: () => { hien = MOI_LAN; ve(); } }, Object.entries(o).map(([k, t]) => el('option', { value: k }, t)));
  function dung() {
    O = { tim: el('input', { type: 'search', 'aria-label': 'Tìm phim', placeholder: 'Tìm phim, gõ không dấu cũng được', oninput: () => { hien = MOI_LAN; ve(); } }), daChon: el('b', { role: 'status' }), loc: chonO('Lọc phim', LOC), xep: chonO('Sắp xếp', XEP) };
    O.nhieu = nut('Chọn nhiều', () => { CHON = CHON ? null : new Set(); ve(); });
    O.cong = el('div', { class: 'tv-cong' }, O.tim, O.loc, O.xep, O.nhieu); O.dem = el('p', { class: 'nho tv-dem', role: 'status' }); O.ds = el('div', { id: 'ds-phim' });
    O.them = nut('Xem thêm', () => { const cu = hien; hien += MOI_LAN; ve(); O.ds.children[cu]?.querySelector('button')?.focus(); }, 'tv-them');
    O.thanh = el('div', { class: 'tv-thanh', role: 'group', 'aria-label': 'Việc với các phim đã chọn', hidden: true });
    const gap = () => { const s = el('summary'), than = el('div'), d = el('details', { class: 'tv-gap', hidden: true }, s, than); return { d, s, than }; };
    O.chua = gap(); O.rac = gap(); O.chua.than.className = 'tv-chua'; O.chua.d.addEventListener('toggle', () => { if (O.chua.d.open) ve(); });
    $('#t-tv').tabIndex = -1; $('#tv').replaceChildren(O.cong, O.dem, O.ds, O.them, O.chua.d, O.rac.d, O.thanh);
  }
  async function taiTong() {
    lucTong = Date.now();
    try { TONG = await goi('/api/thu-vien'); } catch { return; }
    ve(); if (VIEW?.o.isConnected) VIEW.lamMoi();
  }
  addEventListener('hashchange', () => { if (location.hash === '#thu-vien') { lucTong = 0; setTimeout(ve); } else if (CHON) { CHON = null; veThanh([], []); } });

  function the(x) {
    const { g, chon } = x, v = g.moi, hong = mat(v), sao = g.ds.some((y) => y.sao), nho = [g.xong.length > 1 && `${g.xong.length} bản`, doNet(v).ten, new Date(v.xong_luc ?? v.tao_luc).toLocaleString('vi-VN', { dateStyle: 'short', timeStyle: 'short' }), x.nang && nang(x.nang)].filter(Boolean).join(' · ');
    return el('article', { class: `phim${chon ? ' tv-chon' : ''}`, 'data-id': g.id },
      el('div', { class: 'tv-bia' },
        el('button', { type: 'button', class: 'mo-xem', 'aria-label': `${chon === undefined ? 'Xem' : 'Chọn'} phim ${v.tieu_de}`, 'aria-pressed': chon === undefined ? null : String(chon), onclick: () => { if (!CHON) return xem(g.id); if (!CHON.delete(g.id)) CHON.add(g.id); ve(); } },
          g.bia && el('img', { src: `/api/viec/${g.bia.id}/bia?l=${g.bia.bia_luc ?? g.bia.xong_luc ?? 0}`, alt: '', loading: 'lazy' }), chon === undefined ? el('span', { class: 'play' }, ic('play')) : el('span', { class: 'tv-o' }, chon && ic('dung')), el('span', { class: 'giay' }, chuGiay(v.dai))),
        chon === undefined && nutHinh('sao', sao ? `Bỏ dấu sao phim ${v.tieu_de}` : `Đánh dấu sao phim ${v.tieu_de}`, () => datSao([v.id], !sao), { class: `nut tron tv-sao${sao ? ' co' : ''}` })),
      el('h2', {}, v.tieu_de), el('p', { class: 'nho' }, nho),
      hong && el('p', { class: 'loi' }, 'Tệp video không còn trên máy.'), g.dang && el('p', { class: 'nho tv-dang' }, `${nhanBan(g.dang, g.ds)} ${g.dang.trang_thai === 'cho' ? 'đang chờ' : 'đang làm'}`),
      chon === undefined && el('div', { class: 'nut-ds' }, hong ? nut('Vẽ lại', () => veLai(v), 'nhe chinh') : el('a', { class: 'nut nhe', href: `/api/viec/${v.id}/tai`, download: '', 'aria-label': `Tải về ${v.tieu_de}` }, 'Tải về'), !v.ghep && nut('Sửa phim', () => xem(g.id, { sua: true }), 'nhe', { 'aria-label': `Sửa phim ${v.tieu_de}` }), nut('Đổi tên', () => doiTen(v), 'nhe', { 'aria-label': `Đổi tên ${v.tieu_de}` }),
        nut('Xóa', motLan(() => xoa([v.id], `Đã bỏ “${gon(v.tieu_de)}”${g.ds.length > 1 ? ` (${g.ds.length} bản)` : ''} vào Thùng rác.`, true)), 'nhe xoa', { 'aria-label': `Xóa ${v.tieu_de}` })));
  }
  const chuGiay = (s) => (s < 60 ? `${so(s, 1)} giây` : `${Math.floor(s / 60)} phút${Math.round(s % 60) ? ` ${Math.round(s % 60)} giây` : ''}`);

  function dongRac(x) {
    const ids = x.ds.map((v) => v.id), v = x.ds[0], con = Math.max(0, Math.ceil(TONG.giu_ngay - (Date.now() - v.xoa_luc) / 86400e3)), co = x.ds.find((y) => y.co_bia), nhan = xepBan(x.ds).map((y) => nhanBan(y, x.ds)).join(', ');
    return el('div', { class: 'tv-dong', 'data-id': x.id }, el('div', { class: 'tv-nho' }, co && el('img', { src: `/api/viec/${co.id}/bia?l=${co.bia_luc ?? 0}`, alt: '', loading: 'lazy' })), el('div', { class: 'tv-chu' }, el('b', {}, v.tieu_de), el('p', { class: 'nho' }, `${nhan} · ${con ? `còn ${con} ngày` : 'sắp dọn'} · ${nang(x.nang)}`)),
      el('div', { class: 'nut-ds' }, nut('Khôi phục', () => thu(async () => { await gui('thu-vien/khoi-phuc', { ids }); await lamMoi(); thongBao(`Đã khôi phục “${v.tieu_de}”.`); }), 'nhe', { 'aria-label': `Khôi phục ${v.tieu_de}` }), nut('Xóa hẳn', () => xoaHan(ids, `“${v.tieu_de}”`), 'nhe xoa', { 'aria-label': `Xóa hẳn ${v.tieu_de}` })));
  }
  const xoaHan = (ids, ten) => hop('Xóa hẳn khỏi máy?', el('p', {}, `${ten} sẽ mất luôn, không lấy lại được.`), 'Xóa hẳn', async () => { try { await gui('thu-vien/xoa-han', { ids }); } finally { await taiTong(); } return () => { (O.rac.d.hidden ? $('#t-tv') : O.rac.s).focus(); thongBao('Đã xóa hẳn.'); }; }, 'do');
  const datChu = (o, s) => { if (o.textContent !== s) o.textContent = s; };

  /** Mục đang đứng biến mất khỏi danh sách thì sang mục kế, hết mục thì về đầu nhóm. */
  function ve() {
    const hd = document.activeElement, muc = hd?.closest?.('#tv [data-id]'), ds = muc?.parentElement, i = ds ? [...ds.children].indexOf(muc) : -1;
    veLuoi(); if (!ds || document.activeElement !== document.body || $('dialog[open]')) return;
    const ke = [...ds.children].filter((x) => x.dataset.id), s = ds.closest('details')?.querySelector('summary'); veCho(ke[Math.min(i, ke.length - 1)]?.querySelector('button'), s && !s.parentElement.hidden ? s : null);
  }
  function veLuoi() {
    if (!KHO) return;
    const tat = gomPhim(); $('#so-phim').hidden = !tat.length; $('#so-phim').textContent = tat.length;
    if (VIEW?.o.isConnected) VIEW.lamMoi();
    if ($('#trang-thu-vien').hidden) return;
    if (!O) dung();
    const k = TT.viec.map((v) => `${v.id}${v.trang_thai}${v.xong_luc ?? ''}${v.bia_luc ?? ''}`).join(); if (k !== khoaTong || Date.now() - lucTong > 20000) { khoaTong = k; taiTong(); }
    if (CHON) for (const id of CHON) if (!tat.some((g) => g.id === id)) CHON.delete(id);
    const ds = locPhim(tat), loc = !!O.tim.value.trim() || !!O.loc.value, tong = Object.values(TONG.dung_luong).reduce((a, b) => a + b, 0);
    O.cong.hidden = !tat.length;
    datChu(O.dem, !tat.length ? '' : `${loc ? `${ds.length} trong ${tat.length} phim` : `${tat.length} phim`}${tong ? ` · ${nang(tong)} trên máy` : ''}`);
    // Khóa của thẻ chỉ gồm thứ hiện trên thẻ, để tiến độ mỗi giây không vẽ lại cả lưới.
    const muc = (g) => ({ id: g.id, g, chon: CHON ? CHON.has(g.id) : undefined, nang: nangNhom(g), toJSON() { return [g.xong.map((v) => [v.id, v.xong_luc, v.sao, v.tieu_de]), g.ds.length, g.dang && [g.dang.id, g.dang.trang_thai === 'cho'], g.bia?.id, g.bia?.bia_luc, mat(g.moi), this.chon, nang(this.nang)]; } });
    veDs(O.ds, ds.slice(0, hien).map(muc), the,
      () => el('p', { class: 'trong' }, tat.length ? 'Không có phim nào khớp. ' : 'Phim làm xong sẽ nằm ở đây. ', tat.length ? nut('Bỏ tìm và lọc', () => { O.tim.value = O.loc.value = ''; ve(); O.tim.focus(); }, 'nhe') : el('a', { href: '#tao' }, 'Làm phim đầu tiên')));
    O.ds.className = ds.length ? 'luoi' : 'tv-rong';
    O.them.hidden = ds.length <= hien; datChu(O.them, `Xem thêm ${Math.min(MOI_LAN, ds.length - hien)} phim`);
    datChu(O.nhieu, CHON ? 'Thôi chọn' : 'Chọn nhiều'); veThanh(ds, tat);
    const chua = TT.viec.filter((v) => ['loi', 'huy', 'gian_doan'].includes(v.trang_thai)).sort((a, b) => b.tao_luc - a.tao_luc);
    O.chua.d.hidden = !chua.length; datChu(O.chua.s, `Chưa xong (${chua.length})`); if (O.chua.d.open) veDs(O.chua.than, chua, viecMoi, () => el('p'));
    veRac();
  }
  function veRac() {
    const m = new Map(); for (const v of TONG.thung_rac) { const n = `${nhomCua(v)}|${v.xoa_luc}`; if (!m.has(n)) m.set(n, []); m.get(n).push(v); }
    const ds = [...m].map(([id, x]) => ({ id, ds: x, nang: x.reduce((n, v) => n + (TONG.dung_luong[v.id] ?? 0), 0) })), { d, s, than } = O.rac;
    d.hidden = !ds.length; datChu(s, `Thùng rác (${ds.length}) · ${nang(ds.reduce((n, x) => n + x.nang, 0))}`); if (!ds.length) return void than.replaceChildren();
    if (!than.childElementCount) than.append(el('div', { class: 'tv-rac-dau' }, el('p', { class: 'nho' }, `Phim nằm đây ${TONG.giu_ngay} ngày rồi app tự dọn.`), nut('Xóa hẳn tất cả', () => xoaHan(TONG.thung_rac.map((v) => v.id), 'Mọi phim trong Thùng rác'), 'nhe xoa')), el('div'));
    veDs(than.lastElementChild, ds, dongRac, () => el('p'));
  }

  /* ── Chọn nhiều phim ── */
  let khoaThanh = '';
  function veThanh(ds, tat) {
    O.thanh.hidden = !CHON; document.body.classList.toggle('tv-dang-chon', !!CHON); if (!CHON) { khoaThanh = ''; return; }
    const g = tat.filter((x) => CHON.has(x.id)), n = g.length, sao = n > 0 && g.every((x) => x.ds.some((v) => v.sao)), hetRoi = ds.length > 0 && ds.every((x) => CHON.has(x.id)), an = g.filter((x) => !ds.includes(x)).length, k = JSON.stringify([[...CHON], sao, hetRoi, ds.length, an]);
    if (k === khoaThanh) return; khoaThanh = k;
    const ids = g.map((x) => x.moi.id), cu = O.thanh.contains(document.activeElement) ? $$('button', O.thanh).indexOf(document.activeElement) : -1;
    datChu(O.daChon, `Đã chọn ${n}${an ? `, ${an} phim không hiện do đang tìm hoặc lọc` : ''}`); if (!O.thanh.contains(O.daChon)) O.thanh.append(O.daChon); const xoaHet = motLan(async () => { await xoa(ids, `Đã bỏ ${n} phim vào Thùng rác.`, true); CHON = null; ve(); });
    for (const x of [...O.thanh.children]) if (x !== O.daChon) x.remove();
    O.thanh.append(nut('Ghép thành tập', () => hopGhep([...CHON].map((id) => tat.find((x) => x.id === id))), 'chinh', { disabled: n < 2 }), nut(sao ? 'Bỏ dấu sao' : 'Đánh dấu sao', () => datSao(ids, !sao), '', { disabled: !n }),
      nut('Xóa', () => (an ? hop(`Xóa cả ${n} phim đã chọn?`, el('p', {}, `Trong đó ${an} phim không hiện trên màn hình vì bạn đang tìm hoặc lọc. Phim nằm trong Thùng rác, lấy lại được.`), `Xóa ${n} phim`, () => xoaHet, 'do') : xoaHet()), 'xoa', { disabled: !n }), nut(hetRoi ? 'Bỏ chọn hết' : `Chọn hết ${ds.length} phim`, () => { CHON = new Set(hetRoi ? [] : ds.map((x) => x.id)); ve(); }, '', { disabled: !ds.length }));
    if (cu >= 0) ($$('button', O.thanh)[cu].disabled ? O.nhieu : $$('button', O.thanh)[cu]).focus();
  }
  function hopGhep(chon) {
    const muc = chon.map((g) => ({ g, v: g.xong.find((v) => !mat(v)) ?? g.moi })), ds = el('ol', { class: 'tv-ghep' }), tong = el('p', { class: 'nho', role: 'status' }), ten = el('input', { type: 'text', maxlength: 120, id: 'tv-ten-tap', value: `Tập phim: ${chon[0].moi.tieu_de}`.slice(0, 120) });
    ten.dataset.goc = ten.value;
    const doi = (i, j) => { ds.dataset.doi = '1'; [muc[i], muc[j]] = [muc[j], muc[i]]; veMuc(); const b = $$(`li:nth-child(${j + 1}) button`, ds); (j < i ? b[0] : b[1]).disabled ? b[j < i ? 1 : 0].focus() : b[j < i ? 0 : 1].focus(); };
    const veMuc = () => {
      ds.replaceChildren(...muc.map((m, i) => el('li', {}, el('div', { class: 'tv-chu' }, el('b', {}, m.v.tieu_de), m.g.xong.length > 1 ? el('select', { 'aria-label': `Bản dùng của ${m.v.tieu_de}`, onchange: (e) => { m.v = m.g.xong.find((v) => v.id === e.target.value); veMuc(); $('select', ds.children[i])?.focus(); } }, xepBan(m.g.xong).map((v) => el('option', { value: v.id, selected: v === m.v }, [nhanBan(v, m.g.ds), !v.xuat && doNet(v).ten, chuGiay(v.dai)].filter(Boolean).join(' · ')))) : el('p', { class: 'nho' }, `${doNet(m.v).ten} · ${chuGiay(m.v.dai)}`)),
        nutHinh('len', `Đưa ${m.v.tieu_de} lên trước`, () => doi(i, i - 1), { disabled: i === 0 }), nutHinh('xuong', `Đưa ${m.v.tieu_de} xuống sau`, () => doi(i, i + 1), { disabled: i === muc.length - 1 }))));
      const net = [...muc].sort((a, b) => doNet(b.v).cao - doNet(a.v).cao)[0].v; tong.textContent = `Tập dài đúng ${chuGiay(muc.reduce((n, m) => n + m.v.dai, 0))}, hình ${doNet(net).cao}p. Không gọi Claude, phim gốc giữ nguyên.`;
    };
    veMuc();
    const kieu = el('fieldset', {}, el('legend', {}, 'Chuyển giữa hai phim'), el('div', { class: 'doan' }, [['thang', 'Cắt thẳng'], ['mo', 'Mờ dần']].map(([k, t], i) => el('label', {}, el('input', { type: 'radio', name: 'tv-chuyen', value: k, checked: i === 0 }), el('span', {}, t)))));
    hop('Ghép thành một tập', [el('div', { class: 'tt-o' }, el('label', { for: 'tv-ten-tap' }, 'Tên tập'), ten), el('div', {}, el('h3', {}, `Thứ tự chiếu (${muc.length} phim)`), ds), kieu, tong], 'Ghép phim', async () => { await gui('thu-vien/ghep', { ids: muc.map((m) => m.v.id), chuyen: $('[name=tv-chuyen]:checked').value, ten: ten.value }); CHON = null; return () => { location.hash = 'tao'; thongBao('Đang ghép phim. Xong thì tập phim nằm trong Thư viện.'); }; });
  }

  /* ── Hộp xem phim ── */
  let VIEW = null;
  /* Chữ đang gõ dở của từng phim: đóng hộp hay tải lại trang vẫn còn. */
  const NHAP = new Map((() => { try { return JSON.parse(sessionStorage.ntvSua ?? '[]'); } catch { return []; } })()), ghiNhap = () => { try { sessionStorage.ntvSua = JSON.stringify([...NHAP].filter(([, x]) => x.chu.trim())); } catch { /* trình duyệt chặn lưu */ } };
  const GOI_Y = ['Máy quay gần nhân vật hơn', 'Nét mặt rõ hơn', 'Chuyển động chậm lại', 'Cười to hơn', 'Kết thúc bất ngờ hơn'];
  const khungCua = (o) => Math.floor(o.currentTime * FPS + 1e-3), toiKhung = (o, k, dai) => { o.pause(); o.currentTime = (Math.max(0, Math.min(Math.round(dai * FPS) - 1, k)) + .5) / FPS; };
  const giayChu = (t) => t.toLocaleString('vi-VN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  /** Thanh lùi tiến từng khung và chọn tốc độ, dùng cho một hay hai video. */
  function thanhKhung(cac, dai) {
    const chu = el('span', { class: 'nho tv-luc' }), buoc = (d) => { const k = khungCua(cac[0]) + d; for (const o of cac) toiKhung(o, k, dai); };
    const ghi = () => { chu.textContent = `Giây ${giayChu(cac[0].currentTime)} · khung ${Math.min(khungCua(cac[0]) + 1, Math.round(dai * FPS))}/${Math.round(dai * FPS)}`; }; for (const s of ['timeupdate', 'seeked', 'loadedmetadata']) cac[0].addEventListener(s, ghi); ghi();
    const ten = `tv-toc-${Math.random().toString(36).slice(2)}`, toc = el('div', { class: 'doan tv-toc', role: 'radiogroup', 'aria-label': 'Tốc độ' }, [['0,25x', .25], ['0,5x', .5], ['1x', 1]].map(([t, n]) => el('label', {}, el('input', { type: 'radio', name: ten, checked: n === 1, onchange: () => { for (const o of cac) o.playbackRate = o.defaultPlaybackRate = n; } }), el('span', {}, t))));
    return { buoc, o: [nutHinh('lui', 'Lùi một khung (phím dấu phẩy)', () => buoc(-1)), nutHinh('toi', 'Tiến một khung (phím dấu chấm)', () => buoc(1)), toc, chu] };
  }
  function moHop(...con) { $('#xem').replaceChildren(...con.flat().filter(Boolean)); if (!$('#hop-xem').open) $('#hop-xem').showModal(); veCho(); }

  function xem(nhom, { id, sua = false } = {}) {
    const ds = xepBan(cung(nhom).filter((v) => v.trang_thai === 'xong')); if (!ds.length) return;
    const v = ds.find((x) => x.id === id) ?? [...ds].sort((a, b) => b.tao_luc - a.tao_luc)[0], hong = mat(v), o = el('div', { class: 'tv-xem' });
    const video = hong ? null : el('video', { 'aria-label': tenBan(v), src: `/api/viec/${v.id}/phim?l=${v.xong_luc ?? 0}`, controls: true, autoplay: !sua, playsinline: true, poster: v.co_bia ? `/api/viec/${v.id}/bia?l=${v.bia_luc ?? v.xong_luc ?? 0}` : null, onerror: () => taiTong().then(() => { if (mat(v) && VIEW?.id === v.id) xem(nhom, { id: v.id }); }) });
    const k = video && thanhKhung([video], v.dai), dau = el('div', { class: 'tv-dau' }), dai = el('div', { class: 'tv-dai', role: 'group', 'aria-label': 'Các bản của phim' }), viec = el('div', { class: 'nut-ds' });
    VIEW = { nhom, id: v.id, o, buoc: k?.buoc, khoa: '', lamMoi() {
      const tat = cung(nhom), co = xepBan(tat), nay = tat.find((x) => x.id === v.id); if (!nay) return;
      const kh = JSON.stringify([co.map((x) => [x.id, x.trang_thai, x.tieu_de, x.sao]), TONG.dung_luong[v.id]]); if (kh === this.khoa) return; this.khoa = kh;
      const hd = document.activeElement, noi = [dau, dai, viec].find((x) => x.contains(hd)), chuNut = noi && (hd.getAttribute('aria-label') ?? hd.textContent), laSao = hd?.classList?.contains('tv-sao'), sao = tat.some((x) => x.sao), xong = co.filter((x) => x.trang_thai === 'xong');
      dau.replaceChildren(el('h2', { id: 'xem-ten', tabindex: -1 }, nay.tieu_de), el('div', { class: 'tv-dau-nut' }, nutHinh('sao', sao ? 'Bỏ dấu sao' : 'Đánh dấu sao', () => datSao([v.id], !sao), { class: `nut tron tv-sao${sao ? ' co' : ''}` }), el('button', { type: 'button', class: 'nut tron', 'aria-label': 'Đóng', onclick: () => $('#hop-xem').close() }, ic('x'))));
      const hienBan = co.filter((x) => !['huy', 'loi'].includes(x.trang_thai)); dai.hidden = hienBan.length < 2; dai.replaceChildren(...hienBan.map((x) => (x.trang_thai === 'xong' ? el('button', { type: 'button', class: 'tv-ban', 'aria-pressed': String(x.id === v.id), title: x.yeu_cau ? `Sửa: ${x.yeu_cau}` : null, onclick: () => { if (x.id !== v.id) { xem(nhom, { id: x.id }); $('.tv-ban[aria-pressed=true]')?.focus(); } } }, nhanBan(x, tat)) : el('span', { class: 'tv-ban dang' }, `${nhanBan(x, tat)} ${{ cho: 'đang chờ', gian_doan: 'bị dở' }[x.trang_thai] ?? 'đang làm'}`))), ...(xong.filter((x) => !mat(x)).length > 1 ? [nut('So hai bản', () => soSanh(nhom, v.id), 'nhe')] : []));
      const cao = Object.entries(KHO.chat_luong).filter(([m, c]) => c.cao >= 1080 && c.cao > doNet(v).cao && !tat.some((x) => x.xuat && x.chat_luong === m && x.ban === v.ban && x.trang_thai !== 'huy' && x.trang_thai !== 'loi'));
      viec.replaceChildren(...[hong ? nut('Vẽ lại', () => veLai(v), 'chinh') : el('a', { class: 'nut', href: `/api/viec/${v.id}/tai`, download: '' }, ic('luu'), 'Tải về'), ...(v.ghep ? [] : cao.map(([m, c]) => nut(`Xuất ${c.ten}`, motLan(async () => { await gui(`viec/${v.id}/ban-dep`, { chat_luong: m }); thongBao(`Đang xuất bản ${c.ten}, bản này vẫn được giữ.`); })))), ...co.filter((x) => x.trang_thai === 'gian_doan').map((x) => nut(`Làm tiếp ${nhanBan(x, tat)}`, motLan(async () => { await gui(`viec/${x.id}/lam-lai`); thongBao(`Đang làm tiếp ${nhanBan(x, tat)}.`); }), 'chinh')),
        nut('Mở thư mục', () => thu(() => gui(`viec/${v.id}/mo-thu-muc`))), nut('Đổi tên', () => doiTen(nay)), nut(xong.length > 1 ? 'Xóa bản này' : 'Xóa', motLan(() => xoa([v.id], `Đã bỏ “${gon(nay.tieu_de)}”${xong.length > 1 ? ` (${nhanBan(nay, tat)})` : ''} vào Thùng rác.`)), 'xoa'), TONG.dung_luong[v.id] && el('span', { class: 'nho tv-nang' }, nang(TONG.dung_luong[v.id]))].filter(Boolean));
      if (noi) (laSao ? $('.tv-sao', dau) : $$('button,a', noi).find((x) => (x.getAttribute('aria-label') ?? x.textContent) === chuNut) ?? $('#xem-ten', dau))?.focus();
    } };
    VIEW.lamMoi();
    const pSua = !v.ghep && panelSua(v, video);
    o.append(...[dau, dai, video ?? el('p', { class: 'trong' }, 'Tệp video không còn trên máy. Bấm Vẽ lại để dựng lại từ cảnh đã có, không gọi Claude.'),
      k && el('div', { class: 'tv-dieu' }, k.o, nut('Lấy khung này làm bìa', () => thu(async () => { video.pause(); await gui(`viec/${v.id}/dat-bia`, { giay: Math.min(v.dai, video.currentTime) }); thongBao('Đã đổi ảnh bìa.'); }), 'nhe')), pSua, viec,
      v.yeu_cau && el('p', { class: 'doan-chu' }, el('b', {}, 'Lần sửa này: '), v.den ? `(giây ${so(v.tu, 2)} đến ${so(v.den, 2)}) ` : '', v.yeu_cau), v.ghi_chu && el('p', { class: 'doan-chu' }, v.ghi_chu), v.ghep && el('p', { class: 'doan-chu' }, `Ghép từ: ${v.ghep.map((g) => g.ten).join(', ')}.`),
      (v.nhac_ve || v.giay_lam) && el('p', { class: 'nho' }, v.nhac_ve ?? `Làm trong ${thoiGian(v.giay_lam)} bằng ${v.card ?? 'máy vẽ nhanh'}.`), v.nhac_am && el('p', { class: 'nho' }, v.nhac_am), !v.ghep && kichBan(v)].filter(Boolean));
    moHop(o); if (sua) $('textarea', o)?.focus();
  }
  function kichBan(v) {
    const than = el('div', { class: 'tv-kich' }), d = el('details', { ontoggle: async () => { if (!d.open || than.childElementCount) return; try { const k = await goi(`/api/viec/${v.id}/kich-ban`); than.replaceChildren(el('p', { class: 'doan-chu' }, k.prompt), el('pre', { tabindex: 0 }, k.ma)); } catch (e) { than.replaceChildren(el('p', { class: 'loi' }, e.message)); } } }, el('summary', {}, 'Lời kể và tệp cảnh'), than);
    return d;
  }

  function panelSua(v, video) {
    const n = NHAP.get(nhomCua(v)) ?? {}, nho = () => { NHAP.set(nhomCua(v), { chu: chu.value, tu: tu.value, den: den.value, dai: dai.value === String(v.dai) ? undefined : dai.value, model: model.value, net: net.value }); ghiNhap(); }, loi = el('p', { class: 'loi', role: 'alert', hidden: true });
    const chu = el('textarea', { rows: 2, maxlength: 4000, id: 'tv-sua', value: n.chu ?? '', oninput: nho, placeholder: 'Ví dụ: cho Hổ gầm to hơn, máy quay lại gần mặt lúc cuối.' });
    const giay = (id, gia, goi) => el('input', { type: 'text', inputmode: 'decimal', maxlength: 6, id, value: gia ?? '', placeholder: goi, oninput: nho });
    const tu = giay('tv-tu', n.tu, '0'), den = giay('tv-den', n.den, so(v.dai, 2)), dai = el('input', { type: 'number', id: 'tv-do-dai', min: KHO.dai.min, max: KHO.dai.max, step: 1, value: n.dai ?? v.dai, oninput: nho });
    const model = el('select', { id: 'tv-model', onchange: nho }); dsModel(model, n.model ?? v.model); const net = el('select', { id: 'tv-net', onchange: nho }, Object.entries(KHO.chat_luong).map(([m, c]) => el('option', { value: m }, c.ten))); net.value = n.net ?? 'nhap';
    const dat = (o, kieu) => { video.pause(); if (kieu === 'tu' && khungCua(video) >= Math.round(v.dai * FPS) - 2) { thongBao('Phim đang dừng ở cuối. Kéo về chỗ cần sửa rồi bấm lại.'); return false; } let t = Math.min(v.dai, khungCua(video) / FPS); if (kieu === 'den') t = Math.min(v.dai, (khungCua(video) + 1) / FPS); o.value = so(Math.round(t * 100) / 100, 2); nho(); };
    const o = (nhan, x) => el('div', { class: 'tt-o' }, el('label', { for: x.id }, nhan), x);
    const nGui = el('button', { type: 'submit', class: 'nut chinh' }, 'Sửa phim'), am = v.am_thanh ?? {}, dau = { giong: am.giong === true, tu_dong: am.tu_dong === true };
    boSua = boAm({ ...dau, giongCu: dau.giong }); const tieng = boSua, doiTieng = () => { const x = tieng.doc(); return x.chon.length > 0 || x.giong !== dau.giong || x.tu_dong !== dau.tu_dong; };
    return el('form', { class: 'tv-sua', novalidate: true, onsubmit: async (e) => {
      e.preventDefault(); loi.hidden = true;
      if (!chu.value.trim() && !doiTieng()) { loi.textContent = 'Hãy viết điều bạn muốn sửa.'; loi.hidden = false; return chu.focus(); }
      nGui.disabled = true;
      try { await gui(`viec/${v.id}/sua`, { yeu_cau: chu.value, tu: tu.value.trim(), den: den.value.trim(), dai: dai.value.trim(), model: model.value, chat_luong: net.value, am_thanh: tieng.doc() }); NHAP.delete(nhomCua(v)); ghiNhap(); chu.value = ''; $('#hop-xem').close(); location.hash = 'tao'; await capNhat(); thongBao('Claude đang sửa. Bản cũ vẫn được giữ trong Thư viện.'); } catch (x) { nGui.disabled = false; loi.textContent = x.message; loi.hidden = false; (/Độ dài/.test(x.message) ? dai : /ô Từ phải/.test(x.message) ? tu : /ô Đến|chỉ dài/.test(x.message) ? den : chu).focus(); loi.scrollIntoView({ block: 'nearest' }); } finally { nGui.disabled = false; }
    } }, el('div', { class: 'tv-sua-dau' }, el('label', { for: 'tv-sua' }, 'Sửa phim này'), video && nut('Sửa từ giây đang dừng', () => { if (dat(tu, 'tu') === false) return; if (den.value && +den.value.replace(',', '.') <= +tu.value.replace(',', '.')) den.value = ''; nho(); chu.focus(); }, 'nhe')), chu, loi,
    el('div', { class: 'tv-goi', role: 'group', 'aria-label': 'Gợi ý nhanh' }, GOI_Y.map((g) => nut(g, () => { const c = chu.value.trim(); chu.value = c ? `${c.replace(/[.,;]$/, '')}. ${g}` : g; nho(); chu.focus(); }, 'nhe'))),
    el('div', { class: 'tv-o-ds' }, o('Từ giây', tu), o('Đến giây', den), video && nut('Đến giây đang dừng', () => dat(den, 'den'), 'nhe'), o('Độ dài phim', dai), o('Bản sửa', net), o('Model viết cảnh', model)), el('details', { class: 'tv-am' }, el('summary', {}, 'Âm thanh'), tieng.o), el('p', { class: 'nho' }, 'Chỉ đổi phần âm thanh thì để trống ô trên. Để trống Từ và Đến thì sửa cả phim. Bản nháp làm nhanh nhất, ưng rồi hãy xuất 1080p.'), el('div', {}, nGui));
  }

  /* Hai bản cạnh nhau, chạy cùng nhịp theo bản dài hơn. Tiếng lấy của bản bên phải. */
  function soSanh(nhom, id, chon) {
    const tat = cung(nhom), ds = xepBan(tat.filter((v) => v.trang_thai === 'xong' && !mat(v))); if (ds.length < 2) return;
    if (!chon) { const i = Math.max(0, ds.findIndex((v) => v.id === id)); chon = i ? [ds[i - 1], ds[i]] : [ds[0], ds[1]]; }
    const cac = chon.map((v) => el('video', { src: `/api/viec/${v.id}/phim?l=${v.xong_luc ?? 0}`, playsinline: true, preload: 'auto', 'aria-label': nhanBan(v, tat) })); cac[0].muted = true;
    const j = chon[0].dai > chon[1].dai ? 0 : 1, chinh = cac[j], kia = cac[1 - j], { dai } = chon[j], k = thanhKhung([chinh, kia], dai);
    const keo = el('input', { type: 'range', min: 0, max: Math.round(dai * FPS) - 1, step: 1, value: 0, 'aria-label': 'Vị trí trong phim', oninput: () => { for (const o of cac) toiKhung(o, +keo.value, dai); } });
    const chay = nut('Phát cả hai', () => { if (!chinh.paused) return chinh.pause(); if (chinh.ended) chinh.currentTime = 0; kia.currentTime = chinh.currentTime; for (const o of cac) o.play().catch(() => {}); }, 'chinh');
    for (const s of ['play', 'pause']) chinh.addEventListener(s, () => { chay.textContent = chinh.paused ? 'Phát cả hai' : 'Dừng cả hai'; if (chinh.paused) kia.pause(); });
    chinh.addEventListener('timeupdate', () => { keo.value = khungCua(chinh); if (!chinh.paused && !kia.ended && Math.abs(kia.currentTime - chinh.currentTime) > .12) kia.currentTime = chinh.currentTime; });
    const cot = (v, i) => el('div', {}, el('select', { 'aria-label': i ? 'Bản bên phải' : 'Bản bên trái', onchange: (e) => { const w = ds.find((x) => x.id === e.target.value); soSanh(nhom, id, i ? [chon[0], w] : [w, chon[1]]); $$('.tv-hai select')[i].focus(); } }, ds.map((x) => el('option', { value: x.id, selected: x.id === v.id }, nhanBan(x, tat)))), cac[i], el('p', { class: 'nho' }, [doNet(v).ten, chuGiay(v.dai), v.yeu_cau && `sửa: ${v.yeu_cau}`].filter(Boolean).join(' · ')));
    const o = el('div', { class: 'tv-xem' }, el('div', { class: 'tv-dau' }, el('h2', { id: 'xem-ten' }, 'So hai bản'), el('div', { class: 'tv-dau-nut' }, nut('Quay lại', () => xem(nhom, { id }), 'nhe'), el('button', { type: 'button', class: 'nut tron', 'aria-label': 'Đóng', onclick: () => $('#hop-xem').close() }, ic('x')))),
      el('div', { class: 'tv-hai' }, chon.map(cot)), keo, el('div', { class: 'tv-dieu' }, chay, k.o));
    VIEW = { nhom, id, o, buoc: k.buoc, lamMoi() {} }; moHop(o); chay.focus();
  }

  /* ── Bàn phím, đóng hộp ── */
  const hopXem = document.getElementById('hop-xem');
  hopXem.addEventListener('close', () => { const n = VIEW?.nhom; VIEW = null; if (hopXem.contains(document.activeElement)) document.activeElement.blur(); /* thẻ đã mở hộp có thể đã dựng lại */ if (n && !$('#trang-thu-vien').hidden) veCho($(`#ds-phim [data-id="${n}"] .mo-xem`)); });
  for (const h of document.querySelectorAll('dialog')) h.addEventListener('close', () => { for (const o of [oBao, $('#bao')]) if (o && h.contains(o)) document.body.append(o); });
  hopXem.addEventListener('keydown', (e) => { if (!VIEW?.buoc || e.ctrlKey || e.metaKey || e.altKey || e.target.matches('textarea,select,input:not([type=radio],[type=range])')) return; const d = { ',': -1, '.': 1 }[e.key]; if (d) { e.preventDefault(); VIEW.buoc(d); } });
  /** Hộp có chữ đang gõ thì bấm ra ngoài không đóng. */
  const dangGo = (h) => !!h.querySelector('[data-doi]') || [...h.querySelectorAll('textarea,input[type=text]')].some((o) => o.value.trim() && o.value !== o.dataset.goc);
  return { ve, xem, xoa: xoaViec, tenBan, dangGo };
})();
