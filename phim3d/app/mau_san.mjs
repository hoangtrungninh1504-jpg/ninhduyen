// app/mau_san.mjs: nhân vật và bối cảnh mẫu, gọi thẳng trong cảnh bằng mã mau_... Công thức nằm trong nguon/tuy_chon_nv.json, tuy_chon_bc.json.
import { readFileSync } from 'node:fs';

/** Mã -> { ma, nhom, loai, ten, tinh, gia_tri }, cùng dạng với món tự tạo. */
export const MAU = new Map();
for (const [nhom, tep] of [['nhan_vat', 'tuy_chon_nv.json'], ['boi_canh', 'tuy_chon_bc.json']]) {
  const bang = JSON.parse(readFileSync(new URL(`../nguon/${tep}`, import.meta.url), 'utf8'));
  for (const [loai, l] of Object.entries(bang.loai)) for (const { ma, ten, tinh, gia_tri } of l.mau_san) MAU.set(ma, { ma, nhom, loai, ten, tinh, gia_tri });
}
/** Diễn viên có tay chân (người, thú đi bằng chân, robot, đồ vật sống). Bảng do nguon/kho_nv.py ghi ra; cảnh gọi bằng p.dien_vien. */
export const BANG_DV = JSON.parse(readFileSync(new URL('../nguon/tuy_chon_dv.json', import.meta.url), 'utf8'));
for (const [loai, l] of Object.entries(BANG_DV.loai)) for (const { ma, ten, tinh, gia_tri } of l.mau_san) MAU.set(ma, { ma, nhom: 'nhan_vat', loai, ten, tinh, gia_tri });
export const laLoaiDV = (loai) => Object.hasOwn(BANG_DV.loai, loai ?? '');

/** Mẫu mà cảnh thật sự gọi tới. App chép công thức vào phim, để sau này đổi mẫu thì phim cũ không đổi theo. */
export const mauTrongCanh = (chu) => Object.fromEntries([...new Set(String(chu).match(/(?<=['"])mau_[a-z0-9_]+(?=['"])/g))].filter((m) => MAU.has(m)).map((m) => [m, MAU.get(m)]));

/** Danh sách mẫu trong lời nhắc: chỉ kê nhóm mà người dùng để Claude chọn, bỏ những mẫu đang ẩn. */
export function nhacMau({ boi_canh, nhan_vat, an }) {
  const kiem = (nhom, dau, ghi) => { const ds = [...MAU.values()].filter((c) => c.nhom === nhom && !laLoaiDV(c.loai) && !an.has(c.ma)); return ds.length ? [`${dau}\n${ds.map((c) => `- '${c.ma}' ${c.ten} (${ghi(c)}): ${c.tinh}`).join('\n')}`] : []; };
  const ra = [
    ...(boi_canh ? kiem('boi_canh', "Bối cảnh mẫu, dùng Phim('mã', ...) hoặc Doan('mã', ...). Đường, làn, địa danh y như nơi ghi trong ngoặc:", (c) => c.loai) : []),
    ...(nhan_vat ? kiem('nhan_vat', "Nhân vật mẫu, dùng p.them('mã', ...). Cỡ và cách quay y như nhân vật ghi trong ngoặc:", (c) => (c.loai === 'thu' ? 'ho' : c.gia_tri.kieu)) : []),
  ];
  return ra.length ? `\nMẪU CÓ SẴN\n${ra.join('\n')}\nCâu chuyện nhắc loài vật, mùa, giờ, dịp lễ nào có ở trên thì dùng đúng mẫu đó. Món riêng của người dùng trùng tên thì ưu tiên món riêng.\n` : '';
}
