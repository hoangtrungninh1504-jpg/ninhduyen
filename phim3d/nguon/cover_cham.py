"""Chấm phim cover: so với video mẫu và soi lỗi hoạt ảnh trong phim ra.

    python cover_cham.py <phim cover> <thư mục ra> [--mau <video mẫu>] [--hinh_mau <hinh.json của video mẫu>] [--phan nhip_cat,may_quay,...] [--khong_chu]
        -> bang_diem.json

Không có --mau thì chỉ soi lỗi hoạt ảnh. Dòng bắt đầu bằng @@NTV là JSON cho app đọc. Cách chấm: COVER_HINH.md.
"""
import argparse, json, math, os, re, shutil, subprocess, sys, tempfile, time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cover_hinh as H
from cover_hinh import LoiVideo, bao

LECH_KHUNG = 2      # chỗ cắt được lệch tối đa mấy khung
HE_SO = {'so_cu': 1, 'nhip_cat': 3, 'chuyen_canh': 1.5, 'may_quay': 2, 'co_canh': 1.5, 'chu': 1, 'nhip_tieng': 1.5, 'mau': 1}
TEN = {'so_cu': 'Số cú máy', 'nhip_cat': 'Chỗ cắt', 'chuyen_canh': 'Kiểu chuyển cảnh', 'may_quay': 'Máy quay', 'co_canh': 'Cỡ cảnh', 'chu': 'Chữ trên hình', 'nhip_tieng': 'Nhịp tiếng', 'mau': 'Tông màu'}
TEN_CHUYEN = {'cat': 'cắt thẳng', 'hoa': 'hòa mờ', 'den': 'tối dần', 'trang': 'chớp trắng', 'quet': 'quét', 'lia': 'lia nhanh', 'tron': 'vòng tròn', 'soc': 'dải màu che'}
TEN_CO = {'dai_canh': 'rất xa', 'toan': 'toàn thân', 'trung': 'nửa người', 'can': 'cận mặt', 'dac_ta': 'sát mặt'}
CO = list(TEN_CO)


def g(t):
    """Số giây viết kiểu Việt: 3,25."""
    return f'{t:.2f}'.rstrip('0').rstrip('.').replace('.', ',')


def ten_may(m):
    k = m['kieu']; h = {'phai': 'sang phải', 'trai': 'sang trái', 'len': 'lên trên', 'xuong': 'xuống dưới', 'thuan': 'theo chiều kim đồng hồ', 'nguoc': 'ngược chiều kim đồng hồ'}.get(m.get('huong'), '')
    return {'dung_yen': 'đứng yên', 'rung': 'rung tại chỗ', 'tien': 'tiến vào', 'lui': 'lùi ra'}.get(k) or f'{"lia" if k == "lia" else "xoay"} {h}'.strip()


# ───────────────────────── soi lỗi hoạt ảnh ─────────────────────────
def do_them(F, Y, Yt, P, r):
    """Số liệu thêm mỗi khung để soi lỗi, tính ngay lúc rót hình: B lưới màu ô 3 điểm (để tìm nhấp nháy, nhảy chỗ), k1 khung có trùng hẳn khung trước không."""
    d = np.abs(Y-Yt); return dict(B=np.clip(H._gop(F, 3)+.5, 0, 255).astype(np.uint8), k1=np.stack([d.max((1, 2)), (d > 6).mean((1, 2)), d.mean((1, 2))], 1).astype(np.float32))


def _doan(co):
    """Các quãng liền nhau có giá trị đúng: [(đầu, cuối)]."""
    v = np.flatnonzero(np.diff(np.r_[0, co.astype(np.int8), 0])); return list(zip(v[::2], v[1::2]-1))


def _doi_cho(I, K, q, xa=24):
    """Vùng đổi q (lưới ô): có một vật ở khung trước I nằm nguyên vẹn ở chỗ khác trong khung sau K không? Thử mọi cách dời, đếm phần ô của q khớp.
    Trả về (phần khớp, dời dọc, dời ngang, tâm cũ) hoặc None."""
    o = np.argwhere(q); h, w = q.shape
    if len(o) > 500: o = o[np.linspace(0, len(o)-1, 500).astype(int)]
    v = np.arange(-xa, xa+1); dy, dx = (u.ravel() for u in np.meshgrid(v, v, indexing='ij')); y, x = o[:, 0]+dy[:, None], o[:, 1]+dx[:, None]; tr = (y >= 0) & (y < h) & (x >= 0) & (x < w); y, x = np.clip(y, 0, h-1), np.clip(x, 0, w-1)
    g = I[o[:, 0], o[:, 1]]; khop = tr & q[y, x] & (np.abs(K[y, x]-g).max(-1) < 14); so = khop.mean(1); so[(np.abs(dy) < 2) & (np.abs(dx) < 2)] = 0; i = int(so.argmax()); xa_ = np.hypot(dy-dy[i], dx-dx[i]) > 4; nhi = float(so[xa_].max()); p = o[khop[i]]
    # phần khớp phải là một mảnh có hoa văn, không phải khoảng trơn khớp đâu cũng được
    return (float(so[i]), int(dy[i]), int(dx[i]), p.mean(0)) if so[i] > .27 and so[i] > 1.35*nhi and len(p) >= 6 and g[khop[i]].std(0).max() > 8 else None


