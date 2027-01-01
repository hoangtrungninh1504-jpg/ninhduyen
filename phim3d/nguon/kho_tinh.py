"""Kho kết quả tính: những phép tính nặng chỉ phụ thuộc đầu vào (giải cái ôm, cắt lưới theo màu, lưới xa) thì nhớ lên đĩa.
Sửa một dòng trong canh.py rồi dựng lại, phần không đổi được đọc ra thay vì tính lại; kết quả giống từng bit.

    kq = kho_tinh.nho('om', 'tuong_tac', (so_do_A, so_do_B), lambda: giai(...))

Kho là thư mục "tinh" trong kho đệm (xem kho_dem.py; NTV_KHO_DEM=tat là không dùng). Tên tệp: <món>-<khoá>.dem.
Khoá băm từ nội dung đầu vào, mã nguồn của mô đun (cùng mọi mô đun nó nhập), bản numpy, bản Blender: đổi thứ gì cũng tự tính lại.
Đầu tệp có tổng kiểm: tệp hỏng, chép dở thì bỏ đi và tính lại. Ghi ra tệp tạm rồi đổi tên nên hai tiến trình chạy cùng lúc không đọc phải tệp dở.
Kho lớn quá NTV_KHO_TINH_MB (mặc định 600) thì xóa bớt món lâu không dùng. Mọi trục trặc với kho chỉ làm chậm, không làm hỏng phim.
"""
import atexit, hashlib, io, os, pickle, re, shutil, sys, tempfile, threading, time
import numpy as np
import kho_dem

DAU, PHIEN = b'NTVTINH1', 1
DUOI, CHUA_LAI = '.dem', 1 << 30      # luôn chừa lại 1 GB đĩa trống
CHO_PHEP = {('numpy', 'ndarray'), ('numpy', 'dtype'), ('numpy._core.multiarray', '_reconstruct'), ('numpy._core.multiarray', 'scalar'), ('numpy._core.numeric', '_frombuffer'),
            ('numpy.core.multiarray', '_reconstruct'), ('numpy.core.multiarray', 'scalar'), ('numpy.core.numeric', '_frombuffer')}
_ma, _khoa_luong, _da_ghi = {}, threading.Lock(), [False]
dem = dict(trung=0, truot=0)


def thu_muc(): return os.path.join(kho_dem._kho(), 'tinh')


def gioi_han():
    try: return max(0., float(os.environ.get('NTV_KHO_TINH_MB') or 600)) * 1e6      # 0: không dùng kho này, kho bối cảnh và nhân vật vẫn dùng
    except ValueError: return 600e6


def tat(): return kho_dem.tat() or gioi_han() == 0


# ───────────────────────── khoá ─────────────────────────
def _ta(x, chu, mang):
    """Tả một giá trị kèm kiểu của nó, để 1 và 1.0, [1, 2] và [12] không lẫn nhau. Chữ vào chu, khối byte lớn vào mang."""
    if x is None or isinstance(x, (bool, int, float, str, np.generic)): chu.append(f'{type(x).__name__}:{x!r},')
    elif isinstance(x, (bytes, memoryview)): chu.append(f'b{len(x)},'); mang.append(x)
    elif isinstance(x, np.ndarray):
        if x.dtype.hasobject: chu.append(f'o{x.shape}'); _ta(x.ravel().tolist(), chu, mang); return
        chu.append(f'a{x.dtype.str}{x.shape},')
        if x.size: mang.append(np.ascontiguousarray(x).data)
    elif isinstance(x, dict):
        chu.append('{')
        for k, v in x.items(): _ta(k, chu, mang); _ta(v, chu, mang)
        chu.append('}')
    elif isinstance(x, (list, tuple)):
        chu.append('[' if isinstance(x, list) else '(')
        for v in x: _ta(v, chu, mang)
        chu.append(']')
    elif isinstance(x, (set, frozenset)): chu.append('tap'); _ta(sorted(x, key=repr), chu, mang)
    else: raise TypeError(f'không băm được {type(x).__name__}')


def bam(*x):
    chu, mang = [], []; _ta(x, chu, mang); h = hashlib.blake2b(digest_size=16); b = ''.join(chu).encode('utf-8', 'surrogatepass'); h.update(b'%d.' % len(b)); h.update(b)
    for m in mang: h.update(m)
    return h.hexdigest()


def _ma_nguon(mo_dun):
    """Khoá của mã nguồn, băm một lần lúc dùng đầu tiên. Cả tệp này cũng tính vào."""
    with _khoa_luong:
        if mo_dun not in _ma:
            import bpy
            ds = {}
            for m in (mo_dun, 'kho_tinh'): kho_dem._nguon(m, ds)
            _ma[mo_dun] = bam(PHIEN, bpy.app.version_string, np.__version__, sys.version_info[:2], sys.platform, sys.byteorder, sorted(ds.items()))
        return _ma[mo_dun]


