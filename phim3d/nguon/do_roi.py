"""Đồ rơi vui khi hai xe húc nhau: trái cây, hộp quà, ốc vít, bóng, nón, bánh kẹo bật tung lên, nảy vài cái, lăn rồi nằm yên.

    do_roi.tung(p, 'hop_qua', t, P, huong, san, hat)      # gọi sau khi mọi lệnh đã chốt (p._dau_duoi, p._cham đã có)
    do_roi.am_tu_dong(p, CO, gan)                         # tiếng va, bụp hết móp, bíp lùi, lốp rít theo n.viec_lai

Đường bay là hàm thuần của giờ hạt p.gio(t): quay chậm thì đồ cũng bay chậm, dựng lại lần nào cũng ra y hệt.
Mỗi món một lưới, một vật liệu màu theo góc mặt (thuộc tính 'Mau'), tâm lưới gần trọng tâm để xoay cho tự nhiên."""
import math, zlib
import numpy as np
import bpy, bmesh
from mathutils import Matrix, Quaternion, Vector
import chung

G = 10.5           # như con dốc nhảy trong hieu_ung.py: rơi hơi nhanh, gọn nhịp
CAT = 60.          # trước giây t thì cất xuống dưới đất ngần này mét
TAU = 2*math.pi


def _hex(c): c = np.array([int(c[i:i+2], 16) for i in (1, 3, 5)])/255; return tuple(np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4))
DO, CAM, VANG, LA, XANH, TIM, HONG, TRANG, NAU, DAM, NGOC = map(_hex, ('#f0303a', '#ff8a1c', '#ffc81e', '#3fb84a', '#2490f2', '#9256e8', '#ff6fae', '#fff8ec', '#8a5228', '#1f8038', '#24c6c0'))


