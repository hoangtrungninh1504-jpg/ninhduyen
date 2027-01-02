"""Xuất cảnh cho máy vẽ nhanh (WebGL): canh.json + canh.bin, thêm vài ảnh PNG nhỏ cạnh đó.

    xuat_nhanh.che_do_nhe()                      # gọi TRƯỚC khi dựng cảnh: không sinh sợi lông
    p = tao(); p.hoan_tat()
    xuat_nhanh.xuat_canh(p, thu_muc, 1920, 1080)

ĐỊNH DẠNG (little endian, mọi khối thẳng hàng 4 byte; "off" = vị trí byte trong canh.bin; mét, Z lên, thuận tay phải).
Mọi màu trong json và bin là tuyến tính; ảnh PNG là sRGB.
  {phien_ban, fps, khung:N, rong, cao, khung_dau (số khung của các đoạn trước cùng bối cảnh, để gió chạy nối tiếp)}      có hiệu ứng chuyển cảnh thì thêm khung_that (số khung thường, phần còn lại là hình
      thêm), gio [giờ của từng hình, tính bằng khung], theo [khung thường cùng cú máy với từng hình thêm]; xem chuyen_canh.py
  may {vi_tri:off N*3, quat:off N*4 (xyzw, máy nhìn về -Z, trên là +Y như Blender và three), fov_doc:off N,
       net:off N (mét từ máy tới chỗ lấy nét, 0 = không có), mo:off N (khẩu độ f, càng nhỏ hậu cảnh càng mờ, 0 = nét đều), cat:[khung đầu của mỗi cú máy]}
  mat_troi {huong (tới mặt trời), mau, manh}     manh = W/m2 của Blender: màu ra = mau_vat/pi * mau*manh * cos
  troi {dinh, chan, manh, moc:[[z, [r,g,b]], ...], nen:{mau, manh}}
      moc: màu trời theo z của hướng nhìn (tăng dần, nội suy thẳng, đã nhân manh); nen: ánh sáng môi trường đều
      khi chiếu vật: màu ra thêm mau_vat * nen.mau * nen.manh
  luoi [{ten, dinh:{pos:off f32x3, nor:off f32x3, mau:off f32x4, uv:off f32x2 | null, n}, chi_so:{off, n} uint32,
         nhom:[{bat_dau, so, vat_lieu}] (theo chỉ số), bien_dang:[{ten, pos:off, nor:off}] (độ lệch f32x3),
         tam:[x,y,z], ban_kinh (cầu bao, đã tính cả biến dạng),
         luoi_xa: chỉ số lưới thưa (nó có thể lại có luoi_xa thưa hơn nữa) | vắng, xa_tu: từ khoảng cách này (m, khi tỉ lệ = 1) lưới thưa lệch dưới ~1,5 điểm ảnh ở 1080p}]
  vat_lieu [{ten, mau, nham, kim_loai, phat_sang, phu_bong, dung_mau_dinh, anh, loai, tham_so}]
      dung_mau_dinh: màu gốc = dinh.mau.rgb, thay cho mau. Màu sắc nét (sơn xe, vạch đường, con ngươi, mảng cỏ) đã được
      CẮT thẳng vào lưới nên chỉ cần màu đỉnh, không cần shader riêng.
      anh: tên PNG cạnh canh.json, lặp theo uv, nhân với mau (thường là trắng).
      tham_so.mot_mat    true: ảnh chỉ thấy từ mặt trước (hình cắt theo nền trong suốt)
      tham_so.sang_dinh  true: phần phát sáng nhân thêm dinh.mau.a (tròng mắt thú), lưới đó không có phần trời thấy được
      dinh.mau.a ở lưới nhân vật (dong): phần bầu trời đỉnh đó thấy được, 0..1 (gầm, miệng, hốc bánh thì tối)
      tham_so.bong       độ phản chiếu (Specular IOR Level của Blender, .5 là mặc định)
      tham_so.tu_sang    phát sáng = tu_sang * màu gốc (thay cho phat_sang)
      tham_so.theo_sang  true: nhân phần phát sáng với dong.tham_so.sang của khung hiện tại
      loai 'mat' mắt, có lớp bóng; 'nuoc'; 'bien' mặt biển, kênh thứ tư của màu đỉnh = (độ sâu + 1) / 5; 'kinh' kính trong (mau = màu nhuộm phía sau, phản chiếu Fresnel 1.5); 'long' lông
  vat [{luoi, ma_tran:off so*16 (theo cột), so, mau:off so*4 | vắng, kieu_mau:'tron'|'nhan', bong:false | vắng (không đổ bóng), gio:{kieu, bien, z0, z1, vong, giay} | vắng (đung đưa, xem bc_chung.py)}]
      'tron': màu gốc = mix(mau_ban_sao.rgb, dinh.mau.rgb, dinh.mau.a);  'nhan': dinh.mau.rgb * mau_ban_sao.rgb
  dong [{luoi, ma_tran:off N*16 (theo cột), an:null, bien_dang:{ten: off N}, tham_so:{sang: off N}}]
      nen: 'xe' | 'vat' | vắng: vật của bối cảnh tự chuyển động (xe trên phố phụ, cối xay, thuyền, mây), tô như vật tĩnh; mau:[r,g,b] như 'tron' ở trên
      xuong: {so: số xương, ma_tran: off N*so*12 (3 hàng 4 cột mỗi xương, trong hệ của vật)} | vắng: da biến dạng theo xương, xem da_xuong.py;
      lưới của nó có xuong:{chi_so: off n*4 uint8, trong: off n*4 uint8 chia 255}, ban_kinh đã tính cả lúc cử động
  long [{luoi, dai:off f32 mỗi đỉnh (m), huong:off f32x3 mỗi đỉnh (tiếp tuyến mặt da), theo: chỉ số trong dong, lop, vat_lieu}]
      điểm lông ở mức s (0 gốc..1 ngọn): p + dai*(nor*(.62*s - .22*s*s) + huong*(.25*s + .6*s*s))
  den [{ma_tran:off N*16 (chiếu về -Z), manh:off N (W), mau, goc (rad, cả góc), mem}]   đèn pha rọi, chỉ có khi bật
hieu_ung: hạt, chữ, số liệu màn hình; định dạng ở đầu nguon/hieu_ung.py. Vắng mặt khi tắt hiệu ứng.
Mọi ma trận có định thức dương. Lưới có cả mặt hở (cỏ, chén mắt): nên vẽ hai mặt.
"""
import json, math, os, re, struct, sys, threading, time, zlib
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import da_xuong, hieu_ung, kho_tinh
F32 = '<f4'


def che_do_nhe(bat=True):
    """Dựng cảnh không có sợi lông. Máy vẽ nhanh dùng độ dài và hướng lông ghi sẵn trên lưới da."""
    import thu
    thu.BO_LONG = bool(bat)


# ───────────────────────── nhiễu của Blender, tính bằng numpy ─────────────────────────
def _xoay(x, k): return (x << np.uint32(k)) | (x >> np.uint32(32 - k))


def _bam(x, y, z=None):
    h = np.uint32((0xdeadbeef + ((2 if z is None else 3) << 2) + 13) & 0xffffffff)
    a, b, c = h + x, h + y, (np.full_like(x, h) if z is None else h + z)
    c ^= b; c -= _xoay(b, 14); a ^= c; a -= _xoay(c, 11); b ^= a; b -= _xoay(a, 25); c ^= b; c -= _xoay(b, 16)
    a ^= c; a -= _xoay(c, 4); b ^= a; b -= _xoay(a, 14); c ^= b; c -= _xoay(b, 24)
    return c


def so_ngau(ten):
    """Object Info > Random của Cycles: băm tên vật thể."""
    h = 0
    for c in ten.encode(): h = (h * 37 + c) & 0xffffffff
    return float(_bam(np.array([h], 'u4'), np.zeros(1, 'u4'))[0]) / 0xffffffff


def _perlin(p):
    i = np.floor(p); f = p - i; i = i.astype(np.int64).astype(np.uint32); u = f * f * f * (f * (f * 6 - 15) + 10); g = []
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = _bam(i[:, 0] + np.uint32(dx), i[:, 1] + np.uint32(dy), i[:, 2] + np.uint32(dz)) & 15
                x, y, z = f[:, 0] - dx, f[:, 1] - dy, f[:, 2] - dz
                a = np.where(h < 8, x, y); b = np.where(h < 4, y, np.where((h == 12) | (h == 14), x, z))
                g.append(np.where(h & 1, -a, a) + np.where(h & 2, -b, b))
    t = lambda a, b, k: a + (b - a) * k
    q = [t(g[k], g[k + 4], u[:, 0]) for k in range(4)]
    return t(t(q[0], q[2], u[:, 1]), t(q[1], q[3], u[:, 1]), u[:, 2]) * .982


def _lech(hat):
    b = lambda x: struct.unpack('<I', struct.pack('<f', x))[0]
    return np.array([100 + 100 * float(_bam(np.array([b(hat)], 'u4'), np.array([b(float(k))], 'u4'))[0]) / 0xffffffff for k in range(3)])