def _luot_qua(I, K, J, q):
    """Vùng q của khung K có phải đồ vật đang lướt qua không: tìm thấy đúng mảnh ấy ở chỗ gần đó trong khung trước I hoặc khung sau J."""
    o = np.argwhere(q); h, w = q.shape; o = o[np.linspace(0, len(o)-1, min(len(o), 200)).astype(int)]; dy, dx = (u.ravel()[:, None] for u in np.meshgrid(np.arange(-8, 9), np.arange(-22, 23), indexing='ij'))
    y, x = np.clip(o[:, 0]+dy, 0, h-1), np.clip(o[:, 1]+dx, 0, w-1); g = K[o[:, 0], o[:, 1]]; tot = [np.abs(F[y, x]-g).max(-1).mean(1) for F in (I, J)]; goc = min(np.abs(F[o[:, 0], o[:, 1]]-g).max(-1).mean() for F in (I, J)); return min(t.min() for t in tot) < .55*goc


def soi_loi(sl, cu, chop=()):
    """Khung giật, đứng hình, nhấp nháy, nhân vật nhảy chỗ, hình trống. Bỏ qua chỗ cắt và lúc chuyển cảnh."""
    from scipy import ndimage as nd
    n, fps, k1, B = sl.n, sl.fps, np.array(sl.k1), sl.B; ra = []; sach = np.zeros(n, bool)
    for c in cu: sach[c['s0']+1:c['s1']] = True      # khung t được soi khi cả t và t-1 nằm trong cùng một cú
    gio = lambda f: round(f/fps, 3); lui = sl.dau; G = lambda f: g(f/fps+lui);      # tính trong bằng giờ kể từ hình đầu, cuối cùng mới cộng phần hình vào muộn
    dung = (k1[:, 0] < 14) & (k1[:, 1] < .0015) & (k1[:, 2] < .65); dung[0] = False; dong = k1[:, 2]
    cho = lambda y, x: ('trên' if y < .34 else 'dưới' if y > .66 else 'giữa')+(' bên trái' if x < .34 else ' bên phải' if x > .66 else '')
    # đứng hình và khung giật
    che = np.zeros(n+1, bool)
    for a, b in _doan(dung & sach):
        l = b-a+1; q = [dong[t] for t in [*range(max(1, a-6), a), *range(b+1, min(n, b+7))] if sach[t] and not dung[t]]; chay = float(np.median(q)) if len(q) > 2 else 0
        if l/fps >= .4 and np.abs(B[a-1].astype(int)-B[b]).max() < 8: ra.append(dict(loai='dung_hinh', tu=gio(a-1), den=gio(b+1), nang=min(1., l/fps/1.5), cau=f'Giây {G(a)} đến {G(b+1)}: hình đứng im {g(l/fps)} giây.')); che[max(0, a-1):b+2] = True
        elif chay > .8 and l <= .4*fps and dong[a:b+1].mean() < .35*chay: ra.append(dict(loai='giat', tu=gio(a), den=gio(b+1), nang=min(1., .3+chay/8), khung=[int(a), int(b)])); che[max(0, a-1):b+2] = True
    # phim 12 hình vẽ trên 24: giật đều cả cú là cố ý, gộp thành một câu
    gi = [r for r in ra if r['loai'] == 'giat']
    for c in cu:
        q = [r for r in gi if c['f0']/fps <= r['tu'] < c['f1']/fps]; L = max(1, c['s1']-c['s0'])
        if len(q) > .28*L:
            for r in q: ra.remove(r)
            ra.append(dict(loai='it_khung', tu=gio(c['f0']), den=gio(c['f1']), nang=.4, cau=f'Giây {G(c["f0"])} đến {G(c["f1"])}: cứ vài khung lại lặp một khung, chuyển động chỉ còn khoảng {round(fps*(1-sum(r["khung"][1]-r["khung"][0]+1 for r in q)/L))} hình mỗi giây.'))
        elif q:
            nhom = []
            for r in q:
                if nhom and r['tu']-nhom[-1][-1]['den'] < .5: nhom[-1].append(r)
                else: nhom.append([r])
            for m in nhom:
                m[0]['cau'] = f'Giây {g(m[0]["tu"]+lui)}: hình khựng {"một nhịp" if len(m) == 1 else f"{len(m)} lần liền"} giữa lúc đang chuyển động.'; m[0]['den'] = m[-1]['den']; m[0]['lan'] = len(m)
                for r in m[1:]: ra.remove(r)
    # hình trống: giữa cú thì ngắn mấy cũng lạ; ở chỗ chuyển cảnh, mở phim, kết phim thì chỉ lạ khi kéo dài
    for a, b in _doan(sl.do[:, 2] < 4):
        l = (b-a+1)/fps
        if l > (.25 if sach[a:b+1].all() else 1.5): cau = f'Giây {G(a)} đến {G(b+1)}: hình chỉ có một màu trơn.'
        elif sach[a:b+1].all() and sl.do[a:b+1, 1].max() < 40: cau = f'Giây {G(a)}: lẫn {b-a+1} khung đen.'
        else: continue
        ra = [r for r in ra if not (r['loai'] == 'dung_hinh' and r['tu'] >= gio(a)-.1 and r['den'] <= gio(b+1)+.1)]; ra.append(dict(loai='hinh_trong', tu=gio(a), den=gio(b+1), nang=1., cau=cau)); che[max(0, a-1):b+2] = True
    # cả hình khựng rồi phóng: máy quay đi không đều
    for c in cu:
        a, b = c['s0']+1, c['s1']
        if b-a < 12: continue
        v = np.hypot(sl.P[a:b, 0], sl.P[a:b, 1]); ok = sl.do[a:b, 0] > .9
        for t in range(3, len(v)-3):
            q = np.r_[v[t-3:t], v[t+1:t+4]]; ve = v[t+1] > .5*v[t] and np.hypot(*(sl.P[a+t, :2]+sl.P[a+t+1, :2])) < .3*v[t]      # giật đi rồi về
            if not ok[[t-3, t-2, t-1, t+3]].all() or min(sl.do[a+t, 0], sl.do[a+t+1, 0]) < .55 or che[a+t] or v[t] < .03 or v[t] < 3.2*np.sort(q)[-2 if ve else -1] or (ra and ra[-1]['loai'] == 'may_giat' and a+t-ra[-1]['den']*fps < 3): continue
            ra.append(dict(loai='may_giat', tu=gio(a+t-1), den=gio(a+t), nang=min(1., .4+v[t]*4), cau=f'Giây {G(a+t)}: máy quay giật mạnh một cái.'))
    # nhấp nháy: một vùng đổi rồi trở lại ngay khung sau; nhảy chỗ: một vùng đổi hẳn trong đúng một khung mà trước sau đều êm
    r_may = {round(r['den']*fps) for r in ra if r['loai'] == 'may_giat'}; nhay = np.zeros(n, np.float32); o_nhay = {}; vung = {}; nhac = []
    for c in cu:
        for a in range(c['s0'], c['s1']-1, 240):
            b = min(c['s1'], a+244); M = np.asarray(B[a:b]).astype(np.float32); V = M @ np.array([.299, .587, .114], np.float32); m = len(V)
            if m < 4: continue
            P = sl.P[a:b]; D, X = np.zeros_like(V), np.zeros_like(V)      # D[t]: khung t sáng hơn khung t-1 đã dời theo máy bao nhiêu; X: đổi bao nhiêu kể cả màu
            net = np.stack([nd.maximum_filter(v, 3)-nd.minimum_filter(v, 3) for v in V])
            for t in range(1, m):      # chỉ dời khi máy có đi; ở mép vật, lệch nhỏ cũng ra khác lớn nên trừ bớt
                L = M[t]-(H._troi(M[t-1], P[t], 1) if np.abs(P[t, :4]).max() > .004 else M[t-1]); D[t] = L @ np.array([.299, .587, .114], np.float32); X[t] = np.abs(L).max(2)-.35*np.minimum(net[t], net[t-1])
            for t in range(1, m-1):
                f = a+t
                if che[f] or che[f+1] or f in r_may or f-1 in r_may: continue
                # đi rồi về: hai lần đổi ngược dấu nhau, cộng lại gần như không
                q = (X[t] > 9) & (X[t+1] > 9) & (np.minimum(np.abs(D[t]), np.abs(D[t+1])) > 5) & (D[t]*D[t+1] < 0) & (np.abs(D[t]+D[t+1]) < .45*np.minimum(np.abs(D[t]), np.abs(D[t+1])))
                # đồ vật lướt nhanh qua cũng đổi rồi trở lại: nhấp nháy thật thì trước và sau đó hoặc đứng yên, hoặc lặp đúng nhịp ấy
                if q.any() and t >= 2 and t+2 < m: nho = .35*np.minimum(np.abs(D[t]), np.abs(D[t+1])); q &= ((np.abs(D[t-1]) < nho) | (np.abs(D[t-1]+D[t]) < nho)) & ((np.abs(D[t+2]) < nho) | (np.abs(D[t+1]+D[t+2]) < nho))
                q = nd.binary_opening(q, np.ones((2, 2)))
                if q.sum() >= 6 and not _luot_qua(M[t-1], M[t], M[t+1], q): nhay[f] = q.mean(); y, x = np.argwhere(q).mean(0); o_nhay[f] = (y/q.shape[0], x/q.shape[1]); vung[f] = q
                elif 2 <= t < m-2 and r_may.isdisjoint((f-1, f, f+1)):
                    dot = X[t]; ben = np.maximum(np.maximum(X[t-1], X[t+1]), np.maximum(X[t-2], X[t+2])); q = nd.binary_opening((dot > 14) & (dot > 2.5*np.maximum(ben, 2)), np.ones((2, 2)))
                    if q.sum() >= 8 and q.mean() < .45: nhac.append((f, q, M[t-1], M[t]))
    dem = np.zeros(n)
    for f in np.flatnonzero(nhay): dem[f] = 1
    ds = np.flatnonzero(dem); i = 0
    while i < len(ds):
        j = i
        while j+1 < len(ds) and ds[j+1]-ds[j] <= .35*fps: j += 1
        a, b = int(ds[i]), int(ds[j]); to = float(nhay[a:b+1].max()); y, x = o_nhay[int(a+nhay[a:b+1].argmax())]; i = j+1
        if any(abs(a-q) <= 2 for q in chop) and to > .5: continue      # chớp sáng cả hình: cố ý
        # chữ lớn rơi vào từng chữ cái: mỗi chỗ chỉ đổi một lần rồi tới chỗ kế bên, đi đều một chiều. Nhấp nháy thật thì lặp lại ở đúng một chỗ
        k = [f for f in range(a, b+1) if nhay[f] > 0]
        if len(k) >= 3 and sum(vung[f].sum() for f in k) < 1.3*np.any([vung[f] for f in k], 0).sum():
            di = np.array([o_nhay[f] for f in k]); xa = np.ptp(di, 0); c = int(xa.argmax())
            if xa[c] > .06 and abs(np.corrcoef(k, di[:, c])[0, 1]) > .9: continue
        ra.append(dict(loai='nhap_nhay', tu=gio(a), den=gio(b+1), nang=min(1., .3+2*to+.05*(b-a)), lan=int((nhay[a:b+1] > 0).sum()), cho=[round(float(x), 2), round(float(y), 2)], cau=f'Giây {G(a)}{f" đến {G(b+1)}" if b-a > 3 else ""}: {"cả hình" if to > .5 else "phần "+cho(y, x)+" của hình"} nhấp nháy{" liên tục" if b-a > 3 else ""}.'))
    truoc = -99
    for f, q, I, K in nhac:
        if f-truoc < 3 or nhay[max(0, f-3):f+4].any(): continue
        tot = _doi_cho(I, K, q)
        if tot is None: continue
        truoc = f; _, dy, dx, (y, x) = tot; H_, W_ = I.shape[:2]
        ra.append(dict(loai='nhay_cho', tu=gio(f-1), den=gio(f), nang=min(1., .4+math.hypot(dy, dx)/16), cho=[round(float(x)/W_, 2), round(float(y)/H_, 2)], doi=[round(dx/W_, 3), round(-dy/H_, 3)], cau=f'Giây {G(f)}: nhân vật hoặc đồ vật ở phần {cho(y/H_, x/W_)} của hình nhảy bật sang chỗ khác trong một khung.'))
    for r in ra: r.pop('khung', None); r['tu'], r['den'] = round(float(r['tu']+lui), 3), round(float(r['den']+lui), 3); r['nang'] = round(float(r['nang']), 2)
    return sorted(ra, key=lambda r: r['tu'])