# ───────────────────────── tệp ─────────────────────────
class _Doc(pickle.Unpickler):
    """Chỉ dựng lại số, chữ, danh sách và mảng numpy: tệp lạ trong kho không chạy được mã."""
    def find_class(s, mo_dun, ten):
        if (mo_dun, ten) in CHO_PHEP: return super().find_class(mo_dun, ten)
        raise pickle.UnpicklingError(f'kho có kiểu lạ {mo_dun}.{ten}')


def _tong(b): return hashlib.blake2b(b, digest_size=16).digest()


def _doc(f):
    """(có, giá trị). Tệp hỏng thì xóa."""
    try:
        with open(f, 'rb') as t: b = t.read()
    except OSError: return False, None
    try:
        than = memoryview(b)[len(DAU) + 16:]
        if b[:len(DAU)] != DAU or _tong(than) != b[len(DAU):len(DAU) + 16]: raise ValueError('sai tổng kiểm')
        x = _Doc(io.BytesIO(than)).load()
    except Exception as e:
        kho_dem._bao(f'{os.path.basename(f)} bị hỏng, tính lại ({type(e).__name__}: {e})')
        try: os.remove(f)
        except OSError: pass
        return False, None
    try: os.utime(f)      # món còn dùng thì dọn sau cùng
    except OSError: pass
    return True, x


def _ghi(f, x, giay=9.):
    """giay: tính mất bao lâu. Tính nhanh hơn đọc lại từ đĩa (chừng 150 MB mỗi giây kể cả băm) thì không cất."""
    tam = None
    try:
        b = pickle.dumps(x, 5)
        if giay < .003 + len(b) / 150e6: return
        _Doc(io.BytesIO(b)).load()      # món không đọc lại được thì thà không cất
        d = os.path.dirname(f); os.makedirs(d, exist_ok=True)
        if len(b) > gioi_han() / 4 or shutil.disk_usage(d).free < CHUA_LAI + len(b): return
        h, tam = tempfile.mkstemp(DUOI, 'tam_', d)
        with os.fdopen(h, 'wb') as t: t.write(DAU); t.write(_tong(b)); t.write(b)
        os.chmod(tam, 0o644); os.replace(tam, f); tam = None; _da_ghi[0] = True
    except Exception as e:      # Windows: tiến trình kia đang mở đúng tệp này thì nó đã có sẵn nội dung y hệt
        if not (isinstance(e, PermissionError) and os.path.exists(f)): kho_dem._bao(f'chưa cất được {os.path.basename(f)} ({type(e).__name__}: {e})')
    finally:
        try: tam and os.remove(tam)
        except OSError: pass


def don(d=None, toi_da=None):
    """Xóa món lâu không dùng nhất cho tới khi kho còn 80% mức cho phép, và tệp tạm bỏ lại quá một giờ."""
    d = d or thu_muc(); toi_da = gioi_han() if toi_da is None else toi_da; ds, nay = [], time.time()
    try:
        with os.scandir(d) as q:
            for f in q:
                try: s = f.stat()
                except OSError: continue
                if f.name.startswith('tam_') and f.name.endswith(DUOI):
                    if nay - s.st_mtime > 3600:
                        try: os.remove(f.path)
                        except OSError: pass
                elif f.name.endswith(DUOI): ds.append((s.st_mtime, s.st_size, f.path))
    except OSError: return
    tong = sum(x[1] for x in ds)
    if tong <= toi_da: return
    for _, n, f in sorted(ds):
        if tong <= .8 * toi_da: break
        try: os.remove(f); tong -= n
        except OSError: pass      # đang bị giữ thì để lần sau


@atexit.register
def _cuoi():
    if _da_ghi[0]: don()


def nho(mon, mo_dun, vao, tinh):
    """tinh() hoặc kết quả đã nhớ của đúng đầu vào này. tinh phải là hàm thuần: chỉ phụ thuộc vao và mã nguồn của mo_dun, trả về số, chữ, danh sách, dict, mảng numpy."""
    if tat(): return tinh()
    try: f = os.path.join(thu_muc(), f"{re.sub(r'[^A-Za-z0-9]+', '_', mon)}-{bam(_ma_nguon(mo_dun), vao)}{DUOI}"); co, x = _doc(f)
    except Exception as e: kho_dem._bao(f'không dùng được kho cho {mon} ({type(e).__name__}: {e})'); return tinh()
    if co: dem['trung'] += 1; return x
    t = time.perf_counter(); x = tinh(); dem['truot'] += 1; _ghi(f, x, time.perf_counter() - t); return x
