"""Nhận động tác bắt từ video: tệp *.dongtac.json gồm 33 khớp mỗi khung (định dạng: phim3d/DONG_TAC.md phần 1).

    d = doc('nhay.dongtac.json')           # kiểm khuôn, bù khớp khuất, làm mượt, tìm mặt đất và chân chạm đất
    dt = kenh(d, nv.X)                     # chuyển sang nhân vật tỉ lệ bất kỳ, đặt được vào Lop
    nv.lam(2, 'nhay.dongtac.json')         # hoặc gọi thẳng trong cảnh
Chỉ cần numpy, scipy. Mọi thứ đưa sang nhân vật dưới dạng hướng xương và tỉ lệ nên cao thấp, đầu to, tay ngắn đều dùng được."""
import json, math, os
import numpy as np
from xuong import *

MUI, TAI, MIENG, VAI, KHUYU, CO_TAY, UT, TRO, CAI, HONG, GOI, CO_CHAN, GOT, NGON_CHAN = 0, (7, 8), (9, 10), (11, 12), (13, 14), (15, 16), (17, 18), (19, 20), (21, 22), (23, 24), (25, 26), (27, 28), (29, 30), (31, 32)


class LoiTep(ValueError): pass


def _khuon(j, ten='tệp động tác'):
    if not isinstance(j, dict) or j.get('loai') != 'ntv_dong_tac': raise LoiTep(f'{ten} không phải tệp động tác của app (thiếu "loai": "ntv_dong_tac")')
    if j.get('phien_ban') != 1: raise LoiTep(f'{ten} thuộc phiên bản {j.get("phien_ban")!r}, app này đọc phiên bản 1')
    if j.get('fps') != 24: raise LoiTep(f'{ten} phải ở 24 hình mỗi giây, đang là {j.get("fps")!r}')
    if j.get('he_truc') not in ('app', 'anh'): raise LoiTep(f'{ten}: he_truc phải là "app" hoặc "anh"')
    k = j.get('khop')
    if not isinstance(k, list) or not 2 <= len(k) <= 7200: raise LoiTep(f'{ten} phải có từ 2 đến 7200 khung')
    A_ = np.full((len(k), 33, 4), np.nan)
    for i, f in enumerate(k):
        if not isinstance(f, list) or len(f) != 33: raise LoiTep(f'{ten}: khung {i} phải có đúng 33 khớp')
        for c, q in enumerate(f):
            if q is None: continue
            if not isinstance(q, list) or len(q) != 4 or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in q): raise LoiTep(f'{ten}: khung {i}, khớp {c} phải là 4 số [x, y, z, độ tin]')
            A_[i, c] = q
    g = j.get('goc')
    if g is not None:
        g = np.array([q if isinstance(q, list) and len(q) == 3 else [np.nan]*3 for q in g], float) if isinstance(g, list) else None
        if g is None or len(g) != len(k): raise LoiTep(f'{ten}: "goc" phải có một chỗ [x, y, z] cho mỗi khung')
    return A_, g


def _bu(X, tin, cat=()):
    """Khớp khuất: nối từ khung trước, sau. X (n, 3), tin (n,)."""
    ok = (tin >= .3) & np.isfinite(X).all(1); i = np.arange(len(X))
    if not ok.any(): return None
    Y = np.stack([np.interp(i, i[ok], X[ok, c]) for c in range(3)], 1); m = [0, *cat, len(X)]
    for a, b in zip(m, m[1:]):      # không nối xuyên qua chỗ cắt máy: dáng hai bên không liên quan, khuất thì giữ dáng của chính cú đó
        o = ok[a:b]
        if o.any() and not (o[0] and o[-1]): q = np.arange(b-a); Y[a:b] = np.stack([np.interp(q, q[o], X[a:b][o, c]) for c in range(3)], 1)
    return Y


def _muot(X, tin, nam=None):
    """Khử rung: lọc trung vị bỏ khung nhảy vọt rồi làm êm. Khớp đang gần như đứng yên hoặc tin thấp thì êm nhiều, khớp vung nhanh thì giữ đúng nhịp."""
    from scipy.ndimage import gaussian_filter1d, median_filter
    Y = median_filter(X, (5, 1), mode='nearest'); d = np.linalg.norm(X-Y, axis=1, keepdims=True); X = np.where(d > .08, Y, X); a, b = gaussian_filter1d(X, 1.1, axis=0, mode='nearest'), gaussian_filter1d(X, 3.2, axis=0, mode='nearest')
    if len(X) < 3: return a
    v = np.linalg.norm(np.gradient(b, axis=0), axis=1)*24; w = np.clip((np.nan_to_num(tin)-.3)/.5, 0, 1)*np.clip((v-.12)/.5, 0, 1)
    w = gaussian_filter1d(w, 2., mode='nearest')[:, None]; ra = a*w+b*(1-w); doan = (np.nan_to_num(tin) < .33) & (nam if nam is not None else False)
    if doan.mean() < .02: return ra
    k = gaussian_filter1d(doan*1., 2.5, mode='nearest')[:, None]; return ra*(1-k)+gaussian_filter1d(X, 9., axis=0, mode='nearest')*k      # khớp bị che hẳn, chỉ là chỗ đoán: đang ngồi, nằm thì đoán bừa vài khung không được thành cú giật (đang chạy thì chân khuất thoáng qua vẫn phải giữ nhịp)


def _cat_may(tep, n):
    """Khung mà video cắt sang cú máy khác (trường cu, bat_dau của bộ bắt động tác). Thiếu hoặc sai thì coi như một cú."""
    try: dau = float(tep.get('bat_dau') or 0); ra = {round((float(c['tu'])-dau)*24) for c in tep.get('cu') or []}
    except (TypeError, ValueError, KeyError, AttributeError, OverflowError): return []
    return sorted(i for i in ra if 1 < i < n-1)


def _tung_cu(X, tin, cat, nam=None):
    """Làm mượt riêng từng cú máy, không kéo dáng trước chỗ cắt lẫn vào dáng sau."""
    m = [0, *cat, len(X)]; return np.concatenate([_muot(X[a:b], tin[a:b], None if nam is None else nam[a:b]) for a, b in zip(m, m[1:])])


