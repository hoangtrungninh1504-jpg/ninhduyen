// Tạo nhân vật theo lời tả và ảnh mẫu. Không chọn thư mục thì chỉ theo lời và ảnh; chọn thư mục thì theo phong cách thư mục đó.
import { api } from './api.js';
import { $, bao, docTo, el, hoi, ic, lam, moTo, nut, nutHinh, oChon, oDoan, truong } from './chung.js';
import { KHO, TT, taiKho } from './trang_thai.js';
import { S as FORM, dienForm, duaVao } from './lam_phim.js';
import { moXuong } from './xuong.js';

const NHIEU_ANH = 8, CANH = 1600, LA_3D = /\.(glb|gltf|fbx|obj|ply|stl|zip)$/i, LA_PDF = /\.pdf$/i, PDF_MB = 20;
const docPdf = (f) => new Promise((ok, hong) => { if (f.size > PDF_MB * 1048576) return hong(new Error(`Tệp ${f.name} nặng hơn ${PDF_MB} MB.`)); const r = new FileReader(); r.onload = () => ok(`data:application/pdf;base64,${String(r.result).split(',')[1]}`); r.onerror = () => hong(new Error(`Không đọc được ${f.name}.`)); r.readAsDataURL(f); });
/** Thu ảnh về cạnh dài 1600, lưu JPG: Claude nhìn đủ rõ mà gửi nhanh. */
async function gonAnh(tep) {
  const b = await createImageBitmap(tep).catch(() => { throw new Error(`Không mở được ảnh ${tep.name}. Dùng ảnh JPG, PNG hoặc WebP.`); }), k = Math.min(1, CANH / Math.max(b.width, b.height)), c = el('canvas', { width: Math.max(1, Math.round(b.width * k)), height: Math.max(1, Math.round(b.height * k)) }), g = c.getContext('2d');
  g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height); g.drawImage(b, 0, 0, c.width, c.height); b.close(); return c.toDataURL('image/jpeg', .9);
}

/** Hộp tạo hay sửa một thư mục phong cách. x: { ma?, ten?, ta? }; xong(ma) gọi sau khi lưu. */
export function hoiThuMuc(x = {}, xong = () => {}) {
  const ten = el('input', { class: 'o', type: 'text', maxlength: 30, value: x.ten ?? '', placeholder: 'Ví dụ: Quái vật băng giá' }), ta = el('textarea', { class: 'o', rows: 4, maxlength: 400, placeholder: 'Ví dụ: thân băng trong, góc cạnh, mắt xanh phát sáng, màu lạnh' }); ta.value = x.ta ?? '';
  hoi({ ten: x.ma ? 'Sửa thư mục phong cách' : 'Thư mục phong cách mới', than: [truong('Tên thư mục', ten), truong('Phong cách', ta), el('p', { class: 'mo nho' }, 'Nhân vật tạo trong thư mục này sẽ theo phong cách bạn tả ở đây.')], nut: 'Lưu', dong: 'Thôi', lam: async () => { const r = await api.phongCach({ ma: x.ma, ten: ten.value, ta: ta.value }); await taiKho(); bao('Đã lưu thư mục'); xong(r.ma); } });
}

