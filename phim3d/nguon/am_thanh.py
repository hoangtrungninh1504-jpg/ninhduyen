"""Bộ tổng hợp âm thanh hoạt hình: mọi tiếng đều dựng bằng toán, không dùng bản thu nào (hợp đồng: AM_THANH.md, bảng: tuy_chon_am.json).

    a = tao(ct, hz=48000)              # công thức -> mảng (n, 2) float32, cùng công thức luôn ra cùng một âm
    a = tao('coi_xe')                  # hoặc gọi bằng tên trong CO_SAN
    ghi_wav(tep, a, hz); a, hz = doc_wav(tep)
    a = ve_chuan(a, -18, hz)           # đưa về cùng một mức to, không vỡ tiếng
    a = lap_muot(a, hz)                # biến một đoạn bất kỳ thành đoạn lặp không nghe thấy chỗ nối
    a = dong_co_theo(toc, 1/24, hz)    # tiếng động cơ theo dãy tốc độ (m/s) của xe trong phim
    python am_thanh.py <cong_thuc.json> <ra.wav>

Công thức thiếu trường hoặc có giá trị lạ thì lấy mặc định hay kéo về trong khoảng; công thức không dùng được thì ném ValueError tiếng Việt.
Môi trường và nhạc `ket = lap` được dựng thành vòng tròn: mẫu cuối nối liền mẫu đầu, phát lặp lại là liền tiếng."""
import sys, os, json, math, struct, zlib
import numpy as np
from math import pi
from functools import lru_cache
from scipy.signal import butter, sosfilt, lfilter, oaconvolve, resample_poly
from scipy.ndimage import minimum_filter1d, uniform_filter1d
from scipy.fft import rfft, irfft, rfftfreq, next_fast_len

DAI_MAX = 60.          # giây, không công thức nào dài hơn
LOP_MAX = 12
MUC_CHUAN = -18.       # LUFS: mọi âm dựng ra đều to ngang nhau, phim tự chỉnh to nhỏ
DINH = 10**(-1.5/20)   # đỉnh mẫu cao nhất, chừa chỗ cho lúc nén MP4
F4 = np.float32


# ───────────────────────── công thức ─────────────────────────
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tuy_chon_am.json'), encoding='utf-8') as _f: BANG = json.load(_f)['loai']
CO_SAN = {m['ma']: {'nhom': 'am_thanh', 'loai': l, 'ten': m['ten'], 'gia_tri': m['gia_tri']} for l, b in BANG.items() for m in b['mau_san']}


def _la_so(x): return isinstance(x, (int, float)) and not isinstance(x, bool) and abs(x) < 1e12      # abs(nan) < ... là sai nên nan, inf bị loại


def _lay(t, x):
    """Giá trị hợp lệ của trường t, sai thì mặc định."""
    k, md = t['kieu'], t['mac_dinh']
    if k == 'so':
        if t.get('diem') and isinstance(x, (list, tuple)):      # đường thay đổi: [[vị trí 0..1, giá trị], ...]
            d = [(min(1., max(0., float(p[0]))), float(min(t['max'], max(t['min'], p[1])))) for p in x[:16] if isinstance(p, (list, tuple)) and len(p) == 2 and _la_so(p[0]) and _la_so(p[1])]
            return sorted(d, key=lambda p: p[0]) if d else md
        return float(min(t['max'], max(t['min'], x))) if _la_so(x) else md
    if k == 'chon': return x if isinstance(x, str) and x in [c['ma'] for c in t['chon']] else md
    if k == 'bat': return x if isinstance(x, bool) else md
    return x if isinstance(x, str) else md


def du(ct):
    """Kiểm tra công thức, điền trường thiếu. Trả về (loại, giá trị)."""
    if isinstance(ct, str):
        if ct not in CO_SAN: raise ValueError(f'Không có âm nào tên "{ct[:40]}".')
        ct = CO_SAN[ct]
    if not isinstance(ct, dict): raise ValueError('Công thức âm thanh không đúng dạng.')
    l = ct.get('loai')
    if not isinstance(l, str) or l not in BANG: raise ValueError('Công thức âm thanh thiếu loại, hoặc loại không có.')
    v = ct.get('gia_tri'); v = v if isinstance(v, dict) else {}
    g = {t['ma']: _lay(t, v.get(t['ma'])) for t in BANG[l]['truong']}
    if l == 'tu_do':
        ds = v.get('lop'); ds = ds if isinstance(ds, list) else []
        g['lop'] = [{t['ma']: _lay(t, x.get(t['ma'])) for t in BANG[l]['truong_lop']} for x in ds[:LOP_MAX] if isinstance(x, dict)]
        if not g['lop']: raise ValueError('Âm tự ghép cần ít nhất một lớp.')
    return l, g


# ───────────────────────── khối dựng ─────────────────────────
class Bo:
    """Bộ đồ nghề cho một âm: tần số mẫu, số ngẫu nhiên riêng, và ba núm chỉnh chung."""
    def __init__(s, hz, ten, hat=1, cao=0., manh=.6, nhanh=1.):
        s.hz, s.r = hz, np.random.default_rng([zlib.crc32(ten.encode()), int(hat)]); s.cao, s.manh, s.nhanh = 2**(cao/12), manh, nhanh

    def n(s, d): return max(8, int(round(d*s.hz)))
    def t(s, d): return np.arange(s.n(d), dtype=F4)/s.hz
    def khong(s, d): return np.zeros(s.n(d), F4)
    def u(s, a, b): return float(s.r.uniform(a, b))
    def on(s, d, mau=0): return on_mau(s.n(d), s.r, mau)
    def rung(s, d, f, nho=1.): return nho*cham(s.n(d), s.hz, f, s.r)      # trôi ngẫu nhiên chậm, khoảng -1..1

    def pha(s, f, d=None):
        """Pha (chu kỳ) của tần số f: số, hoặc đường [(vị trí, Hz)], hoặc mảng."""
        if isinstance(f, (int, float)): return (np.arange(s.n(d))*(f*s.cao/s.hz)), np.full(1, f*s.cao/s.hz)
        if isinstance(f, list): f = duong(s.n(d), f, True)
        dt = np.clip(f*s.cao/s.hz, 0, .45); return np.cumsum(dt, dtype=np.float64), dt

    def song(s, f, d=None, kieu='sin', rong=.5):
        """Dao động không răng cưa số."""
        p, dt = s.pha(f, d)
        if kieu == 'sin': return np.sin(2*pi*(p % 1)).astype(F4)
        if kieu == 'tam_giac': return (4*np.abs(p % 1-.5)-1).astype(F4)
        if kieu == 'vuong': return _rang(p, dt)-_rang(p+rong, dt)
        return _rang(p, dt)

    def loc(s, x, thap=None, cao=None, bac=2):
        """Lọc tĩnh: bỏ trên `thap` Hz, bỏ dưới `cao` Hz (theo núm cao thấp)."""
        for f, k in ((thap, 'low'), (cao, 'high')):
            if f:
                f = f*s.cao
                if f < s.hz*.47: x = sosfilt(butter(bac, max(f, 10.), k, fs=s.hz, output='sos'), x, axis=0).astype(F4)
                elif k == 'high': x = x*0
        return x

    def dai(s, x, f, q=1.):
        """Dải quanh f, q càng lớn càng hẹp."""
        w = 2*pi*min(f*s.cao, s.hz*.45)/s.hz; al = np.sin(w)/2/q
        return lfilter([al, 0, -al], [1+al, -2*np.cos(w), 1-al], x).astype(F4)

    def ld(s, x, f, kieu='thap', q=1.):
        """loc_dong theo núm cao thấp."""
        return loc_dong(x, s.hz, [(u, v*s.cao) for u, v in f] if isinstance(f, list) else f*s.cao, kieu, q)

    def tat(s, d, tau, vao=.002):
        t = s.t(d); return np.minimum(t/max(vao, 1e-4), 1)*np.exp(-t/tau)

    def chuong(s, d, f, ti=(1, 2.76, 5.4, 8.9), to=(1, .5, .25, .12), tau=.6):
        """Các âm thành phần không đều như chuông, thanh gỗ, kim loại; âm cao tắt nhanh hơn."""
        t = s.t(d); x = np.zeros(len(t), F4)
        for a, b in zip(ti, to):
            if f*s.cao*a < s.hz*.45: x += b*np.sin(2*pi*(f*s.cao*a)*t+s.u(0, 6))*np.exp(-t/(tau/a**.7))
        return x*np.minimum(t/.0015, 1)

    def loi(s, d, f0, am, co=1., tho=.08, ram=0., ram_hz=28.):
        """Giọng cách điệu: dây thanh là răng cưa, cổ họng là các dải cộng hưởng trượt theo nguyên âm.
        f0 đường Hz, am [(vị trí, 'a')], co cổ họng nhỏ (>1) hay to (<1), tho hơi thở, ram độ gằn."""
        n = s.n(d); f = duong(n, f0, True) if isinstance(f0, list) else np.full(n, float(f0)); f = f*(1+.012*s.rung(d, 9))
        x = s.song(f, kieu='rang_cua')*(1-tho)+tho*.7*s.on(d)
        if ram:
            g = s.song(np.full(n, ram_hz)*(1+.25*s.rung(d, 12)))/2+.5; x = x*(1-ram*g)
        vt = [p for p, _ in am]; F = np.array([NGUYEN_AM[c] for _, c in am], float)*co*s.cao**.5; B = np.array([90, 130, 220])*max(co, .6)*1.3

        def g(fr, u):
            y = np.full((len(u), len(fr)), .03, F4)
            for i, a in enumerate((1, .9, .55)): y += a/(1+((fr-np.interp(u, vt, F[:, i])[:, None])/B[i])**2)**.7
            return y*(1+(np.minimum(fr, 2600)/450)**2)**.15*(1-.5*np.exp(-(fr/200)**2))/(1+(fr/5200)**4)      # bớt nốt gốc, thêm hài cao cho giọng rõ trên loa nhỏ
        return pho_dong(x, s.hz, g)


NGUYEN_AM = {'a': (820, 1250, 2700), 'e': (520, 1900, 2650), 'i': (300, 2350, 3050), 'o': (480, 880, 2550), 'u': (310, 720, 2300), 'm': (230, 900, 2100), 'w': (400, 1150, 2400)}


def duong(n, diem, log=False):
    x, y = [p[0] for p in diem], np.array([p[1] for p in diem], float); u = np.linspace(0, 1, n)
    return np.exp(np.interp(u, x, np.log(np.maximum(y, 1e-3)))) if log else np.interp(u, x, y)


def _rang(p, dt):
    p = p % 1; dt = np.broadcast_to(dt, p.shape); y = 2*p-1      # polyBLEP: vuốt chỗ nhảy bậc
    a = p < dt; t = p[a]/dt[a]; y[a] -= 2*t-t*t-1
    a = p > 1-dt; t = (p[a]-1)/dt[a]; y[a] -= t*t+2*t+1
    return y.astype(F4)


def on_vong(n, hz, r, ham):
    """Nhiễu có phổ ham(Hz), khép vòng: mẫu cuối nối liền mẫu đầu. Độ lệch chuẩn 1."""
    f = rfftfreq(n, 1/hz).astype(F4); g = np.nan_to_num(np.asarray(ham(np.maximum(f, hz/n)), F4)); g[0] = 0
    x = irfft(g*r.standard_normal((len(f), 2), F4).view(np.complex64)[:, 0], n)
    return (x/max(float(x.std()), 1e-12)).astype(F4)


def on_mau(n, r, mau=0):
    """Nhiễu trắng (0), hồng (1), nâu (2)."""
    if mau == 0: return r.standard_normal(n, F4)
    m = next_fast_len(n+64, real=True); return on_vong(m, m, r, lambda f: np.maximum(f/m*48000, 20)**(-mau/2.))[:n]


def cham(n, hz, f, r):
    """Đường trôi ngẫu nhiên khép vòng, đổi chừng f lần mỗi giây, chủ yếu trong -1..1."""
    m = max(4, int(round(n/hz*f*2))); y = r.uniform(-1, 1, m); u = np.arange(n)*(m/n); i = u.astype(np.int64); w = u-i; w = w*w*(3-2*w)
    return (y[i % m]*(1-w)+y[(i+1) % m]*w).astype(F4)


def pho_dong(x, hz, ham, N=1024):
    """Lọc thay đổi theo thời gian: ham(tần số, vị trí 0..1 của từng khung) -> hệ số (khung, tần số)."""
    N = max(256, int(2**round(np.log2(N*hz/48000)))); H = N//4; n = len(x); w = np.hanning(N+1)[:-1].astype(F4); fr = rfftfreq(N, 1/hz).astype(F4)
    k = (n+N)//H+1; k += -k % 4; y = np.pad(x.astype(F4), (N, N+k*H-n)); ra = np.zeros(len(y)+N, F4)
    for a in range(0, k, 2048):      # từng đoạn cho đỡ tốn bộ nhớ
        b = min(k, a+2048); K = np.lib.stride_tricks.sliding_window_view(y, N)[a*H:b*H:H]*w
        u = np.clip((np.arange(a, b)*H-N/2)/n, 0, 1); K = irfft(rfft(K)*ham(fr, u), N)*w
        for j in range(4):
            q = K[j::4].reshape(-1); i = (a+j)*H; ra[i:i+len(q)] += q
    return ra[N:N+n]/1.5