def _khoang(m):
    """Các quãng liền True: [(đầu, cuối)]."""
    d = np.flatnonzero(np.diff(np.r_[False, np.asarray(m, bool), False].astype(int))); return [(int(a), int(b)) for a, b in zip(d[::2], d[1::2])]


def _quang(ds, tep, n):
    """Danh sách {tu, den} (giây của video) -> mảng bật tắt từng khung."""
    ra = np.zeros(n, bool)
    try:
        dau = float(tep.get('bat_dau') or 0)
        for c in ds or []: ra[max(0, round((float(c['tu'])-dau)*24)):max(0, round((float(c['den'])-dau)*24))] = True
    except (TypeError, ValueError, KeyError, AttributeError, OverflowError): return np.zeros(n, bool)
    return ra


def _noi_huong(P, goc, cat):
    """Sau chỗ cắt, hướng người được đo theo máy quay mới. Người thì không tự xoay: quay cả đoạn sau về hướng đang đứng. -> (P, goc, [(khung, độ lệch)])."""
    if not cat: return P, goc, []
    P = P.copy(); goc = None if goc is None else goc.copy(); doi = []
    def huong(a, b): v = (P[a:b, HONG[0]]-P[a:b, HONG[1]]+P[a:b, VAI[0]]-P[a:b, VAI[1]]).mean(0); return math.atan2(v[1], v[0])
    for i in cat:
        g = (huong(i, min(i+4, len(P)))-huong(max(0, i-4), i)+math.pi) % (2*math.pi)-math.pi
        if abs(g) < math.radians(12): continue
        Z = quanh(LEN, -g); P[i:] = nhan(np.broadcast_to(Z, (*P[i:].shape[:2], 3, 3)), P[i:]); doi.append((i, math.degrees(g)))
        if goc is not None: goc[i:] = nhan(np.broadcast_to(Z, (len(goc)-i, 3, 3)), goc[i:]-goc[i])+goc[i]
    return P, goc, doi


def _day(v, n, k):
    """Mảng (n, k) từ danh sách mỗi khung k số hoặc null; khung thiếu là NaN. Sai khuôn thì None."""
    if not isinstance(v, list): return None
    ra = np.full((n, k), np.nan)
    for i, q in enumerate(v[:n]):
        if isinstance(q, list) and len(q) == k and all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in q): ra[i] = q
    return ra if np.isfinite(ra[:, 0]).sum() >= 3 else None


NGHI = A((.2, .15, .2, .25, .3))      # bàn tay thả lỏng


def _ngon(tep, n):
    """Ngón tay bắt từ video -> {'T': (n, 6) kênh ngon_*}. Khung không thấy tay: giữ dáng cũ một lát rồi thả lỏng."""
    from scipy.ndimage import gaussian_filter1d, median_filter
    ra = {}; g = tep.get('ngon')
    for t in 'TP' if isinstance(g, dict) else '':
        q = _day(g.get(('P' if t == 'T' else 'T') if tep.get('guong') else t), n, 6)
        if q is None: continue
        ok = np.isfinite(q[:, 0]) & (np.nan_to_num(q[:, 5]) >= .3); i = np.flatnonzero(ok)
        if len(i) < 3: continue
        v = np.stack([np.interp(np.arange(n), i, q[i, c]) for c in range(5)], 1); v = median_filter(v, (7, 1), mode='nearest')
        v = muot((v-.12)/.66)      # rõ dáng: gần duỗi thì duỗi hẳn, gần nắm thì nắm hẳn
        xa = np.abs(np.arange(n)[:, None]-i[None]).min(1) if n*len(i) < 4e7 else np.zeros(n); w = np.clip((xa-10)/12., 0, 1)[:, None]; v = gaussian_filter1d(v*(1-w)+NGHI*w, 1.2, axis=0, mode='nearest')
        ra[t] = np.c_[np.clip(v[:, 0]*1.2, 0, 1.1), v[:, 1:], np.clip(1-v[:, 1:].max(1)*3, 0, 1)*.35]
    return ra


def _net_mat(tep, n):
    """Nét mặt bắt từ video -> {nút: (n,)}; khung không thấy mặt thì về 0."""
    g = tep.get('net_mat'); ten = g.get('nut') if isinstance(g, dict) else None
    if not isinstance(ten, list) or not all(isinstance(x, str) for x in ten): return {}
    q = _day(g.get('gia_tri'), n, len(ten)); duoc = ('may', 'cuoi', 'ham', 'tron', 'nham_mat', 'nhin_x', 'nhin_z', 'buon')
    return {} if q is None else {k: np.clip(np.nan_to_num(q[:, i]), -1, 1)*(-1 if k == 'nhin_x' and tep.get('guong') else 1) for i, k in enumerate(ten) if k in duoc}


