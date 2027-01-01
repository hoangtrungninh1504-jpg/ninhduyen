"""Kho đồ vật 3D có sẵn: dựng bằng bpy rồi cất thành lưới gọn, đúng dạng đồ người dùng tự nhập (xem do_vat.py), nên p.do_vat đặt được ngay.

  python do_san.py dung <thư mục ra> [mã ...]    dựng lưới từng món -> <ra>/<mã>.npz, rồi ghi <ra>/do_san.json
  python do_san.py chup <thư mục ra> [mã ...]    chụp ảnh từng món -> <ra>/<mã>.webp
  python do_san.py ds                            in danh sách món

Chỉ người làm app chạy tệp này; máy người dùng dùng thẳng thư mục do_san/. Mọi hình đều nguyên bản: một phần lấy từ hình đã có
trong may_moc.py (đồ vật sống, bỏ mặt và tay chân), thanh_pho.py, duong_rung.py, do_roi.py, phần còn lại dựng ở đây.
Mét, trục Z lên, mặt trước nhìn về -Y, đáy ở z = 0. Màu viết '#rrggbb' hoặc bộ ba tuyến tính."""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from math import pi, sin, cos

GO, GO_DAM, GO_SANG, SAT, DEN, TRANG = '#c98a4b', '#8a5228', '#e3b06f', '#7f8a99', '#2a2d38', '#fbfaf4'
DO, CAM, VANG, LA, XANH, TIM, HONG, NGOC, KEM = '#f0303a', '#ff8a1c', '#ffc81e', '#3fb84a', '#2490f2', '#9256e8', '#ff6fae', '#24c6c0', '#ffe9c2'
BONG = (DO, VANG, XANH, HONG, LA, CAM, TIM)
NGAN_TG = 9000      # tam giác nhiều nhất của một món


class Vat:
    """Gom các khối thành một lưới tam giác, mỗi mặt một màu (hoặc mỗi góc một màu) và một chất liệu (nhám, kim loại, sáng, kính)."""
    def __init__(s): s.V, s.T, s.C, s.M, s.n = [], [], [], [], 0

    def them(s, g, mau_, nham=.5, kim=0., sang=0., kinh=0., dat_=None, R=None, ti=1.):
        """g: (đỉnh, mặt). mau_: một màu, hàm(điểm) -> màu từng góc, hoặc mảng màu từng góc tam giác."""
        import may_moc as mm
        v = np.asarray(g[0], float)*ti; v = v if R is None else v @ np.asarray(R).T; v = v if dat_ is None else v+np.asarray(dat_, float)
        t = np.array([(q[0], q[i], q[i+1]) for q in g[1] for i in range(1, len(q)-1)], int)
        if callable(mau_): p = v[t]; c = p.mean(1, keepdims=True); C = np.asarray(mau_((p+(c-p)*.04).reshape(-1, 3)), float).reshape(-1, 3, 3)
        elif isinstance(mau_, np.ndarray): C = mau_
        else: C = np.broadcast_to(mm.mau(mau_), (len(t), 3, 3))
        s.V.append(v); s.T.append(t+s.n); s.C.append(np.array(C, float)); s.M.append(np.tile((nham, kim, sang, kinh), (len(t), 1))); s.n += len(v); return s

    def xong(s, cao=None, rong=None):
        """Lưới đúng dạng luoi.npz, đứng trên đất; cao hoặc rong: cỡ thật, mét."""
        import do_vat as dv
        V, T, C, B = np.concatenate(s.V), np.concatenate(s.T), np.concatenate(s.C), np.round(np.concatenate(s.M), 2); S = np.linalg.norm(np.cross(V[T[:, 1]]-V[T[:, 0]], V[T[:, 2]]-V[T[:, 0]]), axis=1); g = S > 1e-9; T, C, B = T[g], C[g], B[g]
        vl, M = np.unique(B, axis=0, return_inverse=True); M = M.ravel()
        if len(T) > NGAN_TG: V, I, C, M = dv.giam(V, T, C, M, NGAN_TG); V, J, g = dv._han(V[I]); T, C, M = J[g], C[g], M[g]
        dung, J = np.unique(T, return_inverse=True); V, T = V[dung], J.reshape(-1, 3); a, b = V.min(0), V.max(0); V = V-np.array([(a[0]+b[0])/2, (a[1]+b[1])/2, a[2]])
        V = V*(cao/(b-a)[2] if cao else rong/(b-a)[0] if rong else 1.); dung, J = np.unique(M, return_inverse=True)
        return dict(V=V.astype('f4'), T=T.astype('i4'), C=np.round(dv._srgb(C)*255).astype('u1'), M=J.ravel().astype('u1'), vl=vl[dung].astype('f4'))

    # ---- khối hay dùng
    def hop(s, co, c, mau_, bo=.02, R=None, **k): import may_moc as mm; return s.them(mm.bo_hop(co, bo, 2), mau_, dat_=c, R=R, **k)
    def tru(s, r, z0, z1, mau_, c=(0, 0), r1=None, n=28, bo=.012, **k):
        import may_moc as mm; r1 = r if r1 is None else r1; b = min(bo, r*.45, r1*.45, (z1-z0)*.45); return s.them(mm.xoay_tron([(r-b, z0), (r, z0+b), (r1, z1-b), (r1-b, z1)], n), mau_, dat_=(*c, 0), **k)
    def ong(s, P, r, mau_, n=10, chia=4, **k): import may_moc as mm; return s.them(mm.ong_dan(P, r, n, chia), mau_, **k)
    def cau(s, r, c, mau_, n=20, **k): import may_moc as mm; return s.them(mm.cau(r, c, n), mau_, **k)
    def tien(s, bd, mau_, n=32, muot=0, c=(0, 0, 0), R=None, **k): import may_moc as mm; return s.them(mm.xoay_tron(mm.muot_bd(bd, muot) if muot else bd, n), mau_, dat_=c, R=R, **k)
    def vanh(s, P, day, c, mau_, R=None, **k):
        """Tấm phẳng viền P (n, 2) trong mặt xz, dày theo y."""
        P = np.asarray(P, float); n = len(P); v = np.concatenate([np.c_[P[:, 0], np.full(n, y), P[:, 1]] for y in (-day/2, day/2)]); q = P.mean(0); v = np.r_[v, [[q[0], -day/2, q[1]], [q[0], day/2, q[1]]]]; i = np.arange(n); j = (i+1) % n
        import may_moc as mm; return s.them(mm.ngoai((v, [*map(list, np.c_[i, j, np.full(n, 2*n)]), *map(list, np.c_[j+n, i+n, np.full(n, 2*n+1)]), *map(list, np.c_[i, i+n, j+n, j])])), mau_, dat_=c, R=R, **k)
    def chu(s, text, cao, c, mau_, rong=None, day=.02, R=None, **k):
        """Chữ nổi nhìn về -Y, tâm ở c."""
        import thanh_pho as tp
        q = tp.K(); tp.chu(q, text, cao, 0, 0, 0, (1, 1, 1), day, rong); V = np.concatenate(q.V); return s.them((V, [list(f) for F, _ in q.F for f in F]), mau_, dat_=c, R=R, **k)


# ───────────────────────── lấy lại hình đã có ─────────────────────────
def tu_mon(ten, m1=None, m2=None):
    """Thân một đồ vật sống trong may_moc.Do, không mặt, không tay chân."""
    import bpy, may_moc as mm
    a = mm.DO_MAU[ten]; B = mm.Ban('ds', None); B.cot = lambda v: {'hong': np.ones(len(v))}; getattr(mm.Do, ten)(B, mm.mau(m1 or a[0]), mm.mau(m2 or a[1])); s = Vat()
    for q in B.mem:
        t = [(f[0], f[i], f[i+1]) for f in q['f'] for i in range(1, len(f)-1)]; m = q['m']; nut = m.node_tree.nodes; b = nut.get('Principled BSDF'); c = q.get('mau')
        if b is None: o = next(x for x in nut if x.bl_idname == 'ShaderNodeBsdfTransparent'); s.them((q['v'], q['f']), tuple(o.inputs[0].default_value)[:3], .2, kinh=1.); continue
        k = dict(nham=max(.3, b.inputs['Roughness'].default_value), kim=min(.6, b.inputs['Metallic'].default_value), sang=min(1., b.inputs['Emission Strength'].default_value)*(sum(b.inputs['Emission Color'].default_value[:3]) > 0))
        if c is None: s.them((q['v'], q['f']), tuple(b.inputs['Base Color'].default_value)[:3], **k); continue
        c = np.asarray(c)[:, :3]; s.them((q['v'], q['f']), c.reshape(-1, 3, 3) if len(c) == 3*len(t) and len(c) != len(q['v']) else c[np.array(t)], **k)
    return s

def tu_pho(k):
    """Một khối K của thanh_pho.py (cột đèn, ghế, bồn hoa)."""
    s = Vat(); V, C = np.concatenate(k.V), np.concatenate(k.C)[:, :3]
    for F, m in k.F: t = np.concatenate([F[:, [0, i, i+1]] for i in range(1, F.shape[1]-1)]); s.them((V, t.tolist()), C[t], .55)
    return s

def tu_rung(me, mau_, nham=.85, chim=0.):
    """Lưới cây, đá của duong_rung.py; mau_: (màu tối, màu sáng) của từng vật liệu. Phần dưới đất bỏ đi; chim: cho chìm thêm ngần này phần chiều cao (tảng đá)."""
    import may_moc as mm
    V = np.array([v.co[:] for v in me.vertices]); a = np.array([x.value for x in me.attributes['sac'].data]); s = Vat()
    if chim: V[:, 2] -= V[:, 2].min()+np.ptp(V[:, 2])*chim
    duoi = V[:, 2] <= 0; V[:, 2] = np.maximum(V[:, 2], 0)
    for i, (x, y) in enumerate(mau_):
        F = [list(p.vertices) for p in me.polygons if p.material_index == i and not duoi[list(p.vertices)].all()]
        if F: t = np.array([(f[0], f[j], f[j+1]) for f in F for j in range(1, len(f)-1)]); s.them((V, F), (1-a[t][..., None])*np.array(mm.mau(x))+a[t][..., None]*np.array(mm.mau(y)), nham)
    return s

