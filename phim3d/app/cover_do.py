"""Đo một video đã được app đổi về mp4 24 hình mỗi giây: chỗ cắt, máy chuyển động, tông màu, âm lượng, nhịp nhạc.

    python cover_do.py <ffmpeg> <xem.mp4> <tieng.wav hoặc -> <ra.json>

Chỉ dùng numpy, scipy đã có trong bộ dựng hình. Không đọc thẳng tệp người dùng gửi: app đổi sang mp4 sạch trước.
Mốc giây luôn là số khung chia 24, để so được với phim app vẽ ra.
"""
import json, math, os, subprocess, sys, wave
import numpy as np
from scipy.ndimage import uniform_filter1d

FPS, R, C = 24, 96, 54          # cỡ nhỏ để tìm chỗ cắt
RD, CD = 192, 108               # cỡ vừa để đo máy chuyển động
bao = lambda **k: print('@@COVER ' + json.dumps(k, ensure_ascii=False), flush=True)


def doc_khung(ffmpeg, tep, rong, cao, mau):
    """Lần lượt từng khung (cao, rong[, 3]) uint8. Ép về đúng cỡ, không giữ tỉ lệ: chỉ để đo."""
    p = subprocess.Popen([ffmpeg, '-v', 'error', '-nostdin', '-protocol_whitelist', 'file', '-i', tep, '-an', '-vf', f'scale={rong}:{cao}:flags=area', '-pix_fmt', mau, '-f', 'rawvideo', '-'], stdout=subprocess.PIPE, stdin=subprocess.DEVNULL)
    n = rong*cao*(3 if mau == 'rgb24' else 1)
    try:
        while True:
            b = p.stdout.read(n)
            if len(b) < n: break
            yield np.frombuffer(b, np.uint8).reshape((cao, rong, 3) if mau == 'rgb24' else (cao, rong))
    finally: p.stdout.close(); p.wait()