def doc(tep):
    """Đường dẫn hoặc dict -> dict(P (n, 33, 3) mét hệ app đã sạch, goc (n, 3) hoặc None, tin, ten, bpm, nhip_dau, lap, ghi_chu [câu nhắc])."""
    ten = 'tệp động tác'
    if not isinstance(tep, dict):
        ten = os.path.basename(str(tep))
        if os.path.getsize(tep) > 200e6: raise LoiTep(f'{ten} quá lớn')
        try:
            with open(tep, encoding='utf-8') as f: tep = json.load(f)
        except (ValueError, UnicodeDecodeError): raise LoiTep(f'{ten} hỏng hoặc không phải JSON') from None
    Q, goc = _khuon(tep, ten); nhac = []; tin = np.nan_to_num(Q[..., 3]); P = Q[..., :3]
    if tep['he_truc'] == 'anh': P = np.stack([P[..., 0], P[..., 2], -P[..., 1]], -1); goc = None if goc is None else np.stack([goc[:, 0], goc[:, 2], -goc[:, 1]], 1)
    if tep.get('guong'):
        doi = np.arange(33); doi[1:7] = [4, 5, 6, 1, 2, 3]
        for a in range(7, 33, 2): doi[a], doi[a+1] = a+1, a
        P = P[:, doi]*(-1, 1, 1); tin = tin[:, doi]; goc = None if goc is None else goc*(-1, 1, 1)
    mat = ((tin[:, VAI] < .3).all(1) | (tin[:, HONG] < .3).all(1))      # mất hẳn người
    if mat.all(): raise LoiTep(f'{ten} không thấy rõ người ở khung nào')
    kq = _khoang(mat); nua = _quang(tep.get('nua_tren'), tep, len(P))
    if kq and kq[0][0] == 0 and kq[0][1] > 48: raise LoiTep(f'{ten}: người khuất quá lâu ngay từ đầu')
    if kq and kq[-1][1] == len(P) and kq[-1][1]-kq[-1][0] > 48:
        cat = kq[-1][0]; nhac.append(f'từ giây {cat/24:.1f} người khuất quá lâu nên chỉ lấy tới đó'); P, tin, mat, nua = P[:cat], tin[:cat], mat[:cat], nua[:cat]; goc = None if goc is None else goc[:cat]
    P, tin = P.copy(), tin.copy()
    for a, b in _khoang(mat):
        if b-a <= 48: continue
        nhac.append(f'từ giây {a/24:.1f} tới {b/24:.1f} người khuất nên nhân vật đứng giữ dáng'); P[a:b-10] = P[a-1]; tin[a:b-10] = np.minimum(tin[a-1], .5); mat[a:b-10] = False
        if goc is not None: goc = goc.copy(); goc[a:b-10] = goc[a-1]
    tin = np.where(mat[:, None], 0, tin); R = np.zeros_like(P); thieu = []; cat_may = _cat_may(tep, len(P)); nam = None
    if goc is not None:      # khung nào hông thấp hơn hẳn bề dài chân: đang ngồi, quỳ, nằm
        dai = np.nanmedian(np.linalg.norm(P[:, [23, 24]]-P[:, [25, 26]], axis=2)+np.linalg.norm(P[:, [25, 26]]-P[:, [27, 28]], axis=2)); nam = np.nan_to_num(goc[:, 2], nan=9.) < .78*dai
    for c in range(33):
        x = _bu(P[:, c], tin[:, c], cat_may)
        if x is None: thieu.append(c)
        else: R[:, c] = _tung_cu(x, tin[:, c], cat_may, nam)
    can = {*VAI, *HONG}
    if can & set(thieu): raise LoiTep(f'{ten} thiếu hẳn vai hoặc hông')
    lay_ = {13: (11, .30), 14: (12, .30), 25: (23, .42), 26: (24, .42)}; co = np.linalg.norm(R[:, VAI].mean(1)-R[:, HONG].mean(1), axis=1); u = float(np.median(co)); duoi = A((0, 0, -1.))
    for c, (cha, k) in lay_.items():
        if c in thieu: R[:, c] = R[:, cha]+duoi*k*u*1.9
    for c, cha, v in ((15, 13, (0, 0, -.5)), (16, 14, (0, 0, -.5)), (27, 25, (0, 0, -.8)), (28, 26, (0, 0, -.8)), (17, 15, (0, 0, -.15)), (18, 16, (0, 0, -.15)), (19, 15, (0, -.03, -.16)), (20, 16, (0, -.03, -.16)), (21, 15, (0, -.08, -.08)), (22, 16, (0, -.08, -.08)), (29, 27, (0, .06, -.08)), (30, 28, (0, .06, -.08)), (31, 27, (0, -.24, -.10)), (32, 28, (0, -.24, -.10))):
        if c in thieu: R[:, c] = R[:, cha]+A(v)*u*2
    if any(c in thieu for c in (0, 7, 8)):
        g = R[:, VAI].mean(1); t = chuan(np.cross(R[:, 11]-R[:, 12], g-R[:, HONG].mean(1))); R[:, 0] = g+(0, 0, .5*u)+t*.2*u; R[:, 7] = g+(0, 0, .5*u)+chuan(R[:, 11]-R[:, 12])*.15*u; R[:, 8] = 2*g+(0, 0, 1.0*u)-R[:, 7]
    if len(thieu) > 12: nhac.append('nhiều khớp không thấy trong cả đoạn, dáng chỉ gần đúng')
    if goc is not None:
        ok = np.isfinite(goc).all(1); goc = np.stack([np.interp(np.arange(len(goc)), np.flatnonzero(ok), goc[ok, c]) for c in range(3)], 1) if ok.any() else None
        if goc is not None:
            goc = goc.copy()
            for i in cat_may: goc[i:, :2] += goc[i-1, :2]-goc[i, :2]      # qua chỗ cắt máy, đường đi bắt đầu lại từ gốc: nối tiếp chỗ đang đứng. Độ cao thì không nối: cú nào cũng đã tính từ sàn
            m = [0, *cat_may, len(goc)]
            for a, b in zip(m[1:], m[2:]):      # cú chưa tới một giây mà chân chỉ là đoán (bị che): bộ bắt dáng chưa kịp ổn định, giữ chân và tầm hông của cú trước
                if b-a < 24 and np.median(tin[a:b][:, CO_CHAN]) <= .32: goc[a:b, 2] = goc[a-1, 2]; h = R[:, HONG].mean(1); R[a:b, 25:33] = (R[a-1, 25:33]-h[a-1])+h[a:b, None]
            ngoi = []      # người ngồi qua nhiều cú máy: chân bị che mỗi cú một khác nên tầm hông đoán lệch nhau; cùng đang ngồi (có đùi nằm ngang) thì lấy một tầm chung, tầm thấp
            for a, b in zip(m, m[1:]):
                dui = [np.median(np.abs(R[a:b, g_, 2]-R[a:b, h_, 2])/np.maximum(np.linalg.norm(R[a:b, g_]-R[a:b, h_], axis=1), .05)) for h_, g_ in zip(HONG, GOI)]; z_ = goc[a:b, 2]
                if min(dui) < .45 and .25 < np.median(z_) < .9 and np.ptp(np.percentile(z_, (10, 90))) < .15: ngoi.append((a, b, float(np.median(z_))))
            for a, b, z_ in ngoi:
                if z_-min(q[2] for q in ngoi) < .25: goc[a:b, 2] += min(q[2] for q in ngoi)-z_
            goc = _tung_cu(goc, np.ones(len(goc)), cat_may)
    R, goc, doi = _noi_huong(R, goc, cat_may)
    if doi: nhac.append('video đổi góc máy: '+', '.join(f'giây {i/24:.1f} lệch {g:.0f} độ' for i, g in doi)+'. Nhân vật vẫn đứng nguyên hướng, muốn giống video thì đổi chỗ đặt máy ở đúng giây đó')
    for a, b in _khoang(nua):      # chân bị bàn, người khác che mà còn trong hình (tin từ 0,16) thì dáng đoán vẫn dùng được; chỉ chân nằm ngoài hình (tin dưới 0,05) mới cho đứng vững
        if tin[a:b][:, CO_CHAN].mean() > .1: nua[a:b] = False
    return dict(P=R, goc=goc, tin=tin, cat=cat_may, nua=nua, ngon=_ngon(tep, len(R)), net_mat=_net_mat(tep, len(R)), ten=str(tep.get('ten') or ten)[:80], bpm=tep.get('bpm'), nhip_dau=float(tep.get('nhip_dau') or 0), lap=bool(tep.get('lap')), ghi_chu=nhac)