# ───────────────────────── nhịp tiếng ─────────────────────────
def nhip_tieng(tep, tt):
    """Các lúc có tiếng gõ, tiếng đập (giây) và đường mạnh yếu 100 mẫu một giây. Đọc từng khúc nên phim dài không đầy bộ nhớ."""
    if not tt['co_tieng']: return None
    c = subprocess.Popen([H.tim_ffmpeg(), '-v', 'error', *H.dau_vao(tep, tt['loai'])[1:], '-map', '0:a:0', '-af', 'aresample=16000:async=1:first_pts=0', '-ac', '1', '-f', 's16le', '-'], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, **H._an()); hen = H._hen_giet(c, 900)
    N, B = 512, 160; du = np.zeros(N-B, np.float32); cu = None; dong, to = [], []; cua = np.hanning(N).astype(np.float32)
    while True:
        b = c.stdout.read(B*2*3000)
        if not b: break
        x = np.frombuffer(b[:len(b)//2*2], np.int16).astype(np.float32)/32768; x = x[:len(x)//B*B]
        if not len(x): break
        y = np.concatenate([du, x]); du = y[-(N-B):]; i = np.arange(N)[None]+np.arange(len(x)//B)[:, None]*B; S = np.log1p(60*np.abs(np.fft.rfft(y[i]*cua, axis=1))).astype(np.float32); T = np.concatenate([S[:1] if cu is None else cu, S]); cu = S[-1:]
        dong.append(np.maximum(0, np.diff(T, axis=0)).mean(1)); to.append(np.sqrt((x.reshape(-1, B)**2).mean(1)))
    c.stdout.close(); c.wait(); hen.cancel()
    if not dong: return None
    d, to = np.concatenate(dong), np.concatenate(to)
    if to.max() < 1e-3: return dict(go=np.zeros(0), dong=d*0, to=to)
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    nen = uniform_filter1d(d, 60); q = np.flatnonzero((d == maximum_filter1d(d, 11)) & (d > 1.6*nen+.03*d.max()+.01)); return dict(go=q*B/16000, dong=np.maximum(0, d-nen), to=to)


def so_tieng(a, b):
    """a: mẫu, b: cover. Tiếng gõ của mẫu có tiếng gõ cover cách tối đa 0,08 giây không; hai đường nhịp lệch nhau bao nhiêu."""
    n = min(len(a['dong']), len(b['dong'])); x, y = a['dong'][:n]-a['dong'][:n].mean(), b['dong'][:n]-b['dong'][:n].mean(); m = 1 << math.ceil(math.log2(2*n+1)); c = np.fft.irfft(np.fft.rfft(y, m)*np.conj(np.fft.rfft(x, m)), m); L = min(100, n-1); v = np.r_[c[-L:], c[:L+1]]/(np.linalg.norm(x)*np.linalg.norm(y)+1e-9); lech = (int(v.argmax())-L)/100
    ga, gb = a['go'], b['go']
    if not len(gb): return dict(diem=100. if len(ga) == len(gb) else 0., lech=0., khop=0., sot=[])
    k = lambda u, w: np.array([np.abs(w-t).min() for t in u]); s = k(ga, gb); r, p = float((s <= .08).mean()), float((k(gb, ga) <= .08).mean()); return dict(diem=100*2*r*p/max(1e-9, r+p), lech=lech if v.max() > .25 else 0., khop=float(v.max()), sot=[float(t) for t, q in zip(ga, s) if q > .25])


# ───────────────────────── hinh.json của mẫu ─────────────────────────
def doc_hinh(tep):
    """hinh.json có thể đã qua tay Claude hay người sửa: thiếu hoặc sai kiểu thì thay bằng giá trị trung tính, chỉ từ chối khi không còn cú máy nào dùng được."""
    try:
        with open(tep, encoding='utf-8-sig') as f: h = json.load(f)
        ds = [c for c in h['cu'] if isinstance(c, dict)]
    except (OSError, ValueError, KeyError, TypeError): raise LoiVideo('Tệp hinh.json của video mẫu bị hỏng. Mổ lại video mẫu rồi chấm lần nữa.')
    so = lambda x, m=0.: float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) else m; chu = lambda x, m='': x if isinstance(x, str) else m; tu_dien = lambda x: x if isinstance(x, dict) else {}; la = set(); cu = []
    for c in ds:
        a, b = so(c.get('tu'), -1), so(c.get('den'), -1)
        if a < 0 or b <= a: continue
        m = tu_dien(c.get('may')); co = c.get('co_canh') or None; tm = tu_dien(c.get('tong_mau')); mau = [t.lower() for t in c.get('mau') or [] if isinstance(t, str) and re.fullmatch(r'#[0-9a-fA-F]{6}', t)] if isinstance(c.get('mau'), list) else []
        if co is not None and co not in CO: la.add(str(co)[:30]); co = None
        X = np.array([[int(t[i:i+2], 16) for i in (1, 3, 5)] for t in mau] or [[128]*3], float); M = X.max(1); g_ = X.mean(0)      # thiếu tông màu thì tính lại từ bảng màu
        tong = dict(sang=float(X.mean())/255, dam=float(((M-X.min(1))/np.maximum(M, 1)).mean()), am=float((g_[0]-g_[2])/(g_.mean()+20))); tong = {k: so(tm.get(k), v) for k, v in tong.items()}; dong = []
        for q in c.get('chu') if isinstance(c.get('chu'), list) else []:
            q = tu_dien(q); v = tu_dien(q.get('vi_tri'))
            if so(q.get('den'), -1) <= so(q.get('tu'), -1) or any(k not in v for k in ('x', 'y')): continue
            dong.append(dict(tu=so(q['tu']), den=so(q['den']), noi_dung=chu(q.get('noi_dung')), kieu=chu(q.get('kieu')), vi_tri=dict(x=so(v['x']), y=so(v['y']), rong=so(v.get('rong'), .1), cao=so(v.get('cao'), .05), cho=chu(v.get('cho'), 'giữa'))))
        ct = tu_dien(c.get('chuyen_ct'))
        cu.append(dict(tu=a, den=b, co_canh=co, chuyen=chu(c.get('chuyen'), 'cat') or 'cat', mau=mau, tong_mau=tong, chu=dong, **({'chuyen_ct': dict(huong=chu(ct.get('huong')))} if ct else {}),
                       may=dict(kieu=chu(m.get('kieu'), 'dung_yen'), huong=chu(m.get('huong')), dx=so(m.get('dx')), dy=so(m.get('dy')), zoom=max(.05, so(m.get('zoom'), 1.)), xoay=so(m.get('xoay')), may_rung=bool(m.get('may_rung')))))
    if not cu: raise LoiVideo('Tệp hinh.json của video mẫu không còn cú máy nào dùng được. Mổ lại video mẫu rồi chấm lần nữa.')
    cu.sort(key=lambda c: c['tu']); return dict(cu=cu, dai=so(h.get('dai'), cu[-1]['den']), fps=so(h.get('fps'), 24.) or 24., ghi_chu=[f'cỡ cảnh ghi lạ trong hinh.json ({", ".join(sorted(la))}) nên bỏ qua, chỉ dùng: {", ".join(CO)}'] if la else [])


# ───────────────────────── so từng phần ─────────────────────────
def ghep_cu(A, B, tran=.6):
    """Ghép cú của mẫu với cú của cover theo thứ tự (quy hoạch động), phí là độ lệch hai đầu cú."""
    n, m = len(A), len(B); D = np.full((n+1, m+1), np.inf); D[0] = np.arange(m+1)*tran; D[:, 0] = np.arange(n+1)*tran
    phi = lambda a, b: abs(a['tu']-b['tu'])+.5*abs(a['den']-b['den'])
    P = np.minimum(np.abs(np.array([a['tu'] for a in A])[:, None]-np.array([b['tu'] for b in B]))+.5*np.abs(np.array([a['den'] for a in A])[:, None]-np.array([b['den'] for b in B])), 9)
    for i in range(1, n+1):
        t = np.minimum(D[i-1, 1:]+tran, D[i-1, :-1]+P[i-1]); D[i, 1:] = t
        for j in range(1, m+1): D[i, j] = min(D[i, j], D[i, j-1]+tran)
    i, j, ra = n, m, []
    while i and j:
        if abs(D[i, j]-D[i-1, j-1]-P[i-1, j-1]) < 1e-9: ra.append((i-1, j-1)); i -= 1; j -= 1
        elif abs(D[i, j]-D[i-1, j]-tran) < 1e-9: i -= 1
        else: j -= 1
    return ra[::-1]


def _lab(m):
    c = np.array([int(m[i:i+2], 16) for i in (1, 3, 5)])/255; c = np.where(c > .04045, ((c+.055)/1.055)**2.4, c/12.92); x = np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]]) @ c/np.array([.9505, 1, 1.089]); f = np.where(x > .008856, np.cbrt(x), 7.787*x+16/116); return np.array([116*f[1]-16, 500*(f[0]-f[1]), 200*(f[1]-f[2])])


