// Bộ tách giọng hát khỏi nhạc (Spleeter), để nhân vật nhép đúng chỗ có người hát trong bài của người dùng.
// Tải riêng, chỉ khi người dùng đưa bài hát vào và bấm đồng ý. Thiếu thì hat.py vẫn nhép theo cách đoán cũ. Ai đã tự tải UVR trong phần Cover thì hat.py dùng luôn UVR, không hỏi nữa.
import { existsSync, mkdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { BoCongCu, TEP } from './cover_tai.mjs';
import { SaiYeuCau } from './kho.mjs';
import { pythonMoiTruong } from './moi_truong.mjs';

const G = 'sherpa-onnx-spleeter-2stems-fp16/';
const DS = { sherpa: TEP.sherpa, sherpa_loi: TEP.sherpa_loi, uvr: TEP.uvr, spleeter: { url: 'https://github.com/k2-fsa/sherpa-onnx/releases/download/source-separation-models/sherpa-onnx-spleeter-2stems-fp16.tar.bz2', ma: 'd54561979bd2e08a51e7dbd99ac36bb47564e089eefd403636dbca93e811bba2', nang: 35271738, lay: Object.fromEntries(['vocals', 'accompaniment'].map((t) => [`${G}${t}.fp16.onnx`, `mo_hinh/spleeter/${t}.fp16.onnx`])) } };
const PHAN = { spleeter: { ten: 'Nghe giọng trong bài hát', ta: '', tep: ['sherpa', 'sherpa_loi', 'spleeter'] }, uvr: { ten: 'UVR của phần Cover', ta: '', tep: ['sherpa', 'sherpa_loi', 'uvr'], chon_them: 'Chỉ tải trong phần Cover' } };
export const GIAY_PHEP = `BỘ TÁCH GIỌNG HÁT: GHI CÔNG VÀ GIẤY PHÉP

Spleeter của Deezer: mã nguồn và mô hình 2 phần (giọng, nhạc) do Deezer phát hành theo giấy phép MIT.
  https://github.com/deezer/spleeter
  Hennequin, Khlif, Voituret, Moussallam: "Spleeter: a fast and efficient music source separation tool with pre-trained models", JOSS 2020.
Bản ONNX do dự án sherpa-onnx chuyển đổi (Apache-2.0): https://github.com/k2-fsa/sherpa-onnx
ONNX Runtime của Microsoft, nằm trong sherpa-onnx, MIT: https://github.com/microsoft/onnxruntime

Chỗ còn chưa chắc:
- Deezer huấn luyện mô hình bằng kho nhạc riêng của họ và không công bố danh sách bài. Giấy phép MIT là của Deezer cho mô hình, không nói gì về các bài nhạc đó.
- Gói ONNX của sherpa-onnx không kèm tờ giấy phép riêng cho mô hình; app dựa vào giấy phép MIT của bản gốc.
- Tách giọng không cho thêm quyền gì với bài hát. Bài của người khác thì vẫn phải được phép mới dùng trong video.
App chỉ dùng bộ này để biết chỗ nào có người hát. Tiếng trong phim vẫn là bài gốc của bạn, không phải tiếng đã tách.
`;

export class TachGiong {
  constructor({ bo = new BoCongCu({ ds: DS, phan: PHAN }), ban = () => false } = {}) { this.bo = bo; this.ban = ban; }
  co() { const so = this.bo.so(); return this.bo.coPhan('spleeter', so) || this.bo.coPhan('uvr', so); }
  /** Cho trang: {co, dung_duoc, trang_thai: co | chua | dang | loi, byte, da_tai, buoc, loi}. byte: còn phải tải bao nhiêu, đã trừ phần dùng chung với Cover. */
  xem() {
    const b = this.bo, d = b.dang, so = b.so(), con = PHAN.spleeter.tep.filter((t) => !b.coTep(t, so)).reduce((n, t) => { const x = b.ds[t]; return n + ((x[b.he] ?? x).nang ?? 0); }, 0);
    return { co: this.co(), dung_duoc: !!b.he && (!!b.ds.thu || existsSync(pythonMoiTruong())), trang_thai: d ? 'dang' : this.co() ? 'co' : b.loi ? 'loi' : 'chua', byte: d ? d.tong : con, da_tai: d ? d.da : 0, buoc: d?.buoc ?? null, loi: d ? null : b.loi?.replace('bộ công cụ Cover', 'bộ nghe giọng hát') ?? null };
  }
  /** Bắt đầu tải ngầm, chỉ gọi khi người dùng đã bấm đồng ý. */
  tai() {
    if (this.co() || this.bo.dang) return this.xem();
    if (this.ban()) throw new SaiYeuCau('App đang tải bộ công cụ Cover. Chờ tải xong rồi bấm lại.');
    const p = this.bo.tai(['spleeter']); mkdirSync(this.bo.goc, { recursive: true }); writeFileSync(path.join(this.bo.goc, 'GIAY_PHEP_TACH_GIONG.txt'), GIAY_PHEP); p?.catch?.(() => {}); return this.xem();
  }
  dung() { this.bo.dung(); return this.xem(); }
}