def nhieu(p, ti_le, meo=0.):
    p = np.asarray(p, float) * ti_le; i, k = _gop(_khoa(np.round(p * 4096)))      # mỗi đỉnh lặp ở chừng 6 góc tam giác: tính một lần
    def mot(q):
        if meo: q = q + np.stack([_perlin(q + _lech(float(j))) for j in range(3)], 1) * meo
        return _perlin(q) * .5 + .5
    q = np.array_split(p[i], max(1, len(i) // 64000))      # numpy nhả khoá nên chạy được nhiều luồng; khúc nhỏ hơn thì các luồng giành khoá nhau, chậm hơn cả một luồng
    if len(q) == 1: return mot(q[0])[k]
    with ThreadPoolExecutor(min(4, os.cpu_count() or 1)) as t: return np.concatenate(list(t.map(mot, q)))[k]


# ───────────────────────── đọc cây node bằng numpy ─────────────────────────
def _r(x): return x.sum(-1, keepdims=True) if getattr(x, 'ndim', 0) == 2 and x.shape[1] == 3 else x
def _cot(x, k): return np.broadcast_to(np.asarray(x, float).reshape(-1, 1) if np.ndim(x) == 1 and np.shape(x) != (k,) else x, (np.shape(x)[0] if np.ndim(x) == 1 and np.shape(x) != (k,) else 1, k))
def _so(x):
    """Về số vô hướng: hằng số hoặc mảng (n,)."""
    x = np.asarray(x, float)
    return x @ np.array([.2126, .7152, .0722]) if x.ndim == 2 or x.shape == (3,) else x


def _mau(x):
    x = np.asarray(x, float)
    return x[:, None].repeat(3, 1) if x.ndim == 1 and x.shape != (3,) else np.full(3, float(x)) if x.ndim == 0 else x


def _tron(f, a, b):
    f = np.asarray(f, float); return a + (b - a) * (f[:, None] if f.ndim == 1 and np.ndim(a) + np.ndim(b) > 0 and max(np.ndim(a), np.ndim(b)) >= 1 and (np.shape(a)[-1:] == (3,) or np.shape(b)[-1:] == (3,)) else f)


def _muot(t): return t * t * (3 - 2 * t)


def _hsv(c, dh, ds, dv):
    c = np.atleast_2d(np.asarray(c, float)); v = c.max(1); d = v - c.min(1); s = np.where(v > 0, d / np.maximum(v, 1e-9), 0); q = np.maximum(d, 1e-9)
    h = np.where(v == c[:, 0], (c[:, 1] - c[:, 2]) / q, np.where(v == c[:, 1], 2 + (c[:, 2] - c[:, 0]) / q, 4 + (c[:, 0] - c[:, 1]) / q)) / 6
    h = (h + dh) % 1; s = np.clip(s * ds, 0, 1); v = v * dv; k = (np.array([5., 3., 1.])[None] + h[:, None] * 6) % 6
    return v[:, None] * (1 - s[:, None] * np.clip(np.minimum(k, 4 - k), 0, 1))


class Doc:
    """Tính giá trị các ổ cắm của một cây node tại n điểm. diem: P (thế giới), O (vật), N (pháp tuyến), uv, tt(tên)."""
    def __init__(s, cay, diem=None, co_dinh=None):
        s.cay, s.d, s.kho, s.giu = cay, diem or {}, {}, co_dinh or {}
        s.dk, s.cung, s.gon = {}, set(), False      # gon: mảng màu theo nhiễu cũng cắt mép gọn
        if cay.animation_data:
            for f in cay.animation_data.drivers: s.dk[f.data_path] = f.driver
        s.noi = {}
        for l in cay.links: s.noi[l.to_socket.as_pointer()] = l.from_socket

    def vao(s, o):
        """Giá trị ở một ổ cắm vào."""
        k = s.noi.get(o.as_pointer())
        if k is not None: return s.ra(k)
        return s._mac(o)

    def _mac(s, o):
        if s.dk:
            d = s.dk.get(o.path_from_id('default_value'))
            if d: return float(eval(d.expression, {'__builtins__': {}, 'max': max, 'min': min, 'abs': abs}, {v.name: .5 for v in d.variables}))    # nút 'sang' ở mức .5
        v = o.default_value
        return np.array(v[:3], float) if hasattr(v, '__len__') else float(v)

    def ra(s, o):
        k = o.as_pointer()
        if k in s.giu: return s.giu[k]
        if k not in s.kho: s.kho[k] = s._tinh(o)
        return s.kho[k]

    def _tinh(s, o):
        n = o.node; t = n.bl_idname; I = n.inputs; v = lambda i: s.vao(I[i])
        if t == 'ShaderNodeMath':
            a, b, c = (_so(v(i)) for i in range(3)); op = n.operation
            r = {'ADD': lambda: a + b, 'SUBTRACT': lambda: a - b, 'MULTIPLY': lambda: a * b, 'DIVIDE': lambda: np.where(b == 0, 0, a / np.where(b == 0, 1, b)),
                 'MULTIPLY_ADD': lambda: a * b + c, 'LESS_THAN': lambda: (a < b) * 1., 'GREATER_THAN': lambda: (a > b) * 1., 'ABSOLUTE': lambda: np.abs(a),
                 'MAXIMUM': lambda: np.maximum(a, b), 'MINIMUM': lambda: np.minimum(a, b), 'FRACT': lambda: a - np.floor(a), 'MODULO': lambda: np.fmod(a, b),
                 'SQRT': lambda: np.sqrt(np.maximum(a, 0)), 'ARCCOSINE': lambda: np.arccos(np.clip(a, -1, 1)), 'ARCTAN2': lambda: np.arctan2(a, b),
                 'SINE': lambda: a * 0., 'POWER': lambda: np.power(np.maximum(a, 0), b)}[op]()      # SINE chỉ dùng cho tia mống mắt quá mảnh: bỏ
            return np.clip(r, 0, 1) if n.use_clamp else r
        if t == 'ShaderNodeMix':
            mau = n.data_type == 'RGBA'; f = np.clip(_so(v(0)), 0, 1); a, b = (_mau(v(6)), _mau(v(7))) if mau else (_so(v(2)), _so(v(3)))
            return _tron(f, a, a * b if mau and n.blend_type == 'MULTIPLY' else b)
        if t == 'ShaderNodeMapRange':
            x, a, b, c, d = (_so(v(i)) for i in range(5)); k = (x - a) / np.where(b == a, 1, b - a)
            if n.as_pointer() in s.cung: k = (k > .5) * 1.
            elif n.interpolation_type == 'SMOOTHSTEP': k = _muot(np.clip(k, 0, 1))
            elif n.clamp: k = np.clip(k, 0, 1)
            return c + (d - c) * k
        if t == 'ShaderNodeValToRGB':
            x = _so(v(0)); e = n.color_ramp.elements; p = [q.position for q in e]
            return np.stack([np.interp(x, p, [q.color[i] for q in e]) for i in range(3)], -1)
        if t == 'ShaderNodeAttribute':
            c = s.d['tt'](n.attribute_name)
            if o.name == 'Alpha': return c[:, 3] if c.ndim == 2 and c.shape[1] == 4 else np.ones(len(c))
            return _so(c[:, :3]) if o.name == 'Fac' and c.ndim == 2 else c[:, :3] if c.ndim == 2 else c
        if t == 'ShaderNodeTexNoise':
            if I['Detail'].default_value > 0: return .5          # nhiễu vụn: phong cách game bỏ hẳn
            return nhieu(v('Vector'), I['Scale'].default_value, I['Distortion'].default_value)
        if t == 'ShaderNodeSeparateXYZ': return np.asarray(v(0))[..., 'XYZ'.index(o.name)]
        if t == 'ShaderNodeCombineXYZ': return np.stack(np.broadcast_arrays(*(_so(v(i)) for i in range(3))), -1)
        if t == 'ShaderNodeVectorMath':
            a = np.asarray(v(0))
            if n.operation == 'NORMALIZE': return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)
            if n.operation == 'LENGTH': return np.linalg.norm(a, axis=-1)
            if n.operation == 'ADD': return a + v(1)
        if t == 'ShaderNodeTexCoord': return s.d['O' if o.name == 'Object' else 'P']
        if t == 'ShaderNodeNewGeometry': return s.d['P' if o.name == 'Position' else 'N']
        if t == 'ShaderNodeUVMap': return np.c_[s.d['uv'], np.zeros(len(s.d['uv']))]
        if t == 'ShaderNodeHueSaturation': return _hsv(_mau(v('Color')), _so(v('Hue')) - .5, _so(v('Saturation')), _so(v('Value')))
        if t == 'ShaderNodeObjectInfo': return s.d.get('ngau', .5) if o.name == 'Random' else np.ones(3)
        if t == 'ShaderNodeValue': return s._mac(o)
        if t == 'ShaderNodeRGB': return s._mac(o)
        raise NotImplementedError(t)

    # ---- tìm các đường cắt: nơi màu đổi đột ngột
    def _nguon(s, o): return s.noi.get(o.as_pointer())

    def _day(s, o, muc):
        """Đẩy các mức cắt ngược qua phép toán khả nghịch về trường gốc trơn nhất. Trả về (ổ ra, [mức], [chu kỳ])."""
        n = o.node
        if n.bl_idname == 'ShaderNodeMath':
            op = n.operation; a, b = s._nguon(n.inputs[0]), s._nguon(n.inputs[1])
            if op == 'ABSOLUTE' and a is not None: return s._day(a, [k for m in muc if m >= 0 for k in ((m, -m) if m else (0.,))])
            if op in ('ADD', 'SUBTRACT', 'MULTIPLY', 'DIVIDE') and (a is None) != (b is None) and not (op in ('SUBTRACT', 'DIVIDE') and a is None):
                k = s._mac(n.inputs[1] if b is None else n.inputs[0]); f = {'ADD': lambda m: m - k, 'SUBTRACT': lambda m: m + k, 'MULTIPLY': lambda m: m / k, 'DIVIDE': lambda m: m * k}[op]
                if op != 'MULTIPLY' or k: return s._day(b if a is None else a, [f(m) for m in muc])
            if op in ('FRACT', 'MODULO') and a is not None and (op == 'FRACT' or b is None):
                ck = 1. if op == 'FRACT' else s._mac(n.inputs[1]); x = s.ra(a); lo, hi = math.floor(np.min(x) / ck), math.ceil(np.max(x) / ck)
                if hi - lo < 400: s.vach = op == 'FRACT'; return s._day(a, [ck * (i + m) for i in range(lo, hi + 1) for m in [0.] + [q / ck for q in muc]])
        return o, muc

    def cat(s, goc):
        """{ổ ra: (giá trị, mức, có phải thớ đá không)} cho mọi chỗ gãy đi tới các ổ cắm goc."""
        ds, tham, xet = {}, set(), [k for k in map(s._nguon, goc) if k is not None]
        while xet:
            o = xet.pop(); n = o.node
            if n.as_pointer() in tham: continue
            tham.add(n.as_pointer()); xet += [k for k in map(s._nguon, n.inputs) if k is not None]; t = n.bl_idname; muc = hep = None
            if t == 'ShaderNodeMath' and n.operation == 'LESS_THAN' and s._nguon(n.inputs[1]) is None: muc = [s._mac(n.inputs[1])]
            elif t == 'ShaderNodeMapRange' and s._nguon(n.inputs[1]) is None: muc = [s._mac(n.inputs[1]), s._mac(n.inputs[2])]; hep = abs(muc[1] - muc[0])
            elif t == 'ShaderNodeValToRGB': muc = [e.position for e in n.color_ramp.elements if 0 < e.position < 1]
            k = s._nguon(n.inputs[0]) if muc else None
            if k is None or k.node.bl_idname == 'ShaderNodeObjectInfo' or s._phap(k): continue
            x = s.ra(k)
            if np.ndim(x) == 0 or (hep and (hep > .15 * np.ptp(x) or k.node.bl_idname == 'ShaderNodeTexNoise' and not (s.gon and hep < .08))): continue      # mép mềm: màu đỉnh là đủ
            if hep and (hep < .015 * np.ptp(x) or s.gon and k.node.bl_idname == 'ShaderNodeTexNoise'): s.cung.add(n.as_pointer()); muc = [sum(muc) / 2]      # mép gần như sắc: một đường cắt
            s.vach = False; g, m = s._day(k, muc); ds.setdefault(g.as_pointer(), (g, [], s.vach or (s.gon and k.node.bl_idname == 'ShaderNodeTexNoise' and 'nhieu')))[1].extend(m)
        return {p: (np.asarray(s.ra(g), float), sorted(set(round(q, 6) for q in m)), v) for p, (g, m, v) in ds.items()}

    def _phap(s, o):
        n = o.node
        if n.bl_idname == 'ShaderNodeSeparateXYZ': k = s._nguon(n.inputs[0]); return k is not None and k.node.bl_idname == 'ShaderNodeNewGeometry' and k.name == 'Normal'
        return False


def chia_nho(D, may, cat_=None):
    """Chia đôi cạnh quá dài so với khoảng cách tới đường máy đi, để mảng màu theo nhiễu có đủ điểm. Chỉ xét từng cạnh
    nên hai tam giác chung cạnh luôn chia giống nhau, không hở. cat_: trường chuyển tiếp hẹp (mép cát) cần lưới mịn hơn."""
    from scipy.spatial import cKDTree
    may = cKDTree(np.asarray(may)[:, :2]); xong = []
    for _ in range(24):
        P = D['P']; a, b = P, P[:, [1, 2, 0]]; L = np.linalg.norm(b - a, axis=2); d = may.query(((a + b) / 2)[..., :2].reshape(-1, 2), workers=-1)[0].reshape(-1, 3)
        th = np.where(d < 420, np.clip(d * .055, 5., 13.), 1e9)
        if cat_: c = D[cat_]; th = np.where((np.abs(c - c[:, [1, 2, 0]]) > .04) & (d < 60), np.maximum(.5, d * .02), th)
        q = np.where(L > th, L, 0); g = q.max(1) > 0
        if not g.all(): xong.append({k: X[~g] for k, X in D.items()})
        if not g.any(): break
        k0 = q[g].argmax(1); h = np.arange(len(k0))[:, None]; th_ = (k0[:, None] + np.arange(3)) % 3; R = {}
        for k, X in D.items(): X = X[g][h, th_]; m = (X[:, 0] + X[:, 1]) / 2; R[k] = np.concatenate([np.stack([X[:, 0], m, X[:, 2]], 1), np.stack([m, X[:, 1], X[:, 2]], 1)])
        D = R
    else: xong.append(D)
    return {k: np.concatenate([x[k] for x in xong]) for k in D}


def cat_tam_giac(D, ten, muc):
    """Cắt mọi tam giác vắt qua các mức của trường D[ten]. D: {tên: (T,3,k) hoặc (T,3)}; các trường khác nội suy thẳng.
    Mỗi vòng, mỗi tam giác bị cắt ở mức giữa trong các mức nó vắt qua, nên vài vòng là hết dù có hàng trăm mức."""
    muc = np.unique(np.asarray(muc, float)); xong = []
    if not len(muc) or not len(D[ten]): return D
    # sai số bám mức: theo khoảng cách hai mức gần nhất, vì trường dài (mét dọc đường, 600 m) thì 1e-4 của cả dải đã là 6 cm, đầu vạch sơn bị nhoè
    e = max(1e-4 * float(np.ptp(D[ten])), 1e-13)
    if len(muc) > 1: e = min(e, 3e-4 * float(np.diff(muc).min()))
    for _ in range(40):
        f = D[ten]; lo, hi = np.searchsorted(muc, f.min(1) + e, 'right'), np.searchsorted(muc, f.max(1) - e, 'left'); lai = hi > lo
        if not lai.all(): xong.append({k: X[~lai] for k, X in D.items()})
        if not lai.any(): break
        q = {k: X[lai] for k, X in D.items()}; m = muc[(lo + hi)[lai] // 2]; f = q[ten]; f = np.where(np.abs(f - m[:, None]) < e, m[:, None], f)
        t, d = f > m[:, None], f < m[:, None]; mot = np.where(t.sum(1) == 1, t.argmax(1), np.where(d.sum(1) == 1, d.argmax(1), 0))      # đỉnh đứng một mình một phía
        hang = np.arange(len(m))[:, None]; th = (mot[:, None] + np.arange(3)) % 3; fv = f[hang, th]; a, b = (np.clip((m - fv[:, 0]) / np.where(fv[:, k] == fv[:, 0], 1, fv[:, k] - fv[:, 0]), 0, 1) for k in (1, 2)); D = {}
        for k, X in q.items():
            X = X[hang, th]; ka, kb = (a[:, None], b[:, None]) if X.ndim == 3 else (a, b); p1 = X[:, 0] + (X[:, 1] - X[:, 0]) * ka; p2 = X[:, 0] + (X[:, 2] - X[:, 0]) * kb
            if k == ten: p1 = p2 = m
            D[k] = np.concatenate([np.stack([X[:, 0], p1, p2], 1), np.stack([p1, X[:, 1], X[:, 2]], 1), np.stack([p1, X[:, 2], p2], 1)])
        S = np.linalg.norm(np.cross(D['O'][:, 1] - D['O'][:, 0], D['O'][:, 2] - D['O'][:, 0]), axis=1); g = S > 1e-9; D = {k: X[g] for k, X in D.items()}
    else: xong.append(D)
    return {k: np.concatenate([x[k] for x in xong]) for k in D}


# ───────────────────────── ghi khối nhị phân, gộp đỉnh ─────────────────────────
class Tep:
    def __init__(s, f): s.f, s.n = f, 0
    def ghi(s, a, kieu=F32):
        b = np.ascontiguousarray(a, kieu); o = s.n; s.f.write(b.data if b.size else b''); s.n += b.nbytes; return o


_SO = np.array([0x9E3779B97F4A7C15, 0xC2B2AE3D27D4EB4F, 0x165667B19E3779F9, 0xD6E8FEB86659FD93, 0xA0761D6478BD642F, 0xE7037ED1A0B428DB, 0x8EBC6AF09C88C6E3, 0x589965CC75374CC3,
                0x1D8E4E27C47D124F, 0xEB44ACCAB455D165, 0x9FB21C651E98DF25, 0xFF51AFD7ED558CCD, 0xC4CEB9FE1A85EC53, 0xBF58476D1CE4E5B9], np.uint64)


def _khoa(*cot):
    """Băm 64 bit các cột số nguyên."""
    h = None; i = 0
    for c in cot:
        for x in (c.T if c.ndim == 2 else (c,)):
            v = x.astype(np.int64).view(np.uint64) * _SO[i % 14]; v ^= v >> np.uint64(29 + i % 5); h = v if h is None else (h * np.uint64(0x9FB21C651E98DF25)) ^ v; i += 1
    return h


def _gop(h):
    """(chỉ số đại diện, ánh xạ) của các khoá trùng, giữ thứ tự xuất hiện gần đúng."""
    if not len(h): return (np.zeros(0, np.int64),) * 2
    o = np.argsort(h); q = h[o]; b = np.r_[True, q[1:] != q[:-1]]; i = np.minimum.reduceat(o, np.nonzero(b)[0]); k = np.empty(len(h), np.int64); k[o] = np.cumsum(b) - 1
    r = np.argsort(i); v = np.empty_like(r); v[r] = np.arange(len(r)); return i[r], v[k]


def png(tep, a):
    a = np.asarray(a, np.uint8); h, w = a.shape[:2]; k = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    with open(tep, 'wb') as f: f.write(b'\x89PNG\r\n\x1a\n' + k(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + k(b'IDAT', zlib.compress(np.c_[np.zeros((h, 1), 'u1'), a.reshape(h, -1)].tobytes(), 6)) + k(b'IEND', b''))


def srgb(c): c = np.clip(np.asarray(c, float), 0, 1); return np.where(c < .0031308, c * 12.92, 1.055 * c**(1 / 2.4) - .055)


# ───────────────────────── lưới và vật liệu ─────────────────────────
def _lay(tap, ten, k, kieu='f'):
    a = np.empty(len(tap) * k, kieu); tap.foreach_get(ten, a); return a.reshape(-1, k) if k > 1 else a


class Luoi:
    """Lưới đã xử lý: P, N, C (rgba), U (uv hoặc None), T (tam giác), M (vật liệu mỗi tam giác), goc (đỉnh gốc) và K (biến dạng)."""
    __slots__ = 'ten P N C U T M goc K cau X'.split()
    def __init__(s, ten, P, N, C, U, T, M, goc=None, K=None): s.ten, s.P, s.N, s.C, s.U, s.T, s.M, s.goc, s.K, s.cau, s.X = ten, P, N, C, U, T, M, goc, K or {}, None, None
    def bao(s):
        a, b = s.P.min(0), s.P.max(0); t = (a + b) / 2; r = np.linalg.norm(s.P - t, axis=1).max()
        return t, float(r + max([np.linalg.norm(k[0], axis=1).max() for k in s.K.values()] or [0]))
    def doi(s, M):
        """Áp ma trận 4x4 (có thể lật gương)."""
        A = M[:3, :3]; I = np.linalg.inv(A).T; N = s.N @ I.T; N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
        T = s.T[:, ::-1] if np.linalg.det(A) < 0 else s.T
        return Luoi(s.ten, s.P @ A.T + M[:3, 3], N, s.C, s.U, T, s.M, s.goc, {k: (p @ A.T, n @ I.T) for k, (p, n) in s.K.items()})


def _hang_rieng(R):
    """Như np.unique(R, axis=0, return_inverse=True), nhanh hơn nhiều khi phần lớn cột chỉ có một giá trị."""
    k = np.zeros(len(R), np.int64)
    if not len(R): return R, k
    for c in R.T:
        if c.min() != c.max(): u, v = np.unique(c, return_inverse=True); k = k * len(u) + v.ravel()
    _, i, k = (None, np.zeros(1, int), k) if not k.any() else np.unique(k, return_index=True, return_inverse=True); return R[i], k.ravel()


class Xuat:
    def __init__(s, thu_muc, tep): s.may = None; s.tm, s.tep, s.vl, s.vl_so, s.kho_vl, s.luoi, s.kho, s.khoa_dung = thu_muc, tep, [], {}, {}, [], {}, {}

    def them_vl(s, ten, mau=(1, 1, 1), nham=.5, kim=0., sang=(0, 0, 0), bong_phu=0., dinh=True, anh=None, loai='thuong', **ts):
        q = lambda x, b: round(round(float(x) / b) * b, 3)
        d = dict(mau=[round(float(x), 4) for x in mau], nham=q(nham, .05) if nham > .03 else .03, kim_loai=q(kim, .1), phat_sang=[round(float(x), 4) for x in sang], phu_bong=q(bong_phu, .1),
                 dung_mau_dinh=dinh, anh=anh, loai=loai, tham_so={k: v for k, v in ts.items() if v is not None})
        return s._so_vl(ten, d)

    def _so_vl(s, ten, d):
        k = json.dumps(d, sort_keys=True)
        if k not in s.vl_so: s.vl_so[k] = len(s.vl); s.vl.append(dict(ten=ten, **d))
        return s.vl_so[k]

    def vl_dien_vien(s, M):
        """Bản sao của các vật liệu dùng trong M, đánh dấu là của diễn viên để máy vẽ giữ mặt sáng khi đứng trong bóng."""
        ra = np.array(M)
        for i in np.unique(M):
            d = s.vl[int(i)]
            if d['loai'] in ('thuong',) and not d['tham_so'].get('tu_sang'): ra[M == i] = s.them_vl(d['ten'], d['mau'], d['nham'], d['kim_loai'], d['phat_sang'], d['phu_bong'], d['dung_mau_dinh'], d['anh'], d['loai'], **{**d['tham_so'], 'dien_vien': True})
        return ra

    # ---- một vật liệu Blender trên một nhóm tam giác
    def _nhom(s, m, D, tt_ten, cat_duoc):
        """D: trường theo góc (T,3,..): O P N uv và a_<thuộc tính>. Trả về D sau khi cắt, thêm C (T,3,4) và M (T,)."""
        T = len(D['O']); cay = m.node_tree; b = cay and next((n for n in cay.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'), None); ten = m.name.split('.')[0]
        if b is None:
            tr = cay and next((n for n in cay.nodes if n.bl_idname == 'ShaderNodeBsdfTransparent'), None)
            D['C'] = np.ones((T, 3, 4)); D['M'] = np.full(T, s.them_vl(ten, tr.inputs[0].default_value[:3], .03, loai='kinh', dinh=False) if tr else s.them_vl(ten, m.diffuse_color[:3], dinh=False)); return D
        if ten == 'TT_bien': D['C'] = np.concatenate([D['a_Mau'][..., :3], np.clip((D['a_Sau'] + 1) / 5, 0, 1)[..., None]], -1); D['M'] = np.full(T, s.them_vl(ten, nham=.1, loai='bien', bong=.5)); return D      # kênh thứ tư: độ sâu, xem bien.py
        I = b.inputs; ck = next((n for n in cay.nodes if n.bl_idname == 'ShaderNodeTexChecker'), None)
        if ck:          # vỉa hè lát ô: ảnh nhỏ lặp lại
            o = 1 / ck.inputs['Scale'].default_value; f = f'{ten}.png'
            if not os.path.exists(os.path.join(s.tm, f)):
                a, c = (np.round(srgb(ck.inputs[k].default_value[:3]) * 255) for k in ('Color1', 'Color2')); i = np.arange(128) // 64; png(os.path.join(s.tm, f), np.where((i[:, None] == i[None])[..., None], a, c))
            D['uv'] = D['P'][..., :2] / (2 * o); D['C'] = np.ones((T, 3, 4)); D['M'] = np.full(T, s.them_vl(ten, nham=I['Roughness'].default_value, dinh=False, anh=f, bong=round(I['Specular IOR Level'].default_value, 2))); return D
        def diem(D, giu=(), dich=0., cung=()):
            def g(k):
                X = D[k]
                if dich and k not in 'PO': X = X + (X.mean(1, keepdims=True) - X) * dich
                return X.reshape(-1, *X.shape[2:])
            d = Doc(cay, dict(P=g('P'), O=g('O'), N=g('N'), uv=g('uv') if 'uv' in D else None, tt=lambda t: g('a_' + t) if 'a_' + t in D else np.zeros(3 * len(D['O']))), {p: g(k) for k, p in giu}); d.cung = set(cung); return d
        if 'a_kc' in D and ten == 'Soc':      # mép sọc: cắt lưới theo đường đã làm mượt, khỏi răng cưa theo ô lưới
            D = cat_tam_giac(D, 'a_kc', [.5]); g = D['a_kc'].mean(1) > .5; m_ = D['a_Mau']; hai = [m_[(D['a_kc'] < .02) if not q else (D['a_kc'] > .98)] for q in (0, 1)]
            if len(hai[0]) and len(hai[1]): D['a_Mau'] = np.where(g[:, None, None], np.median(hai[1], 0), np.median(hai[0], 0)) * np.ones((1, 3, 1)); T = len(g)
        goc = [I[k] for k in ('Base Color', 'Roughness', 'Metallic', 'Coat Weight', 'Emission Color', 'Emission Strength')]; giu, cung = [], ()
        noi = {l.to_socket.as_pointer(): l.from_socket for l in cay.links}
        dat = ten in ('RungCo', 'RungDuong') and s.may is not None
        if cat_duoc and noi:
            if ten == 'RungCo' and s.may is not None: D = chia_nho(D, s.may, 'a_sac' if 'a_sac' in D else None)
            if ten == 'RungDuong': D['u_'] = D['uv'][..., 0].copy(); D = cat_tam_giac(D, 'u_', [q * k for q in (-1, 1) for k in (5.15, 5.4, 5.85, 6.2, 6.6, 7.8)]); del D['u_']      # mép cỏ lượn cần đủ điểm
            d = diem(D); d.gon = dat; ds = d.cat(goc); cung = d.cung
            for i, (p, (x, muc, vach)) in enumerate(ds.items()): D[f'g{i}'] = np.broadcast_to(x, 3 * len(D['O'])).reshape(-1, 3).copy(); giu.append((f'g{i}', p, muc, vach))
            for k, _, muc, vach in giu:
                # thớ đá chỉ hiện ở mặt dốc; tam giác xa quá lớn thì thôi, khỏi vỡ vụn
                g = (D['N'][..., 2].min(1) < .8) & (np.ptp(D[k], axis=1) < 2.5) if vach is True else np.linalg.norm(D['O'] - D['O'][:, [1, 2, 0]], axis=2).max(1) < 14 if vach else None      # ngoài xa lưới thưa hơn mảng màu: để màu đỉnh
                if g is None or g.all(): D = cat_tam_giac(D, k, muc)
                elif g.any(): a = cat_tam_giac({q: x[g] for q, x in D.items()}, k, muc); D = {q: np.concatenate([x[~g], a[q]]) for q, x in D.items()}
            giu = [(k, p) for k, p, *_ in giu]
        T = len(D['O']); d = diem(D, giu, 1e-3, cung); c = np.broadcast_to(_mau(d.vao(I['Base Color'])), (3 * T, 3)).reshape(T, 3, 3); C = np.ones((T, 3, 4)); C[..., :3] = c
        tr = noi.get(I['Base Color'].as_pointer()); tron = tr is not None and tr.node.bl_idname == 'ShaderNodeMix' and noi.get(tr.node.inputs[6].as_pointer()) is not None and noi[tr.node.inputs[6].as_pointer()].node.bl_idname == 'ShaderNodeObjectInfo'
        if tron: a = d.vao(tr.node.inputs[0]).reshape(T, 3); C[..., :3] = d.vao(tr.node.inputs[7]).reshape(T, 3, 3); C[..., 3] = a      # màu riêng của bản sao để máy vẽ trộn
        # các tham số hằng theo vùng: lấy ở tâm tam giác
        so = lambda k: np.broadcast_to(_so(d.vao(I[k])), 3 * T).reshape(T, 3).mean(1)
        if ten.startswith('Mat_'):      # chỉ tròng mắt sáng, lòng trắng không: mức sáng nằm ở kênh thứ tư của đỉnh
            e = np.broadcast_to(_mau(d.vao(I['Emission Color'])), (3 * T, 3)).reshape(T, 3, 3); C[..., 3] = np.where(C[..., :3].sum(-1) > 1e-3, np.clip((e * c).sum(-1) / np.maximum((c * c).sum(-1), 1e-6), 0, 1), 0)
        R = np.stack([np.round(so('Roughness'), 2), np.round(so('Metallic'), 1), np.round(so('Coat Weight'), 1), np.round(so('Emission Strength'), 3)], 1)
        E = np.broadcast_to(_mau(d.vao(I['Emission Color'])), (3 * T, 3)).reshape(T, 3, 3).mean(1) if R[:, 3].any() else None
        ma, k = _hang_rieng(R); D['M'] = np.empty(T, 'i'); D['C'] = C
        mat = ten.startswith('Mat_') or ten.endswith('_MAT'); loai = 'mat' if mat else 'nuoc' if 'nuoc' in ten.lower() else 'thuong'; sang_dk = bool(d.dk)
        for i, (nh, ki, co, em) in enumerate(ma):
            g = k == i; ts = dict(bong=round(I['Specular IOR Level'].default_value, 2)); ph = (0, 0, 0)
            if em:
                e = E[g] * em; n = C[g][..., :3].mean(1)
                if ten.startswith('Mat_'): ts.update(tu_sang=round(float(em), 2), sang_dinh=True, theo_sang=sang_dk or None)
                elif e.max() > 1e-3:
                    ti = float((e * n).sum() / max((n * n).sum(), 1e-9)); khac = np.ptp(e, axis=0).max() > .02
                    if khac or np.abs(e - n * ti).max() < .02: ts['tu_sang'] = round(ti * (.3 if 'may' in ten.lower() else 1), 2)      # mây: bớt tự sáng để bụng mây có khối, đỉnh vẫn trắng
                    else: ph = e.mean(0)
                    if sang_dk or ten == 'TT_phao': ts['theo_sang'] = True
            D['M'][g] = s.them_vl(ten, nham=nh, kim=ki, sang=ph, bong_phu=co, loai=loai, **ts)
        return D

    def mesh(s, me, M, giu=None):
        """bpy Mesh -> Luoi (nhớ lại theo mesh). giu: chỉ lấy các tam giác này."""
        if me.as_pointer() not in s.kho: s.kho[me.as_pointer()] = s._mesh(me, M, giu)
        return s.kho[me.as_pointer()]

    def _mesh(s, me, M, giu):
        k = me.as_pointer(); me.calc_loop_triangles(); tg = _lay(me.loop_triangles, 'loops', 3, 'i'); mi = _lay(me.loop_triangles, 'material_index', 1, 'i'); dv = _lay(me.loops, 'vertex_index', 1, 'i')
        if giu is not None: tg, mi = tg[giu], mi[giu]
        V = _lay(me.vertices, 'co', 3); N = _lay(me.corner_normals, 'vector', 3); A = {}; tt = set()
        vl = [q for q in me.materials]; dung = sorted(set(np.clip(mi, 0, max(len(vl) - 1, 0)).tolist())); mi = np.clip(mi, 0, max(len(vl) - 1, 0)); uv = None
        for i in dung:
            if vl and vl[i] and vl[i].node_tree:
                for n in vl[i].node_tree.nodes:
                    if n.bl_idname == 'ShaderNodeAttribute': tt.add(n.attribute_name)
                    if n.bl_idname == 'ShaderNodeUVMap' and me.uv_layers: uv = _lay(me.uv_layers.active.data, 'uv', 2)
        for t in tt:
            a = me.attributes.get(t)
            if a is None: continue
            x = _lay(a.data, 'color', 4) if 'COLOR' in a.data_type else _lay(a.data, 'value', 1); A['a_' + t] = x[dv] if a.domain == 'POINT' else x
        khoa = me.shape_keys.key_blocks if me.shape_keys else (); Kh = {kb.name: _lay(kb.data, 'co', 3) for kb in khoa[1:] if kb.name in s.khoa_dung.get(k, (kb.name,))}; giu_dinh = bool(khoa) or me.attributes.get('dai_long') is not None
        tinh = lambda: s._luoi_tho(me, M, V, N, dv, tg, mi, vl, dung, uv, A, tt, Kh, bool(khoa), giu_dinh); ta = [ta_vat_lieu(vl[i]) if vl else '' for i in dung]
        if None in ta: L, ds = tinh(), None      # vật liệu ghi kèm tệp ảnh, hoặc có nút lạ: lần nào cũng tính
        else:
            dat = s.may if s.may is not None and any(vl and vl[i] and vl[i].name.split('.')[0] in ('RungCo', 'RungDuong') for i in dung) else None      # mặt đất chia nhỏ theo đường máy đi
            def rieng():      # bảng vật liệu riêng của lưới này, để kết quả nhớ lại dùng được ở cảnh có bảng khác
                cu = s.vl, s.vl_so; s.vl, s.vl_so = [], {}
                try: q = tinh(); return dict(L={n: getattr(q, n) for n in ('P', 'N', 'C', 'U', 'T', 'M', 'goc', 'K')}, vl=s.vl)
                finally: s.vl, s.vl_so = cu
            r = kho_tinh.nho('luoi', 'xuat_nhanh', (V, N, dv, tg, mi, uv, {n: A[n] for n in sorted(A)}, Kh, bool(khoa), giu_dinh, np.asarray(M, float), dung, ta, dat), rieng); q = r['L']
            so = np.array([s._so_vl(d['ten'], {n: v for n, v in d.items() if n != 'ten'}) for d in r['vl']] or [0], q['M'].dtype); L = Luoi(None, q['P'], q['N'], q['C'], q['U'], q['T'], so[q['M']], q['goc'], q['K'])
        L.ten = me.name; return L

    def _luoi_tho(s, me, M, V, N, dv, tg, mi, vl, dung, uv, A, tt, Kh, khoa, giu_dinh):
        if 'a_Mau' in A and any(vl[i] and vl[i].name.startswith('Soc') for i in dung): A['a_kc'] = _soc(me, A['a_Mau'], dv, tg)
        R = []; W = M[:3, :3]; In = np.linalg.inv(W)      # pháp tuyến thế giới = N @ inv(W)
        for i in dung:
            t = tg[mi == i]; m = vl[i] if vl else None; g = t.ravel(); D = dict(O=V[dv[g]].reshape(-1, 3, 3).astype(float), N=N[t].astype(float), v=dv[t].astype(float))
            D['P'] = D['O'] @ W.T + M[:3, 3]; loc = D['N']; w = loc @ In; D['L'] = loc; D['N'] = w / np.maximum(np.linalg.norm(w, axis=-1, keepdims=True), 1e-9)
            if uv is not None: D['uv'] = uv[t].astype(float)
            for q, x in A.items(): D[q] = x[t].astype(float)
            if m is None: D['C'] = np.full((len(t), 3, 4), .8); D['M'] = np.full(len(t), s.them_vl('Tron'))
            else: D = s._nhom(m, D, tt, not khoa)
            R.append(D)
        co_uv = any(d['M'].size and s.vl[int(q)]['anh'] for d in R for q in np.unique(d['M']))
        n = [d['L'] / np.maximum(np.linalg.norm(d['L'], axis=-1, keepdims=True), 1e-9) for d in R]
        P, N, C, Mv = np.concatenate([d['O'] for d in R]).reshape(-1, 3), np.concatenate(n).reshape(-1, 3), np.concatenate([d['C'] for d in R]).reshape(-1, 4), np.concatenate([d['M'] for d in R])
        U = np.concatenate([d['uv'] if 'uv' in d and s.vl[int(d['M'][0])]['anh'] else np.zeros((len(d['O']), 3, 2)) for d in R if len(d['O'])]).reshape(-1, 2) if co_uv else None
        v0 = np.concatenate([d['v'] for d in R]).ravel()
        cot = [np.round(P * 2e4), np.round(N * 200), np.round(C * 500)] + ([np.round(U * 4096)] if co_uv else []) + ([v0] if giu_dinh else [])
        i, k_ = _gop(_khoa(*cot)); T = k_.reshape(-1, 3); g = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])
        L = Luoi(me.name, P[i], N[i], C[i], U[i] if co_uv else None, T[g], Mv[g], np.round(v0[i]).astype('i'))
        if Kh:
            t3 = dv[tg]; vn = lambda X: s._phap(X, t3); n0 = vn(V)
            for ten, X in Kh.items(): dp = X - V; dn = vn(X) - n0; L.K[ten] = (dp[L.goc], dn[L.goc])
        return L

    @staticmethod
    def _phap(X, t):
        a, b, c = X[t[:, 0]], X[t[:, 1]], X[t[:, 2]]; n = np.cross(b - a, c - a); j = t.ravel(); n = n.repeat(3, 0)
        N = np.stack([np.bincount(j, n[:, i], len(X)) for i in range(3)], 1); return N / np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]

    # ---- ghi
    def ghi(s, L, xa=True, khoi=False):
        """Ghi một lưới, trả chỉ số trong json luoi."""
        r = np.argsort(L.M, kind='stable'); M = L.M[r]; T = L.T[r]; g = tep = s.tep; m, b, n = np.unique(M, return_index=True, return_counts=True); t, bk = L.bao()
        d = dict(ten=L.ten, dinh=dict(pos=g.ghi(L.P), nor=g.ghi(L.N), mau=g.ghi(L.C), uv=g.ghi(L.U) if L.U is not None else None, n=len(L.P)), chi_so=dict(off=g.ghi(T, '<u4'), n=int(T.size)),
                 nhom=[dict(bat_dau=int(b_) * 3, so=int(n_) * 3, vat_lieu=int(m_)) for m_, b_, n_ in zip(m, b, n)], bien_dang=[dict(ten=k, pos=g.ghi(p), nor=g.ghi(q)) for k, (p, q) in L.K.items()],
                 tam=[round(float(x), 4) for x in t], ban_kinh=round(bk, 4))
        if L.X: d['xuong'] = dict(chi_so=g.ghi(L.X[0], 'u1'), trong=g.ghi(L.X[1], 'u1')); d['ban_kinh'] = round(L.X[2], 4)
        j = len(s.luoi); s.luoi.append(d)
        if xa and len(T) > (150 if khoi else 1500) and L.U is None:       # các bậc thưa dần: mỗi bậc phải bớt hẳn tam giác so với bậc trước mới đáng giữ
            tr = d
            for X, o in bac_xa(L, bk, khoi): tr['luoi_xa'] = s.ghi(X, False); tr['xa_tu'] = round(533 * o, 1); tr = s.luoi[tr['luoi_xa']]
        return j


def bac_xa(L, bk, khoi):
    """Các bậc lưới thưa dùng được của L: [(lưới, độ lệch m)] từ gần tới xa."""
    so, M = np.unique(L.M, return_inverse=True); M = M.ravel(); o_luoi = ('P', 'N', 'C', 'T', 'M', 'K', 'X')
    def tinh():
        ra, n0, Q = [], len(L.T), Luoi(L.ten, L.P, L.N, L.C, None, L.T, M, L.goc, L.K); Q.cau, Q.X = L.cau, L.X
        for X, o in thua_khoi(Q, bk) if khoi else (thua(Q, bk, ti) for ti in (.015, .025, .04, .1)):
            if not 12 < len(X.T) < .55 * n0: continue
            if L.X: X.X = da_xuong.gan_nhat(L, X)
            ra.append(({k: getattr(X, k) for k in o_luoi}, float(o))); n0 = len(X.T)
        return ra
    ra = []
    for q, o in kho_tinh.nho('xa', 'xuat_nhanh', (L.P, L.N, L.C, L.T, M, L.K, L.X, L.cau, bk, khoi), tinh): X = Luoi(L.ten + ('_khoi' if khoi else '_xa'), q['P'], q['N'], q['C'], None, q['T'], so[q['M']], None, q['K']); X.X = q['X']; ra.append((X, o))
    return ra


_truong = {}
def ta_vat_lieu(m):
    """Mọi thứ của vật liệu có thể đổi kết quả của Xuat._nhom; None: không tả hết được nên không nhớ."""
    if m is None: return ''
    cay = m.node_tree; ra = [m.name.split('.')[0], tuple(m.diffuse_color)]
    if m.get('NTV_ANH'): return None
    if cay is None: return ra
    for n in cay.nodes:
        if n.bl_idname in ('ShaderNodeTexChecker', 'ShaderNodeTexImage', 'ShaderNodeGroup'): return None
        if n.bl_idname not in _truong: _truong[n.bl_idname] = [p.identifier for p in n.bl_rna.properties if p.type in ('BOOLEAN', 'INT', 'FLOAT', 'ENUM', 'STRING') and not p.identifier.startswith(('location', 'width', 'height', 'show_', 'select', 'bl_', 'warning', 'color_tag', 'dimensions'))]
        gt = lambda v: tuple(v) if hasattr(v, '__len__') and not isinstance(v, (str, set)) else v
        ra.append((n.name, n.bl_idname, [gt(getattr(n, k)) for k in _truong[n.bl_idname]], [(q.identifier, gt(q.default_value) if hasattr(q, 'default_value') else None) for h in (n.inputs, n.outputs) for q in h]))
        if hasattr(n, 'color_ramp'): ra.append([(e.position, tuple(e.color)) for e in n.color_ramp.elements])
    ra.append([(l.from_node.name, l.from_socket.identifier, l.to_node.name, l.to_socket.identifier) for l in cay.links])
    if cay.animation_data: ra.append([(f.data_path, f.array_index, f.driver.expression, [v.name for v in f.driver.variables]) for f in cay.animation_data.drivers])
    return ra


def _lang(X, T, lan):
    """Trung bình với các đỉnh kề, lan vòng."""
    a = np.r_[T[:, 0], T[:, 1], T[:, 2]]; b = np.r_[T[:, 1], T[:, 2], T[:, 0]]; w = 1 / np.maximum(np.bincount(a, minlength=len(X)) + np.bincount(b, minlength=len(X)), 1)
    for _ in range(lan): X = .5 * X + .5 * (np.bincount(a, X[b], len(X)) + np.bincount(b, X[a], len(X))) * w
    return X


def _soc(me, C, dv, tg):
    """Trường 0..1 giữa hai màu sọc, làm mượt theo lưới; trả theo góc."""
    c = np.zeros((len(me.vertices), 3)); c[dv] = C[:, :3]; a = c[0]; b = c[np.abs(c - a).sum(1).argmax()]; a = c[np.abs(c - b).sum(1).argmax()]; d = b - a
    return _lang(np.clip((c - a) @ d / max(d @ d, 1e-9), 0, 1), dv[tg], 3)[dv]


# ───────────────────────── phần trời mỗi đỉnh nhân vật thấy được ─────────────────────────
def _noi_suy(A, v, B):
    """Giá trị v ở các điểm A nội suy êm về các điểm B."""
    from scipy.spatial import cKDTree
    d, i = cKDTree(A).query(B, 7, workers=-1); w = np.maximum(1 - d[:, :6] / np.maximum(d[:, 6:], 1e-9), 1e-3); return (v[i[:, :6]] * w).sum(1) / w.sum(1)


class CheTroi:
    """Nhân vật thành ô khối 5 cm, rồi dò 24 tia mỗi điểm: miệng, gầm, hốc bánh, sau mí mắt tối đi như ánh sáng thật."""
    O, XA = .05, 1.7
    def __init__(s, V, T, dat=None, o=None):      # o: cỡ ô. Người nhỏ hơn xe nên ô phải nhỏ theo, không thì cổ, tai bị tối loang lổ
        s.O, s.XA = o or s.O, s.XA*(o or s.O)/s.O; o = s.O; s.ti = o/.05; a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; n = np.clip(np.ceil(np.sqrt(np.linalg.norm(np.cross(b - a, c - a), axis=1)) / o * 1.6), 1, 60).astype(int); P = [V]
        for k in np.unique(n):
            i = n == k; u, v = np.meshgrid(np.arange(k + 1) / k, np.arange(k + 1) / k); g = u + v <= 1.0001; u, v = u[g][None, :, None], v[g][None, :, None]
            P.append((a[i][:, None] + (b - a)[i][:, None] * u + (c - a)[i][:, None] * v).reshape(-1, 3))
        P = np.concatenate(P); s.lo = P.min(0) - 2 * o; s.n = np.ceil((P.max(0) - s.lo) / o).astype(int) + 3; s.G = np.zeros(s.n, bool); q = ((P - s.lo) / o).astype(int); s.G[q[:, 0], q[:, 1], q[:, 2]] = True
        if dat is not None: k = int(np.clip((dat - s.lo[2]) / o, 0, s.n[2] - 1)); s.G[:, :, k] |= s.G.any(2)      # mặt đường dưới gầm nằm trong bóng xe
        i = np.arange(48) + .5; z = 1 - 2 * i / 48; r = np.sqrt(1 - z * z); f = i * 2.399963; s.H = np.stack([r * np.cos(f), r * np.sin(f), z], 1)
    def tinh(s, P, N):
        """Phần trời thấy được. Mặt có pháp tuyến quay vào trong (điểm bắt đầu nằm trong khối) thì tính lại ở phía kia."""
        a = s._tinh(P, N); i = np.nonzero(a < .1)[0]
        if len(i): b = s._tinh(P[i], -N[i]); a[i] = np.where(b > .3, b, a[i])
        return a
    def _tinh(s, P, N):
        o = s.O; _, k = _gop(_khoa(np.floor(P / (.09*s.ti)), np.round(N * 1.5))); n = int(k.max()) + 1; w = np.bincount(k, minlength=n); tb = lambda X: np.stack([np.bincount(k, X[:, i], n) for i in range(3)], 1) / w[:, None]
        p, m = tb(P), tb(N); m /= np.maximum(np.linalg.norm(m, axis=1), 1e-9)[:, None]; W = np.maximum(m @ s.H.T, 0); W[W < .22] = 0; G = s.G.ravel(); nx, ny, nz = (int(x) for x in s.n)
        i, j = np.nonzero(W); q = ((p + m * o * 2.3 - s.lo) / o).astype('f4').T[:, i]; v = (s.H * 1.5).astype('f4').T[:, j]; che = np.zeros(len(i), 'f4'); con = np.arange(len(i))
        for b in range(int(s.XA / o / 1.5)):
            # mỗi trục một mảng riêng; tia ra khỏi hộp là ra hẳn. Chỉ lọc bớt khi đã xong quá phần ba, vì lọc tốn hơn tính thừa
            (x, y, z), (vx, vy, vz) = q, v; trong = x >= 0
            for a, tran in ((x, nx - 1), (y, ny - 1), (z, nz - 1)): trong &= a >= 0; trong &= a <= tran
            c = x.astype('i4'); c *= ny; c += y.astype('i4'); c *= nz; c += z.astype('i4'); c *= trong; h = G[c]; h &= trong; che[con[h]] = 1 - b * 1.5 * o / s.XA; x[h] = -1e6; trong &= ~h      # đã đụng khối: đẩy ra ngoài hộp, số âm lớn để không bao giờ quay lại
            k_ = np.flatnonzero(trong)
            if not len(k_): break
            if len(k_) < .67 * len(con): q, v, con = q[:, k_], v[:, k_], con[k_]
            q += v
        tong = np.bincount(i, che * W[i, j], n)
        a = 1 - tong / np.maximum(W.sum(1), 1e-9); return a[k] if n < 8 else _noi_suy(np.c_[p, m * .12*s.ti], a, np.c_[P, N * .12*s.ti])


class CheTroiNho:
    """CheTroi chỉ dựng khi trong kho chưa có kết quả."""
    def __init__(s, *vao): s.vao, s.khoa, s.c, s.k = vao, kho_tinh.tat() or kho_tinh.bam(*vao), None, threading.Lock()
    def tinh(s, P, N):
        def lam():
            with s.k: s.c = s.c or CheTroi(*s.vao)
            return s.c.tinh(P, N)
        return kho_tinh.nho('che', 'xuat_nhanh', (s.khoa, P, N), lam)


def thua(L, bk, ti=.04):
    """Lưới thưa: gộp đỉnh trong cùng ô, cùng hướng, cùng màu nên mảng màu và cạnh vẫn rõ."""
    o = bk * ti; _, k = _gop(_khoa(np.floor(L.P / o), np.round(L.N * 1.2), np.round(L.C * (6 if L.cau is None else [6, 6, 6, 0])))); n = int(k.max()) + 1; w = 1 / np.bincount(k, minlength=n)
    tb = lambda X: np.stack([np.bincount(k, X[:, i], n) for i in range(X.shape[1])], 1) * w[:, None]
    T = k[L.T]; g = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2]); T, M = T[g], L.M[g]
    if len(T): i = np.unique(_khoa(np.sort(T, 1)), return_index=True)[1]; i.sort(); T, M = T[i], M[i]
    d, T = np.unique(T, return_inverse=True); T = T.reshape(-1, 3); N = tb(L.N)[d]; N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
    return Luoi(L.ten + '_xa', tb(L.P)[d], N, tb(L.C)[d], None, T, M, None, {q: (tb(a)[d], tb(b)[d]) for q, (a, b) in L.K.items()}), o