def tu_roi(ten, c=0, R=None):
    """Món trong do_roi.py."""
    import do_roi as dr
    k, _ = getattr(dr, ten)(c); s = Vat(); V = np.concatenate(k.v); V = V if R is None else V @ np.asarray(R).T; C = []
    for f, m in zip(k.f, k.c): C += [[m]*3]*(len(f)-2)
    return s.them((V, k.f), np.array(C, float), .42)


def _xoay(x=0., y=0., z=0.): import may_moc as mm; return mm.Rz(math.radians(z)) @ mm.Ry(math.radians(y)) @ mm.Rx(math.radians(x))
def _soc(*mau_, n=12, truc=0):
    """Màu sọc múi quanh trục đứng."""
    import may_moc as mm
    M = np.array([mm.mau(m) for m in mau_]); return lambda p: M[(np.floor((np.arctan2(p[:, 1], p[:, 0])+pi)/(2*pi)*n).astype(int)) % len(M)]


# ───────────────────────── bàn ghế ─────────────────────────
def ban_tron():
    s = Vat(); s.tien([(.60, .70), (.64, .715), (.64, .735), (.60, .75)], GO_SANG, 44); s.tru(.05, .05, .71, GO_DAM); s.tien([(.30, 0), (.31, .02), (.20, .05), (.07, .10), (.055, .16)], GO_DAM, 32, 3)
    s.tien([(.20, .752), (.215, .758), (.19, .768)], TRANG, 32); s.tien([(.05, .768), (.085, .80), (.09, .87), (.06, .93), (.065, .95)], NGOC, 24, 3, nham=.3)
    for i, (x, y, z, m) in enumerate(((0, 0, 1.12, HONG), (.07, .03, 1.08, VANG), (-.07, .02, 1.07, DO), (.01, -.06, 1.06, TRANG))): s.ong([(0, 0, .93), (x*.6, y*.6, z-.08), (x, y, z)], .007, LA, 6); _hoa(s, (x, y, z), .055, m)
    return s.xong(cao=1.2)

def _hoa(s, c, r, mau_, nhi=VANG, canh=6, R=None):
    R = np.eye(3) if R is None else np.asarray(R); c = np.asarray(c, float)
    for i in range(canh): a = i*2*pi/canh; s.cau((r*.48, r*.36, r*.16), (0, 0, 0), mau_, 10, dat_=c+R @ np.array([cos(a)*r*.62, sin(a)*r*.62, 0]), R=R @ _xoay(z=math.degrees(a)), nham=.6)
    s.cau((r*.34, r*.34, r*.24), (0, 0, 0), nhi, 10, dat_=c+R @ np.array([0, 0, r*.06]), R=R, nham=.6)

def ban_da_ngoai():
    s = Vat()
    for i in range(5): s.hop((1.9, .145, .045), (0, (i-2)*.155, .76), GO if i % 2 else GO_SANG, .012)
    for y in (-.78, .78): [s.hop((1.9, .145, .045), (0, y+d, .45), GO_SANG if d < 0 else GO, .012) for d in (-.078, .078)]
    for x in (-.68, .68):
        s.hop((.07, 1.72, .08), (x, 0, .39), GO_DAM, .012); s.hop((.07, .76, .07), (x, 0, .70), GO_DAM, .012)
        for g in (-1, 1): s.hop((.065, .09, .86), (x, g*.44, .37), GO_DAM, .012, _xoay(x=g*27))
    return s.xong(rong=1.9)

def ghe_go():
    s = Vat(); s.hop((.46, .44, .05), (0, 0, .45), GO_SANG, .02)
    for x in (-.19, .19): s.ong([(x, -.18, .44), (x*1.1, -.20, 0)], .026, GO, 10); s.ong([(x*1.1, .21, 0), (x, .18, .45), (x*.98, .24, 1.0)], .026, GO, 10); s.ong([(x*1.05, -.19, .2), (x*1.05, .195, .2)], .016, GO_DAM, 8)
    for z, r in ((.64, .07), (.78, .07), (.94, .11)): s.hop((.40, .03, r), (0, .195+(z-.45)*.10, z), GO_SANG if r > .1 else GO, .012, _xoay(x=-6))
    return s.xong(cao=1.02)

def ghe_nhua():
    """Ghế đẩu nhựa đỏ quen thuộc ở quán vỉa hè."""
    s = Vat(); s.hop((.34, .34, .05), (0, 0, .445), DO, .022, nham=.32)
    import may_moc as mm
    s.them(mm.vong_xuyen(.045, .009, 20, 8), '#b81d28', dat_=(0, 0, .470)); s.tru(.040, .466, .472, '#6d1017', n=20, bo=.002)
    for x in (-1, 1):
        for y in (-1, 1): s.ong([(x*.135, y*.135, .43), (x*.175, y*.175, .0)], [.034, .024], DO, 10, nham=.32)
    for z, r in ((.16, .157), (.33, .145)):
        for a in range(4): s.hop((2*r, .014, .035), (r*sin(a*pi/2), -r*cos(a*pi/2), z), '#d9252f', .006, _xoay(z=a*90), nham=.32)
    return s.xong(cao=.47)

def ghe_cong_vien(): import thanh_pho as tp; return tu_pho(tp.ghe()).xong(rong=1.7)

def ghe_bai_bien():
    s = Vat(); B = np.array([(-.02, -.86, .30), (0, .08, .30), (0, .74, .78)])
    for x in (-.31, .31): s.ong([(x, -.88, .29), (x, .08, .29)], .025, TRANG, 10); s.ong([(x, .06, .29), (x, .78, .80)], .025, TRANG, 10); s.ong([(x, -.70, .28), (x, -.70, 0)], .022, TRANG, 10); s.ong([(x, .10, .28), (x, .32, 0)], .022, TRANG, 10); s.ong([(x, .52, .60), (x, .50, 0)], .02, TRANG, 8)
    for i in range(8): s.hop((.60, .112, .03), (0, -.80+i*.118, .315), XANH if i % 2 else TRANG, .012)
    for i in range(7): t = (i+.6)/7.2; s.hop((.60, .112, .03), (0, .09+t*.66, .315+t*.47), TRANG if i % 2 else XANH, .012, _xoay(x=35.5))
    s.hop((.44, .16, .08), (0, .66, .78), VANG, .035, _xoay(x=35.5)); return s.xong(rong=.68)

def du_bai_bien():
    import may_moc as mm
    s = Vat(); n = 64; g = mm.xoay_tron([(.02, 1.96), (1.20, 1.80), (1.24, 1.795)]+[(1.24*cos(a), 1.80+.46*sin(a)) for a in np.linspace(.04, pi/2, 10)], n); s.them(g, _soc(DO, TRANG, n=16), .6); s.ong([(0, 0, 0), (0, 0, 2.28)], .03, TRANG, 12); s.cau(.05, (0, 0, 2.30), VANG, 14)
    s.tien([(.34, 0), (.30, .05), (.16, .12), (.04, .15)], '#f2d9a0', 30, 3, nham=.9); return s.xong(cao=2.35)


# ───────────────────────── tiệc ─────────────────────────
def banh_sinh_nhat():
    import may_moc as mm
    s = Vat(); s.tien([(.36, 0), (.38, .008), (.38, .02), (.35, .03)], '#d9e6f2', 44, nham=.3); z = .03
    for r, h, m, k in ((.32, .16, '#ffb3d1', 22), (.235, .14, '#fff3dc', 17), (.15, .12, '#a8dcff', 12)):
        s.tien([(r-.012, z), (r, z+.012), (r, z+h-.02), (r-.02, z+h)], m, 48, nham=.5)
        for i in range(k): a = 2*pi*i/k; s.cau((.024, .024, .02), (cos(a)*r, sin(a)*r, z+.016), TRANG, 8, nham=.5)
        for i in range(k): a = 2*pi*i/k; l = .03+.022*((i*7) % 3); s.cau((.026, .026, l), (cos(a)*(r-.004), sin(a)*(r-.004), z+h-.018-l*.5), HONG if m == '#fff3dc' else TRANG, 8, nham=.4)
        z += h
    for i in range(5): a = 2*pi*i/5+.3; x, y = cos(a)*.09, sin(a)*.09; s.ong([(x, y, z-.01), (x, y, z+.11)], .010, BONG[i], 8); s.cau((.013, .013, .026), (x, y, z+.142), '#ffb52e', 8, sang=1.)
    s.cau(.032, (0, 0, z+.02), DO, 14, nham=.3); return s.xong(cao=.62)

def hop_qua(): return tu_mon('hop_qua', XANH, VANG).xong(cao=.62)
def li_xi():
    """Bao lì xì đỏ dựng đứng, nắp gập và hình bông mai năm cánh vàng."""
    s = Vat(); s.hop((.17, .016, .26), (0, 0, .13), DO, .006, nham=.4); s.them(([(-.085, -.010, .258), (.085, -.010, .258), (.03, -.013, .205), (-.03, -.013, .205), (-.085, -.007, .258), (.085, -.007, .258), (.03, -.007, .205), (-.03, -.007, .205)], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]), '#c81e2c', .45)
    for i in range(5): a = pi/2+2*pi*i/5; s.cau((.021, .006, .021), (cos(a)*.026, -.010, .105+sin(a)*.026), VANG, 14, nham=.35, kim=.3)
    s.cau((.012, .008, .012), (0, -.012, .105), CAM, 12); s.hop((.15, .004, .006), (0, -.009, .030), VANG, .002, nham=.35, kim=.3); s.hop((.15, .004, .006), (0, -.009, .180), VANG, .002, nham=.35, kim=.3); return s.xong(cao=.26)
