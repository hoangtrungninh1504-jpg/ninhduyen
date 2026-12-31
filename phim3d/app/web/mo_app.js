/* Khung chào, tắt app, lối tắt, lấy phim từ bản cũ, cập nhật Claude Code. Nạp sau app.js và dùng lại $, el, nut, goi, hop, lam, bao, TT của nó. */
{
  let MO = null, cho = false, cheo = '', giuLoiKe = '', daTat = false;
  const TAT = 'M12 3v9M6.300 6.800a8 8 0 1 0 11.400 0';
  const icTat = () => { const i = ic('x'); i.firstChild.setAttribute('d', TAT); return i; };
  const layMo = async () => { if (cho || daTat) return; cho = true; try { MO = await goi('/api/mo-app'); } catch { /* app.js đã báo mất kết nối */ } finally { cho = false; } };
  const muc = (ma) => TT.moi_truong?.muc?.find((x) => x.ma === ma);
  /* Những thứ thiếu là chắc chắn không làm được phim. null: chưa kiểm xong. */
  const thieu = () => (!TT.moi_truong || TT.moi_truong.loi ? null : ['goi', 'ffmpeg', 'claude'].map(muc).filter((x) => x && !x.tot));
  const ngu = (ms) => new Promise((r) => { setTimeout(r, ms); });

  /* ── Cửa sổ đang mở: giữ một luồng nối dài để app biết lúc nào không còn ai dùng ── */
  const luong = new EventSource('/api/cua-so');
  const hienDaTat = () => {
    if (daTat) return; daTat = true; luong.close();
    document.body.append(el('div', { class: 'da-tat', role: 'alert' }, el('img', { src: '/logo.png', alt: '', width: 72, height: 72 }), el('h1', {}, 'App đã tắt'), el('p', { class: 'mo' }, 'Bạn có thể đóng cửa sổ này. Muốn dùng lại thì mở lối tắt hoặc tệp NTVRenderVideoGame.')));
    close();
  };
  luong.addEventListener('tat', hienDaTat);

  /* ── Tắt app ── */
  const tat = async () => {
    const lamDo = TT.viec.filter((v) => ['claude', 'render', 'cho'].includes(v.trang_thai));
    const gui = async (chac) => { luuKe(); await goi('/api/tat', { chac }); hienDaTat(); };
    const chuaLuu = SUA?.chuaLuu && 'Nhân vật hoặc bối cảnh bạn đang sửa chưa được lưu, tắt bây giờ là mất phần vừa sửa.', nhaSua = async (chac) => { if (SUA) SUA.chuaLuu = false; await gui(chac); };
    if (!lamDo.length) { await layMo(); return MO?.giu || chuaLuu ? hop('Vẫn tắt app?', [MO?.giu && el('p', {}, `${MO.giu} Tắt bây giờ thì việc đó bị dừng giữa chừng.`), chuaLuu && el('p', {}, chuaLuu)].filter(Boolean), 'Tắt app', () => nhaSua(true), 'do') : lam(() => gui(false)); }
    hop('Đang làm phim, vẫn tắt app?', [el('p', {}, `${lamDo.length === 1 ? `Phim “${lamDo[0].tieu_de}”` : `${lamDo.length} phim`} chưa làm xong. Tắt bây giờ thì phim dừng lại, lần sau mở app bấm Làm tiếp.`), chuaLuu && el('p', {}, chuaLuu), MO?.chay_an && el('p', { class: 'mo' }, 'Muốn phim làm xong thì chỉ cần đóng cửa sổ này. App làm nốt rồi tự tắt.')].filter(Boolean), 'Tắt app', () => nhaSua(true), 'do');
  };
  const nTat = el('button', { type: 'button', class: 'nut nut-tat', id: 'tat-app', title: 'Tắt app', onclick: tat }, icTat(), el('span', {}, 'Tắt app'));
  $('#doi-nen').after(nTat);

  /* ── Giữ lời kể: lưu trên máy sau mỗi lần gõ, mở lại app vẫn còn ── */
  const oKe = $('#prompt'); let daNho = null; // null: chưa đọc lại lời kể lần trước
  const luuKe = () => {
    if (daNho === null || oKe.value === daNho || daTat) return; const v = daNho = oKe.value;
    fetch('/api/mo-app/nho', { method: 'POST', keepalive: true, headers: { 'content-type': 'application/json' }, body: JSON.stringify({ loi_ke: v }) }).then((r) => { if (!r.ok) throw new Error(); }).catch(() => { if (daNho === v) daNho = ''; });
  };
  const docKe = () => { if (daNho !== null || !MO) return; daNho = MO.loi_ke; if (!oKe.value && daNho) oKe.value = daNho; };
  addEventListener('pagehide', luuKe);

  /* ── Bấm Làm phim khi máy chưa đủ: không gửi, không xóa gì trong khung ── */
  let quaCua = false;
  document.addEventListener('submit', async (e) => {
    if (e.target.id !== 'form' || quaCua || !oKe.value.trim()) return;
    if (thieu()?.length === 0) return;
    e.preventDefault(); e.stopPropagation();
    const g = $('#gui'), chu = g.textContent; if (g.disabled) return;
    g.disabled = true; g.textContent = 'Đang kiểm tra máy'; $('#loi-form').hidden = true;
    try { await goi('/api/mo-app/kiem', {}); for (let i = 0; i < 40 && dangHoi; i++) await ngu(100); await capNhat(); } catch (x) { $('#loi-form').textContent = `${x.message} Lời kể vẫn còn nguyên.`; $('#loi-form').hidden = false; return; } finally { g.disabled = false; g.textContent = chu; }
    const t = thieu();
    if (!t?.length) { quaCua = true; try { e.target.requestSubmit(); } finally { quaCua = false; } return; }
    giuLoiKe = `Chưa làm được phim vì còn thiếu: ${t.map((x) => x.ten).join(', ')}. Lời kể của bạn vẫn còn nguyên, làm xong các bước này rồi bấm Làm phim lại.`;
    veChao(); $('#chao').scrollIntoView({ block: 'start' }); $('#chao').focus({ preventScroll: true });
  }, true);

  /* ── Khung chào ── */
  const chao = el('section', { class: 'chao', id: 'chao', tabindex: -1, 'aria-labelledby': 't-chao', hidden: true });
  $('#trang-tao').prepend(chao);
  let choClaude = 0;
  /* Đăng nhập, cài Claude diễn ra ở cửa sổ khác: tự kiểm lại, không bắt bấm Kiểm tra lại. */
  const kiemNhe = async () => { if (daTat || TT.dang_kiem) return; try { await goi('/api/mo-app/kiem', {}); } catch { /* lần sau */ } };
  addEventListener('focus', () => { if (choClaude > Date.now() && !muc('claude')?.tot) kiemNhe(); });
  setInterval(() => { if (choClaude > Date.now() && !muc('claude')?.tot) kiemNhe(); }, 8000);
  const moClaude = (viec) => lam(async () => { await goi(`/api/claude/${viec}`, {}); choClaude = Date.now() + 15 * 60e3; bao('Làm theo cửa sổ vừa mở. Xong thì app tự nhận ra.'); });
  const thuPhim = () => lam(async () => {
    await goi('/api/viec', { prompt: 'Hổ Vằn Lửa lái xe chạy trên đường rừng buổi trưa, nhìn sang máy quay cười thật tươi rồi vẫy chào.', boi_canh: 'rung', chat_luong: 'nhap', model: 'tu_dong', dai: 4, nhan_vat: [{ ten: 'ho' }], loi_thoai: [] });
    bao('Đã bắt đầu làm phim thử. Xem tiến độ ở mục Đang làm.');
  });
  function buoc() {
    const kiem = !TT.moi_truong, cai = TT.cai ?? {}, dung = [muc('goi'), muc('ffmpeg')].filter(Boolean), c = muc('claude');
    const b1 = dung.length > 0 && dung.every((x) => x.tot), b2 = !!c?.tot, xong = TT.viec.some((v) => v.trang_thai === 'xong'), dang = TT.viec.find((v) => ['claude', 'render', 'cho'].includes(v.trang_thai)), hong = !dang && TT.viec.find((v) => v.trang_thai === 'loi');
    const p = cai.tien_do?.phan ?? null;
    return [
      { ten: 'Bộ dựng hình', xong: b1, chu: kiem ? 'Đang xem máy có sẵn chưa.' : b1 ? 'Đã sẵn sàng.' : cai.chay ? `${cai.tien_do?.buoc ?? 'Đang cài'}${p ? `: ${Math.round(p * 100)}%` : ''}` : cai.loi ?? 'Phần vẽ nhân vật và bối cảnh. App tự tải, cần có mạng.', them: !b1 && cai.chay && thanh(p, 'Tiến độ cài'), nut: !b1 && !kiem && nut(cai.chay ? 'Đang cài' : cai.loi ? 'Cài lại' : 'Cài bộ dựng hình', () => lam(() => goi('/api/cai-dat', {})), 'chinh', { disabled: cai.chay }) },
      { ten: 'Claude', xong: b2, chu: kiem ? 'Đang xem máy có sẵn chưa.' : b2 ? 'Đã đăng nhập, sẵn sàng viết cảnh.' : choClaude > Date.now() ? `${c?.chu ?? ''} Đang chờ bạn làm xong ở cửa sổ vừa mở.` : `${c?.chu ?? ''} Claude viết cảnh phim từ lời kể của bạn.`, nut: !b2 && !kiem && (c?.nut ? nut(c.nut.chu, () => moClaude(c.nut.viec), 'chinh') : nut('Kiểm tra lại', () => lam(kiemNhe), 'chinh')) },
      { ten: 'Thử phim đầu tiên', xong, chu: xong ? 'Phim đã nằm trong Thư viện.' : dang ? `Đang làm: ${dang.buoc}` : hong ? `Phim vừa rồi chưa làm được. Xem lý do ở mục Đang làm.` : b1 && b2 ? 'App làm một phim mẫu 4 giây: Hổ Vằn Lửa chào bạn trên đường rừng.' : 'Xong hai bước trên thì bấm được.', nut: !xong && nut(dang ? 'Đang làm phim' : 'Làm phim thử', thuPhim, 'chinh', { disabled: !(b1 && b2) || !!dang }) },
    ];
  }
  function veChao() {
    const ds = buoc(), du = ds.every((b) => b.xong), hien = !!MO && ((MO.chao && !(du && TT.viec.length > 3)) || !!giuLoiKe);
    if (giuLoiKe && ds[0].xong && ds[1].xong) giuLoiKe = '';
    chao.hidden = !hien; document.body.classList.toggle('co-chao', hien); if (!hien) { cheo = ''; return; }
    const k = JSON.stringify([ds.map((b) => [b.xong, b.chu, b.nut?.textContent, b.nut?.disabled]), giuLoiKe, MO.hoi_loi_tat, MO.win]); if (k === cheo) return; cheo = k;
    const nay = ds.findIndex((b) => !b.xong), dung = chao.contains(document.activeElement) ? document.activeElement.textContent : null;
    const an = () => lam(async () => { await goi('/api/mo-app/nho', { an_chao: true }); giuLoiKe = ''; MO.chao = false; veChao(); });
    chao.replaceChildren(...[
      el('div', { class: 'chao-dau' }, el('div', {}, el('h2', { id: 't-chao' }, du ? 'Xong cả rồi, giờ kể phim của bạn' : 'Chào bạn, làm ba bước này là có phim'), el('p', { class: 'mo' }, du ? 'Gõ vài dòng vào khung bên dưới rồi bấm Làm phim.' : 'Chỉ cần làm một lần, lần sau mở app là dùng ngay.')), nut('Ẩn', an, 'nhe', { 'aria-label': 'Ẩn khung hướng dẫn' })),
      giuLoiKe && el('p', { class: 'chao-giu', role: 'alert' }, giuLoiKe),
      el('ol', {}, ds.map((b, i) => el('li', { class: b.xong ? 'xong' : i === nay ? 'nay' : '' }, el('b', {}, el('span', { class: 'so-buoc' }, b.xong ? ic('dung') : `${i + 1}`), b.ten, b.xong && el('span', { class: 'an' }, ', đã xong')), el('div', {}, el('p', { class: 'mo' }, b.chu), b.them), b.nut))),
      el('div', { class: 'chao-chan' }, MO.win && MO.hoi_loi_tat && nut('Tạo lối tắt để mở app nhanh', hoiLoiTat, 'nhe'), el('a', { href: '#cai-dat', onclick: () => setTimeout(() => $('#ban-cu').scrollIntoView({ block: 'start' }), 50) }, 'Tôi có phim ở bản app cũ')),
    ].filter(Boolean));
    if (dung) $$('button,a', chao).find((n) => n.textContent === dung)?.focus({ preventScroll: true });
  }

  /* ── Lối tắt ── */
  const danhDau = (chu, chon) => { const i = el('input', { type: 'checkbox' }); i.checked = chon; return [i, el('label', { class: 'danh-dau' }, i, chu)]; };
  function hoiLoiTat() {
    const [a, la] = danhDau('Trên màn hình nền', true), [b, lb] = danhDau('Trong menu Start', true);
    hop('Tạo lối tắt mở app?', [el('p', {}, 'Lần sau bấm đúp vào biểu tượng NTV là mở được app, không phải tìm lại thư mục.'), el('div', {}, la, lb)], 'Tạo lối tắt', async () => { veLoiTat(await goi('/api/loi-tat', { nen: a.checked, start: b.checked })); await layMo(); veChao(); bao('Đã tạo lối tắt.'); });
  }
  const oLoiTat = el('section', { hidden: true, 'aria-labelledby': 't-loi-tat' });
  function veLoiTat(r) {
    oLoiTat.hidden = !r?.duoc; if (!r?.duoc) return;
    const co = [r.nen === 'day' && 'màn hình nền', r.start === 'day' && 'menu Start'].filter(Boolean), cu = r.nen === 'ban_khac' || r.start === 'ban_khac';
    oLoiTat.replaceChildren(...[el('h2', { id: 't-loi-tat' }, 'Lối tắt'), el('p', { class: 'mo' }, `${co.length ? `Đã có lối tắt trên ${co.join(' và ')}.` : 'Chưa có lối tắt mở bản này.'}${cu ? ' Lối tắt đang có mở một bản khác; tạo lại để nó mở bản này.' : ''} Chuyển thư mục app đi chỗ khác thì tạo lại.`),
      el('div', { class: 'nut-ds' }, nut(co.length || cu ? 'Tạo lại lối tắt' : 'Tạo lối tắt', hoiLoiTat), co.length > 0 && nut('Gỡ lối tắt', () => lam(async () => { veLoiTat(await goi('/api/loi-tat/go', {})); bao('Đã gỡ lối tắt.'); }), 'xoa'))]);
  }

  /* ── Cập nhật Claude Code ── */
  const oClaude = el('section', { 'aria-labelledby': 't-cn' });
  let khoaCn = '';
  function veCapNhat() {
    const c = MO.cap_nhat, m = muc('claude'), k = JSON.stringify([c, m?.chu]); if (k === khoaCn) return; khoaCn = k;
    oClaude.replaceChildren(el('h2', { id: 't-cn' }, 'Cập nhật Claude Code'), el('p', { class: 'mo' }, 'Bản mới viết cảnh tốt hơn và có thêm model. Không ảnh hưởng tới phim đã làm.'),
      nut(c.chay ? 'Đang cập nhật' : 'Cập nhật Claude Code', () => lam(async () => { await goi('/api/claude/cap-nhat', {}); await layMo(); veCapNhat(); }), '', { disabled: c.chay }),
      el('div', { role: 'status' }, c.chay ? el('p', {}, 'Đang tải và cài bản mới, thường mất một hai phút.') : c.kq ? el('p', { class: c.kq.tot ? '' : 'loi' }, c.kq.chu) : ''),
      ...(c.kq?.lenh ? [el('div', { class: 'lenh' }, el('code', { tabindex: 0 }, c.kq.lenh), nut('Chép', async () => { try { await navigator.clipboard.writeText(c.kq.lenh); bao('Đã chép lệnh.'); } catch { bao('Không chép được, hãy bôi đen lệnh rồi chép.'); } }))] : []));
  }

  /* ── Lấy phim từ bản cũ ── */
  const oDan = el('input', { type: 'text', id: 'dan-cu', maxlength: 1000, placeholder: 'Ví dụ: D:\\NTV cũ', 'aria-label': 'Thư mục của bản cũ' });
  const loiCu = el('p', { class: 'loi', role: 'alert', hidden: true }), dsCu = el('ul', { class: 'ban-cu-ds' }), tienCu = el('div', { role: 'status', style: 'width:100%' });
  const nTim = nut('Tự tìm bản cũ', () => viecCu(nTim, 'Đang tìm', async () => {
    const { ds } = await goi('/api/ban-cu/tim', {});
    dsCu.replaceChildren(...ds.map((x) => el('li', {}, el('span', {}, el('b', {}, x.thu_muc), el('br'), `${x.phim} phim, ${x.mon} món tự tạo`), nut('Lấy từ đây', () => xemCu(x.thu_muc), 'nhe'))));
    if (!ds.length) throw new Error('Không tự tìm thấy bản cũ. Bấm Chọn thư mục, hoặc dán đường dẫn vào ô.');
  }));
  const nChon = nut('Chọn thư mục', () => viecCu(nChon, 'Đang mở hộp chọn', async () => { const { thu_muc: t } = await goi('/api/ban-cu/chon', {}); if (t) { oDan.value = t; await xemCu(t); } }));
  const nLay = nut('Lấy phim', () => viecCu(nLay, 'Đang xem', () => xemCu(oDan.value)), 'chinh');
  const viecCu = async (n, chu, f) => { const cu = n.textContent; loiCu.hidden = true; n.disabled = true; n.textContent = chu; try { await f(); } catch (e) { loiCu.textContent = e.message; loiCu.hidden = false; } finally { n.disabled = false; n.textContent = cu; } };
  async function xemCu(t) {
    loiCu.hidden = true; let r;
    try { r = await goi('/api/ban-cu/xem', { thu_muc: t }); } catch (e) { loiCu.textContent = e.message; loiCu.hidden = false; return; }
    const co = [r.phim && `${r.phim} phim`, r.mon && `${r.mon} nhân vật, bối cảnh tự tạo`, r.tep_kho && `${r.tep_kho} tệp trong kho đi kèm`].filter(Boolean), san = r.da_co.phim + r.da_co.mon;
    if (!co.length) { loiCu.textContent = r.hong ? `${r.hong} mục trong bản cũ không đọc được nên không lấy được. Hãy giữ lại bản cũ.` : san ? 'Bản này đã có đủ phim và món tự tạo của bản cũ, không cần lấy nữa.' : 'Bản cũ chưa có phim hay món tự tạo nào để lấy.'; loiCu.hidden = false; return; }
    if (!r.du_cho) { loiCu.textContent = `Ổ đĩa có thể không đủ chỗ: cần khoảng ${r.nang}, đang trống ${r.trong}. Dọn bớt ổ đĩa rồi bấm lại. Nếu lần trước đã lấy dở thì cứ bấm Lấy phim.`; loiCu.hidden = false; }
    hop('Lấy phim từ bản cũ?', [el('p', {}, `Sẽ chép ${co.join(', ')} (${r.nang}) từ:`), el('p', { class: 'doan-chu' }, r.thu_muc), el('p', { class: 'mo' }, `${san ? `${san} mục đã có sẵn thì giữ nguyên. ` : ''}Bản cũ không bị xóa hay sửa gì.`), r.hong > 0 && el('p', { class: 'loi' }, `${r.hong} mục không đọc được sẽ bị bỏ qua. Hãy giữ lại bản cũ.`)].filter(Boolean), 'Lấy phim', async () => { await goi('/api/ban-cu/lay', { thu_muc: r.thu_muc }); dangLay = true; loiCu.hidden = true; await layMo(); veBanCu(); });
  }
  let khoaCu = '', dangLay = false;
  function veBanCu() {
    const b = MO.ban_cu, k = JSON.stringify(b);
    if (dangLay && !b.chay) { lam(taiKho); if (b.chu && b.xong) bao(b.loi || b.xong.dung || b.xong.hong ? 'Chưa lấy được hết phim, xem chi tiết trong Cài đặt.' : 'Đã lấy xong, xem trong Thư viện.'); } dangLay = b.chay;
    if (k === khoaCu) return; khoaCu = k;
    for (const n of [nTim, nChon, nLay]) n.disabled = b.chay;
    tienCu.replaceChildren(...(b.chay ? [el('p', { class: 'buoc' }, b.buoc), thanh(b.phan ?? null, 'Tiến độ lấy phim'), el('p', { class: 'nho' }, b.chu ?? ''), nut('Dừng', () => lam(() => goi('/api/ban-cu/dung', {})), 'nhe', { disabled: b.buoc === 'Đang dừng' })] : [b.loi && el('p', { class: 'loi' }, b.loi), b.xong && el('p', {}, b.chu)].filter(Boolean)));
  }
  oDan.onkeydown = (e) => { if (e.key === 'Enter') { e.preventDefault(); nLay.click(); } };

  $('#trang-cai-dat').append(el('div', { class: 'them' },
    oClaude, oLoiTat,
    el('section', { id: 'ban-cu', 'aria-labelledby': 't-ban-cu', style: 'scroll-margin-top:90px' }, el('h2', { id: 't-ban-cu' }, 'Lấy phim từ bản cũ'), el('p', { class: 'mo' }, 'Vừa đổi sang bản app mới? App chép phim, nhân vật và bối cảnh tự tạo từ thư mục bản cũ sang. Không xóa, không ghi đè gì.'), el('div', { class: 'nut-ds' }, nTim, nChon), dsCu, el('div', { class: 'o-dan' }, oDan, nLay), loiCu, tienCu),
    el('section', { 'aria-labelledby': 't-tat' }, el('h2', { id: 't-tat' }, 'Tắt app'), el('p', { class: 'mo', id: 'ta-tat' }), nut('Tắt app', tat))));

  const nhip = async () => { if (daTat) return; await layMo(); if (!MO || daTat) return; docKe(); luuKe(); veChao(); veCapNhat(); veBanCu(); $('#ta-tat').textContent = MO.chay_an ? 'Đóng cửa sổ là đủ: app tự tắt sau khoảng một phút, còn đang làm phim thì làm xong mới tắt. Bấm nút này để tắt ngay.' : 'Dừng mọi việc và tắt app.'; };
  (async () => { for (let i = 0; i < 100 && !KHO; i++) await ngu(100); await nhip(); setInterval(nhip, 1000); goi('/api/loi-tat').then(veLoiTat, () => {}); })();
}
