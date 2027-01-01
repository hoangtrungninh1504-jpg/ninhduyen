// Bộ công cụ của Cover: tải riêng một lần trong Cài đặt, đứt mạng thì tải tiếp, tệp nào cũng phải đúng SHA-256 ghi ở đây.
import { createHash } from 'node:crypto';
import { createReadStream, existsSync, mkdirSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { open } from 'node:fs/promises';
import path from 'node:path';
import { chay, doiTen } from './tien_trinh.mjs';
import { APP, MOI_TRUONG, envDung, pythonMoiTruong } from './moi_truong.mjs';
import { SaiYeuCau } from './kho.mjs';
import { canTrong } from './o_dia.mjs';

export const KHO_CONG_CU = process.env.NTV_COVER_CONG_CU || path.join(MOI_TRUONG, 'cover');
const HE = process.platform === 'win32' ? 'windows' : process.platform === 'linux' && process.arch === 'x64' ? 'linux' : null;
const PYPI = 'https://files.pythonhosted.org/packages/', SHERPA = 'https://github.com/k2-fsa/sherpa-onnx/releases/download/', MP = 'https://storage.googleapis.com/mediapipe-models/';
const ZV = 'sherpa-onnx-zipformer-vi-int8-2025-04-20/', SP = 'sherpa-onnx-spleeter-2stems-fp16/', W = 'sherpa-onnx-whisper-turbo/', S = 'sherpa-onnx-supertonic-3-tts-int8-2026-05-11/';

/** lay: tệp trong gói nén -> chỗ đặt; '*' là cả gói Python. Không có lay thì tệp tải về đặt thẳng vào dat.
 *  Đừng thay LiteRT bằng gói mediapipe: từ 0.10.35 gói đó gửi thống kê về Google mỗi lần chạy (xem COVER.md). */
export const TEP = {
  sherpa: { windows: { url: `${PYPI}2a/75/c07ceae87b318f2dd462fb43914a4311ec2b050897a3708b603a390b724e/sherpa_onnx-2.0.4-cp313-cp313-win_amd64.whl`, ma: 'b2ebde323122c5fc999fc12c86c928366345821b919055b6b46e5d172fea17c8', nang: 2837009 }, linux: { url: `${PYPI}6a/ca/f4ddeaa7ac802ff2097fa5535149ece68765334f6dc707d8e6373fe7a36e/sherpa_onnx-2.0.4-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.whl`, ma: '95bdde099e4dceb73d8579ee4a3840d0493522434345b80408f12cd1e2137079', nang: 5155286 }, lay: '*', co: 'goi/sherpa_onnx/__init__.py' },
  sherpa_loi: { windows: { url: `${PYPI}17/1c/c257f40d17c228c627961f7d65fbb2aa4397c7393cb6779b99eeb32f9947/sherpa_onnx_core-2.0.4-py3-none-win_amd64.whl`, ma: 'c4ae7a06bedc35b52f1278c2dbddd5d33758ae0573a11357bcf87577c8502574', nang: 18346926 }, linux: { url: `${PYPI}eb/49/72fc824414b42d3f0729f9b6ed7f43c1c506b085b0f927f6217ebcbe6c02/sherpa_onnx_core-2.0.4-py3-none-manylinux2014_x86_64.whl`, ma: '085a997fd0d12f1b0dcc98c72dfeed8127be31d88399fb28122c524cb4585698', nang: 11797675 }, lay: '*' },
  litert: { windows: { url: `${PYPI}41/6e/7f6061a59175adb5473c66e68dfa67a50ec6e554a7b18f46a978fad0a43c/ai_edge_litert-2.5.1-cp313-cp313-win_amd64.whl`, ma: '647a829f5b201d4056ea8b975c587dbfbbc621dc060fb5f40668c81665dcab3c', nang: 19510474 }, linux: { url: `${PYPI}a0/b8/a3e0d6fd9e80f8ffdf3bfc879cac57c86b547cbd485f6023ef25e1923470/ai_edge_litert-2.5.1-cp313-cp313-manylinux_2_27_x86_64.whl`, ma: 'e342ed1246b72c7bf449c8618b2ac01ba8fd4469f0b68afe70f4fd81436b14b1', nang: 20432323 }, lay: '*', co: 'goi/ai_edge_litert/__init__.py' },
  vad: { url: `${SHERPA}asr-models/silero_vad.onnx`, ma: '9e2449e1087496d8d4caba907f23e0bd3f78d91fa552479bb9c23ac09cbb1fd6', nang: 643854, dat: 'mo_hinh/silero_vad.onnx' },
  whisper: { url: `${SHERPA}asr-models/sherpa-onnx-whisper-turbo.tar.bz2`, ma: 'b11acbbcd660b44a8e0df33724feb5aaa709cf65668f2823d59f656312544f22', nang: 563790207, lay: Object.fromEntries(['turbo-encoder.int8.onnx', 'turbo-decoder.int8.onnx', 'turbo-tokens.txt'].map((t) => [W + t, `mo_hinh/whisper/${t}`])) },
  // Chỉ dùng đúng bản 2025-04-20: bản zipformer-vi-30M trên cùng trang lấy từ mô hình cấm kinh doanh (CC BY-NC-ND).
  viet: { url: `${SHERPA}asr-models/sherpa-onnx-zipformer-vi-int8-2025-04-20.tar.bz2`, ma: '48d0fdc9b3515eb9b00c4dfec2883207ee5ebe5c95b1959e7afce87fc3391938', nang: 60181038, lay: { [`${ZV}encoder-epoch-12-avg-8.int8.onnx`]: 'mo_hinh/viet/encoder.onnx', [`${ZV}decoder-epoch-12-avg-8.onnx`]: 'mo_hinh/viet/decoder.onnx', [`${ZV}joiner-epoch-12-avg-8.int8.onnx`]: 'mo_hinh/viet/joiner.onnx', [`${ZV}tokens.txt`]: 'mo_hinh/viet/tokens.txt' } },
  loc_nhac: { url: `${SHERPA}source-separation-models/sherpa-onnx-spleeter-2stems-fp16.tar.bz2`, ma: 'd54561979bd2e08a51e7dbd99ac36bb47564e089eefd403636dbca93e811bba2', nang: 35271738, lay: Object.fromEntries(['vocals.fp16.onnx', 'accompaniment.fp16.onnx'].map((t) => [SP + t, `mo_hinh/tach/${t}`])) },
  loai_tieng: { url: `${SHERPA}audio-tagging-models/sherpa-onnx-ced-mini-audio-tagging-2024-04-19.tar.bz2`, ma: 'bec8bfa0af2c20ec3a9e7c6dd6c92d0fb6e96d6b25370ebe7a48e7283a60a02c', nang: 47658399, lay: Object.fromEntries(['model.int8.onnx', 'class_labels_indices.csv'].map((t) => [`sherpa-onnx-ced-mini-audio-tagging-2024-04-19/${t}`, `mo_hinh/loai/${t}`])) },
  uvr: { url: `${SHERPA}source-separation-models/UVR-MDX-NET-Inst_HQ_4.onnx`, ma: 'af6de857b80f3ea7c4fd7b0380e7138f5ecf91da3e5f140c463b5aa6d927636f', nang: 59074650, dat: 'mo_hinh/uvr_hq4.onnx' },
  supertonic: { url: `${SHERPA}tts-models/sherpa-onnx-supertonic-3-tts-int8-2026-05-11.tar.bz2`, ma: '82fa96f91c4ef8abaae3a14a3f4153facf88bed821d1f7331cec2700f432c427', nang: 128774318, lay: Object.fromEntries(['duration_predictor.int8.onnx', 'text_encoder.int8.onnx', 'vector_estimator.int8.onnx', 'vocoder.int8.onnx', 'tts.json', 'unicode_indexer.bin', 'voice.bin', 'LICENSE'].map((t) => [S + t, `mo_hinh/supertonic/${t}`])) },
  nguoi: { url: `${MP}object_detector/efficientdet_lite2/float32/1/efficientdet_lite2.tflite`, ma: 'ad2abbf2b4e10585e15176fd7b5ef03c28dda959ae26fc142549fdd1814db91d', nang: 23096891, dat: 'mo_hinh/efficientdet_lite2.tflite' },
  than: { url: `${MP}pose_landmarker/pose_landmarker_heavy/float16/1/pose_landmarker_heavy.task`, ma: '64437af838a65d18e5ba7a0d39b465540069bc8aae8308de3e318aad31fcbc7b', nang: 30664242, dat: 'mo_hinh/pose_landmarker_heavy.task' },
  tay: { url: `${MP}hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task`, ma: 'fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1', nang: 7819105, dat: 'mo_hinh/hand_landmarker.task' },
  mat: { url: `${MP}face_landmarker/face_landmarker/float16/1/face_landmarker.task`, ma: '64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff', nang: 3758596, dat: 'mo_hinh/face_landmarker.task' },
};
export const PHAN = {
  nghe: { ten: 'Nghe lời trong video', ta: 'Chép lời thành chữ có mốc giây, gần 100 thứ tiếng', tep: ['sherpa', 'sherpa_loi', 'vad', 'whisper'] },
  // Để riêng, đừng gộp vào nghe: máy đã tải nghe từ bản trước vẫn nghe được trong lúc chưa tải phần này.
  nghe_ro: { ten: 'Nghe rõ hơn', ta: 'Tiếng Việt đúng chữ hơn, lọc nhạc nền to, không nhầm tiếng động thành lời', tep: ['sherpa', 'sherpa_loi', 'viet', 'loc_nhac', 'loai_tieng'] },
  tach: { ten: 'Tách giọng khỏi nhạc', ta: 'Để nghe lời rõ hơn và dùng lại nhạc trong video của bạn', chon_them: 'Không bắt buộc, không có thì cover vẫn chạy trọn. Mô hình này (UVR) được tác giả cho dùng kèm ghi công, nhưng không có giấy phép riêng cho tệp mô hình. Bạn đồng ý thì tải.', tep: ['sherpa', 'sherpa_loi', 'uvr'] },
  doc: { ten: 'Giọng đọc 31 thứ tiếng', ta: 'Nhân vật nói đúng thứ tiếng của video mẫu', tep: ['sherpa', 'sherpa_loi', 'supertonic'] },
  dong_tac: { ten: 'Bắt chuyển động người', ta: 'Thân, tay, nét mặt của người trong video', tep: ['litert', 'nguoi', 'than', 'tay', 'mat'] },
};
const GHI_CONG = `BỘ CÔNG CỤ COVER VIDEO: GHI CÔNG VÀ GIẤY PHÉP

sherpa-onnx 2.0.4, Apache-2.0: https://github.com/k2-fsa/sherpa-onnx
ONNX Runtime của Microsoft, nằm trong sherpa-onnx, MIT: https://github.com/microsoft/onnxruntime
Whisper large-v3-turbo của OpenAI, MIT: https://github.com/openai/whisper
Silero VAD, MIT: https://github.com/snakers4/silero-vad
VietASR (Zipformer tiếng Việt), Apache-2.0: https://huggingface.co/zzasdf/viet_iter3_pseudo_label
Spleeter 2 stems của Deezer, MIT: https://github.com/deezer/spleeter
CED mini nhận loại tiếng, Apache-2.0: https://github.com/RicherMans/CED
UVR-MDX-NET Inst HQ 4 của Ultimate Vocal Remover (Anjok07, aufr33 và cộng sự), dùng theo lời ghi công MIT: https://github.com/Anjok07/ultimatevocalremovergui
Supertonic 3 của Supertone: mã MIT, mô hình OpenRAIL-M: https://huggingface.co/Supertone/supertonic-3
  Không được dùng để giả giọng người khác khi họ chưa đồng ý, để lừa dối hay làm hại ai.
  Khi đăng phim có giọng này phải nói rõ tiếng nói do máy tạo.
LiteRT 2.5.1 và các mô hình tìm người, thân, tay, mặt của Google, Apache-2.0: https://github.com/google-ai-edge/LiteRT, https://github.com/google-ai-edge/mediapipe
`;

const cua = (t, ds, he) => { const x = ds[t], r = x[he] ?? x; return r.url ? { ...x, ...r, ten: t } : null; };
export async function bam(f) { const h = createHash('sha256'); for await (const c of createReadStream(f)) h.update(c); return h.digest('hex'); }
const co = (f) => { try { return statSync(f).size; } catch { return -1; } };

export class BoCongCu {
  constructor({ goc = KHO_CONG_CU, ds = TEP, phan = PHAN, he = HE, bung, ngu = (ms) => new Promise((r) => setTimeout(r, ms)), choIm = 60000 } = {}) {
    Object.assign(this, { goc, ds, phan, he, ngu, choIm, dang: null, loi: null }); this.bung = bung ?? ((...a) => this.bungThat(...a));
  }

  so() { try { const x = JSON.parse(readFileSync(path.join(this.goc, 'xong.json'), 'utf8')); return x && typeof x === 'object' ? x : {}; } catch { return {}; } }
  /** Tệp đã có đủ: đúng mã băm lúc cài và các tệp bung ra vẫn còn nguyên cỡ. */
  coTep(t, so = this.so()) { const x = cua(t, this.ds, this.he), s = so[t]; return !!x && s?.ma === x.ma && s.tep.length > 0 && s.tep.every(([f, n]) => co(path.join(this.goc, f)) === n); }
  coPhan(p, so = this.so()) { return !!this.he && this.phan[p].tep.every((t) => this.coTep(t, so)); }
  /** Cho trang: khuôn cong_cu của hợp đồng. Mỗi tệp chỉ tính cho phần đầu tiên cần nó, để cộng lại đúng tổng phải tải. */
  tinh() {
    const so = this.so(), da = new Set(), nang = (t) => cua(t, this.ds, this.he)?.nang ?? 0, coRoi = (t) => { if (this.coTep(t, so)) return nang(t); const x = cua(t, this.ds, this.he); return x ? Math.min(nang(t), Math.max(0, co(this.tepTam(x)), co(`${this.tepTam(x)}.dang`))) : 0; };
    const phan = Object.entries(this.phan).map(([ma, p]) => { const ds = p.tep.filter((t) => !da.has(t)); ds.forEach((t) => da.add(t)); return { ma, ten: p.ten, ta: p.ta, ...(p.chon_them ? { chon_them: p.chon_them } : {}), byte: ds.reduce((n, t) => n + nang(t), 0), da_tai: ds.reduce((n, t) => n + coRoi(t), 0), xong: this.coPhan(ma, so) }; });
    // 'dung' chỉ khi có tệp tải dở; bản mới cần thêm công cụ thì là 'chua' và trang ghi còn thiếu bao nhiêu
    const d = this.dang, tinhVao = phan.filter((p) => !p.chon_them || d?.cac.includes(p.ma)), byte = tinhVao.reduce((n, p) => n + p.byte, 0), da_tai = tinhVao.reduce((n, p) => n + p.da_tai, 0); // phần chọn thêm chỉ tính khi đang tải nó
    return { trang_thai: d ? 'dang' : phan.every((p) => p.xong || p.chon_them) ? 'xong' : this.loi ? 'loi' : tinhVao.some((p) => this.phan[p.ma].tep.some((t) => !this.coTep(t, so) && coRoi(t) > 0)) ? 'dung' : 'chua', nap_duoc: true, dung_duoc: !!this.he, byte, da_tai, toc_do: d?.toc_do ?? 0, buoc: d?.buoc ?? null, loi: d ? null : this.loi, phan };
  }
  tepTam(x) { return path.join(this.goc, 'tai', `${x.ten}-${x.ma.slice(0, 12)}`); }

  /** Bắt đầu tải ngầm. Gọi lại khi đang tải thì thôi. Không nói phần nào thì tải các phần bắt buộc; phần chọn thêm phải gọi đích danh. */
  tai(cac = Object.keys(this.phan).filter((p) => !this.phan[p].chon_them)) {
    if (this.dang) return this.dang.xong;
    if (!this.he) throw new SaiYeuCau('Bộ công cụ này chỉ có cho Windows và Linux 64-bit.');
    if (!Array.isArray(cac) || !cac.length || !cac.every((p) => typeof p === 'string' && Object.hasOwn(this.phan, p))) throw new SaiYeuCau('Chưa rõ muốn tải phần nào.');
    if (!existsSync(pythonMoiTruong()) && !this.ds.thu) throw new SaiYeuCau('Cần cài bộ dựng hình trước. Bấm Cài phần còn thiếu ở phía trên, xong rồi tải phần này.');
    const so = this.so(), can = [...new Set(cac.flatMap((p) => this.phan[p].tep))].filter((t) => !this.coTep(t, so)).map((t) => cua(t, this.ds, this.he));
    this.loi = null; if (!can.length) return Promise.resolve();
    const tong = can.reduce((n, x) => n + x.nang, 0); canTrong(+(tong * 3 / 2 ** 30 + .3).toFixed(1), path.dirname(this.goc), 'tải bộ công cụ Cover', 'bấm Tải lại');
    const dung = new AbortController(), d = this.dang = { cac, buoc: 'Đang chuẩn bị', da: 0, tong, toc_do: 0, moc: 0, mocLuc: Date.now(), huy: () => dung.abort() };
    d.xong = this.lam(can, d, dung.signal).catch((e) => { if (!dung.signal.aborted) { console.error('Tải bộ công cụ Cover lỗi:', e.message); this.loi = e.message; } }).finally(() => { this.dang = null; });
    return d.xong;
  }
  dung() { this.dang?.huy(); }

  async lam(can, d, tinHieu) {
    mkdirSync(path.join(this.goc, 'tai'), { recursive: true }); writeFileSync(path.join(this.goc, 'DOC_GIAY_PHEP.txt'), GHI_CONG); let truoc = 0;
    for (const x of can) {
      const tep = this.tepTam(x); await this.taiTep(x, tep, tinHieu, (n) => { d.da = truoc + n; d.buoc = 'Đang tải'; const g = (Date.now() - d.mocLuc) / 1000; if (g >= 1) { d.toc_do = Math.max(0, Math.round((d.da - d.moc) / g)); d.moc = d.da; d.mocLuc = Date.now(); } }, (chu) => { d.buoc = chu; });
      d.buoc = 'Đã tải xong một phần, đang giải nén'; const ra = await this.bung(x, tep, tinHieu); if (tinHieu.aborted) throw new Error('Đã dừng');
      const so = this.so(); so[x.ten] = { ma: x.ma, tep: ra.map((f) => [f, co(path.join(this.goc, f))]) }; writeFileSync(path.join(this.goc, 'xong.json.tam'), JSON.stringify(so)); await doiTen(path.join(this.goc, 'xong.json.tam'), path.join(this.goc, 'xong.json'));
      rmSync(tep, { force: true }); truoc += x.nang; d.da = truoc;
    }
  }

  /** Tải vào tep.dang, đứt thì nối tiếp đúng chỗ dở. Đúng mã băm mới đổi tên thành tep. */
  async taiTep(x, tep, tinHieu, bao, noi = () => {}) {
    if (co(tep) === x.nang && await bam(tep) === x.ma) return bao(x.nang);
    const dang = `${tep}.dang`; let hong = 0, sai = 0, xa = 0; const tangThat = (n) => { if (n - xa < 65536) return false; xa = n; return true; }; // phải tiến thêm thật mới được thử lại từ đầu, kẻo trang lạ nhỏ giọt mãi
    for (;;) {
      if (tinHieu.aborted) throw new Error('Đã dừng');
      let n = Math.max(0, co(dang)); if (n > x.nang) { rmSync(dang, { force: true }); n = 0; }
      if (n === x.nang) {
        noi('Đang kiểm tệp vừa tải');
        if (await bam(dang) === x.ma) { rmSync(tep, { force: true }); await doiTen(dang, tep); return bao(n); }
        rmSync(dang, { force: true }); if (++sai >= 2) throw new Error('Tệp tải về không đúng bản app cần nên app đã bỏ. Thử lại sau; vẫn vậy thì báo người giúp bạn.');
        continue;
      }
      const dauLuot = n; let hen; const im = new AbortController(), giu = () => { clearTimeout(hen); hen = setTimeout(() => im.abort(), this.choIm); };
      try {
        giu(); const r = await fetch(x.url, { headers: n ? { range: `bytes=${n}-` } : {}, signal: AbortSignal.any([tinHieu, im.signal]) });
        if (r.status === 416) { rmSync(dang, { force: true }); throw new Error('máy chủ không nối tiếp được'); }
        if (!r.ok) throw Object.assign(new Error(`máy chủ trả lời ${r.status}`), { cung: [403, 404, 410].includes(r.status) });
        // Máy chủ không nối tiếp được thì gửi lại từ đầu bằng mã 200; nối tiếp thì phải đúng chỗ.
        const tiep = r.status === 206 && new RegExp(`^bytes ${n}-`).test(r.headers.get('content-range') ?? ''); if (r.status === 206 && !tiep) { await r.body?.cancel(); rmSync(dang, { force: true }); throw new Error('máy chủ gửi sai chỗ nối'); }
        const h = await open(dang, tiep ? 'a' : 'w'); if (!tiep) n = 0;
        try { for await (const c of r.body) { giu(); if (n + c.length > x.nang) throw new Error('tệp dài hơn dự kiến'); await h.writeFile(c); n += c.length; bao(n); } } finally { await h.close(); }
        if (n < x.nang) throw new Error('máy chủ ngắt giữa chừng');
      } catch (e) {
        if (tinHieu.aborted) throw new Error('Đã dừng');
        if (e.code === 'ENOSPC') throw new SaiYeuCau('Ổ đĩa đã đầy. Dọn bớt chỗ trống rồi bấm Tải lại, app tải tiếp từ chỗ dở.');
        if (/dài hơn dự kiến/.test(e.message)) rmSync(dang, { force: true });
        hong = n > dauLuot && tangThat(n) ? 1 : hong + 1; console.error(`Tải ${x.ten} bị ngắt ở ${n} byte:`, e.cause?.code ?? e.message);
        if (e.cung || hong > 7) throw new Error(e.cung ? 'Trang chứa công cụ không cho tải tệp này. Thử lại sau.' : 'Mạng đứt nhiều lần. Kiểm tra mạng rồi bấm Tải lại, app tải tiếp từ chỗ dở.');
        noi('Mạng bị ngắt, đang nối lại'); await this.ngu(Math.min(30000, 1000 * 2 ** hong));
      } finally { clearTimeout(hen); }
    }
  }

  async bungThat(x, tep, tinHieu) {
    let ra = null;
    const r = await chay(pythonMoiTruong(), [path.join(APP, 'cover_bung.py'), tep, this.goc, JSON.stringify(x.lay ?? { '': x.dat })], { env: envDung(), hanGiay: 1200, tinHieu, dong: (d) => { if (d.startsWith('@@COVER ')) ra = JSON.parse(d.slice(8)).tep; } }).xong;
    if (r.ma !== 0 || !ra?.length) throw new Error(`Chưa giải nén được bộ công cụ. Kiểm tra chỗ trống trên ổ đĩa rồi bấm Tải lại. (${(r.loi ?? r.duoi.slice(-1)[0] ?? '').slice(0, 200)})`);
    return ra;
  }
}