def so_mau(a, b):
    """Khoảng cách hai bảng màu (mỗi màu tìm màu gần nhất bên kia, màu chính nặng hơn) và chênh sáng, nóng lạnh. 0 là giống, 1 là khác hẳn."""
    if not a['mau'] or not b['mau']: return 0., ''
    A, B = [_lab(m) for m in a['mau']], [_lab(m) for m in b['mau']]; k = lambda U, V: float(np.average([min(np.linalg.norm(u-v) for v in V) for u in U], weights=1/np.arange(1, len(U)+1))); d = (k(A, B)+k(B, A))/2; x, y = a['tong_mau'], b['tong_mau']; s, am = y['sang']-x['sang'], y['am']-x['am']
    cau = [t for t, q in (('tối hơn' if s < 0 else 'sáng hơn', abs(s) > .12), ('lạnh hơn' if am < 0 else 'ấm hơn', abs(am) > .15), ('nhạt màu hơn' if y['dam'] < x['dam'] else 'rực màu hơn', abs(y['dam']-x['dam']) > .2)) if q]
    return min(1., max(0, d-6)/40*.6+min(1, abs(s)/.4)*.25+min(1, abs(am)/.6)*.15), ', '.join(cau)


def so_may(a, b):
    """Giống nhau 0..1 giữa hai cách máy đi: hướng là chính, nhiều ít là phụ."""
    v = lambda m: np.array([m['dx'], m['dy']*.7, math.log(max(.05, m['zoom']))*.6, m['xoay']/57.3*.6]); x, y = v(a), v(b); l, k = np.linalg.norm(x), np.linalg.norm(y); yen = lambda m, q: m['kieu'] in ('dung_yen', 'rung') or q < .03
    if yen(a, l) and yen(b, k): return 1.-.25*(bool(a.get('may_rung')) != bool(b.get('may_rung')))
    if yen(a, l) or yen(b, k): return max(0., .5-2*abs(l-k))
    c = float(x @ y/(l*k)); return max(0., c)**.7*(.7+.3*min(l, k)/max(l, k))