def phao_hoa_tay():
    """Que pháo bông: tay cầm là que, đầu que tóe tia sáng. Mọi tia là khối phát sáng nên tách riêng được để cho lấp lánh."""
    s = Vat(); s.ong([(0, 0, 0), (0, 0, .34)], .006, SAT, 8, 2, kim=.4, nham=.4); s.ong([(0, 0, .20), (0, 0, .36)], .010, '#7a6a55', 8, 2); n = 46
    for i in range(n):
        z = 1-2*(i+.5)/n; r = math.sqrt(1-z*z); a = i*2.39996; u = np.array((cos(a)*r, sin(a)*r, z)); l = .09+.07*((i*37) % 11)/10; c = np.array((0, 0, .38)); s.ong([tuple(c+u*.012), tuple(c+u*l)], [.0045, .0015], ('#fff3b0', '#ffd24a', '#ffb02e')[i % 3], 5, 1, sang=1.)
        if i % 3 == 0: s.cau(.008, tuple(c+u*(l+.012)), '#fff8d8', 8, sang=1.)
    s.cau(.022, (0, 0, .38), '#ffffff', 12, sang=1.); return s.xong(cao=.56)
def chong_qua():
    s = Vat()
    for co, c, g, a, b in (((.52, .46, .36), (0, 0, .18), 8, DO, VANG), ((.40, .36, .28), (-.02, .01, .50), -14, NGOC, TRANG), ((.26, .24, .20), (.02, 0, .74), 22, TIM, HONG), ((.26, .26, .24), (.44, -.12, .12), -25, VANG, DO)):
        R = _xoay(z=g); s.hop(co, c, a, .015, R); s.hop((co[0]+.02, co[1]+.02, .06), (c[0], c[1], c[2]+co[2]/2-.025), a, .012, R)
        for d in ((.05, co[1]+.026, co[2]+.012), (co[0]+.026, .05, co[2]+.012)): s.hop(d, c, b, .004, R, nham=.35)
        z = c[2]+co[2]/2+.01; import may_moc as mm
        for sg in (-1, 1): s.them(mm.vong_xuyen(.045, .016, 20, 8, 'y'), b, dat_=(c[0]+sg*.05*cos(math.radians(g)), c[1]+sg*.05*sin(math.radians(g)), z+.03), R=R @ _xoay(y=sg*35), nham=.35)
        s.cau(.022, (c[0], c[1], z+.012), b, 10, nham=.35)
    return s.xong(cao=.92)

def _bong_bay(s, c, r, m):
    s.tien([(.0, -1.18), (.10, -1.16), (.045, -1.08), (.30, -.86), (.78, -.34), (.98, .16), (.84, .64), (.46, .93), (0, 1.02)], m, 20, 3, c=c, R=np.eye(3)*r, nham=.3)

def chum_bong():
    s = Vat(); P = ((0, 0, 2.28), (.30, .05, 2.02), (-.30, -.03, 2.05), (.02, .28, 1.95), (-.04, -.29, 1.92), (.26, -.20, 1.66), (-.26, .18, 1.66))
    for (x, y, z), m in zip(P, BONG): _bong_bay(s, (x, y, z), .24, m); s.ong([(x, y, z-.28), (x*.5, y*.5, 1.0), (0, 0, .22)], .006, TRANG, 5, 5)
    s.hop((.24, .24, .20), (0, 0, .10), XANH, .02); s.hop((.245, .05, .205), (0, 0, .10), VANG, .004); s.hop((.05, .245, .205), (0, 0, .10), VANG, .004); return s.xong(cao=2.52)

def cong_bong():
    """Cổng chào kết bằng bóng bay, đặt ngang lối đi."""
    s = Vat(); n = 34; r = np.random.RandomState(4)
    for i in range(n):
        t = i/(n-1); a = pi*t; x, z = 1.75*cos(a), 1.35+1.35*sin(a) if 0 < t < 1 else 1.35
        for k in range(2): q = .20+.06*r.rand(); s.cau((q, q, q*1.06), (x+.14*cos(a)*(k*2-1)+.04*r.randn(), (.13 if (i+k) % 2 else -.13)+.02*r.randn(), z+.14*sin(a)*(k*2-1)), (HONG, TRANG, VANG, XANH)[(i+2*k) % 4], 12, nham=.3)
    for sg in (-1, 1):
        for i in range(6): [s.cau(.215+.02*(i % 2), (sg*1.75+(.13 if (i+k) % 2 else -.13), .14*(2*k-1), .20+i*.205), (XANH, HONG, TRANG, VANG)[(i+2*k) % 4], 12, nham=.3) for k in range(2)]
    return s.xong(cao=3.0)

def cup_vang():
    s = Vat(); s.hop((.24, .24, .10), (0, 0, .05), DEN, .012); s.hop((.20, .20, .05), (0, 0, .125), GO_DAM, .01); s.hop((.14, .006, .045), (0, -.122, .05), VANG, .002, kim=.5, nham=.3)
    s.tien([(.07, .15), (.075, .165), (.03, .20), (.024, .26), (.045, .29), (.11, .34), (.145, .44), (.155, .56), (.165, .575), (.145, .575), (.13, .45), (.0, .36)], VANG, 40, 3, kim=.5, nham=.3)
    for sg in (-1, 1): s.ong([(sg*.145, 0, .54), (sg*.235, 0, .53), (sg*.235, 0, .44), (sg*.11, 0, .36)], .013, VANG, 10, 6, kim=.5, nham=.3)
    import may_moc as mm; s.them(mm.tam_day(mm._sao(5, .055, .026, 2), .03), TRANG, dat_=(0, -.147, .46), nham=.35); return s.xong(cao=.60)

def bong_da():
    """Mười hai mảng đen năm cạnh ôm sát mặt cầu trắng."""
    g = (1+5**.5)/2; I = np.array([(0, a, b*g) for a in (-1, 1) for b in (-1, 1)]+[(a, b*g, 0) for a in (-1, 1) for b in (-1, 1)]+[(b*g, 0, a) for a in (-1, 1) for b in (-1, 1)])/np.hypot(1, g); dv = lambda v: v/np.linalg.norm(v, axis=-1, keepdims=True)
    s = Vat(); s.cau(1., (0, 0, 0), TRANG, 40, nham=.4)
    for v in I:
        K = I[np.argsort(-(I @ v))[1:6]]; x = dv(np.cross(v, (.3, .2, 1.))); y = np.cross(v, x); K = K[np.argsort(np.arctan2(K @ y, K @ x))]; goc = dv(v+(dv(K-(K @ v)[:, None]*v))*.36); vien = np.concatenate([goc[k]+(goc[(k+1) % 5]-goc[k])*np.linspace(0, 1, 6)[:-1, None] for k in range(5)]); n = len(vien)
        P = np.concatenate([v[None]]+[dv(v+(vien-v)*q)*1. for q in (1/3, 2/3, 1)])*1.006; P = np.r_[P, dv(vien)*.99]; F = [[0, 1+j, 1+(j+1) % n] for j in range(n)]+[[1+r*n+j, 1+(r+1)*n+j, 1+(r+1)*n+(j+1) % n, 1+r*n+(j+1) % n] for r in range(3) for j in range(n)]; s.them((P, F), DEN, .4)
    R = _xoay(x=20, y=12); s.V = [q @ R.T for q in s.V]; return s.xong(cao=.34)
def bong_bai_bien():
    import may_moc as mm
    s = Vat(); s.cau(.30, (0, 0, 0), _soc(DO, TRANG, XANH, TRANG, VANG, TRANG, n=12), 48, nham=.3); [s.tru(.045, z, z+.012, TRANG, bo=.004) for z in (-.303, .291)]; q = s.V; s.V = [v @ _xoay(x=24, y=18).T for v in q]; return s.xong(cao=.60)
def den_long(): return tu_mon('den_long').xong(cao=.62)
def ngoi_sao(): return tu_mon('ngoi_sao').xong(cao=.55)


# ───────────────────────── dã ngoại, kho báu, chợ ─────────────────────────
def leu_trai():
    s = Vat(); W, H, D = 1.15, 1.55, 1.25; C1, C2 = CAM, '#ffd9a8'
    def tam(P, m, day=.035): P = np.asarray(P, float); n = np.cross(P[1]-P[0], P[2]-P[0]); n = n/np.linalg.norm(n)*day; k = len(P); s.them((np.r_[P, P+n], [list(range(k))[::-1], list(range(k, 2*k)), *[[i, (i+1) % k, (i+1) % k+k, i+k] for i in range(k)]]), m, .8)
    for g in (-1, 1): tam([(0, -D, H), (g*W, -D, .0), (g*W, D, .0), (0, D, H)][::g], C1); tam([(0, -D-.10, H+.03), (g*W*.34, -D-.10, H*.66+.03), (g*W*.34, D+.10, H*.66+.03), (0, D+.10, H+.03)][::g], XANH, .03)
    tam([(-W, D-.02, 0), (W, D-.02, 0), (0, D-.02, H)], C1)      # vách sau
    for g in (-1, 1): tam([(0, -D+.04, H), (g*W, -D+.04, 0), (g*W*.52, -D+.04, 0)][::g], C2); tam([(g*W*.50, -D+.02, 0), (g*W*.66, -D-.20, 0), (g*.10, -D-.03, H*.90), (g*.02, -D+.02, H*.95)][::g], TRANG, .02)
    s.hop((2*W-.1, 2*D-.1, .03), (0, 0, .015), '#7a4a86', .01); s.hop((.62, 1.5, .10), (-.30, .2, .08), XANH, .045); s.hop((.5, .3, .12), (-.30, .82, .12), TRANG, .05)
    for y in (-D-.08, D+.08): s.ong([(0, y, 0), (0, y, H+.10)], .025, GO_DAM, 8)
    for g in (-1, 1):
        for y in (-D, D): s.ong([(g*W, y, .03), (g*(W+.25), y*1.12, 0)], .008, TRANG, 5, 2); s.ong([(g*(W+.24), y*1.12, .10), (g*(W+.28), y*1.13, 0)], .016, GO_DAM, 6, 2)
    return s.xong(cao=1.7)