def _khung3(x, z):
    """Trục x (sang trái), z (lên) -> ma trận xoay so với dáng đứng nhìn về -Y."""
    z = chuan(z); x = chuan(x-z*(x*z).sum(-1, keepdims=True)); return np.stack([x, np.cross(z, x), z], -1)


def _tru(F, chan):
    """Chân nào đang trụ. F (n, 4, 3): gót trái, gót phải, mũi trái, mũi phải trong không gian. Gót hoặc mũi ở sát sàn và gần như đứng yên là trụ; mốc đo theo chính tốc độ vung chân của đoạn này."""
    from scipy.ndimage import gaussian_filter1d, minimum_filter1d
    n = len(F); X = gaussian_filter1d(F, 1.6, axis=0, mode='nearest'); v = np.linalg.norm(np.gradient(X[..., :2], axis=0), axis=2)*24/chan; z = X[..., 2]
    san = gaussian_filter1d(minimum_filter1d(z.min(1), 31, mode='nearest'), 8, mode='nearest'); cao = (z-san[:, None])/chan; moc = float(np.clip(.3*np.percentile(v, 92), .45, 2.6))
    vao, giu = (cao < .09) & (v < moc), (cao < .15) & (v < 1.5*moc); ra = np.zeros((n, 2), bool)
    for j in (0, 1):
        a, b = vao[:, j] | vao[:, j+2], giu[:, j] | giu[:, j+2]
        for u, w in _khoang(b): ra[u:w, j] = a[u:w].any()      # đã trụ thì giữ tới khi nhấc hẳn
    return ra


def _di_theo_chan(ban, thap, Q, chan):
    """Đường đi suy từ bàn chân: chân thấp nhất đứng yên, thân dời ngược lại."""
    from scipy.ndimage import gaussian_filter1d
    cao = np.stack([np.minimum(Q[:, GOT[i], 2], Q[:, NGON_CHAN[i], 2])-thap for i in (0, 1)], 1)/chan; w = np.exp(-cao/.03); w = gaussian_filter1d(w/w.sum(1, keepdims=True), 1.2, axis=0, mode='nearest'); vb = np.diff(ban, axis=0); dv = -(vb*((w[1:]+w[:-1])/2)[..., None]).sum(1); g = np.concatenate([np.zeros((1, 3)), np.cumsum(dv, 0)]); g[:, 2] = -thap; return g


def cham_dat(d):
    """Chân nào đang chạm đất, và đường đi của giữa hai hông (n, 3) trong không gian."""
    from scipy.ndimage import gaussian_filter1d
    P = d['P']; n = len(P); H = P[:, HONG].mean(1); Q = P-H[:, None]; chan = float(np.median([np.linalg.norm(P[:, a]-P[:, b], axis=1)+np.linalg.norm(P[:, b]-P[:, c], axis=1) for a, b, c in ((23, 25, 27), (24, 26, 28))]))
    ban = np.stack([(Q[:, GOT[i]]+Q[:, NGON_CHAN[i]])/2 for i in (0, 1)], 1); thap = np.minimum(np.minimum(Q[:, GOT[0], 2], Q[:, NGON_CHAN[0], 2]), np.minimum(Q[:, GOT[1], 2], Q[:, NGON_CHAN[1], 2]))
    if d['goc'] is not None:
        g = d['goc'].copy(); day = g[:, 2]+thap; g[:, 2] -= np.percentile(day, 12); goi_ = lambda g: _tru(g[:, None]+Q[:, [*GOT, *NGON_CHAN]], chan); cham = goi_(g); cao = (g[:, 2]+thap)/chan
        # chân nào sát đất cũng trôi theo thân (chạy thẳng về phía máy, người nhỏ: bộ bắt dáng thấy thiếu độ vung chân) thì đi theo bước chân, thà đi ngắn hơn còn hơn trượt
        if cham.any(1).mean() < .25 and (cao < .06).mean() > .3:
            d['ghi_chu'].append('chân chạy không khớp quãng đường trong video nên đường đi lấy theo bước chân, ngắn hơn bản gốc'); g[:, :2] = _di_theo_chan(ban, thap, Q, chan)[:, :2]; cham = goi_(g)
        return cham, g, chan
    # không có đường đi: chân thấp nhất coi như đang trụ, thân dời ngược lại để chân đó đứng yên
    g = _di_theo_chan(ban, thap, Q, chan); cao = np.stack([np.minimum(Q[:, GOT[i], 2], Q[:, NGON_CHAN[i], 2])-thap for i in (0, 1)], 1)/chan
    # nhảy: hông vọt lên nhanh cùng lúc cả hai chân duỗi thì cả người rời đất, độ cao theo đường ném
    return (cao < .08) & (np.linalg.norm(np.gradient(g[:, None]+ban, axis=0)[..., :2], axis=2)*24/chan < 1.1), g, chan