def so_hai_phim(ma, co, tieng_a=None, tieng_b=None, phan=None):
    """ma, co: hinh.json của mẫu và của phim cover. Trả về các mục điểm và danh sách chỗ lệch."""
    A, B = ma['cu'], co['cu']; muc, lech = {}, []; khung = 1/co['fps']; ghep = ghep_cu(A, B); dA, dB = {i for i, _ in ghep}, {j for _, j in ghep}
    def them(ten, tu, cau, nang, **k): lech.append(dict(muc=ten, tu=round(tu, 3), cau=cau, nang=round(min(1., nang), 2), **k))
    # số cú
    muc['so_cu'] = dict(diem=100*max(0, 1-abs(len(A)-len(B))/max(1, len(A))), mau=len(A), cover=len(B))
    if len(A) != len(B): them('so_cu', 0, f'Phim có {len(B)} cú máy, video mẫu có {len(A)} cú.', .6)
    if abs(ma['dai']-co['dai']) > .15: them('so_cu', min(ma['dai'], co['dai']), f'Phim dài {g(co["dai"])} giây, video mẫu dài {g(ma["dai"])} giây.', .5)
    # chỗ cắt
    cat = [c['tu'] for c in A[1:]]; dung, xa = 0, []
    for i in range(1, len(A)):
        j = next((j for a, j in ghep if a == i), None); t = A[i]['tu']
        if j is None or j == 0:
            k = min(range(1, len(B)), key=lambda k: abs(B[k]['tu']-t), default=None) if len(B) > 1 else None; j = k if k is not None and abs(B[k]['tu']-t) < .5 else None
        if j is None: them('nhip_cat', t, f'Giây {g(t)}: video mẫu cắt cảnh ở đây, phim thì không.', .9); continue
        d = B[j]['tu']-t; f = abs(d)/khung; xa.append(f)
        if f <= LECH_KHUNG+.51: dung += 1
        else: them('nhip_cat', t, f'Giây {g(t)}: phim cắt {"muộn" if d > 0 else "sớm"} {round(f)} khung ({g(abs(d))} giây).', .3+f/24, lech_khung=round(f, 1), cu=i+1)
    for j in range(1, len(B)):
        if j not in dB and not any(abs(B[j]['tu']-t) < .5 for t in cat): them('nhip_cat', B[j]['tu'], f'Giây {g(B[j]["tu"])}: phim cắt cảnh, video mẫu thì không.', .8)
    thua = max(0, len(B)-1-len(cat)); muc['nhip_cat'] = dict(diem=100*dung/max(1, len(cat)+thua) if cat or thua else 100., dung=dung, tong=len(cat), lech_tb_khung=round(float(np.mean(xa)), 2) if xa else 0., lech_max_khung=round(float(max(xa)), 1) if xa else 0.)
    # chuyển cảnh
    q = [(i, j) for i, j in ghep if i and j]; d = []
    for i, j in q:
        a, b = A[i]['chuyen'], B[j]['chuyen']; ha, hb = A[i].get('chuyen_ct', {}).get('huong'), B[j].get('chuyen_ct', {}).get('huong'); d.append(1. if a == b and (not ha or ha == hb or a not in ('quet', 'lia', 'soc')) else .7 if a == b else .3 if 'cat' not in (a, b) else 0.)
        if a != b: them('chuyen_canh', A[i]['tu'], f'Giây {g(A[i]["tu"])}: video mẫu chuyển cảnh kiểu {TEN_CHUYEN.get(a, a)}, phim dùng {TEN_CHUYEN.get(b, b)}.', .5, cu=i+1)
        elif d[-1] < 1: them('chuyen_canh', A[i]['tu'], f'Giây {g(A[i]["tu"])}: chuyển cảnh {TEN_CHUYEN.get(a, a)} đi ngược hướng so với video mẫu.', .35, cu=i+1)
    muc['chuyen_canh'] = dict(diem=100*sum(d)/max(1, len(A)-1) if len(A) > 1 else 100., so=len(d))
    # máy quay, cỡ cảnh, màu: theo từng cặp cú, cú dài nặng hơn
    dai = np.array([A[i]['den']-A[i]['tu'] for i, _ in ghep]) if ghep else np.zeros(0); tong_dai = max(1e-6, ma['dai']); d = []
    for i, j in ghep:
        x, y = A[i]['may'], B[j]['may']; s = so_may(x, y); d.append(s)
        if s < .55: them('may_quay', A[i]['tu'], f'Giây {g(A[i]["tu"])} đến {g(A[i]["den"])}: máy mẫu {ten_may(x)}, máy trong phim {ten_may(y)}.' if ten_may(x) != ten_may(y) else f'Giây {g(A[i]["tu"])} đến {g(A[i]["den"])}: máy cùng {ten_may(x)} nhưng nhanh chậm khác hẳn.', .7-s*.5, cu=i+1)
    muc['may_quay'] = dict(diem=100*float((np.array(d)*dai).sum()/tong_dai) if d else 0.)
    d, w = [], []
    for (i, j), l in zip(ghep, dai):
        x, y = A[i].get('co_canh'), B[j].get('co_canh')
        if x not in CO or y not in CO: continue
        k = CO.index(y)-CO.index(x); d.append([1, .6, .2, 0, 0][abs(k)]); w.append(l)
        if k: them('co_canh', A[i]['tu'], f'Giây {g(A[i]["tu"])}: video mẫu quay {TEN_CO[x]}, phim quay {TEN_CO[y]}, {"gần" if k > 0 else "xa"} hơn.', .25+.2*abs(k), cu=i+1)
    muc['co_canh'] = dict(diem=100*float(np.average(d, weights=w)) if d else None, so=len(d), vi_sao=None if d else 'chưa biết cỡ cảnh của hai bên')
    d = []
    for i, j in ghep:
        s, cau = so_mau(A[i], B[j]); d.append(1-s)
        if s > .4: them('mau', A[i]['tu'], f'Giây {g(A[i]["tu"])} đến {g(A[i]["den"])}: tông màu khác video mẫu{", phim "+cau if cau else ""}.', s*.6, cu=i+1)
    muc['mau'] = dict(diem=100*float((np.array(d)*dai).sum()/tong_dai) if d else 0.)
    # chữ
    gom = lambda h: list({(q['tu'], q['vi_tri']['x'], q['vi_tri']['y']): q for c in h['cu'] for q in c['chu'] if q['kieu'] != 'trong_canh'}.values()); X, Y = gom(ma), gom(co); hop = lambda q: (q['vi_tri']['x'], q['vi_tri']['y'], q['vi_tri']['x']+q['vi_tri']['rong'], q['vi_tri']['y']+q['vi_tri']['cao']); con, d = list(Y), []
    for x in X:
        def diem(y):
            t = max(0, min(x['den'], y['den'])-max(x['tu'], y['tu']))/max(1e-3, max(x['den'], y['den'])-min(x['tu'], y['tu'])); a, b = hop(x), hop(y); xa = math.hypot((a[0]+a[2]-b[0]-b[2])/2, (a[1]+a[3]-b[1]-b[3])/2); return .5*t+.5*max(0, 1-xa/.25) if t > 0 else 0
        y = max(con, key=diem, default=None); s = diem(y) if y else 0
        if s < .3: d.append(0.); them('chu', x['tu'], f'Giây {g(x["tu"])}: video mẫu có chữ{f" “{x["noi_dung"][:40]}”" if x["noi_dung"] else ""} ở phần {x["vi_tri"]["cho"]}, phim không có.', .5); continue
        con.remove(y); d.append(s)
        if abs(y['tu']-x['tu']) > .25: them('chu', x['tu'], f'Giây {g(x["tu"])}: chữ ở phần {x["vi_tri"]["cho"]} hiện {"muộn" if y["tu"] > x["tu"] else "sớm"} {g(abs(y["tu"]-x["tu"]))} giây.', .3)
        if y['vi_tri']['cho'] != x['vi_tri']['cho'] and s < .75: them('chu', x['tu'], f'Giây {g(x["tu"])}: video mẫu để chữ ở phần {x["vi_tri"]["cho"]}, phim để ở phần {y["vi_tri"]["cho"]}.', .3)
    if con and len(con) > len(X)*.3: them('chu', con[0]['tu'], f'Phim có thêm {len(con)} dòng chữ mà video mẫu không có.', .3)
    muc['chu'] = dict(diem=100*sum(d)/max(1, len(X)+.5*len(con)) if X or con else None, mau=len(X), cover=len(Y), vi_sao=None if X or con else 'cả hai phim không có chữ')
    # nhịp tiếng
    if tieng_a is None or not len(tieng_a['go']): muc['nhip_tieng'] = dict(diem=None, vi_sao='video mẫu không có tiếng nhịp rõ' if tieng_a else 'video mẫu không có tiếng')
    elif tieng_b is None or not len(tieng_b['go']):
        muc['nhip_tieng'] = dict(diem=0.); them('nhip_tieng', 0, 'Phim không có tiếng nhịp nào, video mẫu thì có.', .8)
    else:
        s = so_tieng(tieng_a, tieng_b); muc['nhip_tieng'] = dict(diem=s['diem'], lech_giay=round(s['lech'], 2), khop=round(s['khop'], 2), so_nhip=len(tieng_a['go']))
        if abs(s['lech']) >= .06: them('nhip_tieng', 0, f'Tiếng của phim {"muộn" if s["lech"] > 0 else "sớm"} hơn video mẫu {g(abs(s["lech"]))} giây.', .3+abs(s['lech']))
        q = s['sot']; k = 0
        while k < len(q):
            e = k
            while e+1 < len(q) and q[e+1]-q[e] < 1.2: e += 1
            if e-k >= 3 or len(tieng_a['go']) < 12: them('nhip_tieng', q[k], f'Giây {g(q[k])}{f" đến {g(q[e])}" if e > k else ""}: tiếng nhịp của video mẫu không có trong phim.', .35)
            k = e+1
    muc = {k: v for k, v in muc.items() if phan is None or k in phan}; lech = [l for l in lech if l['muc'] in muc]
    for k, v in muc.items(): v['ten'] = TEN[k]; v['he_so'] = HE_SO[k]; v['diem'] = None if v['diem'] is None else round(v['diem'], 1); v.get('vi_sao', 1) is None and v.pop('vi_sao')
    return muc, sorted(lech, key=lambda l: l['tu']), ghep