def lua_trai():
    s = Vat(); r = np.random.RandomState(2)
    for i in range(10): a = 2*pi*i/10; q = .085+.025*r.rand(); s.cau((q*1.15, q, q*.8), (cos(a)*.43, sin(a)*.43, q*.55), ('#8d929c', '#a9afb9', '#757b87')[i % 3], 9, nham=.9)
    for i in range(5): a = 2*pi*i/5+.3; s.ong([(cos(a)*.36, sin(a)*.36, .05), (-cos(a)*.05, -sin(a)*.05, .34)], .045, GO_DAM, 9, 2, nham=.9); s.cau((.047, .047, .047), (cos(a)*.36, sin(a)*.36, .05), GO_SANG, 9, nham=.9)
    for k, h, m, n in ((.20, .62, '#ff6a1a', 7), (.14, .50, '#ffa51f', 6), (.08, .36, '#ffe873', 5)):
        for i in range(n): a = 2*pi*i/n+k*9; x, y = cos(a)*k*.55, sin(a)*k*.55; g = h*(.72+.28*((i*3) % 4)/3); s.tien([(0, 0), (k*.42, .06), (k*.46, g*.28), (k*.26, g*.62), (0, g)], m, 9, 3, c=(x, y, .10), R=_xoay(x=y*-60, y=x*60), sang=1.)
    return s.xong(cao=.72)

def ruong_kho_bau():
    import may_moc as mm
    s = Vat(); W, D, H = .86, .54, .36; n = 9; N = dict(kim=.5, nham=.35)
    for i in range(3): s.hop((W, D, H/3-.008), (0, 0, H/3*(i+.5)), (GO, '#b9783c', GO)[i], .012)
    for x in (-W/2+.07, 0, W/2-.07): s.hop((.075, D+.03, H+.012), (x, 0, H/2), VANG, .008, **N)
    s.hop((W+.03, D+.03, .05), (0, 0, H-.02), VANG, .01, **N); s.hop((W-.10, D-.10, .03), (0, 0, H+.0), '#3a2412', .005)
    a = np.linspace(0, pi, n+1); Rn = _xoay(x=-62); goc = np.array([0, D/2, H+.02])
    for i in range(n):
        g = (a[i]+a[i+1])/2; c = Rn @ np.array([0, -D/2-cos(g)*D/2, sin(g)*.24])+goc; s.hop((W, D/2*pi/n*1.18, .035), c, GO if i % 2 else '#b9783c', .008, Rn @ _xoay(x=math.degrees(math.atan2(cos(g)*.24, sin(g)*D/2))))
    for x in (-W/2+.07, 0, W/2-.07): P = np.array([(x, -D/2-cos(g)*(D/2+.02), sin(g)*.26) for g in np.linspace(0, pi, 12)]) @ Rn.T+goc; s.them(mm.ong_dan(P, .022, 8, 1), VANG, **N)
    for x in (-W/2, W/2): P = [Rn @ np.array([x*.985, -D/2-cos(g)*D/2*.97, sin(g)*.235])+goc for g in np.linspace(0, pi, 14)]; s.them(mm.ngoai((np.array(P+[p+np.array([-np.sign(x)*.03, 0, 0]) for p in P]), [list(range(14)), list(range(27, 13, -1)), *[[i, i+1, i+15, i+14] for i in range(13)], [13, 0, 14, 27]])), GO_DAM)
    r = np.random.RandomState(5)
    for i in range(95): x, y = r.uniform(-.36, .36), r.uniform(-.2, .2); z = H+.01+.13*(1-(x/.40)**2)*(1-(y/.25)**2)*r.uniform(.55, 1); s.them(mm.xoay_tron([(.032, 0), (.036, .004), (.036, .010), (.032, .014)], 12), VANG if i % 3 else '#ffdc5e', dat_=(x, y, z), R=_xoay(r.uniform(-50, 50), r.uniform(-50, 50)), **N)
    for c, m in (((-.18, -.10, .50), DO), ((.16, -.12, .49), XANH), ((.02, .02, .53), LA), ((.26, .05, .46), TIM)): s.them(mm.xoay_tron([(0, -.05), (.05, .012), (.034, .034), (0, .036)], 8), m, dat_=c, R=_xoay(20, 15), nham=.3)
    s.hop((.12, .03, .13), (0, -D/2-.02, H-.05), VANG, .012, **N); s.cau((.018, .01, .018), (0, -D/2-.036, H-.04), DEN, 8); return s.xong(cao=.86)

def thung_go():
    s = Vat(); a = .62
    s.hop((a-.05,)*3, (0, 0, a/2), '#b9783c', .008)
    for ax in range(3):
        for g in (-1, 1):
            for i in range(4):
                u = (i-1.5)*(a-.06)/4; co, c = [0, 0, 0], [0, 0, a/2]; b, d = (ax+1) % 3, (ax+2) % 3
                co[ax], co[b], co[d] = .02, (a-.06)/4-.008, a-.05; c[ax] += g*(a/2-.022); c[b] += u; s.hop(co, c, GO_SANG if i % 2 else GO, .005)
    for x in (-1, 1):
        for y in (-1, 1): s.hop((.07, .07, a), (x*(a/2-.035), y*(a/2-.035), a/2), GO_DAM, .008)
    for z in (.035, a-.035):
        for g in (-1, 1): s.hop((a-.136, .062, .066), (0, g*(a/2-.035), z), GO_DAM, .008); s.hop((.062, a-.136, .066), (g*(a/2-.035), 0, z), GO_DAM, .008)
    for g in (-1, 1): s.hop((.07, .018, a*1.17), (0, g*(a/2-.014), a/2), GO_DAM, .006, _xoay(y=45))
    return s.xong(cao=.62)

def thung_ruou():
    import may_moc as mm
    s = Vat(); n = 16; M = np.array([mm.mau(x) for x in (GO, GO_SANG, '#b9783c', GO)]); f = lambda p: M[np.floor((np.arctan2(p[:, 1], p[:, 0])+pi)/(2*pi)*n).astype(int) % 4]; s.tien([(.27, 0), (.30, .01), (.345, .22), (.36, .40), (.345, .58), (.30, .79), (.27, .80)], f, 48, 3)
    for z, r in ((.10, .322), (.26, .353), (.54, .353), (.70, .322)): s.tien([(r, z-.028), (r+.013, z-.022), (r+.013, z+.022), (r, z+.028)], SAT, 40, kim=.4, nham=.4)
    s.tru(.265, .795, .806, GO_DAM, n=36, bo=.003); return s.xong(cao=.80)

def xe_ban_hang():
    """Xe đẩy bán đồ ăn vặt có mái che."""
    import may_moc as mm
    s = Vat(); s.hop((1.50, .78, .55), (0, 0, .66), HONG, .05); s.hop((1.52, .80, .09), (0, 0, .50), TRANG, .02); s.hop((1.62, .90, .05), (0, 0, .955), KEM, .02)
    for x in (-.70, .70):
        for y in (-.36, .36): s.ong([(x, y, .95), (x, y, 1.98)], .022, TRANG, 10, 2)
    n = 10
    for i in range(n):
        x = -.90+1.80*(i+.5)/n; m = DO if i % 2 else TRANG; s.hop((1.80/n+.001, .60, .03), (x, -.26, 2.06), m, .006, _xoay(x=18)); s.hop((1.80/n+.001, .60, .03), (x, .26, 2.06), m, .006, _xoay(x=-18))
        for g in (-1, 1): s.them(mm.xoay_tron([(.085, -.012), (.09, 0), (.085, .012)], 18, 'y'), m, dat_=(x, g*.545, 1.965), ti=1.)
    for x in (-.45, .45):
        for g in (-1, 1): s.them(mm.vong_xuyen(.24, .035, 30, 10, 'y'), DEN, dat_=(x, g*.42, .275), nham=.8); s.them(mm.xoay_tron([(.045, -.03), (.05, 0), (.045, .03)], 16, 'y'), VANG, dat_=(x, g*.42, .275)); [s.ong([(x+.04*cos(a), g*.42, .275+.04*sin(a)), (x+.22*cos(a), g*.42, .275+.22*sin(a))], .012, VANG, 6, 2) for a in np.arange(8)*pi/4]
    s.ong([(.74, -.30, .82), (1.02, -.30, .90), (1.02, .30, .90), (.74, .30, .82)], .022, SAT, 10, 6, kim=.4, nham=.4)
    for i, (x, m) in enumerate(((-.52, '#ff9ec4'), (-.36, '#8ed1fc'), (-.20, '#ffe08a'))): s.tien([(0, 0), (.055, .15)], GO_SANG, 16, c=(x, -.12, .98)); s.cau(.065, (x, -.12, 1.17), m, 16)
    for i in range(6): a = i*2*pi/6; s.cau(.058, (.42+.085*cos(a), .0+.085*sin(a), 1.035), (CAM, DO, LA)[i % 3], 12, nham=.35)
    s.tien([(.15, .98), (.19, 1.0), (.20, 1.03), (.185, 1.03), (.16, .995)], GO, 26, c=(.42, 0, 0)); s.cau(.058, (.42, 0, 1.11), VANG, 12, nham=.35)
    s.chu('QUÀ VẶT', .22, (0, -.396, .74), TRANG, 1.2, .03); return s.xong(cao=2.2)

