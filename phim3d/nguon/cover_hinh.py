"""Mổ hình một video: từng cú máy, chuyển cảnh, máy quay di chuyển ra sao, màu, chữ trên hình.

    python cover_hinh.py <video> <thư mục ra> [--khong_anh] [--khong_chu]
        -> hinh.json, cu/NN.jpg...

Dòng bắt đầu bằng @@NTV là JSON cho app đọc: buoc, phan (0..1), loi. Cách tính và ý nghĩa từng trường: COVER_HINH.md.
Chỉ bắt buộc có numpy, scipy, pillow và ffmpeg. Có rapidocr thì đọc được chữ, có opencv kèm tệp yunet.onnx thì đếm được mặt người.
Video giải mã đúng một lượt, rót từng khúc nhỏ nên dài mấy cũng không đầy bộ nhớ; số liệu mỗi khung nằm ở tệp tạm trên đĩa.
"""
import argparse, functools, json, math, os, re, shutil, subprocess, sys, tempfile, threading, time
import numpy as np

DAI, NUA, O = 192, 96, 6              # cạnh dài của hình thu nhỏ, của hình tính chuyển động, cạnh một ô lưới
MAU_GIAY, MAU_DAI = 6, 960            # hình mẫu để đọc chữ, lấy ảnh: mấy hình một giây, cạnh dài
KHUC = 64
TOI_DA_GIAY, TOI_DA_FPS = 3*3600, 60
LOAI = {'mov': 'mov', 'mkv': 'matroska', 'avi': 'avi', 'ts': 'mpegts', 'flv': 'flv', 'mpg': 'mpeg', 'gif': 'gif', 'wmv': 'asf', 'ogg': 'ogg'}
CHUAN_FPS = [24000/1001, 24, 25, 30000/1001, 30, 48, 50, 60000/1001, 60, 12, 15, 10, 20, 120, 90, 100, 240]


class LoiVideo(Exception):
    """Lỗi nói thẳng được cho người dùng."""


def bao(**k):
    print('@@NTV '+json.dumps(k, ensure_ascii=False, default=lambda x: x.item()), flush=True)


def _an():
    return dict(creationflags=0x08000000) if os.name == 'nt' else {}


def tim_ffmpeg():
    f = os.environ.get('PHIM_FFMPEG')
    if f and os.path.isdir(f): f = shutil.which('ffmpeg', path=f)
    f = os.path.abspath(f) if f and os.path.isfile(f) else shutil.which('ffmpeg')
    if not f:
        try: import imageio_ffmpeg; f = imageio_ffmpeg.get_ffmpeg_exe()
        except Exception: raise LoiVideo('Chưa có phần đọc video (ffmpeg). Mở Cài đặt trong app rồi bấm Cài phần còn thiếu.')
    return f


# ───────────────────────── đọc tệp lạ ─────────────────────────
def nhan_loai(tep):
    """Nhìn mấy byte đầu, không tin đuôi tệp. Danh sách phát (m3u8, concat...) không nằm trong đây nên ffmpeg không bao giờ bị dắt đi mở tệp khác."""
    with open(tep, 'rb') as f: b = f.read(800)
    if b[4:8] in (b'ftyp', b'moov', b'mdat', b'free', b'wide', b'skip', b'pnot'): return 'mov'
    if b[:4] == b'\x1aE\xdf\xa3': return 'mkv'
    if b[:4] == b'RIFF' and b[8:11] == b'AVI': return 'avi'
    if b[:3] == b'FLV': return 'flv'
    if b[:6] in (b'GIF87a', b'GIF89a'): return 'gif'
    if b[:4] == b'\x30\x26\xb2\x75': return 'wmv'
    if b[:4] == b'OggS': return 'ogg'
    if b[:4] == b'\x00\x00\x01\xba': return 'mpg'
    if len(b) > 400 and any(all(b[k+i*n:k+i*n+1] == b'\x47' for i in range(3)) for k, n in ((0, 188), (4, 192), (0, 204))): return 'ts'
    return None


def dau_vao(tep, loai):
    return ['-hide_banner', '-nostdin', '-protocol_whitelist', 'file,pipe', '-max_pixels', '70000000', '-f', LOAI[loai], '-i', 'file:'+os.path.abspath(tep)]


def xem_tep(tep):
    """Thông tin tệp, đọc từ lời ffmpeg nói (bản đi kèm app không có ffprobe)."""
    if not os.path.isfile(tep): raise LoiVideo('Không thấy tệp video.')
    if os.path.getsize(tep) < 200: raise LoiVideo('Tệp video trống hoặc chưa tải xong.')
    loai = nhan_loai(tep)
    if not loai: raise LoiVideo('Tệp này không phải video app đọc được. Dùng tệp mp4, mov, mkv, webm hoặc avi.')
    ff = tim_ffmpeg()
    try: r = subprocess.run([ff, *dau_vao(tep, loai)], capture_output=True, timeout=60, stdin=subprocess.DEVNULL, **_an())
    except subprocess.TimeoutExpired: raise LoiVideo('Mở tệp video quá lâu, có thể tệp bị hỏng.')
    s = r.stderr.decode('utf-8', 'replace')
    ds = [l for l in s.splitlines() if re.search(r'Stream #0:\d+.*Video:', l) and 'attached pic' not in l]
    if not ds:
        if 'moov atom not found' in s: raise LoiVideo('Tệp video bị cắt cụt hoặc chưa tải xong nên không mở được. Tải lại rồi thử lần nữa.')
        raise LoiVideo('Tệp này chỉ có tiếng, không có hình.' if 'Audio:' in s else 'Không đọc được hình trong tệp video, có thể tệp bị hỏng.')
    d = ds[0]; m = re.search(r'[ ,](\d{2,5})x(\d{2,5})[ ,\[]', d+' ')
    if not m: raise LoiVideo('Tệp video không ghi cỡ hình, có thể đã hỏng.')
    w, h = int(m[1]), int(m[2]); sar = re.search(r'SAR (\d+):(\d+)', d)
    khuc = s[s.index(d):]; khuc = khuc[:(re.search(r'\n\s+Stream #0:\d+', khuc) or re.search(r'$', khuc)).start()]
    q = re.search(r'rotation of (-?[\d.]+) degrees', khuc); xoay = round(float(q[1])) % 360 if q else 0
    if sar and int(sar[1]) and int(sar[2]): w = max(2, round(w*int(sar[1])/int(sar[2])))
    if xoay in (90, 270): w, h = h, w
    t = re.search(r'Duration: (\d+):(\d+):([\d.]+)', s); f = re.search(r'([\d.]+)(k?) fps', d) or re.search(r'([\d.]+)(k?) tbr', d)
    return dict(loai=loai, luong=int(re.search(r'#0:(\d+)', d)[1]), rong=w, cao=h, xoay=xoay, dai=int(t[1])*3600+int(t[2])*60+float(t[3]) if t else None,
                fps=float(f[1])*(1000 if f[2] else 1) if f else None, hdr=bool(re.search(r'smpte2084|arib-std-b67', d)), hlg='arib-std-b67' in d,
                xen=bool(re.search(r'top first|bottom first|top coded|bottom coded', d)), co_tieng=bool(re.search(r'Stream #0:\d+[^\n]*?: Audio:', s)))


def _hen_giet(c, giay):
    """Tiến trình con quá giờ thì dừng, phòng tệp hỏng làm ffmpeg đứng im."""
    t = threading.Timer(giay, c.kill); t.daemon = True; t.start(); return t


def nhip_khung(tep, tt):
    """Giờ của từng khung (không giải mã). Trả về (fps lưới dùng để tính, tốc độ có thay đổi không, giờ khung đầu, giờ hết, giờ hết của tiếng)."""
    ff = tim_ffmpeg(); c = subprocess.Popen([ff, '-v', 'error', *dau_vao(tep, tt['loai'])[1:], '-map', f'0:{tt["luong"]}', '-map', '0:a:0?', '-c', 'copy', '-f', 'framecrc', '-'],
                                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, **_an()); hen = _hen_giet(c, 900)
    tb, p, tieng = {}, [], 0
    for l in c.stdout:
        if l.startswith(b'#tb'): k, v = l[3:].split(b':'); a, b = v.split(b'/'); tb[int(k)] = int(a)/int(b)
        elif not l.startswith(b'#'):
            k = l.split(b',')
            try:
                if int(k[0]): tieng = max(tieng, int(k[2]))
                else: p.append(int(k[2]))
            except (IndexError, ValueError): pass
    c.stdout.close(); c.wait(); hen.cancel(); tieng *= tb.get(1, 0.); tb = tb.get(0, 0.); so = len(p); p = np.unique(np.array([x for x in p if x > -1 << 60], float))*tb
    if tt['loai'] == 'avi' and tt['fps'] and so > 1:      # avi không ghi giờ từng khung và luôn đều
        f = min(CHUAN_FPS, key=lambda x: abs(x-tt['fps'])); f = f if abs(f-tt['fps']) < .005*f else tt['fps']; return (float(f), False, 0., so/f, tieng) if 5 <= f <= TOI_DA_FPS*1.01 else (float(max(5, min(f, TOI_DA_FPS))), True, 0., so/f, tieng)
    if len(p) < 2: return float(tt['fps'] or 25.), True, 0., float(tt['dai'] or 0.), tieng
    d = np.diff(p); d = d[d > 0]; giua = float(np.median(d))
    deu = np.mean(np.abs(d-giua) < max(.1*giua, 1.6*tb)) > .995 and d.max() < 1.6*giua
    f = (len(p)-1)/(p[-1]-p[0]) if deu else 1/max(1e-3, float(np.percentile(d, 20 if np.mean(np.abs(d-giua) < .1*giua) < .6 else 50)))
    gan = min(CHUAN_FPS, key=lambda x: abs(x-f)); f = gan if abs(gan-f) < (.5/len(p) if deu else .02)*f else f; het = float(p[-1])+1/f
    if f > TOI_DA_FPS*1.01: deu = False; f = f/math.ceil(f/TOI_DA_FPS/1.01)      # quay chậm 120, 240 hình: tính ở 60 là đủ
    if f < 5: deu = False; f = 5.      # hình thưa như trình chiếu: trải ra cho đủ khung để đo
    return float(f), not deu, max(0., float(p[0])), het, tieng


def cat_co(w, h, dai, boi):
    """Cỡ thu nhỏ: cạnh dài là dai, hai cạnh chia hết cho boi."""
    k = dai/max(w, h); return tuple(max(boi*4, round(x*k/boi)*boi) for x in (w, h))


def loc_mau(tt):
    """HDR về màu thường; khung quét xen kẽ thì gỡ sọc."""
    if tt['xen']: return 'yadif=deint=interlaced,'
    return ''


def nhip_mau(fps):
    """Mỗi giây lấy mấy hình mẫu. Hình mẫu thứ i là khung ceil(i*fps/nhịp)."""
    return min(MAU_GIAY, fps)


def _co_loc(ff, *ten):
    r = subprocess.run([ff, '-hide_banner', '-filters'], capture_output=True, stdin=subprocess.DEVNULL, **_an()).stdout.decode('utf-8', 'replace'); return all(f' {t} ' in r for t in ten)


