"""Bắt chuyển động từ video: mỗi người một tệp dáng 33 khớp ở 24 hình mỗi giây (định dạng ở DONG_TAC.md).

    python cover_dong_tac.py <video> <thư mục cover> [--chat nhanh|chuan|ky] [--nguoi 4] [--goc_nhin 58] [--tu giây] [--den giây]
                             [--khong_tay] [--khong_mat] [--mo_hinh <thư mục>]
        -> <thư mục cover>/dong_tac/1.dongtac.json, 2.dongtac.json..., bao_cao.json
    python cover_dong_tac.py --tai [thư mục]      tải mô hình, đối chiếu SHA-256
    python cover_dong_tac.py --kiem [thư mục]     báo còn thiếu gì

Chạy bằng CPU nên máy nào cũng chạy được, không cần card. Chỉ lấy dáng: không nhận ra ai là ai ngoài đời, không ghi hình, không ghi mặt.
Phân biệt người trong cùng một video chỉ bằng chỗ đứng và màu quần áo; màu đó không ghi ra tệp.
Dòng bắt đầu bằng @@NTV là JSON cho app đọc. Công cụ, giấy phép, số đo: COVER_DONG_TAC.md.
"""
import hashlib, io, json, math, os, queue, shutil, subprocess, sys, threading, time, urllib.request, zipfile
import numpy as np

FPS, TOI_DA = 24, 7200
GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Python đóng gói kèm app trên Windows có tệp ._pth nên bỏ qua PYTHONPATH: tự thêm.
sys.path[:0] = [p for p in os.environ.get('PYTHONPATH', '').split(os.pathsep) if p and p not in sys.path]
KHO = 'https://storage.googleapis.com/mediapipe-models/'
# tệp giữ nguyên tên gốc -> (địa chỉ, SHA-256, số byte). Gói .task là zip, app đọc thẳng mạng nằm bên trong.
TAI = {
    'efficientdet_lite2.tflite': (KHO + 'object_detector/efficientdet_lite2/float32/1/efficientdet_lite2.tflite', 'ad2abbf2b4e10585e15176fd7b5ef03c28dda959ae26fc142549fdd1814db91d', 23096891),
    'pose_landmarker_heavy.task': (KHO + 'pose_landmarker/pose_landmarker_heavy/float16/1/pose_landmarker_heavy.task', '64437af838a65d18e5ba7a0d39b465540069bc8aae8308de3e318aad31fcbc7b', 30664242),
    'pose_landmarker_full.task': (KHO + 'pose_landmarker/pose_landmarker_full/float16/1/pose_landmarker_full.task', '5134a3aad27a58b93da0088d431f366da362b44e3ccfbe3462b3827a839011b1', 9398198),
    'hand_landmarker.task': (KHO + 'hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task', 'fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1', 7819105),
    'face_landmarker.task': (KHO + 'face_landmarker/face_landmarker/float16/1/face_landmarker.task', '64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff', 3758596),
}
VAI_T, VAI_P, HONG_T, HONG_P = 11, 12, 23, 24
XUONG = [(11, 13), (13, 15), (12, 14), (14, 16), (23, 25), (25, 27), (24, 26), (26, 28), (11, 12), (23, 24), (11, 23), (12, 24)]
DOI = np.array([0, 4, 5, 6, 1, 2, 3, 8, 7, 10, 9, 12, 11, 14, 13, 16, 15, 18, 17, 20, 19, 22, 21, 24, 23, 26, 25, 28, 27, 30, 29, 32, 31])
NGA_SAN = -8.          # mạng dáng luôn cho người hơi ngả về phía máy chừng này độ; dùng khi không có lúc nào đứng thẳng để đo
NUT = ('may', 'cuoi', 'ham', 'tron', 'nham_mat', 'nhin_x', 'nhin_z', 'buon')


class Loi(Exception):
    """Lỗi nói được với người dùng."""


def bao(**k):
    print('@@NTV ' + json.dumps(k, ensure_ascii=False), flush=True)


# ---------------------------------------------------------------- mô hình
def thu_muc_mo_hinh(d=None):
    return d or os.environ.get('NTV_DANG_NGUOI') or os.path.join(GOC, 'bo_chay', 'dang_nguoi')


def can_tep(chat='chuan', tay=True, mat=True):
    """Tệp mô hình cần cho lựa chọn này. Bản vừa chỉ cần khi chọn mức nhanh."""
    return ['efficientdet_lite2.tflite', f"pose_landmarker_{'full' if chat == 'nhanh' else 'heavy'}.task"] + ['hand_landmarker.task'] * bool(tay) + ['face_landmarker.task'] * bool(mat)


def thieu(d=None, **chon):
    """Tên những thứ còn thiếu, để app báo và cài."""
    d = thu_muc_mo_hinh(d); t = [n for n in can_tep(**chon) if not os.path.isfile(os.path.join(d, n))]
    try: import ai_edge_litert.interpreter  # noqa: F401
    except Exception: t.insert(0, 'ai-edge-litert')
    return t


def tai_mo_hinh(d=None):
    d = thu_muc_mo_hinh(d); os.makedirs(d, exist_ok=True)
    for i, (ten, (url, ma, _)) in enumerate(TAI.items()):
        f = os.path.join(d, ten)
        if os.path.isfile(f): continue
        bao(buoc='tai_mo_hinh', phan=i / len(TAI), ten=ten)
        try:
            with urllib.request.urlopen(url, timeout=120) as r: b = r.read()
        except Exception as e: raise Loi(f'Không tải được bộ nhận dáng ({ten}). Hãy kiểm tra mạng rồi thử lại. [{e}]')
        if hashlib.sha256(b).hexdigest() != ma: raise Loi(f'Tệp tải về ({ten}) không khớp mã kiểm tra nên app không dùng. Hãy thử tải lại.')
        with open(f + '.dang_tai', 'wb') as g: g.write(b)
        os.replace(f + '.dang_tai', f)
    bao(buoc='tai_mo_hinh', phan=1)


class MoHinh:
    """Một mạng .tflite; goi(x) trả các đầu ra theo thứ tự."""
    def __init__(s, tep, trong, luong):
        from ai_edge_litert.interpreter import Interpreter
        try:
            with open(tep, 'rb') as f: s.b = f.read()      # đọc sẵn: đường dẫn có dấu trên Windows không làm hỏng
            if trong: s.b = zipfile.ZipFile(io.BytesIO(s.b)).read(trong)
        except (OSError, KeyError, zipfile.BadZipFile): raise Loi(f'Tệp {os.path.basename(tep)} của bộ nhận dáng bị hỏng. Hãy mở Cài đặt rồi tải lại.')
        s.i = Interpreter(model_content=s.b, num_threads=luong); s.i.allocate_tensors()
        s.vao = s.i.get_input_details()[0]['index']; s.ra = [k['index'] for k in s.i.get_output_details()]

    def goi(s, x):
        s.i.set_tensor(s.vao, x.astype(np.float32, copy=False)); s.i.invoke()
        return [s.i.get_tensor(k) for k in s.ra]


sig = lambda x: 1 / (1 + np.exp(-np.clip(x, -60, 60)))


class Anh:
    """Một khung hình; cắt ô vuông xoay, ô to thì lấy từ bản thu nhỏ để không răng cưa."""
    def __init__(s, a): s.bac = [a]

    def cat(s, o, n):
        cx, cy, co, r = o; k = 0
        while co / n / 2 ** k > 1.9 and min(s.bac[k].shape[:2]) > 64:
            k += 1
            if k == len(s.bac):
                b = s.bac[-1]; h, w = b.shape[0] // 2 * 2, b.shape[1] // 2 * 2; b = b[:h, :w].astype(np.uint16)
                s.bac.append(((b[::2, ::2] + b[1::2, ::2] + b[::2, 1::2] + b[1::2, 1::2] + 2) >> 2).astype(np.uint8))
        a = s.bac[k]; h, w = a.shape[:2]; u = ((np.arange(n, dtype=np.float32) + .5) / n - .5) * co; c, d = math.cos(r), math.sin(r)
        x = (cx + u[None] * c - u[:, None] * d) / 2 ** k - .5; y = (cy + u[None] * d + u[:, None] * c) / 2 ** k - .5
        x0, y0 = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32); fx, fy = (x - x0)[..., None], (y - y0)[..., None]
        trong = (x > -1) & (x < w) & (y > -1) & (y < h)
        xa, xb, ya, yb = np.clip(x0, 0, w - 1), np.clip(x0 + 1, 0, w - 1), np.clip(y0, 0, h - 1) * w, np.clip(y0 + 1, 0, h - 1) * w; p = a.reshape(-1, 3)
        q = (p[ya + xa] * (1 - fx) + p[ya + xb] * fx) * (1 - fy) + (p[yb + xa] * (1 - fx) + p[yb + xb] * fx) * fy
        return q.astype(np.float32) * trong[..., None]


def ra_anh(p, o):
    """Điểm 0..1 trong ô về điểm ảnh."""
    cx, cy, co, r = o; u, v = (p[..., 0] - .5) * co, (p[..., 1] - .5) * co; c, d = math.cos(r), math.sin(r)
    return np.stack([cx + u * c - v * d, cy + u * d + v * c], -1)


def o_tu_truc(a, b, k):
    """Ô vuông tâm a, đầu trên hướng về b."""
    d = b - a
    return (float(a[0]), float(a[1]), float(2 * k * math.hypot(*d)), float(math.atan2(d[0], -d[1])))


def loc_trung(hop, diem, nguong=.5):
    giu = []
    for i in np.argsort(-diem):
        if all(giao(hop[i], hop[j]) < nguong for j in giu): giu.append(i)
    return giu


def giao(a, b):
    w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    if w <= 0 or h <= 0: return 0.
    return w * h / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - w * h)


def _neo_nguoi(n=448):
    ra = []
    for m in range(3, 8):
        s = 2 ** m; g = (np.arange(math.ceil(n / s)) + .5) * s; y, x = np.meshgrid(g, g, indexing='ij'); k = []
        for i in range(3):
            for t in (1., 2., .5):
                c = 3. * s * 2 ** (i / 3); k.append((c / math.sqrt(t), c * math.sqrt(t)))        # cao, rộng
        k = np.array(k); q = np.stack([y, x], -1).reshape(-1, 1, 2); ra.append(np.concatenate([np.repeat(q, 9, 1), np.repeat(k[None], q.shape[0], 0)], -1).reshape(-1, 4))
    return np.concatenate(ra) / n