def xe_cut_kit():
    import may_moc as mm
    s = Vat(); a, b = np.array([(-.24, -.36), (.24, -.36), (.24, .24), (-.24, .24)]), np.array([(-.34, -.56), (.34, -.56), (.34, .38), (-.34, .38)])
    for k, m in ((1., LA), (.93, '#2f9a3a')): P = np.r_[np.c_[a*k, np.full(4, .34+(1-k)*.25)], np.c_[b*k, np.full(4, .66)]]; f = [[0, 1, 2, 3][::-1]]+[[i, (i+1) % 4, (i+1) % 4+4, i+4] for i in range(4)]; s.them((P, f if k == 1 else [q[::-1] for q in f]), m, .4)
    R = np.c_[b, np.full(4, .66)]; s.ong([*R, R[0]], .018, '#2f9a3a', 8, 1)
    for g in (-1, 1): s.ong([(g*.06, -.66, .20), (g*.22, -.20, .31), (g*.27, .35, .40), (g*.29, .86, .60)], .020, GO, 9, 4); s.ong([(g*.29, .76, .56), (g*.29, .90, .615)], .028, DEN, 10, 2); s.ong([(g*.24, .18, .36), (g*.25, .28, 0)], .018, SAT, 8, 2, kim=.4, nham=.4)
    s.them(mm.vong_xuyen(.155, .045, 30, 10, 'x'), DEN, dat_=(0, -.66, .20), nham=.8); s.them(mm.xoay_tron([(.11, -.02), (.12, 0), (.11, .02)], 20, 'x'), VANG, dat_=(0, -.66, .20)); r = np.random.RandomState(1); s.cau((.27, .37, .09), (0, -.09, .625), '#7d5030', 24, nham=.95)
    for i in range(16): x, y = r.uniform(-.24, .24), r.uniform(-.40, .25); s.cau((.10, .10, .07), (x, y, .62+.10*(1-(x/.3)**2)*(1-((y+.08)/.45)**2)), '#8a5a33' if i % 2 else '#754a28', 9, nham=.95)
    for x, y, m in ((-.14, -.20, HONG), (.12, -.10, VANG), (-.02, .10, TRANG)): s.ong([(x, y, .68), (x, y, .92)], .009, LA, 6, 2); _hoa(s, (x, y, .94), .09, m, CAM if m == VANG else VANG, R=_xoay(x=35))
    return s.xong(cao=.95)


# ───────────────────────── đường phố, biển báo ─────────────────────────
def _da_giac(n, r, lech=0.): a = np.arange(n)*2*pi/n+lech; return np.c_[r*np.cos(a), r*np.sin(a)]
def bien_dung():
    s = Vat(); s.ong([(0, 0, 0), (0, 0, 2.35)], .035, SAT, 12, 2, kim=.4, nham=.4); s.vanh(_da_giac(8, .46, pi/8), .035, (0, -.05, 2.05), TRANG); s.vanh(_da_giac(8, .42, pi/8), .035, (0, -.062, 2.05), DO); s.chu('DỪNG LẠI', .3, (0, -.084, 2.05), TRANG, .66, .02); return s.xong(cao=2.48)
def bien_mui_ten():
    s = Vat(); s.ong([(0, .02, 0), (.01, .02, 1.95)], [.055, .045], GO_DAM, 9, 3, nham=.9)
    for z, g, L, m, t, n in ((1.66, 1, .95, GO_SANG, 'BIỂN', 4), (1.34, -1, .85, GO, 'RỪNG', -5), (1.03, 1, .80, GO_SANG, 'NHÀ', 2)):
        P = np.array([(-L*.45, -.125), (L*.42, -.125), (L*.58, 0), (L*.42, .125), (-L*.45, .125), (-L*.40, 0)])*(g, 1); R = _xoay(y=n); s.vanh(P, .045, (0, -.05, z), m, R, nham=.8); s.chu(t, .135, (-.0*g, -.078, z-.005), GO_DAM, L*.66, .015, R)
    return s.xong(cao=1.98)
def non_giao_thong():
    s = Vat(); s.hop((.44, .44, .05), (0, 0, .025), '#e8641a', .018)
    import may_moc as mm
    def f(p): z = p[:, 2]; return np.where((((z > .24) & (z < .36)) | ((z > .46) & (z < .54)))[:, None], mm.mau(TRANG), mm.mau(CAM))
    s.tien([(.17, .045), (.165, .06), (.115, .24), (.1149, .2401), (.082, .36), (.0819, .3601), (.055, .46), (.0549, .4601), (.035, .54), (.0349, .5401), (.026, .66), (.018, .68)], f, 32); return s.xong(cao=.68)
def rao_chan():
    import may_moc as mm
    s = Vat(); a, b = np.array(mm.mau(DO)), np.array(mm.mau(TRANG))
    for z in (.92, .58):
        for i in range(10): x = -.70+1.4*(i+.5)/10; s.hop((.141, .04, .20), (x, 0, z), DO if i % 2 else TRANG, .004)
    for x in (-.60, .60): s.ong([(x, -.26, 0), (x, 0, 1.06)], .022, SAT, 8, 2, kim=.4, nham=.4); s.ong([(x, .26, 0), (x, 0, 1.06)], .022, SAT, 8, 2, kim=.4, nham=.4); s.cau(.055, (x, -.01, 1.10), VANG, 12, sang=.5)
    return s.xong(rong=1.42)
def cot_den(): import thanh_pho as tp; return tu_pho(tp.cot_den()).xong(cao=4.2)
def den_giao_thong(): import thanh_pho as tp; return tu_pho(tp.den_giao_thong(2)).xong(cao=3.4)
def bon_hoa():
    s = Vat(); s.hop((1.8, .56, .34), (0, 0, .17), TRANG, .04, nham=.7); s.hop((1.88, .64, .07), (0, 0, .345), KEM, .025, nham=.7); s.hop((1.72, .48, .02), (0, 0, .378), '#5c3a20', .005, nham=.95); r = np.random.RandomState(3)
    for i in range(13): x = -.76+.127*i; y = .10 if i % 2 else -.10; s.cau((.15, .13, .13), (x, y, .46+.02*(i % 3)), ('#3a9a3f', '#58b84a', '#2f8f3a')[i % 3], 14, nham=.8)
    for i in range(15): x = -.78+.111*i; y = (-.20, .02, .17)[i % 3]; _hoa(s, (x, y, (.565, .64, .60)[i % 3]+.015*r.rand()), .075, (HONG, VANG, DO, TRANG)[i % 4], CAM if i % 4 == 1 else VANG, 5, _xoay(x=(38, 16, -14)[i % 3]))
    return s.xong(rong=1.88)
def hom_thu():
    import may_moc as mm
    s = Vat(); s.hop((.10, .10, .95), (0, 0, .475), GO, .015); W, L = .17, .26; P = [(-W, 0), (W, 0)]+[(W*cos(a), .20+W*sin(a)) for a in np.linspace(0, pi, 14)]; s.vanh(P, 2*L, (0, 0, .95), XANH, nham=.35); s.vanh(np.array(P)*1.06-(0, .008), .03, (0, -L, .95), '#1a6fc0', nham=.35)
    s.hop((.05, .03, .022), (0, -L-.02, 1.20), VANG, .006); s.ong([(W+.012, .05, 1.10), (W+.012, .05, 1.42)], .010, DO, 6, 2); s.hop((.012, .13, .09), (W+.014, -.008, 1.375), DO, .004); s.hop((.20, .012, .13), (.0, -L-.018, 1.06), TRANG, .004, _xoay(y=8)); s.cau((.016, .008, .016), (.0, -L-.026, 1.07), DO, 8); return s.xong(cao=1.42)
def thung_rac():
    s = Vat(); s.hop((.50, .46, .74), (0, 0, .43), LA, .05, nham=.4); s.hop((.56, .52, .08), (0, 0, .83), '#2b8a36', .03, nham=.4); s.hop((.50, .44, .05), (0, .01, .885), '#2b8a36', .02, nham=.4); s.hop((.30, .05, .03), (0, -.265, .83), DEN, .01)
    for x in (-.19, .19): s.them(__import__('may_moc').vong_xuyen(.055, .030, 20, 8, 'x'), DEN, dat_=(x, .20, .085), nham=.8); s.hop((.06, .06, .10), (x, -.17, .05), DEN, .01)
    for i in range(3):      # ba mũi tên vòng
        a = pi/2+i*2*pi/3; P = [(cos(a+t)*.11, -.235, .47+sin(a+t)*.11) for t in np.linspace(.25, 1.55, 6)]; s.ong(P, .020, TRANG, 8, 2); q = np.array(P[-1]); s.vanh(_da_giac(3, .05, a+1.6+pi/2), .035, q, TRANG)
    return s.xong(cao=.92)


# ───────────────────────── sân chơi, nhạc ─────────────────────────
def xich_du():
    s = Vat()
    for x in (-1.15, 1.15):
        for g in (-1, 1): s.ong([(x*1.05, g*.62, 0), (x, 0, 2.05)], .042, DO, 12, 2, nham=.35)
        s.ong([(x*1.03, -.33, .97), (x*1.03, .33, .97)], .026, DO, 10, 2, nham=.35)
    s.ong([(-1.24, 0, 2.05), (1.24, 0, 2.05)], .048, VANG, 14, 2, nham=.35)
    for x, m, d in ((-.52, XANH, .10), (.52, LA, -.14)):
        for g in (-.21, .21): s.ong([(x+g, 0, 2.03), (x+g, d, .50)], .011, SAT, 6, 2, kim=.4, nham=.4)
        s.hop((.50, .22, .045), (x, d, .49), m, .018, nham=.4)
    return s.xong(cao=2.1)
def cau_truot():
    s = Vat(); H = 1.35; s.hop((.62, .62, .05), (0, .62, H), VANG, .018)
    for x in (-.28, .28):
        for y in (.35, .89): s.ong([(x, y, 0), (x, y, H+(.62 if y > .5 else .62))], .032, XANH, 10, 2, nham=.35)
        s.ong([(x, .35, H+.60), (x, .89, H+.60)], .028, XANH, 10, 2, nham=.35); s.ong([(x, .35, H+.33), (x, .89, H+.33)], .02, XANH, 8, 2, nham=.35); s.ong([(x, .92, H+.02), (x, 1.42, 0)], .026, XANH, 10, 2, nham=.35)
    for i in range(6): t = (i+.5)/6; s.ong([(-.28, .92+.5*(1-t), H*t), (.28, .92+.5*(1-t), H*t)], .024, VANG, 9, 2)
    n = 18; u = np.linspace(0, 1, n); y = .32-2.05*u; z = H*(1-u)**1.0; z = .16+(H-.14)*(.5+.5*np.cos(pi*np.clip(u*1.12, 0, 1))); K = [(-.27, .16), (-.25, .02), (0, 0), (.25, .02), (.27, .16), (.31, .16), (.29, -.035), (0, -.05), (-.29, -.035), (-.31, .16)]; m = len(K)
    V = np.array([(a, yy, zz+b) for yy, zz in zip(y, z) for a, b in K]); F = [[i*m+j, i*m+(j+1) % m, (i+1)*m+(j+1) % m, (i+1)*m+j] for i in range(n-1) for j in range(m)]+[list(range(m)), list(range((n-1)*m, n*m))[::-1]]; import may_moc as mm
    s.them(mm.ngoai((V, F[:-2])), DO, .3); [s.ong([(g*.2, -1.55, .18), (g*.2, -1.55, 0)], .025, XANH, 8, 2) for g in (-1, 1)]; return s.xong(cao=2.0)