def _cham_lien(cham):
    """Bỏ nhấp nháy: nhấc dưới 4 khung coi như vẫn chạm, chạm dưới 3 khung coi như lướt qua."""
    cham = cham.copy()
    for j in range(cham.shape[1]):
        for a, b in _khoang(~cham[:, j]):
            if b-a < 4 and a > 0 and b < len(cham): cham[a:b, j] = True
        for a, b in _khoang(cham[:, j]):
            if b-a < 3: cham[a:b, j] = False
    return cham


def _ghim(c, cham, yc=None, ban=.15, xoay=.55, thap=None):
    """Bàn chân đang trụ đứng yên một chỗ, mũi chân không quay. Trôi hoặc xoay quá xa thì là bước nhỏ: nhấc hẳn chân, đặt sang chỗ mới, không lết, không xoay tít trên sàn.
    c (n, 3) chỗ bàn chân, yc (n,) hướng mũi chân (rad); không đưa yc thì chỉ trả chỗ bàn chân. thap: khung nào đang ngồi, nằm; lúc đó chân không bước nên chỉ nhúc nhích khi lệch hẳn."""
    chi_cho = yc is None; c, yc = c.copy(), np.zeros(len(c)) if chi_cho else yc.copy(); n = len(c)
    for a, b in _khoang(cham):
        moc = []; i = a; k_ = 2.2 if thap is not None and thap[a:b].mean() > .6 else 1.; giua = lambda i, k: (np.median(c[i:k, :2], 0), float(np.median(yc[i:k])))
        while i < b:
            k = i
            while k+1 < b and np.linalg.norm(c[k+1, :2]-np.median(c[i:k+1, :2], 0)) < ban*k_ and abs(yc[k+1]-np.median(yc[i:k+1])) < xoay*k_: k += 1
            moc.append((i, k+1, *giua(i, k+1))); i = k+1
        if len(moc) > 1: moc = [q for q in moc if q[1]-q[0] >= 8] or [(a, b, *giua(a, b))]      # chỗ đứng chưa tới một phần ba giây là nhiễu, không phải bước
        d0, d1 = moc[0][2]-c[a, :2], moc[-1][2]-c[b-1, :2]; y0, y1 = moc[0][3]-yc[a], moc[-1][3]-yc[b-1]; c[a:b, 2] = 0
        for x, (i, k, q, y) in enumerate(moc): o = slice(a if x == 0 else i, b if x == len(moc)-1 else moc[x+1][0]); c[o, :2] = q; yc[o] = y
        for (_, _, q0, g0), (i, _, q1, g1) in zip(moc, moc[1:]):      # bước nhỏ 9 khung: nhấc lên rồi mới đưa đi, đặt xuống rồi mới thôi
            u, v = max(a, i-4), min(b, i+5); x = np.linspace(0, 1, v-u); w = muot((x-.2)/.6); c[u:v, :2] = q0+(q1-q0)*w[:, None]; yc[u:v] = g0+(g1-g0)*w; c[u:v, 2] = .085*np.sin(x*math.pi)**.7
        for i in range(1, 6):      # vào, ra chỗ ghim êm
            w = 1-muot(i/6)
            if a-i >= 0 and not cham[a-i]: c[a-i, :2] += d0*w; yc[a-i] += y0*w
            if b-1+i < n and not cham[b-1+i]: c[b-1+i, :2] += d1*w; yc[b-1+i] += y1*w
    for a, b in _khoang(~cham):      # chân đưa đi thì phải rời sàn: dữ liệu nhiễu hay ước thấp, thành ra quét mũi giày
        nam = thap is not None and thap[a:b].mean() >= .5
        if b-a >= 4 and np.ptp(c[a:b, :2], axis=0).max() > (.2 if nam else .08): c[a:b, 2] = np.maximum(c[a:b, 2], .06*np.sin((np.arange(b-a)+1)/(b-a+1)*math.pi)**.7)
    return c if chi_cho else (c, yc)


class KenhNgoai:
    kieu, truot, can, mem, nhom, giu_cuoi = 'muot', False, False, 0., '', True
    def __init__(s, d, b, K, bpm): s.ten = s.ta = d['ten']; s.b, s.duong, s.mocs, s.kieu_moc, s.mat, s.di = b, K, {}, [], (), (0, 0, 0); s.bpm, s.lap, s.nhip = bpm, d['lap'], float(b[-1])
    def lay(s, k, x, thay=None): x = np.asarray(x, float); x = np.mod(x, s.nhip) if s.lap else np.clip(x, 0, s.nhip); V = s.duong[k]; return np.stack([np.interp(x, s.b, V[:, i]) for i in range(V.shape[1])], 1)


def _goc_gap(u, m, be, dau, han, s=2.):
    """Khuỷu, gối chĩa về đâu: góc quanh trục gốc-ngọn so với hướng gập tự nhiên be. Tay chân gần thẳng thì hướng này vô nghĩa (nhiễu vài xăng ti mét là quay vòng)
    nên kéo dần về hướng tự nhiên; làm êm trên véc tơ, không trên góc, để nhiễu không làm quay vòng."""
    dai = np.linalg.norm(u, axis=1); u = chuan(u); vg = lambda q: q-u*(q*u).sum(1, keepdims=True); a = chuan(vg(be)); b = vg(m)
    z = np.stack([(a*b).sum(1)+.05*dai, (np.cross(a, b)*u).sum(1)], 1); z = em(z, s); g = np.degrees(np.unwrap(np.arctan2(z[:, 1], z[:, 0])))*dau; g -= 360*np.round(np.median(g)/360); return em(np.clip(g, -han, han), 1)[:, None]