def loc_dong(x, hz, f, kieu='thap', q=1.):
    """Lọc có tần số cắt f (số, đường hoặc mảng) thay đổi theo thời gian."""
    if isinstance(f, (int, float)): f = [(0, f)]
    if isinstance(f, list): vt, F = np.array([p[0] for p in f]), np.log([max(p[1], 10) for p in f])
    else: vt, F = np.linspace(0, 1, len(f)), np.log(np.maximum(f, 10))

    def g(fr, u):
        z = np.maximum(fr, 1)/np.exp(np.interp(u, vt, F))[:, None].astype(F4)
        if kieu == 'dai': return 1/np.sqrt(1+(q*2*(z-1/z))**2)
        if kieu == 'cao': z = 1/z
        return 1/np.sqrt((1-z*z)**2+(z/max(q, .5))**2)
    return pho_dong(x, hz, g)


def dat(buf, x, i, to=1., vong=False):
    """Cộng x vào buf từ mẫu i; vong thì phần thừa quay lại đầu."""
    n, i = len(buf), int(i)
    if vong:
        i %= n
        while len(x): m = min(n-i, len(x)); buf[i:i+m] += x[:m]*to; x = x[m:]; i = 0
    elif i < n:
        if i < 0: x = x[-i:]; i = 0
        m = min(n-i, len(x)); buf[i:i+m] += x[:m]*to
    return buf


def hai_ben(x, lech=0.):
    """Đặt tiếng một kênh vào trái (-1) .. phải (1), công suất không đổi."""
    g = (np.clip(lech, -1, 1)+1)*pi/4; return np.stack([x*np.cos(g), x*np.sin(g)], 1).astype(F4)*F4(2**.5)


@lru_cache(8)
def _phong(hz, dai, sang):
    """Tiếng vọng của căn phòng: nhiễu tắt dần, tiếng cao tắt trước."""
    n = int(dai*hz); r = np.random.default_rng(7); t = np.arange(n)/hz; ir = np.zeros((n, 2), F4)
    for c in (0, 1):
        x = r.standard_normal(n); a = sosfilt(butter(1, min(sang, hz*.45), 'low', fs=hz, output='sos'), x)*np.exp(-t*6.9/dai); b = sosfilt(butter(1, min(sang*2.5, hz*.45), 'low', fs=hz, output='sos'), x)*np.exp(-t*16/dai)
        ir[:, c] = sosfilt(butter(2, 180, 'high', fs=hz, output='sos'), a+.7*b)*np.minimum(t/.004, 1)
    return ir/np.sqrt((ir**2).sum(0))


def vang(a, hz, luong, dai=1.2, sang=4500., vong=False):
    """Thêm tiếng vang; vong thì đuôi vang quay về đầu đoạn."""
    if luong <= 0: return a
    ir = _phong(hz, dai, sang); n = len(a); w = oaconvolve(a, ir, axes=0).astype(F4)
    if vong: b = np.zeros_like(a); dat(b, w, 0, vong=True); w = b
    return a+w[:n]*luong


# ───────────────────────── mức to ─────────────────────────
def _loc_k(hz):
    """Bộ lọc tai người của chuẩn ITU-R BS.1770."""
    f, G, Q = 1681.974450955533, 3.999843853973347, .7071752369554196; K = np.tan(pi*f/hz); V = 10**(G/20); Vb = V**.4996667741545416; a = 1+K/Q+K*K
    s1 = [(V+Vb*K/Q+K*K)/a, 2*(K*K-V)/a, (V-Vb*K/Q+K*K)/a, 1, 2*(K*K-1)/a, (1-K/Q+K*K)/a]
    f, Q = 38.13547087602444, .5003270373238773; K = np.tan(pi*f/hz); a = 1+K/Q+K*K
    return np.array([s1, [1, -2, 1, 1, 2*(K*K-1)/a, (1-K/Q+K*K)/a]])


def do_to(a, hz=48000):
    """Độ to LUFS. Từ 3 giây trở lên: trung bình có bỏ khoảng lặng; ngắn hơn: 0,4 giây to nhất."""
    a = np.asarray(a, F4); a = a[:, None] if a.ndim == 1 else a; w, h = int(.4*hz), int(.1*hz)
    p = np.zeros(len(a)+2*w)      # đệm hai đầu để tiếng rất ngắn vẫn nằm trọn một ô
    y = sosfilt(_loc_k(hz), a, axis=0); p[w:w+len(a)] = (y.astype(np.float64)**2).sum(1)
    if a.shape[1] == 1: p *= 2
    c = np.concatenate([[0], np.cumsum(p)]); z = np.maximum((c[w::h]-c[:-w:h][:len(c[w::h])])/w, 0)
    if len(a) >= 3*hz:
        z = z[z > 10**((-70+.691)/10)]
        if len(z): z = z[z > z.mean()*.1]
        m = z.mean() if len(z) else 0
    else: m = z.max()
    return float(-.691+10*np.log10(m)) if m > 1e-10 else -100.


def chan_dinh(a, hz, dinh=DINH, vong=False):
    """Ghìm đỉnh êm, có nhìn trước 4 ms, nên không vỡ tiếng."""
    d = np.abs(a).max(1)
    if not len(d) or d.max() <= dinh: return a
    L = max(3, int(.004*hz)); k = 'wrap' if vong else 'nearest'; g = np.minimum(1, dinh/np.maximum(d, 1e-9)).astype(np.float64)
    if 2*L+1 >= len(g): return a*F4(dinh/d.max())
    g = minimum_filter1d(g, 2*L+1, mode=k); g = uniform_filter1d(uniform_filter1d(g, L, mode=k), L, mode=k)
    return np.clip(a*g[:, None].astype(F4), -dinh, dinh)


def ve_chuan(a, dich_db=MUC_CHUAN, hz=48000, vong=False):
    """Đưa về độ to dich_db (LUFS), đỉnh không quá DINH. Im lặng thì trả nguyên."""
    a = np.nan_to_num(np.asarray(a, F4), posinf=0, neginf=0); a = a[:, None] if a.ndim == 1 else a
    for _ in range(4):
        d = do_to(a, hz)
        if d <= -99 or abs(dich_db-d) < .15: break
        a = chan_dinh(a*F4(10**(np.clip(dich_db-d, -60, 60)/20)), hz, vong=vong)
    return chan_dinh(a, hz, vong=vong)