# ---------------------------------------------------------------- chỗ cắt
def _bieu_do(k):
    """Biểu đồ màu 8x4x4 theo độ sáng và hai trục màu, chia bốn góc hình."""
    x = k.astype(np.int32); y = (x[..., 0]*77+x[..., 1]*150+x[..., 2]*29) >> 8
    u, v = np.clip((x[..., 2]-y)//2+128, 0, 255), np.clip((x[..., 0]-y)//2+128, 0, 255); o = (y >> 5)*16+(u >> 6)*4+(v >> 6)
    h, w = o.shape; ra = [np.bincount(o[a:a+h//2, b:b+w//2].ravel(), minlength=128) for a in (0, h//2) for b in (0, w//2)]
    return np.concatenate(ra).astype(np.float32)/(h*w)


def _giua_hoa(X, a, b, dau, cuoi):
    """Cửa sổ khớp có thể nằm lệch: nới ra hai bên trong phạm vi cú, tìm chỗ hai hình trộn đều nhau. Trả về (khung giữa, số khung trộn)."""
    giua, dai = (a+b)//2, b-a
    for noi in (8, 4, 2):
        p, q = max(dau, giua-dai//2-noi), min(cuoi, giua+dai//2+noi); D = X[q]-X[p]; m = float((D*D).mean())+1e-9
        W = np.array([float(((X[t]-X[p])*D).mean())/m for t in range(p, q+1)]); v = np.abs(np.diff(W)); to = np.flatnonzero(v > v.max()*.4)       # quãng đang trộn: hình đổi nhanh và đều
        giua, dai = p+int(round((to[0]+to[-1]+1)/2)), int(to[-1]-to[0]+1)
    return giua, dai


class _Thuc:
    """Hình nhỏ dạng số thực 0..1, mỗi khung một hàng; đổi lúc cần để video hàng giờ không nằm hết trong bộ nhớ."""
    def __init__(s, nho): s.n = nho
    def __getitem__(s, i):
        a = s.n[i]; x = np.asarray(a[..., ::2, ::2, :], np.float32)/255; return x.reshape(-1) if a.ndim == 3 else x.reshape(len(a), -1)


def tim_cat(nho):
    """nho: (n, cao, rong, 3) uint8. Trả về [(khung bắt đầu cú mới, 'cat' hoặc 'hoa', số khung chuyển)]."""
    n = len(nho)
    if n < 6: return []
    H = np.stack([_bieu_do(k) for k in nho]); X = _Thuc(nho)
    kc = lambda a, b: float(np.abs(H[a]-H[b]).sum()/2)*.6+min(1., float(np.abs(X[a]-X[b]).mean())*4)*.4
    d = np.array([0.]+[kc(i-1, i) for i in range(1, n)])
    cat = []
    for i in range(1, n):
        a, b = max(1, i-8), min(n, i+9); quanh = np.r_[d[a:i], d[i+1:b]]; nen = float(np.median(quanh)) if len(quanh) else 0.
        ke = float(np.sort(quanh)[-2]) if len(quanh) > 2 else 0.          # một cú cắt khác ở gần không được che cú này
        if d[i] < .16 or d[i] < nen*3+.08 or d[i] < ke*1.35: continue
        # Chớp sáng, vật lướt qua ống kính: vài khung sau hình trở lại như cũ thì không phải cắt.
        if any(kc(i-1, j) < d[i]*.35 for j in range(i+1, min(n, i+7))) or any(kc(i, j) < d[i]*.35 for j in range(max(0, i-6), i-1)): continue
        if cat and i-cat[-1][0] < 4:
            if d[i] > d[cat[-1][0]]: cat[-1] = (i, 'cat', 0)
            continue
        cat.append((i, 'cat', 0))
    # Hòa mờ: hai đầu khác hẳn nhau, mọi khung giữa đúng bằng phép trộn hai đầu, và từng bước nhỏ.
    moc = [0]+[c[0] for c in cat]+[n]; hoa = []
    for L in (8, 12, 18, 24, 36, 48):
        for i in range(L//2, n-L//2, 2):
            a, b = i-L//2, i+L//2
            if any(a < m <= b for m in moc[1:-1]) or any(abs(i-h[0]) < (L+h[2])//2+6 for h in hoa): continue
            D = X[b]-X[a]; m2 = float((D*D).mean())
            if m2 < .012 or kc(a, b) < .28: continue
            tot = True; w = []
            for t in (.25, .5, .75):
                G = X[a+int(round(L*t))]-X[a]; k = float((G*D).mean())/m2; w.append(k)
                if float(((G-k*D)**2).mean()) > .035*m2+4e-5: tot = False; break
            if tot and .02 < w[0] < w[1]-.08 < w[2]-.16 and w[2] < .99:
                giua, dai = _giua_hoa(X, a, b, max(m for m in moc if m <= a), min(m for m in moc if m >= b)-1); hoa.append((giua, 'hoa', dai))
    return sorted(cat+hoa)


# ---------------------------------------------------------------- máy chuyển động
_wy, _wx = np.hanning(36), np.hanning(48); CUA = np.outer(_wy, _wx)


def _dich(a, b):
    """Độ dịch (x, y) của mảnh hình từ a sang b, tính tới phần lẻ của điểm ảnh; kèm độ tin."""
    A, B = np.fft.rfft2((a-a.mean())*CUA), np.fft.rfft2((b-b.mean())*CUA); P = B*np.conj(A); c = np.fft.irfft2(P/(np.abs(P)+1e-3*np.abs(P).max()+1e-9), a.shape)
    y, x = np.unravel_index(int(c.argmax()), c.shape); h, w = c.shape; dinh = c[y, x]
    le = lambda m, o, p: 0. if (m-2*o+p) == 0 else float(np.clip(.5*(m-p)/(m-2*o+p), -.5, .5))
    dy, dx = y+le(c[(y-1) % h, x], dinh, c[(y+1) % h, x]), x+le(c[y, (x-1) % w], dinh, c[y, (x+1) % w])
    return (dx-w if dx > w/2 else dx), (dy-h if dy > h/2 else dy), float(dinh)


def dong(a, b):
    """Cả hình dịch bao nhiêu từ a sang b: (ngang, dọc, phóng) theo phần của bề ngang hình; None khi hình trơn hoặc nhòe."""
    ds = []
    for y in range(0, CD-35, 36):
        for x in range(0, RD-47, 36):
            p, q = a[y:y+36, x:x+48], b[y:y+36, x:x+48]
            if p.std() < 5: continue
            dx, dy, tin = _dich(p, q)
            if tin > .06 and abs(dx) < 20 and abs(dy) < 15: ds.append((x+24-RD/2, y+18-CD/2, dx, dy))
    if len(ds) < 5: return None
    M = np.array(ds); giu = np.ones(len(M), bool); kq = None
    for _ in range(5):                                             # bỏ dần những mảnh đi khác số đông: nhân vật chạy trong hình
        m = M[giu]; x, y, dx, dy = m.T; A = np.r_[np.c_[np.ones_like(x), np.zeros_like(x), x], np.c_[np.zeros_like(y), np.ones_like(y), y]]
        kq = np.linalg.lstsq(A, np.r_[dx, dy], rcond=None)[0]; sai = np.hypot(M[:, 2]-kq[0]-kq[2]*M[:, 0], M[:, 3]-kq[1]-kq[2]*M[:, 1]); moi = sai <= max(.6, np.median(sai)*1.8)
        if moi.sum() < 5 or (moi == giu).all(): break
        giu = moi
    return float(kq[0]/RD), float(kq[1]/RD), float(kq[2])


def ten_may(m):
    """Một tên dễ hiểu cho chuyển động máy của cả cú, từ tốc độ mỗi giây."""
    if m is None: return 'không rõ'
    x, y, z, rung = m['ngang'], m['doc'], m['phong'], m['rung']
    ung = [(abs(x)/.07, 'lia sang phải' if x < 0 else 'lia sang trái'), (abs(y)/.05, 'ngẩng lên' if y > 0 else 'cúi xuống'), (abs(z)/.045, 'đẩy vào' if z > 0 else 'kéo ra')]
    to, ten = max(ung)
    if to >= 1: return ten
    return 'cầm tay' if rung > .004 else 'đứng yên'


def do_may(xam, a, b):
    """xam: hình xám cỡ vừa. Dấu theo hình: ngang dương là hình trôi sang phải, tức máy lia sang trái."""
    if b-a < 4: return None
    buoc = 2; ds = [dong(xam[i], xam[i+buoc]) for i in range(a+1, b-buoc-1, buoc)]; v = np.array([x for x in ds if x])
    if len(v) < 2 or len(v) < .3*len(ds): return None
    tb = np.median(v, 0)*FPS/buoc; rung = float(np.median(np.abs(np.diff(v[:, :2], axis=0)))) if len(v) > 3 else 0.
    return dict(ngang=round(float(tb[0]), 4), doc=round(float(tb[1]), 4), phong=round(float(tb[2]), 4), rung=round(rung, 5), tin=round(len(v)/len(ds), 2))


# ---------------------------------------------------------------- màu
def do_mau(k):
    """k: vài khung (n, cao, rong, 3). Độ sáng, tương phản, độ tươi, độ ấm (0..1, ấm từ -1 lạnh tới 1 ấm) và năm màu chính."""
    x = k.reshape(-1, 3).astype(np.float32)/255; y = x.dot(np.array([.299, .587, .114], np.float32)); M, m = x.max(1), x.min(1); tuoi = np.where(M > .06, (M-m)/np.maximum(M, 1e-3), 0)
    o = (x*7.999).astype(int); khoa = o[:, 0]*64+o[:, 1]*8+o[:, 2]; dem = np.bincount(khoa, minlength=512); chinh = []
    for c in np.argsort(-dem):
        if dem[c] < len(x)*.02 or len(chinh) == 5: break
        t = x[khoa == c].mean(0)
        if all(np.abs(t-q).sum() > .28 for q, _ in chinh): chinh.append((t, dem[c]/len(x)))
    am = float((x[:, 0]-x[:, 2]).mean())
    return dict(sang=round(float(y.mean()), 3), tuong_phan=round(float(np.percentile(y, 95)-np.percentile(y, 5)), 3), tuoi=round(float(tuoi.mean()), 3), am=round(max(-1., min(1., am*2)), 3),
                mau=['#%02x%02x%02x' % tuple(int(round(v*255)) for v in t) for t, _ in chinh])


# ---------------------------------------------------------------- tiếng
def doc_wav(tep, tu=0, giay=None):
    """Đoạn [tu, tu+giay) giây của tệp WAV, số thực."""
    with wave.open(tep, 'rb') as w:
        if w.getsampwidth() != 2: raise ValueError('cần WAV 16 bit')
        hz = w.getframerate(); w.setpos(min(w.getnframes(), int(tu*hz))); return np.frombuffer(w.readframes(w.getnframes() if giay is None else int(giay*hz)), '<i2').astype(np.float32).reshape(-1, w.getnchannels())/32768, hz


def do_to(a, hz):
    """Âm lượng (dB) mười lần mỗi giây."""
    n = hz//10; m = a.mean(1); k = len(m)//n
    return [] if not k else [round(float(x), 1) for x in np.maximum(-80, 10*np.log10((m[:k*n].reshape(k, n)**2).mean(1)+1e-9))]


def bat_nhip(a, hz):
    """Nhịp nhạc: {nhip: số nhịp mỗi phút, phach: [giây], tin: 0..1} hoặc None khi không có nhịp rõ.
    Đo độ bật của từng dải tần, tìm chu kỳ lặp đều nhất, rồi đặt phách bằng quy hoạch động (cách của Ellis, 2007)."""
    from scipy.signal import resample_poly
    g = math.gcd(hz, 22050); m = resample_poly(a.mean(1), 22050//g, hz//g); N, B = 1024, 220; fps = 22050/B
    if len(m) < 22050*4 or float(np.abs(m).max()) < 1e-3: return None
    k = (len(m)-N)//B; I = np.arange(N)[None]+B*np.arange(k)[:, None]; S = np.abs(np.fft.rfft(m[I]*np.hanning(N), axis=1)).astype(np.float32)
    f = np.fft.rfftfreq(N, 1/22050); bien = np.r_[0, np.geomspace(60, 9000, 25)]; dai = np.stack([S[:, (f >= p) & (f < q)].sum(1) for p, q in zip(bien, bien[1:]) if ((f >= p) & (f < q)).any()], 1)
    L = np.log1p(dai*20/(dai.max()+1e-9)*5); o = np.maximum(0, np.diff(L, axis=0, prepend=L[:1])).mean(1); o = np.maximum(0, o-uniform_filter1d(o, int(fps*.8))); 
    if o.std() < 1e-5: return None
    o = o/o.std(); F = np.fft.rfft(o-o.mean(), 2*len(o)); ac = np.fft.irfft(F*np.conj(F))[:len(o)]; ac /= ac[0]+1e-9
    tre = np.arange(int(fps*60/200), min(len(ac)//2, int(fps*60/50)));
    if len(tre) < 8: return None
    # Chu kỳ đúng thì hai, ba, bốn lần nó cũng khớp; ưu tiên nhẹ quanh 115 nhịp mỗi phút để không lấy nhầm gấp đôi, một nửa.
    diem = np.array([sum(ac[min(len(ac)-1, int(round(t*q)))]*w for q, w in ((1, 1), (2, .5), (3, .25), (4, .25))) for t in tre])*np.exp(-.5*(np.log2(60*fps/tre/115)/.9)**2)
    i = int(diem.argmax()); T = float(tre[i])
    if 0 < i < len(tre)-1:
        p, q, r = diem[i-1:i+2]; T += 0 if p-2*q+r == 0 else float(np.clip(.5*(p-r)/(p-2*q+r), -.5, .5))
    e = uniform_filter1d(o, 3); D, truoc = e.copy(), np.full(len(e), -1)
    a0, a1 = int(round(T*.5)), int(round(T*2)); lech = np.arange(-a1, -a0+1); phat = -100*np.log(-lech/T)**2/10
    for t in range(a1, len(e)):
        c = D[t+lech]+phat; j = int(c.argmax())
        if c[j] > 0: D[t] += c[j]; truoc[t] = t+lech[j]
    t = len(D)-int(T)+int(np.argmax(D[-int(T):])); ph = []
    while t >= 0: ph.append(t); t = truoc[t]
    ph = np.array(ph[::-1])
    if len(ph) < 4: return None
    kh = np.diff(ph); T2 = float(np.polyfit(np.arange(len(ph)), ph, 1)[0]); deu = 1-min(1., float(np.std(kh))/T2*4); tren = float(np.mean([e[max(0, p-2):p+3].max() for p in ph])-e.mean())
    tin = float(np.clip(.5*max(0, ac[int(round(T))])*2+.25*deu+.25*min(1, tren/3), 0, 1))
    # Độ bật tính theo khung kết thúc ở mẫu b*B+N; tiếng vừa vang làm khung đó tăng khi nó nằm quanh giữa cửa sổ.
    return dict(nhip=round(60*fps/T2, 1), phach=[round(float(p*B+N*.62)/22050, 3) for p in ph], tin=round(tin, 2))


def main(ffmpeg, tep, wav, ra):
    # Khung hình để trong hai tệp tạm và đọc qua memmap: nửa giờ phim là 1,5 GB, ba giờ thì không máy nào chứa nổi.
    tam = [ra+'.nho', ra+'.xam']; n = 0
    try: _do(ffmpeg, tep, wav, ra, tam)
    finally:
        import gc; gc.collect()
        for f in tam:
            try: os.remove(f)
            except OSError: pass


def _do(ffmpeg, tep, wav, ra, tam):
    n = 0; fn, fx = open(tam[0], 'wb'), open(tam[1], 'wb')
    for k in doc_khung(ffmpeg, tep, RD, CD, 'rgb24'):
        fn.write(((k[::2, ::2].astype(np.uint16)+k[1::2, ::2]+k[::2, 1::2]+k[1::2, 1::2]) >> 2).astype(np.uint8).tobytes()); fx.write(k.dot(np.array([.299, .587, .114], np.float32)).astype(np.uint8).tobytes()); n += 1
        if n % 120 == 0: bao(khung=n)
    fn.close(); fx.close()
    if not n: raise SystemExit('Không đọc được khung hình nào.')
    nho, xam = np.memmap(tam[0], np.uint8, 'r', shape=(n, CD//2, RD//2, 3)), np.memmap(tam[1], np.uint8, 'r', shape=(n, CD, RD)); bao(buoc='cat'); cat = tim_cat(nho); moc = [0]+[c[0] for c in cat]+[n]; cu = []
    for i, (a, b) in enumerate(zip(moc, moc[1:])):
        m = do_may(xam, a, b); lay = np.unique(np.linspace(a+min(2, (b-a)//3), max(a, b-1-min(2, (b-a)//3)), 5).round().astype(int))
        cu.append(dict(so=i+1, tu=round(a/FPS, 4), den=round(b/FPS, 4), vao=cat[i-1][1] if i else 'dau', chuyen=round((cat[i-1][2] if i else 0)/FPS, 3), may=m, ten_may=ten_may(m), mau=do_mau(nho[lay])))
        if i % 8 == 0: bao(cu=i+1, tong=len(moc)-1)
    kq = dict(fps=FPS, khung=n, dai=round(n/FPS, 4), cu=cu, mau=do_mau(nho[np.linspace(0, n-1, min(n, 24)).round().astype(int)]), to=[], nhip=None)
    if wav != '-':
        bao(buoc='tieng'); t = 0
        while True:      # từng phút một
            a, hz = doc_wav(wav, t, 60)
            if not len(a): break
            kq['to'] += do_to(a, hz); t += 60
        kq['nhip'] = bat_nhip(*doc_wav(wav, 0, 180))
    with open(ra+'.dang', 'w', encoding='utf-8') as f: json.dump(kq, f, ensure_ascii=False)
    os.replace(ra+'.dang', ra)


if __name__ == '__main__':
    for s in (sys.stdout, sys.stderr):
        try: s.reconfigure(encoding='utf-8')
        except Exception: pass
    main(*sys.argv[1:5])