/** x: { phong_cach?, ct?, hinhCu?, xong? }. ct: nhân vật đã nặn, mở ra để chỉnh tiếp. */
export function moNan(x = {}) {
  let ct = x.ct ?? null, pc = x.ct?.phong_cach ?? x.phong_cach ?? '', anh = [], moHinh = null, cach = 'nguyen', dangDoc = false, dung = null, chuaLuu = false;
  const khung = el('div', { class: 'xg-khung' }), nhac = el('p', { class: 'mo nho', role: 'status' }), loi = el('p', { class: 'loi', role: 'alert', hidden: true }), oAnh = el('div', { class: 'nan-anh' }), baoLoi = (c) => { loi.textContent = c; loi.hidden = false; };
  const datXem = (src) => khung.replaceChildren(src ? el('img', { src, alt: 'Hình xem thử' }) : el('p', { class: 'mo' }, 'Tả nhân vật hoặc thêm ảnh mẫu, rồi bấm Để Claude tạo.')); datXem(x.hinhCu);
  const ten = el('input', { class: 'o', type: 'text', maxlength: 40, value: ct?.ten ?? '', oninput: () => { chuaLuu = true; } }), tinh = el('input', { class: 'o', type: 'text', maxlength: 120, value: ct?.tinh ?? '', oninput: () => { chuaLuu = true; } });
  const ta = el('textarea', { class: 'o', rows: 4, maxlength: 2000, id: 'nan-ta', placeholder: 'Ví dụ: quái vật núi lửa khổng lồ, vai rộng, sừng cong, da nứt phát sáng' });
  const tep = el('input', { type: 'file', accept: 'image/png,image/jpeg,image/webp,.pdf,.glb,.gltf,.fbx,.obj,.ply,.stl,.zip', multiple: true, class: 'an', tabindex: -1, 'aria-label': 'Chọn ảnh hoặc tệp mẫu', onchange: () => { const ds = [...tep.files]; tep.value = ''; them(ds); } });
  async function them(ds) { loi.hidden = true; try { for (const f of ds) { if (LA_3D.test(f.name)) { dangDoc = true; veAnh(); try { moHinh = { ten: f.name, ...await api.moHinh(f) }; } finally { dangDoc = false; } continue; } if (anh.length >= NHIEU_ANH) { baoLoi(`Mỗi lần dùng tối đa ${NHIEU_ANH} ảnh mẫu.`); break; } anh.push(LA_PDF.test(f.name) ? await docPdf(f) : await gonAnh(f)); } } catch (e) { baoLoi(e.message); } veAnh(); }
  const oCach = el('div'), veAnh = () => { oCach.replaceChildren(moHinh && !ct ? truong('Dùng tệp 3D thế nào', oDoan('nan-cach', [['nguyen', 'Dùng đúng hình trong tệp'], ['mau', 'Chỉ lấy làm mẫu để nặn']], cach, (v) => { cach = v; })) : ''); oAnh.replaceChildren(...(dangDoc ? [el('div', { class: 'nan-o nan-cho', role: 'status' }, 'Đang đọc tệp 3D')] : moHinh ? [el('div', { class: 'nan-o' }, el('img', { src: moHinh.anh, alt: `Tệp 3D ${moHinh.ten}` }), nutHinh('dong', 'Bỏ tệp 3D', () => { moHinh = null; veAnh(); }))] : []), ...anh.map((s, i) => el('div', { class: 'nan-o' }, s.startsWith('data:application/pdf') ? el('span', { class: 'nan-pdf' }, 'PDF') : el('img', { src: s, alt: `Ảnh mẫu ${i + 1}` }), nutHinh('dong', `Bỏ ảnh ${i + 1}`, () => { anh.splice(i, 1); veAnh(); }))), anh.length < NHIEU_ANH ? el('button', { type: 'button', class: 'nan-them', onclick: () => tep.click() }, ic('them'), anh.length ? 'Thêm tệp' : 'Thêm ảnh, PDF hoặc tệp 3D (GLB, FBX, OBJ), hoặc thả vào đây') : ''); }; veAnh();
  const nhacPC = el('p', { class: 'mo nho' }), cho = el('div'), vePC = () => {
    const c = (KHO.phong_cach ?? []).find((y) => y.ma === pc); nhacPC.textContent = c ? `Theo phong cách ${c.ten}: ${c.ta}` : 'Không theo phong cách nào có sẵn, chỉ theo lời tả và ảnh mẫu.';
    cho.replaceChildren(truong('Thư mục phong cách', oChon([['', 'Không chọn thư mục'], ...(KHO.phong_cach ?? []).map((y) => [y.ma, y.ten])], pc, (v) => { pc = v; if (ct) { ct = { ...ct, phong_cach: v || undefined }; chuaLuu = true; } vePC(); }, { id: 'nan-pc' })), nhacPC);
  }; vePC();
  const goiPC = el('div'), chay = async (n, chu, f) => {
    dung?.abort(); const a = dung = new AbortController(), goc = n.textContent, t0 = Date.now(); loi.hidden = true; for (const b of [nTao, nLuu]) b.disabled = true;
    const dh = setInterval(() => { nhac.textContent = `${TT.nan ?? chu}, ${Math.round((Date.now() - t0) / 1000)} giây`; }, 500); n.lastChild.textContent = chu;
    try { await f(a.signal); nhac.textContent = ''; return true; } catch (e) { nhac.textContent = ''; if (e.name !== 'AbortError') baoLoi(e.message); return false; } finally { clearInterval(dh); n.lastChild.textContent = goc; for (const b of [nTao, nLuu]) b.disabled = false; if (dung === a) dung = null; doiNut(); }
  };
  const nTao = nut('Để Claude tạo', async () => {
    if (dangDoc) return baoLoi('Đang đọc tệp 3D, chờ xong rồi bấm lại.'); if (!ta.value.trim() && !anh.length && !moHinh) { baoLoi('Hãy tả vài chữ hoặc thêm ảnh, tệp mẫu trước.'); return ta.focus(); }
    let r; if (!await chay(nTao, 'Claude đang làm', async (th) => { r = await api.tuTao('theo-anh', { mo_ta: ta.value, anh, ...(moHinh ? { mo_hinh: moHinh.mo_hinh, cach } : {}), phong_cach: pc || undefined, model: FORM.model, ...(ct ? { cu: { ...ct, ten: ten.value, tinh: tinh.value } } : {}) }, th); })) return;
    const { khoa, loi_nhan, goi_phong_cach: g, ...moi } = r; ct = moi; chuaLuu = true; datXem(api.uAnhThu(khoa)); if (!ten.value.trim()) ten.value = r.ten; if (!tinh.value.trim()) tinh.value = r.tinh; ta.value = ''; veAnh(); nhac.textContent = loi_nhan || 'Chưa ưng chỗ nào thì gõ vào ô trên rồi bấm Chỉnh theo lời.'; docTo('Có hình rồi'); doiNut();
    goiPC.replaceChildren(g?.ten && !pc ? nut(`Lưu phong cách “${g.ten}” thành thư mục`, () => lam(async () => { const q = await api.phongCach(g); await taiKho(); pc = q.ma; ct = { ...ct, phong_cach: pc }; goiPC.replaceChildren(); vePC(); bao(`Đã có thư mục ${g.ten}`); })) : '');
  }, { kieu: 'chinh' });
  const doiNut = () => { if (!dung) nTao.lastChild.textContent = ct ? 'Chỉnh theo lời' : 'Để Claude tạo'; nLuu.disabled = !ct; };
  const nLuu = nut('Lưu vào kho', async () => {
    if (!ct) return; if (!ten.value.trim()) { baoLoi('Đặt tên trước đã.'); return ten.focus(); } const cu = new Set(KHO.rieng.map((m) => m.ma)); let r;
    if (!await chay(nLuu, 'Đang lưu', async (th) => { r = await api.tuTao('luu', { ...ct, ma: x.ct?.ma, nhom: 'nhan_vat', ten: ten.value, tinh: tinh.value, phong_cach: pc || undefined }, th); })) return;
    chuaLuu = false; await taiKho(); $('#to').close(); const mon = KHO.rieng.find((m) => m.ma === (r?.ma ?? x.ct?.ma)) ?? KHO.rieng.find((m) => !cu.has(m.ma)), t = mon?.ten ?? ten.value; if (mon && x.xong && !x.ct) return setTimeout(() => x.xong(mon));
    bao(`${t} đã vào kho`, mon && !x.ct ? { nut: 'Đưa vào phim', lam: () => { if (!duaVao(mon, 'nhan_vat')) return; dienForm({ ...FORM }, { hoiTruoc: false }); setTimeout(() => bao(`Đã đưa ${t} vào phim`)); } } : {});
  }, { kieu: 'chinh can-mang' }); doiNut();
  const sangMau = () => { $('#to').close(); setTimeout(() => moXuong({ nhom: 'nhan_vat', phong_cach: pc || undefined, xong: x.xong })); };
  moTo({ ten: x.ct ? `Chỉnh ${x.ct.ten}` : 'Tạo nhân vật', rong: true, than: el('div', { class: 'xg', ondragover: (e) => { if ([...e.dataTransfer.types].includes('Files')) e.preventDefault(); }, ondrop: (e) => { e.preventDefault(); e.stopPropagation(); them([...e.dataTransfer.files].filter((f) => f.type.startsWith('image/') || LA_3D.test(f.name) || LA_PDF.test(f.name))); } },
    el('div', { class: 'xg-trai' }, khung, nhac, truong('Tên nhân vật', ten), truong('Tính cách', tinh)),
    el('div', { class: 'xg-phai' }, truong('Bạn muốn nhân vật thế nào', ta), oAnh, tep, oCach, cho, loi, el('div', { class: 'nut-hang' }, nTao, goiPC), el('p', { class: 'mo nho' }, 'Con vật, quái vật, thú xe. Claude nặn, so với ảnh rồi tự sửa nên mất vài phút.'), !x.ct && el('button', { type: 'button', class: 'nut trong-nen', onclick: sangMau }, 'Tạo người hoặc chọn từ mẫu của app'))), chan: [nLuu], khiDong: () => dung?.abort() });
  const chan = (e) => { if (!chuaLuu) return; e.preventDefault(); hoi({ ten: 'Rời đi mà không lưu?', than: el('p', {}, 'Nhân vật vừa tạo chưa vào kho.'), nut: 'Rời đi, không lưu', dong: 'Ở lại', xau: true, lam: () => { chuaLuu = false; $('#to').close(); } }); }; $('#to').addEventListener('cancel', chan); $('#to').dataset.giu = '1';
}