def bap_benh():
    s = Vat(); R = _xoay(y=9); s.tien([(.16, 0), (.16, .03), (.05, .09), (.045, .40)], XANH, 24, 2); s.ong([(0, -.17, .42), (0, .17, .42)], .05, XANH, 14, 2); s.hop((2.3, .24, .055), (0, 0, .48), VANG, .02, R)
    for g, m in ((-1, DO), (1, LA)): c = R @ np.array([g*.95, 0, .05])+(0, 0, .48); s.hop((.34, .28, .05), c, m, .02, R); q = R @ np.array([g*.66, 0, 0])+(0, 0, .50); s.ong([q, q+(0, 0, .24)], .018, SAT, 8, 2); s.ong([q+(0, -.13, .24), q+(0, .13, .24)], .020, m, 9, 2)
    return s.xong(rong=2.3)
def be_phao():
    import may_moc as mm
    s = Vat()
    for i, m in enumerate((XANH, TRANG, HONG)): s.them(mm.vong_xuyen(.86, .105, 44, 12), m, dat_=(0, 0, .10+.17*i), nham=.3)
    s.tru(.86, .30, .33, '#58cdf2', n=40, nham=.3); s.tru(.84, .0, .04, '#2a9fd0', n=40)
    s.cau((.13, .16, .10), (.25, -.15, .40), VANG, 18); s.cau(.085, (.25, -.27, .53), VANG, 16); s.cau((.045, .05, .02), (.25, -.36, .52), CAM, 10); [s.cau(.014, (.25+g*.045, -.338, .555), DEN, 8) for g in (-1, 1)]
    s.cau(.12, (-.33, .22, .43), _soc(DO, TRANG, n=8), 20); return s.xong(rong=1.95)
def loa_thung():
    import may_moc as mm
    s = Vat(); s.hop((.56, .46, 1.05), (0, 0, .545), DEN, .035, nham=.6)
    for z, r, m in ((.33, .20, VANG), (.76, .125, XANH)): s.them(mm.vong_xuyen(r, .020, 36, 10, 'y'), m, dat_=(0, -.235, z), nham=.35); s.them(mm.xoay_tron([(r, .0), (r*.45, .06), (.0, .06)], 32, 'y'), '#4a5060', dat_=(0, -.245, z), R=_xoay(z=180)) ; s.cau((r*.34, r*.20, r*.34), (0, -.22, z), SAT, 16, kim=.4, nham=.4)
    for x in (-.2, .2): s.tru(.03, 0, .03, SAT, (x, -.14)); s.tru(.03, 0, .03, SAT, (x, .14))
    for i, m in enumerate((DO, VANG, LA)): s.cau((.016, .012, .016), (-.06+i*.06, -.232, .965), m, 10, sang=.5)
    return s.xong(cao=1.08)
def bo_trong():
    import may_moc as mm
    s = Vat(); N = dict(kim=.5, nham=.35)
    def trong(c, r, h, R, m):
        s.tien([(r, -h/2), (r, h/2)], m, 32, c=c, R=R, nham=.3)
        for z in (-h/2, h/2): s.them(mm.vong_xuyen(r, .016, 32, 8), VANG, dat_=np.asarray(c)+R @ np.array([0, 0, z]), R=R, **N); s.tien([(r*.97, -.006), (r*.97, .006)], KEM, 32, c=np.asarray(c)+R @ np.array([0, 0, z*1.02]), R=R)
    trong((0, 0, .36), .34, .36, _xoay(x=90), DO); s.chu('NTV', .16, (0, -.20, .36), DO, None, .01); trong((-.24, .02, .86), .16, .18, _xoay(x=24), DO); trong((.24, .02, .86), .16, .18, _xoay(x=24), DO); trong((-.58, -.10, .58), .18, .13, _xoay(x=8), TRANG); trong((.60, .0, .42), .21, .34, _xoay(x=6), DO)
    for x in (-.24, .24): s.ong([(x*.3, 0, .68), (x, .02, .80)], .016, SAT, 8, 2, kim=.4)
    for g in (-1, 0, 1): a = g*2.1; s.ong([(-.58, -.10, .52), (-.58+.18*sin(a), -.10+.18*cos(a), 0)], .012, SAT, 6, 2, kim=.4); s.ong([(.60+.21*sin(a), .21*cos(a), .30), (.60+.25*sin(a), .25*cos(a), 0)], .012, SAT, 6, 2, kim=.4)
    for x, z in ((-.66, 1.18), (.66, 1.22)):
        s.ong([(x, .20, 0), (x, .20, z+.03)], .013, SAT, 8, 2, kim=.4); s.tien([(.0, .03), (.05, .02), (.21, -.008), (.21, -.014), (.05, .008), (0, .012)], VANG, 32, c=(x, .20, z), R=_xoay(x=14), **N)
        for g in range(3): a = g*2.1; s.ong([(x, .20, .22), (x+.19*sin(a), .20+.19*cos(a), 0)], .010, SAT, 6, 2, kim=.4)
    s.tru(.17, .46, .54, DEN, (0, .62)); s.ong([(0, .62, 0), (0, .62, .47)], .025, SAT, 8, 2); return s.xong(cao=1.25)
def dan_ghi_ta():
    import may_moc as mm
    s = Vat(); h = np.linspace(0, 1, 30); w = np.interp(h, *np.array([(t, r) for r, t in mm.muot_bd([(.0, 0), (.115, .03), (.178, .14), (.192, .27), (.165, .42), (.122, .56), (.128, .70), (.146, .82), (.125, .93), (.055, .99), (0, 1)], 8)]).T); w[0] = w[-1] = .002; z = -.215+.43*h; P = np.r_[np.c_[w, z], np.c_[-w, z][::-1]]
    R = _xoay(x=-12); c = np.array([0, 0, .32]); q = lambda *p: R @ np.array(p)+c
    s.vanh(P, .085, c, '#b5622a', R, nham=.3); s.vanh(P*.965, .090, c, '#f0b25e', R, nham=.3); s.them(mm.xoay_tron([(.050, -.002), (.050, .002)], 28, 'y'), DEN, dat_=q(0, -.046, .035), R=R); s.them(mm.vong_xuyen(.054, .006, 28, 6, 'y'), DO, dat_=q(0, -.046, .035), R=R)
    s.hop((.046, .035, .46), q(0, -.030, .36), GO_DAM, .01, R); s.hop((.075, .026, .13), q(0, -.018, .645), '#5c3318', .01, R); s.hop((.10, .016, .022), q(0, -.050, -.085), DEN, .004, R)
    for i in range(6): x = -.016+.0064*i; s.ong([q(x, -.060, -.085), q(x, -.055, .60)], .0016, TRANG, 4, 1)
    for g in (-1, 1): [s.cau((.016, .010, .012), q(g*.050, -.018, .61+k*.035), SAT, 8, kim=.4) for k in range(3)]
    for g in (-1, 1): s.ong([(g*.13, -.10, .02), (g*.11, .03, .10), (g*.05, .17, .55)], .012, DEN, 8, 4); s.ong([(g*.11, .03, .10), (g*.16, .24, 0)], .012, DEN, 8, 3)
    s.ong([(-.05, .17, .55), (.05, .17, .55)], .012, DEN, 8, 2); return s.xong(cao=1.06)


# ───────────────────────── cây cối ─────────────────────────
_THAN, _LA1, _LA2 = ('#5b3a22', '#9a683c'), ('#1f7a3f', '#63c956'), ('#2f8f3a', '#9ade55')
def cay_tron(): import duong_rung as dr; return tu_rung(dr.cay_tron('t', 20, 5., 2.0, 5, []), (_THAN, _LA2)).xong(cao=4.2)
def cay_thong(): import duong_rung as dr; return tu_rung(dr.cay_thong('t', 1, 6., 1.5, 10, 6, []), (_THAN, _LA1)).xong(cao=4.6)
def cay_noel():
    import duong_rung as dr, may_moc as mm
    s = tu_rung(dr.cay_thong('t', 3, 3., .95, 10, 6, []), (_THAN, _LA1)); V = s.V[1]; r = np.hypot(V[:, 0], V[:, 1]); i = 0
    for z in np.linspace(.62, 2.45, 7):
        g = abs(V[:, 2]-z) < .16; R = float(r[g].max())*.90 if g.any() else .2
        for k in range(max(3, int(R*11))): a = 2*pi*k/max(3, int(R*11))+z*3; s.cau(.055, (cos(a)*R, sin(a)*R, z-.03), (DO, VANG, XANH, HONG, TRANG)[i % 5], 10, nham=.3, sang=.5 if i % 4 == 1 else 0.); i += 1
    s.them(mm.tam_day(mm._sao(5, .19, .09, 1), .07), '#ffd94a', dat_=(0, 0, 3.08), sang=.5); s.hop((.34, .30, .26), (.55, -.45, .13), DO, .015); s.hop((.345, .05, .265), (.55, -.45, .13), VANG, .004); s.hop((.26, .26, .20), (-.50, -.50, .10), XANH, .015, _xoay(z=25)); s.hop((.05, .265, .205), (-.50, -.50, .10), TRANG, .004, _xoay(z=25)); return s.xong(cao=2.9)