# ───────────────────────── khối dựng ─────────────────────────
class Khoi:
    """Gom các khối tròn xoay, ống, hộp bo góc thành một lưới. Màu theo từng mặt nên sọc luôn gọn mép."""
    def __init__(s): s.v, s.f, s.c, s.m, s.n = [], [], [], [], 0

    def luoi(s, H, mau, M=None, muot=True, vong_dai=False, vong_ngang=True):
        """H: (hàng, cột, 3) điểm; nối thành mặt. mau: một màu hoặc hàm(hàng, cột)."""
        H = np.asarray(H, float); a, b = H.shape[:2]; P = H.reshape(-1, 3); P = P if M is None else P @ np.array(M.to_3x3()).T+np.array(M.translation)
        _, dau, ve = np.unique(np.round(P, 6), axis=0, return_index=True, return_inverse=True); ve = ve.ravel()      # điểm trùng ở cực gộp làm một
        for i in range(a if vong_dai else a-1):
            for j in range(b if vong_ngang else b-1):
                q = [ve[x] for x in (i*b+j, i*b+(j+1) % b, (i+1) % a*b+(j+1) % b, (i+1) % a*b+j)]; q = [x for k, x in enumerate(q) if x != q[k-1]]
                if len(set(q)) < 3: continue
                s.f.append([int(x)+s.n for x in q]); s.c.append(mau(i, j) if callable(mau) else mau); s.m.append(muot)
        s.v.append(P[dau]); s.n += len(dau); return s

    def xoay(s, vong, mau, n=20, M=None, muot=True, kin=False, van=lambda i: 0.):
        """Tròn xoay quanh Z. vong: [(bán kính hoặc mảng n bán kính, z)]; kin: vòng cuối nối về vòng đầu (vật có lỗ); van: góc vặn từng vòng, cho sọc lượn."""
        g = np.arange(n)*TAU/n; return s.luoi([np.c_[np.cos(g+van(i))*r, np.sin(g+van(i))*r, np.full(n, z)] for i, (r, z) in enumerate(vong)], mau, M, muot, kin)

    def cau(s, r, mau, n=20, m=12, M=None, van=lambda i: 0.): u = np.linspace(-math.pi/2, math.pi/2, m+1); r = np.broadcast_to(r, 2); return s.xoay([(max(0., r[0]*math.cos(x)) if 0 < k < m else 0., r[1]*math.sin(x)) for k, x in enumerate(u)], mau, n, M, van=van)

    def ong(s, P, r, mau, n=8, M=None, kin=False):
        """Ống tròn theo đường P, r bán kính từng điểm; hai đầu bịt kín."""
        P = np.asarray(P, float); k = len(P); r = np.broadcast_to(r, k); T = (np.roll(P, -1, 0)-np.roll(P, 1, 0)) if kin else np.gradient(P, axis=0); T = T/np.linalg.norm(T, axis=1)[:, None]
        u = np.cross(T[0], (0, 0, 1.) if abs(T[0][2]) < .9 else (1., 0, 0)); g = np.arange(n)*TAU/n; H = []
        for i in range(k): u = u-T[i]*(u @ T[i]); u = u/np.linalg.norm(u); w = np.cross(T[i], u); H.append(P[i]+r[i]*(np.cos(g)[:, None]*u+np.sin(g)[:, None]*w))
        if not kin: H = [np.repeat(P[:1], n, 0), *H, np.repeat(P[-1:], n, 0)]
        return s.luoi(H, mau, M, True, kin)

    def hop(s, co, r, mau, M=None, k=4):
        """Hộp bo góc: co là nửa cạnh (x, y, z), r bán kính bo."""
        co = np.asarray(co, float)-r; q = np.linspace(0, math.pi/2, k); g = [(x+c*math.pi/2, *d) for c, d in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))) for x in q]
        H = [[(d*co[0]+r*math.cos(v)*math.cos(u), e*co[1]+r*math.cos(v)*math.sin(u), z*co[2]+r*math.sin(v)) for u, d, e in g] for z, vs in ((-1, -q[::-1]), (1, q)) for v in vs]
        s.luoi(H, mau, M)
        for z in (-1, 1): s.luoi([[(-co[0], -co[1], z*(co[2]+r)), (co[0], -co[1], z*(co[2]+r))], [(-co[0], co[1], z*(co[2]+r)), (co[0], co[1], z*(co[2]+r))]], mau, M, vong_ngang=False)
        return s

    def xong(s, ten, nham=.42):
        V = np.concatenate(s.v); V = V-(V.min(0)+V.max(0))/2; m = chung.mesh(ten, V, s.f, [chung.vat_lieu(f'DoRoi_VL{round(nham*100)}', (1, 1, 1), nham, thuoc_tinh='Mau', phu_bong=.3)]); m.polygons.foreach_set('use_smooth', s.m)
        b = bmesh.new(); b.from_mesh(m); i = b.faces.layers.int.new('thu'); b.faces.ensure_lookup_table()
        for k, f in enumerate(b.faces): f[i] = k
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5); bmesh.ops.recalc_face_normals(b, faces=b.faces); thu = [f[i] for f in b.faces]; b.faces.layers.int.remove(i); b.to_mesh(m); b.free()
        C = np.repeat(np.c_[np.array(s.c, float)[thu], np.ones(len(thu))], [len(p.vertices) for p in m.polygons], 0)
        m.color_attributes.new('Mau', 'FLOAT_COLOR', 'CORNER').data.foreach_set('color', C.astype('f').ravel()); m.update(); return m


def _M(vt=(0, 0, 0), x=0., y=0., z=0.): return Matrix.Translation(vt) @ Matrix.Rotation(z, 4, 'Z') @ Matrix.Rotation(y, 4, 'Y') @ Matrix.Rotation(x, 4, 'X')
def _la(k, vt, z=0., co=.1): u = np.linspace(0, 1, 6); k.luoi([[(x*co*2, d*co*.62*math.sin(math.pi*x**.8), co*(.55*math.sin(x*2.4)-abs(d)*-.12)+e) for d, e in ((-1, 0), (0, -.012), (1, 0), (0, .012))] for x in u], LA, _M(vt, z=z))