def _ham_xoay(v, do=18.):
    """Hướng đổi không quá do độ mỗi khung: lòng bàn tay bắt nhầm mặt trong một khung thì xoay qua êm chứ không bật."""
    v = chuan(v).copy(); m = math.radians(do)
    for i in range(1, len(v)):
        c = float(np.clip(v[i-1]@v[i], -1, 1)); g = math.acos(c)
        if g > m: t = v[i]-v[i-1]*c; l = np.linalg.norm(t); t = t/l if l > 1e-6 else chuan(np.cross(v[i-1], LEN+TRAI*.3)); v[i] = v[i-1]*math.cos(m)+t*math.sin(m)
    return v


def bo_co_goi(d, han=105.):
    """Người mặc váy co gối sát ngực (ngồi bó gối, co chân ngồi dậy) thì vải không còn chỗ nằm, váy tốc ngược. Quãng nào đùi nâng quá han độ so với thân thì giữ dáng ngay trước quãng đó rồi nối sang dáng sau quãng. Trả về (bản mới, có phải giữ quãng nào không); cả tệp đều co thì báo lỗi."""
    P = d['P']; n = len(P); x = chuan(P[:, HONG].mean(1)-P[:, VAI].mean(1)); goc = np.max([np.degrees(np.arccos(np.clip((chuan(P[:, GOI[j]]-P[:, HONG[j]])*x).sum(1), -1, 1))) for j in (0, 1)], 0)
    co = np.convolve(goc > han, np.ones(13), 'same') > 0
    if not co.any(): return d, False
    tot = np.flatnonzero(~co)
    if len(tot) < 6: raise ValueError('động tác này co gối sát ngực suốt, người mặc váy không làm được. Dùng động tác khác, hoặc cho nhân vật mặc quần')
    xa = tot[np.clip(np.searchsorted(tot, np.arange(n), 'right')-1, 0, len(tot)-1)]; sau = tot[np.clip(np.searchsorted(tot, np.arange(n)), 0, len(tot)-1)]; con = sau-np.arange(n); w = np.where(sau > xa, 1-muot(np.clip(con/10, 0, 1)), 0.)      # đứng yên ở dáng trước, 10 khung cuối mới sang dáng sau
    ra = dict(d)
    for k, v in d.items():
        if isinstance(v, np.ndarray) and len(v) == n and v.dtype.kind == 'f': u = w.reshape(-1, *[1]*(v.ndim-1)); ra[k] = np.where(co.reshape(u.shape), v[xa]*(1-u)+v[sau]*u, v)
    return ra, True