def bui_cay(): import duong_rung as dr; return tu_rung(dr.bui_cay('b', 31, []), (_LA2,)).xong(cao=.95)
def khom_hoa():
    s = Vat(); r = np.random.RandomState(7)
    for i in range(9):
        a = i*2.4; q = .07+.05*i**.7; x, y = cos(a)*q, sin(a)*q; h = .42-.02*i+.06*r.rand(); s.ong([(x*.6, y*.6, 0), (x*.9, y*.9, h*.6), (x*1.25, y*1.25, h)], .009, '#3a9a3f', 6, 3); _hoa(s, (x*1.25, y*1.25, h), .085, (HONG, VANG, TRANG, TIM, DO)[i % 5], CAM if i % 5 == 1 else VANG, 6, _xoay(x=-25*sin(a), y=25*cos(a)))
    import may_moc as mm
    for i in range(14): a = i*2.4+1; s.them(mm.la(.26+.05*(i % 3), .05, .012, .5), ('#3a9a3f', '#63c956')[i % 2], dat_=(cos(a)*.05, sin(a)*.05, 0), R=_xoay(z=math.degrees(a)-90) @ _xoay(x=-28), nham=.7)
    return s.xong(cao=.55)
def chau_huong_duong():
    import may_moc as mm
    s = Vat(); s.tien([(.17, 0), (.18, .01), (.235, .30), (.265, .305), (.27, .37), (.24, .375), (.225, .33), (0, .33)], '#e0703a', 36, nham=.7); s.tru(.222, .30, .345, '#5c3a20', n=30)
    for x, y, h, g in ((0, 0, 1.18, 0), (-.10, .05, .92, -18), (.11, .04, .84, 20)):
        R = _xoay(z=g) @ _xoay(x=72); c = np.array([x*2.1, y-.03, h]); s.ong([(x*.5, y*.5, .33), (x*1.4, y+.03, h*.7), c+(0, .05, 0)], .016, '#3a9a3f', 8, 4)
        for k in range(14): a = k*2*pi/14; s.them(mm.la(.145, .036, .012, .15), VANG if k % 2 else '#ffb31e', dat_=c+R @ np.array([cos(a)*.075, sin(a)*.075, 0]), R=R @ _xoay(z=math.degrees(a)-90) @ _xoay(x=-90), nham=.6)
        s.cau((.098, .098, .035), (0, 0, 0), '#6b3d17', 20, dat_=c+R @ np.array([0, 0, .008]), R=R, nham=.9)
        for g2, z in ((1, .55), (-1, .68)): s.them(mm.la(.22, .07, .012, .5), '#4fb03a', dat_=(x*1.2, y+.02, h*z), R=_xoay(z=g2*80) @ _xoay(x=-55), nham=.7)
    return s.xong(cao=1.3)
def tang_da(): import duong_rung as dr; return tu_rung(dr.tang_da('d', 71, [], (1.15, .9, .75), 18), (('#8b9099', '#b9bec8'),), .9, .42).xong(rong=1.5)
def cay_nam():
    s = Vat(); s.tien([(.13, 0), (.17, .03), (.16, .14), (.12, .26), (.11, .36)], KEM, 32, 4, nham=.7); s.tien([(.0, .32), (.20, .31), (.33, .29), (.355, .32), (.33, .42), (.23, .54), (.10, .60), (0, .615)], DO, 44, 5, nham=.35); s.tien([(.12, .300), (.31, .292)], '#ffe1c4', 40, nham=.8)
    for a, h, r in ((-90, 48, .062), (-35, 30, .050), (-140, 28, .054), (20, 52, .046), (80, 32, .058), (150, 50, .050), (200, 24, .045), (-62, 80, .050)):
        a, h = math.radians(a), math.radians(h); n = np.array([cos(a)*cos(h), sin(a)*cos(h), sin(h)]); c = np.array([cos(a)*cos(h)*.345, sin(a)*cos(h)*.345, .335+sin(h)*.275]); x = np.cross((0, 0, 1.), n); x /= np.linalg.norm(x); s.cau((r, r, .018), (0, 0, 0), TRANG, 16, dat_=c, R=np.stack([x, np.cross(n, x), n], 1), nham=.45)
    return s.xong(cao=.6)
def bi_ngo(): return tu_mon('bi_ngo').xong(cao=.5)
def dua_hau(): return tu_mon('dua_hau').xong(cao=.42)
def nguoi_tuyet():
    s = tu_mon('nguoi_tuyet'); z = .27+.60
    for g in (-1, 1): s.cau((.022, .014, .026), (g*.075, -.202, z+.050), DEN, 12, nham=.3)
    for i in range(5): a = (i-2)*.36; s.cau(.0125, (.105*sin(a), -.212+.03*abs(sin(a)), z-.060-.035*(cos(a)-.8)), DEN, 8, nham=.3)
    return s.xong(cao=1.5)
def dong_ho(): return tu_mon('dong_ho').xong(cao=.34)
def ba_lo(): return tu_mon('ba_lo').xong(cao=.5)
def cay_o():
    """Ô đang mở, cán cong chạm đất."""
    import may_moc as mm
    s = Vat(); n = 8; m = 8; V, F, K = [], [], 64; M = np.array([mm.mau(HONG), mm.mau('#ffe066')])
    def mat(r, day): a = np.arange(K)*2*pi/K; k = np.abs(np.sin(a*n/2)); return np.c_[np.cos(a)*r*(1-.05*k*(r/.56)), np.sin(a)*r*(1-.05*k*(r/.56)), .99-day-.30*(r/.56)**2.1+.035*k*(r/.56)**2]
    R = np.linspace(.004, .56, m+1); ng = [mat(r, 0) for r in R]; tr = [mat(r, .012) for r in R[::-1]]; L = ng+tr; V = np.concatenate(L); F = [[i*K+j, (i+1)*K+j, (i+1)*K+(j+1) % K, i*K+(j+1) % K] for i in range(len(L)-1) for j in range(K)]
    s.them((V, F), lambda p: M[np.floor((np.arctan2(p[:, 1], p[:, 0])+2*pi)/(2*pi)*n).astype(int) % 2], .5); s.ong([(0, 0, .10), (0, 0, 1.05)], .009, SAT, 10, 2, kim=.4, nham=.4); s.cau(.018, (0, 0, 1.05), VANG, 10)
    for i in range(n): a = i*2*pi/n; s.ong([(cos(a)*.03, sin(a)*.03, .66), (cos(a)*.27, sin(a)*.27, .895)], .004, SAT, 5, 2)
    s.ong([(0, 0, .22), (0, 0, .06), (.02, 0, .018), (.055, 0, .016), (.082, 0, .045), (.084, 0, .075)], .016, GO_DAM, 12, 5, nham=.35); return s.xong(cao=1.06)
def am_tra(): return tu_mon('am_tra').xong(cao=.3)