def _cach_tam_giac(p, a, b, c):
    """Khoảng cách từ từng điểm tới từng tam giác tương ứng; mỗi đối số là bộ ba mảng x, y, z."""
    tru = lambda u, v: [x - y for x, y in zip(u, v)]; cham = lambda u, v: u[0] * v[0] + u[1] * v[1] + u[2] * v[2]; cheo = lambda u, v: [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
    n = cheo(tru(b, a), tru(c, a)); n2 = cham(n, n); trong = n2 > 1e-14; d = np.full(len(n2), 1e18, 'f4')
    for u, v in ((a, b), (b, c), (c, a)):
        e, w = tru(v, u), tru(p, u); trong &= cham(cheo(e, w), n) >= 0; t = np.clip(cham(w, e) / np.maximum(cham(e, e), 1e-18), 0, 1); q = [x - y * t for x, y in zip(w, e)]; d = np.minimum(d, cham(q, q))
    return np.sqrt(np.where(trong, np.minimum(cham(tru(p, a), n)**2 / np.maximum(n2, 1e-18), d), d))


def _lech_khoi(P, kp, V, T, kt, nk):
    """Mỗi khối: điểm P của nó cách mặt tam giác của nó nhiều nhất bao xa."""
    o = np.argsort(kt, kind='stable'); T = T[o]; so = np.bincount(kt, minlength=nk); dau = np.cumsum(so) - so; m = so[kp]; i = np.repeat(np.arange(len(P)), m); t = T[np.repeat(dau[kp] - np.cumsum(m) + m, m) + np.arange(len(i))]
    d = np.full(len(P), np.inf); P, V = (np.asarray(x - P.mean(0), 'f4').T for x in (P, V)); x = _cach_tam_giac([y[i] for y in P], *([y[t[:, j]] for y in V] for j in range(3))) if len(i) else np.zeros(0)
    co = np.nonzero(m)[0]; d[co] = np.minimum.reduceat(x, (np.cumsum(m) - m)[co]) if len(co) else 0; r = np.zeros(nk); np.maximum.at(r, kp, d); return r


def thua_khoi(L, bk):
    """Lưới xa cho nhà và cây, vốn ghép từ nhiều khối rời (bệ cửa vát cạnh, tán lá, thân...): mỗi khối còn cỡ một chiếc hộp,
    đỉnh dồn về các góc của chính khối đó. Khối nào làm vậy mà lệch thật quá mức cho phép (tay đèn cong, tán tròn to) thì giữ nguyên.
    Trả về [(lưới, độ lệch tối đa m)] từ gần tới xa."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    iv, v = _gop(_khoa(np.round(L.P * 2e3))); nv = len(iv); T = v[L.T]; a, b = T[:, [0, 1]].ravel(), T[:, [1, 2]].ravel(); nk, k = connected_components(coo_matrix((np.ones(len(a), 'i4'), (a, b)), (nv, nv)), directed=False)
    kv = k; Pv = L.P[iv]; k0 = k[T[:, 0]]; so = np.bincount(k0, minlength=nk); k = k[v]; r = np.argsort(k, kind='stable'); d = np.nonzero(np.diff(k[r], prepend=-1))[0]; lo, hi = np.minimum.reduceat(L.P[r], d), np.maximum.reduceat(L.P[r], d); co = np.maximum(hi - lo, 1e-6)
    luoi = np.where(so > 150, 4, 2)[k][:, None]; _, q = _gop(_khoa(k, np.minimum(((L.P - lo[k]) / co[k] * luoi).astype(int), luoi - 1))); n = int(q.max()) + 1; w = 1 / np.bincount(q, minlength=n); P = np.stack([np.bincount(q, L.P[:, i], n) for i in range(3)], 1) * w[:, None]
    # dồn góc làm khối tròn teo lại: nở ra gần bằng hộp bao cũ
    kn = np.empty(n, int); kn[q] = k; Pl, Ph = np.full((nk, 3), 1e9), np.full((nk, 3), -1e9); np.minimum.at(Pl, kn, P); np.maximum.at(Ph, kn, P); g = np.clip(co / np.maximum(Ph - Pl, 1e-6), 1, 2); P = (P - ((Pl + Ph) / 2)[kn]) * (1 + (g[kn] - 1) * .8) + ((lo + hi) / 2)[kn]
    t = q[L.T]; g = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2]); t, M, c, kt = t[g], L.M[g], L.C[L.T[g]].mean(1), k0[g]
    if not len(t): return []
    i = np.unique(_khoa(np.sort(t, 1)), return_index=True)[1]; i.sort(); t, M, c, kt = t[i], M[i], c[i], kt[i]
    lech = np.maximum(_lech_khoi(Pv, kv, P, t, kt, nk), _lech_khoi(P, kn, Pv, T, k0, nk))
    f = np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]])
    # ván, cọc đặt chéo so với trục: các góc dồn vào nhau thành một nét mảnh, lệch ít mà mất hẳn mặt
    dt = lambda c, k_: np.bincount(k_, np.linalg.norm(c, axis=1), nk); d0, d1 = dt(np.cross(L.P[L.T[:, 1]] - L.P[L.T[:, 0]], L.P[L.T[:, 2]] - L.P[L.T[:, 0]]), k0), dt(f, kt)
    lech[(d1 < .6 * d0) & (d0 > .003 * d0.sum())] = np.inf; f /= np.maximum(np.linalg.norm(f, axis=1), 1e-12)[:, None]
    # khối tròn (nhiều hướng) giữ pháp tuyến mượt, khối hộp lấy pháp tuyến của mặt
    Nm = np.stack([np.bincount(q, L.N[:, i], n) for i in range(3)], 1); Nm /= np.maximum(np.linalg.norm(Nm, axis=1), 1e-9)[:, None]; hop = np.bincount(k, (np.abs(L.N).max(1) > .97), nk) / np.maximum(np.bincount(k, minlength=nk), 1) > .35
    N = np.where(hop[kt][:, None, None], f[:, None], Nm[t]); ra = []
    for muc in (.012 * bk, .04 * bk, .09 * bk):
        dc = lech <= muc; x, y = dc[kt], ~dc[k0]
        X = np.concatenate([P[t[x]].reshape(-1, 3), L.P[L.T[y]].reshape(-1, 3)]); Y = np.concatenate([N[x].reshape(-1, 3), L.N[L.T[y]].reshape(-1, 3)]); C = np.concatenate([c[x].repeat(3, 0), L.C[L.T[y]].reshape(-1, 4)])
        if len(X): e, u = _gop(_khoa(np.round(X * 1e4), np.round(Y * 50), np.round(C * 50))); ra.append((Luoi(L.ten + '_khoi', X[e], Y[e], C[e], None, u.reshape(-1, 3), np.r_[M[x], L.M[y]]), float(muc)))
    return ra


def lot_nen(L):
    """Mặt đường phẳng ghép từ các dải ô lệch đầu nhau nên có khe mảnh hơn một điểm ảnh, lấp lánh màu cỏ bên dưới khi máy chạy.
    Lót thêm một lớp y hệt thấp hơn 2 cm: tia lọt khe trúng lớp lót cùng màu."""
    g = (np.ptp(L.P[L.T][..., 2], axis=1) < 1e-4) & (L.N[L.T][..., 2].min(1) > .99); d, T = np.unique(L.T[g], return_inverse=True); n = len(L.P)
    return Luoi(L.ten, np.r_[L.P, L.P[d] - [0, 0, .02]], np.r_[L.N, L.N[d]], np.r_[L.C, L.C[d]], None if L.U is None else np.r_[L.U, L.U[d]], np.r_[L.T, T.reshape(-1, 3) + n], np.r_[L.M, L.M[g]])


def tho_da(m):
    """Vật liệu có màu đổi theo vị trí thật trong cảnh (trừ gạch lát)."""
    n = m.node_tree.nodes if m and m.node_tree else ()
    return any(q.bl_idname == 'ShaderNodeNewGeometry' and q.outputs['Position'].is_linked for q in n) and not any(q.bl_idname == 'ShaderNodeTexChecker' for q in n)


def gop_luoi(ds, ten):
    n = np.cumsum([0] + [len(l.P) for l in ds[:-1]]); N = [np.concatenate([getattr(l, k) for l in ds]) for k in 'PNC']
    return Luoi(ten, *N, None, np.concatenate([l.T + i for l, i in zip(ds, n)]), np.concatenate([l.M for l in ds]))


def o_vuong(c, nhieu_nhat, nho):
    """Chia điểm (n,2) thành ô vuông kiểu cây tứ phân: ô còn quá nhieu_nhat điểm và rộng hơn nho mét thì chia tiếp."""
    a = c.min(0); xet = [(np.arange(len(c)), float(np.ptp(c, axis=0).max()) + 1e-3, a)]; ra = []
    while xet:
        i, w, g = xet.pop()
        if len(i) <= nhieu_nhat or w <= nho: ra.append(i); continue
        w /= 2; k = (c[i] >= g + w) @ np.array([1, 2])
        xet += [(i[k == j], w, g + w * np.array([j & 1, j >> 1])) for j in range(4) if (k == j).any()]
    return ra


def tam_giac_thay(me, M, mk, nang, cao):
    """Các tam giác (theo loop_triangles) của một lưới rất rộng nằm trong ô có lúc lọt vào khung hình."""
    me.calc_loop_triangles(); T = _lay(me.loop_triangles, 'vertices', 3, 'i'); V = _lay(me.vertices, 'co', 3) @ M[:3, :3].T + M[:3, 3]; Q = V[T]
    ds = o_vuong(Q[..., :2].mean(1), 400, 25.); t, r = [], []
    for i in ds: q = Q[i].reshape(-1, 3); a, b = q.min(0), q.max(0); t.append((a + b) / 2); r.append(np.linalg.norm(b - a) / 2)
    ra = np.zeros(len(T), bool)
    for i, k in zip(ds, thay(np.array(t), np.array(r), mk, nang, cao)): ra[i] = k
    return ra


def chia_o(L):
    """Lưới rất rộng (đất, đường, vạch kẻ) thành ít ô vừa phải để máy vẽ bỏ phần khuất mà không tốn nhiều lượt vẽ."""
    ds = []
    for q in o_vuong(L.P[L.T].mean(1)[:, :2], 6000, 40.):
        d, T = np.unique(L.T[q], return_inverse=True); ds.append(Luoi(f'{L.ten}_{len(ds)}', L.P[d], L.N[d], L.C[d], None if L.U is None else L.U[d], T.reshape(-1, 3), L.M[q]))
    return ds


# ───────────────────────── máy quay, bỏ vật khuất ─────────────────────────
def thay(tam, bk, may, nang, cao=1080, bong=None):
    """Vật (cầu bao) có lúc nào nằm trong khung hình, hoặc bóng của nó rơi vào khung hình, không?"""
    N = len(tam); ra = np.zeros(N, bool); pos, R, fd, fn = may; bong = np.ones(N, bool) if bong is None else bong; le = 1.5
    def xet(i, c, r, xa=None):
        for a in range(0, len(pos), 16):
            q = np.einsum('kni,kij->knj', c[None] - pos[a:a + 16, None], R[a:a + 16]); x, y, z = q[..., 0], q[..., 1], -q[..., 2]; k = z > -r; d = np.maximum(z, .1)
            for v, f in ((x, fn), (y, fd)): h = f[a:a + 16, None] / 2; k &= np.abs(v) * np.cos(h) - z * np.sin(h) < r + .03 * d
            k &= (r - le) * cao / (2 * np.tan(fd[a:a + 16, None] / 2)) > .5 * d
            if xa: k &= z < xa
            ra[i] |= k.any(0)
    xet(np.arange(N), tam, bk + le); dai = (2 * bk + 4) / max(nang[2], .15)
    for t in np.linspace(.15, 1, 6):
        i = np.nonzero(~ra & bong)[0]
        if len(i): xet(i, tam[i] - nang * (dai[i] * t)[:, None], bk[i] + le, 260.)
    return ra


def _quat(R):
    """(n,3,3) -> xyzw, dấu liên tục."""
    from mathutils import Matrix
    q = np.array([[m.x, m.y, m.z, m.w] for m in (Matrix(r).to_quaternion() for r in R)])
    for i in range(1, len(q)):
        if q[i] @ q[i - 1] < 0: q[i] *= -1
    return q


def _troi(sc):
    """Màu trời theo độ cao của hướng nhìn, và ánh sáng môi trường."""
    w = sc.world; t = w and w.node_tree
    if not t: c = list(w.color) if w else [.5, .7, .9]; return dict(dinh=c, chan=c, manh=1., moc=[[0., c], [1., c]], nen=dict(mau=c, manh=1.))
    z = np.r_[-1, -.02, np.linspace(0, .2, 9), np.linspace(.25, 1, 16)]; P = np.c_[np.sqrt(np.maximum(1 - z * z, 0)), 0 * z, z]; d = Doc(t, dict(P=P)); c = nen = None
    for n in t.nodes:
        if n.bl_idname != 'ShaderNodeBackground': continue
        m = float(_so(d.vao(n.inputs[1]))); x = np.broadcast_to(_mau(d.vao(n.inputs[0])), (len(z), 3)) * m
        if n.inputs[0].is_linked: c = x
        else: nen = dict(mau=[float(v) for v in x[0] / max(m, 1e-6)], manh=m)
    if c is None: c = x
    if nen is None: q = np.linspace(0, 1, 50); nen = dict(mau=[round(float(np.interp(q, z, c[:, i]).mean()), 4) for i in range(3)], manh=1.)
    f = lambda v: [round(float(k), 4) for k in v]
    return dict(dinh=f(c[-1]), chan=f(c[2]), manh=1., moc=[[round(float(a), 4), f(b)] for a, b in zip(z, c)], nen=nen)


# ───────────────────────── bối cảnh tự chuyển động ─────────────────────────
def duong_xe(xe, T, tong):
    """Xe chạy theo NTV_XE_CHAY: [(chỗ, góc quanh z) từng giờ T]. Tốc độ chia theo tong (giây của cả phim ở bối cảnh này)
    để xe đi suốt phim; đường ngắn thì xuất phát lùi về phía đầu đường, chậm nhất 2 m/giây, tới cuối thì hãm êm rồi nối đuôi nhau dừng.
    xe: [(vị trí ban đầu, v, điểm)] của những xe đi chung một đường."""
    D = np.array(xe[0][2], float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(D, axis=0), axis=1))]; cho = lambda x: np.stack([np.interp(x, L, D[:, j]) for j in (0, 1)], -1); luoi_ = np.linspace(0, L[-1], 400); ra = [None] * len(xe)
    V, n = min(v for _, v, _ in xe), len(xe); dau = [luoi_[np.linalg.norm(cho(luoi_) - np.array(p[:2]), axis=1).argmin()] for p, _, _ in xe]
    for thu_tu, i in enumerate(np.argsort(dau)[::-1]):
        het = L[-1] - 1 - 7 * thu_tu; x0 = min(dau[i], max(1 + 7 * (n - 1 - thu_tu), het - V * tong)); con = max(het - x0, 0); E = max(min(12., con / 2), 1e-3); q = min(V, max(2., con / tong)) * T; x = x0 + np.where(q < con - E, q, con - E * np.exp(-np.clip((q - con + E) / E, 0, 60))) * (con > 0)
        h = cho(np.minimum(x + 1.5, L[-1])) - cho(np.maximum(x - 1.5, 0)); ra[i] = cho(x), np.arctan2(h[:, 0], -h[:, 1])
    return ra


def phao_no(T, k):
    """Chùm pháo hoa thứ k theo giờ phim: (cỡ, độ sáng, rơi xuống bao nhiêu lần bán kính, tắt hẳn chưa). Nở bung, chậm lại, sa xuống rồi tàn; mỗi chùm một nhịp."""
    u = np.mod(np.asarray(T, 'f8') + k * 1.37, 3.2 + .37 * (k % 3))
    return .1 + .9 * (1 - (1 - np.clip(u / .9, 0, 1)) ** 3), 1.9 * np.exp(-.9 * u) * np.clip((2.4 - u) / .8, 0, 1), .045 * u ** 2, u >= 2.4


def nen_tu_chay(nen, Mn, sc, gio, T, tong):
    """{thứ tự vật nền: (ma trận từng khung, 'xe' | 'vat' | 'phao')} cho xe trên phố phụ, cối xay, thuyền, mây, pháo hoa. gio: giờ của từng hình, T: giờ đã tính quay chậm, tong: xem duong_xe."""
    ra, chung = {}, {}; ds = {d['ten']: d for d in json.loads(sc.world.get('NTV_XE_CHAY', '[]'))} if sc.world else {}
    for i, o in enumerate(nen):
        if o.name in ds: d = ds[o.name]; chung.setdefault(json.dumps(d['diem']), []).append((i, d)); continue
        if o.data.get('NTV_DONG') == 'phao':
            co, _, roi, _ = phao_no(T, sum(m == 'phao' for _, m in ra.values())); M = np.repeat(Mn[i][None], len(gio), 0); M[:, :3, :3] *= co[:, None, None]; M[:, 2, 3] -= roi * np.linalg.norm(Mn[i][:3, 0]); ra[i] = M, 'phao'; continue
        g = json.loads(o.data.get('NTV_GIO', 'null')) or {}; k = g.get('kieu')
        if k not in ('quay', 'troi', 'nhap_nho') or np.linalg.det(Mn[i][:3, :3]) < 0: continue
        M = np.repeat(Mn[i][None], len(gio), 0); ra[i] = M, 'vat'
        if k == 'quay': a = g['bien'] * gio; c, s, X, Z = np.cos(a)[:, None], np.sin(a)[:, None], M[:, :3, 0].copy(), M[:, :3, 2].copy(); M[:, :3, 0], M[:, :3, 2] = X * c - Z * s, X * s + Z * c
        elif k == 'troi': M[:, :2, 3] += gio[:, None] * g['bien'] * np.array([.92, .39])
        else: M[:, 2, 3] += g['bien'] * np.sin(2 * math.pi * gio / g['giay'] + Mn[i][0, 3])
    for q in chung.values():
        for (i, _), (P, h) in zip(q, duong_xe([(Mn[i][:3, 3], d['v'], d['diem']) for i, d in q], T, tong)):
            M = np.repeat(np.eye(4)[None], len(gio), 0); M[:, 0, 0] = M[:, 1, 1] = np.cos(h); M[:, 1, 0] = np.sin(h); M[:, 0, 1] = -M[:, 1, 0]; M[:, :3, :3] *= np.linalg.norm(Mn[i][:3, 0]); M[:, :2, 3] = P; M[:, 2, 3] = Mn[i][2, 3]; ra[i] = M, 'xe'
    return ra


# ───────────────────────── xuất ─────────────────────────
def xuat_canh(phim, thu_muc, rong, cao, bao=None):
    """Ghi canh.json, canh.bin (và ảnh nhỏ) vào thu_muc. bao(phần 0..1) được gọi khi tiến triển. Trả về dict số đo."""
    phim.hoan_tat(); t0 = time.time(); do = {}; moc = [t0]
    def nhip(ten): t = time.time(); do[ten] = round(t - moc[0], 2); moc[0] = t
    bao = bao or (lambda k: None); os.makedirs(thu_muc, exist_ok=True); sc = bpy.context.scene; vl = bpy.context.view_layer; HINH = phim.hinh_goc; K = len(HINH); K0 = phim.so_khung; nho = sc.frame_current, sc.camera
    for f in ('canh.json', 'canh.bin'):
        if os.path.exists(os.path.join(thu_muc, f)): os.remove(os.path.join(thu_muc, f))
    sc.frame_set(1); nv = set(phim.cot.all_objects); nen, dong, den, may_dong = [], [], [], False; ngau = {}
    dien = lambda o: bool(o.animation_data and (o.animation_data.action or len(o.animation_data.drivers))) or len(o.constraints) > 0
    mat_troi = None
    for o in sc.objects:
        if o.type == 'LIGHT' and o.data.type == 'SUN': mat_troi = o
        if o.hide_render: continue
        if o.type == 'LIGHT' and o.data.type == 'SPOT': den.append(o)
        elif o.type == 'MESH' and len(o.data.polygons):
            d = o in nv or o.data.name.startswith('DoVat_')      # đồ vật người dùng đặt: soi đèn, phản chiếu như nhân vật, không phải phông nền
            if not d:
                q = o
                while q and not d: d = dien(q); q = q.parent
                may_dong |= d
            (dong if d else nen).append(o)
    trong_nen = den and any(o not in nv for o in den)
    nang = np.array(mat_troi.matrix_world.col[2][:3]) if mat_troi else np.array([.3, -.4, .86]); nang = nang / np.linalg.norm(nang)
    Mn = np.array([o.matrix_world for o in nen], float).reshape(-1, 4, 4); nhip('doc')

    # 1. chuyển động: bỏ bối cảnh ra khỏi lớp nhìn để mỗi khung chỉ tính nhân vật và máy quay
    lop = [] if may_dong or trong_nen else [c for c in vl.layer_collection.children if c.collection != phim.cot and not c.exclude and not any(o in nv or o.type == 'CAMERA' for o in c.collection.all_objects)]
    cat = sorted(((m.frame, m.camera) for m in sc.timeline_markers if m.camera), key=lambda x: x[0]); goc = {}      # máy nào ở khung nào
    khoa = [(o, o.data.shape_keys) for o in dong if o.data.shape_keys]
    da = da_xuong.Do(dong, K)
    for o in dong:
        for m in o.data.materials:
            if m and m.node_tree and m.node_tree.animation_data:
                for f in m.node_tree.animation_data.drivers:
                    v = f.driver.variables
                    if len(v): goc[m] = v[0].targets[0].id
    rs = list({r.name: r for r in goc.values() if 'sang' in r}.values())
    Mt = np.empty((K, len(dong), 4, 4)); Mm = np.empty((K, 4, 4)); fov = np.empty(K); net, mo = np.zeros(K), np.zeros(K); Kv = {o.name: np.empty((K, len(k.key_blocks) - 1)) for o, k in khoa}; Sg = np.empty((K, len(rs))); Ld = np.empty((K, len(den), 4, 4)); Le = np.empty((K, len(den))); Hm = np.empty((K, len(phim.nv)))
    try:
        for c in lop: c.exclude = True
        for f in range(K):
            sc.frame_set(HINH[f][0]); dg = bpy.context.evaluated_depsgraph_get()
            Mt[f] = np.array([o.matrix_world for o in dong], float).reshape(-1, 4, 4)      # phim chỉ có cảnh, không nhân vật, cũng chạy
            may = phim.may_luc(*HINH[f]) if HINH[f][1] is not None else next((c for a, c in reversed(cat) if a <= f + 1), None) or sc.camera; e = may.evaluated_get(dg); Mm[f] = e.matrix_world
            if 'net' in may: net[f], mo[f] = e.data.dof.focus_distance, e.data.dof.aperture_fstop
            fov[f] = 2 * math.atan(1 / e.calc_matrix_camera(dg, x=rong, y=cao)[1][1])
            da.khung(f)
            for o, k in khoa: Kv[o.name][f] = [q.value for q in k.evaluated_get(dg).key_blocks[1:]]
            Sg[f] = [r['sang'] for r in rs]; Hm[f] = [n.mat['ham'] for n in phim.nv]
            for i, o in enumerate(den): e = o.evaluated_get(dg); Ld[f, i] = e.matrix_world; Le[f, i] = e.data.energy
            if f % 24 == 0: bao(.5 * f / K)
    finally:
        for c in lop: c.exclude = False
        sc.frame_set(nho[0]); sc.camera = nho[1]
    Rm = Mm[:, :3, :3] / np.linalg.norm(Mm[:, :3, :3], axis=1, keepdims=True); fn = 2 * np.arctan(np.tan(fov / 2) * rong / cao)
    lia = np.arccos(np.clip((Rm[1:, :, 2] * Rm[:-1, :, 2]).sum(1), -1, 1)) > math.radians(4); vet_cat = [f - 1 for f, _ in cat if 0 <= f - 1 < K]
    b = np.unique(np.r_[np.arange(0, K0, 3), K0 - 1, np.arange(K0, K), np.flatnonzero(lia), np.flatnonzero(lia) + 1].astype(int)); mk = Mm[b, :3, 3], Rm[b], fov[b], fn[b]; nhip('chuyen_dong')

    tb = open(os.path.join(thu_muc, 'canh.bin'), 'wb')
    try:
        X = Xuat(thu_muc, Tep(tb)); X.may = Mm[::3, :3, 3]; g = X.tep; ghi_mt = lambda M: g.ghi(np.swapaxes(M, -1, -2))
        J = dict(phien_ban=1, fps=24, khung=K, rong=int(rong), cao=int(cao), may=dict(vi_tri=g.ghi(Mm[:, :3, 3]), quat=g.ghi(_quat(Rm)), fov_doc=g.ghi(fov), net=g.ghi(net), mo=g.ghi(mo), cat=vet_cat))
        if K > K0:      # hình thêm cho chuyển cảnh: giờ thật của từng hình, và khung thường cùng cú máy để dùng chung ảnh phản chiếu
            dau = [c['khung'] for c in phim.cu_hien()] + [K0]; J['khung_that'] = K0; J['gio'] = [a - 1 for a, _ in HINH]; J['theo'] = [min(max(a - 1, max(dau[c], 0)), dau[c + 1] - 1) for a, c in HINH[K0:]]
        J['mat_troi'] = dict(huong=[round(float(x), 6) for x in nang], mau=[float(x) for x in mat_troi.data.color] if mat_troi else [1, 1, 1], manh=float(mat_troi.data.energy) if mat_troi else 3.); J['troi'] = _troi(sc); J['suong'] = json.loads(sc.world.get('NTV_SUONG', 'null')) if sc.world else None

        # 2. bối cảnh: chung mesh thì chung lưới, bỏ vật không bao giờ thấy
        nhom, vat = {}, []
        for i, o in enumerate(nen): nhom.setdefault((o.data.as_pointer(), bool(o.visible_shadow)), []).append(i)
        cau = {}; T, B = np.empty((len(nen), 3)), np.empty(len(nen))
        for (p, _), ds in nhom.items():
            if p not in cau: V = _lay(nen[ds[0]].data.vertices, 'co', 3); a, z = V.min(0), V.max(0); cau[p] = (a + z) / 2, np.linalg.norm(V - (a + z) / 2, axis=1).max(), (z - a)[:2].max()
            c, r, _r2 = cau[p]; M = Mn[ds]; T[ds] = M[:, :3, :3] @ c + M[:, :3, 3]; B[ds] = r * np.linalg.norm(M[:, :3, :3], axis=1).max(1)
        truoc, gio_truoc, tong = (phim._tk or {}).get('nen', (0, 0., K0 / 24)); J['khung_dau'] = truoc; gio = np.array([(a - 1) / 24 for a, _ in HINH])      # đoạn trước cùng bối cảnh thì chạy nối tiếp
        gio_nen = gio_truoc + np.array([phim.gio(t) for t in gio]); tu_chay = nen_tu_chay(nen, Mn, sc, gio + truoc / 24, gio_nen, tong)
        for i, (M, _) in tu_chay.items(): c = M[:, :3, :3] @ cau[nen[i].data.as_pointer()][0] + M[:, :3, 3]; T[i] = (c.min(0) + c.max(0)) / 2; B[i] += np.linalg.norm(np.ptp(c, axis=0)) / 2      # cầu bao cả quãng đi
        do['vat_nen'] = len(nen); th = thay(T, B, mk, nang, cao, np.array([o.visible_shadow for o in nen], bool)) if nen else np.zeros(0, bool); do['vat_nen_giu'] = int(th.sum()); nhip('bo_khuat')
        if th.any() and any(q.node_tree and any(n.bl_idname == 'ShaderNodeObjectInfo' and n.outputs['Random'].is_linked for n in q.node_tree.nodes) for q in bpy.data.materials):
            ngau = {o.name: so_ngau(o.name) for o, k in zip(nen, th) if k}
        for q, ((p, bo), ds) in enumerate(nhom.items()):
            ds = [i for i in ds if th[i] and i not in tu_chay]
            if not ds: continue
            me = nen[ds[0]].data; M = Mn[ds]; rong_ = len(ds) == 1 and cau[p][2] * np.linalg.norm(M[0, :3, 0]) > 150 and len(me.polygons) > 1500; gi = tam_giac_thay(me, M[0], mk, nang, cao) if rong_ else None
            if rong_ and not gi.any(): continue
            if not rong_ and len(ds) > 1 and len(ds) * len(me.polygons) < 40000 and any(tho_da(m) for m in me.materials):
                # thớ đá, rêu tính theo vị trí và hướng thật trong cảnh: mỗi bản sao một khác, nên gộp thành vài lưới theo ô
                r_ = [X.mesh(me, m).doi(m) for m in M if not X.kho.pop(me.as_pointer(), None) or True]
                for o in o_vuong(M[:, :2, 3], 60, 40.): vat.append(dict(luoi=X.ghi(gop_luoi([r_[i] for i in o], f'{me.name}_gop')), ma_tran=ghi_mt(np.eye(4)[None]), so=1, **({} if bo else {'bong': False})))
                X.kho.pop(me.as_pointer(), None); continue
            L = X.mesh(me, M[0], gi); lat = np.linalg.det(M[:, :3, :3]) < 0; them = {} if bo else {'bong': False}
            gio_ = json.loads(me.get('NTV_GIO', 'null')) or (dict(kieu='co', bien=.03, z0=.1, z1=1.7, vong=0., giay=3.1) if me.get('NTV_DONG') == 'nguoi' else None)      # người đứng đổi chân nhè nhẹ
            if gio_ and gio_['bien']: them['gio'] = gio_
            if rong_:
                vat += [dict(luoi=X.ghi(o, False), ma_tran=ghi_mt(np.eye(4)[None]), so=1, **them) for o in chia_o(lot_nen(L.doi(M[0])) if me.name.startswith('PHO_Dat') else L.doi(M[0]))]; continue
            tron = (L.C[:, 3] < .999).any(); mau = None
            if tron: mau = np.array([nen[i].color[:] for i in ds]); them['kieu_mau'] = 'tron'
            else:
                h = next((n for m in me.materials if m and m.node_tree for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeHueSaturation' and n.inputs['Hue'].is_linked), None)
                if h:
                    d = Doc(h.id_data, dict(ngau=np.array([ngau.get(nen[i].name, .5) for i in ds]))); c = L.C[:, :3].mean(0); x = _hsv(np.repeat(c[None], len(ds), 0), d.vao(h.inputs['Hue']) - .5, 1., d.vao(h.inputs['Value'])); mau = np.c_[x / np.maximum(c, 1e-3), np.ones(len(ds))]; them['kieu_mau'] = 'nhan'
            for k in (False, True):
                g_ = lat == k
                if not g_.any(): continue
                G = np.diag([1., 1., -1., 1.]) if k else np.eye(4)
                vat.append(dict(luoi=X.ghi(L.doi(G) if k else L, khoi=not L.K), ma_tran=ghi_mt(M[g_] @ G), so=int(g_.sum()), **them, **({'mau': g.ghi(mau[g_])} if mau is not None else {}), **({'gio': {**them['gio'], **{q_: -them['gio'][q_] for q_ in ('z0', 'z1', 'vong')}}} if k and 'gio' in them else {})))
            bao(.5 + .3 * q / len(nhom))
        nhip('boi_canh')

        for o in dong:      # khoá hình cả phim không đụng tới thì khỏi ghi
            if o.name in Kv: X.khoa_dung.setdefault(o.data.as_pointer(), set()).update(b.name for q, b in enumerate(o.data.shape_keys.key_blocks[1:]) if np.abs(Kv[o.name][:, q]).max() > 1e-3)
        # 3. nhân vật: các mảnh gắn cứng với nhau gộp làm một để ít lượt vẽ
        cum, D, long = [], [], []
        def sang(o): return next((goc[m] for m in o.data.materials if m in goc), None)
        for i, o in enumerate(dong):
            rieng = bool(o.data.shape_keys) or o.data.attributes.get('dai_long') is not None or o.modifiers; r = sang(o); M = Mt[:, i]
            if not rieng:
                for c in cum:
                    if c[1] and (r is None or c[2] is None or r == c[2]):
                        H = np.linalg.inv(Mt[0, c[0][0][0]]) @ M[0]
                        if np.abs(Mt[-1, c[0][0][0]] @ H - M[-1]).max() < 2e-4 and np.abs(Mt[:, c[0][0][0]] @ H - M).max() < 2e-4: c[0].append((i, H)); c[2] = c[2] or r; break
                else: cum.append([[(i, np.eye(4))], True, r])
            else: cum.append([[(i, np.eye(4))], False, r])
        xe_cua, troi_cua = {}, {}      # nhân vật của mỗi vật; ô khối che trời, dựng ở khung miệng há vừa
        for q, nv_ in enumerate(phim.nv):
            for o in [nv_.xe, *nv_.xe.children_recursive]: xe_cua[o.name] = q
        da_cua = {}      # vật có da uốn đầu tiên của mỗi bộ xương: cho biết bộ xương đang đứng ở đâu
        for i, o in enumerate(dong):
            if o.name in da.vat: da_cua.setdefault(da.vat[o.name].name, i)
        def mt_goc(f, i):
            """Chỗ của vật khi người đứng ở dáng dựng hình. Lưới da lấy ở dáng đó, nên đầu đang cúi phải trả về theo, không thì mặt lún vào vai làm cổ và ngực áo đen một mảng."""
            c = dong[i]
            while c and c.parent_type != 'BONE': c = c.parent
            if c is None or c.parent.name not in da_cua: return Mt[f, i]
            a = c.parent; S = np.eye(4); S[:3] = da.M[a.name][f][a.pose.bones.find(c.parent_bone)]; A = Mt[f, da_cua[a.name]]; return A @ np.linalg.inv(A @ S) @ Mt[f, i]
        goc_ngoi = {}      # người ngồi xe: da tính ở dáng dựng nên đầu, tay cứng cũng phải ở dáng dựng, không thì đầu cúi thấp in vệt tối lên ngực
        for nv_ in phim.nv:
            if getattr(nv_, 'chuyen_xe', None): import len_xe; goc_ngoi.update(len_xe.dang_goc(nv_))
        def dat_o(f, i): o = dong[i]; return mt_goc(f, i) if o.name not in goc_ngoi else phim.nv[xe_cua[o.name]].vet[HINH[f][0]]['M'] @ goc_ngoi[o.name]
        def che_cua(q):
            if q not in troi_cua:
                f = int((np.abs(Hm[:, q] - .6 * Hm[:, q].max()) + phim.nv[q].tay_che([a for a, _ in HINH])).argmin()) if getattr(phim.nv[q], 'viec_dt', None) else int(np.abs(Hm[:, q] - .6 * Hm[:, q].max()).argmin()); V, T, n = [], [], 0
                for i, o in enumerate(dong):
                    if xe_cua.get(o.name) != q or any(m and m.name.startswith('MMKinh') for m in o.data.materials): continue      # mũ kính, nắp ly trong suốt không che sáng
                    if '_SONG_GAM' in o.name or '_BOT_GAM' in o.name: continue      # con sóng ôm sát thuyền, sóng trong và sáng: không in vệt đen loang lổ lên vỏ
                    me = o.data; me.calc_loop_triangles(); Md = dat_o(f, i); v = _lay(me.vertices, 'co', 3) @ Md[:3, :3].T + Md[:3, 3]; V.append(v); T.append(_lay(me.loop_triangles, 'vertices', 3, 'i') + n); n += len(v)
                troi_cua[q] = f, CheTroiNho(np.concatenate(V), np.concatenate(T), nv_goc[q][f], min(.05, max(.014, .014*phim.nv[q]._cao)) if getattr(phim.nv[q], 'la_nguoi', False) else .025 if phim._kieu_xe(phim.nv[q]) in ('xe_may', 'xe_dap') else None)      # xe hai bánh mảnh, ô 5 cm làm giỏ, yếm loang tối
            return troi_cua[q]
        nv_goc = [np.array([n._vi_tri((a - 1) / 24)[0].z for a, _ in HINH]) for n in phim.nv]
        la_mi = lambda o: o.name in xe_cua and not getattr(phim.nv[xe_cua[o.name]], 'la_nguoi', False) and re.search(r'mi_?(tren|duoi)|_mi_[tp](\.\d+)?$', o.name.lower())
        def nuong(L, i, G, mi=False, cua=False):
            o = dong[i]; q = xe_cua.get(o.name)
            if q is None and o.data.name.startswith('DoVat_') and len(L.T):      # đồ vật: tối dần trong khe, gầm bàn do chính nó che
                L.C = L.C.copy(); L.cau = True; viec.append(luong.submit(lambda: L.C.__setitem__((slice(None), 3), np.clip(.08 + 1.12 * _lang(CheTroiNho(L.P, L.T).tinh(L.P, L.N), L.T, 2), .08, 1)))); return
            if q is None or not len(L.T) or any(s_['tham_so'].get('sang_dinh') for s_ in (X.vl[int(m)] for m in np.unique(L.M))): return
            L.C = L.C.copy(); L.cau = True; it_nhat = _lay(o.data.attributes['sang_min'].data, 'value', 1) if o.data.attributes.get('sang_min') else None; san = .62 if getattr(phim.nv[q], 'viec_dt', None) else 0.; quay = o.data.users >= 4 or 'banh' in o.name.lower() or cua      # bánh lăn, cánh cửa mở: chỉ tính phần nó tự che
            def xong(a): L.C[:, 3] = np.maximum(np.clip(.08 + 1.12 * _lang(a, L.T, 2), .08, 1), it_nhat[L.goc] if it_nhat is not None and L.goc is not None else san)      # bề mặt gần nhau còn hắt sáng cho nhau; san: cúi viết, ăn, đọc cả cảnh thì cằm không sạm như râu
            if mi: xong(np.ones(len(L.P)))      # mí mắt xe, thú: tính lúc mắt mở thì chỗ giấu dưới mày in vệt đen, chớp mắt là lộ; mặt cầu lồi chẳng có gì tự che
            elif quay: viec.append(luong.submit(lambda: xong(CheTroiNho(L.P, L.T).tinh(L.P, L.N))))
            else: f, c = che_cua(q); M = dat_o(f, i) @ G; n = L.N @ np.linalg.inv(M[:3, :3]); viec.append(luong.submit(lambda: xong(c.tinh(L.P @ M[:3, :3].T + M[:3, 3], n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]))))
        da_ghi, viec, cho_ghi = {}, [], []; luong = ThreadPoolExecutor(min(8, os.cpu_count() or 4))      # numpy nhả khoá khi tính nên nhiều luồng chạy song song thật; bpy chỉ đọc ở luồng chính
        def luoi_cua(o):
            if o.name in da.vat: return da.luoi(o, X.mesh(o.data, np.eye(4)))
            if not o.modifiers: return X.mesh(o.data, np.eye(4))
            e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = bpy.data.meshes.new_from_object(e); L = X.mesh(m, np.eye(4)); X.kho.pop(m.as_pointer(), None); bpy.data.meshes.remove(m); return L
        for ds, _, r in cum:
            i0 = ds[0][0]; o = dong[i0]; M = Mt[:, i0]; G = np.diag([1., 1., -1., 1.]) if np.linalg.det(M[0, :3, :3]) < 0 else np.eye(4)
            if len(ds) == 1 and not o.modifiers: k = (o.data.as_pointer(), G[2, 2])
            else: k = None
            if k is None or k not in da_ghi:
                L = [luoi_cua(dong[i]).doi(G @ H) if len(ds) > 1 or G[2, 2] < 0 else luoi_cua(dong[i]) for i, H in ds]
                L = L[0] if len(L) == 1 else gop_luoi(L, o.name); nuong(L, i0, G, all(la_mi(dong[i]) for i, _ in ds), all(dong[i].parent and '_CUA_' in dong[i].parent.name for i, _ in ds))
                if getattr(next((phim.nv[q] for q in [xe_cua.get(o.name)] if q is not None), None), 'la_nguoi', False): L.M = X.vl_dien_vien(L.M)
                L = [L, None]
                if k: da_ghi[k] = L
            else: L = da_ghi[k]
            cho_ghi.append((o, M, G, r, L))
        for v in viec: v.result()
        luong.shutdown()
        for o, M, G, r, l_ in cho_ghi:
            if l_[1] is None: l_[1] = X.ghi(l_[0])
            L, j = l_
            bd = {}
            if o.name in Kv: bd = {b.name: g.ghi(Kv[o.name][:, q]) for q, b in enumerate(o.data.shape_keys.key_blocks[1:]) if b.name in L.K}
            D.append(dict(luoi=j, ma_tran=ghi_mt(M @ G), an=None, bien_dang=bd, tham_so={'sang': g.ghi(Sg[:, rs.index(r)] / .5)} if r in rs else {}, **da.ghi(o, g)))
            a = o.data.attributes.get('dai_long')
            if a is not None:
                dai, h = _lay(a.data, 'value', 1)[L.goc], _lay(o.data.attributes['huong_long'].data, 'vector', 3)[L.goc]
                long.append(dict(luoi=j, dai=g.ghi(dai), huong=g.ghi(h), theo=len(D) - 1, lop=16, vat_lieu=X.them_vl('Long', nham=.55, loai='long')))
        j_nen, so_phao = {}, 0
        for i, (M, loai) in tu_chay.items():
            la_phao = loai == 'phao'; k_phao = so_phao; so_phao += la_phao
            if not th[i]: continue
            o = nen[i]; L = X.mesh(o.data, Mn[i]); p = o.data.as_pointer()
            if p not in j_nen: j_nen[p] = X.ghi(L, khoi=True)
            _, sang_, _, tat = phao_no(gio_nen, k_phao)
            D.append(dict(luoi=j_nen[p], ma_tran=ghi_mt(M), an=g.ghi(tat.astype('f4')) if la_phao else None, bien_dang={}, tham_so={'sang': g.ghi(sang_)} if la_phao else {}, nen='vat' if la_phao else loai, **({'mau': [round(float(x), 4) for x in o.color[:3]]} if (L.C[:, 3] < .999).any() else {}), **({} if o.visible_shadow else {'bong': False})))
        J['den'] = [dict(ma_tran=ghi_mt(Ld[:, i]), manh=g.ghi(Le[:, i]), mau=[round(float(x), 4) for x in o.data.color], goc=round(o.data.spot_size, 4), mem=round(o.data.spot_blend, 3)) for i, o in enumerate(den) if Le[:, i].max() > 1e-3]
        J.update(luoi=X.luoi, vat_lieu=X.vl, vat=vat, dong=D, long=long); nhip('nhan_vat'); hu = hieu_ung.xuat(phim, g); nhip('hieu_ung')
        if hu: J['hieu_ung'] = hu
        if phim._tt_troi and phim._tt_troi['kieu'] != 'u_am': J['thoi_tiet'] = {'uot' if phim._tt_troi['kieu'] == 'mua' else 'tuyet': [float(x) for x in phim._muc_troi(len(HINH))]}
        do['mb'] = round(g.n / 1e6, 1)
    finally: tb.close()
    with open(os.path.join(thu_muc, 'canh.json'), 'w', encoding='utf-8') as f: json.dump(J, f, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    do.update(tong=round(time.time() - t0, 2), luoi=len(X.luoi), vat_lieu=len(X.vl), dong=len(D), dong_truoc_gop=len(dong)); bao(1.); return do