def kenh(d, X, giu_cho=True):
    """Đổi sang kênh tư thế của bộ xương X. giu_cho: hông dời theo video; False thì nhảy tại chỗ."""
    from nv_ghep import goc_cnx
    P = d['P']; n = len(P); cham, g, L = cham_dat(d); cham = _cham_lien(cham); T, F = (lambda i: P[:, i]), {}; hg, va = P[:, HONG].mean(1), P[:, VAI].mean(1)
    u = va-hg; dui = P[:, GOI].mean(1)-hg; l = np.linalg.norm(u, axis=1); mo = np.degrees(np.arccos(np.clip((u*dui).sum(1)/(l*np.linalg.norm(dui, axis=1)+1e-6), -1, 1)))
    # nằm, chống đẩy (thân ngả ngang, hông thấp, thân với đùi mở ra): chậu ngả theo thân, không thì cả độ ngả dồn vào cột sống, lưng cong, vai nhô khỏi sàn
    nam = em(muot((np.degrees(np.arccos(np.clip(u[:, 2]/(l+1e-6), -1, 1)))-45)/35)*(1-muot((g[:, 2]/L-.5)/.2))*muot((mo-90)/30), 3)[:, None]; k = .35+.6*nam
    Gh = _khung3(P[:, 23]-P[:, 24], u*k+A((0, 0, 1.))*l[:, None]*(1-k)); Gn = _khung3(P[:, 11]-P[:, 12], va-hg); tai = P[:, 7]-P[:, 8]; ng = P[:, 0]-(P[:, 7]+P[:, 8])/2; ng = chuan(ng); y = -ng; x = chuan(tai-y*(tai*y).sum(1, keepdims=True)); Gd = np.stack([x, y, np.cross(x, y)], -1)@quanh(TRAI, math.radians(-8))
    yaw = np.unwrap(np.arctan2(Gh[:, 1, 0], Gh[:, 0, 0])); yaw0 = yaw[0]; Z0 = quanh(LEN, -yaw0); g = nhan(np.broadcast_to(Z0, (n, 3, 3)), g-g[0]*(1, 1, 0)); xo = lambda M: Z0@M; Gh, Gn, Gd = xo(Gh), xo(Gn), xo(Gd); V = nhan(np.broadcast_to(Z0, (n, 33, 3, 3)), P-hg[:, None])
    co_ban = float(np.median([np.linalg.norm(P[:, c]-(P[:, a]+P[:, b])/2, axis=1)*.5 for a, b, c in ((29, 31, 27), (30, 32, 28))]))
    # tầm đứng: cả đoạn chỉ ngồi, quỳ hay nằm thì hông chưa bao giờ lên tới đó, phải tính từ bề dài chân chứ không lấy chỗ cao nhất trong đoạn
    dung = np.percentile(g[:, 2], 85); dung = dung if dung > 1.01*(L+co_ban) else 1.08*(L+co_ban);      # đo trên 23 người quay thật: đứng, đi, chạy từ 1,06 trở lên, ngồi dưới 0,96
    he = np.stack([g[:, 0], -g[:, 1], g[:, 2]-dung], 1)/L; san = dung-L*1.0
    if not giu_cho: he[:, :2] -= em(he[:, :2], 36)
    K = {'hong': he.copy(), 'hong_x': goc_cnx(Gh), 'lung': goc_cnx(T_(Gh)@Gn), 'dau': np.clip(goc_cnx(T_(Gn)@Gd), -65, 65), 'giu_dau': np.zeros((n, 1))}
    thap_ = em((K['hong'][:, 2] < -.3)*1., 4) > .5      # đang ngồi, quỳ, nằm, chống đẩy
    for j in (0, 1):
        ban_ = (g+V[:, CO_CHAN[j]])[:, :2]/L
        for a_, b_ in _khoang(~cham[:, j]):      # chân để trên sàn mà dữ liệu rung nên tưởng nhấc: hai bên quãng đó vẫn đứng gần một chỗ thì coi như chưa nhấc
            if a_ > 0 and b_ < n and b_-a_ < 16 and thap_[a_:b_].all() and np.linalg.norm(ban_[a_-1]-ban_[b_]) < .35: cham[a_:b_, j] = True
    N = Gn @ np.stack([TRAI, TRUOC, LEN], 1)[None]; hx = float(np.median(np.linalg.norm(P[:, 23]-P[:, 24], axis=1)))/2
    for j, t in enumerate('TP'):
        sg = BEN[t]; a, m, e = V[:, VAI[j]], V[:, KHUYU[j]], V[:, CO_TAY[j]]; l = float(np.median(np.linalg.norm(m-a, axis=1)+np.linalg.norm(e-m, axis=1))); w = nhan(T_(N), chuan(e-a))*np.clip(np.linalg.norm(e-a, axis=1)/l, 0, 1)[:, None]; K['tay_'+t] = w*(sg, 1, 1)
        be = nhan(N, np.broadcast_to(A((sg*.42, -.62, -.62)), (n, 3))); K['khuyu_'+t] = _goc_gap(e-a, m-a, be, -sg, 150)
        f = V[:, TRO[j]]*.5+V[:, UT[j]]*.5-e; n_ = np.cross(V[:, TRO[j]]-e, V[:, UT[j]]-e)*(-sg); K['long_'+t] = em(_ham_xoay(nhan(T_(N), chuan(em(n_, 3)+.6*em(n_, 15)))), 1)*(sg, 1, 1); f = chuan(f); c = np.clip((f*chuan(e-m)).sum(1), -1, 1); K['huong_'+t] = em(_ham_xoay(nhan(T_(N), chuan(em(f, 2)))), 1)*(sg, 1, 1); h_, l_ = (K[q+t]*(sg, 1, 1) for q in ('huong_', 'long_')); h_ = chuan(h_); l_ = l_-h_*(l_*h_).sum(1, keepdims=True); K['long_'+t] = _ham_xoay(em(l_, 1))*(sg, 1, 1); K['ngon_'+t] = d['ngon'][t] if t in d.get('ngon', {}) else np.tile(A((*NGHI, .1)), (n, 1))
        # chân: chỗ bàn chân trên sàn, tính theo bề dài chân
        W = g+V[:, CO_CHAN[j]]; got, mui = g+V[:, GOT[j]], g+V[:, NGON_CHAN[j]]; day = np.minimum(got[:, 2], mui[:, 2])-san; f = mui-got; pit = np.degrees(np.arctan2(-f[:, 2], np.maximum(np.linalg.norm(f[:, :2], axis=1), 1e-3))); nen = np.percentile(pit, 40) if cham[:, j].any() else 0.; pit = pit-np.median(pit[cham[:, j]]) if cham[:, j].sum() > 5 else pit-nen; hh = nhan(Gh, np.broadcast_to(TRUOC, (n, 3)))*A((1, 1, 0.)); l_ = np.linalg.norm(f, axis=1, keepdims=True); fh = em(f*A((1, 1, 0.))+hh*(l_-np.linalg.norm(f[:, :2], axis=1, keepdims=True)), 2); yc = np.unwrap(np.arctan2(fh[:, 0], -fh[:, 1])); z = np.maximum(day-np.percentile(day[cham[:, j]], 50) if cham[:, j].sum() > 3 else day-day.min(), 0); z = np.where(cham[:, j], 0, z); z = em(z, 1)
        yc = _ghim(np.zeros((n, 3)), cham[:, j], yc, 9., thap=thap_)[1]      # đang trụ thì mũi chân đứng yên; chỗ bàn chân tính theo hướng đã yên đó
        dk = np.stack([np.sin(yc), -np.cos(yc)], 1); ng_ = lambda q: float(np.median(np.linalg.norm((q-W)[:, :2], axis=1))); pit = em(np.where(cham[:, j], np.sign(pit)*np.maximum(abs(pit)-10, 0), pit), 2); nhac = muot((pit+2)/8)[:, None]      # nhấc gót thì mũi chân là chỗ tựa, không thì gót
        W = np.c_[(mui[:, :2]-dk*ng_(mui))*nhac+(got[:, :2]+dk*ng_(got))*(1-nhac), W[:, 2]]
        K['chan_'+t] = np.stack([sg*(W[:, 0]-sg*hx)/L, -W[:, 1]/L, z/L], 1); K['ban_'+t] = np.stack([np.clip(pit, -35, 60), sg*np.degrees(em(yc, 1))], 1); hip, goi, co = V[:, HONG[j]], V[:, GOI[j]], V[:, CO_CHAN[j]]
        Zf = np.stack([np.sin(yc), -np.cos(yc), 0*yc], 1); K['goi_'+t] = _goc_gap(co-hip, goi-hip, huong_goi(Zf, Gh, TRUOC, chuan(co-hip)), -sg, 70)
    if not giu_cho:
        for t in 'TP': c = K['chan_'+t]; c0 = g[:, :2]/L; c[:, 0] -= BEN[t]*em(c0[:, :1], 36)[:, 0]; c[:, 1] += em(c0[:, 1:], 36)[:, 0]
    nua = d.get('nua'); nua = nua if nua is not None and nua.any() else None
    if nua is not None:      # chỉ thấy nửa người trên: chân là đoán, cho đứng vững dưới hông
        w = np.zeros((n, 1)); w[nua] = 1; w = em(w, 4); h0 = K['hong'].copy(); C0 = {q+t: np.zeros_like(K[q+t]) for q in ('chan_', 'ban_', 'goi_') for t in 'TP'}
        for a, b in _khoang(nua):
            x = np.median(h0[a:b, :2], 0); ke = [i for i in (*range(b+6, min(b+30, n)), *range(max(a-30, 0), a-6)) if not nua[i]]; ngoi = len(ke) > 5 and np.median(K['hong'][ke, 2]) < -.2      # ngay trước hoặc sau đó đang ngồi: quãng không thấy chân cũng ngồi như vậy
            hk = np.median(K['hong'][ke], 0) if ngoi else A((0, 0, -.01)); h0[a:b] = (*x, hk[2])
            for t in 'TP':
                lech = A((BEN[t]*(x[0]-hk[0]), x[1]-hk[1], 0)); C0['chan_'+t][a:b] = np.median(K['chan_'+t][ke], 0)+lech if ngoi else (BEN[t]*x[0]+.05, x[1], 0); C0['ban_'+t][a:b] = np.median(K['ban_'+t][ke], 0) if ngoi else (0., 8.); C0['goi_'+t][a:b] = np.median(K['goi_'+t][ke], 0) if ngoi else 0.
        xa = np.abs(np.arange(n)[:, None]-np.flatnonzero(nua)[None]).argmin(1); gan = np.flatnonzero(nua)[xa]; K['hong'] = K['hong']*(1-w)+h0[gan]*w
        for q, v in C0.items(): u = w if v.ndim == 2 else w[:, 0]; K[q] = K[q]*(1-u)+v[gan]*u
        cham = cham | nua[:, None]
    for t, j in (('T', 0), ('P', 1)):
        sg = BEN[t]; K['chan_'+t], y = _ghim(K['chan_'+t], cham[:, j], np.radians(K['ban_'+t][:, 1]), thap=thap_); K['ban_'+t][:, 1] = np.degrees(y)
    for i in d.get('cat') or []:      # chỗ cắt máy: dáng hai bên khác nhau, trộn trong gần nửa giây, hông không nhảy bậc
        cu_ = {q: v[i-1].copy() for q, v in K.items() if v.ndim == 2}
        for q, v in K.items():
            if v.ndim == 2 and not q.startswith(('ngon', 'chan', 'ban')): m = min(10, n-i); v[i:i+m] += (cu_[q]-v[i])*(1-muot((np.arange(m)+1)/(m+1)))[:, None]
        for t, cho in (('T', 0), ('P', 7)):      # bàn chân dời từng chân một: nhấc lên, để bằng, đặt sang chỗ mới. Cùng nhấc cả hai thì người ngồi bị ấn xuống cho chạm sàn, thành ra lết
            C, B = K['chan_'+t], K['ban_'+t]; xa = np.linalg.norm(cu_['chan_'+t][:2]-C[min(i+cho, n-1), :2]) > .04; cho = cho if xa else 0; a_ = min(i+cho, n); m = min(10, n-a_)
            C[i:a_], B[i:a_] = cu_['chan_'+t], cu_['ban_'+t]
            if m < 1: continue
            x = (np.arange(m)+1)/(m+1); w = (1-muot((x-.12)/.76))[:, None]; C[a_:a_+m] += (cu_['chan_'+t]-C[a_])*w; B[a_:a_+m] += (cu_['ban_'+t]-B[a_])*w
            if xa: u = np.sin(x*math.pi)**.6; C[a_:a_+m, 2] = np.maximum(C[a_:a_+m, 2], .09*u); B[a_:a_+m, 0] *= 1-.7*u
    bpm = float(d['bpm'] or 120); ra = KenhNgoai(d, np.arange(n)/24*bpm/60, K, bpm); ra.nut = d.get('net_mat') or {}; return ra