# mã: (hàm dựng, tên, nhóm, mô tả ngắn cho Claude và ô tìm)
DS = {
    'dv_bantrn': (ban_tron, 'Bàn tròn có lọ hoa', 'Bàn ghế', 'bàn gỗ tròn, trên có lọ hoa'),
    'dv_banpnc': (ban_da_ngoai, 'Bàn dã ngoại', 'Bàn ghế', 'bàn gỗ dài liền hai băng ghế'),
    'dv_ghegoo': (ghe_go, 'Ghế gỗ', 'Bàn ghế', 'ghế tựa bằng gỗ'),
    'dv_ghedau': (ghe_nhua, 'Ghế nhựa đỏ', 'Bàn ghế', 'ghế đẩu nhựa quán vỉa hè'),
    'dv_ghecvn': (ghe_cong_vien, 'Ghế công viên', 'Bàn ghế', 'ghế băng dài'),
    'dv_ghebai': (ghe_bai_bien, 'Ghế nằm bãi biển', 'Bàn ghế', 'ghế nằm sọc xanh trắng'),
    'dv_dubien': (du_bai_bien, 'Dù bãi biển', 'Bàn ghế', 'dù lớn sọc đỏ trắng cắm trên cát'),
    'dv_banhkm': (banh_sinh_nhat, 'Bánh sinh nhật', 'Tiệc', 'bánh kem ba tầng có nến đang cháy'),
    'dv_hopqua': (hop_qua, 'Hộp quà', 'Tiệc', 'hộp quà xanh thắt nơ vàng'),
    'dv_baolix': (li_xi, 'Bao lì xì', 'Tiệc', 'bao lì xì đỏ hình hoa mai, tặng ngày Tết'),
    'dv_phaoho': (phao_hoa_tay, 'Pháo hoa cầm tay', 'Tiệc', 'que pháo bông tóe tia sáng'),
    'dv_chongq': (chong_qua, 'Chồng quà', 'Tiệc', 'bốn hộp quà nhiều màu xếp chồng'),
    'dv_bongby': (chum_bong, 'Chùm bóng bay', 'Tiệc', 'bảy quả bóng bay nhiều màu'),
    'dv_congbb': (cong_bong, 'Cổng bóng bay', 'Tiệc', 'cổng chào kết bằng bóng bay'),
    'dv_cupvan': (cup_vang, 'Cúp vàng', 'Tiệc', 'cúp vô địch'),
    'dv_denlog': (den_long, 'Đèn lồng đỏ', 'Tiệc', 'đèn lồng Trung thu, Tết'),
    'dv_ngoisa': (ngoi_sao, 'Ngôi sao vàng', 'Tiệc', 'ngôi sao trang trí'),
    'dv_cayoel': (cay_noel, 'Cây thông Noel', 'Tiệc', 'cây thông treo quả châu, có quà'),
    'dv_leutri': (leu_trai, 'Lều cắm trại', 'Dã ngoại', 'lều vải màu cam mở cửa'),
    'dv_luatri': (lua_trai, 'Đống lửa trại', 'Dã ngoại', 'lửa trại xếp đá quanh'),
    'dv_ruongk': (ruong_kho_bau, 'Rương kho báu', 'Dã ngoại', 'rương gỗ mở nắp đầy vàng và đá quý'),
    'dv_thungg': (thung_go, 'Thùng gỗ', 'Dã ngoại', 'thùng gỗ vuông chở hàng'),
    'dv_thungr': (thung_ruou, 'Thùng gỗ tròn', 'Dã ngoại', 'thùng gỗ tròn đai sắt'),
    'dv_xehang': (xe_ban_hang, 'Xe đẩy bán quà vặt', 'Đường phố', 'xe đẩy có mái che, kem và trái cây'),
    'dv_xecutk': (xe_cut_kit, 'Xe cút kít', 'Dã ngoại', 'xe đẩy một bánh chở đất và hoa'),
    'dv_biendg': (bien_dung, 'Biển dừng lại', 'Đường phố', 'biển báo đỏ ghi DỪNG LẠI'),
    'dv_bienmt': (bien_mui_ten, 'Biển gỗ chỉ đường', 'Đường phố', 'ba tấm gỗ mũi tên: biển, rừng, nhà'),
    'dv_nongth': (non_giao_thong, 'Cọc tiêu giao thông', 'Đường phố', 'cọc nón cam trắng'),
    'dv_raocan': (rao_chan, 'Rào chắn đường', 'Đường phố', 'rào sọc đỏ trắng có đèn'),
    'dv_cotden': (cot_den, 'Cột đèn đường', 'Đường phố', 'cột đèn cao'),
    'dv_dength': (den_giao_thong, 'Đèn giao thông', 'Đường phố', 'đèn tín hiệu đang xanh'),
    'dv_homthu': (hom_thu, 'Hòm thư', 'Đường phố', 'hòm thư xanh cắm cờ đỏ'),
    'dv_thungc': (thung_rac, 'Thùng rác', 'Đường phố', 'thùng rác xanh có bánh xe'),
    'dv_bonhoa': (bon_hoa, 'Bồn hoa', 'Cây cối', 'bồn hoa dài'),
    'dv_xichdu': (xich_du, 'Xích đu', 'Sân chơi', 'xích đu hai chỗ'),
    'dv_cautrt': (cau_truot, 'Cầu trượt', 'Sân chơi', 'cầu trượt đỏ'),
    'dv_bapben': (bap_benh, 'Bập bênh', 'Sân chơi', 'bập bênh hai đầu'),
    'dv_bephao': (be_phao, 'Bể bơi phao', 'Sân chơi', 'bể phao có vịt vàng'),
    'dv_bongda': (bong_da, 'Bóng đá', 'Sân chơi', 'quả bóng đá'),
    'dv_bongbi': (bong_bai_bien, 'Bóng bãi biển', 'Sân chơi', 'bóng hơi sọc nhiều màu'),
    'dv_loathg': (loa_thung, 'Loa thùng', 'Âm nhạc', 'loa lớn sân khấu'),
    'dv_trongx': (bo_trong, 'Bộ trống', 'Âm nhạc', 'dàn trống có chũm chọe'),
    'dv_ghitar': (dan_ghi_ta, 'Đàn ghi ta', 'Âm nhạc', 'đàn ghi ta trên giá'),
    'dv_caytrn': (cay_tron, 'Cây bóng mát', 'Cây cối', 'cây tán tròn'),
    'dv_caythg': (cay_thong, 'Cây thông', 'Cây cối', 'cây thông xanh'),
    'dv_buicay': (bui_cay, 'Bụi cây', 'Cây cối', 'bụi lá tròn'),
    'dv_khomho': (khom_hoa, 'Khóm hoa', 'Cây cối', 'khóm hoa nhiều màu'),
    'dv_huongd': (chau_huong_duong, 'Chậu hoa hướng dương', 'Cây cối', 'ba bông hướng dương trong chậu'),
    'dv_tangda': (tang_da, 'Tảng đá', 'Cây cối', 'tảng đá xám'),
    'dv_caynam': (cay_nam, 'Cây nấm đỏ', 'Cây cối', 'nấm đỏ chấm trắng'),
    'dv_bingoo': (bi_ngo, 'Quả bí ngô', 'Cây cối', 'bí ngô cam'),
    'dv_duahau': (dua_hau, 'Quả dưa hấu', 'Cây cối', 'dưa hấu tròn'),
    'dv_ngtuyt': (nguoi_tuyet, 'Người tuyết', 'Dã ngoại', 'người tuyết quàng khăn'),
    'dv_balooo': (ba_lo, 'Ba lô', 'Đồ dùng', 'ba lô đi học'),
    'dv_cayooo': (cay_o, 'Cây ô', 'Đồ dùng', 'ô che mưa'),
    'dv_dongho': (dong_ho, 'Đồng hồ báo thức', 'Đồ dùng', 'đồng hồ để bàn'),
    'dv_amtraa': (am_tra, 'Ấm trà', 'Đồ dùng', 'ấm trà sứ'),
}


# cách gọi khác trong lời kể, ngoài đúng tên món
GOI = {
    'dv_bantrn': ['bàn tròn'], 'dv_banpnc': ['bàn picnic', 'bàn cắm trại'], 'dv_ghegoo': ['ghế tựa'], 'dv_ghedau': ['ghế đẩu', 'ghế nhựa'], 'dv_ghecvn': ['ghế đá', 'ghế băng'], 'dv_ghebai': ['ghế bãi biển', 'ghế tắm nắng'], 'dv_dubien': ['ô che nắng', 'dù che nắng', 'dù to'],
    'dv_baolix': ['lì xì', 'phong bao đỏ', 'bao đỏ', 'tiền mừng tuổi'], 'dv_phaoho': ['pháo bông', 'que pháo hoa', 'que pháo bông', 'pháo sáng cầm tay'],
    'dv_banhkm': ['bánh kem', 'bánh gato'], 'dv_hopqua': ['gói quà', 'món quà'], 'dv_chongq': ['đống quà', 'nhiều hộp quà', 'nhiều quà'], 'dv_bongby': ['bóng bay', 'bong bóng bay'], 'dv_congbb': ['cổng chào'], 'dv_cupvan': ['chiếc cúp', 'cúp vô địch'], 'dv_denlog': ['đèn lồng'], 'dv_cayoel': ['cây noel', 'cây thông giáng sinh'],
    'dv_leutri': ['cái lều', 'dựng lều', 'túp lều', 'lều trại', 'cắm trại'], 'dv_luatri': ['lửa trại', 'đống lửa', 'đốt lửa'], 'dv_ruongk': ['rương vàng', 'hòm kho báu', 'kho báu'], 'dv_thungg': ['hòm gỗ'], 'dv_thungr': ['thùng rượu'], 'dv_xehang': ['xe đẩy', 'xe bán kem', 'quầy hàng rong'], 'dv_xecutk': ['xe rùa'],
    'dv_biendg': ['biển dừng', 'biển stop'], 'dv_bienmt': ['biển chỉ đường', 'bảng chỉ đường'], 'dv_nongth': ['cọc tiêu', 'nón giao thông'], 'dv_raocan': ['rào chắn'], 'dv_cotden': ['cột đèn'], 'dv_dength': ['đèn đỏ', 'đèn xanh'], 'dv_homthu': ['thùng thư', 'hộp thư'], 'dv_bephao': ['bể phao', 'hồ bơi phao', 'bể bơi'],
    'dv_bongda': ['quả bóng', 'trái bóng', 'đá bóng'], 'dv_loathg': ['cái loa', 'dàn loa'], 'dv_trongx': ['dàn trống', 'cái trống', 'đánh trống'], 'dv_ghitar': ['ghi ta', 'guitar', 'cây đàn'], 'dv_huongd': ['hoa hướng dương'], 'dv_khomho': ['bụi hoa', 'luống hoa'], 'dv_tangda': ['hòn đá'], 'dv_caynam': ['cây nấm'], 'dv_bingoo': ['bí ngô', 'bí đỏ'], 'dv_duahau': ['dưa hấu'],
    'dv_dongho': ['đồng hồ'], 'dv_balooo': ['cặp sách'],
}


def cat(L, tep): np.savez_compressed(tep, dinh=L['V'], mat=L['T'], mau=L['C'].reshape(-1, 3), vl_mat=L['M'], vl=L['vl'])

def dung(ra, ma):
    import bpy, hashlib, do_vat as dv
    os.makedirs(ra, exist_ok=True); f = os.path.join(ra, 'do_san.json'); cu = {}
    if os.path.exists(f):
        with open(f, encoding='utf-8') as t: cu = {x['ma']: x for x in json.load(t)}
    for m in ma or DS:
        ham, ten, nhom, tinh = DS[m]; bpy.ops.wm.read_factory_settings(use_empty=True); L = ham(); tep = os.path.join(ra, m+'.npz'); cat(L, tep); dv.doc_luoi(tep); kich = [round(float(x), 2) for x in np.ptp(L['V'], 0)]
        cu[m] = dict(ma=m, ten=ten, ngan=nhom, tinh=tinh, kich=kich, tam_giac=len(L['T']), goi=GOI.get(m, []), dau=hashlib.sha256(open(tep, 'rb').read()).hexdigest()[:12]); print(m, ten, kich, len(L['T']), os.path.getsize(tep)//1024, 'KB', flush=True)
    with open(f, 'w', encoding='utf-8') as t: t.write('[\n'+',\n'.join(json.dumps(cu[m], ensure_ascii=False) for m in DS if m in cu)+'\n]\n')

def chup(ra, ma):
    """Ảnh vuông 320 điểm cho ô chọn món; webp nên cả kho chưa tới 1 MB."""
    import tempfile, do_vat as dv
    from PIL import Image
    with tempfile.TemporaryDirectory() as tam:
        for m in ma or DS: f = os.path.join(tam, m+'.png'); dv.chup(dv.doc_luoi(os.path.join(ra, m+'.npz')), {}, f, 640); Image.open(f).convert('RGB').resize((320, 320), Image.LANCZOS).save(os.path.join(ra, m+'.webp'), quality=86, method=6)


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] in ('dung', 'chup'): globals()[sys.argv[1]](os.path.abspath(sys.argv[2]), sys.argv[3:])
    elif sys.argv[1:] == ['ds']: print('\n'.join(f'{m} {x[1]} ({x[2]}): {x[3]}' for m, x in DS.items()))
    else: sys.exit(__doc__)