def lap_muot(a, hz=48000, giay=.5):
    """Trộn đuôi vào đầu để đoạn âm lặp liền. Đoạn trả về ngắn hơn `giay` giây."""
    n = len(a); m = min(int(giay*hz), n//3)
    if m < 8: return a
    w = np.linspace(0, 1, m, dtype=F4); w = w*w*(3-2*w)*F4(pi/2); w = w.reshape(-1, *[1]*(a.ndim-1)); b = a[:n-m].copy(); b[:m] = a[:m]*np.sin(w)+a[n-m:]*np.cos(w)
    return b


# ───────────────────────── tệp WAV ─────────────────────────
def ghi_wav(tep, a, hz=48000):
    """WAV PCM 16-bit. Ghi ra tệp tạm rồi mới đổi tên, nên không bao giờ để lại tệp dở."""
    a = np.nan_to_num(np.asarray(a, np.float64)); a = a[:, None] if a.ndim == 1 else a; k = a.shape[1]
    d = (np.clip(np.round(a*32767), -32768, 32767)).astype('<i2').tobytes(); tam = f'{tep}.{os.getpid()}.tam'
    try:
        with open(tam, 'wb') as f: f.write(b'RIFF'+struct.pack('<I', 36+len(d))+b'WAVEfmt '+struct.pack('<IHHIIHH', 16, 1, k, int(hz), int(hz)*k*2, k*2, 16)+b'data'+struct.pack('<I', len(d))+d)
        os.replace(tam, tep)
    finally:
        if os.path.exists(tam): os.remove(tam)
    return tep


def doc_wav(tep):
    """Đọc WAV (8, 16, 24, 32 bit hoặc số thực) -> (mảng (n, 2) float32, tần số mẫu)."""
    with open(tep, 'rb') as f: b = f.read()
    if b[:4] != b'RIFF' or b[8:12] != b'WAVE': raise ValueError(f'{os.path.basename(str(tep))} không phải tệp WAV.')
    i, m, d = 12, None, None
    while i+8 <= len(b) and d is None:
        ma, n = b[i:i+4], struct.unpack('<I', b[i+4:i+8])[0]; c = b[i+8:i+8+n]
        if ma == b'fmt ' and len(c) >= 16:
            m = list(struct.unpack('<HHIIHH', c[:16]))
            if m[0] == 0xFFFE and len(c) >= 26: m[0] = struct.unpack('<H', c[24:26])[0]
        elif ma == b'data': d = c
        i += 8+n+(n & 1)
    if not m or d is None or not m[1] or not m[2]: raise ValueError(f'Tệp WAV {os.path.basename(str(tep))} bị hỏng.')
    kieu, k, hz, _, _, bit = m
    if (kieu, bit) in ((3, 32), (3, 64)): x = np.frombuffer(d[:len(d)//(bit//8)*(bit//8)], f'<f{bit//8}')
    elif (kieu, bit) == (1, 8): x = (np.frombuffer(d, 'u1').astype(F4)-128)/128
    elif (kieu, bit) in ((1, 16), (1, 32)): x = np.frombuffer(d[:len(d)//(bit//8)*(bit//8)], f'<i{bit//8}').astype(np.float64)/2**(bit-1)
    elif (kieu, bit) == (1, 24): y = np.frombuffer(d[:len(d)//3*3], 'u1').reshape(-1, 3).astype(np.int32); x = ((y[:, 0] << 8 | y[:, 1] << 16 | y[:, 2] << 24) >> 8)/2**23
    else: raise ValueError('Kiểu tệp WAV này chưa đọc được.')
    x = np.nan_to_num(x[:len(x)//k*k].reshape(-1, k).astype(F4)); return (np.repeat(x, 2, 1) if k == 1 else x[:, :2].copy()), hz


# ───────────────────────── tiếng động: xe cộ ─────────────────────────
TIENG = {}      # mã -> (hàm(bộ, giây), giây mặc định, ngắn nhất, dài nhất)


def tieng(ma, md, a, b):
    def f(h): TIENG[ma] = (h, md, a, b); return h
    return f


def _coi(k, d, fs, sang=2600, kieu='rang_cua', hoi=0., vao=.012, ra=.04, len_=.985):
    """Một hơi còi: vài nốt vang cùng lúc, hơi vuốt lên khi bắt đầu."""
    n = k.n(d); t = k.t(d); f = 1-(1-len_)*np.exp(-t/.03); x = sum(k.song(f*q*(1+.002*i), kieu=kieu) for i, q in enumerate(fs))/len(fs)
    if hoi: x = x+hoi*k.dai(k.on(d), fs[-1]*2, 1.2)
    x = k.loc(np.tanh(x*(1+1.6*k.manh)), sang*(.6+.8*k.manh), 120); return x*np.minimum(1, np.minimum(t/vao, (d-t).clip(0)/ra))


def _lap(k, D, mau, ham):
    """Lặp nhịp [(giây kêu, giây nghỉ)] cho hết D."""
    x = k.khong(D); t = i = 0
    while t < D-.03:
        a, b = mau[i % len(mau)]; a, b = a/k.nhanh, b/k.nhanh
        if i and D-t < .7*a: break      # không để tiếng cuối bị cụt
        a = min(a, D-t); dat(x, ham(a, i), t*k.hz); t += a+b; i += 1
    return x


@tieng('coi_xe', .85, .15, 60)
def _(k, D): return _lap(k, D, [(.17, .1), (.52, .35)], lambda d, i: _coi(k, d, (415, 523)))
@tieng('coi_tai', 1.5, .3, 60)
def _(k, D): return _lap(k, D, [(1.5, .5)], lambda d, i: _coi(k, d, (147, 185, 220), 2200, hoi=.12, vao=.05, ra=.12, len_=.93))
@tieng('coi_tau', 2.6, .5, 60)
def _(k, D): return _lap(k, D, [(.7, .2), (1.7, .6)], lambda d, i: _coi(k, d, (311, 370, 466, 554), 3200, 'tam_giac', .5, .09, .25, .94))
@tieng('coi_tau_thuy', 3.2, .8, 60)
def _(k, D): return _lap(k, D, [(3.2, 1.2)], lambda d, i: _coi(k, d, (82, 123.5, 165), 900, hoi=.1, vao=.18, ra=.5, len_=.95))


@tieng('coi_vui', 1.5, .5, 60)
def _(k, D):
    cao = (0, 4, 7, 12, 7, 12); return _lap(k, D, [(.13, .03)]*3+[(.26, .04), (.13, .03), (.48, .3)], lambda d, i: _coi(k, d, [349*2**(cao[i % 6]/12)*q for q in (1, 1.5)], 3000, ra=.025))


@tieng('coi_cap_cuu', 3., .5, 60)
def _(k, D):
    t = k.t(D); f = 930*2**(.62*np.sin(2*pi*.55*k.nhanh*t-pi/2)); x = k.song(f, kieu='vuong')+.5*k.song(f*1.005)
    return k.loc(np.tanh(x), 2600+1800*k.manh, 300)*np.minimum(1, np.minimum(t/.05, (D-t)/.15))


# thân xe vang ở những dải nào: (Hz, độ hẹp, độ to)
THAN_CON = ((75, .9, .55), (170, 1.2, .8), (430, 1.2, 1.), (1150, 1., .7))
THAN_TO = ((55, .8, .6), (120, 1.1, .9), (290, 1.1, 1.), (850, 1., .65))


def _may(k, f, xl=4, tho=.35, than=THAN_CON, manh=None):
    """Máy nổ: mỗi lần nổ là một xung, các xi lanh hơi lệch nhau nên nghe rền chứ không phẳng. f: số lần nổ mỗi giây (mảng)."""
    f = f*k.cao; n = len(f); p = np.cumsum(f/k.hz); i = p.astype(np.int64); u = (p-i).astype(F4); m = k.manh if manh is None else manh
    g = (1+.3*k.r.uniform(-1, 1, xl))[i % xl]*(1+.14*k.r.uniform(-1, 1, 4096))[i % 4096]
    x = g*u**.25*np.exp(-5.5*u)-.17+tho*g*np.exp(-4*u)*on_mau(n, k.r)*.6
    c, k.cao = k.cao, k.cao**.4      # thân xe đổi ít hơn tiếng máy
    y = sum(a*k.dai(x, q, w) for q, w, a in than); k.cao = c
    return k.loc(k.loc(np.tanh(y*(1.5+4*m)), 1500+5000*m), None, 110, 1)      # bớt trầm để loa nhỏ vẫn nghe ra máy nổ


@tieng('dong_co', 4., .5, 60)
def _(k, D): f = 34+34*k.nhanh; return _may(k, f*(1+.02*k.rung(D, 3)))*_vien(k, D, .05)
@tieng('dong_co_to', 4., .5, 60)
def _(k, D): return _may(k, (15+16*k.nhanh)*(1+.03*k.rung(D, 3)), 6, .5, THAN_TO)*_vien(k, D, .05)
@tieng('xe_may', 3.5, .5, 60)
def _(k, D): return _may(k, (24+30*k.nhanh)*(1+.05*k.rung(D, 4)), 2, .3, ((130, 1.3, 1.), (340, 1.6, .9), (900, 1.6, .6), (2100, 1.2, .3)))*_vien(k, D, .05)


def _vien(k, D, a, b=None): t = k.t(D); return np.clip(np.minimum(t/a, (t[-1]-t)/(b or a)), 0, 1)


@tieng('no_may', 2.8, 1.2, 8)
def _(k, D):
    e = min(.9/k.nhanh, D*.4); t = k.t(D); x = k.khong(D); m = k.t(e); q = .5+.5*np.cos(2*pi*9*m)
    de = k.dai(k.song(230*(1-.13*q), kieu='rang_cua')+.6*k.on(e), 700, .8)*(.35+.65*q)*_vien(k, e, .02); dat(x, de, 0, .7)
    c = D-e; f = duong(k.n(c), [(0, 16), (.12, 100), (.25, 92), (.55, 36), (1, 32)]); y = _may(k, f)*np.minimum(k.t(c)/.03, 1)*duong(k.n(c), [(0, .7), (.12, 1), (.6, .55), (1, .5)])
    return dat(x, y, e*k.hz)*np.minimum(1, (D-t)/.2)


@tieng('tang_toc', 3., 1., 15)
def _(k, D):
    n = k.n(D); f = duong(n, [(0, 34), (.3, 120), (.34, 70), (.64, 150), (.68, 92), (1, 175)], True); x = _may(k, f, tho=.45, manh=min(1, k.manh+.2))
    return k.ld(x, [(0, 900), (.3, 4000), (.34, 1800), (.64, 5000), (.68, 2500), (1, 7000)])*duong(n, [(0, .4), (.3, .9), (.35, .6), (1, 1)])*_vien(k, D, .04, .25)


@tieng('phanh_gap', 1.3, .4, 6)
def _(k, D):
    n = k.n(D); f = duong(n, [(0, 1050), (.15, 1240), (.7, 1080), (1, 880)])*(1+.035*k.rung(D, 45)+.02*k.rung(D, 8)); x = np.tanh(1.6*(k.song(f)+.6*k.song(f*1.513, kieu='tam_giac')+.35*k.song(f*.5*(1+.02*k.rung(D, 60)))))
    x = k.dai(x, 1500, .5)+.35*k.manh*k.dai(k.on(D), 2600, .8)+.2*k.loc(k.on(D, 1), 400)
    return x*(.75+.25*k.rung(D, 30))*duong(n, [(0, 0), (.04, 1), (.8, .85), (.96, .5), (1, 0)])


@tieng('phanh_hoi', 1., .3, 5)
def _(k, D):
    x = k.ld(k.on(D), [(0, 5200), (.3, 6500), (1, 3000)], 'dai', .6); return x*(np.exp(-k.t(D)*3.2/D)+.6*k.tat(D, .03))*_vien(k, D, .004, .15)


@tieng('vut_qua', 1.8, .7, 6)
def _(k, D):
    v = 38*k.nhanh*(1.8/D)**.5; b = 4.; t = k.t(D); s = (t-D*.5)*v; R = np.sqrt(s*s+b*b); x = _may(k, np.full(len(t), 88.), tho=.6)+.9*k.loc(k.on(D, 1), 3500, 250)
    r = (t-(R-R.min())/340.*1.6)*k.hz; x = np.interp(r.clip(0, len(x)-1), np.arange(len(x)), x)      # Doppler hơi quá tay cho ra chất hoạt hình
    x = k.ld(x, np.maximum(700, 9000*(b/R)**.8)); return hai_ben(x*(b/R)**.9*_vien(k, D, .08), s/np.maximum(R, .1)*.85)


@tieng('xi_nhan', 2.4, .4, 60)
def _(k, D): return _lap(k, D, [(.09, .29)], lambda d, i: (k.chuong(d, 1900 if i % 2 else 2500, (1, 1.7, 3.1), (1, .7, .5), .012)+.4*k.loc(k.on(d), None, 2000)*k.tat(d, .003, .0005)))


@tieng('bip_lui', 2., .3, 60)      # ba nhịp 0,64 giây cộng 0,08 giây: lap_muot ăn đúng phần dư nên lặp mãi vẫn đều nhịp
def _(k, D): return _lap(k, D, [(.3, .34)], lambda d, i: k.loc(k.song(1046, d)+.22*k.song(2093, d)+.16*k.song(1046, d, 'tam_giac'), 3800)*_vien(k, d, .008, .03))


@tieng('lop_rit', 3., .4, 60)
def _(k, D):      # cao su miết đường: vài nốt trôi lệch nhau quanh 700 Hz, bỏ bớt tiếng cao cho khỏi chói; to đều từ đầu tới cuối để lặp được
    f = 700*(1+.05*k.rung(D, 2.5)+.022*k.rung(D, 38)); x = np.tanh(1.3*(k.song(f)+.55*k.song(f*1.335*(1+.012*k.rung(D, 14)))+.4*k.song(f*.5*(1+.02*k.rung(D, 50)), kieu='tam_giac')))
    x = x*(.8+.2*k.rung(D, 19))+(.5+.5*k.manh)*k.dai(k.on(D), 1100, .7)+.35*k.loc(k.on(D, 1), 500, 120); return k.loc(x, 2300+1200*k.manh, 220)*_vien(k, D, .03, 1e-3)


# ───────────────────────── tiếng động: hoạt hình ─────────────────────────
@tieng('boing', .9, .3, 3)
def _(k, D):
    t = k.t(D); u = t/D; f = 165*(1+.9*np.exp(-3*u))*(1+.32*np.exp(-2.2*u)*np.sin(2*pi*(13*k.nhanh)*t*(1+.35*u))); x = k.song(f)+.5*k.song(f*2.01, kieu='tam_giac')
    return k.ld(x, 900+2600*k.manh*np.exp(-3*u)*(1.2+np.sin(2*pi*13*k.nhanh*t)), 'thap', 2.5)*np.exp(-3.4*u)*np.minimum(t/.004, 1)


@tieng('lo_xo', 1.3, .4, 4)
def _(k, D):
    t = k.t(D); u = t/D; q = 24*k.nhanh*(1+1.2*u); f = 300*(1+.5*u); x = k.song(f*(1+.25*np.sin(2*pi*np.cumsum(q)/k.hz)))+.4*k.song(f*3.03)
    return k.dai(x, 900, .6)*np.exp(-3*u)*np.minimum(t/.003, 1)


@tieng('pop', .16, .06, .5)
def _(k, D):
    t = k.t(D); x = k.song(420+900*(1-np.exp(-t/(D*.16))))*np.exp(-t/(D*.2))*np.minimum(t/.0015, 1); return x+.25*k.manh*k.dai(k.on(D), 2500, .8)*k.tat(D, .006, .0008)


def _sao_truot(k, D, f):
    n = k.n(D); f = f*(1+.012*np.sin(2*pi*6.5*k.t(D))); return (k.song(f)+.12*k.song(f*2)+.06*k.song(f*3)+.09*k.ld(k.on(D), f, 'dai', 3))*_vien(k, D, .03, .06)


@tieng('truot_len', .8, .25, 4)
def _(k, D): return _sao_truot(k, D, duong(k.n(D), [(0, 480), (.15, 540), (1, 2100)], True))
@tieng('truot_xuong', 1., .25, 4)
def _(k, D): return _sao_truot(k, D, duong(k.n(D), [(0, 1900), (.12, 1800), (1, 330)], True))


@tieng('nhay', .38, .15, 1.2)
def _(k, D): n = k.n(D); f = duong(n, [(0, 230), (.12, 210), (1, 900)], True); return k.loc(k.song(f, kieu='vuong', rong=.3), 2200+2500*k.manh, 150)*np.exp(-2.6*k.t(D)/D)*_vien(k, D, .004, .04)


@tieng('roi', 2., .8, 6)
def _(k, D):
    a = D*.72; x = k.khong(D); dat(x, _sao_truot(k, a, duong(k.n(a), [(0, 1500), (1, 260)], True))*duong(k.n(a), [(0, .5), (1, 1)]), 0, .6); return dat(x, _thinh(k, D-a, 70), a*k.hz, 1.6)


def _thinh(k, d, f, tau=.12):
    """Cú nện trầm."""
    t = k.t(d); return (k.song(f*(1+1.6*np.exp(-t/.025)))*np.exp(-t/tau)+.5*k.loc(k.on(d), 900)*np.exp(-t/.03))*np.minimum(t/.002, 1)*_vien(k, d, 1e-4, .02)


@tieng('vut', .45, .15, 2)
def _(k, D): return k.ld(k.on(D), [(0, 500), (.55, 2600+2500*k.manh), (1, 700)], 'dai', 1.4)*np.sin(pi*np.linspace(0, 1, k.n(D))**1.3)**2


@tieng('chong_mat', 2.2, .6, 20)
def _(k, D):
    x = k.khong(D); t = 0.; i = 0
    while t < D-.1: dat(x, k.chuong(.5, (1568, 1976, 1760, 2093)[i % 4]*(1+.04*np.sin(i*.9)), tau=.16), t*k.hz, .8+.2*(i % 2)); t += .125/k.nhanh; i += 1
    s = k.t(D); return (x+.25*k.song(700+130*np.sin(2*pi*2.2*k.nhanh*s)))*_vien(k, D, .02, .25)


@tieng('tieng_no', 2.2, .8, 6)
def _(k, D):
    t = k.t(D); m = k.manh; no = k.ld(k.on(D, 1), [(0, 9000), (.05, 3500), (.25, 900), (1, 160)])*(np.exp(-t/(D*.2))+.25*np.exp(-t/(D*.08)))
    x = 1.1*no+.8*k.song(52+90*np.exp(-t/.07))*np.exp(-t/(D*.1)); x = k.loc(np.tanh(x*(1.4+2.5*m)), None, 60)
    # phần nghe được trên loa nhỏ: một tiếng "đoàng" giòn rồi thân "đùng" 150 đến 1500 Hz
    x = .55*x+1.5*k.loc(k.on(D), 4500, 350)*k.tat(D, .035, .0006)+1.5*np.tanh(3*k.loc(k.on(D, 1), 1500, 150)*k.tat(D, D*.075, .001))
    vun = k.khong(D)
    for _ in range(int(26*(.4+m))): dat(vun, k.dai(k.on(.05), k.u(500, 2600), 2)*k.tat(.05, .009), k.n(D)*k.r.beta(1.5, 4), k.u(.15, .6))
    return (x+.5*vun)*_vien(k, D, .0015, D*.25)


@tieng('bum_khoi', .7, .25, 2)
def _(k, D): t = k.t(D); return (k.ld(k.on(D), [(0, 3800), (.3, 1300), (1, 500)], 'dai', .5)*np.exp(-t/(D*.22))*np.minimum(t/.012, 1)+.7*k.song(90+160*np.exp(-t/.03))*np.exp(-t/.07))*_vien(k, D, .003, .08)


@tieng('va_cham', .55, .2, 2)
def _(k, D):
    x = .7*_thinh(k, D, 95, .09)+1.1*np.tanh(3*k.loc(k.on(D, 1), 1600, 160)*k.tat(D, .045, .0008)); return np.tanh((x+.8*k.chuong(D, 310, (1, 1.61, 2.47, 3.9), (1, .7, .5, .3), .07)+.7*k.manh*k.dai(k.on(D), 1800, .7)*k.tat(D, .018, .0008))*(1+2*k.manh))*_vien(k, D, .0008, .06)


@tieng('mop_bung', .6, .25, 1.5)
def _(k, D):      # miếng tôn bật ra: "bụp" vút lên, rồi tiếng tôn ngân rung rung như nắp hộp bánh
    t = k.t(D); b = k.song(170+520*(1-np.exp(-t/.022)))*np.exp(-t/.045)*np.minimum(t/.0015, 1); ton = k.chuong(D, 520, (1, 1.52, 2.31, 3.4), (1, .6, .4, .18), .13)*(1+.45*np.sin(2*pi*21*t))
    return (1.25*b+(.35+.3*k.manh)*ton+.3*k.dai(k.on(D), 1900, .8)*k.tat(D, .008, .0006))*_vien(k, D, .0008, .05)


@tieng('coc_dau', .3, .12, 1)
def _(k, D): return (k.chuong(D, 620, (1, 2.42, 4.1), (1, .35, .12), .07)+.4*k.dai(k.on(D), 1500, 1)*k.tat(D, .006, .0006))*_vien(k, D, .0008, .04)


@tieng('loang_xoang', 1.9, .6, 5)
def _(k, D):
    x = k.khong(D); n = int(9+9*k.manh)
    for i in range(n):
        q = min(1.2, D); y = k.chuong(q, k.u(380, 1500), (1, 1.48, 2.09, 2.83, 3.77, 5.2), (1, .9, .7, .6, .45, .3), k.u(.08, .3))+.5*k.dai(k.on(q), k.u(2000, 5000), .8)*k.tat(q, .02)
        dat(x, y, 0 if i == 0 else D*.75*k.r.beta(1.2, 2.2)*k.hz, 1.3 if i == 0 else k.u(.3, .9))
    return x*_vien(k, D, .001, D*.15)


@tieng('kinh_vo', 1.4, .5, 4)
def _(k, D):
    x = k.khong(D); dat(x, k.loc(k.on(.25), None, 1800)*k.tat(.25, .035, .0005), 0, 1.1)
    for _ in range(int(50+50*k.manh)):
        q = k.u(.05, .3); dat(x, k.chuong(q, 2100*2**k.u(0, 1.9), (1, 1.83, 2.6), (1, .5, .3), q*.3), D*.8*k.r.beta(1, 3.2)*k.hz, k.u(.08, .4))
    return x*_vien(k, D, .0005, D*.2)


PENTA = (0, 2, 4, 7, 9)


@tieng('nhat_xu', .55, .25, 1.5)
def _(k, D):
    x = k.khong(D); a = .075/k.nhanh; g = lambda d, f: (k.song(f*1., d, 'vuong', .5)*.5+k.song(f*1., d))*_vien(k, d, .002, .01); dat(x, g(a, 988), 0, .8); t = D-a; return k.loc(dat(x, g(t, 1319)*np.exp(-3.5*k.t(t)/t), a*k.hz), 7000)


@tieng('phep_thuat', 2., .7, 6)
def _(k, D):
    x = np.zeros((k.n(D), 2), F4); m = int(16+10*k.manh)
    for i in range(m):
        u = i/m; f = 784*2**((PENTA[i % 5]+12*(i//5)*.55)/12); f = f if f*k.cao < 9000 else f/2; dat(x, hai_ben(k.chuong(.9, f, (1, 2.01, 3.9), (1, .35, .15), .3), np.sin(i*1.7)*.7), D*.55*u**.8*k.hz/k.nhanh**.5, .5+.5*u)
    s = k.ld(k.on(D), [(0, 3500), (.6, 9500), (1, 7000)], 'dai', 1.2)*np.sin(pi*np.linspace(0, 1, k.n(D)))**2*(.6+.4*k.rung(D, 22)); return (x+hai_ben(s*.5))*_vien(k, D, .003, D*.3)[:, None]


@tieng('nang_cap', 1.1, .4, 3)
def _(k, D):
    x = k.khong(D); b = D*.085
    for i, c in enumerate((0, 4, 7, 12, 16, 19, 24)): d = b*1.1 if i < 6 else D-6*b; f = 392*2**(c/12); dat(x, (k.song(f, d, 'vuong', .25)+.6*k.song(f*2, d, 'tam_giac'))*np.exp(-(1 if i < 6 else 3)*k.t(d)/d)*_vien(k, d, .003, .012), i*b*k.hz)
    return k.loc(x, 4500)


@tieng('dung', .9, .3, 2)
def _(k, D):
    x = k.khong(D)
    for t, f in ((0, 1047), (.12/k.nhanh, 1568)): dat(x, k.chuong(D, f, (1, 2, 3.01, 5.4), (1, .3, .15, .08), .32), t*k.hz)
    return x*_vien(k, D, .001, .1)


@tieng('sai', .8, .3, 2)
def _(k, D): return _lap(k, D, [(D*.27*k.nhanh, D*.09*k.nhanh), (D*.64*k.nhanh, 9)], lambda d, i: k.loc(k.song(155*(1-.12*(i > 0)), d, 'vuong')+k.song(163*(1-.12*(i > 0)), d, 'rang_cua'), 1800+1500*k.manh)*_vien(k, d, .005, .03))


@tieng('trong_don', 2.6, .8, 15)
def _(k, D):
    a = D-.6; x = k.khong(D); t = 0.; mau = [_trong_con(k, .16) for _ in range(6)]; i = 0
    while t < a: dat(x, mau[i % 6], (t+k.u(0, .004))*k.hz, (.25+.75*(t/a)**1.6)*(1 if i % 2 else .85)); t += .047/k.nhanh; i += 1
    dat(x, _trong_cai(k, .5), a*k.hz, 1.3); dat(x, _chum(k, .6), a*k.hz, .8); return x*_vien(k, D, .002, .15)


@tieng('ta_da', 1.7, .8, 5)
def _(k, D):
    x = k.khong(D); a = .16/k.nhanh
    for t, d, ds in ((0, a*.8, (0, 4, 7)), (a, D-a, (5, 9, 12, 17))):
        for c in ds:
            f = 262*2**(c/12); y = _nc(k.hz, 'ken', 60+c+12*np.log2(k.cao), max(.05, d-.25)); dat(x, y, t*k.hz)
    dat(x, _chum(k, min(D-a, 1.4)), a*k.hz, .5); dat(x, _trong_cai(k, .4), a*k.hz, .7); return x*_vien(k, D, .002, .2)


# ───────────────────────── tiếng động: đời thường ─────────────────────────
def _giot(k, d, f, tau): t = k.t(d); return k.song(f*(1+.9*t/tau*.25))*np.exp(-t/tau)*np.minimum(t/.001, 1)      # bọt khí: cao dần khi nổi lên


@tieng('nuoc_ban', 1.3, .5, 4)
def _(k, D):
    t = k.t(D); x = k.ld(k.on(D), [(0, 1200), (.08, 4200), (.4, 2200), (1, 1300)], 'dai', .5)*(np.minimum(t/.015, 1)*np.exp(-t/(D*.17))); x += .7*_thinh(k, D, 85, .07)
    for _ in range(int(40+50*k.manh)): dat(x, _giot(k, .1, k.u(450, 2200), k.u(.008, .025)), (.04+D*.75*k.r.beta(1.4, 2.6))*k.hz, k.u(.08, .4))
    return x*_vien(k, D, .001, D*.2)


@tieng('giot_nuoc', .5, .15, 60)
def _(k, D): return _lap(k, D, [(.32, .75)], lambda d, i: _giot(k, d, 850*(1+.2*((i*.37) % 1)), .035)+.35*(lambda y: dat(y, _giot(k, max(.01, d-.05), 1350, .02), .05*k.hz))(k.khong(d)))


@tieng('buoc_chan', 2.4, .2, 60)
def _(k, D):
    def b(d, i):
        x = k.khong(d); g = (1, .9)[i % 2]; dat(x, _thinh(k, .14, 105*g, .035), 0, .8+.6*k.manh); dat(x, k.dai(k.on(.07), 1500*g, .7)*k.tat(.07, .014, .002), 0, .7)
        return dat(x, k.dai(k.on(.09), 2400*g, .8)*k.tat(.09, .018, .008), .075*k.hz, .4)
    return _lap(k, D, [(.26, .22)], b)


@tieng('go_cua', 1.1, .15, 60)
def _(k, D): return _lap(k, D, [(.2, .02)]*2+[(.2, .8)], lambda d, i: k.chuong(d, 175, (1, 1.72, 2.65, 4.3), (1, .8, .5, .3), .045)+.6*k.dai(k.on(d), 900, .8)*k.tat(d, .008, .0006))


@tieng('chuong', 2.6, .6, 15)
def _(k, D): return _lap(k, D, [(2.6*k.nhanh, .4)] if D <= 3.5 else [(2.4, 0)], lambda d, i: k.chuong(d, 523, (.5, 1, 1.19, 1.5, 2, 2.74, 3.76, 5.4), (.5, 1, .55, .3, .5, .3, .18, .08), .9)*_vien(k, d, .001, .15))


@tieng('chuong_cua', 1.6, .6, 5)
def _(k, D):
    x = k.khong(D); a = min(.55/k.nhanh, D*.5)
    for t, f in ((0, 659.3), (a, 523.3)): dat(x, k.chuong(D-t, f, (1, 2, 3.01, 4.2), (1, .4, .2, .1), .5), t*k.hz)
    return x*_vien(k, D, .001, .2)


@tieng('chuong_xe_dap', 1., .3, 60)
def _(k, D): return _lap(k, D, [(.42, .12)], lambda d, i: sum(dat(k.khong(d), k.chuong(d-t, 2150, (1, 1.51, 2.6, 3.7), (1, .7, .4, .2), .16), t*k.hz, .8) for t in (0, .055, .11, .165) if t < d-.02)*_vien(k, d, .001, .03))


@tieng('dien_thoai', 2., .4, 60)
def _(k, D): return _lap(k, D, [(.9, .5)], lambda d, i: (k.song(np.where((k.t(d)*18 % 1) < .5, 1175., 1480.), kieu='tam_giac'))*_vien(k, d, .006, .03))


def _bup(k): return (k.dai(k.on(.06), k.u(850, 2300), k.u(.8, 1.6))+.35*k.dai(k.on(.06), k.u(2500, 5000), 1))*k.tat(.06, k.u(.006, .012), .0006)


@tieng('vo_tay', 3., .8, 60)
def _(k, D):
    x = np.zeros((k.n(D), 2), F4); mau = [_bup(k) for _ in range(32)]; ng = int(10+22*k.manh)
    for i in range(ng):
        t = k.u(0, .25); nh = k.u(.19, .27)/k.nhanh; p = k.u(-.8, .8); g = k.u(.35, 1); d = D-k.u(0, D*.3)
        while t < d: dat(x, hai_ben(mau[int(k.r.integers(32))], p), t*k.hz, g*k.u(.7, 1)); t += nh*k.u(.85, 1.15)
    return x*_vien(k, D, .05, D*.25)[:, None]


@tieng('reo_ho', 2.8, 1., 60)
def _(k, D):
    x = np.zeros((k.n(D), 2), F4)
    for i in range(int(9+7*k.manh)):
        d = min(D, k.u(1., 2.6)); c = k.u(1, 1.25); f = k.u(200, 430); t = 0 if i < 7 else k.u(0, max(0, D-d))
        y = k.loi(d, [(0, f*.8), (.2, f*1.25), (.7, f*1.15), (1, f*.7)], [(0, 'e' if i % 3 else 'u'), (.4, 'a' if i % 2 else 'e'), (1, 'e')], c, .25)*_vien(k, d, .12, d*.35); p = k.u(-.8, .8)
        while t < D-.4: dat(x, hai_ben(y, p), t*k.hz, k.u(.5, 1)); t += d*k.u(.75, .95)
    return x*_vien(k, D, .05, D*.25)[:, None]


@tieng('sam', 3.5, 1.5, 10)
def _(k, D):
    t = k.t(D); g = np.exp(-t/(D*.28))*(.55+.45*k.rung(D, 7)); x = k.ld(k.on(D, 1), [(0, 5000), (.06, 1100), (.4, 320), (1, 130)])*g; no = k.dai(k.on(D), 1700, .4)*(k.tat(D, .05, .001)+.5*np.exp(-(((t-.16)/.03)**2)))
    return np.tanh((x*1.4+no*k.manh*.6)*2)*_vien(k, D, .004, D*.3)


# ───────────────────────── tiếng động: người, con vật ─────────────────────────
@tieng('hit_ha', 1.5, .3, 60)
def _(k, D):
    def h(d, i): return k.ld(k.on(d), [(0, 1700), (.8, 3300), (1, 2600)], 'dai', 1.6)*duong(k.n(d), [(0, 0), (.25, .6), (.8, 1), (1, 0)])
    return _lap(k, D, [(.17, .07), (.17, .07), (.6, .5)], h)


@tieng('ngay', 3., 1., 60)
def _(k, D):
    def h(d, i):
        if i % 2: return (.5*k.ld(k.on(d), [(0, 1500), (1, 900)], 'dai', 1.5)+.12*_sao_truot(k, d, duong(k.n(d), [(0, 1300), (1, 800)])))*_vien(k, d, .15, .4)
        return k.loi(d, [(0, 75), (.7, 95), (1, 80)], [(0, 'o'), (1, 'w')], .9, .45, .9, 24)*duong(k.n(d), [(0, 0), (.3, .7), (.85, 1), (1, 0)])
    return _lap(k, D, [(1.3, .15), (1.05, .45)], h)


@tieng('cuoi', 1.5, .5, 10)
def _(k, D):
    return _lap(k, D, [(.13, .065)], lambda d, i: k.loi(d, [(0, 330*(1-.035*(i % 9))), (.3, 380*(1-.035*(i % 9))), (1, 250)], [(0, 'e'), (.3, 'a'), (1, 'a')], 1.2, .2)*duong(k.n(d), [(0, .1), (.25, 1), (1, 0)])*(1-.06*(i % 9)))


@tieng('meo_keu', .9, .4, 2.5)
def _(k, D): return k.loi(D, [(0, 480), (.25, 760), (.55, 700), (1, 420)], [(0, 'm'), (.12, 'i'), (.4, 'a'), (.75, 'o'), (1, 'u')], 1.35, .06)*duong(k.n(D), [(0, 0), (.15, .8), (.5, 1), (1, 0)])


@tieng('cho_sua', 1., .2, 60)
def _(k, D):
    return _lap(k, D, [(.19, .17), (.22, .5)], lambda d, i: np.tanh(2.5*k.loi(d, [(0, 250), (.25, 420), (1, 190)], [(0, 'u'), (.3, 'a'), (1, 'o')], 1.05, .3, .35, 45))*duong(k.n(d), [(0, 0), (.08, 1), (.4, .8), (1, 0)]))


@tieng('ho_gam', 2.2, .8, 5)
def _(k, D):
    x = k.loi(D, [(0, 85), (.3, 165), (.6, 140), (1, 62)], [(0, 'o'), (.3, 'a'), (.7, 'o'), (1, 'u')], .72, .4, .75, 27); return np.tanh(3*x*(1+k.manh))*duong(k.n(D), [(0, 0), (.22, 1), (.6, .85), (1, 0)])


@tieng('gau_gam', 1.6, .6, 4)
def _(k, D): return np.tanh(2.6*k.loi(D, [(0, 70), (.4, 98), (1, 60)], [(0, 'u'), (.4, 'w'), (1, 'o')], .75, .3, .85, 21))*duong(k.n(D), [(0, 0), (.2, .8), (.7, 1), (1, 0)])


@tieng('bo_keu', 1.7, .7, 4)
def _(k, D): return k.loi(D, [(0, 118), (.3, 165), (.8, 150), (1, 105)], [(0, 'm'), (.18, 'm'), (.4, 'o'), (.85, 'o'), (1, 'u')], .8, .1, .2, 30)*duong(k.n(D), [(0, 0), (.15, .5), (.45, 1), (.85, .8), (1, 0)])


@tieng('vit_keu', 1.1, .15, 60)
def _(k, D):
    return _lap(k, D, [(.16, .09)], lambda d, i: k.dai(np.tanh(3*k.loi(d, [(0, 290), (.2, 330), (1, 230)], [(0, 'e'), (.4, 'a'), (1, 'w')], 1.15, .18, .5, 70)), 1500, .8)*duong(k.n(d), [(0, 0), (.1, 1), (.5, .8), (1, 0)]))


@tieng('ga_gay', 2.1, 1.2, 4)
def _(k, D):
    x = k.khong(D); u = D/2.1
    for t, d, f in ((0, .16, [(0, 520), (1, 640)]), (.2, .16, [(0, 620), (1, 760)]), (.42, .3, [(0, 760), (.5, 980), (1, 860)]), (.78, 1.25, [(0, 820), (.18, 1080), (.6, 980), (1, 520)])):
        dat(x, k.loi(d*u, f, [(0, 'o'), (.3, 'e'), (1, 'o')], 1.3, .1, .3, 55)*duong(k.n(d*u), [(0, 0), (.12, 1), (.7, .85), (1, 0)]), t*u*k.hz)
    return x


@tieng('ech_keu', 1.4, .3, 60)
def _(k, D):
    def h(d, i): x = k.song(k.t(d)*0+410)+.6*k.song(k.t(d)*0+640); q = (k.t(d)*(46+12*(k.t(d)/d))) % 1; return k.dai(x, 700, .6)*np.exp(-5*q)*np.minimum(q/.08, 1)*duong(k.n(d), [(0, 0), (.3, .7), (.8, 1), (1, 0)])
    return _lap(k, D, [(.36, .3)], h)


@tieng('chuot_chit', .8, .1, 60)
def _(k, D): return _lap(k, D, [(.07, .05), (.1, .16)], lambda d, i: (lambda f: k.song(f)+.25*k.song(f*2))(duong(k.n(d), [(0, 2700), (.35, 3700), (1, 2500)]))*np.sin(pi*np.linspace(0, 1, k.n(d))))


@tieng('voi_keu', 1.7, .7, 4)
def _(k, D):
    n = k.n(D); f = duong(n, [(0, 330), (.2, 610), (.5, 690), (.8, 640), (1, 380)], True)*(1+.03*k.rung(D, 14)); x = np.tanh(2*(k.song(f)+.6*k.song(f*.5)+.35*k.on(D)))*(1-.35*(k.song(np.full(n, 62.))*.5+.5))
    return k.dai(x, 1250, .55)*duong(n, [(0, 0), (.1, .8), (.5, 1), (1, 0)])


def _hot(k, loai):
    """Một câu hót: mỗi loài một kiểu, dựng lại y hệt khi lặp như chim thật."""
    ds = {0: [(.09, 3200, 4400), (.09, 4200, 3300), (.09, 3200, 4400), (.16, 4600, 2900)], 1: [(.05, 5200, 6300)]*6, 2: [(.22, 2300, 2700), (.3, 2650, 1950)], 3: [(.12, 3900, 3000), (.05, 4800, 5200), (.05, 4800, 5200), (.05, 4800, 5200), (.18, 3000, 4100)]}[loai % 4]
    c = [k.song(duong(k.n(d), [(0, a), (1, b)])*(1+.02*np.sin(2*pi*32*k.t(d))))*np.sin(pi*np.linspace(0, 1, k.n(d)))**.8 for d, a, b in ds]
    return np.concatenate([q for x in c for q in (x, k.khong(.035))])


@tieng('chim_hot', 2.2, .3, 60)
def _(k, D):
    x = k.khong(D); t = 0.; h = [_hot(k, i) for i in (0, 3)]; i = 0
    while t < D-.1: y = h[i % 2]; dat(x, y, t*k.hz); t += (len(y)/k.hz+.22)/k.nhanh; i += 1
    return x*_vien(k, D, .002, .05)


def tieng_dong(g, hz):
    f, md, a, b = TIENG[g['kieu']]; k = Bo(hz, g['kieu'], g['hat'], g['cao'], g['manh'], g['nhanh']); D = min(b, max(a, g['dai'] or md)); x = np.asarray(f(k, D), F4)
    x = hai_ben(x) if x.ndim == 1 else x; v = g['vang']
    if v > 0: x = np.pad(x, ((0, int(min(DAI_MAX-len(x)/hz, 1.3*v+.3)*hz) if not g['dai'] else 0), (0, 0))); x = vang(x, hz, v*.8, .5+1.5*v)
    return x


# ───────────────────────── động cơ chạy theo xe trong phim ─────────────────────────
KIEU_MAY = {'xe_con': (4, 1., THAN_CON), 'xe_to': (6, .55, THAN_TO), 'xe_may': (2, 1.15, ((130, 1.3, 1.), (340, 1.6, .9), (900, 1.6, .6), (2100, 1.2, .3)))}


def dong_co_theo(toc, buoc=1/24, hz=48000, kieu='xe_con', hat=1):
    """Tiếng máy cho xe có tốc độ `toc` (m/s) tại mỗi `buoc` giây: tự lên xuống số, đạp ga thì gằn, thả ga thì êm. Mức to đi theo tốc độ,
    lúc chạy nhanh nhất chừng MUC_CHUAN. Trả về (n, 2) float32 dài đúng len(toc)*buoc giây."""
    v = np.abs(np.nan_to_num(np.asarray(toc, float).ravel(), posinf=0, neginf=0)).clip(0, 90); n = int(round(min(len(v)*buoc, 3600)*hz))
    if n < 8: return np.zeros((max(n, 0), 2), F4)
    xl, he, than = KIEU_MAY.get(kieu, KIEU_MAY['xe_con']); k = Bo(hz, 'theo'+kieu, hat); so, R = 0, np.zeros(len(v)); ti = (260, 150, 100, 72, 56)      # vòng/phút cho mỗi m/s
    for i, x in enumerate(v):
        if so < 4 and x*ti[so] > 3300: so += 1
        elif so > 0 and x*ti[so-1] < 2500: so -= 1
        R[i] = max(800, x*ti[so])
    m = max(1, int(round(.12/buoc))); lam = lambda y: np.convolve(np.pad(y, (m, m), 'edge'), np.ones(2*m+1)/(2*m+1), 'valid'); R, ga = lam(R), lam(np.clip(np.gradient(v, buoc)/2.5, -1, 1)) if len(v) > 1 else v*0
    t, tv = np.arange(n)/hz, np.arange(len(v))*buoc; f = np.interp(t, tv, R)/30*he; ga = np.interp(t, tv, ga); u = np.interp(t, tv, lam(v))/30
    x = _may(k, f*(1+.012*cham(n, hz, 3, k.r)), xl, than=than); x = loc_dong(x, hz, 700+2600*np.clip(u, 0, 1.5)+2600*np.maximum(ga, 0)); x /= max(float(np.sqrt((x**2).mean())), 1e-9)
    lop = k.loc(on_mau(n, k.r, 1), 1500, 90); lop /= max(float(np.sqrt((lop**2).mean())), 1e-9); g = .3+.5*np.clip(u, 0, 1)+.25*np.maximum(ga, 0)
    a = hai_ben((x*g+lop*.35*np.clip(u, 0, 1.2)).astype(F4)); d = max(do_to(a[i:i+2*hz], hz) for i in range(0, n, 2*hz))
    return chan_dinh(a*F4(10**((MUC_CHUAN-d)/20)*float(np.interp(g.max(), [.3, .8], [.35, 1]))), hz) if d > -99 else a


# ───────────────────────── môi trường: mọi thứ khép vòng ─────────────────────────
MOI = {}
def moi(f): MOI[f.__name__[4:]] = f; return f


class Vong(Bo):
    """Bộ đồ nghề cho đoạn lặp: nhiễu khép vòng, tiếng đặt gần cuối thì phần đuôi quay lại đầu."""
    def __init__(s, hz, ten, D, day, hat): super().__init__(hz, ten, hat); s.D, s.N, s.day = D, int(round(D*hz)), day; s.a = np.zeros((s.N, 2), F4)

    def nen(s, ham, to, khac=.7, bao=None):
        """Nền nhiễu hai kênh, khac: hai tai khác nhau bao nhiêu."""
        a, b = on_vong(s.N, s.hz, s.r, ham), on_vong(s.N, s.hz, s.r, ham); g = khac*pi/4; g = (to if bao is None else bao*to)*np.cos(g), (to if bao is None else bao*to)*np.sin(g)
        a *= g[0]; b *= g[1]; s.a[:, 0] += a+b; s.a[:, 1] += a-b

    def bao(s, f, lo=.5): return lo+(1-lo)*(.5+.5*cham(s.N, s.hz, f, s.r))
    def them(s, x, t=None, to=1., lech=None): dat(s.a, x if x.ndim == 2 else hai_ben(x, s.u(-.85, .85) if lech is None else lech), (s.u(0, s.D) if t is None else t)*s.hz, to, True)

    def rai(s, moi_giay, it=1):
        """Các thời điểm rải đều có xê dịch."""
        m = max(it, int(round(s.D*moi_giay))); return (np.arange(m)+s.r.uniform(.1, .9, m))*s.D/m


def dinh_ro(f0, lo, hi): return lambda f: (f/f0)**lo/(1+(f/f0)**(lo+hi))      # lên dốc lo tới f0 rồi xuống dốc hi


def _la(v, to=.05): v.nen(lambda f: dinh_ro(2200, 1, 1.6)(f), to, .8, v.bao(.35, .25)); v.nen(dinh_ro(180, .6, 1.4), to*.5, .5)


def _chim(v, moi_giay, to=.35, loai=(0, 1, 2, 3)):
    con = [(_hot(v, i), v.u(-.9, .9), v.u(.35, 1), 2**v.u(-.12, .12)) for i in loai]      # mỗi con một chỗ đứng
    for t in v.rai(moi_giay, 2):
        x, p, g, _ = con[int(v.r.integers(len(con)))]; q = t
        for _ in range(int(v.r.integers(1, 4))): v.them(x, q, to*g, p); q += len(x)/v.hz+v.u(.25, .5)


@moi
def _mt_rung_chim(v): _la(v); _chim(v, .35+.9*v.day); v.a = vang(v.a, v.hz, .45, 1.6, 5000, True)


def _nuoc(v, moi_giay, to, lo=380, hi=2300):
    mau = [_giot(v, .12, lo*(hi/lo)**v.r.random(), v.u(.006, .024)) for _ in range(60)]
    for t in v.rai(moi_giay, 8): v.them(mau[int(v.r.integers(60))], t, to*v.u(.2, 1)**1.5)


@moi
def _mt_suoi(v): v.nen(dinh_ro(900, 1.2, 1.5), .10, .85, v.bao(2.5, .7)); v.nen(dinh_ro(3500, 1.5, 2), .035, .9, v.bao(5, .5)); _nuoc(v, 40+70*v.day, .5)


def _mua(v, d):
    v.nen(lambda f: dinh_ro(3000, .9, 1.1)(f), .05+.08*d, .92, v.bao(.4, .8)); v.nen(dinh_ro(320, .8, 1.5), .03*d, .7)
    mau = [v.dai(v.on(.02), 2200*2**v.u(0, 1.7), 2.5)*v.tat(.02, .0022, .0004) for _ in range(40)]
    for t in v.rai(60+160*d, 20): v.them(mau[int(v.r.integers(40))], t, .5*v.u(.1, 1)**2)


@moi
def _mt_mua(v): _mua(v, v.day); _nuoc(v, 6+14*v.day, .12, 700, 2600)


@moi
def _mt_mua_giong(v):
    _mua(v, .5+.5*v.day); _gio(v, .10, 260)
    for t in v.rai(.06+.06*v.day, 1): d = 5.; q = v.t(d); x = loc_dong(v.on(d, 1), v.hz, [(0, v.u(500, 1800)), (.2, 380), (1, 120)])*np.minimum(q/.05, 1)*np.exp(-q/1.3)*(.6+.4*v.rung(d, 6))*_vien(v, d, .02, 1.); v.them(x, t, .55, v.u(-.5, .5))


def _gio(v, to, f0):
    c = 1.3*cham(v.N, v.hz, .22, v.r)+.5*cham(v.N, v.hz, .9, v.r); manh = (.35+.65*(c-c.min())/(np.ptp(c)+1e-6))**1.5      # gió mạnh thì tiếng cao lên
    for i in range(-1, 4): v.nen(dinh_ro(f0*2**i, 3, 3), to*.75**max(i, 0), .75, manh*np.exp(-((i-1-1.3*c)/1.1)**2))


@moi
def _mt_gio(v): _gio(v, .16+.1*v.day, 200); v.nen(lambda f: np.exp(-(np.log(f/760)/.05)**2)+.7*np.exp(-(np.log(f/1130)/.04)**2), .018+.03*v.day, .5, v.bao(.3, 0)**3)


def _xe_qua(v, d, to): u = np.linspace(-1, 1, v.n(d)); x = loc_dong(v.on(d, 1), v.hz, 350+1900*np.exp(-(u*2.4)**2)); s = v.r.choice([-1, 1]); v.them(hai_ben(x*np.exp(-(u*2.6)**2)*(1-u*u), s*u*.9), None, to)


@moi
def _mt_pho_xa(v):
    v.nen(lambda f: dinh_ro(95, 1, 1.3)(f), .16, .5, v.bao(.5, .7)); v.nen(dinh_ro(700, .8, 1.6), .035, .7)
    for _ in v.rai(.2+.35*v.day, 2): _xe_qua(v, v.u(2.5, 4.5), v.u(.12, .3))
    for t in v.rai(.05+.12*v.day, 1): f = v.u(.85, 1.2); v.them(v.loc(np.concatenate([_coi(v, .13, (415*f, 523*f)), v.khong(.08), _coi(v, v.u(.15, .4), (415*f, 523*f))]), 1300), t, .10)
    _dam_dong(v, 1+2*v.day, .06); v.a = vang(v.a, v.hz, .3, 1., 3000, True)


def _dam_dong(v, moi_giay, to):
    """Rì rầm đông người: những âm tiết vô nghĩa, không thành lời."""
    na = list('aeiou'); mau = []
    for _ in range(26): d = v.u(.35, .9); f = v.r.choice([115, 135, 190, 225])*v.u(.9, 1.15); m = int(d*5)+1; q = v.t(d); mau.append(v.loi(d, [(i/m, f*v.u(.85, 1.2)) for i in range(m+1)], [(i/m, na[int(v.r.integers(5))]) for i in range(m+1)], v.u(.95, 1.15), .2)*(.35+.65*np.sin(pi*(q*v.u(3.5, 5.5)))**2)*_vien(v, d, .05, .1))
    for t in v.rai(moi_giay, 3): v.them(mau[int(v.r.integers(26))], t, to*v.u(.3, 1))


def _de(v, f, nhip, xung, to, p):
    m = max(1, int(round(v.D/nhip))); x = np.concatenate([np.concatenate([v.song(f*1., .016)*np.sin(pi*np.linspace(0, 1, v.n(.016)))**.7, v.khong(.014)]) for _ in range(xung)])
    for i in range(m): v.them(x, i*v.D/m+v.u(0, .012), to*v.u(.85, 1), p)


@moi
def _mt_dem_de(v):
    v.nen(dinh_ro(240, .7, 1.4), .02, .6, v.bao(.3, .6)); v.nen(lambda f: np.exp(-(np.log(f/5300)/.08)**2), .010, .9, v.bao(3, .7))
    for i in range(int(3+4*v.day)): _de(v, v.u(3900, 4900), v.u(.42, .95), int(v.r.integers(2, 5)), .16*v.u(.3, 1), v.u(-.95, .95))
    for t in v.rai(.12*v.day+.02, 1): v.them(TIENG['ech_keu'][0](v, 1.), t, .07)
    v.a = vang(v.a, v.hz, .3, 1.2, 6000, True)


@moi
def _mt_bien(v):
    v.nen(dinh_ro(130, .8, 1.3), .07, .6); m = max(1, int(round(v.D/7.5*(.7+.6*v.day)))); u = np.arange(v.N, dtype=F4)*(m/v.N); E = [np.zeros(v.N, F4) for _ in range(3)]
    for i in range(m):      # mỗi con sóng: dâng lên, đổ xuống, rút dần
        q = (u-i-v.u(-.1, .1)) % m; E[i % 3] += np.where(q < .35, (q/.35)**2.2, (np.exp(-(q-.35)*3.6)-np.exp(-(m-.35)*3.6))/(1-np.exp(-(m-.35)*3.6)))*v.u(.6, 1)
    for i, e in enumerate(E[:m]): v.nen(dinh_ro((520, 640, 780)[i], 1.1, 1.3), .2, .8, e); v.nen(dinh_ro(3800, 1.3, 1.3), .07, .9, e**1.7)


@moi
def _mt_le_hoi(v):
    _dam_dong(v, 7+11*v.day, .3); b = v.D/max(4, int(round(v.D/2.4))*4); m = int(round(v.D/b))      # trống hội: tùng cắc
    tung, cac = _trong_hoi(v, 1.), _phach(v, .12)
    for i in range(m):
        for j, g in (((0, 1),), ((0, .55), (.5, .7)), ((0, 1), (.75, .5)), ((.5, .6),))[i % 4]: v.them(tung, (i+j)*b, .2*g, -.25)
        for j in ((.5,), (), (.5,), (0, .25))[i % 4]: v.them(cac, (i+j)*b, .13, -.1)
    hoan = [TIENG['reo_ho'][0](v, 2.)[:, 0] for _ in range(2)]
    for i, t in enumerate(v.rai(.10+.15*v.day, 1)): v.them(hoan[i % 2], t, .06)
    bup = [_bup(v) for _ in range(20)]
    for t in v.rai(3+9*v.day, 4): v.them(bup[int(v.r.integers(20))], t, .08*v.u(.4, 1))
    v.a = vang(v.a, v.hz, .4, 1.3, 3500, True)


@moi
def _mt_cho_dong(v): v.nen(dinh_ro(420, .9, 1.7), .02, .6); _dam_dong(v, 14+20*v.day, .25); [v.them(_phach(v, .1, v.u(500, 1600)), t, .05) for t in v.rai(1+v.day)]; v.a = vang(v.a, v.hz, .35, .9, 3000, True)


@moi
def _mt_nong_trai(v):
    _la(v, .025); _chim(v, .25+.4*v.day, .12, (1, 3))
    for t in v.rai(.7+1.6*v.day, 3): d = v.u(.09, .16); v.them(v.loi(d, [(0, 420), (.5, 520), (1, 330)], [(0, 'o'), (1, 'e')], 1.4, .15)*_vien(v, d, .015, .05), t, .3*v.u(.4, 1))      # gà cục tác
    for ma, d, m, g in (('bo_keu', 1.7, .05, .28), ('vit_keu', .7, .06, .12), ('ga_gay', 2.1, .03, .14)):
        for t in v.rai(m*(.5+v.day), 1): v.them(TIENG[ma][0](v, d), t, g)
    v.a = vang(v.a, v.hz, .15, .8, 4000, True)


@moi
def _mt_hang_dong(v):
    v.nen(dinh_ro(75, 1.2, 1.8), .10, .5, v.bao(.25, .5)); v.nen(lambda f: np.exp(-(np.log(f/210)/.06)**2), .02, .5, v.bao(.2, 0))
    for t in v.rai(.5+1.1*v.day, 2): v.them(_giot(v, .3, v.u(700, 1900), v.u(.02, .045)), t, .5*v.u(.3, 1))
    v.a = vang(v.a, v.hz, .9, 2.8, 5000, True)


@moi
def _mt_trong_xe(v):
    f = 2*round(23*v.D)/v.D; t = np.arange(v.N)/v.hz      # số chu kỳ chẵn nên khép vòng
    v.a += hai_ben(sum(g*np.sin(2*pi*((f*h*t) % 1)+h) for h, g in ((.5, .3), (1, 1), (1.5, .3), (2, .6), (3, .3), (4, .15)))*.05)
    v.nen(dinh_ro(110, .8, 1.5), .10, .5, v.bao(.8, .75)); v.nen(dinh_ro(900, 1, 1.8), .012+.02*v.day, .7, v.bao(.6, .5))


@moi
def _mt_san_van_dong(v):
    v.nen(lambda f: dinh_ro(620, 1.2, 1.7)(f)*(1+.8*np.exp(-(np.log(f/1200)/.3)**2)), .12, .85, v.bao(.5, .45)); _dam_dong(v, 6, .10)
    hoan = [TIENG['reo_ho'][0](v, 1.6) for _ in range(3)]
    for i, t in enumerate(v.rai(.4+.8*v.day, 3)): v.them(hoan[i % 3], t, .07)
    bup = [_bup(v) for _ in range(20)]
    for t in v.rai(12+30*v.day, 4): v.them(bup[int(v.r.integers(20))], t, .12*v.u(.3, 1))
    v.a = vang(v.a, v.hz, .5, 1.8, 3500, True)


def _bo_u(x, hz):
    """Bỏ phần quá trầm không nghe được mà vẫn khép vòng."""
    f = rfft(x, axis=0); q = rfftfreq(len(x), 1/hz); f *= np.clip((q-18)/14, 0, 1)[:, None].astype(F4); return irfft(f, len(x), axis=0).astype(F4)


def moi_truong(g, hz):
    v = Vong(hz, g['kieu'], g['dai'], g['day'], g['hat']); MOI[g['kieu']](v); x = v.a
    if g['xa'] > 0: f = rfftfreq(v.N, 1/hz); x = irfft(rfft(x, axis=0)*(1/np.sqrt(1+(f/(9000*.08**g['xa']))**3))[:, None], v.N, axis=0).astype(F4)
    return _bo_u(x, hz)


# ───────────────────────── nhạc cụ ─────────────────────────
# hòa âm, độ tắt (giây ở nốt La giữa; 0 là ngân đều), tắt nhanh theo hòa âm, vào, ra, độ rung, hơi thở
_mu = lambda n, m: [1/i**m for i in range(1, n+1)]
NC = {
    'dan_piano': ([1, .55, .32, .2, .13, .1, .06, .05, .03, .02], 1.1, .7, .003, .12, 0, 0), 'dan_guitar': ([1, .7, .5, .3, .24, .14, .1, .08, .05, .04], .7, .8, .002, .08, 0, 0),
    'dan_tranh': ([.8, 1, .7, .6, .45, .35, .25, .2, .15, .1, .07, .05], .8, .55, .0015, .15, 0, 0), 'mo_go': ([1, 0, 0, .32, 0, 0, 0, 0, 0, .07], .22, 1.1, .0015, .1, 0, 0),
    'chuong_nho': ([1, .06, .02, .22, 0, 0, .06], .9, .7, .0015, .5, 0, 0), 'gay_day': ([1, .6, .4, .2, .1, .06], .16, .7, .003, .05, 0, 0),
    'sao': ([1, .28, .1, .04, .02], 0, 0, .05, .08, .0045, .05), 'day_keo': (_mu(14, 1.05), 0, 0, .13, .22, .0035, .008), 'ken': ([.8, 1, .9, .7, .5, .36, .25, .17, .11, .07, .05], 0, 0, .028, .07, .002, .01),
    'phong_cam': ([1, .7, .55, .3, .35, .15, .16, .08, .08], 0, 0, .025, .05, .0015, .004), 'huyt_sao': ([1, .03, .01], 0, 0, .04, .07, .007, .03), 'nen_em': ([1, .35, .25, .1, .08, .03], 0, 0, .35, .5, .001, .004),
    'tram': ([1, .6, .3, .16, .08, .04], .9, .6, .004, .06, 0, 0), 'ken_tram': ([1, .8, .5, .28, .14, .07], 0, 0, .03, .06, 0, .008)}


@lru_cache(4096)
def _nc(hz, ten, midi, dai):
    """Một nốt của một nhạc cụ, đỉnh chừng 1."""
    ho, tau, mu, vao, ra, rung, hoi = NC[ten]; f = 440*2**((midi-69)/12); tau = tau*(440/f)**.45; d = dai+ra
    if tau: d = min(d, tau*6)
    n = max(16, int(d*hz)); t = np.arange(n, dtype=F4)/hz; r = np.random.default_rng([zlib.crc32(ten.encode()), int(midi*8)]); p = 2*pi*f*np.arange(n)/hz
    if rung: p = p+f*rung/5.4*np.sin(2*pi*5.4*np.arange(n)/hz)*np.minimum(t/.35, 1)**2
    if ten == 'dan_tranh': p = p+2*pi*f*.012*.05*(1-np.exp(-t/.05))
    x = np.zeros(n, F4)
    for i, a in enumerate(ho, 1):
        if not a or f*i > hz*.42 or f*i > 15000: continue
        e = np.exp(-t*(i**mu)/tau) if tau else (1-np.exp(-t/(vao*(.3+.14*i))) if ten == 'ken' else 1)
        q = np.sin((p*(i*(1+.0002*i*i) if tau and ten in ('dan_piano', 'dan_guitar') else i)) % (2*pi)+r.uniform(0, 6)).astype(F4)
        if ten in ('day_keo', 'nen_em'): q = .6*q+.6*np.sin((p*i*1.0035) % (2*pi)+r.uniform(0, 6)).astype(F4)
        x += a*e*q
    if hoi: x += hoi*8*sosfilt(butter(1, [min(f*1.5, hz*.3), min(f*5, hz*.44)], 'band', fs=hz, output='sos'), r.standard_normal(n)).astype(F4)
    x *= np.minimum(1, t/vao)*np.clip((d-t)/ra, 0, 1)**1.5; return (x/max(float(np.abs(x).max()), 1e-6)).astype(F4)


def _trong_cai(k, d=.35): t = k.t(d); return (np.sin(2*pi*(48*k.cao*t+3.4*(1-np.exp(-t/.022))))*np.exp(-t/.13)+.25*k.on(d)*np.exp(-t/.004))*_vien(k, d, .0008, .05)
def _trong_con(k, d=.22): t = k.t(d); return (.6*np.sin(2*pi*(185*k.cao*t+1.2*(1-np.exp(-t/.012))))*np.exp(-t/.05)+.6*k.loc(k.on(d), None, 1500)*np.exp(-t/.06))*_vien(k, d, .0008, .03)
def _mu_dong(k, d=.06): return k.loc(k.on(d), None, 7000)*k.tat(d, d*.3, .0006)*_vien(k, d, .0005, .01)
def _lac(k, d=.07): return k.dai(k.on(d), 6500, 1)*np.sin(pi*np.linspace(0, 1, k.n(d))**.6)
def _chum(k, d=1.6): return (k.loc(k.on(d), None, 4500)+.4*sum(k.song(f, d) for f in (3130., 4270., 5390., 6810.))/2)*k.tat(d, d*.25, .001)*_vien(k, d, .0008, d*.3)*.6
def _tom(k, d=.4, f=95): t = k.t(d); return (np.sin(2*pi*(f*t+1.6*(1-np.exp(-t/.03))))*np.exp(-t/.14)+.15*k.on(d)*np.exp(-t/.008))*_vien(k, d, .001, .05)
def _trong_hoi(k, d=.9): t = k.t(d); return (np.sin(2*pi*(68*t+1.4*(1-np.exp(-t/.05))))*np.exp(-t/.24)+.55*np.sin(2*pi*137*t)*np.exp(-t/.14)+.4*np.sin(2*pi*223*t)*np.exp(-t/.09)+.3*k.loc(k.on(d), 700)*np.exp(-t/.02))*_vien(k, d, .0015, .1)
def _phach(k, d=.1, f=980): return k.chuong(d, f, (1, 2.55, 4.2), (1, .4, .15), .035)*_vien(k, d, .0006, .02)
def _vo(k, d=.14): t = k.t(d); return sum(np.where(t >= s, np.exp(-(t-s).clip(0)/(.005 if s < .02 else .04)), 0) for s in (0, .009, .019, .028))*k.dai(k.on(d), 1400, .8)*_vien(k, d, .0005, .02)


TRONG = {'cai': _trong_cai, 'con': _trong_con, 'mu': _mu_dong, 'lac': _lac, 'chum': _chum, 'tom': _tom, 'hoi': _trong_hoi, 'phach': _phach, 'vo': _vo}
# mỗi ô là một phần tư phách; X mạnh, x vừa, o nhẹ
BO_TRONG = {
    'vui': {'cai': 'X.....x.X.......', 'vo': '....X.......X...', 'mu': 'x.o.x.o.x.o.x.oo', 'lac': '..x...x...x...x.'}, 'ruot': {'cai': 'X..xX...X..xX...', 'con': '....X..o....X.oo', 'mu': 'xoxoxoxoxoxoxoxo', 'tom': '..............xx'},
    'hoi_hop': {'tom': 'X.......x.x.....', 'mu': 'o...o...o...o...', 'phach': 'x...x...x...x...'}, 'em': {'lac': 'o...x...o...x...', 'cai': 'x.......o.......'}, 'vals': {'cai': 'x...........', 'lac': '....x...x...'},
    'hung': {'cai': 'X.......X..x....', 'con': '....X.......X.xx', 'tom': 'x.....x.x.....x.', 'mu': 'x...x...x...x...'}, 'huyen': {'phach': 'x.....o.....o...', 'lac': '....o.......o...'}, 'hoi': {'hoi': 'X..x..X.X.......', 'phach': '..x.x...x.x.xxx.', 'chum': 'o.......o.......'},
    'hai': {'cai': 'X.......X.......', 'phach': '....x..x....x.x.', 'con': '....o.......o...'}, 'khong': {}}


# ───────────────────────── soạn nhạc ─────────────────────────
GAM = {'truong': (0, 2, 4, 5, 7, 9, 11), 'thu': (0, 2, 3, 5, 7, 8, 10)}
# tien: hai vòng hòa âm A, B (bậc 0 là chủ âm); dem kiểu đệm; tr kiểu bè trầm; day số nốt giai điệu
KHI = {
    'vui': dict(gam='truong', nhip=124, phach=4, tien=((0, 4, 5, 3), (3, 0, 3, 4)), giai='mo_go', hoa='dan_guitar', dem='quat', tr='goc', nen=None, trong='vui', day=.6, chu=(0, 2, 5, 7), tam=76),
    'ruot_duoi': dict(gam='thu', nhip=158, phach=4, tien=((0, 0, 5, 4), (3, 0, 5, 4)), giai='ken', hoa='gay_day', dem='chay', tr='chay', nen='day_keo', trong='ruot', day=.55, chu=(9, 2, 4), tam=71),
    'hoi_hop': dict(gam='thu', nhip=92, phach=4, tien=((0, 0, 5, 4), (3, 3, 0, 4)), giai='gay_day', hoa='nen_em', dem='giu', tr='nhip', nen='day_keo', trong='hoi_hop', day=.25, chu=(0, 2, 4), tam=67),
    'diu_dang': dict(gam='truong', nhip=84, phach=3, tien=((0, 5, 3, 4), (3, 4, 2, 5)), giai='sao', hoa='dan_piano', dem='rai', tr='dai', nen='nen_em', trong='vals', day=.3, chu=(5, 7, 2), tam=76),
    'buon': dict(gam='thu', nhip=66, phach=4, tien=((0, 5, 2, 6), (3, 0, 5, 4)), giai='day_keo', hoa='dan_piano', dem='rai', tr='dai', nen='nen_em', trong='khong', day=.2, chu=(9, 2, 4), tam=71),
    'chien_thang': dict(gam='truong', nhip=112, phach=4, tien=((0, 3, 4, 0), (5, 3, 0, 4)), giai='ken', hoa='day_keo', dem='giu', tr='chay', nen='nen_em', trong='hung', day=.45, chu=(0, 5, 10), tam=72),
    'bi_an': dict(gam='thu', nhip=80, phach=4, tien=((0, 5, 0, 4), (3, 0, 5, 4)), giai='chuong_nho', hoa='gay_day', dem='rai', tr='dai', nen='nen_em', trong='huyen', day=.3, chu=(2, 4, 9), tam=74),
    'le_hoi': dict(gam='truong', nhip=118, phach=4, tien=((0, 3, 0, 4), (5, 3, 4, 0)), giai='sao', hoa='dan_tranh', dem='quat', tr='goc', nen=None, trong='hoi', day=.65, chu=(7, 2, 0), tam=77, ngu=True),
    'hai_huoc': dict(gam='truong', nhip=108, phach=4, tien=((0, 0, 4, 0), (3, 0, 1, 4)), giai='mo_go', hoa='gay_day', dem='um_pa', tr='goc', nen=None, trong='hai', day=.5, chu=(0, 5, 3), tam=72, tram='ken_tram'),
    'phieu_luu': dict(gam='truong', nhip=132, phach=4, tien=((0, 4, 3, 0), (5, 3, 0, 4)), giai='day_keo', hoa='dan_guitar', dem='rai', tr='nhip', nen='nen_em', trong='hung', day=.45, chu=(2, 7, 0), tam=72),
    'hu_ngu': dict(gam='truong', nhip=72, phach=3, tien=((0, 3, 0, 4), (3, 0, 4, 0)), giai='chuong_nho', hoa='dan_piano', dem='rai', tr='dai', nen='nen_em', trong='khong', day=.2, chu=(0, 5, 7), tam=79)}
# nhịp giai điệu trong một ô (đơn vị phần tư phách), xếp từ thưa tới dày
NHIP = {4: ((12, 4), (8, 8), (8, 4, 4), (6, 2, 8), (4, 4, 8), (4, 4, 4, 4), (6, 2, 4, 4), (4, 2, 2, 8), (4, 2, 2, 4, 4), (2, 2, 4, 2, 2, 4), (3, 3, 2, 4, 4), (2, 2, 2, 2, 4, 4), (2, 2, 2, 2, 2, 2, 4)),
        3: ((12,), (8, 4), (4, 8), (6, 2, 4), (4, 4, 4), (4, 4, 2, 2), (2, 2, 4, 4), (4, 2, 2, 2, 2), (2, 2, 2, 2, 2, 2))}


def soan(ct):
    """Viết bản nhạc, chưa dựng tiếng: {'not': [(giây, dài, midi, mạnh, bè, nhạc cụ)], 'trong': [(giây, trống, mạnh)], 'gam': các nốt được phép, ...}."""
    _, v = du(ct); m = KHI[v['khong_khi']]; r = np.random.default_rng([zlib.crc32(v['khong_khi'].encode()), int(v['hat'])])
    gam = m['gam'] if v['giong'] == 'tu' else v['giong']; G = GAM[gam]; chu = int(r.choice(m['chu'])) if v['chu_am'] == 'tu' else int(v['chu_am'][1:]); P, D, lap, soi = m['phach'], v['dai'], v['ket'] == 'lap', v['soi_dong']
    nhip = max(40, v['nhip']) if v['nhip'] else m['nhip']*r.uniform(.96, 1.04); o = 60/nhip*P
    if lap: N = max(1, round(D/o)); N = N if N < 4 else max(2, 2*round(N/2)); o = D/N
    else: N = max(1, int((D-min(1.4, D*.35))/o)); o = min(o, D*.6/N) if N*o > D-.8 else o      # phần còn lại để hợp âm cuối ngân
    q = o/P/4; S = P*4; A, B = m['tien'] if gam == m['gam'] else (((0, 5, 3, 4), (3, 0, 5, 4)))
    hop = [(A if 'AABA'[(i//4) % 4] == 'A' else B)[i % 4] for i in range(N)]
    if N > 1: hop[-1] = 4      # ô áp chót về bậc năm để kết, hoặc để quay lại đầu
    nang = lambda b, h: 1 if gam == 'thu' and h == 4 and b % 7 == 6 else 0      # giọng thứ: nâng bậc bảy ở hợp âm bậc năm
    cao = lambda b, h, goc: goc+chu+12*(b//7)+G[b % 7]+nang(b, h)
    NO, TR = [], []; giai = m['giai'] if v['nhac_cu'] == 'tu' else v['nhac_cu']; bt = m.get('tram', 'tram'); them = lambda t, d, n, g, be, nc: NO.append((float(max(0., t)), float(d), int(n), float(g), be, nc))

    def the(h, truoc):      # thế bấm gần hợp âm trước nhất, quanh Đô giữa
        ds = [sorted(cao(h+j, h, 48)+12*k for j, k in zip((0, 2, 4), ks)) for ks in ((0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 0, -1), (0, -1, -1), (1, 1, 1))]; g = truoc or (57, 61, 64)
        return min(ds, key=lambda d: sum(abs(a-b) for a, b in zip(d, g))+.4*abs(sum(d)/3-60))

    # giai điệu: mỗi đoạn A, B có một câu 4 ô (nhịp và hướng đi); lặp lại câu cũ, đổi chút ở lần sau
    day = np.clip(m['day']+.5*(soi-.5), .02, .98); kho = NHIP[P]; chon = lambda: kho[int(np.clip(round(r.normal(day*(len(kho)-1), 1.3)), 0, len(kho)-1))]
    def cau(): a, b = chon(), chon(); return [(nh, [int(x) for x in r.choice((-2, -1, -1, 1, 1, 2, 3, -3), len(nh))]) for nh in (a, b, a, kho[int(r.integers(0, 3 if P == 4 else 2))])]
    C = {'A': cau(), 'B': cau()}; goc = 12*round((m['tam']-chu)/12); tam = min(range(-7, 14), key=lambda b: abs(cao(b, 0, goc)-m['tam'])); b = tam; truoc = None
    ngu = m.get('ngu') and gam == 'truong'; duoc = lambda x, h: not ngu or x % 7 in (0, 1, 2, 4, 5)
    for i, h in enumerate(hop):
        t0 = i*o; doan = 'AABA'[(i//4) % 4]; luc = (.75, .88, 1., 1.)[(i//4) % 4] if N > 6 else .95; truoc = V = the(h, truoc); mo = i < 2 and N > 10 and not lap      # hai ô đầu dạo, chưa có giai điệu
        # bè trầm
        g0 = cao(h, h, 36); g0 = g0-12 if g0 > 47 else g0; n5 = cao(h+4, h, 36); n5 = n5-12 if n5 > 50 else n5
        kieu = {'goc': [(0, 6, g0), (S//2 if P == 4 else 8, 5, n5)], 'dai': [(0, S-1, g0)], 'chay': [(j, 1.7, g0 if j % 8 < 6 else (n5 if j % 16 < 8 else g0+12)) for j in range(0, S, 2)], 'nhip': [(j, 1.5, g0) for j in (0, 6, 8, 14) if j < S]}[m['tr']]
        for j, d, n in kieu: them(t0+j*q, d*q, n, luc*(1 if j == 0 else .8), 'tram', bt)
        # đệm
        if m['dem'] == 'quat': ds = [(j, 2.4, V, g) for j, g in ((0, 1), (3, .6), (6, .85), (8, .7), (11, .6), (14, .8)) if j < S and (soi > .3 or j in (0, 6, 8))]
        elif m['dem'] == 'um_pa': ds = [(j, 1.5, V, .9) for j in range(4, S, 8)]+([(S-2, 1.2, V, .5)] if soi > .6 else [])
        elif m['dem'] == 'giu': ds = [(0, S-.5, V, 1)]
        else: b1 = 1 if m['dem'] == 'chay' else 2; L = [*V, V[0]+12, V[2], V[1]]; ds = [(j*b1, b1*(1.1 if b1 == 1 else 2.6), [L[j % 6]], 1 if j*b1 % 4 == 0 else .7) for j in range(S//b1)]
        for j, d, ns, g in ds:
            for c, n in enumerate(ns): them(t0+j*q+c*(.011 if m['dem'] == 'quat' else 0), d*q, n, g*luc*(.9+.1*r.random()), 'hoa', m['hoa'])
        if m['nen'] and (soi > .25) and not mo:
            for n in V: them(t0, o*.98, n+(12 if m['nen'] == 'day_keo' else 0), luc, 'nen', m['nen'])
        # giai điệu
        if not mo:
            nh, di = C[doan][i % 4]; vt = 0; hopam = lambda x: (x-h) % 7 in (0, 2, 4)
            cuoi = not lap and i == N-1
            for j, (d, s) in enumerate(zip(nh, di)):
                if i % 8 >= 4 and i % 4 == 2 and r.random() < .5: s = -s
                y = b+s; manh = vt % 8 == 0 or d >= 6
                if y > tam+6: y = b-abs(s)
                if y < tam-5: y = b+abs(s)
                kq = [x for x in range(y-3, y+4) if duoc(x, h) and (hopam(x) or not manh)]; y = min(kq, key=lambda x: (abs(x-y), x))
                if cuoi and j == len(nh)-1: y = min((x for x in range(tam-6, tam+8) if hopam(x)), key=lambda x: abs(x-tam-1))
                b = y; them(t0+vt*q+r.uniform(0, .006), d*q*(.93 if d > 2 else .85), cao(y, h, goc), luc*(1 if vt % 8 == 0 else .85), 'giai', giai); vt += d
        # trống
        if v['trong']:
            bo = BO_TRONG[m['trong']]; dem_ = 0
            for ten, hang in bo.items():
                if (mo and ten not in ('mu', 'lac', 'phach')) or (soi < .3 and ten in ('mu', 'lac') and i < 4): continue
                if len(hang) != S: hang = (hang*2)[:S]
                for j, c in enumerate(hang):
                    if c != '.' and (c != 'o' or soi > .35): TR.append((t0+j*q+r.uniform(0, .004), ten, {'X': 1., 'x': .7, 'o': .4}[c]*luc))
            if bo and (i+1) % 8 == 0 and m['trong'] in ('vui', 'ruot', 'hung', 'hoi') and i < N-1: TR += [(t0+(S-4+j)*q, 'hoi' if m['trong'] == 'hoi' else 'tom', .6+.12*j) for j in range(4)]
            if bo and i % 8 == 0 and i and m['trong'] in ('vui', 'ruot', 'hung'): TR.append((t0, 'chum', .5))
    if not lap:      # kết: hợp âm chủ, ngân rồi tắt
        t0 = N*o; d = D-t0; V = the(0, truoc); ngan = max(.2, d-.55); them(t0, ngan, cao(0, 0, 36)-(12 if cao(0, 0, 36) > 47 else 0), 1, 'tram', bt)
        for c, n in enumerate(V): them(t0+c*(.02 if m['dem'] in ('quat', 'rai') else 0), ngan, n, 1, 'hoa', m['hoa'])
        if m['nen']: [them(t0, ngan, n, .9, 'nen', m['nen']) for n in V]
        x = min((z for z in range(tam-8, tam+10) if z % 7 == 0), key=lambda z: abs(z-b)); them(t0, ngan, cao(x, 0, goc), 1, 'giai', giai)
        if v['trong'] and BO_TRONG[m['trong']]: TR += [(t0, 'hoi' if m['trong'] == 'hoi' else 'cai', 1.)]+([(t0, 'chum', .8)] if m['trong'] in ('vui', 'ruot', 'hung', 'hoi') else [])
    return {'not': NO, 'trong': TR, 'gam': sorted({(chu+x) % 12 for x in G}|({(chu+11) % 12} if gam == 'thu' else set())), 'chu': chu, 'giong': gam, 'nhip': 60*P/o, 'o': o, 'so_o': N, 'dai': D, 'lap': lap}


MUC_BE = {'giai': 0., 'hoa': -7., 'tram': -5., 'nen': -12., 'trong': -5.}      # so với giai điệu, dB
VANG_BE = {'giai': .28, 'hoa': .22, 'tram': .04, 'nen': .4, 'trong': .12}


def nhac(g, hz, ct=None):
    if g['khong_khi'].startswith('nhi_'):      # nhạc phim thiếu nhi có bộ dựng riêng, luôn dựng ở 48 kHz
        import nhac_phim; a = nhac_phim.mot_bai(g); q = math.gcd(hz, 48000); return a if hz == 48000 else resample_poly(a, hz//q, 48000//q, axis=0).astype(F4)
    b = soan({'loai': 'nhac', 'gia_tri': g}); n = int(round(b['dai']*hz)); lap = b['lap']; k = Bo(hz, 'trong'); be = {}
    buf = lambda x: be.setdefault(x, np.zeros((n, 2), F4))
    for t, d, m, to, ten, nc in b['not']:
        lech = {'hoa': .22*np.sin(m*1.3), 'giai': -.08, 'nen': .35*np.sin(m*2.1)}.get(ten, 0.); dat(buf(ten), hai_ben(_nc(hz, nc, m, round(d*50)/50), lech), t*hz, to, lap)
    mau = {x: hai_ben(TRONG[x](k), {'mu': .3, 'lac': -.35, 'tom': .15, 'phach': .25, 'chum': -.2}.get(x, 0.))*{'cai': 1.1, 'con': .7, 'mu': .28, 'lac': .3, 'chum': .5, 'tom': .8, 'hoi': 1.1, 'phach': .4, 'vo': 1.}[x] for x in {y[1] for y in b['trong']}}
    for t, x, to in b['trong']: dat(buf('trong'), mau[x], t*hz, to, lap)
    a = np.zeros((n, 2), F4); w = np.zeros((n, 2), F4)
    for x, y in be.items():
        d = do_to(y, hz)
        if d > -99: y *= F4(10**((MUC_BE[x]+(4*(g['soi_dong']-.5) if x == 'trong' else 0)-20-d)/20)); a += y; w += y*VANG_BE[x]      # cân từng bè theo tai nghe rồi mới trộn
    a += vang(w, hz, 1., 1.5, 5000, lap)-w; return a


# ───────────────────────── âm tự ghép ─────────────────────────
def _lop(k, L, d, he):
    """Một lần kêu của một lớp, dài d giây; he: hệ số cao độ của lần lặp này."""
    n = k.n(d); s = L['song']; dg = lambda x, log=False: duong(n, x, log) if isinstance(x, list) else np.full(n, float(x)); f = np.clip(dg(L['tan_so'], True)*he, 15, 18000)
    if s == 'co_san':
        c = CO_SAN.get(L['co_san']); l, g = du(c) if c and c['loai'] != 'tu_do' else ('tieng_dong', None)
        if g is None: return None
        g['dai'] = max(next(t['min'] for t in BANG[l]['truong'] if t['ma'] == 'dai'), d); x = _tho(l, g, k.hz).mean(1); x = np.interp(np.arange(0, len(x), he), np.arange(len(x)), x) if he != 1 else x
        x = np.pad(x[:n], (0, max(0, n-len(x)))).astype(F4); x /= max(float(np.abs(x).max()), 1e-6)
    elif s.startswith('on_'): x = k.on(d, {'on_trang': 0, 'on_hong': 1, 'on_nau': 2}[s])*.35
    else:
        if L['rung_sau']: f = f*2**(L['rung_sau']/12*np.sin(2*pi*L['rung_nhanh']*k.t(d)))
        if s == 'fm': p, _ = k.pha(f); x = np.sin(2*pi*(p % 1)+L['fm_sau']*np.sin(2*pi*((p*L['fm_ti']) % 1))).astype(F4)
        elif s == 'chuong': x = k.chuong(d, float(f[0]), tau=L['tat'] or .8)*.6
        elif s == 'day': x = sum(k.song(np.minimum(f*i, 20000))*np.exp(-k.t(d)*i**.7/(L['tat'] or .7))/i for i in range(1, 9))*.6
        elif s == 'giong': x = _giong_lop(k, L, d, f)
        else: x = k.song(f, kieu=s)*.6
    if L['loc'] != 'khong': x = loc_dong(x, k.hz, np.clip(dg(L['loc_hz'], True), 20, 20000), L['loc'], L['loc_q'])
    if L['meo']: x = np.tanh(x*(1+9*L['meo']))/np.tanh(1+3*L['meo'])
    if L['nhay_sau']: x = x*(1-L['nhay_sau']*(.5+.5*np.sin(2*pi*L['nhay_nhanh']*k.t(d))))
    if L['tat'] and s not in ('chuong', 'day'): x = x*np.exp(-k.t(d)/L['tat'])
    return hai_ben(x*dg(L['to'])*_vien(k, d, max(.001, L['vao']), max(.003, L['ra'])), dg(L['lech']))


def _giong_lop(k, L, d, f):
    a = L['am_tiet']; ds = {'a': 'a', 'e': 'e', 'i': 'i', 'o': 'o', 'u': 'u', 'oa': 'ua', 'ao': 'ao', 'eo': 'eo', 'meo': 'mieo', 'um': 'um'}[a]; m = max(1, len(ds)-1)
    n = len(f); return k.loi(d, [(i/8, float(f[min(n-1, int(i/8*n))])) for i in range(9)], [(i/m, c) for i, c in enumerate(ds)], 1.15, .1)


def tu_do(g, hz):
    D = g['dai']; noi_ = min(.4, D/3) if g['lap'] else 0.; T = min(D+noi_, DAI_MAX+.4); a = np.zeros((int(round(T*hz)), 2), F4)
    for i, L in enumerate(g['lop']):
        k = Bo(hz, f'lop{i}{L["song"]}', g['hat']); t = L['bat_dau']; d = min(L['dai'] or T, T-t)
        if d < .01: continue
        so = int(max(1, min(L['lap'], 60/d))); doi = L['lech_cao'] or L['ngau']; x = None      # tổng phần phải dựng của mỗi lớp không quá 60 giây
        for j in range(so):
            u = t+j*L['cach']*(1+.5*L['ngau']*k.u(-1, 1)*(j > 0))
            if u >= T: break
            if x is None or doi: x = _lop(k, L, min(d, T-u) if doi else d, 2**((L['lech_cao']*j+2*L['ngau']*k.u(-1, 1))/12))
            if x is None: break
            dat(a, x, u*hz, 1-.35*L['ngau']*k.r.random())
    if not np.abs(a).max() > 1e-5: raise ValueError('Âm tự ghép này không phát ra tiếng nào.')
    a = vang(a, hz, g['vang']*.8, .5+1.5*g['vang']); return _bo_u(lap_muot(a, hz, noi_), hz) if g['lap'] else a


# ───────────────────────── cửa vào ─────────────────────────
def _tho(l, g, hz): return {'tieng_dong': tieng_dong, 'moi_truong': moi_truong, 'nhac': nhac, 'tu_do': tu_do}[l](g, hz)


def lap_duoc(ct):
    """Âm này đã khép vòng sẵn, phát lặp không cần xử lý thêm?"""
    l, g = du(ct); return l == 'moi_truong' or (l == 'nhac' and g['ket'] == 'lap') or (l == 'tu_do' and g['lap'])


def tao(ct, hz=48000):
    """Công thức (hoặc tên trong CO_SAN) -> (n, 2) float32 ở mức MUC_CHUAN, tối đa 60 giây."""
    if not _la_so(hz) or not 8000 <= hz <= 96000: raise ValueError('Tần số mẫu phải từ 8000 đến 96000.')
    hz = int(hz); l, g = du(ct); lap = lap_duoc(ct); a = np.nan_to_num(np.asarray(_tho(l, g, hz), F4))[:int(DAI_MAX*hz)]
    a = a/max(float(np.abs(a).max()), 1e-9)
    if not lap:
        a = sosfilt(butter(2, 24, 'high', fs=hz, output='sos'), a, axis=0).astype(F4); m = min(len(a)//4, int(.006*hz)); a[-m:] *= np.linspace(1, 0, m, dtype=F4)[:, None]; e = min(len(a)//8, int(.0008*hz)); a[:e] *= np.linspace(0, 1, e, dtype=F4)[:, None]
    return np.asarray(ve_chuan(a, MUC_CHUAN, hz, lap), F4)


def main(d):
    for s in (sys.stdout, sys.stderr):
        try: s.reconfigure(encoding='utf-8')
        except Exception: pass
    if len(d) != 2: print('Cách dùng: python am_thanh.py <cong_thuc.json> <ra.wav>', file=sys.stderr); return 2
    try:
        if os.path.getsize(d[0]) > 1 << 20: raise ValueError('Tệp công thức quá lớn.')
        with open(d[0], encoding='utf-8-sig') as f: ct = json.load(f)
        a = tao(ct); ghi_wav(d[1], a, 48000); print(json.dumps({'dai': round(len(a)/48000, 3), 'lap': lap_duoc(ct)})); return 0
    except (json.JSONDecodeError, UnicodeDecodeError, RecursionError): print('Không đọc được công thức.', file=sys.stderr)
    except OSError as e: print(f'Không mở hoặc không ghi được tệp ({e.strerror}).', file=sys.stderr)
    except ValueError as e: print(e, file=sys.stderr)
    return 1


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
