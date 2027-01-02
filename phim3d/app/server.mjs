// Máy chủ của app: chỉ nghe trên máy này, không gửi dữ liệu đi đâu.
import http from 'node:http';
import { spawn } from 'node:child_process';
import { pipeline } from 'node:stream';
import { createHash } from 'node:crypto';
import { createReadStream, existsSync, readFileSync, statSync } from 'node:fs';
import path from 'node:path';
import { APP, LUONG, MOI_TRUONG, PHIM3D, caiDat, datKieuVe, datSoLuong, gioBuoc, kiemTra, mayNhanh, moCuaSoClaude, pythonMoiTruong, soLuong, taiGiongAnh } from './moi_truong.mjs';
import { luongTheoRam } from './phim_song.mjs';
import { MAU } from './mau_san.mjs';
import { AN, BOI_CANH, CHAT_LUONG, CHUYEN_CANH, DAI, HIEU_UNG, KIEU_QUAY, MODEL, NHIEU_BOI_CANH, NHIEU_NHAT, SaiYeuCau, THU, TI_LE, XE, amGoiTen, gioiHan, noiAnh } from './kho.mjs';
import { layLogo, luuLogo, tepLogo, xoaLogo } from './hau_ky.mjs';
import { HangDoi } from './viec.mjs';
import { tepBanDau } from './ban_dau.mjs';
import { laHetDia, nhacNho } from './ve_nhanh.mjs';
import { BANG, TU_TAO, Xuong } from './tu_tao.mjs';
import { KHO_AM, KhoAm, NANG_NHAT, docCongThucAm, docWav, kiemGiong } from './am_thanh.mjs';
import { ThuVien, tenTai } from './thu_vien.mjs';
import { TroApp, congDaDung, deHieu } from './tro_app.mjs';
import { DemCuaSo, canhVang, dongCuaSo, moCuaSo } from './cua_so.mjs';
import { gioThuc } from './gio_thuc.mjs';
import { chayThang } from './mo_app.mjs';
import { dungConSot } from './con_sot.mjs';
import { batCanh } from './canh_con.mjs';
import { docPhienBan, tepHoTro } from './ho_tro.mjs';
import { docDangMo, ghiDaNap, ghiDangMo, giuCho } from './mot_app.mjs';
import { lamNong, taoNhuong } from './nap_dan.mjs';
import { batLoiLa, moNhatKy } from './nhat_ky.mjs';
import { donKhungHuy, trongGB } from './o_dia.mjs';
import { Cover, KHO_COVER, NANG_NHAT as NANG_NHAT_CV } from './cover.mjs';
import { TachGiong } from './tach_giong.mjs';
import { Card } from './card.mjs';
import { KHOA } from './khoa_nang.mjs';
import { KHO_TN, KhoTaiNguyen, nganAmThanh, NANG_NHAT as NANG_NHAT_TN } from './kho_tai_nguyen.mjs';
import { tepDoSan } from './do_san.mjs';

const CONG = 4173, SO_CONG = 20;
const DAU = createHash('sha256').update(PHIM3D).digest('hex').slice(0, 16); // nhận ra chính app này đang mở sẵn
const WEB = path.join(APP, 'web');
const TINH = { '/': ['index.html', 'text/html'], '/logo.png': ['logo.png', 'image/png'], '/favicon.ico': ['logo.png', 'image/png'] };
/** Tệp của giao diện: chỉ tên phẳng trong ba thư mục, không bao giờ ghép đường dẫn người gửi. */
export function tepWeb(url) {
  const m = /^\/(css|js|hinh)\/([a-z0-9_-]+\.(css|js|webp|jpg))$/.exec(url);
  return m && [path.join(WEB, m[1], m[2]), { css: 'text/css; charset=utf-8', js: 'text/javascript; charset=utf-8', webp: 'image/webp', jpg: 'image/jpeg' }[m[3]]];
}
const AN_TOAN = {
  'x-content-type-options': 'nosniff', 'referrer-policy': 'no-referrer', 'x-frame-options': 'DENY', 'cross-origin-resource-policy': 'same-origin',
  'content-security-policy': "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; media-src 'self' blob:; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
};

/** Chặn trang web lạ trỏ tên miền về máy này (Host) hoặc ra lệnh cho app qua trình duyệt (Origin). */
export function duocPhep(h, cong) {
  const host = [`127.0.0.1:${cong}`, `localhost:${cong}`];
  if (!host.includes(h.host)) return false;
  if (h.origin !== undefined && h.origin !== `http://${h.host}`) return false;
  return !['cross-site', 'same-site'].includes(h['sec-fetch-site']);
}