def _neo_dang(n=224):
    ra = []
    for s, k in ((8, 2), (16, 2), (32, 6)):
        g = (np.arange(n // s) + .5) * s / n; y, x = np.meshgrid(g, g, indexing='ij'); ra.append(np.repeat(np.stack([x, y], -1).reshape(-1, 2), k, 0))
    return np.concatenate(ra)


# 146 trong 478 mốc mặt mà mạng nét mặt cần
DIEM_NET = np.array([0, 1, 4, 5, 6, 7, 8, 10, 13, 14, 17, 21, 33, 37, 39, 40, 46, 52, 53, 54, 55, 58, 61, 63, 65, 66, 67, 70, 78, 80, 81, 82, 84, 87, 88, 91, 93, 95, 103, 105, 107, 109, 127, 132, 133, 136, 144, 145, 146, 148, 149, 150, 152, 153, 154, 155, 157, 158, 159, 160, 161, 162, 163, 168, 172, 173, 176, 178, 181, 185, 191, 195, 197, 234, 246, 249, 251, 263, 267, 269, 270, 276, 282, 283, 284, 285, 288, 291, 293, 295, 296, 297, 300, 308, 310, 311, 312, 314, 317, 318, 321, 323, 324, 332, 334, 336, 338, 356, 361, 362, 365, 373, 374, 375, 377, 378, 379, 380, 381, 382, 384, 385, 386, 387, 388, 389, 390, 397, 398, 400, 402, 405, 409, 415, 454, 466, 468, 469, 470, 471, 472, 473, 474, 475, 476, 477])


class BoDo:
    """Các mạng dò. chat: 'nhanh' mạng vừa, 'chuan' mạng lớn, 'ky' mạng lớn chạy thêm bản lật gương rồi lấy trung bình."""
    def __init__(s, thu_muc, chat='chuan', tay=True, mat=True):
        n = max(1, min(4, os.cpu_count() or 1)); m = lambda t, trong=None: MoHinh(os.path.join(thu_muc, t), trong, n); dang = can_tep(chat)[1]
        s.nguoi, s.tim, s.dang = m('efficientdet_lite2.tflite'), m(dang, 'pose_detector.tflite'), m(dang, 'pose_landmarks_detector.tflite')
        s.tay = m('hand_landmarker.task', 'hand_landmarks_detector.tflite') if tay else None; s.mat, s.net = [m('face_landmarker.task', f'face_{t}.tflite') for t in ('landmarks_detector', 'blendshapes')] if mat else (None, None)
        s.lat = chat == 'ky'; s.neo_n, s.neo_d = _neo_nguoi(), _neo_dang()

    def tim_nguoi(s, anh, nguong=.3):
        h, w = anh.bac[0].shape[:2]; n = 448; co = max(h, w)
        x = anh.cat((co / 2, co / 2, co, 0.), n)[None] / 127.5 - 1         # góc trên trái là góc hình, phần thừa đen
        r = s.nguoi.goi(x); r.sort(key=lambda k: -k.shape[-1]); d, b = r[0][0, :, 0], r[1][0]
        if d.max() > 1 or d.min() < 0: d = sig(d)
        i = np.flatnonzero(d > nguong)
        if not len(i): return np.zeros((0, 4)), np.zeros(0)
        a, b, d = s.neo_n[i], b[i], d[i]; cy, cx = b[:, 0] * a[:, 2] + a[:, 0], b[:, 1] * a[:, 3] + a[:, 1]; hh, ww = np.exp(b[:, 2]) * a[:, 2] / 2, np.exp(b[:, 3]) * a[:, 3] / 2
        hop = np.stack([cx - ww, cy - hh, cx + ww, cy + hh], 1) * co; hop[:, 0::2] = hop[:, 0::2].clip(0, w); hop[:, 1::2] = hop[:, 1::2].clip(0, h)
        g = loc_trung(hop, d); return hop[g], d[g]

    def tim_o(s, anh, hop):
        """Ô ôm trọn người trong khung chữ nhật; None nếu không thấy dáng người."""
        x0, y0, x1, y1 = hop; o = ((x0 + x1) / 2, (y0 + y1) / 2, max(x1 - x0, y1 - y0) * 1.15, 0.)
        b, d = sorted(s.tim.goi(anh.cat(o, 224)[None] / 127.5 - 1), key=lambda k: -k.shape[-1]); d = sig(d[0, :, 0]); i = int(d.argmax())
        if d[i] < .4: return None
        k = b[0, i, 4:8].reshape(2, 2) / 224 + s.neo_d[i]; k = ra_anh(k, o)
        return o_tu_truc(k[0], k[1], 1.25)

    @staticmethod
    def o_tu_hop(h):
        """Ô dáng đoán thẳng từ khung chữ nhật quanh người (giữa hông ở quãng nửa người)."""
        return ((h[0] + h[2]) / 2, h[1] + .53 * (h[3] - h[1]), max(h[3] - h[1], h[2] - h[0]) * 1.25, 0.)

    def do_dang(s, anh, o):
        """(tin người, 33 điểm ảnh, 33 điểm mét kiểu 'anh', độ tin 33, ô cho khung sau, độ nét)."""
        x = anh.cat(o, 256); ra = s._dang(x)
        if s.lat:
            q, d, w, t = s._dang(x[:, ::-1]); i = np.r_[DOI, 33:39]
            d = d[i] * (-1, 1, 1) + (1, 0, 0); w = w[i] * (-1, 1, 1); d[33:35] = d[33:35]; t = t[i]
            ra = ((ra[0] + q) / 2, (ra[1] + d) / 2, (ra[2] + w) / 2, (ra[3] + t) / 2)
        q, d, w, t = ra; c, k = math.cos(o[3]), math.sin(o[3]); p = ra_anh(d[:, :2], o)
        w = np.stack([w[:, 0] * c - w[:, 1] * k, w[:, 0] * k + w[:, 1] * c, w[:, 2]], 1)
        g = x.mean(2); net = float(np.abs(4 * g[1:-1, 1:-1] - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]).mean())
        return q, p[:33], w[:33], t[:33], o_tu_truc(p[33], p[34], 1.25), net

    def _dang(s, x):
        r = s.dang.goi(x[None] / 255); l = next(a for a in r if a.shape[-1] == 195).reshape(39, 5); w = next(a for a in r if a.shape[-1] == 117).reshape(39, 3)
        q = float(next(a for a in r if a.size == 1).ravel()[0])
        l[:, :3] /= 256; s.chinh_nhiet(l, sig(next(a for a in r if a.shape[-1] == 39)[0]))
        return q, l[:, :3], w.astype(np.float64), np.minimum(sig(l[:, 3]), sig(l[:, 4]))

    @staticmethod
    def chinh_nhiet(l, m):
        """Kéo từng mốc về trọng tâm vùng nóng 7x7 quanh nó, chỉ khi vùng đó đủ chắc."""
        n = m.shape[0]
        for j in range(l.shape[0]):
            x, y = int(l[j, 0] * n), int(l[j, 1] * n)
            if not (0 <= x < n and 0 <= y < n): continue
            a, b, c, d = max(0, y - 3), min(n, y + 4), max(0, x - 3), min(n, x + 4); v = m[a:b, c:d, j]
            if v.max() >= .5: t = v.sum(); l[j, 0] = (v.sum(0) * np.arange(c, d)).sum() / t / n; l[j, 1] = (v.sum(1) * np.arange(a, b)).sum() / t / n

    def do_tay(s, anh, o):
        """(tin, 21 điểm ảnh, 21 điểm mét, ô cho khung sau)."""
        r = s.tay.goi(anh.cat(o, 224)[None] / 255); l, w = r[0].reshape(21, 3), r[3].reshape(21, 3).astype(np.float64); p = ra_anh(l[:, :2] / 224, o); c, k = math.cos(o[3]), math.sin(o[3])
        return float(r[1].ravel()[0]), p, np.stack([w[:, 0] * c - w[:, 1] * k, w[:, 0] * k + w[:, 1] * c, w[:, 2]], 1), o_tay(p)

    def do_mat(s, anh, o):
        """(tin, 8 nút nét mặt). Mốc mặt chỉ dùng ngay tại đây rồi bỏ."""
        for lan in range(2):                          # lần một chỉnh ô cho ngay mặt, lần hai lấy nét
            r = s.mat.goi(anh.cat(o, 256)[None] / 255); l = max(r, key=lambda a: a.size).reshape(478, 3); q = float([a for a in r if a.size == 1][0].ravel()[0]); q = q if 0 <= q <= 1 else float(sig(q))
            p = ra_anh(l[:, :2] / 256, o); a, b = p.min(0), p.max(0); d = p[263] - p[33]; o = (*((a + b) / 2), float(max(b - a)) * 1.5, math.atan2(d[1], d[0]))
        n = s.net.goi(p[DIEM_NET][None])[0].ravel(); tb = lambda *i: float(np.mean(n[list(i)]))
        cuoi, mieu = tb(44, 45), tb(30, 31)
        v = dict(may=tb(3, 4, 5) - tb(1, 2), cuoi=cuoi - .6 * mieu, ham=tb(25), tron=max(tb(38), tb(32)), nham_mat=tb(9, 10), nhin_x=tb(15, 14) - tb(13, 16), nhin_z=tb(17, 18) - tb(11, 12), buon=min(1., mieu + .5 * tb(3) * (cuoi < .2)))
        return q, [round(float(np.clip(v[k], -1 if k in ('may', 'cuoi', 'nhin_x', 'nhin_z') else 0, 1)), 3) for k in NUT]


def o_tay(p):
    """Ô ôm bàn tay từ 21 mốc: đầu trên theo hướng cổ tay tới gốc các ngón."""
    d = p[[5, 9, 13]].mean(0) - p[0]; r = math.atan2(d[0], -d[1]); c, k = math.cos(r), math.sin(r); q = p[[0, 1, 2, 3, 5, 6, 9, 10, 13, 14, 17, 18]]
    u, v = q[:, 0] * c + q[:, 1] * k, -q[:, 0] * k + q[:, 1] * c; co = max(np.ptp(u), np.ptp(v)); m, n = (u.max() + u.min()) / 2, (v.max() + v.min()) / 2 - .1 * np.ptp(v)
    return (float(m * c - n * k), float(m * k + n * c), float(co * 2), r)


def o_tay_tu_dang(p, b):
    """Đoán ô bàn tay từ cổ tay, gốc ngón trỏ, gốc ngón út của dáng người."""
    co, ut, tro = p[15 + b], p[17 + b], p[19 + b]; g = (2 * tro + ut) / 3; d = g - co; n = math.hypot(*d)
    k = max(n, .28 * math.hypot(*(p[13 + b] - co)))
    return (*(co + d * 1.1 if n > 1e-3 else co), k * 2 * 2.5, math.atan2(d[0], -d[1]) if n > 1e-3 else 0.)


# ---------------------------------------------------------------- đọc video
def tim_ffmpeg():
    f = os.environ.get('PHIM_FFMPEG')
    if f and os.path.isdir(f): f = shutil.which('ffmpeg', path=f)
    f = f if f and os.path.isfile(f) else shutil.which('ffmpeg')
    if not f:
        try: import imageio_ffmpeg; f = imageio_ffmpeg.get_ffmpeg_exe()
        except Exception: raise Loi('Không tìm thấy ffmpeg. Hãy mở Cài đặt trong app rồi bấm Cài phần còn thiếu.')
    return f


def doc_video(tep, tu=0., den=None, canh=1280):
    """Sinh khung RGB ở đúng 24 hình mỗi giây, đã xoay theo thẻ của điện thoại, cạnh dài tối đa `canh`."""
    if not os.path.isfile(tep): raise Loi('Không thấy tệp video.')
    ff, an = tim_ffmpeg(), dict(creationflags=0x08000000) if os.name == 'nt' else {}
    loc = f"fps={FPS},scale='if(gte(iw,ih),min({canh},iw),-2)':'if(gte(iw,ih),-2,min({canh},ih))'"
    lenh = lambda *k: [ff, '-v', 'error', '-nostdin', *(['-ss', str(tu)] if tu else []), '-i', os.path.abspath(tep), *(['-t', str(den - tu)] if den else []), '-map', '0:v:0', '-vf', loc, *k, 'pipe:1']
    r = subprocess.run(lenh('-frames:v', '1', '-c:v', 'ppm', '-f', 'image2pipe'), capture_output=True, **an); b = r.stdout
    if not b.startswith(b'P6'): raise Loi('Không đọc được hình trong video này. Tệp có thể hỏng hoặc chỉ có tiếng.')
    w, h = map(int, b.split(maxsplit=3)[1:3])
    p = subprocess.Popen(lenh('-pix_fmt', 'rgb24', '-f', 'rawvideo'), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0, **an); hang, thoi = queue.Queue(6), threading.Event()

    def doc():
        try:
            f = io.BufferedReader(p.stdout, w * h * 3)
            while not thoi.is_set():
                b = f.read(w * h * 3)
                if len(b) < w * h * 3: break
                a = np.frombuffer(b, np.uint8).reshape(h, w, 3)
                while not thoi.is_set():
                    try: hang.put(a, timeout=.2); break
                    except queue.Full: pass
        finally:
            while not thoi.is_set():
                try: hang.put(None, timeout=.2); break
                except queue.Full: pass
    threading.Thread(target=doc, daemon=True).start()
    try:
        while (a := hang.get()) is not None: yield a
    finally:
        thoi.set(); p.kill(); p.wait()


def do_dai(tep):
    """Số giây của video, chỉ để báo tiến độ; không biết thì None."""
    try:
        r = subprocess.run([tim_ffmpeg(), '-nostdin', '-i', os.path.abspath(tep)], capture_output=True, **(dict(creationflags=0x08000000) if os.name == 'nt' else {}))
        t = r.stderr.decode('utf-8', 'replace').split('Duration: ')[1].split(',')[0].split(':'); return int(t[0]) * 3600 + int(t[1]) * 60 + float(t[2])
    except Exception: return None


# ---------------------------------------------------------------- chỗ cắt và máy quay
def lam_mo(a):
    """Bỏ hạt nhiễu trước khi so nền; hạt đứng yên trên màn hình làm tưởng máy không quay."""
    for t in (0, 0, 1, 1): a = (np.roll(a, 1, t) + 2 * a + np.roll(a, -1, t)) / 4
    return a


class NhinNen:
    """So khung liền nhau: chỗ cắt cú máy, và nền trôi bao nhiêu (dx, dy điểm ảnh, phóng, xoay)."""
    O = 48

    def __init__(s): s.xam = s.bieu = None; s.gan, s.gan_e, s.tu_cat = [], [], 99; s.cs = np.hanning(s.O)[:, None] * np.hanning(s.O)[None]

    def moi(s, anh, hop_nguoi):
        a = anh.bac[0]; k = max(1, round(max(a.shape[:2]) / 320)); h, w = a.shape[0] // k, a.shape[1] // k
        x = a[:h * k, :w * k].reshape(h, k, w, k, 3).mean((1, 3), dtype=np.float32); g = x @ np.array([.3, .59, .11], np.float32)
        b = np.stack([np.histogram(x[i * h // 3:(i + 1) * h // 3, j * w // 3:(j + 1) * w // 3, c], 12, (0, 256))[0] for i in range(3) for j in range(3) for c in range(3)]).astype(float); b /= b.sum(1, keepdims=True)
        cat, dich = False, (0., 0., 1., 0., 1.)
        if s.xam is not None:
            d = float(np.abs(b - s.bieu).sum(1).mean() / 2); nen = float(np.median(s.gan[-12:])) if s.gan else 0.
            cat = d > .22 and d > 4 * nen + .08; s.gan.append(d)
            if not cat:
                dich = s.troi(s.xam, g, k, hop_nguoi); m, n = h // 8, w // 8; e = float(np.abs((g - s.xam)[:m * 8, :n * 8].reshape(m, 8, n, 8).mean((1, 3))).mean())
                cat = e > 5 and dich[4] < .35 and e > 4 * (float(np.median(s.gan_e[-12:])) if s.gan_e else 1.) + 2; s.gan_e.append(e)       # đổi góc máy trong cùng một phòng: màu gần như cũ mà hình không trôi về đâu cả
            s.tu_cat += 1
            if cat and s.tu_cat < 7: cat = False            # hình đang mờ dần hay trượt chuyển cảnh: một chỗ cắt thôi
            if cat: s.gan, s.gan_e, s.tu_cat, dich = [], [], 0, (0., 0., 1., 0., 1.)
            elif dich[4] < .2: dich = (0., 0., 1., 0., 0.)
        s.xam, s.bieu = g, b
        return cat, dich

    def troi(s, a, b, k, hop):
        n = s.O; h, w = a.shape; ys = np.linspace(0, h - n, max(2, round(h / n * 1.4))).astype(int) if h > n else []; xs = np.linspace(0, w - n, max(2, round(w / n * 1.4))).astype(int) if w > n else []; P = []
        for y in ys:
            for x in xs:
                o = (x * k, y * k, (x + n) * k, (y + n) * k)
                if any((min(o[2], q[2]) - max(o[0], q[0])) > 0 and (min(o[3], q[3]) - max(o[1], q[1])) > 0 and (min(o[2], q[2]) - max(o[0], q[0])) * (min(o[3], q[3]) - max(o[1], q[1])) > .12 * (n * k) ** 2 for q in hop): continue
                if a[y:y + n, x:x + n].std() > 4: P.append((x, y))
        if len(P) < 3: return 0., 0., 1., 0., 0.
        A, B = (np.stack([m[y:y + n, x:x + n] for x, y in P]) for m in (lam_mo(a), lam_mo(b))); A = (A - A.mean((1, 2), keepdims=True)) * s.cs; B = (B - B.mean((1, 2), keepdims=True)) * s.cs
        F = np.conj(np.fft.rfft2(A)) * np.fft.rfft2(B); C = np.fft.irfft2(F / (np.abs(F) ** .4 + 1e-3), s=(n, n)); i = C.reshape(len(P), -1).argmax(1); y, x = i // n, i % n; j = np.arange(len(P)); dinh = C[j, y, x]
        phu = lambda l, m, r: np.clip((l - r) / (2 * (l - 2 * m + r) - 1e-9), -.5, .5)
        dx = x + phu(C[j, y, (x - 1) % n], dinh, C[j, y, (x + 1) % n]); dy = y + phu(C[j, (y - 1) % n, x], dinh, C[j, (y + 1) % n, x]); dx, dy = (dx + n / 2) % n - n / 2, (dy + n / 2) % n - n / 2
        q = np.array(P, float) + n / 2 - (w / 2, h / 2); d = np.stack([dx, dy], 1); W = np.ones(len(P)); W[dinh < 4 * C.std((1, 2))] = 0
        if (W > 0).sum() < 3: return 0., 0., 1., 0., 0.
        t = np.median(d[W > 0], 0); W *= np.hypot(*(d - t).T) < 3 + .03 * np.hypot(*q.T); z = r = 0.
        for _ in range(6):                                # d = t + z*q + r*(-qy, qx), bớt dần ô lệch bầy
            H = np.concatenate([np.stack([np.ones(len(q)), np.zeros(len(q)), q[:, 0], -q[:, 1]], 1), np.stack([np.zeros(len(q)), np.ones(len(q)), q[:, 1], q[:, 0]], 1)]); v = np.r_[W, W]
            m = np.linalg.lstsq((H.T * v) @ H + np.diag([1e-6, 1e-6, 400., 400.]), (H.T * v) @ d.T.ravel(), rcond=None)[0]; e = (H @ m - d.T.ravel()).reshape(2, -1); W = (W > 0) / (1 + (np.hypot(*e) / .4) ** 2)
        t, z, r = m[:2], m[2], m[3]
        tin = float((W > .4).sum() / len(P)); return float(t[0] * k), float(t[1] * k), float(1 + z), float(r), tin


# ---------------------------------------------------------------- theo người
def mau_ao(anh, p, tin):
    """Màu áo, màu quần (sáng, hai kênh màu) lấy từ mấy chục điểm giữa thân và giữa đùi, kèm cả dải màu áo (25 điểm) cho áo kẻ, áo hoa. Chỉ để phân biệt trong lúc chạy."""
    a = anh.bac[0]; h, w = a.shape[:2]; ra = np.full(6, np.nan); dai = None
    def lay(q):
        q = q[(q[:, 0] >= 0) & (q[:, 0] < w) & (q[:, 1] >= 0) & (q[:, 1] < h)].astype(int)
        if len(q) < 6: return (np.nan,) * 3
        r, g, b = np.median(a[q[:, 1], q[:, 0]].astype(float), 0) + 8; t = r + g + b
        return 28 * math.log(t / 60), 300 * (r / t - 1 / 3), 300 * (b / t - 1 / 3)
    u, v = np.meshgrid((.3, .4, .5, .6, .7), (.2, .35, .5, .65, .8)); u, v = u.ravel()[:, None], v.ravel()[:, None]
    if min(tin[[11, 12]]) > .4:
        q = (p[11] * u + p[12] * (1 - u)) * (1 - v) + (p[23] * u + p[24] * (1 - u)) * v; ra[:3] = lay(q); q = q[(q[:, 0] >= 0) & (q[:, 0] < w) & (q[:, 1] >= 0) & (q[:, 1] < h)].astype(int)
        if len(q) >= 6: c = a[q[:, 1], q[:, 0]].astype(np.float32) + 8; t = c.sum(1); dai = np.stack([14 * np.log(t / 60), 300 * (c[:, 0] / t - 1 / 3), 300 * (c[:, 2] / t - 1 / 3)], 1).astype(np.float16)
    k = [lay(p[23 + b] * (1 - v) + p[25 + b] * v) for b in (0, 1) if min(tin[[23 + b, 25 + b]]) > .4]
    if k: ra[3:] = np.nanmean(np.array(k), 0) if not np.isnan(k).all() else np.nan
    return ra, dai


def khac_mau(a, b):
    d = np.abs(a - b) * (.5, 1, 1, .5, 1, 1); d = [np.linalg.norm(d[i:i + 3]) for i in (0, 3) if not np.isnan(d[i:i + 3]).any()]
    return float(np.mean(d)) if d else 12.


def hop_cua(p, tin, rong, cao):
    q = p[tin > .3] if (tin > .3).sum() >= 6 else p; a, b = q.min(0), q.max(0); m = .08 * max(b - a)
    return np.array([max(0, a[0] - m), max(0, a[1] - 1.6 * m), min(rong, b[0] + m), min(cao, b[1] + m)])


class Vet:
    """Một người liền mạch trong một cú máy."""
    def __init__(s, cu, i, hop): s.cu, s.dau, s.hop, s.o, s.mat, s.k, s.mau, s.van = cu, i, np.array(hop, float), None, 0, {}, [], np.zeros(2); s.o_tay = [None, None]; s.sau = i; s.nam, s.dem = None, 0

    def mau_giua(s, bo_cuoi=0):
        m = np.array(s.mau[:max(1, len(s.mau) - bo_cuoi)][-400:]).reshape(-1, 6); return np.array([np.median(c[~np.isnan(c)]) if (~np.isnan(c)).any() else np.nan for c in m.T])


def theo_nguoi(khung, bo, tuy, tien=lambda i: None, cu_san=None):
    """Đi hết video. Trả (danh sách Vet, đầu các cú máy, nền trôi mỗi khung, cỡ hình, số khung)."""
    from scipy.optimize import linear_sum_assignment
    nen, song, xong, cu, troi, nhip = NhinNen(), [], [], [0], [], 4
    rong = cao = 0; i = -1
    for i, a in enumerate(khung):
        if i >= TOI_DA: i -= 1; break
        cao, rong = a.shape[:2]; anh = Anh(a); cat, dich = nen.moi(anh, [v.hop for v in song])
        if cu_san is not None: cat = i in cu_san
        if cat and i: cu.append(i); xong += song; song = []; dich = (0., 0., 1., 0., 1.)
        troi.append(dich); ca = i - cu[-1]
        for v in song: v.hop = v.hop + np.r_[v.van, v.van]
        if ca % nhip == 0 or ca in (1, 2) or any(v.mat for v in song):
            hop, diem = bo.tim_nguoi(anh, .3); lon = np.array([(b[3] - b[1]) > .07 * cao for b in hop], bool); hop, diem = hop[lon], diem[lon]; dung = set()
            if len(hop) and song:
                G = np.array([[1 - giao(v.hop, b) + (0 if giao(v.hop, b) > .1 else 5) for b in hop] for v in song])
                for x, y in zip(*linear_sum_assignment(G)):
                    if G[x, y] < .92: dung.add(y); song[x].thay = hop[y]
                    elif song[x].mat:                                   # mất dấu: tìm lại ở gần chỗ cũ
                        r = max(song[x].hop[2:] - song[x].hop[:2]); d = np.hypot(*((hop[y][:2] + hop[y][2:]) / 2 - (song[x].hop[:2] + song[x].hop[2:]) / 2))
                        if d < r * (.6 + .08 * song[x].mat): dung.add(y); song[x].thay = hop[y]
            for y in np.argsort(-diem):
                if y in dung or diem[y] < .45 or len(song) >= tuy['nguoi'] + 2 or any(giao(v.hop, hop[y]) > .45 for v in song): continue
                v = Vet(len(cu) - 1, i, hop[y]); v.thay = hop[y]; song.append(v)
        gan = {id(v): (v.thay if getattr(v, 'thay', None) is not None else v.hop) for v in song if not v.mat or getattr(v, 'thay', None) is not None}
        for v in song: buoc_vet(v, i, anh, bo, rong, cao, [h for k, h in gan.items() if k != id(v)])
        tach_trung(song, i)
        for v in [v for v in song if v.mat > FPS * 2 or (v.mat and not v.k)]:
            song.remove(v); xong.append(v)
        if tuy['tay'] or tuy['mat']:
            for v in song:
                if i in v.k: chi_tiet(v, i, anh, bo, tuy)
        tien(i)
    return [v for v in xong + song if v.k], cu, np.array(troi), (rong, cao), i + 1


def che_ben(anh, h, khac):
    """Bôi phẳng nửa bên kia của người đứng sát, để mạng dáng không bắt nhầm sang họ. Không ai ở sát thì trả lại ảnh cũ."""
    a = None; w = h[2] - h[0]; cx = (h[0] + h[2]) / 2
    for k in khac:
        kx = (k[0] + k[2]) / 2
        if not (k[0] < h[2] + .3 * w and k[2] > h[0] - .3 * w and k[1] < h[3] and k[3] > h[1]) or abs(kx - cx) < .15 * w: continue
        if a is None: a = anh.bac[0].copy(); nen = a[::16, ::16].reshape(-1, 3).mean(0).astype(np.uint8)
        m = int(max(0, (cx + kx) / 2)); y0, y1 = int(max(0, k[1] - 5)), int(k[3] + 5)
        if kx > cx: a[y0:y1, m:int(k[2] + 8)] = nen
        else: a[y0:y1, int(max(0, k[0] - 8)):m] = nen
    return anh if a is None else Anh(a)


def huong_nam(v, i, anh, bo, khac):
    """Người nằm ngang thì ô đưa vào mạng dáng phải xoay theo thân. Ô để thẳng cũng ra dáng, tin còn cao hơn, nhưng sai (nửa nằm nửa ngồi), nên không so bằng độ tin.
    Đặt v.nam = góc thân cho cả đoạn nằm; vào ngay ở khung đầu của vết, còn giữa chừng thì vào, ra đều phải thấy liền nhau. Chỉ tính khung rất dẹt: cúi, bò, dang tay, hai người chồng lên nhau thì giữ cách cũ. Trả ô xoay theo thân, hoặc None."""
    h = v.thay if getattr(v, 'thay', None) is not None else v.hop if v.nam is not None and v.o is None else None
    if h is None: return None
    det = (h[2] - h[0]) / max(1., h[3] - h[1])
    if v.nam is None and (det < 1.8 or any(giao(h, k) > .15 for k in khac)): v.dem = 0; return None
    o = bo.tim_o(anh, h); nam = o is not None and det > 1.5 and math.radians(60) < abs(o[3]) < math.radians(120)
    if v.nam is None:
        v.dem = v.dem + 1 if nam else 0
        if nam and (not v.k or v.dem >= 24): v.nam, v.dem = o[3], 0
    elif nam and lech_goc(o[3], v.nam) < math.radians(40): v.dem = 0; v.nam += .2 * quay_gon(o[3] - v.nam)
    elif o is not None or det < 1.2:
        v.dem += 1
        if v.dem >= 3: v.nam, v.dem = None, 0
    return o if v.nam is not None and nam else None


def quay_gon(a): return (a + math.pi) % (2 * math.pi) - math.pi


def lech_goc(a, b): return abs(quay_gon(a - b))


def buoc_vet(v, i, anh, bo, rong, cao, khac=()):
    """Dò dáng của một người ở khung i. Thử lần lượt: ô nối từ khung trước, ô từ khung người, mạng tìm dáng; lấy cái khớp khung người nhất."""
    nam = huong_nam(v, i, anh, bo, khac); thay = getattr(v, 'thay', None); v.thay = None; chuan = thay if thay is not None else v.hop; rieng = che_ben(anh, chuan, khac); thu = []
    if v.nam is not None:                                   # đang nằm: chỉ dùng ô xoay theo thân, không thử ô đứng thẳng
        if v.o is not None and lech_goc(v.o[3], v.nam) < math.radians(35): thu.append((anh, v.o, 1))
        if nam is not None: thu.append((anh, nam, 2))
    elif v.o is not None and not v.mat:
        thu.append((anh, v.o, 1))
        if rieng is not anh: thu.append((rieng, v.o, 1))
    if thay is not None and v.nam is None:
        thu.append((rieng, bo.o_tu_hop(thay), 2))
        if rieng is not anh: thu.append((anh, bo.o_tu_hop(thay), 2))
        thu.append((rieng, 'tim', 1))
    kq = None
    for a, o, lan in thu:
        if o == 'tim': o = bo.tim_o(a, thay)
        for _ in range(lan):
            if o is None or not 8 < o[2] < 6 * max(rong, cao): o = None; break
            k = bo.do_dang(a, o); o = k[4]
        if o is None or k[0] < .5: continue
        q, p, w, t, sau, net = k; t = np.where((p[:, 0] < 0) | (p[:, 0] > rong) | (p[:, 1] < 0) | (p[:, 1] > cao), t * .3, t); h = hop_cua(p, t, rong, cao); g = giao(h, chuan)
        if khac and max(giao(h, x) for x in khac) > g + .15: continue          # bắt sang người bên cạnh
        if g < (.3 if thay is not None else .15): continue
        if kq is None or g * q > kq[0] + .05: kq = (g * q, (q, p, w, t, sau, net, h))
        if g > .55: break
    if kq is None: v.mat += 1; return
    q, p, w, t, sau, net, h = kq[1]
    if i - 1 in v.k: v.van = .6 * v.van + .4 * ((h[:2] + h[2:]) - (v.k[i - 1]['hop'][:2] + v.k[i - 1]['hop'][2:])) / 2
    else: v.van = np.zeros(2)
    v.hop, v.o, v.mat, v.sau = h, sau, 0, i; m, dai = mau_ao(anh, p, t)
    v.k[i] = dict(q=q, p=p, w=w, t=t, net=net, hop=h, mau=m, dai=dai); v.mau.append(m)


def tach_trung(song, i):
    """Hai vết dính vào cùng một người (lúc đi ngang qua nhau): giữ vết đúng màu áo hơn, vết kia chờ tìm lại."""
    for a in range(len(song)):
        for b in range(a + 1, len(song)):
            u, v = song[a], song[b]
            if i not in u.k or i not in v.k: continue
            ku, kv = u.k[i], v.k[i]; g = [11, 12, 23, 24]
            if np.hypot(*(ku['p'][g] - kv['p'][g]).T).mean() > .10 * max(ku['hop'][3] - ku['hop'][1], 1): continue
            du, dv = khac_mau(u.mau_giua(6), ku['mau']), khac_mau(v.mau_giua(6), kv['mau'])
            thua = u if (du > dv if abs(du - dv) > 3 else len(u.k) < len(v.k)) else v
            for j in range(i, i - 4, -1):                   # chỉ bỏ những khung hai vết trùng nhau
                if j in u.k and j in v.k and np.hypot(*(u.k[j]['p'][g] - v.k[j]['p'][g]).T).mean() < .15 * max(u.k[j]['hop'][3] - u.k[j]['hop'][1], 1): thua.k.pop(j)
            thua.mat, thua.o = 1, None


def chi_tiet(v, i, anh, bo, tuy):
    k = v.k[i]; p, t = k['p'], k['t']
    if tuy['tay']:
        for b in (0, 1):
            o = v.o_tay[b]; q = o_tay_tu_dang(p, b); v.o_tay[b] = None
            if t[15 + b] < .35 or q[2] < 36: continue
            if o is None or math.hypot(o[0] - q[0], o[1] - q[1]) > .45 * q[2] or not .35 < o[2] / q[2] < 2: o = q
            r = bo.do_tay(anh, o)
            if r[0] > .5 and math.hypot(*(r[1][0] - p[15 + b])) < .45 * q[2]: k['tay%d' % b] = (r[0], r[2]); v.o_tay[b] = r[3]
    if tuy['mat'] and min(t[[0, 2, 5]]) > .5:
        c = p[[2, 5, 9, 10]].mean(0); l = max(np.hypot(*(p[2] - p[5])) * 2.1, np.hypot(*(p[[2, 5]].mean(0) - p[[9, 10]].mean(0))) * 2., np.hypot(*(p[7] - p[8])) * 1.); d = p[2] - p[5]
        thang = (p[7, 0] - p[0, 0]) * (p[0, 0] - p[8, 0]) > 0            # mũi nằm giữa hai tai: mặt đang quay về máy
        if l > 26 and thang:
            q, n = bo.do_mat(anh, (c[0], c[1], l * 1.7, math.atan2(d[1], d[0])))
            if q > .5: k['mat'] = n


# ---------------------------------------------------------------- nối người qua chỗ cắt
def khac_ao(a, b):
    """Hai nhóm vết mặc áo khác nhau tới đâu: mỗi điểm màu của bên này tìm điểm gần nhất bên kia, rồi ngược lại. Góc máy đổi thì phần lộ ra khác đi nhưng các màu có mặt vẫn vậy."""
    def lay(vs):
        d = [k['dai'] for v in vs for k in list(v.k.values())[::max(1, len(v.k) // 24)] if k.get('dai') is not None]; d = np.concatenate(d).astype(np.float32) if d else np.zeros((0, 3), np.float32); return d[::max(1, len(d) // 400)]
    x, y = lay(a), lay(b)
    if len(x) < 20 or len(y) < 20: return None
    d = np.linalg.norm(x[:, None] - y[None], axis=-1); return float((d.min(0).mean() + d.min(1).mean()) / 2)


def tach_vet(vet):
    """Cắt vết ở chỗ mất dấu và chỗ màu áo bỗng thành màu người khác (lúc đi ngang qua nhau), để nối lại cho đúng người."""
    ra = []
    for v in vet:
        ks = sorted(v.k); cat = [j for j in range(1, len(ks)) if ks[j] - ks[j - 1] > 2]; khac = [u.k[i]['mau'] for u in vet if u is not v and u.cu == v.cu for i in list(u.k)[:24]]
        if khac:
            gom = lambda m, f: np.array([f(c[~np.isnan(c)]) if (~np.isnan(c)).any() else np.nan for c in np.array(m).T]); hai = lambda j, f: khac_mau(gom(M[max(0, j - 10):j], f), gom(M[j:j + 10], f)); M = [v.k[i]['mau'] for i in ks]; d = np.zeros(len(ks))
            for j in range(6, len(ks) - 5): d[j] = hai(j, np.median)
            while d.max() > 20: j = int(d.argmax()); j = max(range(max(1, j - 8), min(len(ks), j + 9)), key=lambda q: hai(q, np.mean)); cat.append(j); d[max(0, j - 12):j + 12] = 0
        for a, b in zip([0, *sorted(set(cat))], [*sorted(set(cat)), len(ks)]):
            u = Vet(v.cu, ks[a], v.k[ks[a]]['hop']); u.k = {i: v.k[i] for i in ks[a:b]}; u.mau = [k['mau'] for k in u.k.values()]; ra.append(u)
    return ra


def _noi_tiep(u, v):
    """Hai vết cùng cú máy: đi tiếp theo đà cũ thì lệch bao nhiêu lần chiều cao người."""
    a, b = (u, v) if max(u.k) < min(v.k) else (v, u); tam = lambda k: (k['hop'][:2] + k['hop'][2:]) / 2; ka, kb = sorted(a.k)[-9:], sorted(b.k)[:9]; g = kb[0] - ka[-1]; h = max(a.k[ka[-1]]['hop'][3] - a.k[ka[-1]]['hop'][1], 1); da = lambda x, ks: (tam(x.k[ks[-1]]) - tam(x.k[ks[0]])) / max(ks[-1] - ks[0], 1)
    return float(np.hypot(*(tam(a.k[ka[-1]]) + (da(a, ka) + da(b, kb)) / 2 * min(g, 24) - tam(b.k[kb[0]])))) / h


def _noi_trong_cu(vet):
    """Gộp các vết của cùng một người trong một cú máy, kể cả chỗ cắt nhảy không đổi khung cảnh. Trả [[vết], độ chắc]."""
    vet = sorted((v for v in tach_vet(vet) if len(v.k) >= 5), key=lambda v: -len(v.k)); nhom = []
    for v in vet:
        m = v.mau_giua(); d = []
        for n in nhom:
            if any(set(u.k) & set(v.k) or (u.cu == v.cu and min(u.k) < max(v.k) and min(v.k) < max(u.k)) for u in n[0]): d.append(1e9); continue
            x = min(khac_mau(u.mau_giua(), m) for u in n[0])
            for u in n[0]:                                  # cùng cú máy: đứt đoạn ngắn ở cùng chỗ thì gần như chắc là một người
                if u.cu == v.cu: x += 2.4 * min(4, _noi_tiep(u, v))
            d.append(x)
        j = int(np.argmin(d)) if d else -1
        if j >= 0 and d[j] < 16:
            nhi = sorted(d)[1] if len(d) > 1 else 40.; nhom[j][0].append(v); nhom[j][1] = min(nhom[j][1], float(np.clip(.5 + (nhi - d[j]) / 24, .3, 1)) * (1 if d[j] < 9 else .75))
        else: nhom.append([[v], 1.])
    # đổi sáng tối làm màu áo lệch: hai nhóm nối liền nhau về chỗ đứng trong cùng cú máy thì là một người, trừ khi màu hợp người khác hơn hẳn
    chung = lambda a, b: any(u.cu == v.cu and min(max(u.k), max(v.k)) - max(min(u.k), min(v.k)) > 6 for u in a for v in b);      # gối nhau vài khung là lúc vết cũ sắp mất, vết mới vừa nhận
    mau = lambda a, b: min(khac_mau(u.mau_giua(), v.mau_giua()) for u in a for v in b)
    while True:
        tot = None
        for x in range(len(nhom)):
            for y in range(x + 1, len(nhom)):
                a, b = nhom[x][0], nhom[y][0]
                if chung(a, b): continue
                l = min((_noi_tiep(u, v) + .02 * max(0, max(min(u.k), min(v.k)) - min(max(u.k), max(v.k))) for u in a for v in b if u.cu == v.cu), default=9); m = mau(a, b)
                if l > .45 or m > 30 or any(mau(n[0], k) < m - 8 and not chung(n[0], k) for z, n in enumerate(nhom) if z not in (x, y) for k in (a, b)): continue
                if tot is None or l < tot[0]: tot = l, x, y, m
        if tot is None: break
        _, x, y, m = tot
        for u in nhom[x][0]:
            for v in nhom[y][0]:
                for i in set(u.k) & set(v.k): (u if len(u.k) < len(v.k) else v).k.pop(i)
        for q in (x, y): nhom[q][0][:] = [v for v in nhom[q][0] if v.k]       # gỡ khung trùng có thể làm một vết ngắn rỗng hẳn
        nhom[x] = [nhom[x][0] + nhom[y][0], min(nhom[x][1], nhom[y][1], 1. if m < 16 else .75)]; del nhom[y]
    return nhom


def _ben(vs, cuoi):
    """Chỗ đứng ngang trên hình ở cuối (hoặc đầu) cú máy."""
    k = {i: k['hop'] for v in vs for i, k in v.k.items()}; ks = sorted(k); return float(np.median([(k[i][0] + k[i][2]) / 2 for i in (ks[-12:] if cuoi else ks[:12])]))


def _gan_cu(nhom, nguoi, rong, moi=30., bo_ben=7.):
    """Xét cả cú máy một lượt: nhóm nào là người nào, hay là người mới. Giá = khác áo quần + phạt khi hai người đổi bên trái phải so với lần gần nhất họ đứng chung hình
    (máy quay hai người nói chuyện hầu như luôn giữ bên). Trả (danh sách chỉ số người, -1 là mới; cách hơn thua cách kém sau đó)."""
    def gia(g, p):
        ra = 99.
        for vs in p['cu'].values():
            m = min((khac_mau(u.mau_giua(), v.mau_giua()) for u in g for v in vs), default=40.); a = khac_ao(g, vs); ra = min(ra, .35 * min(m, 60) + 2.2 * a if a is not None else m)
        return ra
    C = [[gia(g, p) for p in nguoi] for g in nhom]; X = [_ben(g, False) for g in nhom]; doi = {}
    for a in range(len(nguoi)):
        for b in range(a + 1, len(nguoi)):
            chung = [k for k in nguoi[a]['cu'] if k in nguoi[b]['cu']]
            if chung: d = _ben(nguoi[a]['cu'][chung[-1]], True) - _ben(nguoi[b]['cu'][chung[-1]], True); doi[a, b] = 0 if abs(d) < .06 * rong else math.copysign(1, d)
    kq = []

    def thu(i, gan, tong):
        if len(kq) > 200000: return
        if i == len(nhom): kq.append((tong, tuple(gan))); return
        for p in range(len(nguoi)):
            if p in gan or C[i][p] >= moi + bo_ben: continue
            phat = 0.
            for h, q in enumerate(gan):
                if q >= 0 and abs(X[i] - X[h]) > .06 * rong: t = doi.get((min(p, q), max(p, q)), 0) * (1 if p < q else -1); phat += bo_ben * (t != 0 and t != math.copysign(1, X[i] - X[h]))
            thu(i + 1, [*gan, p], tong + C[i][p] + phat)
        thu(i + 1, [*gan, -1], tong + moi)
    thu(0, [], 0.); kq.sort(key=lambda k: k[0]); return kq[0][1], [min((k[0] for k in kq if k[1][i] != kq[0][1][i]), default=kq[0][0] + 40) - kq[0][0] for i in range(len(nhom))]


def noi_nguoi(vet, so, cu_khung, rong=640):
    """Gộp các vết thành người. Trả [(danh sách vết, độ chắc)], người có mặt lâu nhất đứng đầu."""
    nguoi = []
    for c in sorted({v.cu for v in vet}):
        nhom = [n for n in _noi_trong_cu([v for v in vet if v.cu == c]) if sum(len(v.k) for v in n[0]) >= 8]; nhom.sort(key=lambda n: -sum(len(v.k) for v in n[0])); nhom = nhom[:7]
        if not nhom: continue
        gan, hon = _gan_cu([n[0] for n in nhom], nguoi, rong) if nguoi else ([-1] * len(nhom), [40.] * len(nhom))
        for n, p, h in zip(nhom, gan, hon):
            chac = min(n[1], float(np.clip(.5 + h / 24, .3, 1)) if nguoi and (p >= 0 or h < 12) else 1.)
            if p < 0: nguoi.append(dict(cu={c: n[0]}, chac=chac))
            else: nguoi[p]['cu'][c] = n[0]; nguoi[p]['chac'] = min(nguoi[p]['chac'], chac)
    nhom = [([v for vs in p['cu'].values() for v in vs], p['chac']) for p in nguoi]; nhom = [n for n in nhom if sum(len(v.k) for v in n[0]) >= 12]
    nhom.sort(key=lambda n: -sum(len(v.k) * (np.median([k['hop'][3] - k['hop'][1] for k in v.k.values()])) ** .5 for v in n[0]))
    return [(sorted(n[0], key=lambda v: v.dau), round(n[1], 2)) for n in nhom[:so]]


# ---------------------------------------------------------------- từ ảnh ra mét
def quanh(x, w, s):
    """Trung bình Gauss có trọng số theo trục khung, s khung; không trễ."""
    r = max(1, int(3 * s)); g = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2); n = len(x); W = w.reshape(n, *w.shape[1:], *([1] * (x.ndim - w.ndim))); tu, mau = np.zeros_like(x), np.zeros_like(W, dtype=float)
    for d, h in zip(range(-r, r + 1), g):
        a, b = max(0, d), min(n, n + d); c, e = max(0, -d), min(n, n - d)
        if b > a: tu[c:e] += h * (x * W)[a:b]; mau[c:e] += h * W[a:b]
    return np.where(mau > 1e-9, tu / np.maximum(mau, 1e-9), x)


def quay_ve(d):
    """Ma trận quay đưa trục nhìn (0, 0, 1) về hướng d; hệ ảnh x phải, y xuống, z ra xa."""
    d = d / np.linalg.norm(d, axis=-1, keepdims=True); y = np.arctan2(d[..., 0], d[..., 2]); x = -np.arcsin(np.clip(d[..., 1], -1, 1)); c, s, a, b = np.cos(y), np.sin(y), np.cos(x), np.sin(x); o = np.zeros_like(c)
    return np.stack([np.stack([c, s * b, s * a], -1), np.stack([o, a, -b], -1), np.stack([-s, c * b, c * a], -1)], -2)


def may_lui(P, W, T, z):
    """Nền to nhỏ dần là do máy tiến lùi theo người, hay do ống kính phóng? Ống kính phóng thì người trên hình cũng to nhỏ đúng theo nền;
    máy chạy lùi trước người đang chạy thì nền thu lại mà người vẫn nguyên cỡ."""
    g = [11, 12, 23, 24]; ok = T[:, g].min(1) > .3; l = np.log(z)
    if ok.sum() < 12 or np.ptp(l[ok]) < .1: return False
    co = lambda X: np.sqrt(((X[:, g, :2] - X[:, g, :2].mean(1, keepdims=True)) ** 2).sum((1, 2))); s = np.log(np.maximum(co(P), 1) / np.maximum(co(W), .05)); x, y = l[ok] - l[ok].mean(), s[ok] - s[ok].mean()
    return float((x * y).sum() / (x * x).sum()) < .5


def dung_mot_vet(v, troi, co, tieu):
    """Một vết -> số liệu theo khung liền (khung mất thì tin = 0), hệ ảnh của khung đầu cú máy, mét."""
    rong, cao = co; i0, i1 = min(v.k), max(v.k); n = i1 - i0 + 1; P, W, T, H, net = np.zeros((n, 33, 2)), np.zeros((n, 33, 3)), np.zeros((n, 33)), np.zeros(n), np.zeros(n); co_mat = np.zeros(n, bool)
    for i, k in v.k.items():
        j = i - i0; P[j], W[j], T[j], H[j], net[j], co_mat[j] = k['p'], k['w'], k['t'], k['hop'][3] - k['hop'][1], k['net'], True
        for b in (0, 1):                                    # bàn tay dò riêng rõ hơn ba mốc tay của dáng
            if 'tay%d' % b in k:
                q, w = k['tay%d' % b]; g = W[j, 15 + b]; W[j, 17 + b], W[j, 19 + b], W[j, 21 + b] = g + w[17] - w[0], g + w[5] - w[0], g + w[2] - w[0]; T[j, [17 + b, 19 + b, 21 + b]] = np.maximum(T[j, [17 + b, 19 + b, 21 + b]], q * .95)
    cs = np.arange(n); ok = np.flatnonzero(co_mat)
    for x in (P, W):                                        # khung mất: nối thẳng, tin vẫn bằng 0
        f = x.reshape(n, -1)
        for c in range(f.shape[1]): f[:, c] = np.interp(cs, ok, f[ok, c])
    # máy quay từ khung đầu vết: góc quay, phóng
    dich = troi[i0:i1 + 1].copy(); dich[0] = (0, 0, 1, 0, 1); z = np.cumprod(dich[:, 2]); lui = may_lui(P, W, T * co_mat[:, None], z); z = np.ones(n) if lui else z; f = tieu * z; ngang, doc, lan = -np.cumsum(dich[:, 0] / f), -np.cumsum(dich[:, 1] / f), np.cumsum(dich[:, 3])
    # khoảng cách: chiếu dáng mét lên ảnh cho khớp nhất. Mạng nhìn người như ở giữa hình nên xoay dáng theo hướng nhìn thật.
    w = T * co_mat[:, None] + 1e-4; w[:, :11] *= .5; w[:, 17:23] *= .3; X = (P - (rong / 2, cao / 2)) / f[:, None, None]; g = [11, 12, 23, 24]; tam = X[:, g].mean(1)
    R = quay_ve(np.c_[tam, np.ones(n)]); Q = np.einsum('nab,njb->nja', R, W); A, B = np.zeros((n, 3, 3)), np.zeros((n, 3))
    for c in (0, 1):                                        # x*(Qz + tz) = Qx + tx
        r = X[..., c] * Q[..., 2] - Q[..., c]; h = np.zeros((n, 33, 3)); h[..., c] = 1; h[..., 2] = -X[..., c]; A += np.einsum('nj,nja,njb->nab', w, h, h); B += np.einsum('nj,nja,nj->na', w, h, r)
    t = np.linalg.solve(A + 1e-9 * np.eye(3), B[..., None])[..., 0]; xau = (t[:, 2] < .3) | (t[:, 2] > 80); co_mat &= ~xau
    if co_mat.any(): t[xau] = np.median(t[co_mat], 0)
    # trục ngang, dọc lấy từ mốc trên ảnh (chắc hơn), chiều sâu lấy từ dáng mét
    sau = Q[..., 2] + t[:, 2:3]; tia = np.stack([X[..., 0] * sau - t[:, :1], X[..., 1] * sau - t[:, 1:2]], -1); k = (np.clip(T, 0, 1) * .8)[..., None]; k[:, 17:23] = 0; Q[..., :2] = Q[..., :2] * (1 - k) + tia * k
    return dict(i0=i0, Q=Q, t=t, T=T * co_mat[:, None], H=H, net=net, co=co_mat, ngang=ngang, doc=doc, lan=lan, f=f, zoom=z, lui=lui, tin_nen=dich[:, 4], trong=(P[..., 0] > 0) & (P[..., 0] < rong) & (P[..., 1] > 0) & (P[..., 1] < cao))


def _chan_dung(Q, T):
    """Bàn chân nào có vẻ đang đứng yên trên đất ở mỗi khung: (khung, bên) đúng sai. Q hệ ảnh, y xuống."""
    c = Q[:, [[27, 29, 31], [28, 30, 32]]].mean(2); thap = c[..., 1]; return (thap > thap.max(1, keepdims=True) - .04) & (T[:, [[27, 29, 31], [28, 30, 32]]].min(2) > .4), c


def ghep_nguoi(vet, troi, co, tieu, cu, N):
    """Các vết của một người -> khop (khung, 33, 3) hệ app, tin, goc, thông tin từng cú máy."""
    i0, i1 = min(min(v.k) for v in vet), max(max(v.k) for v in vet); n = i1 - i0 + 1; K, T, G = np.full((n, 33, 3), np.nan), np.zeros((n, 33)), np.full((n, 3), np.nan); H, net, trong = np.zeros(n), np.zeros(n), np.zeros((n, 33), bool); tt = []; theo_cu = {}
    truoc, nhom = None, 0
    for v in sorted(vet, key=lambda v: min(v.k)):           # cắt nhảy trong cùng khung cảnh: người bỗng ở chỗ khác thì coi như cú máy mới, không cho bay qua
        nhom += truoc is not None and v.cu == truoc.cu and _noi_tiep(truoc, v) > .8; theo_cu.setdefault((v.cu, nhom), []).append(dung_mot_vet(v, troi, co, tieu)); truoc = v
    for c, ds in theo_cu.items():
        goc_chung = None
        for d in ds:
            Q, t = d['Q'], d['t']; loc_giat(Q, d['T'])
            Q = np.concatenate([quanh(Q[..., :2], d['T'] + 1e-3, .8), quanh(Q[..., 2:], d['T'] + 1e-3, 1.5)], -1); giua = Q[:, [23, 24]].mean(1); w = d['co'] * (d['T'][:, [11, 12, 23, 24]].mean(1) + 1e-3)
            sau = quanh(t[:, 2], w, 7.); tia = (t + giua) / (t[:, 2:] + giua[:, 2:]); g = tia * (sau + giua[:, 2])[:, None]; g = np.c_[quanh(g[:, :2], w, 1.), g[:, 2]]; Q = Q - giua[:, None]
            Q, g, kieu = bu_may_quay(Q, g, d); d['Q'], d['g'], d['kieu'] = Q, g, kieu
        ngua, chac = goc_ngang(np.concatenate([d['Q'] for d in ds]), np.concatenate([d['T'] for d in ds])); a, b = math.cos(ngua), math.sin(ngua); R = np.array([[1, 0, 0], [0, a, -b], [0, b, a]])
        for d in ds:
            Q, g = d['Q'] @ R.T, d['g'] @ R.T; Q, g = (np.stack([x[..., 0], x[..., 2], -x[..., 1]], -1) for x in (Q, g)); j = d['i0'] - i0; m = len(Q); K[j:j + m], T[j:j + m], G[j:j + m], H[j:j + m], net[j:j + m], trong[j:j + m] = Q, d['T'], g, d['H'], d['net'], d['trong']
        s = min(d['i0'] for d in ds) - i0; e = max(d['i0'] + len(d['Q']) for d in ds) - i0; g = G[s:e]; ok = ~np.isnan(g[:, 0]); chan = K[s:e, 27:33, 2].min(1) + g[:, 2]
        # mỗi cú máy bắt đầu ở (0, 0). Mặt đất bám theo chỗ thấp nhất của cơ thể trong khoảng hơn một giây quanh đó: máy lia, đường dốc hay đoán sai góc máy không làm người trôi lên chìm xuống, còn cú nhảy vẫn nguyên
        dau = np.flatnonzero(ok)[0]; san = mat_dat(np.minimum(chan, (K[s:e, [15, 16, 23, 24, 25, 26], 2] - (.03, .03, .10, .10, .05, .05)).min(1) + g[:, 2]), ok); 
        G[s:e] = np.c_[g[:, :2] - g[dau, :2], g[:, 2] - san]; tt.append(dict(tu=s, den=e, may=ds[0]['kieu'], ngua=round(math.degrees(ngua), 1), chac_dung=chac))
    cs = np.arange(n); ok = ~np.isnan(G[:, 0])
    for c in range(3): G[:, c] = np.interp(cs, cs[ok], G[ok, c])
    return i0, K, T, G, H, net, tt, trong


def _thang_gan(z, w, s):
    """Đường thẳng khớp nhất quanh mỗi khung (trọng số Gauss s khung nhân w), lấy giá trị ngay tại khung đó."""
    n = len(z); i = np.arange(n, dtype=float); q = np.stack([w, w * i, w * i * i, w * z, w * i * z], 1); r = int(3 * s); g = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2); a, b, c, d, e = np.stack([np.convolve(q[:, k], g)[r:r + n] for k in range(5)])
    t = a * c - b * b; t = np.where(t > 1e-9, t, 1); k = (a * e - b * d) / t; m = d / np.maximum(a, 1e-9); tb = b / np.maximum(a, 1e-9); return m + k * (i - tb)


def mat_dat(z, ok):
    """Độ cao mặt đất theo khung, từ độ cao điểm thấp nhất của người: viền dưới, bám được dốc đều nên chạy lại gần máy không bị trễ."""
    n = len(z); i = np.arange(n); z = np.interp(i, i[ok], z[ok])
    if n < 12: return np.full(n, np.percentile(z, 15))
    f = _thang_gan(z, np.ones(n), 9.)
    for _ in range(25): f = _thang_gan(z, np.where(z < f, 1., .04), 9.)
    return f


def loc_giat(Q, T):
    """Khớp nhảy vọt một hai khung rồi về: kéo về giữa các khung quanh nó và hạ độ tin."""
    n = len(Q)
    if n < 5: return
    d = np.pad(Q, ((2, 2), (0, 0), (0, 0)), mode='edge'); m = np.median(np.stack([d[k:k + n] for k in range(5)]), 0); e = np.linalg.norm(Q - m, axis=-1); v = np.linalg.norm(np.diff(m, axis=0, prepend=m[:1]), axis=-1)
    x = e > .12 + 1.5 * v; Q[x] = m[x]; T[x] *= .4


def bu_may_quay(Q, g, d):
    """Trả lại chuyển động thật khi máy quay lia, đi theo hay phóng. Nền trôi có thể do máy xoay hoặc do máy đi ngang;
    chọn cách nào làm bàn chân đang đứng yên nhất."""
    a, b, l = d['ngang'], d['doc'], d['lan']; di = max(np.ptp(a), np.ptp(b)); phong = np.ptp(d['zoom'])
    if di < .02 and phong < .04 and np.ptp(l) < .02: return Q, g, 'dung_yen'
    if np.median(d['tin_nen']) < .3: return Q, g, 'khong_ro'
    if d['lui']: return Q, g, 'di_theo'                      # nền trôi ngang lúc này là do tâm thu không ở giữa hình, không phải máy xoay: giữ hướng người so với máy
    z = np.median(g[:, 2]); dung, c = _chan_dung(Q, d['T']); v = np.diff(c[..., 0] + g[:, None, 0], axis=0); h = dung[1:] & dung[:-1]; u = np.diff(a)[:, None] * np.ones((1, 2)); D, kieu = z, 'lia'
    # chân đứng yên: v + D*u = 0 với D là khoảng cách tương đương của nền; D = khoảng cách người thì máy xoay, xa hơn thì máy đi ngang
    if np.ptp(a) > .05 and h.sum() > 10 and (np.abs(u[h]).sum() > .03):
        for _ in range(8): w = h / (1 + ((v + D * u) / .015) ** 2); D = float(np.clip(-(w * v * u).sum() / max((w * u * u).sum(), 1e-9), z * .8, z * 6))
        if D > 1.35 * z: kieu = 'di_theo'
    if kieu == 'lia':
        for r, s in ((a, 'y'), (b, 'x')):
            c_, s_ = np.cos(r), np.sin(r); o, i = np.zeros_like(r), np.ones_like(r)
            M = np.stack([np.stack([c_, o, s_], -1), np.stack([o, i, o], -1), np.stack([-s_, o, c_], -1)], -2) if s == 'y' else np.stack([np.stack([i, o, o], -1), np.stack([o, c_, s_], -1), np.stack([o, -s_, c_], -1)], -2)
            Q, g = np.einsum('nab,njb->nja', M, Q), np.einsum('nab,nb->na', M, g)
    else: g = g + np.stack([D * a, D * b, np.zeros_like(a)], -1)
    return Q, g, kieu if di > .02 else 'phong'


def goc_ngang(Q, T):
    """Máy chúc xuống hay ngửa lên bao nhiêu (rad): lúc người đứng thẳng, trục cổ chân tới vai phải thẳng đứng."""
    co, vai, hong = Q[:, [27, 28]].mean(1), Q[:, [11, 12]].mean(1), Q[:, [23, 24]].mean(1); d = lambda x: x / (np.linalg.norm(x, axis=-1, keepdims=True) + 1e-9)
    than, ro = (d(vai - hong) * d(hong - co)).sum(-1), T[:, [11, 12, 23, 24, 27, 28]].min(1) > .45; goi = np.minimum(*[(d(Q[:, 23 + b] - Q[:, 25 + b]) * d(Q[:, 25 + b] - Q[:, 27 + b])).sum(-1) for b in (0, 1)])
    for a, b in ((.955, .8), (.9, .6)):                     # không có lúc đứng thật thẳng thì nới một chút
        x = ro & (than > a) & (goi > b)
        if x.sum() >= 10:
            t = d(vai - co)[x]; g = float(np.median(np.arctan2(t[:, 2], -t[:, 1])))
            if abs(g) < math.radians(45): return g, True
    return math.radians(NGA_SAN), False


# ---------------------------------------------------------------- độ tin, đoạn không dùng được, ghi tệp
def do_tin(K, T, H, net, cao, trong=None):
    """Hạ độ tin đúng sự thật: xương dài ngắn thất thường, người bé, hình mờ. Trả tin mới, và các dấu hiệu theo khung."""
    T = T.copy(); co = T[:, [11, 12, 23, 24]].mean(1) > .2; lech = np.zeros(len(T)); s = 0
    if co.any():
        for a, b in XUONG:
            l = np.linalg.norm(K[:, a] - K[:, b], axis=-1); m = np.nanmedian(l[co]); e = np.nan_to_num(np.abs(l - m) / max(m, .05)); lech += e; s += 1; T[:, b] *= np.exp(-(e / .45) ** 2) * .9 + .1
    lech /= max(s, 1); nho = H < 90; T[nho] *= np.clip(H[nho] / 90, .2, 1)[:, None]
    m = np.median(net[co]) if co.any() else 1.; mo = co & (net < .5 * m); T[mo] *= .6
    # cảnh cận nửa người: vai rõ mà hông ngoài hình thì hông là chỗ suy ra từ thân; để mức vừa đủ dùng kẻo bên nhận tưởng mất người (đoạn này có ghi ở nua_tren)
    ro = T[:, [11, 12]].min(1) > .4; T[:, [23, 24]] = np.where(ro[:, None], np.maximum(T[:, [23, 24]], .35), T[:, [23, 24]])
    # khuất lâu sau bàn, sau người khác nhưng vẫn nằm trong hình: chỗ mạng đoán (ngồi thì vẫn ra chân gập) hơn hẳn bỏ trống, nên nâng vừa đủ để được dùng; các đoạn này vẫn ghi ở nua_tren
    if trong is not None:
        for c in range(11, 33):
            for a, b in doan((T[:, c] < .31) & ro & trong[:, c], 12): T[a:b, c] = .31
    T = np.where((T.max(1) > 0)[:, None], np.maximum(T, .01), T)      # khớp khuất vẫn ghi chỗ đoán, tin gần 0
    # quay phắt từ trước ra sau trong bốn khung là mạng nhầm mặt với lưng chứ không ai quay nhanh thế
    h = np.nan_to_num(K[:, 11, :2] - K[:, 12, :2] + K[:, 23, :2] - K[:, 24, :2]); h = h[:, 0] + 1j * h[:, 1]; lat = np.zeros(len(T), bool)
    if len(h) > 8: g = h[4:] * np.conj(h[:-4]); lat[2:-2] = (np.abs(np.degrees(np.angle(g))) > 125) & (np.abs(g) > .02) & co[4:] & co[:-4]
    return np.clip(np.nan_to_num(T), 0, 1), dict(lech=lech, nho=nho & co, mo=mo, lat=lat)


def doan(m, it):
    """Các đoạn liền có m đúng, dài ít nhất `it` khung."""
    d = np.diff(np.r_[0, m.astype(int), 0]); return [(a, b) for a, b in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)) if b - a >= it]


def nhan_xet(T, dau, i0, tu):
    """Đoạn không dùng được, và đoạn chỉ thấy nửa người trên."""
    than = T[:, [11, 12, 23, 24]]; co = T.max(1) > 0; vai, hong = than[:, :2].min(1), than[:, 2:].min(1); chan = T[:, [25, 26, 27, 28]].mean(1); ra = []
    xau = (vai < .3) | ((hong < .3) & (chan < .3) & (T[:, 11:17].mean(1) < .4)); g = lambda k: round((k + i0) / FPS + tu, 3)
    for a, b in doan(xau, 6):
        s = slice(a, b); ly = 'không thấy người' if co[s].mean() < .3 else 'người quá nhỏ trong hình' if dau['nho'][s].mean() > .5 else 'hình quay mờ' if dau['mo'][s].mean() > .4 else 'bị che hoặc ra khỏi hình'
        ra.append(dict(tu=g(a), den=g(b), ly_do=ly))
    it = ~xau & (chan < .35)
    for a, b in doan(~it, 1):                                # đứt quãng ngắn thì nối lại cho liền
        if b - a < 12 and a > 0 and b < len(it): it[a:b] = ~xau[a:b]
    nua = [dict(tu=g(a), den=g(b)) for a, b in doan(it, 6)]
    return ra, nua, xau


def ngon_tay(vet, i0, n):
    """Độ gập năm ngón (cái, trỏ, giữa, nhẫn, út) mỗi bàn tay: 0 duỗi, 1 nắm, số cuối là độ tin."""
    ra = {}
    for b, ten in ((0, 'T'), (1, 'P')):
        X, W = np.zeros((n, 5)), np.zeros(n)
        for v in vet:
            for i, k in v.k.items():
                if 'tay%d' % b not in k: continue
                q, w = k['tay%d' % b]; W[i - i0] = q
                for j in range(5):
                    c = w[[1, 2, 3, 4]] if j == 0 else w[[0, 1 + 4 * j, 2 + 4 * j, 3 + 4 * j, 4 + 4 * j]]; u = np.diff(c, axis=0); u /= np.linalg.norm(u, axis=1, keepdims=True) + 1e-9
                    X[i - i0, j] = np.clip((np.degrees(np.arccos(np.clip((u[1:] * u[:-1]).sum(1), -1, 1))).sum() - (25 if j else 20)) / (75 if j == 0 else 185), 0, 1)
        if W.any(): X = quanh(X, W + 1e-6, 1.2); ra[ten] = [None if w < .5 else [*np.round(x, 2).tolist(), round(float(w), 2)] for x, w in zip(X, W)]
    return ra


def net_mat(vet, i0, n):
    X, W = np.zeros((n, len(NUT))), np.zeros(n)
    for v in vet:
        for i, k in v.k.items():
            if 'mat' in k: X[i - i0], W[i - i0] = k['mat'], 1
    if W.sum() < 6: return None
    Y = quanh(X, W + 1e-6, 1.); j = NUT.index('nham_mat'); Y[:, j] = X[:, j]           # chớp mắt chỉ vài khung, làm mượt là mất
    return dict(nut=list(NUT), gia_tri=[None if not w else np.round(y, 2).tolist() for y, w in zip(Y, W)])


def bat(video, thu_muc, **tuy):
    """Chạy trọn: trả báo cáo, ghi tệp vào <thu_muc>/dong_tac/."""
    tuy = {**dict(chat='chuan', nguoi=4, goc_nhin=None, tu=0., den=None, tay=True, mat=True, mo_hinh=None), **tuy}; t0 = time.time(); bao(buoc='nap', phan=0)
    th = thieu(tuy['mo_hinh'], chat=tuy['chat'], tay=tuy['tay'], mat=tuy['mat'])
    if th: bao(buoc='thieu', thieu=th); raise Loi('Chưa có bộ nhận dáng người. Hãy mở Cài đặt trong app rồi bấm Cài phần còn thiếu. Còn thiếu: ' + ', '.join(th))
    bo = BoDo(thu_muc_mo_hinh(tuy['mo_hinh']), tuy['chat'], tuy['tay'], tuy['mat']); dai = do_dai(video); den = min(tuy['den'] or 1e9, dai or 1e9) - tuy['tu']; tong = max(1, min(TOI_DA, den * FPS if den < 1e8 else TOI_DA)); lan = [0.]

    def tien(i):
        if time.time() - lan[0] > .5: lan[0] = time.time(); bao(buoc='do_dang', phan=round(min(.97, i / tong), 3))
    cu_san = None; h = os.path.join(thu_muc, 'hinh.json')
    if os.path.isfile(h):                                   # phiên mổ hình đã tìm chỗ cắt thì dùng luôn
        try:
            with open(h, encoding='utf-8') as f: cu_san = {round((float(c['tu']) - tuy['tu']) * FPS) for c in json.load(f)['cu']} - {0}
        except (ValueError, KeyError, TypeError, OSError): cu_san = None
    vet, cu, troi, co, N = theo_nguoi(doc_video(video, tuy['tu'], tuy['den']), bo, tuy, tien, cu_san)
    if N < 2: raise Loi('Video quá ngắn, không đủ hai khung hình.')
    tieu = max(co) / (2 * math.tan(math.radians(tuy['goc_nhin'] or 58) / 2)); ra = os.path.join(thu_muc, 'dong_tac'); os.makedirs(ra, exist_ok=True); bao(buoc='ghep', phan=.98)
    for n in os.listdir(ra):
        if n.endswith('.dongtac.json') and n.split('.')[0].isdigit(): os.remove(os.path.join(ra, n))       # kết quả lần chạy trước của chính bước này
    nguoi = []
    for so, (vs, chac) in enumerate(noi_nguoi(vet, tuy['nguoi'], cu, co[0]), 1):
        i0, K, T, G, H, net, tt, trong = ghep_nguoi(vs, troi, co, tieu, cu, N); T, dau = do_tin(K, T, H, net, co[1], trong)
        for d in tt: dau['lat'][max(0, d['tu'] - 4):d['tu'] + 4] = False      # đổi góc máy thì hướng người đổi là đúng
        xau, nua, _ = nhan_xet(T, dau, i0, tuy['tu']); n = len(K); g = lambda k: round((k + i0) / FPS + tuy['tu'], 3)
        kh = [[None if t < .005 or np.isnan(p[0]) else [*np.round(p, 3).tolist(), round(float(t), 2)] for p, t in zip(a, b)] for a, b in zip(K, T)]
        cho = {k: (q['hop'][0] + q['hop'][2]) / 2 / co[0] for v in vs for k, q in v.k.items()}; dau_cu = lambda d: [cho[k] for k in range(i0 + d['tu'], i0 + d['den']) if k in cho][:10]      # lúc mới vào cú đứng ở đâu trên hình, 0 mép trái, 1 mép phải: để biết ai là ai
        thong = [dict(tu=g(d['tu']), den=g(d['den']), may=d['may'], ngua=d['ngua'], chac_dung=d['chac_dung'], ngang_hinh=round(float(np.median(dau_cu(d) or [.5])), 3)) for d in sorted(tt, key=lambda d: d['tu'])]; ty = lambda ds: round(sum(d['den'] - d['tu'] for d in ds) * FPS / n, 3)
        d = dict(loai='ntv_dong_tac', phien_ban=1, ten=f'Người {so}', fps=FPS, he_truc='app', khop=kh, goc=np.round(G, 3).tolist(), lap=False, guong=False, nguon='bắt từ video', bat_dau=g(0), cu=thong, khong_dung=xau, nua_tren=nua)
        if tuy['tay'] and (q := ngon_tay(vs, i0, n)): d['ngon'] = q
        if tuy['mat'] and (q := net_mat(vs, i0, n)): d['net_mat'] = q
        tep = os.path.join(ra, f'{so}.dongtac.json')
        with open(tep + '.tam', 'w', encoding='utf-8') as f: json.dump(d, f, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
        os.replace(tep + '.tam', tep); lech = float(np.median(dau['lech'][T.max(1) > 0])) if (T.max(1) > 0).any() else 1.
        nua_ca = ty(nua) > .6; nguoi.append(dict(so=so, tep=f'dong_tac/{so}.dongtac.json', bat_dau=g(0), dai=round(n / FPS, 3), tin=round(float(T[:, 11:17].mean() if nua_ca else T[:, 11:].mean()), 2), chac_dung_nguoi=chac, dung_duoc=round(max(0., 1 - ty(xau)), 3), xuong_lech=round(lech, 3), nho=round(float(dau['nho'].mean()), 2), nham_truoc_sau=len(doan(dau['lat'], 1)), khong_dung=xau, nua_tren=nua, cu=thong, ngon_tay='ngon' in d, net_mat='net_mat' in d))
    ghi = []
    if not nguoi: ghi.append('Không tìm thấy người nào đủ rõ trong video. Với hình vẽ hoạt hình, bộ nhận dáng thường không nhận ra.')
    for p in nguoi:
        if p['nham_truoc_sau']: ghi.append(f"Người {p['so']}: có lúc không phân biệt được mặt trước hay sau lưng (bị che hoặc ở xa), nên xem lại trước khi dùng.")
        if p['tin'] < .45 or p['xuong_lech'] > .22: ghi.append(f"Người {p['so']}: dáng bắt được không chắc (có thể là hình vẽ, thú, hoặc bị che nhiều), nên chọn động tác có sẵn.")
        elif p['nho'] > .5: ghi.append(f"Người {p['so']}: đứng quá xa máy nên dáng và quãng đi chỉ gần đúng.")
        if p['chac_dung_nguoi'] < .7: ghi.append(f"Người {p['so']}: có đoạn quần áo giống người khác nên có thể lẫn, hãy xem lại.")
    if N >= TOI_DA: ghi.append('Video dài hơn 5 phút, app chỉ bắt động tác 5 phút đầu.')
    kq = dict(loai='ntv_bao_cao_dong_tac', phien_ban=1, fps=FPS, so_khung=N, dai=round(N / FPS, 3), cu=[round(c / FPS + tuy['tu'], 3) for c in cu], nguoi=nguoi, ghi_chu=ghi, chat=tuy['chat'], mat_giay=round(time.time() - t0, 1))
    with open(os.path.join(ra, 'bao_cao.json'), 'w', encoding='utf-8') as f: json.dump(kq, f, ensure_ascii=False, indent=1, allow_nan=False)
    bao(buoc='xong', phan=1, so_nguoi=len(nguoi), ghi_chu=ghi); return kq


def main(a):
    for f in (sys.stdout, sys.stderr): f.reconfigure(encoding='utf-8', errors='replace')
    try:
        if a[:1] == ['--tai']: tai_mo_hinh(*a[1:2]); return 0
        if a[:1] == ['--kiem']: t = thieu(*a[1:2]); bao(buoc='kiem', thieu=t); return 1 if t else 0
        k, vt, i = {}, [], 0
        while i < len(a):
            t = a[i].lstrip('-') if a[i].startswith('--') else None
            if t in ('khong_tay', 'khong_mat'): k[t[6:]] = False
            elif t in ('chat', 'nguoi', 'goc_nhin', 'tu', 'den', 'mo_hinh') and i + 1 < len(a): i += 1; k[t] = {'nguoi': int, 'goc_nhin': float, 'tu': float, 'den': float}.get(t, str)(a[i])
            elif t is None: vt.append(a[i])
            else: raise Loi(f'Không hiểu tuỳ chọn {a[i]}')
            i += 1
        if len(vt) != 2 or k.get('chat', 'chuan') not in ('nhanh', 'chuan', 'ky'): raise Loi('Cách dùng: cover_dong_tac.py <video> <thư mục ra> [--chat nhanh|chuan|ky]')
        bat(*vt, **k); return 0
    except Loi as e: bao(buoc='loi', loi=str(e)); return 1
    except MemoryError: bao(buoc='loi', loi='Máy hết bộ nhớ khi bắt động tác. Hãy tắt bớt ứng dụng rồi thử lại.'); return 1
    except Exception as e:
        import traceback; traceback.print_exc(); bao(buoc='loi', loi=f'Bắt động tác bị lỗi ngoài dự tính: {type(e).__name__}: {e}'); return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