def cham(tep, ra, mau=None, hinh_mau=None, phan=None, chu=True, bao_=bao):
    ma_san = doc_hinh(hinh_mau) if hinh_mau else None      # hỏng thì báo ngay, trước khi mất công mổ phim
    os.makedirs(ra, exist_ok=True); H.don_sot(ra); t0 = time.time(); so = 2 if mau and not hinh_mau else 1; tam = tempfile.mkdtemp(prefix='ntv_cham_', dir=ra); luc = [0.]
    def lui(tu, den):
        def f(**k):
            if k.get('phan') is not None and (time.time()-luc[0] > .5): luc[0] = time.time(); bao_(buoc='cham_'+k['buoc'], phan=round(tu+(den-tu)*k['phan'], 3))
        return f
    try:
        bao_(buoc='cham_doc_phim', phan=0); giu = {}
        co = H.mo_hinh_video(tep, os.path.join(tam, 'cover'), chu=chu and bool(mau or hinh_mau), bao_=lui(0, .9/so), dem_them=do_them, xem_so_lieu=lambda sl, cu, chop: giu.update(loi=soi_loi(sl, cu, chop)))
        kq = dict(phien_ban=1, phim=dict(dai=co['dai'], fps=co['fps'], so_cu=len(co['cu'])), loi_hoat_anh=giu['loi'], ghi_chu=[x for x in co['ghi_chu'] if 'xem ảnh' not in x and 'nhìn ảnh' not in x])
        # điểm hoạt ảnh: mỗi lỗi trừ theo mức nặng, chia theo độ dài phim
        # đứng hình, hình trống còn trừ theo phần phim bị mất
        tru = 150*sum(l['den']-l['tu'] for l in giu['loi'] if l['loai'] in ('dung_hinh', 'hinh_trong'))/max(.1, co['dai'])+sum({'dung_hinh': 14, 'hinh_trong': 16, 'nhay_cho': 9, 'nhap_nhay': 9, 'giat': 6, 'may_giat': 6, 'it_khung': 8}[l['loai']]*l['nang'] for l in giu['loi'])/max(1, co['dai']/20); kq['diem_hoat_anh'] = round(max(0, 100-tru), 1)
        if mau or hinh_mau:
            if hinh_mau: ma = ma_san; kq['ghi_chu'] += ma['ghi_chu']
            else: ma = H.mo_hinh_video(mau, os.path.join(tam, 'mau'), chu=chu, bao_=lui(.45, .9))
            bao_(buoc='cham_so_tieng', phan=.92); ta = nhip_tieng(mau, H.xem_tep(mau)) if mau else None; tb = nhip_tieng(tep, H.xem_tep(tep)) if mau else None
            if not chu: phan = [p for p in (HE_SO if phan is None else phan) if p != 'chu']
            if not mau: phan = [p for p in (HE_SO if phan is None else phan) if p != 'nhip_tieng']; kq['ghi_chu'].append('không có tệp video mẫu nên chưa so nhịp tiếng')
            muc, lech, ghep = so_hai_phim(ma, co, ta, tb, phan); d = [(v['diem'], v['he_so']) for v in muc.values() if v['diem'] is not None]
            kq.update(diem_giong=round(float(np.average([x for x, _ in d], weights=[w for _, w in d])), 1) if d else None, muc=muc, lech=lech, ghep_cu=[[i+1, j+1] for i, j in ghep], mau=dict(dai=ma['dai'], fps=ma['fps'], so_cu=len(ma['cu'])))
            kq['ghi_chu'] += [f'{v["ten"]}: {v["vi_sao"]}, không tính vào điểm' for v in muc.values() if v.get('vi_sao')]
        ds = sorted(kq['loi_hoat_anh'], key=lambda l: -l['nang'])[:3]+sorted(kq.get('lech', []), key=lambda l: -l['nang'])[:5]; dg = kq.get('diem_giong')
        kq['tom_tat'] = [x for x in ((f'Giống video mẫu {dg:.0f} trên 100.' if dg is not None else None), f'Hoạt ảnh {kq["diem_hoat_anh"]:.0f} trên 100, {"không thấy lỗi" if not kq["loi_hoat_anh"] else f"{len(kq["loi_hoat_anh"])} chỗ cần xem"}.') if x]+[l['cau'] for l in ds]; kq['giay_lam'] = round(time.time()-t0, 1)
        f = os.path.join(ra, 'bang_diem.json')
        with open(f+'.tam', 'w', encoding='utf-8') as q: json.dump(kq, q, ensure_ascii=False, indent=1, default=lambda x: x.item())
        os.replace(f+'.tam', f); return kq
    finally: shutil.rmtree(tam, ignore_errors=True)