# ───────────────────────── từng món ─────────────────────────
# mỗi hàm trả về (Khoi, cách nằm): 'cau' lăn mọi hướng, 'truc' lăn quanh trục X của món, 'nam' trượt rồi chúi về chỗ nằm vững
def cam(c=0):
    k = Khoi(); k.cau((.215, .2), CAM, 22, 14); k.xoay([(0, .188), (.04, .197), (.03, .212), (0, .214)], DAM, 8); _la(k, (.01, 0, .205), .5, .085); return k, 'cau'
def tao(c=0):
    m = (DO, _hex('#8fd032'))[c % 2]; k = Khoi(); u = np.linspace(0, math.pi, 15)
    k.xoay([(.21*math.sin(x)**.9*(1+.10*math.cos(x)) if 0 < i < 14 else 0, .2*math.cos(x)-.085*math.exp(-(math.sin(x)/.3)**2)*(1 if x < 1.5 else -.6)) for i, x in enumerate(u)], m, 22)
    k.ong([(0, 0, .09), (.005, 0, .16), (.025, 0, .225)], (.012, .012, .017), NAU, 7); _la(k, (.01, 0, .17), 2.4, .1); return k, 'cau'
def dua_hau(c=0): k = Khoi(); k.cau((.225, .31), lambda i, j: DAM if j % 4 == 0 else _hex('#62c94c'), 28, 18, _M(y=math.pi/2), lambda i: .085*(-1)**i); k.ong([(.3, 0, 0), (.335, 0, .01), (.36, 0, .035)], .014, NAU, 7); return k, 'truc'
def chuoi(c=0):
    k = Khoi(); a = np.linspace(-1.05, 1.05, 15); r = .07*np.clip(1.18-np.abs(a/1.05)**5*.9, .25, 1); P = np.c_[.27*np.sin(a), .27*np.cos(a), 0*a]
    k.ong(P, r, lambda i, j: NAU if i < 2 or i > 13 else VANG, 8); k.ong([P[-1], P[-1]+(.02, -.055, 0)], (.02, .024), _hex('#b8a024'), 7); return k, 'nam'


def hop_qua(c=0):
    a, b = ((HONG, VANG), (XANH, TRANG), (TIM, VANG), (DO, TRANG), (NGOC, HONG), (VANG, DO))[c % 6]; x, y, z = ((.22, .22, .17), (.25, .18, .13), (.17, .17, .21))[c % 3]; k = Khoi(); w = .038
    k.hop((x, y, z), .03, a); k.hop((x+.016, y+.016, .045), .018, a, _M((0, 0, z-.03)))
    for p, q in (((w, y+.022, .052), (w, y+.008, z-.02)), ((x+.022, w, .052), (x+.008, w, z-.02))): k.hop(p, .012, b, _M((0, 0, z-.03)), 3); k.hop(q, .008, b, _M((0, 0, -.012)), 3)
    g = np.arange(14)*TAU/14
    for d in (-1, 1): k.ong(np.c_[d*(.085-.085*np.cos(g)), .045*np.sin(g)*(1-np.cos(g))*.5, z+.05+.062*np.sin(g)+.03*(1-np.cos(g))], .02, b, 7, kin=True)      # hai tai nơ
    k.cau((.034, .03), b, 10, 6, _M((0, 0, z+.05))); return k, 'nam'


def _luc_giac(n, r): g = (np.arange(n)*TAU/n) % (math.pi/3)-math.pi/6; return r*math.cos(math.pi/6)/np.cos(g)
def bu_long(c=0):
    m = (XANH, CAM, VANG)[c % 3]; k = Khoi(); M = _M(y=math.pi/2); h = _luc_giac(24, 1.)
    k.xoay([(0, -.24), (.15*h, -.24), (.17*h, -.22), (.17*h, -.13), (.15*h, -.11), (0, -.11)], m, 24, M, False)
    k.xoay([(.078, -.115), *[(.078+.016*(i % 2), -.08+i*.021) for i in range(15)], (.06, .235), (0, .235)], _hex('#dfe6ee'), 18, M); return k, 'truc'