const tenTep = (s) => s.replace(/[\\/:*?"<>|\u0000-\u001f]/g, ' ').replace(/[. ]+$/, '').slice(0, 100).toWellFormed();
/** Tên tệp tải về có dấu tiếng Việt; trình duyệt cũ dùng tên không dấu. */
const taiVe = (ten, phu) => `attachment; filename="${phu}"; filename*=UTF-8''${encodeURIComponent(ten).replace(/['()*]/g, (c) => `%${c.charCodeAt(0).toString(16).toUpperCase()}`)}`;

const taoKhoTn = (xuong, am, don) => new KhoTaiNguyen({ xuong, don }).cam(nganAmThanh(am, { docCongThucAm, docWav }));

export function taoServer({ hang = new HangDoi(), xuong = new Xuong(), am = new KhoAm(), kho = taoKhoTn(xuong, am), xemGiong = kiemGiong, xemMoiTruong = kiemTra, cai = caiDat, caiAnh = taiGiongAnh, moClaude = moCuaSoClaude, thuLai = () => mayNhanh({ lai: true }), moThuMuc, may, dem, don = true, cover: coverSan, tachGiong: tachSan } = {}) { // don: false thì người gọi tự dọn thùng rác sau
  const cover = coverSan ?? new Cover({ hang, am, coGiong: () => giong?.co !== false }), tachGiong = tachSan ?? new TachGiong({ ban: () => !!cover.cc?.dang });
  const thuVien = new ThuVien(hang, { mo: moThuMuc, don });
  const caiVao = { chay: false, tien_do: null, loi: null };
  let mt = null, mtDang = null, dangThu = 0, giong = null, giongDang = null;
  const hoiGiong = () => (giongDang ??= xemGiong().catch((e) => { console.error('Kiểm tra giọng đọc lỗi:', e); return { co: false, ly_do: 'Không kiểm tra được giọng đọc. Mở mục Cài đặt rồi bấm Kiểm tra lại.' }; }).then((g) => { giong = g; }).finally(() => { giongDang = null; }));
  const kiem = () => (mtDang ??= Promise.all([xemMoiTruong(), hoiGiong()]).then(([r]) => r).then((r) => (mt = r), (e) => { console.error('Kiểm tra máy lỗi:', e); mt = { muc: [], san: false, loi: 'Không kiểm tra được máy. Đóng app rồi mở lại.' }; }).finally(() => { mtDang = null; }));

  const srv = (may ?? http.createServer()).on('request', async (req, res) => {
    const gui = (ma, kieu, than, them = {}) => { res.writeHead(ma, { ...AN_TOAN, 'content-type': /^(text|application\/json)/.test(kieu) ? `${kieu}; charset=utf-8` : kieu, 'cache-control': 'no-store', ...them }); res.end(req.method === 'HEAD' ? undefined : than); };
    const json = (x, ma = 200) => gui(ma, 'application/json', JSON.stringify(deHieu(x) ?? { ok: true }));
    const tep = (f, kieu, them = {}) => {
      if (!f || !existsSync(f)) return json({ loi: 'Không tìm thấy' }, 404);
      const tt = statSync(f), dai = tt.size, m = /^bytes=(\d*)-(\d*)$/.exec(req.headers.range ?? '');
      let a = 0, b = dai - 1, ma = 200; const h = { 'accept-ranges': 'bytes', ...them };
      if (!kieu.startsWith('video/')) { h.etag = `"${dai.toString(36)}-${Math.round(tt.mtimeMs).toString(36)}"`; if (req.headers['if-none-match'] === h.etag) { res.writeHead(304, { ...AN_TOAN, 'cache-control': 'no-cache', etag: h.etag }); return res.end(); } }
      if (m && (m[1] || m[2])) {
        if (m[1]) { a = +m[1]; if (m[2]) b = Math.min(b, +m[2]); } else a = Math.max(0, dai - +m[2]);
        if (a > b) return gui(416, 'text/plain', '', { 'content-range': `bytes */${dai}` });
        ma = 206; h['content-range'] = `bytes ${a}-${b}/${dai}`;
      }
      res.writeHead(ma, { ...AN_TOAN, 'cache-control': 'no-cache', 'content-type': kieu, 'content-length': b - a + 1, ...h });
      if (req.method === 'HEAD' || dai === 0) return res.end();
      pipeline(createReadStream(f, { start: a, end: b }), res, () => {}); // trình duyệt ngắt giữa chừng thì đóng tệp ngay, để Windows còn thay được phim
    };
    try {
      if (!duocPhep(req.headers, srv.address()?.port)) return json({ loi: 'Từ chối' }, 403);
      const url = req.url.split('?')[0], xem = req.method === 'GET' || req.method === 'HEAD';
      let m;
      // Đường dẫn chỉ khớp theo mẫu chữ và số, không bao giờ ghép nguyên đường dẫn của người gửi vào ổ đĩa.
      if (xem) {
        if (Object.hasOwn(TINH, url)) return tep(path.join(WEB, TINH[url][0]), TINH[url][1].startsWith('text') ? `${TINH[url][1]}; charset=utf-8` : TINH[url][1]);
        if ((m = tepWeb(url))) return tep(...m);
        if ((m = /^\/phong\/([a-z0-9-]+)\.woff2$/.exec(url))) return tep(path.join(WEB, 'phong', `${m[1]}.woff2`), 'font/woff2');
        if ((m = /^\/anh\/([a-z_]+|(?:rung|pho)_1)\.png$/.exec(url)) && (Object.hasOwn(THU, m[1]) || Object.hasOwn(XE, m[1]) || m[1].endsWith('_1'))) return tep(path.join(PHIM3D, 'anh', `${m[1]}.png`), 'image/png');
        if ((m = /^\/anh-rieng\/((?:nv|bc)_[a-z0-9]{6})\.png$/.exec(url))) return tep(xuong.d(m[1], 'anh.png'), 'image/png');
        if ((m = /^\/anh-rieng\/(nv_[a-z0-9]{6})\.trong\.png$/.exec(url))) return tep(xuong.d(m[1], 'anh_trong.png'), 'image/png');
        if ((m = /^\/do-san\/(dv_[a-z0-9]{6})\.webp$/.exec(url))) return tep(tepDoSan(m[1], 'webp'), 'image/webp');
        if ((m = /^\/anh-thu\/([a-f0-9]{24})\.png$/.exec(url))) return tep(xuong.tepThu(m[1]), 'image/png');
        if ((m = /^\/am\/(am_[a-z0-9]{6})\.wav$/.exec(url))) return tep(am.d(am.lay(m[1]).ma, 'am.wav'), 'audio/wav');
        if ((m = /^\/am-thu\/([a-f0-9]{24})\.wav$/.exec(url))) return tep(am.tepThu(m[1]), 'audio/wav');
        if ((m = /^\/anh-(tn|rac)\/([a-z]{2,8}(?:_[a-z0-9]{6})?)\.png$/.exec(url))) return tep(m[1] === 'tn' ? kho.anh(m[2]) : kho.anhRac(m[2]), 'image/png');
        if (url === '/api/kho-tn') return json(kho.tomTat());
        if ((m = /^\/api\/kho-tn\/(dv_[a-z0-9]{6})\/luoi$/.exec(url))) return tep(kho.luoi(m[1]), 'application/octet-stream');
        if ((m = /^\/api\/kho-tn\/goi\/([a-f0-9]{24})\.ntv$/.exec(url))) { const g = kho.goi(m[1]); return tep(g?.tep, 'application/octet-stream', g ? { 'content-disposition': taiVe(tenTep(g.ten), 'kho.ntv') } : {}); }
        if (url === '/logo-rieng.png') return tep(tepLogo(), 'image/png');
        if (/^\/api\/cover(?:\/|$)/.test(url) && cover.xemDuong(url, { json, tep, taiVe })) return;
        if (await tro.xem(url, res, json)) return;
        if (url === '/api/tach-giong') return json(tachGiong.xem());
        if (url === '/api/card') return json(await card.xem());
        if (url === '/api/song') return json({ app: 'ntv-render-video-game', dau: DAU });
        if (url === '/api/kho') {
          const co = (o) => Object.entries(o).map(([ma, x]) => ({ ma, ...x, an: AN.has(ma), anh: existsSync(path.join(PHIM3D, 'anh', `${ma}.png`)) }));
          return json({ thu: co(THU), xe: co(XE), boi_canh: BOI_CANH, nhieu_boi_canh: NHIEU_BOI_CANH, chuyen_canh: Object.fromEntries(Object.entries(CHUYEN_CANH).map(([k, x]) => [k, x.ten])), chat_luong: Object.fromEntries(Object.entries(CHAT_LUONG).map(([m, c]) => [m, { ...c, nhac_nho: nhacNho(c.rong, c.cao, c.ten) ?? undefined }])), hieu_ung: HIEU_UNG, model: MODEL, ti_le: TI_LE, kieu_quay: Object.fromEntries(Object.entries(KIEU_QUAY).map(([m, k]) => [m, { ten: k.ten }])), logo: layLogo(), dai: DAI, gioi_han: { ngan: gioiHan(DAI.canh), dai: gioiHan(DAI.canh + 1) }, nhieu_nhat: NHIEU_NHAT, bang: BANG, mau: [...MAU.values()].map((c) => ({ ...c, an: AN.has(c.ma) })), rieng: xuong.danhSach(), phong_cach: xuong.dsPhongCach(), xep: xuong.xep, am: am.tomTat(), an: [...AN], mo_thu_muc: true, phien_ban: docPhienBan() });
        }
        if (url === '/api/thu-vien') return json({ ...await thuVien.tongQuan(), phien_ban: hang.phienThuVien(), viec: hang.danhSach((v) => v.trang_thai === 'xong') });
        if (url === '/api/ho-tro') { const t = await tepHoTro({ hang, xuong, moiTruong: mt, cai: caiVao }); return gui(200, 'text/plain', t.than, { 'content-disposition': `attachment; filename="${t.ten}"` }); }
        if (url === '/api/trang-thai') { if (!mt) kiem(); const nhe = /[?&]nhe=1\b/.test(req.url); return json({ viec: hang.danhSach(nhe ? (v) => v.trang_thai !== 'xong' : undefined), thu_vien: hang.phienThuVien(), trong_gb: trongGB(hang.goc), nhap_net: hang.nhapNet(), dang_ghep: Object.fromEntries(hang.tienGhep ?? []), dang_xoa: hang.tienXoa ?? null, cho_nang: KHOA.dsCho(), nan: xuong.buocNan ?? null, so_luong: { chon: soLuong(), may: KHOA.chung ? luongTheoRam(KHOA.gb) : 1, gb: Math.round(KHOA.gb) }, dang_chep: Object.fromEntries([...hang.dangChep ?? []].filter(([, x]) => !['ve', 'tra'].includes(x.khoa)).map(([k, x]) => [k, x.phan])), moi_truong: mt, dang_kiem: !!mtDang || dangThu > 0, cai: caiVao, giong }); }
        if ((m = /^\/api\/viec\/([a-z0-9]{6,40})\/(kich-ban|phim|tai|bia|tai-bia|phan-canh|dan-y|srt)$/.exec(url))) {
          if (m[2] === 'phan-canh') return json(hang.phanCanh(m[1]));
          const v = hang.lay(m[1]);
          if (m[2] === 'dan-y') return json(await hang.danY(v.id));
          if (m[2] === 'kich-ban') return json(await hang.kichBan(v.id));
          if (m[2] === 'bia') return tep(hang.bia(v.id), 'image/png');
          if (v.trang_thai !== 'xong') return json({ loi: 'Phim chưa xong' }, 404);
          const ten = tenTai(v), kem = (duoi) => ({ 'content-disposition': taiVe(ten.replace(/mp4$/, duoi), `phim.${duoi}`) });
          if (m[2] === 'srt') return tep(hang.d(v.id, 'phim.srt'), 'application/x-subrip', kem('srt'));
          if (m[2] === 'tai-bia') return tep(hang.bia(v.id), 'image/png', kem('png'));
          return tep(hang.d(v.id, 'phim.mp4'), 'video/mp4', m[2] === 'tai' ? kem('mp4') : {});
        }
        if ((m = /^\/api\/viec\/([a-z0-9]{6,40})\/xem-nay$/.exec(url))) { const x = hang.xemNay(hang.lay(m[1]), true); return x ? gui(200, 'image/png', x.than) : json({ loi: 'Chưa có ảnh xem thử' }, 404); } // chỉ đúng tệp xem_dai.png của phim đang viết
        if ((m = /^\/api\/viec\/([a-z0-9]{6,40})\/ban-dau$/.exec(url))) { const v = hang.lay(m[1]), f = ['claude', 'render'].includes(v.trang_thai) ? tepBanDau(hang, v) : null; return f ? tep(f, 'video/mp4') : json({ loi: 'Bản xem trước chưa vẽ xong. Chờ thêm một chút.' }, 404); } // chỉ đúng bản xem trước của phim đang làm
        if ((m = /^\/api\/viec\/([a-z0-9]{6,40})\/khung-nay$/.exec(url))) { const a = hang.anhNay; return a?.id !== hang.lay(m[1]).id ? json({ loi: 'Không tìm thấy' }, 404) : a.tep ? tep(a.tep, 'image/png') : gui(200, 'image/png', a.than); }
        if ((m = /^\/api\/viec\/([a-z0-9]{6,40})\/cu\/(\d\d)$/.exec(url))) { const f = hang.tepCu(m[1], m[2]); return tep(f, f.endsWith('jpg') ? 'image/jpeg' : 'image/png'); }
        return json({ loi: 'Không tìm thấy' }, 404);
      }
      if (req.method !== 'POST') return json({ loi: 'Không hỗ trợ' }, 405);
      if (url === '/api/am-thanh/nhap') {
        // Loại này cũng bắt trình duyệt hỏi phép trước nếu lệnh đến từ trang web khác.
        if (!/^application\/octet-stream\b/.test(req.headers['content-type'] ?? '')) return json({ loi: 'Cần dữ liệu tệp' }, 415);
        if (+req.headers['content-length'] > NANG_NHAT) { json({ loi: 'Tệp này nặng hơn 100 MB. Cắt ngắn hoặc lưu thành MP3 rồi thêm lại.' }, 413); return void req.destroy(); }
        let ten = ''; try { ten = decodeURIComponent(String(req.headers['x-ten'] ?? '').slice(0, 2000)); } catch { /* tên hỏng: app tự đặt tên */ }
        const a = new AbortController(); res.on('close', () => { if (!res.writableEnded) a.abort(); });
        try { return json(await am.nhap(req, { ten, loai: req.headers['x-loai'] || undefined, tinHieu: a.signal }), 201); } catch (e) { req.unpipe?.(); if (!req.complete) res.once('finish', () => req.destroy()); throw e; }
      }
      if (url === '/api/tu-tao/mo-hinh') { // tệp 3D để tạo nhân vật
        if (!/^application\/octet-stream\b/.test(req.headers['content-type'] ?? '')) return json({ loi: 'Cần dữ liệu tệp' }, 415);
        if (+req.headers['content-length'] > NANG_NHAT_TN) { json({ loi: 'Tệp này nặng hơn 200 MB. Hãy dùng bản nhẹ hơn.' }, 413); return void req.destroy(); }
        let ten = ''; try { ten = decodeURIComponent(String(req.headers['x-ten-tep'] ?? '').slice(0, 2000)); } catch { /* tên hỏng: app báo chưa nhận loại tệp */ }
        const a = new AbortController(); res.on('close', () => { if (!res.writableEnded) a.abort(); }); try { return json(await kho.nhapMau(req, xuong, { ten, tinHieu: a.signal }), 201); } catch (e) { if (!req.complete) res.once('finish', () => req.destroy()); throw e; }
      }
      if (url === '/api/kho-tn/nhap') {
        // Loại này cũng bắt trình duyệt hỏi phép trước nếu lệnh đến từ trang web khác.
        if (!/^application\/octet-stream\b/.test(req.headers['content-type'] ?? '')) return json({ loi: 'Cần dữ liệu tệp' }, 415);
        if (+req.headers['content-length'] > NANG_NHAT_TN) { json({ loi: 'Tệp này nặng hơn 200 MB. Hãy dùng bản nhẹ hơn.' }, 413); return void req.destroy(); }
        let ten = ''; try { ten = decodeURIComponent(String(req.headers['x-ten-tep'] ?? '').slice(0, 2000)); } catch { /* tên hỏng: app báo chưa nhận loại tệp */ }
        const a = new AbortController(); res.on('close', () => { if (!res.writableEnded) a.abort(); });
        try { const vt = String(req.headers['x-van-them'] ?? ''), vanThem = /^\d{1,3}(,\d{1,3}){0,99}$/.test(vt) ? vt.split(',').map(Number) : false; return json(await kho.nhap(req, { ten, tinHieu: a.signal, vanThem }), 201); } catch (e) { if (!req.complete) res.once('finish', () => req.destroy()); throw e; }
      }
      if (url === '/api/cover/nap') {
        if (!/^application\/octet-stream\b/.test(req.headers['content-type'] ?? '')) return json({ loi: 'Cần dữ liệu tệp' }, 415);
        if (+req.headers['content-length'] > NANG_NHAT_CV) { json({ loi: 'Video này nặng hơn 16 GB. Cắt ngắn hoặc giảm độ nét rồi thêm lại.' }, 413); return void req.destroy(); }
        let ten = ''; try { ten = decodeURIComponent(String(req.headers['x-ten-tep'] ?? '').slice(0, 2000)); } catch { /* tên hỏng: app tự đặt tên */ }
        const a = new AbortController(); res.on('close', () => { if (!res.writableEnded) a.abort(); });
        try { return json({ ma: (await cover.nhap(req, { ten, tinHieu: a.signal })).ma }, 201); } catch (e) { if (!req.complete) res.once('finish', () => req.destroy()); throw e; }
      }
      // Bắt buộc JSON: trang web khác không gửi được loại này nếu app không cho phép.
      if (!/^application\/json\b/.test(req.headers['content-type'] ?? '')) return json({ loi: 'Cần JSON' }, 415);
      const max = url === '/api/viec' ? 40e6 : url === '/api/logo' ? 6e6 : url === '/api/tu-tao/theo-anh' ? 90e6 : url.startsWith('/api/tu-tao/') ? 300e3 : url.startsWith('/api/am-thanh/') ? 100e3 : url.startsWith('/api/thu-vien/') || url.startsWith('/api/cover/') ? 1e6 : 20e3, khuc = []; let n = 0;
      for await (const c of req) { if ((n += c.length) > max) { json({ loi: url === '/api/logo' ? 'Ảnh logo quá lớn' : url === '/api/viec' ? 'Tệp giọng nói quá lớn' : 'Gửi quá nhiều dữ liệu một lần' }, 413); return void req.destroy(); } khuc.push(c); }
      let d; try { d = JSON.parse(Buffer.concat(khuc).toString('utf8') || '{}'); } catch { return json({ loi: 'JSON không hợp lệ' }, 400); }
      if (d === null || typeof d !== 'object') return json({ loi: 'JSON không hợp lệ' }, 400);
      if (await tro.lam(url, d ?? {}, json)) return;
      if (await card.lam(url, d ?? {}, json)) return;
      if (url === '/api/cover/cong-cu/tai' && tachGiong.bo.dang) throw new SaiYeuCau('App đang tải bộ nghe giọng hát. Chờ tải xong rồi bấm lại.'); // hai bên dùng chung một thư mục
      if (url === '/api/tach-giong/tai') return json(tachGiong.tai());
      if (url === '/api/tach-giong/dung') return json(tachGiong.dung());
      const tatGiong = (v) => { if (d?.am_thanh && typeof d.am_thanh === 'object' && (noiAnh(d) || (d.am_thanh.ngon_ngu === undefined && noiAnh(v)) ? giong?.anh?.co === false : giong?.co === false)) d.am_thanh.giong = false; }; // máy không đọc được thì không hứa với Claude là có tiếng nói
      if (url === '/api/viec') { tatGiong(); return json({ id: (await hang.tao(d)).id }, 201); }
      if (url === '/api/logo') { if (d.xoa === true) { xoaLogo(); return json(null); } return json(await luuLogo(d)); }
      if (url === '/api/am-thanh/goi-ten') { const g = amGoiTen(String(d?.ke ?? '').slice(0, 6000)); return json({ dung: g.dung.map((c) => c.ten), gan: g.gan.map((c) => c.ten), thieu: g.thieu }); }
      if ((m = /^\/api\/am-thanh\/(xem|goi-y|luu)$/.exec(url))) {
        const a = new AbortController(); res.on('close', () => a.abort());
        if (m[1] === 'xem') return json(await am.xem(d, a.signal));
        if (m[1] === 'goi-y') return json(await am.goiY(d, a.signal));
        return json(await am.luu(d, a.signal), 201);
      }
      if ((m = /^\/api\/am-thanh\/(am_[a-z0-9]{6})\/(sua|xoa)$/.exec(url))) { if (m[2] === 'sua') return json(await am.sua(m[1], d)); am.xoa(m[1]); return json(null); }
      if (url === '/api/tu-tao/phong-cach') { if (d?.xoa) { await xuong.xoaPhongCach(d.xoa); return json(null); } if (d?.chuyen) { await xuong.chuyen(d.chuyen, d.vao || null); return json(null); } return json(await xuong.luuPhongCach(d), 201); }
      if ((m = /^\/api\/tu-tao\/(xem|goi-y|theo-anh|luu)$/.exec(url))) {
        const a = new AbortController(); res.on('close', () => a.abort()); // đóng trang thì dừng luôn việc đang chạy
        if (m[1] === 'xem') return json(await xuong.xem(d, a.signal));
        if (m[1] === 'goi-y') return json(await xuong.goiY(d, a.signal));
        if (m[1] === 'theo-anh') return json(await xuong.theoAnh(d, a.signal));
        return json(await xuong.luu(d, a.signal), 201);
      }
      if ((m = /^\/api\/tu-tao\/((?:nv|bc)_[a-z0-9]{6})\/xoa$/.exec(url))) { xuong.lay(m[1]); await kho.xoa({ ma: [m[1]] }); return json(null); }
      if ((m = /^\/api\/kho-tn\/(xoa|khoi-phuc|xoa-han)$/.exec(url))) { await { xoa: () => kho.xoa(d), 'khoi-phuc': () => kho.khoiPhuc(d), 'xoa-han': () => kho.xoaHan(d) }[m[1]](); return json(null); }
      if (url === '/api/kho-tn/xuat') return json(await kho.xuat(d), 201);
      if ((m = /^\/api\/kho-tn\/([a-z]{2,8}(?:_[a-z0-9]{6})?)\/sua$/.exec(url))) { await kho.sua(m[1], d); return json(null); }
      if (url === '/api/kiem-tra') { dangThu++; thuLai().catch(() => {}).then(kiem).finally(() => { dangThu--; }); return json(null, 202); }
      if (url === '/api/kieu-ve') {
        if (!['nhanh', 'ky'].includes(d.kieu)) return json({ loi: 'Kiểu vẽ không hợp lệ' }, 400);
        await datKieuVe(d.kieu); if (mt) mt = { ...mt, kieu_ve: d.kieu }; dangThu++; Promise.resolve(mtDang).then(kiem).finally(() => { dangThu--; }); return json(null); // xem lại máy chạy sau, không bắt nút chờ
      }
      if (url === '/api/so-luong') return await datSoLuong(d?.so) ? json(null) : json({ loi: `Chọn từ ${LUONG.it} đến ${LUONG.nhieu} chương.` }, 400);
      if ((m = /^\/api\/claude\/(cai|dang-nhap)$/.exec(url))) {
        try { await moClaude(m[1]); } catch (e) { return json({ loi: e.message }, 409); }
        return json(null, 202);
      }
      if (url === '/api/cai-dat') {
        if (caiVao.chay) return json({ loi: 'Đang cài rồi' }, 409);
        Object.assign(caiVao, { chay: true, loi: null, tien_do: gioBuoc({ buoc: 'Bắt đầu', phan: null }) });
        (d?.phan === 'giong_anh' ? caiAnh : cai)((t) => { caiVao.tien_do = gioBuoc(t, caiVao.tien_do); }, (t) => { srv.dangCai = t; }).catch((e) => { caiVao.loi = e.message; }).then(kiem).finally(() => { caiVao.chay = false; srv.dangCai = null; });
        return json(null, 202);
      }
      if ((m = /^\/api\/viec\/([a-z0-9]{6,40})\/(huy|giu-ban-dau|lam-lai|doi-ten|xoa|sua|ban-dep|ve|bia|hoan-thien)$/.exec(url))) {
        const [, id, lam] = m;
        if (lam === 've') await hang.ve(id);
        if (lam === 'bia') await hang.datBia(id, d.giay);
        if (lam === 'hoan-thien') await hang.hoanThienLai(id, d);
        if (lam === 'huy') await hang.huy(id);
        if (lam === 'giu-ban-dau') hang.giuBanDau(id);
        if (lam === 'lam-lai') hang.lamLai(id);
        if (lam === 'doi-ten') hang.doiTen(id, d.ten);
        if (lam === 'xoa') await hang.xoa(id);
        if (lam === 'sua') tatGiong(hang.lay(id));
        if (lam === 'sua') return json({ id: (await hang.sua(id, d)).id }, 201); // phim dài: chép xong mới trả lời
        if (lam === 'ban-dep') return json({ id: (await hang.banDep(id, d)).id }, 201);
        return json(null);
      }
      const cv = await cover.lenh(url, d); if (cv) return json(cv.than, cv.ma);
      const tv = await thuVien.lenh(url, d); if (tv) return json(tv.than, tv.ma);
      return json({ loi: 'Không tìm thấy' }, 404);
    } catch (e) {
      if (!(e instanceof SaiYeuCau)) console.error(e);
      if (!res.headersSent) json({ loi: e instanceof SaiYeuCau ? e.message : e?.code === 'ENOSPC' || laHetDia(e?.message) ? 'Ổ đĩa đã đầy. Dọn bớt chỗ trống rồi thử lại.' : 'App gặp lỗi khi xử lý. Xem cửa sổ đen để biết chi tiết.' }, e.ma ?? (e instanceof SaiYeuCau ? 400 : 500));
    }
  });
  srv.hang = hang; srv.xuong = xuong; srv.am = am; srv.kho = kho; srv.thuVien = thuVien; srv.cover = cover; srv.kiemLai = kiem;
  const card = srv.card = new Card({ hang, kiem });
  const tro = srv.tro = new TroApp(srv, { hang, xuong, am, kho, cover, caiVao, kiem, dau: AN_TOAN, dem });
  return srv;
}

const hoiApp = (cong) => new Promise((r) => {
  const q = http.get({ host: '127.0.0.1', port: cong, path: '/api/song', timeout: 1500 }, (s) => { let b = ''; s.on('data', (c) => { if (b.length < 1000) b += c; }).on('close', () => r(false)).on('end', () => { try { r(JSON.parse(b).dau === DAU); } catch { r(false); } }); });
  q.on('error', () => r(false)).on('timeout', () => { r(null); q.destroy(); });
  setTimeout(() => { r(null); q.destroy(); }, 3000).unref(); // chương trình lạ có thể trả lời nhỏ giọt mãi
});
/** App vừa mở có thể đang bận đọc kho phim nên chưa kịp trả lời: hỏi lại, lâu hơn khi biết chắc app này đã giữ cổng đó. */
async function laAppNay(cong) {
  for (let i = 1; ; i++) {
    const x = await hoiApp(cong); if (x !== null) return x;
    const d = docDangMo(), dung = d?.song && d.cong === cong; // app của đúng thư mục này còn sống và giữ cổng này
    if (!dung && i >= 4) return false;
    if (dung && i === 1) console.log('App đang mở sẵn nhưng chưa trả lời, đang chờ...');
    // Đang đọc kho thì ổ đĩa có thể đứng rất lâu ở một tệp, nên chờ vài phút thay vì nửa phút.
    if (dung && i >= (Number(process.env.NTV_CHO_APP) || (d.nap ? 120 : 20))) { console.error('App đang mở sẵn nhưng không trả lời. Đóng cửa sổ đen của app cũ rồi mở lại. Không thấy cửa sổ đó thì khởi động lại máy.'); process.exit(1); } // hai app cùng ghi một kho thì hỏng phim
  }
}

/** Mở cổng trống đầu tiên. Trả về { cong, coSan }: coSan khi app này đã chạy ở cửa sổ khác. */
export async function moCong(srv, tu = CONG) {
  for (let c = tu; c < tu + SO_CONG; c++) {
    const loi = await new Promise((r) => { srv.once('error', r); srv.listen(c, '127.0.0.1', () => { srv.off('error', r); r(null); }); });
    if (!loi) return { cong: c, coSan: false };
    if (loi.code !== 'EADDRINUSE' && loi.code !== 'EACCES') throw loi;
    if (await laAppNay(c)) return { cong: c, coSan: true };
  }
  // Windows có thể giữ riêng cả một dải cổng (Hyper-V, Docker, WSL): để hệ điều hành chọn giúp một cổng trống.
  const loi = await new Promise((r) => { srv.once('error', r); srv.listen(0, '127.0.0.1', () => { srv.off('error', r); r(null); }); });
  if (!loi) return { cong: srv.address().port, coSan: false };
  throw new Error('Không còn cổng trống để mở app.');
}

/** Số cửa sổ của app đang mở sẵn ở tiến trình khác; null khi đó là bản cũ chưa biết đếm. */
const hoiTuXa = (u) => fetch(`${u}/api/mo-app`, { signal: AbortSignal.timeout(2000) }).then((r) => r.json()).catch(() => null);
const demTuXa = (u) => async () => (await hoiTuXa(u))?.cua_so ?? null;
/** Báo cho mo_app.mjs đang chờ ở cửa sổ đen. */
const baoMo = (x) => new Promise((r) => { if (process.connected) process.send(x, () => { if (process.connected) process.disconnect(); r(); }); else r(); });

if (chayThang(import.meta.url)) {
  let daMo = false; moNhatKy(); batLoiLa(() => daMo);
  // Dò app đang mở sẵn trước khi đọc hàng đợi, để hai cửa sổ không cùng làm một việc. Dò được cổng thì giữ luôn, không nhả ra rồi mở lại.
  // Bản đang chạy ẩn có thể ở cổng khác cổng đầu (lúc nó mở, cổng đầu bận), nên hỏi cổng nó ghi lại trước.
  const nap = { xong: 0, tong: 0 }, dem = new DemCuaSo(); // đã đọc mấy phim trên tổng số; cửa sổ nào đang nối, kể cả lúc còn đang đọc
  const guiSom = (s, x, ma = 200, kieu = 'application/json') => { s.writeHead(ma, { ...AN_TOAN, 'content-type': `${kieu}; charset=utf-8`, 'cache-control': 'no-store' }); s.end(kieu === 'application/json' ? JSON.stringify(x) : x); };
  // Trong lúc đọc kho chỉ đưa ra trang Đang mở app và tệp js của nó. Đọc sẵn từ đầu, khỏi phải tranh ổ đĩa với việc đọc kho.
  let daDua = false; const trangMo = Object.fromEntries([['/', 'dang_mo.html', 'text/html'], ['/js/dang_mo.js', 'js/dang_mo.js', 'text/javascript']].flatMap(([u, t, kieu]) => { try { const b = readFileSync(path.join(WEB, t)); return [[u, (q, s) => { daDua = true; guiSom(s, b, 200, kieu); }]]; } catch { return []; } }));
  const tra = { ...trangMo, '/api/cua-so': (q, s) => dem.noi(s, AN_TOAN), '/api/song': (q, s) => guiSom(s, { app: 'ntv-render-video-game', dau: DAU }), '/api/mo-app': (q, s) => guiSom(s, { cua_so: dem.so, dang_tat: false, dang_mo: true, dang_nap: nap }) };
  const tim = async () => {
    const dm = docDangMo(); for (const c of [dm?.song && dm.cong, congDaDung()]) if (c && await laAppNay(c)) return { cong: c, coSan: true };
    const thu = http.createServer(), tha = giuCho(thu, { tra, duoc: (q) => duocPhep(q.headers, thu.address()?.port), tuChoi: (s) => guiSom(s, deHieu({ loi: 'Từ chối' }), 403) }); return { ...await moCong(thu, Number(process.env.NTV_CONG) || CONG), thu, tha };
  };
  let { cong, coSan, thu, tha } = await tim();
  const lai = async () => { await new Promise((r) => setTimeout(r, 250)); ({ cong, coSan, thu, tha } = await tim()); };
  // App đã mở sẵn ở tiến trình khác. Mỗi vòng hỏi nó một câu rồi chọn: nó vừa tắt hoặc chết thì dò lại (có thể tới lượt mình làm app), nó đang mở thì chờ, còn lại thì nhường.
  // Nó bị đứng hẳn thì laAppNay() trong tim() báo người dùng rồi thoát.
  for (let im = 0, tat = 0, cho = false, baoCho = false, het = Date.now() + 600e3; coSan;) {
    const u = `http://127.0.0.1:${cong}`, m = await hoiTuXa(u);
    if (!m && ++im <= 8) { cho = true; await lai(); continue; } if (m) im = 0;
    if (m?.dang_tat && ++tat <= 60) { await lai(); continue; }
    // Bấm đúp hai lần liền: cửa sổ của lần đầu đang lên, hoặc app còn đọc kho phim. Chờ nó thay vì mở thêm cái nữa.
    if (m?.dang_mo) { cho = true; if (!(m.cua_so > 0) && Date.now() < het) { if (!baoCho) console.log('App đang mở sẵn và còn đang đọc kho phim, chờ nó xong...'); baoCho = true; await new Promise((r) => setTimeout(r, 250)); continue; } }
    console.log(`App đang mở sẵn tại ${u}`);
    await baoMo({ u, cua_so: (cho && m?.cua_so > 0) || await moCuaSo(u, demTuXa(u)) }); process.exit(0);
  }
  const u = `http://127.0.0.1:${cong}`;
  if (ghiDangMo(cong)) console.error('Lần trước app bị tắt ngang.');
  const cuaSo = moCuaSo(u, async () => dem.so); // mở ngay: trang Đang mở app hiện trong lúc đọc kho, đọc xong thì tự vào app
  // App chết kiểu nào thì claude, python, ffmpeg do app mở cũng dừng theo; lần trước còn sót thì dọn trước khi làm việc mới.
  const sot = await batCanh({ thuMuc: MOI_TRUONG, python: () => { const p = pythonMoiTruong(); return /^python[\d.]*(\.exe)?$/i.test(path.basename(p)) && existsSync(p) ? p : null; } }); if (sot) console.error(`Đã dừng ${sot} tiến trình còn sót của lần mở trước.`);
  await dungConSot();
  // Đọc từng phần, giữa chừng vẫn trả lời được: kho rất lớn hay ổ rất chậm thì lần mở thứ hai vẫn biết app này còn sống.
  const nhuong = taoNhuong(); await lamNong([TU_TAO, KHO_AM, KHO_TN, path.join(KHO_TN, 'thung_rac'), KHO_COVER]);
  const hang = await new HangDoi({ nap: false }).napDan(nhuong, (xong, tong) => Object.assign(nap, { xong, tong }));
  const xuong = new Xuong(); await nhuong(); const am = new KhoAm(); await nhuong(); const kho = taoKhoTn(xuong, am, false); await nhuong();
  const srv = taoServer({ may: thu, dem, don: false, hang, xuong, am, kho }), lanCu = dem.lan + (dem.so ? 1 : 2); ghiDaNap(cong); srv.tro.dangMo = true; tha(); daMo = true;
  console.log(`\nNTV Render Video Game đang chạy tại ${u}${process.env.NTV_AN ? '' : '\nGiữ cửa sổ này mở. Muốn tắt app thì đóng cửa sổ này, hoặc bấm Tắt app.'}`);
  try { srv.tro.ghiNho({ cong }); } catch (e) { console.error('Không ghi nhớ được cổng:', e.message); }
  srv.hang.keTiep();
  let dangTat = false;
  srv.tat = async () => { if (dangTat) return; dangTat = srv.dangTat = true; srv.dangCai?.huy(); srv.xuong.dung(); srv.am.dung(); srv.tro.banCu.dung(); await Promise.all([srv.card.dungLai(), srv.cover.tat(), srv.hang.tat(), srv.kho.dung(), dongCuaSo()]); process.exit(0); };
  for (const s of ['SIGINT', 'SIGTERM', 'SIGHUP', 'SIGBREAK']) process.on(s, srv.tat);
  await baoMo({ u, cua_so: await cuaSo }); // báo sau khi đọc xong: đọc kho hỏng thì cửa sổ đen còn đó để nói lý do
  if (process.env.NTV_AN) { dem.vang = gioThuc(); canhVang({ dem, ban: () => srv.tro.ban(), tat: srv.tat }); } // không có cửa sổ đen thì phải tự biết lúc tắt
  // Trang Đang mở app chuyển vào app thì có lúc không nối: chờ nó nối lại, kẻo lần mở thứ hai tưởng chưa có cửa sổ.
  for (let i = 0; daDua && i < 50 && dem.lan < lanCu; i++) await new Promise((r) => setTimeout(r, 200));
  srv.tro.dangMo = false;
  // Dọn khung cũ và thùng rác sau cùng, để không tranh ổ đĩa với lúc app vừa hiện ra.
  setTimeout(async () => { try { if (dangTat) return; await donKhungHuy(hang); await srv.thuVien.donRac(); await kho.donRac(); } catch (e) { console.error('Dọn lúc mở app lỗi:', e); } }, Number(process.env.NTV_CHO_DON) || 15000).unref();
}