def main():
    for s in (sys.stdout, sys.stderr): hasattr(s, 'reconfigure') and s.reconfigure(encoding='utf-8', errors='replace')
    p = argparse.ArgumentParser(); p.add_argument('phim'); p.add_argument('ra'); p.add_argument('--mau'); p.add_argument('--hinh_mau'); p.add_argument('--phan'); p.add_argument('--khong_chu', action='store_true'); a = p.parse_args()
    try:
        phan = [x.strip() for x in a.phan.split(',') if x.strip()] if a.phan else None
        if phan and (la := [x for x in phan if x not in HE_SO]): raise LoiVideo(f'Không có mục chấm tên {", ".join(la)}. Chọn trong: {", ".join(HE_SO)}.')
        k = cham(a.phim, a.ra, a.mau, a.hinh_mau, phan, not a.khong_chu); bao(buoc='xong', phan=1, diem_giong=k.get('diem_giong'), diem_hoat_anh=k['diem_hoat_anh'], so_loi=len(k['loi_hoat_anh']), tep='bang_diem.json')
    except LoiVideo as e: bao(loi=str(e)); return 1
    except OSError as e: bao(loi='Ổ đĩa đã đầy. Dọn bớt chỗ trống rồi làm lại.' if e.errno == 28 else f'Không đọc ghi được tệp: {e}'); return 1
    except MemoryError: bao(loi='Máy không đủ bộ nhớ để chấm phim này.'); return 1
    except Exception as e:
        import traceback; traceback.print_exc(); bao(loi=f'Chấm phim bị lỗi: {type(e).__name__}: {e}'); return 1
    return 0


if __name__ == '__main__': sys.exit(main())