def dai_oc(c=0): m = (VANG, NGOC, HONG)[c % 3]; k = Khoi(); h = _luc_giac(24, 1.); k.xoay([(.10, -.055), (.11, -.075), (.18*h, -.075), (.2*h, -.055), (.2*h, .055), (.18*h, .075), (.11, .075), (.10, .055)], m, 24, _M(), False, True); return k, 'nam'
def lo_xo(c=0): m = (DO, TIM, LA)[c % 3]; k = Khoi(); a = np.linspace(0, TAU*4.5, 82); k.ong(np.c_[np.linspace(-.2, .2, 82), .12*np.cos(a), .12*np.sin(a)], .025, m, 8); return k, 'truc'
def banh_rang(c=0):
    m = (CAM, NGOC, TIM)[c % 3]; k = Khoi(); g = np.arange(64) % 8; r = np.where((g > 1) & (g < 6), .245, .185); t = r-.014
    k.xoay([(.07, -.045), (.08, -.06), (t, -.06), (r, -.045), (r, .045), (t, .06), (.08, .06), (.07, .045)], m, 64, None, False, True); k.xoay([(.066, -.075), (.115, -.075), (.115, .075), (.066, .075)], TRANG, 20, None, False, True); return k, 'nam'


def bong(c=0):
    b = ((DO, TRANG, XANH, VANG), (HONG, VANG, NGOC, TRANG), (CAM, TRANG, LA, TRANG), (TIM, VANG, HONG, TRANG))[c % 4]; r = (.24, .2, .27)[c % 3]
    if c % 2 == 0: k = Khoi(); k.cau(r, lambda i, j: TRANG if i in (0, 15) else b[j//3 % 4], 24, 16); return k, 'cau'
    k = Khoi(); k.cau(r, lambda i, j: b[1] if 6 <= i <= 9 else b[0] if i < 8 else b[2], 24, 16); return k, 'cau'


def mu_bao_hiem(c=0):
    m = (VANG, CAM, XANH, DO)[c % 4]; k = Khoi(); u = np.linspace(0, math.pi/2, 9); n = 28; g = np.arange(n)*TAU/n; vanh = .262+.085*np.clip(-np.sin(g), 0, 1)**2; M = Matrix.Diagonal((.92, 1.08, 1, 1))
    k.xoay([(0, .2), *[(.235*math.sin(x), .22*math.cos(x)) for x in u[1:]], (.24, -.015), (vanh, -.03), (vanh+.008, -.042), (vanh, -.054), (.215, -.045), *[(.215*math.sin(x), .2*math.cos(x)-.01) for x in u[:0:-1]], (0, .19)], m, n, M)
    for x in (-.075, 0, .075): a = np.linspace(-1.15, 1.15, 13); k.ong(np.c_[np.full(13, x), .247*np.sin(a), .222*np.cos(a)*math.cos(x*3.4)], .019+.006*(x == 0), m, 7)
    k.xoay([(0, .0), (.045, 0), (.045, .012), (0, .012)], TRANG, 14, _M((0, -.245, .07), x=1.25)); return k, 'nam'
def non_giao_thong(c=0):
    k = Khoi(); k.hop((.19, .19, .022), .02, CAM, _M((0, 0, -.2))); z = np.array([-.185, -.1, -.1, 0, .06, .06, .15, .25]); r = .145-(z+.185)*.255
    k.xoay([*zip(r, z), (.026, .262), (0, .262)], lambda i, j: TRANG if i in (2, 3, 5) and i != 5 else CAM, 22); return k, 'nam'


def banh_vong(c=0):
    k = Khoi(); M, m = ((HONG, TRANG), (_hex('#6b3a1e'), VANG), (TRANG, DO))[c % 3]; g = np.arange(26)*TAU/26; rng = np.random.default_rng(c+3)
    v = lambda r, a, b: [(.14+r*math.cos(x), r*math.sin(x)) for x in np.linspace(a, b, 14, endpoint=b-a < 6)]
    k.xoay(v(.085, 0, TAU), _hex('#e9a95a'), 26, kin=True); H = [(r+(.006*np.sin(g*5) if i in (0, 13) else 0), z) for i, (r, z) in enumerate(v(.094, -.15, math.pi+.15))]; k.xoay(H, M, 26)
    for a in np.arange(14)*TAU/14: d, e = .14+rng.uniform(-.045, .045), rng.uniform(0, 3.1); z = math.sqrt(max(0, .096**2-(d-.14)**2)); k.ong([(d*math.cos(a)+q*.02*math.cos(e), d*math.sin(a)+q*.02*math.sin(e), z) for q in (-1, 0, 1)], .008, (m, NGOC, XANH, VANG)[rng.integers(4)], 5)
    return k, 'nam'
def keo_goi(c=0):
    a, b = ((DO, TRANG), (XANH, VANG), (LA, HONG), (TIM, NGOC))[c % 4]; k = Khoi(); M = _M(y=math.pi/2); k.cau((.13, .15), lambda i, j: a if j//3 % 2 else b, 24, 14, M, lambda i: i*.11)
    for d in (-1, 1): g = np.arange(24) % 4; k.xoay([(.03, d*.135), (np.where(g < 2, .12, .085), d*.245), (np.where(g < 2, .11, .08), d*.25), (.022, d*.15)], a, 24, M, False)
    return k, 'truc'
def keo_mut(c=0):
    a, b = ((HONG, TRANG), (VANG, DO), (NGOC, TRANG), (TIM, VANG))[c % 4]; k = Khoi(); n = 32; M = _M((0, .12, 0))
    k.xoay([(0, -.038), *[(r, -.04) for r in (.04, .075, .11)], (.15, -.03), (.16, 0), (.15, .03), *[(r, .04) for r in (.11, .075, .04)], (0, .038)], lambda i, j: a if j//4 % 2 else b, n, M, van=lambda i: .38*min(i, 10-i)); k.ong([(0, -.03, 0), (0, -.2, 0), (0, -.34, 0)], .014, TRANG, 8); return k, 'nam'


# tên: (các món, số món, độ nảy, to gấp mấy)
BANG = {'trai_cay': ((cam, tao, dua_hau, chuoi), 7, .5, 1.1), 'hop_qua': ((hop_qua,), 6, .42, 1.1), 'oc_vit': ((bu_long, dai_oc, lo_xo, banh_rang), 8, .46, 1.),
        'bong': ((bong,), 7, .64, 1.1), 'non': ((mu_bao_hiem, non_giao_thong), 5, .44, 1.2), 'banh_keo': ((banh_vong, keo_goi, keo_mut), 8, .46, 1.15)}
KIEU = tuple(BANG)


# ───────────────────────── đường bay ─────────────────────────
def _nam_vung(V, R):
    """Chỉnh tư thế R quanh hai trục ngang để trọng tâm thấp nhất: đúng chỗ vật nằm vững trên đất phẳng."""
    cao = lambda R: -(V @ R[2]).min()
    for buoc in (.12, .03, .008, .002):
        for _ in range(12):
            thu = [np.array(Matrix.Rotation(g, 3, a)) @ R for a in 'XY' for g in (-buoc, buoc)]; q = min(thu, key=cao)
            if cao(q) >= cao(R)-1e-7: break
            R = q
    return R


def _dau_nay(z0, dinh, e, n):
    """Các chặng bay [(giây bắt đầu, dài, tốc độ lên, cao lúc đầu)]: cung đầu từ độ cao z0, sau đó n lần nảy giảm dần."""
    v = math.sqrt(2*G*max(.3, dinh-z0)); T = (v+math.sqrt(v*v+2*G*z0))/G; ra = [(0., T, v, z0)]; t, v = T, (G*T-v)*e
    for _ in range(n): ra.append((t, 2*v/G, v, 0.)); t += 2*v/G; v *= e
    return ra, t


def tung(p, kieu, t, P, huong, san, hat, so=None):
    """Đồ kiểu `kieu` bật ra từ điểm P ở giây t, tỏa quanh hướng ngang `huong`. san(x, y) -> độ cao mặt đất. hat: số hạt giống. Trả về các vật vừa dựng."""
    if kieu not in BANG: raise ValueError(f"không có đồ rơi {kieu!r}, chọn trong: {', '.join(KIEU)}")
    mon, n, nay, to = BANG[kieu]; n = n if so is None else max(1, min(12, int(so))); rg = np.random.default_rng([zlib.crc32(f'do_roi|{kieu}'.encode()), int(hat) & 0xffffffff])
    P = Vector(P); h = Vector((huong[0], huong[1], 0)); h = h.normalized() if h.length > 1e-6 else Vector((0, -1, 0)); goc0 = math.atan2(h.y, h.x); tu = int(rg.integers(0, 12)); ra, dich = [], []
    F = np.arange(math.floor(t*24+1e-6)+1, p.so_khung+2+p._dau_duoi) if t >= 0 else np.arange(-1, p.so_khung+2+p._dau_duoi); u0 = p.gio(t); thu = rg.permutation(n)
    for i in range(n):
        k = tu+i; ham = mon[k % len(mon)]; bien = k//len(mon) if len(mon) > 1 else k; ten = f'DoRoi_{ham.__name__}{bien % 12}'; me = bpy.data.meshes.get(ten)
        if me is None: kh, nam = ham(bien % 12); me = kh.xong(ten); me['nam'] = nam
        nam = me['nam']; V = np.empty(len(me.vertices)*3, 'f'); me.vertices.foreach_get('co', V); co = to*rg.uniform(.92, 1.1); V = V.reshape(-1, 3).astype(float)*co
        for _ in range(40):      # chỗ nằm cuối cùng không chồng lên món khác
            goc = goc0+((i+.5+rg.uniform(-.35, .35))/n*2-1)*1.25; xa = 1.9+2.6*((thu[i]+rg.random())/n)
            C = np.array([P.x+xa*math.cos(goc), P.y+xa*math.sin(goc)])
            if all(np.linalg.norm(C-c) > .62*to for c in dich): break
        dich.append(C); d = Vector((math.cos(goc), math.sin(goc), 0)); ngang = Vector((-d.y, d.x, 0))      # lăn tới theo d là xoay thuận quanh trục ngang
        # tư thế nằm yên
        quay = goc+math.pi/2+rg.uniform(-.1, .1) if nam == 'truc' else rg.uniform(0, TAU); R = np.array(Matrix.Rotation(quay, 3, 'Z'))
        if nam == 'cau': R = R @ np.array(Matrix.Rotation(rg.uniform(-1.9, 1.9), 3, 'X'))
        elif ham is non_giao_thong and i % 2: R = R @ np.array(Matrix.Rotation(math.pi/2+.3, 3, 'X'))      # nón đổ nằm nghiêng
        if nam != 'cau': R = _nam_vung(V, R)
        r = -(V @ R[2]).min(); e = nay*rg.uniform(.92, 1.06); so_nay = 4 if kieu == 'bong' else 3 if nam != 'nam' else 2+int(rg.random() < .4)
        g0 = san(P.x, P.y); z0 = max(.05, P.z-g0-r); chang, T = _dau_nay(z0, rg.uniform(1.5, 3.), e, so_nay)
        # đi ngang: mỗi lần chạm đất chậm lại, rồi lăn (trượt) tắt dần
        giu = .8 if nam != 'nam' else .66; lan = rg.uniform(.9, 1.5) if nam != 'nam' else rg.uniform(.22, .34); v_ = [giu**j for j in range(len(chang))]; vc = giu**len(chang); tong = sum(a*c[1] for a, c in zip(v_, chang))+vc*lan/2; v0 = xa/tong; S = np.r_[0, np.cumsum([v0*a*c[1] for a, c in zip(v_, chang)])]
        dat = [san(P.x+d.x*x, P.y+d.y*x) if j else g0 for j, x in enumerate(S)]
        # xoay: góc còn phải xoay, về 0 đúng lúc nằm yên. Món lăn được thì lúc lăn góc = quãng đường chia bán kính
        truc = ngang if nam != 'nam' else (ngang+Vector((0, 0, rg.uniform(-.5, .5)))+d*rg.uniform(-.35, .35)).normalized()
        if nam != 'nam': cuoi = (xa-S[-1])/r; them = [v0*a*c[1]/r*(1.25 if j else 1.)+(2.5 if j == 0 else 0) for j, (a, c) in enumerate(zip(v_, chang))]
        else: cuoi = 0.; q = rg.uniform(.9, 1.25); them = [TAU*q, *[math.pi*.62*.62**j for j in range(len(chang)-1)]]
        con = np.r_[np.cumsum(them[::-1])[::-1], 0]+cuoi
        o = bpy.data.objects.new(ten, me); p.cot.objects.link(o); o.rotation_mode = 'QUATERNION'; Q0 = Matrix(R.tolist()).to_quaternion(); cu = None; dung = False

        def khoa(f): o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f); o.keyframe_insert('scale', frame=f)
        if t >= 0: o.location = (P.x, P.y, P.z-CAT); o.rotation_quaternion = Quaternion(truc, con[0]) @ Q0; o.scale = (co,)*3; khoa(int(F[0])); cu = o.rotation_quaternion.copy()
        for f in F:
            x = p.gio(f/24)-u0
            if x < 0: continue
            j = next((j for j, c in enumerate(chang) if x < c[0]+c[1]), None)
            if j is not None: c = chang[j]; w = (x-c[0])/c[1]; s_ = S[j]+(S[j+1]-S[j])*w; goc_ = con[j]+(con[j+1]-con[j])*w; z = dat[j]+(dat[j+1]-dat[j])*w+r+c[3]+c[2]*(x-c[0])-G*(x-c[0])**2/2; lac = 0.
            else: w = min(1., (x-T)/lan); s_ = S[-1]+(xa-S[-1])*w*(2-w); goc_ = cuoi*(1-w)**2; z = -1e9; lac = (.16*math.exp(-6*(x-T))*math.sin(17*(x-T)) if nam == 'nam' and x-T < 1.1 else 0.)*max(0., 1-(x-T)/1.1); dung = x-T > max(lan, 1.1)
            X, Y = P.x+d.x*s_, P.y+d.y*s_; g = san(X, Y); dx, dy = (max(-.3, min(.3, (san(X+a, Y+b)-san(X-a, Y-b))/.3)) for a, b in ((.15, 0), (0, .15)))
            Q = Vector((0, 0, 1)).rotation_difference(Vector((-dx, -dy, 1)).normalized()) @ Quaternion(truc, goc_+lac) @ Q0      # nghiêng theo mặt đường dốc
            W = V @ np.array(Q.to_matrix()).T; z = max(z, g-float((W[:, 2]-dx*W[:, 0]-dy*W[:, 1]).min()))      # không điểm nào chìm dưới mặt đất
            if cu is not None and cu.dot(Q) < 0: Q.negate()
            o.location = (X, Y, z); o.rotation_quaternion = cu = Q; o.scale = (co*min(1., .35+x*7),)*3; khoa(int(f)+1)
            if dung: break      # nằm yên rồi: giá trị cuối giữ tới hết phim
        khoa(int(F[-1])+1); ra.append(o)
    return ra


# ───────────────────────── tiếng ─────────────────────────
def am_tu_dong(p, CO, gan):
    """Các lớp âm theo việc lái của từng xe. gan(đầu tên, giây): cảnh đã tự đặt tiếng đó gần lúc ấy thì thôi."""
    ra = []
    def them(ten, t, den, to, nv, lap=False, canh=None):
        if ten in CO and 0 <= t < p.giay and not gan(canh or ten, t): ra.append(dict(kieu='am', ten=ten, t=float(t), den=float(min(p.giay, den)), to=float(to), toc=1., lap=lap, nv=nv, **({} if lap else {'mo': True})))
    for n in p.nv:
        for w in getattr(n, 'viec_lai', ()):
            L, t, den = w['loai'], w['t'], w.get('den', w['t']+1)
            if L == 'va' and w.get('chinh'): m = min(1.3, max(.5, float(w.get('manh', 1)))); them('va_cham', t, p.giay, .75*m, n); them('mop_bung', t+.75, p.giay, .6*m, n)
            elif L == 'lui': them('bip_lui', t, den, .38, n, True)
            elif L in ('drift', 'vong') or L in ('re', 'quay_dau') and w.get('drift'): them('lop_rit', t, den+.1, .5, n, True)
    return ra