class DocKhung:
    """Rót hình thu nhỏ rgb24 theo khúc; cùng lượt đó ghi hình mẫu thưa ra tệp tạm để đọc chữ và lấy ảnh."""
    def __init__(s, tep, tt, fps, thay_doi, dau, w, h, mau=None, co_mau=None):
        s.w, s.h, s.loi = w, h, []; ff = tim_ffmpeg(); dich = ''
        if tt['hdr']:
            if _co_loc(ff, 'zscale', 'tonemap'): t = 'arib-std-b67' if tt['hlg'] else 'smpte2084'; dich = f'setparams=color_primaries=bt2020:color_trc={t}:colorspace=bt2020nc,zscale=t=linear:npl=203,format=gbrpf32le,tonemap=mobius:desat=0,zscale=p=bt709:t=bt709:m=bt709:r=tv,format=yuv420p,'
            else: s.loi.append('ffmpeg trên máy không đổi được màu HDR nên màu đo được sẽ nhạt hơn thật')
        g = f'[0:{tt["luong"]}]{loc_mau(tt)}'
        nhip = f'fps=fps={fps!r}:start_time=0,' if thay_doi else ''; nho = lambda a, b, co: f'scale={a}:{b}:flags={co},{dich}'
        tl = repr(nhip_mau(fps)/fps); chon = f"select='gt(floor(n*{tl}+1e-6),floor((n-1)*{tl}+1e-6))',"
        if mau: g += f'{nhip}split=2[a][b];[a]{nho(w, h, "area")}scale=in_color_matrix=auto,format=rgb24[o];[b]{chon}{nho(*co_mau, "bicubic")}setsar=1,format=yuv420p[m]'
        else: g += f'{nhip}{nho(w, h, "area")}format=rgb24[o]'
        c = [ff, '-v', 'error', *dau_vao(tep, tt['loai'])[1:], '-filter_complex', g, '-map', '[o]', '-fps_mode', 'passthrough', '-f', 'rawvideo', 'pipe:1']
        if mau: c += ['-map', '[m]', '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '17', '-g', '6', '-y', mau]
        s.c = subprocess.Popen(c, stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL, bufsize=0, **_an())
        s.duoi = b''; s.luc = time.time(); s.treo = False
        def ngheloi():
            for l in s.c.stderr: s.duoi = (s.duoi+l)[-3000:]
        s.nghe = threading.Thread(target=ngheloi, daemon=True); s.nghe.start(); s.xong = threading.Event()
        def canh():      # ffmpeg đứng im quá lâu trên tệp hỏng thì dừng
            while not s.xong.wait(2):
                if time.time()-s.luc > 180: s.treo = True; s.c.kill(); return
        threading.Thread(target=canh, daemon=True).start()

    def khuc(s, n=KHUC):
        co = s.w*s.h*3; b = bytearray(co*n); v = memoryview(b); k = 0
        while k < len(b):
            s.luc = time.time()+3600; r = 0
            s.luc = time.time(); r = s.c.stdout.readinto(v[k:])
            if not r: break
            k += r
        s.luc = time.time()+36000; m = k//co
        return np.frombuffer(b, np.uint8, m*co).reshape(m, s.h, s.w, 3) if m else None

    def dong(s):
        s.xong.set(); s.c.stdout.close()
        if s.c.poll() is None:
            try: s.c.wait(20)
            except subprocess.TimeoutExpired: s.c.kill(); s.c.wait()
        s.nghe.join(5); return s.c.returncode, s.duoi.decode('utf-8', 'replace')


# ───────────────────────── chuyển động cả khung hình ─────────────────────────
def _gop(a, k):
    """Trung bình từng ô k x k của (B, h, w[, c])."""
    B, h, w = a.shape[:3]; return a.reshape(B, h//k, k, w//k, k, *a.shape[3:]).mean((2, 4), dtype=np.float32)


def _mem(I):
    """Làm mềm nhẹ 1-2-1: bớt răng cưa thì đo phần lẻ của điểm ảnh mới chuẩn."""
    Q = np.pad(I, ((0, 0), (1, 1), (1, 1)), 'edge'); Q = (Q[:, :-2]+2*Q[:, 1:-1]+Q[:, 2:])/4; return (Q[:, :, :-2]+2*Q[:, :, 1:-1]+Q[:, :, 2:])/4


class ChuyenDong:
    """Dò phép dời, phóng, xoay của cả hình giữa hai khung liền nhau (kiểu Lucas-Kanade nhiều tầng, cả lô khung cùng lúc),
    bỏ bớt trọng số ở chỗ nhân vật tự cử động, chịu được sáng tối thay đổi. Toạ độ tính từ tâm hình, đơn vị là nửa cạnh dài."""
    def __init__(s, w, h):
        s.tang = []
        for k in (2, 1):      # hình đưa vào là NUA; tầng thô bằng nửa
            a, b = w//k, h//k; y, x = np.mgrid[:b, :a].astype(np.float32); L = max(a, b)/2
            s.tang.append((k, a, b, ((x-(a-1)/2)/L).ravel(), ((y-(b-1)/2)/L).ravel(), L))
        a, b = s.tang[0][1:3]; s.cua = np.outer(np.hanning(b+2)[1:-1], np.hanning(a+2)[1:-1]).astype(np.float32)

    @staticmethod
    def _lay(I, x, y, a, b):
        """Nội suy I (B, b, a) tại (x, y) điểm ảnh; trả về giá trị và chỗ còn nằm trong hình."""
        B = len(I); trong = (x >= 0) & (x <= a-1) & (y >= 0) & (y <= b-1); x = np.clip(x, 0, a-1.001); y = np.clip(y, 0, b-1.001)
        x0, y0 = x.astype(np.int32), y.astype(np.int32); fx, fy = x-x0, y-y0; i = y0*a+x0+(np.arange(B, dtype=np.int32)*a*b)[:, None]; F = I.ravel()
        A = F.take(i); A = A+(F.take(i+1)-A)*fx; C = F.take(i+a); C = C+(F.take(i+a+1)-C)*fx; return A+(C-A)*fy, trong

    def _vong(s, I, K, P, t, lan):
        k, a, b, X, Y, L = t; B = len(I)
        gy, gx = np.gradient(I, axis=(1, 2)); gx, gy = gx.reshape(B, -1)*L, gy.reshape(B, -1)*L; f = I.reshape(B, -1)
        J = np.stack([gx, gy, gx*X+gy*Y, gy*X-gx*Y, -f/64, -np.ones_like(f)], 2); xx, yy = (X*L+(a-1)/2), (Y*L+(b-1)/2)
        for _ in range(lan):
            u = P[:, :1]+P[:, 2:3]*X-P[:, 3:4]*Y; v = P[:, 1:2]+P[:, 2:3]*Y+P[:, 3:4]*X
            g, tr = s._lay(K, xx+u*L, yy+v*L, a, b); e = g-f*(1+P[:, 4:5]/64)-P[:, 5:6]
            q = np.where(tr, np.abs(e), 0); do = 1.5+1.5*(q.sum(1)/np.maximum(1, tr.sum(1)))[:, None]; w = tr/(1+(e/do)**2)**2
            Jw = J*w[..., None]; H = np.matmul(Jw.transpose(0, 2, 1), J); H[:, np.arange(6), np.arange(6)] += np.array([1, 1, 2, 2, 5, 1], np.float32)*1e-3*(a*b)
            d = np.linalg.solve(H.astype(np.float64), np.einsum('bni,bn->bi', Jw, e)[..., None].astype(np.float64))[..., 0].astype(np.float32); P = P-np.clip(d, *np.array([[-.25, -.25, -.12, -.12, -20, -40], [.25, .25, .12, .12, 20, 40]], np.float32))
        return P

    def _khop(s, I, K, P, t):
        """Khung sau dời ngược về khung trước: hệ số tương quan, sai lệch từng điểm."""
        k, a, b, X, Y, L = t; B = len(I); u = P[:, :1]+P[:, 2:3]*X-P[:, 3:4]*Y; v = P[:, 1:2]+P[:, 2:3]*Y+P[:, 3:4]*X
        g, tr = s._lay(K, X*L+(a-1)/2+u*L, Y*L+(b-1)/2+v*L, a, b); f = I.reshape(B, -1); n = np.maximum(1, tr.sum(1, keepdims=True)); mf, mg = (f*tr).sum(1, keepdims=True)/n, (g*tr).sum(1, keepdims=True)/n
        A, C = (f-mf)*tr, (g-mg)*tr; r = ((A*C).sum(1)+20*n[:, 0])/np.sqrt(((A*A).sum(1)+20*n[:, 0])*((C*C).sum(1)+20*n[:, 0])); r = np.where(n[:, 0] < .3*a*b, 0, r)
        return r, np.where(tr, np.abs(g-f-(mg-mf)), 0).reshape(B, b, a)

    def tinh(s, I, K):
        """I, K: (B, h, w) khung trước và khung sau. Trả về P (B, 6): dời ngang, dọc, phóng, xoay; tương quan; sai lệch."""
        t0, t1 = s.tang; B = len(I); I, K = _mem(I), _mem(K); a, b = _mem(_gop(I, 2)), _mem(_gop(K, 2))
        # tương quan pha cho cú dời lớn
        z = lambda M: np.fft.rfft2((M-M.mean((1, 2), keepdims=True))*s.cua); Fa, Fb = z(a), z(b); R = Fb*np.conj(Fa); R /= np.abs(R)+1e-3*np.abs(R).mean((1, 2), keepdims=True)+1e-9
        c = np.fft.irfft2(R, s=a.shape[1:]).reshape(B, -1); j = c.argmax(1); H, W = a.shape[1:]; dy, dx = j//W, j % W; dy, dx = np.where(dy > H//2, dy-H, dy), np.where(dx > W//2, dx-W, dx)
        P0 = np.zeros((B, 6), np.float32); P1 = P0.copy(); P1[:, 0], P1[:, 1] = dx/t0[5], dy/t0[5]
        P0, P1 = s._vong(a, b, P0, t0, 5), s._vong(a, b, P1, t0, 4); r0, r1 = s._khop(a, b, P0, t0)[0], s._khop(a, b, P1, t0)[0]
        P = np.where((r1 > r0+.01)[:, None], P1, P0); xau = ~np.isfinite(P).all(1) | (np.abs(P[:, :2]).max(1) > 1.6) | (np.abs(P[:, 2:4]).max(1) > .5); P[xau] = 0
        Q = s._vong(I, K, P, t1, 4); r, e = s._khop(I, K, Q, t1); r2, e2 = s._khop(I, K, P, t1); xau = ~np.isfinite(Q).all(1) | ~np.isfinite(r) | (r2 > r+.02); Q[xau] = P[xau]; r[xau] = r2[xau]; e[xau] = e2[xau]
        return Q, np.nan_to_num(r), e


# ───────────────────────── lượt đọc chính: số liệu từng khung ─────────────────────────
class SoLieu:
    """Số liệu mỗi khung, nằm ở tệp tạm. T: lưới màu; canh: lượng nét ở từng ô; lech: ô nào đổi ngoài chuyển động của máy;
    do: tương quan với khung trước, sáng, tương phản, nét ngang, nét dọc, khác khung trước, khác nhất ở một ô; P: chuyển động từ khung trước."""
    def __init__(s, tam): s.tam, s.n, s.f = tam, 0, {}
    def them(s, **k):
        for t, a in k.items():
            if t not in s.f: s.f[t] = [open(os.path.join(s.tam, t+'.tam'), 'wb'), a.dtype, a.shape[1:]]
            s.f[t][0].write(np.ascontiguousarray(a).data)
        s.n += len(a)
    def xong(s):
        for t, (f, d, c) in s.f.items():
            f.close(); setattr(s, t, np.memmap(f.name, d, 'r', shape=(s.n, *c)))
        s.do = np.array(s.do); s.P = np.array(s.P)
    def bo(s):
        """Buông mọi tệp tạm: Windows không cho xóa tệp còn mở."""
        for t, (f, *_) in s.f.items():
            f.close(); m = s.__dict__.pop(t, None)
            if m is not None and getattr(m, '_mmap', None) is not None:
                try: m._mmap.close()
                except BufferError: pass


def doc_so_lieu(tep, tam, mau=True, bao_phan=lambda p: None, dem_them=None, so_lieu=None):
    tt = xem_tep(tep)
    if tt['dai'] and tt['dai'] > TOI_DA_GIAY: raise LoiVideo(f'Video dài {tt["dai"]/3600:.1f} giờ, app nhận tới {TOI_DA_GIAY//3600} giờ. Cắt lấy đoạn cần làm rồi thử lại.')
    fps, thay, dau, het, het_tieng = nhip_khung(tep, tt)
    if het > TOI_DA_GIAY: raise LoiVideo(f'Video dài hơn {TOI_DA_GIAY//3600} giờ. Cắt lấy đoạn cần làm rồi thử lại.')
    w, h = cat_co(tt['rong'], tt['cao'], DAI, 2*O); cm = cat_co(tt['rong'], tt['cao'], min(MAU_DAI, max(tt['rong'], tt['cao'])), 2); tep_mau = os.path.join(tam, 'mau.mkv') if mau else None
    d = DocKhung(tep, tt, fps, thay, dau, w, h, tep_mau, cm); cd = ChuyenDong(w//2, h//2); sl = SoLieu(tam) if so_lieu is None else so_lieu; truoc = None; tong = max(1, het*fps); trong_so = np.array([.299, .587, .114], np.float32)
    def tinh(K, k0):      # một khúc khung, k0 là khung ngay trước khúc
        F = K.astype(np.float32); Y = F @ trong_so; T = _gop(F, O); N = _gop(Y, 2); Y0 = Y[:1] if k0 is None else (k0.astype(np.float32) @ trong_so)[None]; Yt = np.concatenate([Y0, Y[:-1]]); Nt = np.concatenate([_gop(Y0, 2), N[:-1]])
        P, r, e = cd.tinh(Nt, N); dx, dy = np.abs(np.diff(Y, axis=2, append=Y[:, :, -1:])), np.abs(np.diff(Y, axis=1, append=Y[:, -1:])); D = _gop(np.abs(Y-Yt), O)
        ra = dict(T=np.clip(T+.5, 0, 255).astype(np.uint8), canh=np.clip(_gop(dx+dy, O), 0, 255).astype(np.uint8), lech=np.clip(_gop(e, O)*4, 0, 255).astype(np.uint8), P=P[:, :6].astype(np.float32),
                  do=np.stack([r, Y.mean((1, 2)), Y.std((1, 2)), dx.mean((1, 2)), dy.mean((1, 2)), D.mean((1, 2)), D.max((1, 2))], 1).astype(np.float32))
        if dem_them: ra.update(dem_them(F, Y, Yt, P, r))
        return ra
    from concurrent.futures import ThreadPoolExecutor
    so = max(1, min(6, (os.cpu_count() or 2)-1)); cho = []
    try:
        with ThreadPoolExecutor(so) as tp:      # hàng chờ ngắn nên bộ nhớ không tăng theo độ dài phim
            while True:
                K = d.khuc()
                if K is not None: cho.append(tp.submit(tinh, K, truoc)); truoc = K[-1].copy()
                while cho and (K is None or len(cho) > so): sl.them(**cho.pop(0).result()); bao_phan(min(1., sl.n/tong))
                if K is None: break
    finally: ma, duoi = d.dong()
    if d.treo: raise LoiVideo('Đọc video bị đứng quá lâu, có thể tệp hỏng nặng.')
    if sl.n == 1 and 'rror' not in duoi: raise LoiVideo('Video chỉ có một hình, không có gì để mổ. Dùng video dài hơn.')
    if sl.n < 2:
        if 'No space left' in duoi: raise LoiVideo('Ổ đĩa đã đầy. Dọn bớt chỗ trống rồi làm lại.')
        raise LoiVideo('Không giải được hình nào trong video. Tệp có thể hỏng hoặc dùng kiểu nén lạ.')
    sl.xong(); ghi = list(d.loi)
    if tt['dai'] and max(het, het_tieng) < .93*tt['dai']-.5: ghi.append(f'tệp bị cắt cụt: chỉ còn {max(het, het_tieng):.1f} trên {tt["dai"]:.1f} giây')
    elif het and sl.n < .9*tong-2: ghi.append(f'tệp hỏng một phần: chỉ đọc được {sl.n/fps:.1f} trên {het:.1f} giây')
    elif 'rror' in duoi and re.search(r'decod|corrupt|Invalid', duoi): ghi.append('tệp có vài khung hỏng, chỗ đó có thể đo sai')
    if thay: ghi.append(f'tốc độ khung của video thay đổi, đã trải đều về {fps:.4g} hình mỗi giây')
    sl.tt, sl.fps, sl.thay, sl.dau, sl.mau, sl.ghi, sl.w, sl.h = tt, fps, thay, 0. if thay else dau, tep_mau, ghi, w, h
    if not thay and dau*fps < 1.01: sl.dau = 0.      # lệch dưới một khung do gói tiếng, không phải hình vào muộn
    return sl


# ───────────────────────── chỗ cắt và chuyển cảnh ─────────────────────────
def _tq(a, b):
    """Tương quan hai lưới màu, bỏ qua sáng tối chung."""
    a, b = a.astype(np.float32).reshape(-1, 3), b.astype(np.float32).reshape(-1, 3); a, b = a-a.mean(0), b-b.mean(0)
    return float(((a*b).sum()+30*len(a))/math.sqrt(((a*a).sum()+30*len(a))*((b*b).sum()+30*len(b))))


def _khac(a, b): return float(np.abs(a.astype(np.float32)-b.astype(np.float32)).mean())


HUONG8 = {'phai': (1, 0), 'trai': (-1, 0), 'xuong': (0, 1), 'len': (0, -1)}


@functools.lru_cache(4)
def _mau_chuyen(h, w, so=25):
    """Mẫu của mọi kiểu chuyển ở lưới h x w, với so mức tiến độ. Kiểu lấn: mặt nạ phần hình mới. Kiểu trượt: mỗi ô lấy từ ô nào của [hình cũ, hình mới]."""
    S = np.linspace(0, 1, so); y, x = np.mgrid[:h, :w]; X, Y = (x+.5)/w, (y+.5)/h; M, D = {('hoa', ''): np.broadcast_to(S[:, None, None], (so, h, w))}, {}; o = y*w+x
    for t, (dx, dy) in HUONG8.items():
        q = X if dx > 0 else 1-X if dx < 0 else Y if dy > 0 else 1-Y; n = w if dx else h; p = x if dx else y; buoc = 1 if dx else w; ba = [[], [], []]
        M['quet', t] = np.stack([np.clip((s-q)*n+.5, 0, 1) for s in S])
        for s in S:
            k = int(round(s*n)); g = p-k if dx+dy > 0 else p+k; moi = (g < 0) | (g >= n); day = o+(g % n-p)*buoc+moi*h*w
            ba[0].append(day); ba[1].append(np.where(moi, day, o)); ba[2].append(np.where(moi, o+h*w, day))
        for t2, v in zip(('day', 'de', 'keo'), ba): D[t2, t] = np.stack(v)
    for t, (dx, dy) in dict(cheo_1=(1, 1), cheo_2=(-1, 1), cheo_3=(1, -1), cheo_4=(-1, -1)).items():
        q = ((X if dx > 0 else 1-X)+(Y if dy > 0 else 1-Y))/2; M['quet', t] = np.stack([np.clip((s-q)*(w+h)/2+.5, 0, 1) for s in S])
    R = np.hypot((X-.5)*w, (Y-.5)*h); R /= R.max(); L = math.hypot(w, h)/2
    M['tron', 'mo'] = np.stack([np.clip((s-R)*L+.5, 0, 1) for s in S]); M['tron', 'khep'] = np.stack([np.clip((R-(1-s))*L+.5, 0, 1) for s in S])
    return S, list(M), np.stack(list(M.values())).reshape(len(M), so, -1, 1).astype(np.float32), list(D), np.stack(list(D.values())).reshape(len(D), so, -1)


def _troi(F, p, k):
    """Lưới màu F trôi tiếp k khung với chuyển động p mỗi khung."""
    if abs(k)*np.abs(p[:3]).max() < .004: return F
    from scipy.ndimage import map_coordinates
    h, w = F.shape[:2]; L = max(h, w)/2; y, x = np.mgrid[:h, :w].astype(np.float32); X, Y = x-(w-1)/2, y-(h-1)/2; z = 1+p[2]*k; x = (X-p[0]*k*L)/z+(w-1)/2; y = (Y-p[1]*k*L)/z+(h-1)/2
    return np.stack([map_coordinates(F[..., c], (y, x), order=1, mode='nearest') for c in range(3)], 2)


def _nhip(sl, t, k):
    """Chuyển động đều của máy quanh khung t, nhìn về k khung trước (k < 0) hoặc sau. Máy rung, đổi tốc độ thì đoán trôi tiếp còn sai hơn: coi như đứng yên."""
    a, b = sorted((t, t+k))
    if a < 0 or b >= sl.n: return np.zeros(6)
    q = np.arange(a+1, b+1); q = q[sl.do[q, 0] > .8]
    if len(q) < 2: return np.zeros(6)
    p = np.median(sl.P[q], 0); F = sl.T[t].astype(np.float32); return p if _khac(_troi(F, p, k), sl.T[t+k]) < .8*_khac(F, sl.T[t+k]) else np.zeros(6)


def _dong_ngoai(sl, a, b, k):
    """Ngoài cửa sổ [a, b], sau khi trừ chuyển động của máy, hình đổi bao nhiêu trong k khung."""
    r = 0.
    for t, q in ((a, -k), (b, k)):
        if 0 <= t+q < sl.n: r = max(r, _khac(_troi(sl.T[t].astype(np.float32), _nhip(sl, t, q), q), sl.T[t+q]))
    return r


def _don(sl, a, b):
    """Cộng dồn chuyển động của máy từ khung a tới khung b: điểm z (số phức, từ tâm hình, đơn vị nửa cạnh dài) thành z*phóng+dời."""
    z, t = 1+0j, 0j
    for x, y, p, r, *_ in sl.P[a+1:b+1]: m = complex(1+p, r); z *= m; t = t*m+complex(x, y)
    return z, t


def _cung_canh(sl, a, b):
    """Đem hình a dời đi theo chuyển động đo được có ra đúng hình b không (phần còn nhìn thấy chung). None: hai hình không còn phần chung để so."""
    if sl.do[a+1:b+1, 0].min() < .85: return False
    z, t = _don(sl, a, b)
    from scipy.ndimage import map_coordinates
    A, B = sl.T[a].astype(np.float32), sl.T[b].astype(np.float32); h, w = A.shape[:2]; L = max(h, w)/2; y, x = np.mgrid[:h, :w]; q = ((x-(w-1)/2)/L+1j*(y-(h-1)/2)/L-t)/z; x, y = q.real*L+(w-1)/2, q.imag*L+(h-1)/2
    tr = (x > 0) & (x < w-1) & (y > 0) & (y < h-1)
    if tr.mean() < .2: return None
    A = np.stack([map_coordinates(A[..., c], (y, x), order=1, mode='nearest') for c in range(3)], 2)
    goc, sau = np.abs(sl.T[a].astype(np.float32)-B).mean(2), np.abs(A-B).mean(2); doi = tr & (goc > 6)      # nhân vật bám theo máy thì không khớp, nên đếm phần nền được giải thích chứ không lấy trung bình
    return bool(sau[tr].mean() < .65*goc[tr].mean() or (doi.sum() > 30 and (sau < .5*goc)[doi].mean() > .4))


def _phong_cap(A, B):
    """Hình A phóng to (dương) hay thu nhỏ bao nhiêu thì ra hình B: (độ khớp, số lần). Dò thô, cho hai khung liền nhau trong lúc máy phóng nhanh."""
    from scipy.ndimage import map_coordinates
    h, w = A.shape[:2]; y, x = np.mgrid[:h, :w]; tot = (-1., 1.)
    for R, H, chieu in ((A, B, 1), (B, A, -1)):
        R = R.astype(np.float32)
        for z in (1.06, 1.14, 1.23, 1.33, 1.45, 1.6, 1.8):
            e = (1-1/z)/2; X, Y = (x-(w-1)/2)/z+(w-1)/2, (y-(h-1)/2)/z+(h-1)/2
            for u in (-e, 0, e):
                for v in (-e, 0, e): tot = max(tot, (_tq(np.stack([map_coordinates(R[..., c], (Y+v*h, X+u*w), order=1, mode='nearest') for c in range(3)], 2), H), z**chieu))
    return tot


def _dang_phong(T, t):
    """Khung t nằm giữa một cú phóng nhanh: từ ba cặp khung liền nhau trở lên cùng phóng một chiều, cặp nào cũng khớp, cộng lại từ 1,6 lần. Chỗ cắt thì cặp (t-1, t) không khớp kiểu gì."""
    k, z = _phong_cap(T[t-1], T[t])
    if k < .72 or abs(math.log(z)) < .09: return False
    dem, tong = 1, abs(math.log(z))
    for buoc in (-1, 1):
        i = t+buoc
        while 0 < i < len(T) and abs(i-t) < 12:
            a, b = _phong_cap(T[i-1], T[i])
            if a < .72 or math.log(b)*math.log(z) <= 0 or abs(math.log(b)) < .09: break
            dem += 1; tong += abs(math.log(b)); i += buoc
    return dem >= 3 and tong > math.log(1.6)


def soi_kieu(sl, a, b, so=25, nhieu=16):
    """Khung a còn nguyên hình cũ, khung b đã là hình mới: kiểu chuyển nào giải thích được các khung ở giữa? Máy đang lia thì cho hai hình trôi tiếp như đang đi.
    Trả về (kiểu, hướng, tiến độ từng khung, sai số, sai số nếu coi là cắt thẳng), sai số tính theo độ khác nhau giữa hai hình."""
    T = sl.T; A, B = T[a].astype(np.float32), T[b].astype(np.float32); d = np.abs(A-B).mean()+1e-6; G = np.arange(a+1, b); k = max(2, round(.2*sl.fps))
    if len(G) > nhieu: G = G[np.linspace(0, len(G)-1, nhieu).round().astype(int)]
    pa, pb = _nhip(sl, a, -k), _nhip(sl, b, k); E, cat = [], []; S, ten1, M, ten2, D = _mau_chuyen(*A.shape[:2], so); khoa = ten1+ten2
    for t in G:
        g = T[t].astype(np.float32); At, Bt = _troi(A, pa, t-a), _troi(B, pb, t-b); a0, b0, g0 = (v.reshape(-1, 3).astype(np.float32) for v in (At, Bt, g))
        E.append(np.concatenate([np.abs(M*(b0-a0)+(a0-g0)).mean((2, 3)), np.abs(np.concatenate([a0, b0])[D]-g0).mean((2, 3))])/d); cat.append(min(np.abs(g-At).mean(), np.abs(g-Bt).mean())/d)
    E = np.array(E); i = E.argmin(2); sai = E.min(2).mean(0); ra = {q: (float(sai[j]), S[i[:, j]]) for j, q in enumerate(khoa)}
    diem = lambda q: ra[q][0]*(1 if q[0] == 'hoa' else 1.05)+.5*float(np.maximum(0, -np.diff(ra[q][1])-.05).sum()); q = min(khoa, key=diem)
    return q[0], q[1], ra[q][1], ra[q][0], float(np.mean(cat))


def tim_cat(sl):
    """Danh sách chuyển cảnh [dict(khung, kieu, dau, cuoi, huong, mau, tin)], chớp sáng [khung]. khung: khung đầu tiên của cú mới."""
    T, do, P, n, fps = sl.T, sl.do, sl.P, sl.n, sl.fps; r = 1-do[:, 0]; r[0] = 0; sang, lech = do[:, 1], do[:, 2]; phang = lech < 5
    doi = (sl.lech.reshape(n, -1) > 24).mean(1) if n < 200000 else np.concatenate([(sl.lech[i:i+4096].reshape(min(4096, n-i), -1) > 24).mean(1) for i in range(0, n, 4096)])
    k = max(3, round(fps*.33)); xa = max(3, round(fps*.4)); ra, chop = [], []
    # nền xung quanh: cao thứ ba trong các khung bên cạnh, để một chỗ cắt kề bên hay cặp chớp sáng không che nhau
    nen = np.empty(n, np.float32)
    for t in range(n): q = np.concatenate([r[max(1, t-k):max(1, t-1)], r[t+2:t+k+1]]); nen[t] = np.partition(q, -3)[-3] if len(q) > 4 else (q.max() if len(q) else 0)
    # chớp sáng: sáng vọt lên rồi về như cũ, hình trước và sau vẫn là một
    che, t = np.zeros(n, bool), 2
    while t < n-1:
        cao = sang[t]-sang[t-1]
        if cao > 14:
            q = next((q for q in range(1, round(fps*.35)+2) if t+q < n and sang[t+q] < sang[t-1]+.35*max(cao, sang[t:t+q].max()-sang[t-1])), 0)
            if q and max(_tq(T[t-1], T[t+q]), _tq(T[max(0, t-2)], T[min(n-1, t+q+1)])) > .72: chop.append(t); che[t:t+q+1] = True; t += q
        t += 1
    # 1. hình trơn một màu: mờ đen, trắng, quét màu che kín
    i = 0; tron = []
    while i < n:
        if not phang[i] or che[i]: i += 1; continue
        j = i
        while j+1 < n and phang[j+1]: j += 1
        tron.append((i, j)); i = j+1
    for i, j in tron:
        c = T[(i+j)//2].reshape(-1, 3).mean(0); toi = sang[i:j+1].mean(); L = max(4, round(fps*1.2))
        def ria(p, buoc):      # đi ngược ra tới khi hình thôi đổi: chỗ bắt đầu mờ
            F = T[p].astype(np.float32); q = p; cu = 0.
            while 0 <= q+buoc < n and abs(q+buoc-p) <= L:
                x = _khac(T[q+buoc], F)
                if x < cu+max(.35, .012*x): break
                cu = x; q += buoc
            return q
        a = ria(i, -1) if i else 0; b = ria(j, 1) if j < n-1 else n-1; che[max(0, a-1):b+2] = True
        mau = '#%02x%02x%02x' % tuple(int(round(v)) for v in c); tenmau = 'den' if toi < 28 else 'trang' if toi > 225 else 'mau'
        def nua(p, q):      # kiểu của một nửa: từ hình (p) tới màu trơn (q)
            if abs(q-p) < 3: return ('thang', '')
            u = soi_kieu(sl, *sorted((p, q))); return u[:2]
        k1 = nua(a, i) if i else None; k2 = nua(j, b) if j < n-1 else None; h = (k1 and k1[0] != 'thang' and k1) or (k2 and k2[0] != 'thang' and k2) or (k1 or k2 or ('hoa', ''))
        kieu = 'tron' if h[0] == 'tron' else 'soc' if h[0] in ('quet', 'day', 'de', 'keo') and tenmau == 'mau' else tenmau
        if kieu == 'mau': kieu = 'soc' if h[0] != 'hoa' else 'den' if toi < 128 else 'trang'
        g = dict(kieu=kieu, huong=h[1], mau=mau, dau=a, cuoi=b, tin=.95)
        if i == 0: ra.append(dict(g, khung=0, mo=True)) if j < n-1 else None
        elif j == n-1: ra.append(dict(g, khung=n, ket=True))
        elif j-i < (.25*fps if tenmau != 'den' else 3) and (tenmau != 'den' or (i-a < 3 and b-j < 3)) and _tq(T[a], T[b]) > .8: chop.append((i+j)//2)      # chớp, hoặc vài khung đen lẻ do lỗi
        elif (j-i+1)/fps > 1: ra += [dict(g, khung=i, cuoi=i, tin=.9), dict(g, khung=j+1, dau=j, tin=.9)]; ra[-2]['trong'] = True
        else: ra.append(dict(g, khung=(i+j+1)//2 if j > i else i if abs(sang[max(0, i-1)]-sang[i]) > abs(sang[j+1]-sang[j]) else j+1))
    # 2. cắt thẳng: tương quan tụt hẳn ở đúng một khung
    ung = np.flatnonzero(((r > .33) & (r > 2.2*nen+.1) & (doi > .3)) | ((r > .1) & (r > 5*nen+.03) & (doi > .42)) | ((r > .75) & (r > 1.35*nen+.15)) | ((do[:, 5] > 40) & (r > .25) & (r > 2*nen+.05)))
    for t in ung:
        if che[t] or t < 1: continue
        if any(r[u] > r[t] for u in range(max(1, t-2), min(n, t+3)) if u != t and u in ung and not che[u]): continue
        # chớp sáng, khung lỗi: hình trước và sau vài khung vẫn là một
        giong = False
        for q in range(1, max(3, round(fps*.3))+1):
            if t+q < n and t >= 2 and r[t:t+q+1].max() > .1 and _tq(T[t-1], T[t+q]) > max(.8, 1-.35*r[t]) and _khac(T[t-1], T[t+q]) < .5*max(1., _khac(T[t-1], T[t])): giong = True; break
        if giong:
            if sang[t:t+q].max() > sang[t-1]+12 and not (chop and t-chop[-1] < .15*fps): chop.append(int(t))
            continue
        if chop and t-chop[-1] <= max(2, .3*fps) and _tq(T[max(0, chop[-1]-1)], T[min(n-1, t+1)]) > .8: continue
        if max(r[t-1], r[min(n-1, t+1)]) > .2*r[t] and _dang_phong(T, int(t)): continue      # khớp kém liền mấy khung chứ không đơn độc một khung: máy phóng nhanh
        ra.append(dict(khung=int(t), kieu='cat', huong='', dau=int(t)-1, cuoi=int(t), tin=round(float(min(1, .5+r[t]-nen[t])), 2)))
    # cắt giữa hai cú cùng người cùng nền, chỉ khác cỡ: dời hay phóng cũng khớp, nhưng cả hình nhảy đúng một khung giữa hai quãng êm thì không máy nào đi được thế
    K = np.zeros(n, np.float32)
    for g in range(1, n, 2048): e = min(n, g+2048); U = T[g-1:e].reshape(e-g+1, -1).astype(np.int16); K[g:e] = np.abs(U[1:]-U[:-1]).mean(1)
    for t in np.flatnonzero(K > 15):
        if t < 5 or t > n-6 or che[t-1:t+2].any() or any(abs(c['khung']-t) < 4 for c in ra) or K[t] < 5*max(K[t-4:t].max(), K[t+1:t+5].max()) or max(_tq(T[t-1], T[t]), _tq(T[t-1], T[t+2])) > .7: continue
        ra.append(dict(khung=int(t), kieu='cat', huong='', dau=int(t)-1, cuoi=int(t), tin=.85))
    # phim đổi kiểu quét, đổi tốc độ khung: chỗ cắt bị trộn vào đúng một khung, độ tụt chia đôi cho hai khung nên bước trên bỏ sót
    for t in np.flatnonzero((doi[1:-1] > .3) & (doi[2:] > .3))+1:
        if che[t] or che[t+1] or t < 2 or t > n-3 or any(abs(c['khung']-t) < 4 for c in ra): continue
        d = _khac(T[t-1], T[t+1])
        if d < 12 or np.abs(T[t].astype(np.float32)-(T[t-1].astype(np.float32)+T[t+1])/2).mean() > .4*d or _tq(T[t-1], T[t+1]) > .5: continue
        W = max(3, round(.2*fps)); ben = sorted(_khac(T[i-1], T[i+1]) for i in [*range(max(1, t-W-2), t-1), *range(t+3, min(n-1, t+W+3))])
        if len(ben) < 4 or d < 1.5*ben[-2]: continue      # hai bên phải êm hơn hẳn: hòa mờ nhanh, người vung tay thì không
        ra.append(dict(khung=int(t)+1, kieu='cat', huong='', dau=int(t)-1, cuoi=int(t)+1, tin=.8))
    # 3. chuyển từ từ: so hai đầu cửa sổ nhiều cỡ
    cung = sorted(c['khung'] for c in ra); ung = []
    for giay in (.25, .5, 1., 1.6, 2.4):
        L = max(4, 2*round(giay*fps/2))
        if n <= L+2: continue
        for g in range(0, n-L, 2048):
            U = T[g:min(n, g+2048+L)].reshape(-1, T[0].size).astype(np.float32); m = len(U)-L
            if m <= 0: continue
            d = np.abs(U[L:]-U[:-L]).mean(1); e = np.abs(U[L//2:L//2+m]-(U[L:]+U[:-L])/2).mean(1)
            ung += [(g+int(i), L, float(d[i]), float(e[i])) for i in np.flatnonzero(d > 9)]
    diem = {}; nua = {}
    for a, L, d, e in ung: nua.setdefault(L, {})[a] = d
    for L, q in nua.items():
        for a, d in q.items():      # đỉnh cục bộ của độ khác nhau, và phải khác hơn hẳn lúc bình thường
            lan = [q.get(a+i, 0) for i in range(-max(2, L//4), max(2, L//4)+1)]
            if d < max(lan): continue
            ngoai = np.median([_khac(T[max(0, a-L)], T[a]), _khac(T[min(n-1, a+L)], T[min(n-1, a+2*L)])]) if a >= L//2 and a+1.5*L < n else 0
            if d > (.75 if L >= .45*fps else 1.1)*ngoai+3: diem[a, L] = d/(4+ngoai)
    # đẩy hình: một quãng ngắn cả hình cùng trượt nhanh, hai bên thì không
    nhanh = np.hypot(P[:, 0], P[:, 1]) > max(.03, .8/fps); i = 0
    while i < n:
        j = i
        while j < n and nhanh[j]: j += 1
        if .12*fps <= j-i <= 1.6*fps and i > 0: diem[i-1, min(n-1, j)-i+1] = 1e3
        i = max(j, i+1)
    nhan = []
    for (a, L), _ in sorted(diem.items(), key=lambda x: -x[1]):
        b = min(n-1, a+L)
        if che[a:b+1].any() or any(a < c <= b for c in cung) or any(a < x['cuoi'] and b > x['dau'] for x in nhan): continue
        u = _xet_dan(sl, a, b)
        if u: nhan.append(u)
    # vòng tròn, dải màu của app có lúc dừng một nhịp rồi mới che kín: nửa đầu ấy thuộc về chỗ che màu kế bên
    for c in ra:
        if 'mau' not in c: continue
        for x in list(nhan):
            if x['loai'] != 'hoa' and (0 <= c['dau']-x['dau'] < 1.2*fps or 0 <= x['cuoi']-c['cuoi'] < 1.2*fps) and (c['kieu'] == x['kieu'] or c.get('mo') or c.get('ket')): nhan.remove(x); c['dau'], c['cuoi'] = min(c['dau'], x['dau']), max(c['cuoi'], x['cuoi'])
    ra += nhan
    # 4. lia nhanh: chỗ cắt nằm giữa những khung nhòe đang trượt mạnh
    ra.sort(key=lambda c: c['khung']); W = max(1, round(.35*fps)); net = do[:, 3]+do[:, 4]
    toc = np.hypot(P[:, 0], P[:, 1])*(do[:, 0] > .45)
    for i, c in enumerate(ra):
        if c['kieu'] != 'cat': continue
        t = c['khung']; tr = ra[i-1]['khung'] if i else 0; s = ra[i+1]['khung'] if i+1 < len(ra) else n; u0, u1 = max(tr+1, t-W), min(s, t+W)
        x = np.r_[P[u0:t, :2]*(do[u0:t, :1] > .45), P[t+1:u1, :2]*(do[t+1:u1, :1] > .45)]
        if len(x) < 3: continue
        yen = np.median(np.r_[net[max(tr, t-3*W):u0], net[u1:min(s, t+3*W)]]) if (u0-max(tr, t-3*W))+(min(s, t+3*W)-u1) > 2 else np.median(net[tr:s])
        nhoe = min(net[max(tr, t-2):t+2])/max(.1, yen); g = [np.hypot(*P[v, :2]) if do[v, 0] > .45 else 0 for v in (t-1, t-2, t+1, t+2) if tr < v < s]
        if (nhoe < .5 and max(g, default=0) > .05) or (sum(q > .12 for q in g) >= 2 and nhoe < .8):
            v = x[np.argsort(-np.hypot(x[:, 0], x[:, 1]))[:3]].sum(0); c.update(kieu='lia', huong=('trai' if v[0] < 0 else 'phai') if abs(v[0]) > abs(v[1]) else ('len' if v[1] < 0 else 'xuong'))
            d0 = t
            while d0-1 > u0 and toc[d0-1] > .03: d0 -= 1
            c1 = t
            while c1+1 < u1 and toc[c1+1] > .03: c1 += 1
            c['dau'], c['cuoi'] = d0-1, c1
    # hai chỗ cắt quá sát: giữ chỗ chắc hơn
    gon = []
    for c in ra:
        if gon and c['khung']-gon[-1]['khung'] < max(2, .09*fps) and not c.get('ket') and not gon[-1].get('trong') and not gon[-1].get('mo'):
            if c['tin'] > gon[-1]['tin']: gon[-1] = c
            continue
        gon.append(c)
    return gon, sorted(set(chop))


def _xet_dan(sl, a, b):
    """Cửa sổ [a, b] có phải một lần chuyển cảnh từ từ không."""
    if b-a < 3: return None
    T = sl.T
    if _tq(T[a], T[b]) > .86 and _khac(T[a], T[b]) < 25: return None
    x = soi_kieu(sl, a, b, 9, 5)      # soi thô trước cho nhanh
    if x[3] > .85*x[4]+.03 or (x[0] != 'day' and _cung_canh(sl, a, b)): return None
    return _xet_ky(sl, a, b, True) or _xet_ky(sl, a, b, False)


def _xet_ky(sl, a, b, noi):
    """Soi kỹ một cửa sổ. noi: thử nới hai đầu trước; máy đang đi thì nới có khi lại lạc, nên _xet_dan thử cả không nới."""
    T, P, do, n, fps = sl.T, sl.P, sl.do, sl.n, sl.fps; kieu, huong, s, sai, cat = soi_kieu(sl, a, b)
    # nới hai đầu tới khi hình đứng: cửa sổ có thể chỉ ôm một phần
    for _ in range(3 if noi else 0):
        L = b-a; a2, b2 = max(0, a-max(1, L//4)), min(n-1, b+max(1, L//4)); u = soi_kieu(sl, a2, b2)
        if u[0] == kieu and u[1] == huong and u[3] <= sai*1.05+.01 and _khac(T[a2], T[b2]) > 1.04*_khac(T[a], T[b]): a, b = a2, b2; kieu, huong, s, sai, cat = u
        else: break
    chon = lambda a, b: (lambda G: G[np.linspace(0, len(G)-1, 16).round().astype(int)] if len(G) > 16 else G)(np.arange(a+1, b)); G = chon(a, b)
    # rồi co lại sát quãng đang chuyển: phần đứng hai đầu chỉ thêm sai số vì hình trong cú vẫn cử động
    a2, b2 = int(max(G[s < .05], default=a)), int(min(G[s > .95], default=b))
    if kieu != 'day' and b2-a2 >= 4 and b2-a2 < .85*(b-a):
        u = soi_kieu(sl, a2, b2)
        if u[:2] == (kieu, huong): a, b, G = a2, b2, chon(a2, b2); kieu, huong, s, sai, cat = u
    giua = (s > .08) & (s < .92)
    on = lambda a, b: min(.13, .4*_dong_ngoai(sl, a, b, 2)/(_khac(T[a], T[b])+1e-6)); o = on(a, b)      # máy rung, người cử động làm mọi kiểu đều sai thêm chừng này
    if giua.sum() < 2 or sai-o > max(.3, .4*cat) or sai-o > .68*(cat-o)+.02: return None
    lui = float(np.maximum(0, -np.diff(s)).sum())
    if lui > .25: return None
    # máy lia, tiến trong một cú cũng làm hình đổi dần: nếu dời khung a theo chuyển động đo được mà ra khung b thì không phải chuyển cảnh
    if kieu != 'day' and _cung_canh(sl, a, b): return None
    q = P[a+1:b+1]; ok = do[a+1:b+1, 0]; x, y, ph = q[:, 0].sum(), q[:, 1].sum(), q[:, 2].sum(); dai = math.hypot(x, y)
    if kieu in ('day', 'de', 'keo'):
        day = abs(x)/2 if huong in ('trai', 'phai') else abs(y)/2*(max(sl.w, sl.h)/min(sl.w, sl.h) if sl.w > sl.h else 1)
        day /= max(.3, (s[-1]-s[0])*(b-a)/max(1, G[-1]-G[0]))      # đẩy thật thì đi đúng một khung hình
        vao = math.hypot(x, y)/(b-a); ra = max(math.hypot(*_nhip(sl, a, -4)[:2]), math.hypot(*_nhip(sl, b, 4)[:2]))      # và hai bên thì đứng, không phải máy đang lia đều
        if kieu == 'day' and ok.min() > .93 and (not .8 < day < 1.25 or ra > .5*vao or sai > .55*cat or a < 4 or b+4 >= n): return None
        if (b-a)/fps > 1.6: return None
    if kieu != 'hoa':      # người chạy ngang qua cũng giống quét: quét thật thì gần như cả hình đổi, và hai bên hình đứng hơn hẳn
        ngoai = _dong_ngoai(sl, a, b, max(2, (b-a)//2))
        if (np.abs(T[a].astype(np.float32)-T[b]).mean(2) > 8).mean() < .55 or (kieu != 'day' and ngoai > .55*_khac(T[a], T[b])): return None
    if kieu in ('hoa', 'quet', 'tron') and sai > .42*cat:
        if ok.min() > .9 and (dai > .35 or abs(ph) > .3) and _cung_canh(sl, a, b) is None: return None      # cả hình trôi đều, khớp tốt suốt: máy đang đi
    if kieu == 'hoa':
        # hòa thật thì nhịp đổi nhanh hơn hẳn hai bên, sau khi đã trừ máy đi
        k = max(3, (b-a)//2)
        if sai-o > .19 or (sai-o > .55*(cat-o) and _khac(T[a], T[b])/(b-a) < 1.6*_dong_ngoai(sl, a, b, k)/k): return None
        if _tq(T[a], T[b]) > .7: return None
    i = np.interp(.5, np.maximum.accumulate(s)+np.arange(len(s))*1e-6, G); t0, t1 = (np.interp(v, np.maximum.accumulate(s)+np.arange(len(s))*1e-6, G) for v in (.12, .88)); dai = max(2., (t1-t0)/.76)
    a, b = int(max(0, round(i-dai/2))), int(min(n-1, round(i+dai/2)))
    if b-a < 3: return None      # gói trong hai khung thì là giật hay cắt, không phải chuyển từ từ
    # soi lại trên đúng quãng chuyển: chuyển thật thì càng khớp, trùng hợp thì lộ ra
    u = soi_kieu(sl, a, b); o = on(a, b)
    if u[3]-o > .62*(u[4]-o)+.01 or np.ptp(u[2]) < .5: return None
    kieu, huong, sai, cat = u[0], u[1], u[3], u[4]
    if kieu in ('quet', 'tron', 'de', 'keo') and sai > .5*cat and do[a+1:b+1, 0].min() > .93 and np.hypot(*P[a+1:b+1, :2].sum(0)) > .2: return None      # dấu lấn mờ nhạt, cả hình cùng dời đi và khớp từng khung: người quay đầu sát máy, máy lia nhanh
    ten = {'hoa': 'hoa', 'quet': 'quet', 'tron': 'tron', 'day': 'lia', 'de': 'quet', 'keo': 'quet'}[kieu]
    return dict(khung=int(math.ceil(i-1e-3)), kieu=ten, huong=huong, dau=a, cuoi=b, tin=round(max(.3, 1-sai/max(.05, cat)), 2), loai=kieu)


# ───────────────────────── máy quay trong một cú ─────────────────────────
def may_cua_cu(sl, a, b):
    """Máy đi thế nào từ khung a tới khung b (không tính b). dx, dy: máy lia bao nhiêu bề ngang, bề cao hình (phải, lên là dương);
    zoom: cuối cú phóng to gấp mấy lần đầu cú; xoay: hình xoay bao nhiêu độ theo chiều kim đồng hồ."""
    fps = sl.fps; P = np.array(sl.P[a+1:b, :4], float); ok = sl.do[a+1:b, 0]; L = max(sl.w, sl.h); T = max(1, b-a)/fps
    if len(P) < 3: return dict(kieu='dung_yen', dx=0., dy=0., zoom=1., xoay=0., rung=0., tin=0.)
    P[(ok < .5) | ~np.isfinite(P).all(1)] = 0; kx, ky = L/2/sl.w, L/2/sl.h
    D = np.c_[-P[:, 0]*kx, P[:, 1]*ky, np.log1p(np.clip(P[:, 2], -.5, 1)), np.degrees(P[:, 3])]; duong = np.r_[np.zeros((1, 4)), D.cumsum(0)]; deu = duong-np.linspace(0, 1, len(duong))[:, None]*duong[-1]
    from scipy.ndimage import uniform_filter1d
    m = max(3, round(.4*fps))|1; muot = uniform_filter1d(uniform_filter1d(deu, m, axis=0, mode='nearest'), m, axis=0, mode='nearest'); du = deu-muot; le = m//2 if len(du) > 3*m else 0; du = du[le:len(du)-le or None]
    rung = float(np.sqrt((du[:, 0]**2+(du[:, 1]*sl.h/sl.w)**2).mean())); dao = np.diff(du[:, :2], axis=0); hay = float((np.sign(dao[1:])*np.sign(dao[:-1]) < 0).mean()) if len(dao) > 4 else 0
    dx, dy, z, x = duong[-1]; q = dict(dx=round(float(dx), 4), dy=round(float(dy), 4), zoom=round(math.exp(float(z)), 4), xoay=round(float(x), 2), rung=round(rung, 4), tin=round(float(np.clip((np.median(ok)-.5)*2, 0, 1)), 2))
    nang = {'lia': max(abs(dx)*sl.w, abs(dy)*sl.h)/L, 'phong': abs(z)*.5, 'xoay': abs(x)/57.3*.6}; k = max(nang, key=nang.get)
    rung_that = rung > .0035 and hay > .12
    if nang[k] < max(.012, .006*T, 4*rung if rung_that and k == 'lia' else 0):
        q['kieu'] = 'rung' if rung_that else 'dung_yen'
    elif k == 'lia': q['kieu'] = 'lia'; q['huong'] = ('phai' if dx > 0 else 'trai') if abs(dx)*sl.w >= abs(dy)*sl.h else ('len' if dy > 0 else 'xuong')
    elif k == 'phong': q['kieu'] = 'tien' if z > 0 else 'lui'
    else: q['kieu'] = 'xoay'; q['huong'] = 'thuan' if x > 0 else 'nguoc'
    kem = [t for t, v in nang.items() if t != k and v > max(.02, .4*nang[k])]
    if kem and q['kieu'] not in ('dung_yen', 'rung'): q['kem'] = [{'phong': 'tien' if z > 0 else 'lui'}.get(t, t) for t in kem]
    if rung_that: q['may_rung'] = True
    return q


# ───────────────────────── màu ─────────────────────────
def mau_cua_cu(T, k=5):
    """Bảng màu chính của cú, màu nhiều đứng trước, kèm sáng tối, đậm nhạt, nóng lạnh."""
    X = T.reshape(-1, 3).astype(np.float32); X = X[np.random.default_rng(1).choice(len(X), min(len(X), 6000), False)]
    C = X[np.argsort(X.sum(1))[np.linspace(0, len(X)-1, k*2+1).astype(int)[1::2]]].copy()
    for _ in range(12):
        i = ((X[:, None]-C[None])**2).sum(2).argmin(1)
        for j in range(k):
            if (i == j).any(): C[j] = X[i == j].mean(0)
    dem = np.bincount(i, minlength=k); ds = []
    for j in np.argsort(-dem):
        if dem[j] >= .03*len(X) and all(np.abs(C[j]-c).max() > 16 for c in ds): ds.append(C[j])
    M = X.max(1); ba = float(np.where(M > 8, (M-X.min(1))/np.maximum(M, 1), 0).mean()); g = X.mean(0); am = float((g[0]-g[2])/(g.mean()+20)); Y = X @ np.array([.299, .587, .114])
    tong = ('ấm' if am > .12 else 'lạnh' if am < -.12 else 'trung tính')+', '+('tối' if Y.mean() < 70 else 'sáng' if Y.mean() > 160 else 'vừa')+', '+('rực' if ba > .5 else 'nhạt' if ba < .2 else 'màu vừa')
    return ['#%02x%02x%02x' % tuple(int(round(v)) for v in c) for c in ds], dict(sang=round(float(Y.mean())/255, 3), tuong_phan=round(float(Y.std())/255, 3), dam=round(ba, 3), am=round(am, 3), tong=tong)


# ───────────────────────── hình mẫu, chữ, mặt người ─────────────────────────
class HinhMau:
    """Đọc lại hình mẫu thưa đã ghi. Hình thứ i là khung nào: xem nhip_mau."""
    def __init__(s, tep, w, h):
        s.w, s.h, s.tep, s.con, s.i = w, h, tep, None, 0
    def lay(s, ds):
        """Lần lượt (i, hình rgb) cho các số i tăng dần; bỏ qua số quá phim."""
        ds = sorted(set(int(i) for i in ds if i >= 0)); can = set(ds)
        if not ds: return
        ff = tim_ffmpeg(); co = s.w*s.h*3; tu = 0
        c = subprocess.Popen([ff, '-v', 'error', '-nostdin', '-i', s.tep, '-map', '0:v:0', '-fps_mode', 'passthrough', '-pix_fmt', 'rgb24', '-f', 'rawvideo', 'pipe:1'], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, bufsize=co, **_an())
        try:
            for i in range(ds[-1]+1):
                b = c.stdout.read(co)
                if len(b) < co: return
                if i in can: yield i, np.frombuffer(b, np.uint8).reshape(s.h, s.w, 3)
        finally: c.kill(); c.stdout.close(); c.wait()


def tim_mo_hinh(ten):
    for g in (os.environ.get('NTV_MO_HINH'), os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'bo_chay', 'mo_hinh'), os.path.expanduser('~/.ntv/mo_hinh')):
        if g and os.path.isfile(os.path.join(g, ten)): return os.path.join(g, ten)
    return None


class DocChu:
    """Đọc chữ bằng rapidocr nếu máy có; không có thì tự dò vùng có nét chữ, để trống nội dung cho Claude nhìn ảnh mà đọc."""
    def __init__(s):
        s.o = None; s.vi_sao = ''
        try:
            if os.environ.get('NTV_KHONG_DOC_CHU'): raise RuntimeError('đang tắt')
            import logging; from rapidocr import RapidOCR; s.o = RapidOCR(params={'Det.limit_side_len': 512, 'Det.limit_type': 'max'}); logging.getLogger('RapidOCR').setLevel(logging.ERROR)
        except Exception as e: s.vi_sao = f'{type(e).__name__}: {e}'
    def do(s, im):
        """Chỗ có dòng chữ trong một hình: [(x0, y0, x1, y1)] 0..1."""
        h, w = im.shape[:2]
        if not s.o: return vung_chu(im)
        try: r = s.o(im[:, :, ::-1].copy(), use_det=True, use_cls=False, use_rec=False); ra = []
        except Exception as e: s.vi_sao = f'{type(e).__name__}: {e}'; return []
        for b in r.boxes if r.boxes is not None else []:
            b = np.asarray(b, float); o = (float(b[:, 0].min()/w), float(b[:, 1].min()/h), float(b[:, 0].max()/w), float(b[:, 1].max()/h))
            if (o[3]-o[1])*h > .013*max(w, h) and o[2]-o[0] > .015: ra.append(o)
        return ra
    def doc(s, manh):
        """Chữ trong mảnh hình đã cắt sát dòng: (chữ, độ tin)."""
        if not s.o: return '', .4
        try: x = s.o(manh[:, :, ::-1].copy(), use_det=False, use_cls=False, use_rec=True)
        except Exception as e: s.vi_sao = f'{type(e).__name__}: {e}'; return '', 0.
        return (x.txts[0].strip(), float(x.scores[0])) if x.txts else ('', 0.)


def vung_chu(im):
    """Vùng giống dòng chữ: nét đứng dày đặc, đều hàng, nằm ngang, chữ và nền tương phản mạnh."""
    from scipy import ndimage as nd
    h, w = im.shape[:2]; k = max(1, round(max(w, h)/480)); Y = im[::k, ::k].astype(np.float32) @ np.array([.299, .587, .114], np.float32); H, W = Y.shape
    gx = np.abs(nd.sobel(Y, 1))/4; m = gx > 38; day = nd.uniform_filter(m.astype(np.float32), (5, 13)); v = nd.binary_closing(day > .22, np.ones((3, 9))); nhan, n = nd.label(v); ra = []
    for i, o in enumerate(nd.find_objects(nhan)):
        if o[1].stop-o[1].start < .06*W: continue
        # gọt cho sát dòng chữ: nền lộn xộn hay dính thêm vào trên dưới, hai bên
        q = (nhan[o] == i+1)*day[o]; hang = q.mean(1); giu = np.flatnonzero(nd.label(hang > .5*hang.max())[0] == nd.label(hang > .5*hang.max())[0][hang.argmax()]); y0 = max(0, giu[0]-1); y1 = giu[-1]+2; cot = q[y0:y1].mean(0) > .15
        if not cot.any(): continue
        cot = np.flatnonzero(cot); o = (slice(o[0].start+y0, min(o[0].stop, o[0].start+y1)), slice(o[1].start+cot[0], o[1].start+cot[-1]+1)); a, b = o[0].stop-o[0].start, o[1].stop-o[1].start
        if not (.02*max(H, W) < a < .16*max(H, W) and b > 2.2*a and b > .06*W): continue
        z = nhan[o] == i+1
        if z.mean() < .55: continue
        t = Y[o]; s = m[o]; doi = np.diff(s.astype(np.int8), axis=1) > 0; so_net = doi.sum(1).max()
        lo, hi = np.percentile(t[z], (8, 92))
        if hi-lo < 120 or so_net < 5 or (hi < 185 and lo > 40): continue
        sg, td = (t > hi-22)[z].mean(), (t < lo+22)[z].mean()      # chữ chèn: hai màu tách bạch, ít khoảng lưng chừng
        if sg < .16 or td < .12 or sg+td < .5: continue
        ra.append((max(0, o[1].start-1)/W, max(0, o[0].start-1)/H, min(W, o[1].stop+1)/W, min(H, o[0].stop+1)/H))
    return ra


def _iou(a, b):
    x = max(0, min(a[2], b[2])-max(a[0], b[0]))*max(0, min(a[3], b[3])-max(a[1], b[1])); return x/max(1e-9, (a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-x)


def giong_chu(a, b):
    import difflib
    g = lambda s: re.sub(r'\W+', '', s.lower()); a, b = g(a), g(b)
    return 1. if a == b else difflib.SequenceMatcher(None, a, b).ratio()


def _mieng(im, o):
    """Mảnh hình ở vùng chữ, thu về 24 x 120 và chuẩn hóa, để biết hai lần nhìn có phải cùng một dòng chữ không."""
    h, w = im.shape[:2]; y = np.linspace(o[1]*h, o[3]*h-1, 48).astype(int); x = np.linspace(o[0]*w, o[2]*w-1, 240).astype(int); a = im[np.ix_(np.clip(y, 0, h-1), np.clip(x, 0, w-1))].astype(np.float32).mean(2).reshape(24, 2, 120, 2).mean((1, 3)); return (a-a.mean())/(a.std()+1)


def _giong_mieng(a, b):
    """Hai mảnh chữ giống nhau tới đâu, cho phép khung dò lệch nhau vài điểm ảnh."""
    c = a[2:-2, 5:-5]; return max(float((c*b[2+y:22+y, 5+x:115+x]).mean()) for y in range(-2, 3) for x in range(-5, 6))


def _chu_trong_canh(sl, cu, vet):
    """Chữ là biển hiệu trong cảnh (trôi theo máy) hay chữ dán lên hình (đứng yên khi máy đi)?"""
    k, w, h = max(sl.w, sl.h)/2, sl.w, sl.h; goc = lambda o: np.array([complex((x-.5)*w/k, (y-.5)*h/k) for x, y in (o[:2], o[2:])]); theo = yen = may = 0.
    for c in cu:
        v = [x for x in vet if c['f0'] <= x[0] < c['f1']]
        if len(v) < 2: continue
        (a, p), (b, q) = v[0], v[-1]
        z, t = _don(sl, a, b); mong = goc(p)*z+t-goc(p); that = goc(q)-goc(p); theo += np.abs(that-mong).mean(); yen += np.abs(that).mean(); may += np.abs(goc(p)*z+t-goc(p)).mean()
    if len(vet) == 1:      # chỉ kịp thấy một lần: máy đang đi mà chữ thoáng qua ở nửa trên thì coi là biển hiệu
        f, o = vet[0]; q = np.hypot(sl.P[max(1, f-6):f+7, 0], sl.P[max(1, f-6):f+7, 1]); return bool((o[1]+o[3])/2 < .5 and (np.median(q) > .004 or np.median(np.abs(sl.P[max(1, f-6):f+7, 2])) > .004))
    return bool(yen > .03 and (theo < .7*yen or may > .02))      # nhà cửa ở xa gần khác nhau nên không trôi đúng bằng máy


def tim_chu(sl, cu, mau, dc, bao_phan=lambda p: None):
    """Chữ trên hình: mỗi dòng một mục, giờ hiện và tắt đúng tới khung nhờ lượng nét ở vùng chữ."""
    from scipy import ndimage as nd
    fps, n = sl.fps, sl.n; C = sl.canh; mg = nhip_mau(fps); gh, gw = C.shape[1:]
    # lúc nào phải đọc: đầu, cuối mỗi cú, giữa các cú cứ 1 giây, và sau mỗi lần nét ở vài ô đổi hẳn
    lay, buoc = set(), 1. if dc.o else .34      # dò bằng nét thì nhẹ nhưng hay hụt nên nhìn dày hơn
    for c in cu:
        a, b = c['f0']/fps+.05, c['f1']/fps-.05; lay |= {math.ceil(a*mg), math.floor(b*mg)}; lay |= {round(t*mg) for t in np.arange(a+buoc, b-.6*buoc, buoc)}
    b0 = max(1, round(.12*fps))
    for g in range(b0, n-b0, 4096):
        U = C[g-b0:min(n, g+4096+b0)].astype(np.int16); d = (np.abs(U[2*b0:]-U[:-2*b0]) > 14).sum((1, 2)); q = d > max(3, .006*gh*gw)
        q &= d > 2.5*nd.median_filter(d, 2*round(.5*fps)+1)      # máy đang đi thì nét ở đâu cũng đổi, chỉ lấy lúc đổi vọt
        for i in np.flatnonzero(q & (d >= np.r_[0, d[:-1]]) & (d > np.r_[d[1:], 0])): lay.add(math.ceil(((g+i)/fps+.15)*mg))
    lay = sorted(i for i in lay if 0 <= i < n/fps*mg); tran = max(400, int(n/fps*2.2))
    if len(lay) > tran: lay = [lay[int(i)] for i in np.linspace(0, len(lay)-1, tran)]
    ds, mo, truoc = [], [], None
    def dong(c):      # dòng chữ đã tắt: đọc một lần trên mảnh rõ nhất rồi bỏ mảnh cho nhẹ bộ nhớ
        if c['lan'] > 1 or c['oro'][3]-c['oro'][1] > .035: c['chu'], c['tin'] = dc.doc(c['manh'])
        c['o'] = c['oro']; del c['manh']
        if (c['tin'] > .6 and len(c['chu']) > 1) if dc.o else c['lan'] > 1: ds.append(c)      # dò bằng nét dễ nhầm: phải thấy ít nhất hai lần
    for k, (i, im) in enumerate(mau.lay(lay)):
        f = min(n-1, math.ceil(i/mg*fps-1e-6)); con = []
        for o in dc.do(im):
            mieng = _mieng(im, o); c = max((c for c in mo if _iou(c['o'], o) > .45 and _giong_mieng(mieng, c['mieng']) > .5 and not any(c is x for x in con)), key=lambda c: _iou(c['o'], o), default=None)
            if c: c['sau'] = f; c['lan'] += 1; c['vet'].append((f, o))
            else: c = dict(chu='', tin=0., vet=[(f, o)], dau=f, truoc=truoc, sau=f, lan=1, sau_mat=None, ro=-1)
            c['o'], c['mieng'] = o, mieng; con.append(c); h, w = im.shape[:2]; l = .1*(o[3]-o[1])*h; m = im[int(max(0, o[1]*h-l)):math.ceil(o[3]*h+l), int(max(0, o[0]*w-l)):math.ceil(o[2]*w+l)]
            ro = m.shape[0]*float(np.abs(np.diff(m[..., 1].astype(np.float32), axis=1)).mean())      # giữ lần nhìn to và nét nhất để đọc
            if ro > c['ro']: c.update(ro=ro, manh=m.copy(), i=i, oro=o)
        for c in mo:
            if not any(c is x for x in con): c['sau_mat'] = f; dong(c)
        mo = con; truoc = f; bao_phan(k/max(1, len(lay)))
    for c in mo: dong(c)
    ra = []
    for c in ds:
        x0, y0, x1, y1 = c['o']; o = np.s_[max(0, int(y0*gh)):max(int(y0*gh)+1, math.ceil(y1*gh)), max(0, int(x0*gw)):max(int(x0*gw)+1, math.ceil(x1*gw))]
        def mep(a, b, xuat):      # khung nét ở vùng chữ đổi mạnh nhất giữa hai lần đọc
            a, b = max(0, a), min(n-1, b)
            if b-a < 1: return b
            U = C[a:b+1][(slice(None), *o)].reshape(b-a+1, -1).astype(np.float32); V = sl.T[a:b+1][(slice(None), *o)].reshape(b-a+1, -1).astype(np.float32)
            mau_co = U[-1] if xuat else U[0]; gan = -np.abs(U-mau_co).mean(1)-.3*np.abs(V-(V[-1] if xuat else V[0])).mean(1)
            nhay = np.abs(np.diff(U, axis=0)).mean(1)+.5*np.abs(np.diff(V, axis=0)).mean(1)      # chữ hiện, tắt là đổi phắt trong một khung
            tot = [abs(gan[j:].mean()-gan[:j].mean())*(j*(len(gan)-j))**.25*(nhay[j-1]+.5) for j in range(1, len(gan))]; return a+1+int(np.argmax(tot))
        a = 0 if c['truoc'] is None else mep(c['truoc'], c['dau'], True); b = mep(c['sau'], c['sau_mat'], False) if c['sau_mat'] is not None else n
        c['f0'], c['f1'] = a, max(a+1, b); c['trong_canh'] = _chu_trong_canh(sl, cu, c['vet']); ra.append(c)
    # nối dòng bị đứt vì một lần đọc hụt
    ra.sort(key=lambda c: c['f0']); gon = []
    for c in ra:
        def noi(g):      # cùng chỗ, cùng mặt chữ: máy dò hụt một lần nhìn thì vẫn là một dòng
            m = _giong_mieng(c['mieng'], g['mieng']); k = (c['f0']-g['f1'])/fps; return 0 <= k <= 1.3 and _iou(g['o'], c['o']) > .5 and (m > .6 or (k <= .5 and c['chu'] and giong_chu(g['chu'], c['chu']) > .75))
        t = next((g for g in reversed(gon[-8:]) if noi(g)), None)
        if t: t['f1'] = c['f1']; t['lan'] += c['lan']; t['trong_canh'] |= c['trong_canh']; c['tin'] > t['tin'] and t.update(chu=c['chu'], tin=c['tin'], i=c['i'])
        else: gon.append(c)
    if not dc.o:      # hoa văn đứng yên trong cảnh (lưới, hàng rào) cũng giống chữ: chỉ hiện đúng từ lúc cắt tới lúc cắt trong cú máy yên thì bỏ
        moc = {c['f0'] for c in cu} | {n}; sat = lambda f: any(abs(f-m) <= 2 for m in moc)
        yen = lambda c: all(abs(m['dx'])+abs(m['dy'])+abs(math.log(m['zoom'])) < .04 for q in cu if min(q['f1'], c['f1'])-max(q['f0'], c['f0']) > 3 for m in [may_cua_cu(sl, q['s0'], q['s1'])])
        gon = [c for c in gon if not (sat(c['f0']) and sat(c['f1']) and yen(c))]
    return [c for c in gon if (c['f1']-c['f0'])/fps > .12]


def ghi_chu(c, dai):
    x0, y0, x1, y1 = c['o']; gx, gy = (x0+x1)/2, (y0+y1)/2; cao = y1-y0; lau = c['lau']
    cho = ('trên' if gy < .33 else 'dưới' if gy > .67 else 'giữa')+(' trái' if gx < .33 else ' phải' if gx > .67 else ' giữa' if not .33 <= gy <= .67 else '')
    kieu = 'logo' if lau > .6*dai and dai > 6 and (gx < .3 or gx > .7) and (gy < .25 or gy > .75) else 'phu_de' if gy > .62 and cao < .14 and .3 < gx < .7 else 'tieu_de' if cao > .085 else 'chu_nho' if cao < .035 else 'chu_dan'
    if c['trong_canh']: kieu = 'trong_canh'
    return dict(vi_tri=dict(x=round(x0, 3), y=round(y0, 3), rong=round(x1-x0, 3), cao=round(cao, 3), cho=cho), kieu=kieu)


class TimMat:
    """Đếm mặt người bằng YuNet (opencv) khi máy có đủ; không có thì để trống cỡ cảnh, số người."""
    def __init__(s, w, h):
        s.d = None; f = tim_mo_hinh('yunet.onnx')
        try:
            import cv2
            if f: s.k = min(1, 640/max(w, h)); s.co = (round(w*s.k), round(h*s.k)); s.cv = cv2; s.d = cv2.FaceDetectorYN.create(f, '', s.co, .85, .3, 200)
        except Exception: s.d = None
    def tim(s, im):
        a = s.cv.resize(im[:, :, ::-1].copy(), s.co, interpolation=s.cv.INTER_AREA); r = s.d.detect(a)[1]
        return [] if r is None else [(float(b[2])/s.co[0], float(b[3])/s.co[1], float(b[14])) for b in r]


def co_canh(mat):
    """Cỡ cảnh theo bề cao khuôn mặt to nhất so với bề cao hình; tên như máy quay của app."""
    m = max(m[1] for m in mat); return 'dac_ta' if m > .5 else 'can' if m > .24 else 'trung' if m > .12 else 'toan' if m > .045 else 'dai_canh'


# ───────────────────────── gộp lại ─────────────────────────
def chia_cu(sl):
    ds, chop = tim_cat(sl); n, fps = sl.n, sl.fps; moc = [c for c in ds if 0 < c['khung'] < n and not c.get('mo') and not c.get('ket')]; cu = []
    dau = next((c for c in ds if c.get('mo')), None); ket = next((c for c in ds if c.get('ket')), None)
    for i in range(len(moc)+1):
        v = moc[i-1] if i else dau; r = moc[i] if i < len(moc) else ket; a = moc[i-1]['khung'] if i else 0; b = moc[i]['khung'] if i < len(moc) else n
        s0 = min(b-1, max(a, v['cuoi'])) if v else a; s1 = max(s0+1, min(b, r['dau']+1)) if r else b      # phần hình sạch, không dính chuyển cảnh
        cu.append(dict(f0=a, f1=b, s0=s0, s1=s1, vao=v, ra=r, trong=bool(r and r.get('trong')) or bool(v and v.get('trong') and False)))
    return cu, chop, dau, ket


def don_sot(ra):
    """Thư mục tạm của lượt trước bị tắt ngang để lại."""
    for t in os.listdir(ra):
        if re.fullmatch(r'ntv_(hinh|cham)_\w+', t) and time.time()-os.path.getmtime(os.path.join(ra, t)) > 3600: shutil.rmtree(os.path.join(ra, t), ignore_errors=True)


def mo_hinh_video(tep, ra, anh=True, chu=True, bao_=bao, dem_them=None, xem_so_lieu=None):
    """dem_them, xem_so_lieu: cover_cham.py móc vào để soi lỗi hoạt ảnh trong cùng một lượt đọc."""
    os.makedirs(ra, exist_ok=True)
    don_sot(ra)
    tam = tempfile.mkdtemp(prefix='ntv_hinh_', dir=ra); t0 = time.time(); sl = SoLieu(tam)
    try:
        truoc = [0.]
        def phan(p):
            if time.time()-truoc[0] > .5: truoc[0] = time.time(); bao_(buoc='doc_hinh', phan=round(p*.6, 3))
        bao_(buoc='doc_hinh', phan=0); sl = doc_so_lieu(tep, tam, anh or chu, phan, dem_them, sl); fps = sl.fps; giay = lambda f: round(f/fps+sl.dau, 3)
        bao_(buoc='tim_cu', phan=.62); cu, chop, dau, ket = chia_cu(sl); xem_so_lieu and xem_so_lieu(sl, cu, chop); ghi = sl.ghi; cm = cat_co(sl.tt['rong'], sl.tt['cao'], min(MAU_DAI, max(sl.tt['rong'], sl.tt['cao'])), 2); mau = HinhMau(sl.mau, *cm) if sl.mau else None
        ds = []
        for i, c in enumerate(cu):
            a, b, s0, s1 = c['f0'], c['f1'], c['s0'], c['s1']; m, tong = mau_cua_cu(np.array(sl.T[s0:s1:max(1, (s1-s0)//12)])); v = c['vao']
            d = dict(so=i+1, tu=giay(a), den=giay(b), khung_tu=a, khung_den=b, anh=[], co_canh=None, may=may_cua_cu(sl, s0, s1), chuyen=v['kieu'] if v else 'cat', mau=m, tong_mau=tong, chu=[], so_nguoi=None)
            if v and v['kieu'] != 'cat': d['chuyen_ct'] = dict(tu=giay(v['dau']), den=giay(v['cuoi']), dai=round((v['cuoi']-v['dau'])/fps, 3), huong=v['huong'], tin=v['tin'], **({'mau': v['mau']} if 'mau' in v else {}))
            if c['trong']: d['trong'] = True
            q = [giay(x) for x in chop if a <= x < b]
            if q: d['chop'] = q
            # lúc có hành động: phần hình đổi ngoài chuyển động của máy
            e = np.array(sl.lech[s0:s1]).reshape(s1-s0, -1).astype(np.float32).mean(1); k = max(1, round(.2*fps)); e = np.convolve(e, np.ones(k)/k, 'same') if len(e) > 2*k else e; d['dong'] = round(float(e.mean())/4, 2)
            t = [s0+min(2, (s1-s0)//4), (s0+s1)//2, max(s0, s1-1-min(2, (s1-s0)//4))]
            for _ in range(2 if (s1-s0)/fps > 2.2 else 0):
                g = e.copy()
                for u in t: g[max(0, u-s0-round(.6*fps)):max(0, u-s0+round(.6*fps))] = 0
                j = int(g.argmax())
                if g[j] > 1.35*np.median(e)+1.5: t.append(s0+j)
            c['anh'] = sorted(set(t)); ds.append(d)
        if mau and anh:
            from PIL import Image
            bao_(buoc='lay_anh', phan=.68); os.makedirs(os.path.join(ra, 'cu'), exist_ok=True); viec = {}; mg = nhip_mau(fps); so = lambda f: f/fps*mg
            for f in os.listdir(os.path.join(ra, 'cu')):
                if re.fullmatch(r'\d{2,4}(_\d+)?\.jpg|chu_\d+\.jpg', f): os.remove(os.path.join(ra, 'cu', f))      # ảnh của lần mổ trước
            for i, c in enumerate(cu):
                lo, hi = math.ceil(so(c['s0'])-1e-6), math.floor(so(c['s1']-1)+1e-6)      # chỉ lấy hình mẫu nằm gọn trong cú
                if hi < lo: lo = hi = min(max(0, round(so((c['s0']+c['s1'])/2))), int(so(sl.n-1)+1e-6)); ds[i]['anh_lech'] = True
                j = sorted({min(hi, max(lo, round(so(f)))) for f in c['anh']})
                for k, x in enumerate(j): viec.setdefault(x, []).append((i, f'cu/{i+1:02d}{f"_{k+1}" if k else ""}.jpg'))
            tm = TimMat(*cm); mat = {}
            for x, im in mau.lay(viec):
                for i, ten in viec[x]:
                    Image.fromarray(im).save(os.path.join(ra, *ten.split('/')), quality=88); ds[i]['anh'].append(ten); ds[i].setdefault('anh_giay', []).append(giay(math.ceil(x/mg*fps-1e-6)))
                    if tm.d: mat.setdefault(i, []).append(tm.tim(im))
            for i, m in mat.items():
                co = [x for x in m if x]; co = co if len(co) >= max(1, len(m)/2) else []; ds[i]['so_nguoi'] = max(len(x) for x in co) if co else None      # thấy ở một ảnh lẻ thì có thể nhầm
                if co: ds[i]['co_canh'] = co_canh(max(co, key=len))
            if tm.d and not all(d['co_canh'] for d in ds): ghi.append('cú nào không thấy rõ mặt người thì cỡ cảnh, số người để trống cho Claude xem ảnh mà điền')
            if not tm.d: ghi.append('chưa có bộ tìm mặt người nên cỡ cảnh, số người để trống cho Claude xem ảnh mà điền')
        if mau and chu:
            bao_(buoc='doc_chu', phan=.72); dc = DocChu(); truoc[0] = 0
            def phan2(p):
                if time.time()-truoc[0] > .5: truoc[0] = time.time(); bao_(buoc='doc_chu', phan=round(.72+p*.26, 3))
            tc = tim_chu(sl, cu, mau, dc, phan2); anhchu = {}
            for k, c in enumerate(tc):
                c['lau'] = (c['f1']-c['f0'])/fps; q = dict(tu=giay(c['f0']), den=giay(c['f1']), noi_dung=c['chu'], **ghi_chu(c, sl.n/fps), tin=round(c['tin'], 2))
                if anh: q['anh'] = f'cu/chu_{k+1}.jpg'; anhchu.setdefault(c['i'], []).append((c['o'], q['anh']))
                for d in ds:
                    if min(d['khung_den'], c['f1'])-max(d['khung_tu'], c['f0']) > .1*fps or (d['khung_tu'] <= c['f0'] and c['f1'] <= d['khung_den']): d['chu'].append(q)
            for x, im in mau.lay(anhchu):
                for (x0, y0, x1, y1), ten in anhchu[x]: h, w = im.shape[:2]; l = .3*(y1-y0)*h; Image.fromarray(im[int(max(0, y0*h-l)):math.ceil(y1*h+l), int(max(0, x0*w-l)):math.ceil(x1*w+l)]).save(os.path.join(ra, *ten.split('/')), quality=90)
            if dc.o and dc.vi_sao: ghi.append(f'bộ đọc chữ bị lỗi ở vài hình nên có thể sót chữ ({dc.vi_sao[:80]})')
            if not dc.o: ghi.append('chưa có bộ đọc chữ: mới biết chỗ và lúc có chữ, nội dung để Claude nhìn ảnh mà đọc')
            elif tc: ghi.append('chữ máy đọc có thể rơi dấu tiếng Việt, xem ảnh chữ kèm theo để sửa')
        kq = dict(rong=sl.tt['rong'], cao=sl.tt['cao'], fps=round(fps, 4), dai=round(sl.n/fps+sl.dau, 3), so_khung=sl.n, co_tieng=sl.tt['co_tieng'], cu=ds, ghi_chu=ghi, phien_ban=1)
        for ten, c in (('mo_dau', dau), ('ket', ket)):
            if c: kq[ten] = dict(kieu=c['kieu'], tu=giay(c['dau']), den=giay(c['cuoi']+1), mau=c.get('mau'))
        for t in ('hdr', 'xoay'):
            if sl.tt[t]: kq[t] = sl.tt[t]
        if sl.thay: kq['toc_do_thay_doi'] = True
        kq['giay_lam'] = round(time.time()-t0, 1); f = os.path.join(ra, 'hinh.json')
        with open(f+'.tam', 'w', encoding='utf-8') as g: json.dump(kq, g, ensure_ascii=False, indent=1, default=lambda x: x.item())
        os.replace(f+'.tam', f); return kq
    finally: sl.bo(); shutil.rmtree(tam, ignore_errors=True)


def main():
    for s in (sys.stdout, sys.stderr): hasattr(s, 'reconfigure') and s.reconfigure(encoding='utf-8', errors='replace')
    p = argparse.ArgumentParser(); p.add_argument('video'); p.add_argument('ra'); p.add_argument('--khong_anh', action='store_true'); p.add_argument('--khong_chu', action='store_true'); a = p.parse_args()
    try:
        k = mo_hinh_video(a.video, a.ra, not a.khong_anh, not a.khong_chu); bao(buoc='xong', phan=1, so_cu=len(k['cu']), dai=k['dai'], ghi_chu=k['ghi_chu'], tep='hinh.json')
    except LoiVideo as e: bao(loi=str(e)); return 1
    except OSError as e: bao(loi='Ổ đĩa đã đầy. Dọn bớt chỗ trống rồi làm lại.' if e.errno == 28 else f'Không đọc ghi được tệp: {e}'); return 1
    except MemoryError: bao(loi='Máy không đủ bộ nhớ để mổ video này.'); return 1
    except Exception as e:
        import traceback; traceback.print_exc(); bao(loi=f'Mổ hình bị lỗi: {type(e).__name__}: {e}'); return 1
    return 0


if __name__ == '__main__': sys.exit(main())
