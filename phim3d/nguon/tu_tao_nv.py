"""Nhân vật tự tạo từ công thức JSON (hợp đồng: TU_TAO.md, bảng tuỳ chọn: tuy_chon_nv.json).

    root = thu(ct, col)                # như thu.dung_thu, ngồi được lên mọi xe
    goc, root = xe_thu(ct, col)        # như thu.dung_xe_thu: thú trên xe bánh lớn của nó
    goc = xe(ct, col)                  # như xe_song.dung: xe biết nói

Ba hàm trên đi qua kho đệm (kho_dem.lay): khoá gồm mã nguồn và cả công thức, nên sửa công thức là dựng lại, không sửa thì nạp ngay.
Mọi thứ đặt lên mặt đều dò tia xuống bề mặt đã dựng nên vẫn khớp khi kết hợp các tuỳ chọn lạ."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from math import pi, sin, cos, sqrt, atan2
from scipy.spatial import cKDTree
import thu as T_
import xe_song as X_
from chung import vat_lieu, vat_the, mesh, Vector
from thu import A, ell, cap, smin, doi, buoc, nhieu, pha, tron_mau, tien, hop, ong, nhom, noi, lai_theo, hinh_non, bieu_cam

GOC_NGUON = os.path.dirname(os.path.abspath(__file__))


# ───────────────────────── công thức ─────────────────────────
def bang(loai):
    with open(os.path.join(GOC_NGUON, 'tuy_chon_nv.json'), encoding='utf-8') as f: return json.load(f)['loai'][loai]


def du(ct, loai):
    """Điền trường thiếu, đưa giá trị lạ về mặc định hoặc về trong khoảng. Trả về (mã, tên, giá trị)."""
    v = ct.get('gia_tri') or {}; g = {}
    for t in bang(loai)['truong']:
        k, x, md = t['kieu'], v.get(t['ma']), t['mac_dinh']
        if k == 'chon': ok = x in [c['ma'] for c in t['chon']]
        elif k == 'so':
            ok = isinstance(x, (int, float)) and not isinstance(x, bool) and np.isfinite(x)
            if ok: x = float(min(t['max'], max(t['min'], x)))
            else: md = float(md)
        elif k == 'mau': ok = isinstance(x, str) and len(x) == 7 and x[0] == '#' and all(c in '0123456789abcdefABCDEF' for c in x[1:]); x = x.lower() if ok else x
        elif k == 'bat': ok = isinstance(x, bool)
        else: ok = isinstance(x, str); x = ' '.join(''.join(c for c in x if c.isprintable()).split())[:t['dai']] if ok else x
        g[t['ma']] = x if ok else md
    return str(ct['ma']), str(ct.get('ten') or ct['ma']), g


def mau(h):
    """'#rrggbb' sRGB -> tuyến tính."""
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]
    return tuple(x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c)


def _lay(ma, phan, ct, col, dung_moi):
    import kho_dem
    return kho_dem.lay(f'{ma}_{phan}', 'tu_tao_nv', col, dung_moi, them=json.dumps(ct, sort_keys=True, ensure_ascii=False))[1]


# ───────────────────────── hình học phụ ─────────────────────────
def ell4(p, c, r, n=3.4):
    """Hộp bo tròn kiểu siêu elip."""
    q = abs(p-A(c))/A(r, float); return ((q**n).sum(1)**(1/n)-1)*min(r)

def cham(f, o, d, xa=5., n=500):
    """Điểm đầu tiên tia chạm mặt f = 0, None nếu trượt."""
    k = np.linspace(0, xa, n); d = A(d, float); d = d/np.linalg.norm(d); P = A(o, float)+k[:, None]*d; h = f(P); j = np.flatnonzero(h < 0)
    if not len(j): return None
    j = j[0]
    if j == 0: return P[0]
    t = h[j-1]/(h[j-1]-h[j]); return P[j-1]+t*(P[j]-P[j-1])

def phap(f, p, e=.02):
    p = A(p, float); I = np.eye(3)*e; n = f(p+I)-f(p-I); return n/max(np.linalg.norm(n), 1e-9)

def bien(g, R=None, t=(0, 0, 0), s=1.):
    v = A(g[0])*s; v = v if R is None else v@A(R).T
    return (v+A(t), *g[1:])

def he(z, x=(1, 0, 0)):
    """Ma trận xoay có trục z cho trước, trục x gần nhất có thể."""
    z = A(z, float); z = z/np.linalg.norm(z); x = A(x, float); x = x-z*(x@z); x /= np.linalg.norm(x); return np.stack([x, np.cross(z, x), z], 1)

def cau(r, c=(0, 0, 0), n=20, a0=0., a1=pi):
    v, f = tien([(max(sin(k), 1e-6), cos(k)) for k in np.linspace(a0, a1, max(5, int(n*(a1-a0)/pi/1.4)))], n, 'z'); return v*np.broadcast_to(r, 3)+A(c), [q[::-1] for q in f]

def guong(g): return (A(g[0])*(-1, 1, 1), [list(q)[::-1] for q in g[1]], *g[2:])

def vong(P, N, B, a, b, n=10, kin=True):
    """Dải tiết diện bầu dục chạy theo vòng P; N, B: hai trục tiết diện (nửa cỡ a theo N, b theo B)."""
    P, N, B = (A(q, float) for q in (P, N, B)); m = len(P); t = np.arange(n)*2*pi/n
    v = P[:, None]+(np.cos(t)*a)[None, :, None]*N[:, None]+(np.sin(t)*b)[None, :, None]*B[:, None]
    f = [(i*n+k, i*n+(k+1) % n, ((i+1) % m)*n+(k+1) % n, ((i+1) % m)*n+k) for i in range(m if kin else m-1) for k in range(n)]
    if not kin: f += [list(range(n))[::-1], list(range((m-1)*n, m*n))]
    v = v.reshape(-1, 3); q = v[list(f[0])]; huong = np.cross(q[1]-q[0], q[2]-q[1])@(q.mean(0)-P[0])
    return v, f if huong > 0 else [list(q)[::-1] for q in f]

def tam(P, day):
    """Tấm phẳng từ viền P (mặt phẳng xz), dày theo y, mép vát nhẹ."""
    P = A(P, float); n = len(P); g = P.mean(0); L = [(g+(P-g)*k, y) for k, y in ((.88, -day/2), (1, -day*.22), (1, day*.22), (.88, day/2))]
    v = np.concatenate([np.c_[q[:, 0], np.full(n, y), q[:, 1]] for q, y in L]); f = [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(3) for j in range(n)]
    x, z = P[:, 0], P[:, 1]; xuoi = (x*np.roll(z, -1)-z*np.roll(x, -1)).sum() > 0
    f += [list(range(n)), list(range(3*n, 4*n))[::-1]]; return v, f if xuoi else [list(q)[::-1] for q in f]

def hoa(r, canh=5):
    """Bông hoa hướng +z: (cánh, nhụy)."""
    ds = [cau((r*.36, r*.25, r*.12), (r*.5, 0, r*.06), 12) for _ in range(canh)]
    ds = [bien(g, A([[cos(a), -sin(a), 0], [sin(a), cos(a), 0], [0, 0, 1]])) for g, a in zip(ds, np.arange(canh)*2*pi/canh)]
    return ds, cau((r*.26, r*.26, r*.2), (0, 0, r*.1), 14)


def _mu(k, V, p1, p2):
    """Hình các loại mũ, vành mũ bán kính 1, đáy ở z = 0, hướng ra -Y: ([(đỉnh, mặt, vật liệu)], vật liệu). Nơ, hoa: cỡ thật, mặt hướng +z."""
    a, b = V('Vai', p1, .6), V('Vai2', p2, .5); ds = []; M = [a, b]
    def them(g_, m): ds.append((g_[0], g_[1], m))
    if k == 'no':
        for sg in (-1, 1):
            v, f = cau((.22, .15, .10), (sg*.21, 0, .03), 20); v[:, 1] *= .45+2.6*np.clip(abs(v[:, 0]), 0, .32); them((v, f), 0); v, f = hop((sg*.13, -.17, -.01), (.10, .26, .04), .018, A([[cos(sg*.5), -sin(sg*.5), 0], [sin(sg*.5), cos(sg*.5), 0], [0, 0, 1]])); them((v, f), 0)
        them(cau((.075, .085, .085), (0, 0, .05), 16), 1)
    elif k == 'hoa':
        C, N = hoa(.27); [them(x, 0) for x in C]; them(N, 1); C, N = hoa(.16); R2 = A((.27, -.13, -.03)); [them(bien(x, None, R2), 0) for x in C]; them(bien(N, None, R2), 1)
    elif k == 'luoi_trai':
        them(tien([(1.02, -.10), (1.03, .12), (.99, .34), (.86, .58), (.62, .76), (.32, .86), (1e-4, .89)][::-1], 40, 'z'), 0); them(cau((.09, .09, .05), (0, 0, .89), 14), 1)
        v = []; F = []; n = 25; U = np.linspace(-1.12, 1.12, n)
        for h in (0, 1):
            for u in U:
                for t in np.linspace(0, 1, 6): R_ = .97+t*.78*cos(u*.98)**.6; v.append((R_*sin(u)*(1-.05*t), -R_*cos(u), .10-.13*t**1.6-.10*sin(u)**2*t-.05*h))
        for h in (0, 1):
            for i in range(n-1):
                for j in range(5): q = [h*n*6+i*6+j, h*n*6+i*6+j+1, h*n*6+(i+1)*6+j+1, h*n*6+(i+1)*6+j]; F.append(q[::-1] if h else q)
        vien_ = [5+6*i for i in range(n)]; F += [(x, x+n*6, y+n*6, y) for x, y in zip(vien_, vien_[1:])]; them((A(v), F), 1)
    elif k == 'cao':
        them(tien([(.80, .02), (.78, .30), (.82, .95), (.86, 1.28), (.82, 1.33), (1e-4, 1.34)][::-1], 40, 'z'), 0); them(tien([(.70, .05), (1.30, .07), (1.40, .13), (1.42, .17), (1.38, .17), (1.26, .11), (.75, .11)][::-1], 48, 'z'), 0); them(tien([(.795, .10), (.83, .11), (.83, .36), (.79, .37)][::-1], 40, 'z'), 1)
    elif k == 'len':
        them(tien([(1.02, .10), (1.03, .30), (.94, .62), (.74, .90), (.42, 1.10), (1e-4, 1.18)][::-1], 40, 'z'), 0); n = 60; t = np.arange(n)*2*pi/n; d = np.stack([np.cos(t), np.sin(t), 0*t], 1); them(vong(d*1.03+A((0, 0, .08)), d, np.tile(A((0, 0, 1.)), (n, 1)), .11, .19, 12), 1); them(cau(.27, (0, 0, 1.32), 24), 1)
    elif k == 'vuong_mien':
        n = 80; t = np.arange(n)*2*pi/n; h = .34+.42*abs(((t*5/(2*pi)) % 1)*2-1)**1.1; v = np.concatenate([np.stack([q_*np.cos(t), q_*np.sin(t), z_], 1) for q_, z_ in ((.90, 0*t-.08), (.98, h), (.92, h), (.84, 0*t-.08))]); F = [(i*n+j, i*n+(j+1) % n, ((i+1) % 4)*n+(j+1) % n, ((i+1) % 4)*n+j) for i in range(4) for j in range(n)]; M = [V('Vang', p1, .22, .85, phu_bong=.6), V('Ngoc', p2, .1, phu_bong=1)]; them((v, F), 0)
        for i in range(5): q = i*2*pi/5; them(cau(.085, (.965*cos(q), .965*sin(q), .84), 14), 0); q += pi/5; them(cau((.09, .09, .11), (.955*cos(q), .955*sin(q), .16), 14), 1)
    elif k == 'non_la':
        M = [V('NonLa', (.88, .74, .46), .7), b]; them(tien([(1.62, .0), (1.64, .03), (1.10, .40), (.55, .78), (.10, 1.10), (1e-4, 1.13)][::-1], 48, 'z'), 0); them(tien([(1.62, .0), (1.0, .30), (.3, .7), (1e-4, .8)], 48, 'z'), 0)
        n = 48; t = np.arange(n)*2*pi/n; d = np.stack([np.cos(t), np.sin(t), 0*t], 1)
        for u in np.linspace(.12, 1, 7): them(vong(d*1.63*u+A((0, 0, 1.13-1.115*u+.012)), d, np.tile(A((0, 0, 1.)), (n, 1)), .016, .016, 6), 1 if u == 1 else 0)
    elif k == 'bao_hiem':
        them(tien([(1.10, -.06), (1.10, .12), (1.06, .40), (.90, .68), (.62, .88), (.30, .98), (1e-4, 1.0)][::-1], 40, 'z'), 0); them(tien([(1.0, -.02), (1.24, .0), (1.27, .04), (1.24, .08), (1.08, .10)][::-1], 48, 'z'), 0)
        for x in (-.26, 0, .26): t = np.linspace(-1.25, 1.25, 17); q = sqrt(1-x*x*.7); P = np.stack([0*t+x, 1.075*q*np.sin(t), 1.0*q*np.cos(t)+.015], 1); them(vong(P, np.stack([0*t, np.sin(t), np.cos(t)], 1), np.tile(A((1., 0, 0)), (17, 1)), .05, .065, 8, False), 1)
    return ds, M


# ═════════════════════════ THÚ ═════════════════════════
class Thu:
    """Cùng giao diện với các lớp Ho, Soi... trong thu.py, hình dáng lấy từ công thức."""
    kieu, rang = 'tu_tao', {}      # răng do xep_rang lo

    def __init__(s, ma, ten, g):
        s.cm, s.ten, s.g = ma, ten, g; s.do_dinh = g['net'] in ('du', 'tinh')      # thú hiền thì vè xe không có gai
        s.kieu_xe = g['gam']
        s.son, s.son2, s.mam = mau(g['mau_xe']), mau(g['mau_xe2']), mau(g['mau_mam'])
        s.c1, s.c2, s.c3 = mau(g['mau_chinh']), mau(g['mau_phu']), mau(g['mau_hoa_van']); s.ct = mau(g['mau_tai']); s.cb = mau(g['mau_mao']); s.cm_mui = mau(g['mau_mui'])
        s.long = g['long']; s.mo = g['mom'].startswith('mo_')      # mỏ chim: không lông, không răng
        s.hong = None; s._dau(); s._mat(); s._mui(); s._tai(); s._mao(); s._duoi()
        hi = max([4.0]+[z for _, _, z in s.cao])+.12; ngang = max([1.62]+[x for x, _, _ in s.cao])+.13
        s.hop = (-ngang, min(-3.0, s.mieng['yt']-.45), 1.25), (ngang, 3.5, hi)
        if g['hoa_van'] == 'dom': s._dom()
        # tay: vuốt mềm, móng guốc, ngón ếch, hoặc cánh; lông mày sậm hơn màu quanh mắt
        s.tay_cho = (1.32, 1.45)      # mặt rộng, má phính: để tay xa hơn cho khỏi chìm vào má
        s.tay = 'canh' if s.mo else 'mang' if g['mat_kieu'] == 'loi' else 'mong' if g['sung'] in ('bo', 'huou', 'cuu', 'de', 'ky_lan') or g['mui'] == 'heo' else 'vuot'
        s.mau_vuot = (.93, .88, .74) if g['rang'] in ('nhon', 'nanh') else None
        nen = s.c3 if g['hoa_van'] in ('vanh_mat', 'mat_na') else s.c1; toi = sum(nen) < .30
        s.long_may = (tuple(min(1, .35+.9*q) for q in nen) if toi else tuple(.22*q for q in nen), {'du': .20, 'buon_ngu': .12, 'hien': .12}.get(g['net'], .15))
        if g['mat_kieu'] == 'loi': s.long_may = None      # mắt lồi: chính gờ mí làm lông mày
        s.mau_mi = s.c3 if g['hoa_van'] in ('vanh_mat', 'mat_na') else None if g['hoa_van'] == 'lung' else s.c1

    # ---- sọ, mõm, thân
    def _dau(s):
        g = s.g; w = g['rong_mat']; L, M = g['mom_dai'], g['mom_to']
        s.so_tam, s.so_r, s.so_n = {'tron': ((0, -.60, 2.54), (1.0, .95, .90), 2), 'bau': ((0, -.60, 2.46), (1.13, .97, .82), 2), 'dai': ((0, -.60, 2.60), (.86, .97, .98), 2), 'vuong': ((0, -.60, 2.52), (.94, .90, .84), 3.2)}[g['dang_mat']]
        s.so_r = (s.so_r[0]*w, *s.so_r[1:]); c, r, n = s.so_tam, s.so_r, s.so_n
        so = (lambda p: ell(p, c, r)) if n == 2 else (lambda p: ell4(p, c, r, n)); s.so = so
        mieng = dict(z=1.98, cong=.28, ho={'deu': .038, 'nhon': .045, 'it': .028}.get(g['rang'], .016)); K = []; k = g['mom']; rong = .52+.62*g['mieng_rong']      # rong: từ môi tới khoé
        if k == 'ngan':
            yf = -1.66-.40*L; K = [lambda p: ell(p, (.20*M, yf+.30, 2.15), (.33*M, .36, .25*M)), lambda p: ell(p, (0, yf+.42, 1.84), (.42*M, .44, .25)), lambda p: cap(p, (0, -1.0, 2.35), (0, yf+.25, 2.25), .3, .18)]
        elif k == 'tron':
            yf = -1.80-.50*L; K = [lambda p: ell(p, (0, yf+.50, 2.20), (.52*M, .52, .36*M)), lambda p: ell(p, (0, yf+.56, 1.83), (.46*M, .52, .27)), lambda p: cap(p, (0, -1.0, 2.3), (0, yf+.5, 2.2), .5*M, .32*M)]
        elif k == 'nhon':
            yf = -2.02-.62*L; K = [lambda p: cap(p, (0, -1.0, 2.30), (0, yf+.21, 2.19), .50*M, .21*M), lambda p: cap(p, (0, -.95, 1.97), (0, yf+.27, 1.90), .42*M, .17*M)]; mieng['cong'] = .20
        elif k == 'vuong':
            yf = -1.95-.55*L; K = [lambda p: ell4(p, (0, yf+.50, 2.24), (.62*M, .50, .38*M), 2.6), lambda p: ell4(p, (0, yf+.56, 1.83), (.52*M, .50, .27), 2.6), lambda p: cap(p, (0, -1.0, 2.35), (0, yf+.5, 2.24), .52*M, .36*M)]; mieng['cong'] = .20
        elif k == 'det':      # miệng rộng kiểu ếch: mõm bè gần bằng mặt
            yf = -1.62-.45*L; K = [lambda p: ell(p, (0, yf+.78, 2.16), (r[0]*.92*M, .80, .42)), lambda p: ell(p, (0, yf+.82, 1.86), (r[0]*.86*M, .78, .32))]; mieng['cong'] = .24; rong += .18
        elif k == 'mo_nhon':
            yf = -2.02-.55*L; mieng.update(cong=.10, ho=.018, z=2.02); rong = max(.62, -yf-1.34)
            s.mo_ds = [lambda p: cap(p*(1, 1, 1), (0, -1.12, 2.24), (0, yf+.07, 2.05), .40*M, .06), lambda p: cap(p, (0, -1.10, 1.92), (0, yf+.34, 1.93), .32*M, .115)]
        else:                 # mo_vit: mỏ bẹt
            yf = -2.05-.55*L; mieng.update(cong=.07, ho=.018, z=2.02); rong = max(.62, -yf-1.34)
            s.mo_ds = [lambda p: ell(p, (0, yf+.66, 2.12), (.56*M, .68, .17)), lambda p: ell(p, (0, yf+.70, 1.98), (.50*M, .64, .13)), lambda p: cap(p, (0, -1.1, 2.28), (0, yf+.5, 2.14), .30*M, .13)]
        bl = min(-.62, max(yf+rong, -1.40)); bl = max(bl, yf+.50); s.yf = yf; W = {'ngan': .50, 'tron': .62, 'nhon': .62, 'vuong': .74, 'det': 9, 'mo_nhon': .52, 'mo_vit': .66}[k]*M*(.78+.55*g['mieng_rong']); mieng['rong'] = W if W < 3 else None; mieng['luoi'] = {'nhon': .55, 'ngan': .75, 'mo_nhon': .5}.get(k, 1.)*min(1., M)
        mieng['goc'] = round(min(.74, max(.42, .46/(bl-yf))), 3)      # miệng ngắn thì hàm quay nhiều hơn cho độ há như nhau
        s.mieng = dict(yt=yf, ban_le=bl, tam=(0, bl-.32), **mieng)
        ma_ = g['ma_phinh']; xm = r[0]*.80
        s.khoi = [so, *K, lambda p: ell(p, (0, .75, 2.42), (.70, 1.35, .60)), lambda p: ell(p, (.34, .20, 2.42), (.48, .46, .56)), lambda p: ell(p, (.48, 1.42, 2.32), (.44, .56, .5)), lambda p: ell(p, (0, -1.0, 1.96), (.66*w, .55, .36))]
        if ma_ > 0: s.khoi.append(lambda p: ell(p, (xm, -.86, 2.14), (.26+.18*ma_, .34+.18*ma_, .26+.16*ma_)))
        s.nho, s.lo, s.cao = [], [], []      # chi tiết nối sắc, lỗ khoét, các điểm xa nhất (để tính khung lưới)
        s.vung = []                          # (hàm khoảng cách, màu, mềm) tô sau cùng
        if s.mo: s.vung.append((lambda p: smin(.05, *(f(p) for f in s.mo_ds))-.035, s.cm_mui, .012))

    def G(s, p0):
        """Đầu và thân trơn, chưa có tai, bờm, đuôi."""
        p = doi(p0); d = smin(.20, *(f(p) for f in s.khoi)); return smin(.05, d, *(f(p) for f in s.mo_ds)) if s.mo else d

    def H(s, p0):
        d = s.G(p0); p = doi(p0)
        if s.nho: d = smin(.09, d, *(f(p) for f in s.nho))
        for f in s.lo: d = np.maximum(d, -f(p))
        return d

    # ---- mắt
    def _mat(s):
        g = s.g; r = .33*g['mat_to']; w = s.so_r[0]
        net = {'hien': (-.04, .86, .0, .60), 'vui': (-.10, .92, .15, .9), 'tinh': (.13, .64, -.30, .75), 'du': (.36, .54, -.75, .1), 'buon_ngu': (.06, .30, .0, .25)}[g['net']]
        s.nghi = dict(may=net[2], cuoi=net[3]); nghieng, mo = net[:2]; s.mo_cuoi = .74 if g['net'] == 'buon_ngu' else 0
        if g['mat_kieu'] == 'loi':      # mắt lồi trên đỉnh đầu
            x = max(.46*w, r*1.10)+.16*g['mat_xa']*w; q = cham(s.so, (x, -1.0, 5), (0, 0, -1)); z = (q[2] if q is not None else 2.9)+r*.28; y = -1.02
            u = (x, y+r*.22, z-r*.16); s.khoi.append(lambda p: ell(p, u, (r*1.20, r*1.14, r*1.14)))
        else:
            x = max((.44 if s.so_n == 2 else .47)*min(1.12, w), r*1.09)+.10*g['mat_xa']*w; z = s.so_tam[2]+.16
            q = cham(s.so, (x, -4, z), (0, 1, 0)); y = (q[1] if q is not None else -1.35)+r*(.42+.10*max(0, x/w-.45)/.2)
        m = s.mieng; day = m['z']+m['cong']*max(0, min(y, m['ban_le'])-m['yt'])**1.6 if y-r < m['ban_le'] else 0; z = max(z, day+r*1.10+.10)
        s.mat = dict(c=(x, y, z), r=r, iris=mau(g['mau_mat']), dong_tu=1., nghieng=nghieng, mo=mo, trong=1.24, nguoi=1.42)
        if g['net'] in ('hien', 'vui') and g['mat_kieu'] != 'loi' and g['hoa_van'] not in ('vanh_mat', 'mat_na') and sum(s.c1) > .5 and not s.mo: s.hong = (x+r*.75, y+.12, z-r*1.62)
        s.mat.update({'tron': {}, 'to': dict(trong=1.40, nguoi=1.95), 'doc': dict(dong_tu=2.7, nguoi=1.35), 'ngang': dict(dong_tu=2.2, nguoi=1.35, ngang=1)}[g['con_nguoi']])
        if g['net'] == 'du' and g['mat_kieu'] != 'loi': s.nho.append(lambda p: cap(p, (x*.34, y-r*.70, z+r*.52), (x+r*.75, y+r*.12, z+r*1.02), .09, .10))

    # ---- mũi
    def _mui(s):
        k = s.g['mui']; s.mui = None; m = s.g['mom']; zm = {'ngan': 2.24, 'tron': 2.40, 'nhon': 2.30, 'vuong': 2.42, 'det': 2.36, 'mo_nhon': 2.24, 'mo_vit': 2.18}[m]; M = s.g['mom_to']
        if m in ('ngan', 'tron', 'vuong', 'nhon'): zm = 2.0+(zm-2.0)*(.5+.5*M)
        s.zm = zm
        if s.mo: k = 'lo'
        q = cham(s.G, (0, -4.5, zm), (0, 1, 0)); y = q[1] if q is not None else s.yf+.1; s.ym = y
        if k in ('nho', 'to'): t = 1. if k == 'to' else .62; s.mui = ((0, y+.01, zm), (.21*t, .14*t, .145*t), s.cm_mui)
        if k == 'heo':
            r = .33*M; zz = max(zm, 2.02+r*.78); s.zm = zz
            def dia(p): a = np.sqrt(p[:, 0]**2+((p[:, 2]-zz)/.80)**2)-r+.05; b = abs(p[:, 1]-(y+.10))-.20+.05; return np.minimum(np.maximum(a, b), 0)+np.sqrt(np.maximum(a, 0)**2+np.maximum(b, 0)**2)-.05
            s.nho.append(dia); s.lo.append(lambda p: ell(p, (r*.40, y-.11, zz), (r*.17, .10, r*.27))); s.ym = y-.10
            s.vung += [(lambda p: dia(p)-.03, s.cm_mui, .012), (lambda p: ell(p, (r*.40, y-.11, zz), (r*.17, .10, r*.27)), tuple(.25*c for c in s.cm_mui), .012)]
        if k == 'lo':
            x = {'vuong': .24*M, 'det': .13, 'mo_nhon': .10*M, 'mo_vit': .13*M}.get(m, .11); o = (x, -1.42 if s.mo else -4.5, 4.5 if s.mo else zm+.04); q = cham(s.G, (x, s.yf+.42, 4), (0, 0, -1)) if s.mo else cham(s.G, (x, -4.5, zm+.04), (0, 1, 0))
            if q is not None:
                rr = (.032, .06, .035) if s.mo else (.065, .08, .05); s.lo.append(lambda p: ell(p, q, rr)); toi = tuple(.18*c for c in s.cm_mui); s.vung.append((lambda p: ell(p, q, rr), toi, .012))

    # ---- tai
    def _tai(s):
        g = s.g; k, t = g['tai'], g['tai_to']; s.chop = []
        if k == 'khong': return
        lech = .10 if g['mu'] in ('luoi_trai', 'cao', 'len', 'vuong_mien', 'non_la', 'bao_hiem') else 0
        goc, y = {'tron': (.72, -.42), 'nhon': (.60, -.42), 'to_nhon': (.58, -.40), 'dai': (.36, -.38), 'cup': (.86, -.45), 'la': (1.12, -.48), 'quat': (1.05, -.42)}[k]; y += .16 if g['mat_kieu'] == 'loi' else 0; goc += lech
        if g['bom'] == 'bom_tron': y -= .22
        c = A((0, y, s.so_tam[2])); d = A((sin(goc), 0, cos(goc))); b = cham(s.so, c+4*d, -d); b = c+d*.9 if b is None else b
        nghieng = {'tron': goc, 'nhon': .30, 'to_nhon': .34, 'dai': .17, 'cup': 1.35, 'la': 1.38, 'quat': 1.18}[k]
        u = A((sin(nghieng), .10, cos(nghieng))); u /= np.linalg.norm(u); e = np.cross(A((0, 1., 0)), u); e /= np.linalg.norm(e); f = np.cross(u, e)      # u dọc tai, e ngang, f ra sau
        q = lambda p: np.stack([(p-b)@e, (p-b)@f, (p-b)@u], 1)
        if k in ('tron', 'quat', 'la', 'dai'):
            tt, rr, tr, rt = {'tron': (.17*t, (.31*t, .15, .31*t), (0, -.17, .20*t), (.20*t, .14, .20*t)), 'quat': (.36*t, (.50*t, .16, .48*t), (0, -.18, .38*t), (.34*t, .15, .32*t)),
                              'la': (.34*t, (.20*t, .12, .42*t), (0, -.13, .38*t), (.12*t, .10, .31*t)), 'dai': (.60*t, (.22*(.6+.4*t), .13, .72*t), (0, -.14, .64*t), (.13*(.6+.4*t), .11, .55*t))}[k]
            tai = lambda p: np.maximum(ell(q(p), (0, 0, tt), rr), -ell(q(p), tr, rt)); trong = lambda p: ell(q(p), tr, A(rt)*1.06); dai = tt+rr[2]
        elif k in ('nhon', 'to_nhon'):
            h, ro = (.62*t, .30*t) if k == 'nhon' else (.92*t, .33*t); S = (1, 1.75, 1)
            tai = lambda p: np.maximum(cap(q(p)*S, (0, 0, -.12), (0, 0, h), ro, .035), -cap(q(p)*S, (0, -.33*sqrt(t), .02), (0, -.06, h*.88), ro*.66, .012))/1.35
            trong = lambda p: cap(q(p)*S, (0, -.33*sqrt(t), .02), (0, -.06, h*.88), ro*.70, .02)/1.35; dai = h+.05
        else:                 # cụp: vắt ra ngoài rồi rủ xuống bên má
            v = b+A((.14+.08*t, -.05, .03)); w_ = v+A((.17, -.08, -.42*t)); h_ = v+A((.13, -.14, -.86*t))
            nen = lambda p: smin(.12, cap(p*(1, .55, 1), A(b)*(1, .55, 1)-A((.12, 0, .05)), v*(1, .55, 1), .13, .14), cap(p*(1, .55, 1), v*(1, .55, 1), w_*(1, .55, 1), .13, .17), cap(p*(1, .55, 1), w_*(1, .55, 1), h_*(1, .55, 1), .17, .12))
            tai = nen; s.cao.append((float(w_[0])+.25, 0, 0)); s.nho.append(tai); s.f_tai = tai
            s.vung.append((lambda p: tai(p)-.04, s.ct, .02)); s.chop.append(lambda p: np.where(tai(p) < .04, p[:, 2]-(h_[2]+.12), 9.)); return
        s.nho.append(tai); s.f_tai = tai; dinh = b+u*dai; s.cao.append((float(dinh[0])+.35*t, 0, float(dinh[2])+.08+(.2*t if k in ('la', 'quat') else 0)))
        s.vung.append((trong, s.ct, .03)); s.chop.append(lambda p: np.where(tai(p) < .05, dai*.66-q(p)[:, 2]*1., 9.))

    # ---- bờm, mào, gai
    def _mao(s):
        k = s.g['bom']; s.f_mao = None; s.gai = []; s.di = lambda y: cham(s.G, (0, y, 5), (0, 0, -1)); D = []
        doi_mu = s.g['mu'] not in ('khong', 'no', 'hoa', 'co_lua'); y0 = -.15 if doi_mu else -1.12
        if s.g['sung'] == 'ky_lan': y0 = max(y0, -.75)
        if k == 'bom_tron':
            c = A((0, -.12, s.so_tam[2]-.02)); w = s.so_r[0]
            for i, a in enumerate(np.linspace(0, 2.45, 9)):
                d = A((sin(a), 0, cos(a))); x = .5*(w+s.so_r[2])*(1-.14*(a > 1.9)); n = 1.36+.10*(i % 2)
                D.append(lambda p, q1=c+d*x*A((w/x*.82, 1, .84))+A((0, -.22, 0)), q2=c+d*A((w, 1, s.so_r[2]))*n+A((0, .22+.10*(i % 2), 0)): cap(p, q1, q2, .30, .07))
            s.cao.append((w*1.5, 0, s.so_tam[2]+s.so_r[2]*1.5+.12))
        elif k == 'bom_dung':
            for i, y in enumerate(np.linspace(y0, 1.5, 13)):
                q = s.di(y)
                if q is not None: h = (.30 if i % 2 else .22)*(1-.35*i/12); D.append(lambda p, q=q, h=h: ell(p, q+A((0, .10, h*.45)), (.10, .17, h+.06), rx=-.35)); s.cao.append((0, 0, q[2]+h*1.5+.1))
        elif k == 'xoan':      # cụm lông xoăn: chùm cầu nhỏ phủ đỉnh đầu, gáy và lưng
            r = np.random.RandomState(5); C = []; tm = s.mat['c']
            for _ in range(700):
                y = r.uniform(-1.05, 2.1); a = r.uniform(0, 1.55 if y > .1 else .95); d = A((sin(a), 0, cos(a))); q = cham(s.G, A((0, y, 2.40))+3.5*d, -d, n=160)
                if q is None or np.linalg.norm(q-A(tm)) < s.mat['r']*1.15+.20 or (doi_mu and np.hypot(q[0], q[1]+.74) < .55): continue
                if q[0] < .10: q[0] = 0
                if all(np.linalg.norm(q-k_) > .27 for k_ in C): C.append(q)
            C = A(C); cay = cKDTree(C); R_ = r.uniform(.17, .215, len(C)); D = [lambda p: (lambda di: np.min(di[0]-R_[di[1]], 1))(cay.query(p, 3))]; s.cao.append((1.35, 0, 4.0))
        elif k == 'mao':
            y = -.55 if not doi_mu else -1.30; q = s.di(y)
            if q is not None:
                # năm lọn dẹt (một giữa, hai cặp bên) xoè ra trước rồi rủ xuống trán, thấy rõ từng lọn; s.lon để tô sậm kẽ
                s.lon = []
                for dx, dy, dz, r in ((.0, -.50, .20, .125), (.23, -.40, .17, .115), (.34, -.16, .10, .10)):
                    a = q+A((dx*.45, .12, -.05)); v = q+A((dx*1.05, dy*.30, dz)); e = q+A((dx*1.75, dy, dz*.15-.02)); D += [lambda p, a=a, v=v, r=r: cap(p*(1, 1, 1.25), a*(1, 1, 1.25), v*(1, 1, 1.25), r*.9, r), lambda p, v=v, e=e, r=r: cap(p*(1, 1, 1.25), v*(1, 1, 1.25), e*(1, 1, 1.25), r, .03)]; s.lon.append((v, e))
                s.cao.append((0, 0, q[2]+.65))
        elif k in ('gai', 'vay'):
            s.gai = [(y, 1-.45*abs(i-3)/6) for i, y in enumerate(np.arange(y0+.12, 2.25, .36 if k == 'vay' else .30))]
        if D: s.f_mao = lambda p: np.minimum.reduce([f(p) for f in D]); s.nho += D

    # ---- đuôi
    def _duoi(s):
        k = s.g['duoi']; s.f_duoi = None; D = []
        if k == 'cut': D = [lambda p: ell(p, (0, 2.12, 2.72), (.27, .27, .27))]; s.y_duoi = 1.9
        if k == 'dai': D = [lambda p: cap(p, (0, 1.9, 2.5), (0, 2.5, 3.0), .16, .13), lambda p: cap(p, (0, 2.5, 3.0), (0, 2.45, 3.55), .13, .12)]; s.y_duoi = 2.35
        if k == 'xu': D = [lambda p: cap(p, (0, 1.8, 2.5), (0, 2.55, 3.0), .18, .36), lambda p: cap(p, (0, 2.55, 3.0), (0, 2.75, 3.75), .36, .05)]; s.y_duoi = 2.3; s.cao.append((0, 0, 3.86))
        if k == 'to': D = [lambda p: cap(p, (0, 1.7, 2.35), (0, 2.75, 2.70), .36, .17), lambda p: cap(p, (0, 2.75, 2.70), (0, 3.25, 3.20), .17, .045)]; s.y_duoi = 2.8
        if D: s.f_duoi = lambda p: np.minimum.reduce([f(p) for f in D]); s.nho += D

    # ---- màu
    def _dom(s):
        """Đốm rải đều trên da: điểm ngẫu nhiên giữ khoảng cách, chiếu lên bề mặt."""
        r = np.random.RandomState(7); P = []
        for _ in range(900):
            y = r.uniform(-1.6, 2.1); a = r.uniform(-1.9, 1.9); d = A((sin(a), 0, cos(a))); q = cham(s.G, A((0, y, 2.35))+3.5*d, -d, n=160)
            m = s.mieng; gan = q is not None and q[1] < m['ban_le']+.30 and abs(q[2]-m['z']-m['cong']*max(0, q[1]-m['yt'])**1.6) < .36      # chừa quanh miệng
            if q is not None and not gan and all(np.linalg.norm(q-k[0]) > .27+k[1] for k in P): P.append((q, r.uniform(.07, .135)))
        s.dom_c, s.dom_r = cKDTree(A([q for q, _ in P])), A([k for _, k in P])

    def mau(s, p):
        g = s.g; q = doi(p); w = nhieu(p, 1.7, 3); c = tron_mau(len(p), s.c1); hv = g['hoa_van']; C2, C3 = s.c2, s.c3; e = s.mat; yf = s.yf; M = g['mom_to']
        dau = p[:, 1] < -.05; d_m = {'nhon': lambda: np.minimum(cap(q, (0, -.95, 1.86), (0, yf+.1, 1.98), .50*M, .28*M), ell(q, (.80*s.so_r[0], -.85, 2.0), (.36, .5, .42))), 'det': lambda: q[:, 2]-2.12-.10*(q[:, 1]+1.6)}.get(g['mom'], lambda: ell(q, (0, yf+.38, 2.04), (.68*M, .74, .52*(.6+.4*M))))()
        bung = q[:, 2]-2.02+.05*w; moc = np.minimum(np.where(dau, d_m+.03*w, 9), np.where(q[:, 1] > -1.2, bung, 9)); moc = np.where(q[:, 1] < -.9, np.minimum(moc, ell(q, (0, -1.0, 1.75), (.8, .7, .30))), moc)
        ngoai = buoc(-.02, .06, moc)      # hoa văn không lấn vào mõm, bụng
        c = pha(c, C2, buoc(.035, -.035, moc)); mt = np.sqrt((q[:, 0]-e['c'][0])**2+(q[:, 1]-e['c'][1])**2+(q[:, 2]-e['c'][2])**2)
        if hv == 'soc':
            ma = np.sin(15*(p[:, 2]-.35*q[:, 0])+2*w)-.45; v = np.where(p[:, 1] > -.45, np.sin(8.6*p[:, 1]+2.*w+1.6*q[:, 0])-.35, np.where(q[:, 0] > .74*s.so_r[0], ma, -1))
            zt = s.so_tam[2]+.36; v = np.where((p[:, 1] < -.4)*(p[:, 2] > zt)*(q[:, 0] < .60) > 0, np.sin(16*(p[:, 2]+.55*q[:, 0]))-.30, v); c = pha(c, C3, buoc(-.08, .12, v)*ngoai)
        elif hv == 'dom':
            d, i = s.dom_c.query(p); c = pha(c, C3, buoc(.02, -.02, d-s.dom_r[i])*ngoai)
        elif hv == 'mang':
            v = nhieu(p+A((.35, 0, .2)), 1.35, 11)+.10*nhieu(p, 5, 4); c = pha(c, C3, buoc(.10, .17, v)*ngoai)
        elif hv == 'mat_na':
            v = np.maximum(abs(q[:, 2]-e['c'][2]+.22*(q[:, 0]-e['c'][0]))-e['r']*1.32, q[:, 1]+.42+.3*w); c = pha(c, C3, buoc(.03, -.03, v))
            v = np.maximum(abs(q[:, 2]-e['c'][2]-e['r']*1.62+.22*(q[:, 0]-e['c'][0]))-.10, np.maximum(q[:, 1]+.6, .10-q[:, 0])); c = pha(c, C2, buoc(.03, -.03, v))
        elif hv == 'vanh_mat':
            r = e['r']; v = ell(q, (e['c'][0]+r*.14, e['c'][1], e['c'][2]-r*.22), (r*1.42, r*1.9, r*1.68), ry=.5); c = pha(c, C3, buoc(.03, -.03, v)); c = pha(c, C3, buoc(.05, -.05, abs(p[:, 1]-.55-.05*w)-.36))
        elif hv == 'lung':
            v = np.where(p[:, 1] < -.2, 2.86-p[:, 2]+1.0*np.maximum(0, .28-q[:, 0])*(p[:, 1] < -1.)*0+.05*w, 2.46-p[:, 2]+.06*w); v = np.maximum(2.42+.62*buoc(.2, -1.1, p[:, 1])-p[:, 2]+.05*w, -9); c = pha(c, C3, buoc(.03, -.03, v))
        elif hv == 'vach_tran':
            b = .10+.20*buoc(s.so_tam[2]+.75, s.zm, p[:, 2]); v = np.maximum(q[:, 0]-b-.02*w, np.maximum(p[:, 1]+.15, s.zm-.25-p[:, 2])); c = pha(c, C2, buoc(.025, -.025, v))
            v = np.maximum(abs(p[:, 1]-.55)-.0, 0); c = pha(c, C3, buoc(.06, .12, nhieu(p+A((.2, .4, 0)), 1.1, 23)-.15)*(p[:, 1] > -.1)*ngoai)
            c = pha(c, C3, buoc(.03, -.03, np.where(p[:, 0] > 0, mt-e['r']*1.55, 9.)))
        if s.f_duoi is not None: c = pha(c, s.c1 if hv != 'vanh_mat' else C2, buoc(.03, -.01, s.f_duoi(q))*(p[:, 1] > 1.9))
        if s.f_duoi is not None and hv in ('soc', 'mat_na'): c = pha(c, C3, buoc(-.1, .1, np.sin(13*(p[:, 1]*.5+p[:, 2])))*(p[:, 1] > s.y_duoi-.2)*(s.f_duoi(q) < .05))
        if hasattr(s, 'f_tai') and hv == 'vanh_mat' and g['tai'] != 'khong': c = pha(c, C3, buoc(.03, .0, s.f_tai(q)))
        if s.f_mao is not None: c = pha(c, s.cb, buoc(.10, .045, s.f_mao(q)))
        if s.hong is not None:      # má ửng hồng cho nét hiền, vui
            c = pha(c, np.clip(c*(1.0, .66, .64)+(.06, .0, .01), 0, 1), .45*buoc(.10, -.14, ell(q, s.hong, (.17, .5, .13)))*ngoai*(1 if hv != 'dom' else buoc(-.03, .05, d-s.dom_r[i])))      # không lấn vào mõm kem, đốm sao
        for f, m, k in s.vung: c = pha(c, m, buoc(k, -k, f(q)))
        if g['chop']:
            for f in s.chop: c = pha(c, C3, buoc(.03, -.03, f(q)))
            if s.f_duoi is not None: c = pha(c, C3, buoc(.0, .06, p[:, 1]*.45+p[:, 2]-{'cut': 4.0, 'dai': 4.32, 'xu': 4.38, 'to': 4.28}[g['duoi']])*(p[:, 1] > 1.8))
        return c

    def mau_tay(s, p):
        g = s.g; hv = g['hoa_van']; q = doi(p); c = tron_mau(len(p), s.c1); C2, C3 = s.c2, s.c3; dau = buoc(-1.14, -1.26, p[:, 1])
        if hv == 'soc': c = pha(c, C3, buoc(-.08, .12, np.sin(12*p[:, 1]+1.3*nhieu(p, 1.7, 3)+1.5*p[:, 2])-.40)*(1-dau))
        elif hv == 'mang': c = pha(c, C3, buoc(.10, .17, nhieu(p+A((.35, 0, .2)), 1.35, 11)))
        elif hv == 'vanh_mat': c = pha(c, C3, buoc(.45, .30, p[:, 1]))
        if s.tay == 'mong': return pha(c, tuple(.45*x+.02 for x in s.cm_mui) if sum(s.cm_mui) > .9 else s.cm_mui, buoc(-1.24, -1.27, p[:, 1]))
        if s.tay == 'canh': return pha(c, C2, .8*buoc(-.95, -1.25, p[:, 1]))
        if s.tay == 'mang': return c
        return pha(c, C3 if hv == 'mat_na' or g['chop'] and g['tai'] == 'to_nhon' else c if hv == 'vanh_mat' else C2, dau)

    def dai(s, p):
        q = doi(p); L = s.long*(.36+.44*buoc(-1.35, -.55, p[:, 1])+.35*buoc(.6*s.so_r[0], s.so_r[0], q[:, 0])*(p[:, 1] < 0)*(p[:, 2] < 2.6)); L = np.where(p[:, 1] < s.yf+.35, s.long*.22, L)
        if s.f_mao is not None: L = L+.05*buoc(.05, -.02, s.f_mao(q))*(s.long > 0)
        if s.f_duoi is not None and s.g['duoi'] in ('cut', 'xu'): L = L+.45*s.long*buoc(.06, .0, s.f_duoi(q))
        if s.mo: L = np.where(smin(.05, *(f(q) for f in s.mo_ds)) < .03, 0, L)
        if s.g['mui'] in ('heo', 'lo') or s.mo:
            for f, *_ in s.vung[(0 if not s.mo else 1):]:
                L = np.where(f(q) < .02, L*.25 if s.g['mui'] != 'heo' else 0, L)
        return np.minimum(L, .16)

    # ---- răng
    def xep_rang(s, vien, aa, dd):
        k = s.g['rang']; ho = s.mieng['ho']; rt, rd = [], []
        if s.mo or k == 'khong' or len(aa) < 9: return rt, rd
        L = dd[-1]; m = L/2
        def cam(u, tren, h, w, vuong, ra=0.):      # u: quãng dọc viền miệng tính từ giữa
            a = float(np.interp(m+u, dd, aa)); p = vien(a, 0, ra)
            if p is None or abs(p[0]) > (s.mieng['rong'] or 9)*.84: return
            v, f = T_.tien_rang(h+.10, w, vuong); v = v@A([[cos(a), sin(a), 0], [-sin(a), cos(a), 0], [0, 0, 1]])
            if tren: rt.append((v*(1, 1, -1)+p+A((0, 0, ho+.10)), [list(q)[::-1] for q in f]))
            else: rd.append((v+p-A((0, 0, ho+.10)), f))
        gan = min(m*.80, 1.05)
        if k == 'deu':
            n = max(3, int(gan/.17)); w = gan/n
            for i in range(-n, n): cam((i+.5)*w, 1, .13, w*.98, 1); cam((i+.5)*w, 0, .10, w*.98, 1)
        elif k == 'nhon':
            n = max(3, int(gan/.15)); w = gan/n
            for i in range(-n, n+1):
                nanh = abs(i) == 2; cam(i*w, 1, .155 if nanh else .11, w*(1.15 if nanh else .95), 0, .075 if nanh else 0)
                if i < n: cam((i+.5)*w, 0, .11, w*.95, 0)
        elif k == 'nanh':
            for u in (-.24, .24): cam(u, 1, .12, .12, 0, .06)
        elif k == 'tho':
            for u in (-.088, .088): cam(u, 1, .155, .165, 1, .075)
        elif k == 'it':
            for u, h in ((-.46, .11), (-.12, .13), (.30, .12)): cam(u, 1, h, .15, 1)
            for u in (-.28, .12, .5): cam(u, 0, .11, .14, 1)
        return rt, rd

    # ---- chi tiết gắn thêm
    def cat_long(s, v):
        """Bớt lông dưới mũ, khăn để không chui qua vải."""
        k = np.ones(len(v))
        if s.g['mu'] not in ('khong', 'no', 'hoa'):
            c, R, r = s.cho_mu(); q = (v-c)@R; k *= buoc(r*.95, r*1.25, np.hypot(q[:, 0], q[:, 1])) if s.g['mu'] != 'x' else 1; k = np.where(q[:, 2] < -.45, 1, k)
        if s.g['khan'] != 'khong': k *= np.where(s.g['khan'] == 'vong_co', buoc(.05, .10, abs(v[:, 1]-s.y_khan)), buoc(.12, .22, abs(v[:, 1]-s.y_khan)))
        return k
    y_khan = .30

    def cho_mu(s):
        """Tâm, hướng, bán kính vành mũ: đội giữa trán và tai, nghiêng theo đỉnh đầu."""
        if not hasattr(s, '_mu'):
            loi = s.g['mat_kieu'] == 'loi'; r = .47*min(1.08, max(.88, s.so_r[0])); y = -.30 if loi else -.74
            if s.g['sung'] == 'ky_lan': y += .16; r *= .92
            if s.g['tai'] in ('tron', 'nhon', 'to_nhon', 'dai') and not loi: r *= .94
            P = A([q for a in np.arange(16)*pi/8 for q in [cham(s.G, (r*cos(a), y+r*sin(a), 5.), (0, 0, -1))] if q is not None])
            K = np.linalg.lstsq(np.c_[P[:, 1]-y, np.ones(len(P))], P[:, 2], rcond=None)[0]; do = float(np.clip(K[0], -.30, .45)); s._mu = A((0, y, K[1]+.015)), he((0, -do, 1)), r
        return s._mu

    def them(s, c, root, than, ham, kh, mz):
        g = s.g; ma = s.cm; T = lambda x: f'{ma}_{x}'; V = lambda x, m, *a, **k: vat_lieu(f'{x}_{ma}', m, *a, **k)
        for k, v in s.nghi.items(): root[k] = float(v)
        p1, p2 = mau(g['mau_pk']), mau(g['mau_pk2']); e = s.mat; r = e['r']; day_long = s.long*.45
        if g['long_mi']:
            den = V('LongMi', (.012, .010, .014), .45)
            for tn, sg in (('P', -1), ('T', 1)):
                ds = []; dai = .13 if g['kinh'] != 'khong' else .46
                for a in np.linspace(-.85, .85, 6):
                    d = A((sin(a+sg*.25), -cos(a+sg*.25), 0)); L = r*dai*(.8+.35*max(0, sin(a)*sg)); a0 = d*r*1.045; ds.append(ong([a0, a0+d*L*.55+A((0, 0, L*.12)), a0+d*L+A((sg*L*.15, 0, L*.55))], np.interp(np.arange(17), [0, 16], [r*.05, r*.012]), 6))
                nhom(T('long_mi_'+tn), ds, [den], c, s._con(root, 'mi_tren_'+tn))
        if g['ria']:
            ds = []; f = s.G; x0 = {'nhon': .24, 'det': .5}.get(g['mom'], .36)*g['mom_to']; trang = V('Ria', (.93, .92, .88) if sum(s.c2) < 1.2 or sum(s.c1) < 1.2 else (.10, .09, .10), .4)
            for sg in (-1, 1):
                for i in range(3):
                    z = s.zm-.02-.075*i; q = cham(f, (x0, -4.5, z), (0, 1, 0)); q = cham(f, (2, s.yf+.45, z), (-1, 0, 0)) if q is None or q[1] > s.yf+.8 else q
                    if q is None: continue
                    a = A((sg*q[0], q[1]+.03, q[2])); b = a+A((sg*.55, -.02+.06*i, .13-.13*i)); ds.append(ong([a, (a+b)/2+A((0, -.05, .05)), b], np.interp(np.arange(17), [0, 16], [.012, .003]), 6))
            if ds: o = nhom(T('ria'), ds, [trang], c, than); s._bc(o, mz, root)
        s._sung(c, than, T, V); s._gai(c, than, T, V)
        if g['duoi'] == 'xoan':
            t = np.linspace(0, 1, 40); P = np.stack([.15*np.sin(t*4*pi)*(.6+.4*t), 1.98+.42*t, 2.62+.10*t+.15*np.cos(t*4*pi)*(.6+.4*t)], 1); P = np.vstack([[(0, 1.75, 2.62)], P])
            q = ong(P, .06, 10); n = len(q[0])//10; q = ong(P, np.interp(np.arange(n), [0, n*.7, n-1], [.075, .06, .025]), 10); nhom(T('duoi_xoan'), [q], [V('DuoiXoan', tuple(s.mau(A([(0, 1.6, 2.95)]))[0]), .5)], c, than)
        s._mu_non(c, than, T, V, p1, p2); s._kinh(c, than, T, V, p1, p2, day_long); s._khan(c, than, T, V, p1, p2, day_long)

    def _con(s, root, duoi):
        """Vật thể con theo tên, kể cả khi Blender đã thêm .001 vì trùng."""
        return next(o for o in root.children_recursive if o.name.split('.')[0] == f'{s.cm}_{duoi}')
    def _bc(s, o, mz, root):
        v = np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co', v); bieu_cam(o, v.reshape(-1, 3), s, mz, root)

    def _sung(s, c, than, T, V):
        g = s.g; k = g['sung']
        if k == 'khong': return
        sn = V('Sung', mau(g['mau_sung']), .38, lem=.3, phu_bong=.3); t = g['sung_to']; ds = []; doi_mu = g['mu'] not in ('khong', 'no', 'hoa'); loi = g['mat_kieu'] == 'loi'
        def goc(a, y): d = A((sin(a), 0, cos(a))); q = cham(s.G, A((0, y, s.so_tam[2]))+4*d, -d); return q-d*.09
        def ong_(P, r0, r1, n=16): m = (len(P)-1)*8+1 if len(P) > 2 else len(P); return ong(P, np.interp(np.arange(m), [0, m*.35, m-1], [r0, r0*.82, r1]), n)
        y = -.62+.12*loi+.34*doi_mu; a = .42+.10*doi_mu
        if k == 'ky_lan':
            q = cham(s.G, (0, -1.02, 5), (0, 0, -1)); d = A((0, -.50, .87)); b = q-d*.08; L = .85*t; ds = [ong([b, b+d*L], [.135*sqrt(t), .012], 20)]; m = 60; u = np.linspace(.03, .93, m); R = he(d); w_ = .135*sqrt(t)*(1-u)+.012*u
            P = b+(d*u[:, None]*L)+(np.cos(u*30)[:, None]*R[:, 0]+np.sin(u*30)[:, None]*R[:, 1])*w_[:, None]; ds.append(ong(P[::1], .018*sqrt(t), 6))
        else:
            q = goc(a, y)
            if k == 'bo': P = [(0, 0, 0), (.22, 0, .10), (.40, -.04, .30), (.40, -.10, .56)]; ds = [ong_(q+A(P)*t, .125*sqrt(t), .012)]
            if k == 'nho': ds = [ong([q, q+A((.05, 0, .26))*t], .062*sqrt(t), 14), cau(.105*sqrt(t), q+A((.055, 0, .29))*t, 18)]
            if k == 'de': P = [(0, 0, 0), (.05, .10, .34), (.12, .38, .62), (.22, .74, .66)]; ds = [ong_(q+A(P)*t, .125*sqrt(t), .014)]
            if k == 'rong': P = [(0, 0, 0), (.10, .10, .28), (.14, .34, .52), (.10, .52, .82)]; ds = [ong_(q+A(P)*t, .12*sqrt(t), .010)]; q2 = goc(a+.42, y+.1); ds.append(ong_(q2+A(P)*t*.55, .085*sqrt(t), .010))
            if k == 'cuu':      # sừng cừu cuộn quanh tai
                u = np.linspace(0, 1, 17); rr = (.37-.21*u)*t; th = .25+u*2*pi*1.15; k_ = A((.30 if g['tai'] not in ('cup', 'quat') else .60, .06, -.30*t)); P = q+k_+np.stack([.10+.34*u*sqrt(t), -rr*np.sin(th)*-1, rr*np.cos(th)], 1); P = np.vstack([[q+A((-.05, 0, -.02)), q+A((.16, .0, .06*t))], P]); ds = [ong_(P, .155*sqrt(t), .03)]
            if k == 'huou':
                goc_ = [(0, 0, 0), (.14, .06, .34), (.34, .06, .70), (.40, -.04, 1.06)]; ds = [ong_(q+A(goc_)*t, .062*sqrt(t), .022, 12)]
                for a_, b_ in (((.12, .05, .30), (.02, -.24, .52)), ((.30, .06, .62), (.60, .0, .86)), ((.36, .02, .84), (.16, -.12, 1.12))): ds.append(ong_(q+A([a_, (A(a_)+A(b_))/2+A((0, 0, -.03)), b_])*t, .046*sqrt(t), .018, 10))
            ds += [guong(d) for d in ds]
        nhom(T('sung'), ds, [sn], c, than)

    def _gai(s, c, than, T, V):
        if not s.gai: return
        ds = []
        for y, k in s.gai:
            q = s.di(y)
            if q is None: continue
            n = phap(s.G, q); n = A((0, n[1], n[2])); n /= np.linalg.norm(n); R = A([(1, 0, 0), np.cross(n, (1, 0, 0)), n]).T
            if s.g['bom'] == 'gai': v, f = hinh_non(.12*k+.02, .30*k+.05); v = v*(.75, 1.15, 1); v[:, 1] += .5*np.clip(v[:, 2], 0, 1); ds.append(bien((v, f), R, q-n*.05))
            else:
                h = .42*k+.05; P = [(-.20, -.08), (-.13, h*.42), (.02, h*.85), (.13, h), (.15, h*.62), (.21, h*.30), (.23, -.08)]; P = [(x*(.75+.4*k), z) for x, z in P]; from_ = X_.bo_goc(P, .05); v, f = tam(from_, .10)
                v = v[:, [1, 0, 2]]; f = [list(q_)[::-1] for q_ in f]; ds.append(bien((v, f), R, q-n*.03))
        if ds: nhom(T('gai'), ds, [V('Gai', s.cb, .45, phu_bong=.3)], c, than)

    def _mu_non(s, c, than, T, V, p1, p2):
        k = s.g['mu']
        if k == 'khong': return
        ds, M = _mu(k, V, p1, p2)
        if k in ('no', 'hoa'):      # cài lệch bên trên trán, trước tai
            loi = s.g['mat_kieu'] == 'loi'; d = A((.52, 0, .86)); q = cham(s.H, A((0, -.72 if not loi else -.45, s.so_tam[2]))+4*d, -d); n = phap(s.G, q); n = n+A((0, -.55, .1)); n /= np.linalg.norm(n); R = he(n, (1, 0, -.35)); q = q+n*(.06+s.long*.4)
            nhom(T('no'), [(*bien(d_[:2], R, q), d_[2]) for d_ in ds], M, c, than); return
        o, R, r = s.cho_mu(); nhom(T('mu'), [(*bien(d_[:2], R, o, r), d_[2]) for d_ in ds], M, c, than)

    def _kinh(s, c, than, T, V, p1, p2, day_long):
        k = s.g['kinh']
        if k == 'khong': return
        e = s.mat; r = e['r']; x, y, z = e['c']; x = max(x, r*1.20); n = 40; t = np.arange(n)*2*pi/n; dx = 1.0 if k != 'phi_cong' else 1.04
        ro = r*(1.14 if k != 'phi_cong' else 1.08); goc = .13; Rz = A([[cos(goc), -sin(goc), 0], [sin(goc), cos(goc), 0], [0, 0, 1]])
        sq = 2. if k != 'ram' else 3.; ct_, st_ = np.cos(t), np.sin(t); m = (abs(ct_)**sq+abs(st_)**sq)**(-1/sq); L0 = np.stack([ct_*m*dx, 0*t, st_*m*(1 if k != 'ram' else .92)], 1)
        # đẩy kính ra trước, nhích lên cho tới khi vành không chạm mõm, má
        tot = None
        for dy in np.arange(1.13, 1.71, .06):
            for dz in (0, .05, .10):
                tm = A((x, y-dy*r, z+dz)); P = (L0*ro)@Rz.T+tm; h = min(s.G(P).min(), 9 if k == 'tron' else s.G((P+tm)*.5).min())
                if h > .02+day_long*.3 and (tot is None or dy*r+1.1*dz < tot[0]): tot = (dy*r+1.1*dz, dy*r, dz)
        _, dy, dz = tot or (0, 1.5*r, .1); tm = A((x, y-dy, z+dz)); a = V('Gong', p1, .3, phu_bong=.7); P = (L0*ro)@Rz.T+tm; d = L0@Rz.T; Y = np.tile(Rz@A((0, 1., 0)), (n, 1)); ds = []; M = [a]
        day = r*(.075 if k != 'phi_cong' else .13); g_ = vong(P, d, Y, day, day*(1. if k != 'phi_cong' else 1.7), 10); ds += [(*g_, 0), (*guong(g_), 0)]
        i0 = int(np.argmin(P[:, 0])); q = P[i0]; zc = q[2]+r*.18; yc = q[1]; ds.append((*ong([(-q[0], yc, zc), (-q[0]*.5, yc-.035, zc+.03), (0, yc-.045, zc+.04), (q[0]*.5, yc-.035, zc+.03), (q[0], yc, zc)], day*.8, 10), 0))
        # gọng hoặc dây chạy sát mặt về sau tai
        b = P[int(np.argmax(P[:, 0]))]; Q = [b]; ys = np.linspace(b[1]+.18, -.05, 6)
        for yy in ys:
            h = cham(s.G, (2.4, yy, b[2]+.02), (-1, 0, 0))
            if h is not None and h[0] > .3: Q.append(A((h[0]+day+.02+day_long, yy, b[2]+.02)))
        Q = A(Q); Q[1:, 0] = np.maximum(Q[1:, 0], np.interp(Q[1:, 1], [Q[0, 1], Q[-1, 1]], [Q[0, 0], Q[-1, 0]]))
        g_ = ong(Q, day*.75, 8) if k != 'phi_cong' else (lambda P_: vong(P_, np.tile(A((1., 0, 0)), (len(P_), 1)), np.tile(A((0, 0, 1.)), (len(P_), 1)), (.022), r*.13, 8, False))(X_.cong(Q, 24)); m_ = 0 if k != 'phi_cong' else 1
        if k == 'phi_cong': M.append(V('Day', (.16, .075, .03), .6))
        ds += [(*g_, m_), (*guong(g_), m_)]; nhom(T('kinh'), ds, M, c, than)
        if k != 'tron':
            U = np.concatenate([L0*q for q in (0.001, .35, .7, 1.)]); v = (U*ro*.985)@Rz.T+tm; v[:, 1] -= .10*r*(1-np.repeat(A((0, .35, .7, 1.))**2, n)); f = [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(3) for j in range(n)]
            nhom(T('mat_kinh'), [(v, f), guong((v, f))], [X_.vl_kinh(T('KINH'), tuple(.42+.50*q for q in p2) if k == 'ram' else tuple(.55+.45*q for q in p2))], c, than)

    def _khan(s, c, than, T, V, p1, p2, day_long):
        k = s.g['khan']
        if k == 'khong': return
        yk = s.y_khan; n = 72; an = np.arange(n)*2*pi/n; f = lambda p: s.G(p); P = []; N = []
        for a in an:
            d = A((sin(a), 0, cos(a))); o = A((0, yk, 2.40)); q = [cham(f, o+A((0, dy, 0))+3*d, -d) for dy in (-.08, 0, .08)]; R = max(np.linalg.norm((x-o)*A((1, 0, 1))) if x is not None else .5 for x in q); P.append(o+d*R); N.append(d)
        P, N = A(P), A(N); ra = {'khan': .035, 'vong_hoa': .05, 'vong_co': .02}[k]+day_long*.5; P = P+N*ra; P[:, 2] = np.maximum(P[:, 2], 1.82); B = np.tile(A((0, 1., 0)), (n, 1)); a, b = V('Vai', p1, .65), V('Vai2', p2, .5)
        if k == 'khan':
            g1 = vong(P, N, B, .085, .17, 14); g2 = vong(P+N*.03+A((0, .0, 0)), N, B, .062, .045, 8); ds = [(*g1, 0), (*g2, 1)]
            for i0, dai, lech in ((.30*pi, 1.05, 0), (.36*pi, .80, .05)):      # hai đuôi khăn bay về sau
                d = A((sin(i0), 0, cos(i0))); u = np.linspace(0, 1, 12); Q = []
                for w in u:
                    y = yk+.05+dai*w; q = cham(f, A((0, y, 2.40))+3*d, -d); R = np.linalg.norm((q-A((0, y, 2.40)))) if q is not None else .8; Q.append(A((0, y, 2.40))+d*(R+.10+day_long+lech+.16*w+.05*sin(w*9+i0*3)))
                Q = A(Q); e_ = A((cos(i0), 0, -sin(i0))); ds.append((*vong(Q, np.tile(d, (12, 1)), np.tile(e_, (12, 1)), .028, .15, 10, False), 0)); ds.append((*vong(Q[9:11], np.tile(d, (2, 1)), np.tile(e_, (2, 1)), .036, .155, 10, False), 1))
            ds.append((*cau((.13, .17, .13), P[int(.33*pi/(2*pi)*n)]+N[int(.33*pi/(2*pi)*n)]*.05, 16), 0)); nhom(T('khan'), ds, [a, b], c, than)
        elif k == 'vong_co':
            ds = [(*vong(P, N, B, .045, .085, 12), 0)]; m = V('DinhVang', p2, .25, .8)
            for i in range(0, n, 6):
                if P[i, 2] > 1.95: ds.append((*bien(cau((.05, .05, .045), n=12), he(N[i], (0, 1, 0)), P[i]+N[i]*.045), 1))
            nhom(T('vong_co'), ds, [a, m], c, than)
        else:
            la = V('La', (.06, .34, .05), .6); ds = [(*vong(P, N, B, .045, .07, 10), 2)]; m = V('Nhuy', (1., .62, .04), .5); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; so = int(L[-1]/.30)
            for j in range(so):
                i = int(np.searchsorted(L, (j+.5)*L[-1]/so)); i = min(i, n-1)
                if P[i, 2] < 1.95: continue
                C, H_ = hoa(.21, 5); R = he(N[i]+A((0, -.35, 0)), (0, 1, 0)); q = P[i]+N[i]*.05+A((0, -.03+.06*(j % 2), 0)); ds += [(*bien(x, R, q), j % 2) for x in C]; ds.append((*bien(H_, R, q), 3)); ds.append((*bien(cau((.11, .06, .02), (.17, .14, -.02), 10), R, q), 2))
            nhom(T('vong_hoa'), ds, [a, b, la, m], c, than)


def dung_thu(ct, col, mat_do=1.):
    """Dựng thú, không qua kho đệm."""
    return T_.dung_thu(Thu(*du(ct, 'thu')), col, mat_do)


def thu(ct, col, mat_do=1.):
    """Như thu.dung_thu, cho thú tự tạo."""
    ma, ten, g = du(ct, 'thu'); nhe = '_khong_long' if T_.BO_LONG and g['long'] else ''
    return _lay(ma, f'thu_{float(mat_do):g}{nhe}', [ten, g], col, lambda: (0, [T_.dung_thu(Thu(ma, ten, g), col, mat_do)]))[0]


def xe_thu(ct, col, mat_do=1.):
    """Như thu.dung_xe_thu: (root xe bánh lớn, root thú)."""
    ma, ten, g = du(ct, 'thu'); gx = {k: g[k] for k in ('gam', 'mau_xe', 'mau_xe2', 'mau_mam')}; gx['dinh'] = g['net'] in ('du', 'tinh')
    root, ghe = _lay(ma, 'gam', gx, col, lambda: (0, list(T_.dung_gam(Thu(ma, ten, g), col))))
    t = thu(ct, col, mat_do); T_.gan_ngoi(t, root, ghe); return root, t


# ═════════════════════════ XE BIẾT NÓI ═════════════════════════
# Vật liệu theo vai: than, phu, ke, mieng, moi, mam; số là lớp sơn thứ mấy trong s.lop của kiểu xe đó.
# noc: (y, z, nửa rộng, nửa dài) chỗ chất đồ; mu: (y, z, bán kính) chỗ đội mũ (z None: dò xuống nóc); co: gốc cán cờ; tai: (x, y) gốc sừng, tai
KIEU = {
    'dom_dom': dict(vl=dict(mi='than', may='phu'), lop={0: 'phu', 1: 'ke'}, vien={0: 'ke'}, mu=(-.60, .915, .20), noc=(.67, .99, .22, .26), co=(.34, 1.02), tai=(.20, -.46), bien=(.115, .030)),
    'lam_lam': dict(vl=dict(mi='than', may='phu', bat='ke', dem='ke', bien2='ke', chu='phu'), lop={0: 'phu'}, vien={}, mu=(-.74, None, .33), noc=(1.02, 2.075, .42, .46), co=(.58, 1.50), tai=(.40, -.62), bien=(.17, .048)),
    'bac_buyt': dict(vl=dict(mi='than', may='phu', dem='ke'), lop={0: 'phu', 1: 'ke'}, vien={}, mu=(-1.02, None, .52), noc=(.94, 3.14, .60, .70), co=(.82, 1.86), tai=(.62, -.80), bien=(.27, .078)),
    'cuu_hoa': dict(vl=dict(mi='than', may='ke', son2='than', dem='ke'), lop={0: 'phu', 1: 'ke'}, vien={}, mu=(-1.70, None, .37), noc=(-.74, 2.735, .52, .42), co=(1.02, 2.40), tai=(.70, -1.62), bien=(.27, .080)),
    'ben_ut': dict(vl=dict(mi='than', may='phu', son2='than'), lop={0: 'phu', 2: 'ke'}, vien={}, mu=(-.52, None, .34), noc=None, co=(.80, -.06), tai=(.62, -.50), bien=(.25, .095)),
    'gio': dict(vl=dict(mi='than', may='than', son2='than', da='ke'), lop={0: 'phu', 1: 'ke'}, vien={}, mu=(-.64, 1.13, .22), noc=(1.02, 1.105, .36, .34), co=(.62, 1.62), tai=(.30, -1.02), bien=(.20, .050))}
KIEU.update({k: v for m in (X_.xe_hai_banh, X_.xe_uu_tien, X_.xe_di_xa, X_.xe_quai) for k, v in m.KIEU.items()})
NET_XE = {'hien': (0, 0., .10, .5), 'vui': (10, -.06, .35, .95), 'cau_co': (-14, .14, -.6, -.5), 'tinh': (-6, .07, -.2, .7), 'buon_ngu': (-26, 0., 0., .2)}      # độ mở mí thêm, nghiêng mí, mày, cười


def _tuy_xe(ma, g):
    k = KIEU[g['kieu']]; M = {v: mau(g['mau_'+v]) for v in ('than', 'phu', 'ke', 'mieng', 'moi', 'mam')}; mo_, xam_, _, _ = NET_XE[g['net']]; to = g['mat_to']
    vl = {a: tuple(.80*c for c in M[b]) if a in ('mi', 'may') and b == 'than' else M[b] for a, b in k['vl'].items()}; vl.update(ma=M['mieng'], moi=M['moi'], mam=M['mam'])
    def mat(x, z, R, mong, mo, may_day, long_mi, xam):
        R2 = R*to; x2 = max(x, R2*1.52)
        return x2, z+(R2-R)*.75, R2, mau(g['mau_mat']), max(24, min(78, mo+mo_)), may_day*{'thuong': 1, 'ram': 1.9, 'khong': 1}[g['may']], g['long_mi'], xam+xam_
    if g['kieu'].startswith('quai_'):      # ghép từ bộ phận mẫu, xem xe_quai.py
        q = dict(son=M['than'], mam=M['mam'], mat=mau(g['mau_mat']), lua=M['ke'], rang=M['moi'] if 0 else None); return dict(ma=ma, vl=vl, banh=None, chu=g['chu'], quai=dict(sung=g['qt_sung'], hinh=g['qt_son'], may=g['may'], mat_to=to, net=g['net'], **{k: g['qt_'+k] for k in ('dong_co', 'vay', 'gai', 'den')}, mau={k: v for k, v in q.items() if v}))
    return dict(ma=ma, vl=vl, son=M['than'], lop={i: M[b] for i, b in k['lop'].items()}, vien={i: M[b] for i, b in k['vien'].items()}, mat=mat, chu=g['chu'], ria=False, rau=g['mu'] in ('khong',), banh=None if g['banh'] == 'goc' else g['banh'])


def _them_xe(s, g):
    """Biển số trước, ria mép, mũ, đồ trên nóc, sừng hoặc tai, cờ: gắn sau khi đúc xong thân xe."""
    k = KIEU[g['kieu']]; ma = s.ten; T = lambda x: f'{ma}_{x}'; goc_than = A((0, 0, s.tam)); p1, p2 = mau(g['mau_pk']), mau(g['mau_pk2'])
    V = lambda x, m, *a, **q: vat_lieu(T(x), m, *a, **q); a, b = V('Vai', p1, .5), V('Vai2', p2, .5)
    def gan(ten, ds, vl, cha=None, goc=None, an=False):
        o = nhom(T(ten), [(A(d[0])-(goc_than if goc is None else goc), *d[1:]) for d in ds], vl, s.col, cha or s.than)
        if an: o['an_khi_cho'] = 1
        return o
    # biển số treo trước cản, há miệng thì đi theo hàm
    if g['chu']:
        w, h = k['bien']; P = s.can_P[len(s.can_P)//2]; y = P[1]-(.055 if g['kieu'] in ('dom_dom', 'lam_lam', 'gio') else .11); z = P[2]; goc = A(s.ham_g)
        gan('BIENTRUOC', [(*hop((0, y, z), (2*w, .02, 2*h), .009), 0), (*hop((0, y+.008, z), (2*w+.03, .014, 2*h+.03), .006), 1)], [V('NenBien', (.93, .92, .86), .4), V('VienBien', (.55, .56, .58), .25, .8)], s.ham_e, goc)
        s.chu('CHUTRUOC', g['chu'], h*1.45, A((0, y-.014, z-.004))-goc+goc_than, (pi/2, 0, 0), V('ChuBien', (.03, .05, .12), .5), s.ham_e)
    if g['may'] == 'khong' and not g['kieu'].startswith('quai_'):
        for tn in 'TP': bpy.data.objects.remove(s._may[tn])
    # ria mép: vắt sát mặt xe, ngay trên miệng
    if g['ria'] != 'khong':
        ds = []; W, H, z0 = s.mW, s.mH, s.mz; n = 26; t = np.linspace(0, 1, n); q = np.arange(10)*2*pi/10; e = W/.68; cong = g['ria'] == 'cong'
        for i in range(3 if cong else 1):
            xx = (.03+t*((.44-.05*i) if cong else .56))*e; zz = z0+H*(1.30 if cong else 1.42)+(.066*(i-.4)*(1-.35*t)-.14*np.sin(t*pi*.62)**2*(1-.12*i)+(.13*t**4) if cong else -.15*t**1.5+.10*np.clip(t-.72, 0, 1)*3*(t-.72))*e
            zz = np.maximum(zz, z0+H*np.sqrt(np.clip(1-(xx/(W*1.08))**2, 0, 1))+.035*e); day = (.031 if cong else .105)*e*np.sin(np.clip(t*.93+.07, 0, 1)*pi)**.6
            P = s.truoc(xx, zz, .055*e if cong else .03*e); v = P[:, None]+np.stack([np.zeros((n, 10)), -np.abs(np.cos(q))[None]*day[:, None]*(1.1 if cong else .75)*np.sign(np.cos(q))[None], np.sin(q)[None]*day[:, None]], -1)
            f = [(j*10+m, j*10+(m+1) % 10, (j+1)*10+(m+1) % 10, (j+1)*10+m) for j in range(n-1) for m in range(10)]+[list(range(10))[::-1], list(range((n-1)*10, n*10))]
            ds += [(v.reshape(-1, 3), f, 0), (*guong((v.reshape(-1, 3), f)), 0)]
        o = gan('RIA', ds, [s.M('crom') if cong else V('Ria', p2, .7)])
        _huong_ra(o)
    # đội đầu
    if g['mu'] != 'khong':
        y, z, r = k['mu']; q = None
        if z is None: P = s.tren(np.array([0, 0, 0, r*.7, -r*.7]), np.array([y-r*.8, y, y+r*.8, y, y])); z = float(P[:, 2].mean())+.012; do = float(np.clip((P[2, 2]-P[0, 2])/(1.6*r), -.35, .35)); R = he((0, -do, 1))
        else: R = np.eye(3)
        if g['mu'] in ('no', 'hoa'): x = r*1.15; q = s.tren(x, y)if k['mu'][1] is None else A((x*.9, y, z)); o = A(q); R = he((.35, -.75, .85), (1, 0, -.2)); ds, M = _mu(g['mu'], V, p1, p2); ds = [(*bien(d[:2], R, o+R[:, 2]*r*.22, r*1.9), d[2]) for d in ds]
        else: ds, M = _mu(g['mu'], V, p1, p2); ds = [(*bien(d[:2], R, (0, y, z), r), d[2]) for d in ds]
        gan('MU', ds, M, an=True)
    # sừng, tai
    if g['tai'] != 'khong':
        x, y = k['tai']; q = s.tren(x, y); t = (s.hi[0]*.9 if g['kieu'] != 'dom_dom' else .62); ds = []
        if g['tai'] in ('meo', 'gau', 'tho'):
            R = he((.30 if g['tai'] != 'tho' else .16, -.05, 1)); w = V('Tai', s.mau_than, .3, phu_bong=.8); M = [w, a]
            if g['tai'] == 'meo': P = [(-.24, -.06), (.24, -.06), (.03, .46), (-.03, .46)]; P2 = [(-.14, .0), (.14, .0), (.012, .33), (-.012, .33)]; bo = .03
            elif g['tai'] == 'gau': u = np.arange(28)*2*pi/28; P = np.stack([.23*np.cos(u), .17+.23*np.sin(u)], 1); P2 = np.stack([.13*np.cos(u), .18+.13*np.sin(u)], 1); bo = 0
            else: u = np.arange(28)*2*pi/28; P = np.stack([.15*np.cos(u), .42+.46*np.sin(u)], 1); P2 = np.stack([.08*np.cos(u), .44+.34*np.sin(u)], 1); bo = 0
            if bo: P, P2 = X_.bo_goc(P, .06), X_.bo_goc(P2, .04)
            for h, d, y_, m in ((P, .12, 0, 0), (P2, .02, -.062, 1)): v, f = tam(h, d); ds.append((*bien((v+A((0, y_, 0)), f), R, q, t), m))
        else:
            M = [V('Sung', (.86, .76, .52), .38, phu_bong=.3) if g['tai'] == 'sung_bo' else V('Gac', (.36, .20, .09), .5)]
            def ong_(P, r0, r1): m = (len(P)-1)*8+1; return ong(P, np.interp(np.arange(m), [0, m*.4, m-1], [r0, r0*.8, r1]), 14)
            if g['tai'] == 'sung_bo': ds.append((*ong_(q+A([(0, 0, -.04), (.24, 0, .08), (.40, -.03, .28), (.38, -.08, .54)])*t, .10*t, .012*t), 0))
            else:
                ds.append((*ong_(q+A([(0, 0, -.04), (.14, .04, .32), (.34, .04, .62), (.38, -.04, .92)])*t, .055*t, .02*t), 0))
                for a_, b_ in (((.12, .03, .28), (.0, -.2, .48)), ((.29, .04, .54), (.58, 0, .74)), ((.36, .0, .74), (.18, -.1, .98))): ds.append((*ong_(q+A([a_, (A(a_)+A(b_))/2+A((0, 0, -.03)), b_])*t, .042*t, .015*t), 0))
        gan('TAI', ds+[guong(d) for d in ds], M, an=True)
    # đồ trên nóc
    if g['noc'] != 'khong':
        cha, goc = None, None
        if k['noc'] is None: y, z, w, l = 1.40, 2.795, .36, .58; cha, goc = s._ben, A((0, 2.10, 1.34))
        else: y, z, w, l = k['noc']
        ds = []; M = [a, b]
        if g['noc'] == 'hanh_ly':
            M = [a, V('DaVali', (.36, .16, .06), .55), b, V('Dong', (.80, .55, .18), .25, .9)]; h = w*.30
            def vali(c, sx, sy, sz, m, md):
                c = A(c)+A((0, 0, sz)); ds.append((*hop(c, (2*sx, 2*sy, 2*sz), sz*.35), m))
                for u in (-.55, .55): ds.append((*hop(c+A((u*sx, 0, 0)), (sx*.16, 2*sy+.02*w, 2*sz+.02*w), sz*.3), md))
                ds.append((*ong([c+A((-sx*.22, -sy, 0)), c+A((-sx*.18, -sy-.10*w, 0)), c+A((sx*.18, -sy-.10*w, 0)), c+A((sx*.22, -sy, 0))], .035*w, 8), 3))
            vali((0, y, z), w*.95, l*.85, h*.85, 0, 1); vali((-w*.18, y+l*.05, z+h*1.70), w*.68, l*.60, h*.62, 1, 2); c = A((w*.42, y+.02, z+h*1.70+w*.0)); ds.append((*tien([(1e-4, -l*.55), (w*.15, -l*.54), (w*.19, -l*.48), (w*.19, l*.48), (w*.15, l*.54), (1e-4, l*.55)], 24, 'y'), 2)) ; ds[-1] = (ds[-1][0]+A((w*.72, y, z+h*1.70+w*.19)), *ds[-1][1:])
        elif g['noc'] == 'van_luot':
            L = max(l*1.9, w*2.1); W_ = min(w*.62, L*.24); n = 40; t = np.arange(n)*2*pi/n; P = np.stack([W_*np.sign(np.sin(t))*abs(np.sin(t))**.8, L*np.cos(t)], 1); lat = lambda K, h_, d: (lambda g_: (g_[0][:, [0, 2, 1]]*(1, 1, 1), [list(q)[::-1] for q in g_[1]]))(tam(np.c_[K[:, 0], K[:, 1]], d))
            def ban(K, z_, d):
                v, f = lat(K, 0, d); v = v+A((0, y, z_)); v[:, 2] += .22*w*np.clip((-(v[:, 1]-y)/L-.55), 0, 1)**1.5*2; return v, f
            zz = z+.07*w+.10*w; ds.append((*ban(P, zz, .13*w), 0)); ds.append((*ban(P*(.22, .97), zz, .15*w), 1))
            for u in (-.45, .45): ds.append((*hop((0, y+u*l*1.5, z+.03*w), (W_*2.3, .10*w, .14*w), .03*w), 1))
            v, f = tam([(-.16*w, 0), (.12*w, 0), (.20*w, .34*w), (.10*w, .36*w)], .03*w); v = v[:, [1, 0, 2]]; ds.append((v+A((0, y+L*.78, zz+.05*w)), [list(q)[::-1] for q in f], 1))
        elif g['noc'] == 'den':
            r_ = w*.24; M = [V('DeDen', (.62, .63, .66), .25, .9), V('DenUuTien', p1, .15, phat_sang=2.5), V('DenUuTien2', p2, .15, phat_sang=2.5)]; ds.append((*hop((0, y, z+.05*w), (2.0*w, .62*w, .12*w), .05*w), 0))
            for x, m in ((-.62, 1), (0, 2), (.62, 1)): ds.append((*bien(cau((r_, r_, r_*1.15), n=24, a1=pi/2), None, (x*w, y, z+.11*w)), m)); ds.append((*bien(tien([(r_*1.15, .10*w), (r_*1.15, .14*w), (r_*.95, .16*w)][::-1], 28, 'z'), None, (x*w, y, z)), 0))
        elif g['noc'] == 'qua':
            M = [a, b]; c = A((0, y, z)); u = w*.62; ds.append((*hop(c+A((0, 0, u*.8)), (2*u, 2*u, 1.6*u), .05*u), 0)); ds.append((*hop(c+A((0, 0, u*1.68)), (2.14*u, 2.14*u, .32*u), .05*u), 0))
            for q in ((.34*u, 2.16*u), (2.16*u, .34*u)): ds.append((*hop(c+A((0, 0, u*.93)), (*q, 1.90*u), .03*u), 1))
            for sg in (-1, 1): ds.append((*bien(cau((.42*u, .22*u, .24*u), n=18), A([[cos(sg*.45), 0, sin(sg*.45)], [0, 1, 0], [-sin(sg*.45), 0, cos(sg*.45)]]), c+A((sg*.38*u, 0, 2.05*u))), 1))
            ds.append((*cau(.17*u, c+A((0, 0, 2.0*u)), 14), 1))
        gan('NOC', ds, M, cha, goc, an=True)
    # cờ bay phía sau
    if g['co']:
        x, y = k['co']; q = s.tren(x, y); t = s.hi[0]; L = .95*t if g['kieu'] != 'dom_dom' else .62; ds = [(*ong([q-A((0, 0, .05)), q+A((0, .03*L, L))], .016*t+.004, 10), 1), (*cau(.035*t+.008, q+A((0, .03*L, L)), 14), 0)]
        nu, nv = 14, 7; U = np.linspace(0, 1, nu); Q = []
        for d_ in (-1, 1):
            for u in U:
                for v in np.linspace(0, 1, nv): Q.append(q+A((.07*L*sin(u*7)*u**.5+d_*.006*t, .03*L+.02*t+u*.70*L, L*(.97-.02*u)-v*L*.44*(1-.12*u)+.03*L*sin(u*6)*u)))
        F = []
        for d_ in (0, 1):
            for i in range(nu-1):
                for j in range(nv-1): m = d_*nu*nv; c = [m+i*nv+j, m+(i+1)*nv+j, m+(i+1)*nv+j+1, m+i*nv+j+1]; F.append(c if d_ else c[::-1])
        vm = [i*nv for i in range(nu)]+[(nu-1)*nv+j for j in range(1, nv)]+[i*nv+nv-1 for i in range(nu-2, -1, -1)]+list(range(nv-2, 0, -1)); F += [(x_, y_, y_+nu*nv, x_+nu*nv) for x_, y_ in zip(vm, vm[1:]+vm[:1])]
        ds.append((A(Q), F, 0)); gan('CO', ds, [a, s.M('crom')])


def _huong_ra(o):
    """Lật mặt cho pháp tuyến quay ra ngoài (khối kín)."""
    import bmesh
    b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(o.data); b.free()


def dung_xe(ct, col):
    """Dựng xe biết nói, không qua kho đệm."""
    ma, ten, g = du(ct, 'xe'); X_.TUY = _tuy_xe(ma, g)
    try:
        if isinstance(ct, dict) and ct.get('nan_xe'): import xe_nan; s = xe_nan.dung(ct, col or bpy.context.scene.collection, g)
        else: s = X_.XE[g['kieu']][0](col or bpy.context.scene.collection)
        s.mau_than = mau(g['mau_than']); con = {o.name.split('.')[0]: o for o in s.goc.children_recursive}
        s._may = {t: con[f'{ma}_MAY_{t}'] for t in 'TP'}; s._ben = con.get(f'{ma}_BEN'); _them_xe(s, g)
        if g['kieu'].startswith('quai_'): X_.xe_quai.phong_to(s.goc, X_.xe_quai.CO[g['kieu']])      # quái vật tự tạo cũng khổng lồ như mẫu
    finally: X_.TUY = None
    s.goc['ten_nhan_vat'] = ten; _, _, may, cuoi = NET_XE[g['net']]; s.goc['may'], s.goc['cuoi'] = float(may), float(cuoi); return s.goc


def xe(ct, col):
    """Như xe_song.dung, cho xe tự tạo."""
    ma, ten, g = du(ct, 'xe'); return _lay(ma, 'xe', [ten, g, *([ct['nan_xe']] if ct.get('nan_xe') else [])], col, lambda: (0, [dung_xe(ct, col)]))[0]