def ghi(P, tep=None, ten='', goc=None, tin=None, **k):
    """Ghi tệp đúng khuôn từ mảng (n, 33, 3) hệ app."""
    P = np.asarray(P, float); t = np.ones(P.shape[:2]) if tin is None else tin; d = dict(loai='ntv_dong_tac', phien_ban=1, ten=ten, fps=24, he_truc='app', khop=[[[*(round(float(v), 4) for v in q), round(float(w), 3)] for q, w in zip(f, s)] for f, s in zip(P, t)], **k)
    if goc is not None: d['goc'] = [[round(float(v), 4) for v in q] for q in goc]
    if tep:
        with open(tep, 'w', encoding='utf-8') as f: json.dump(d, f, ensure_ascii=False, separators=(',', ':'))
    return d


def tu_nhan_vat(X, R, pos, h, co=1.):
    """33 khớp của một nhân vật đang diễn, để tự kiểm vòng đi về. Trả về (P quanh hông, goc)."""
    v = X.vai_tro; Z = quanh(LEN, h); D = lambda i, p: R.diem(i, A(p, float)); d = v['dau']; c, k = X.tam_dau, X.co_mat; P = np.zeros((R.T, 33, 3)); m = X.mat['c']; P[:, 0] = D(d, c+(0, -1.05*k, -.1*k))
    for j, sg in enumerate((1, -1)):
        for i in ((1, 2, 3), (4, 5, 6))[j]: P[:, i] = D(d, m*(sg, 1, 1))
        t = 'TP'[j]; P[:, 7+j] = D(d, c+(sg*k, 0, -.1*k)); P[:, 9+j] = D(d, c+(sg*.3*k, -.95*k, -.5*k)); q, l = X.chi['tay_'+t], X.chi['chan_'+t]; P[:, 11+j], P[:, 13+j], P[:, 15+j] = R.P[:, q.tren], R.P[:, q.duoi], R.P[:, q.ban]; B, E = X.D[q.ban], X.C[q.ban]; u = chuan(E-B); n = X.long0[t]; f = TRUOC; b = X.do['ban_tay']
        P[:, 17+j], P[:, 19+j], P[:, 21+j] = D(q.ban, B+u*.55*b-f*.2*b), D(q.ban, B+u*.6*b+f*.2*b), D(q.ban, B+u*.3*b+f*.35*b); P[:, 23+j], P[:, 25+j], P[:, 27+j] = R.P[:, l.tren], R.P[:, l.duoi], R.P[:, l.ban]; P[:, 29+j] = D(l.ban, l.got_diem); P[:, 31+j] = D(l.ban, l.mui_diem)
    W = pos[:, None]+nhan(Z[:, None], P*co); g = W[:, [23, 24]].mean(1); return W-g[:, None], g
