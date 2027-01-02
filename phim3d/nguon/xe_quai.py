"""Xe quái thú bánh lớn: mặt dữ, nanh nhọn, sừng, gai, động cơ lộ thiên. Thiết kế nguyên bản của app.

Xe tự tạo chỉnh được từng bộ phận qua s.tuy['quai'] (xem BO): sừng, gai, động cơ, ống xả, vây đuôi, đèn nóc, hình sơn."""
import math
import numpy as np
from xe_song import *
from xe_song import A, pi
import thu as T_
import xe_quai_mau
from xe_quai_mau import CO, phong_to, son_lai, yen_nguoi

BO = dict(sung='bo', gai=True, dong_co=True, vay=True, den=True, lua=True, rang='nanh')
VANG, NGA, LUA = (.86, .58, .10), (.90, .82, .62), (.98, .50, .06)


def _non(P, r, n=12):
    """Khối nhọn cong theo các điểm P: gốc to r, ngọn nhọn. Dùng cho sừng, gai, nanh."""
    Q = cong(P, 14); t = np.linspace(0, 1, len(Q)); q = np.linspace(0, 2*pi, n, endpoint=False)
    return quet(Q, np.stack([np.cos(q)*r, np.sin(q)*r], 1), (.03, .02, 1), bo=None) if r <= 0 else _thon(Q, r*(1-t)**.8+.004, n)


def _thon(Q, R, n):
    D = np.gradient(Q, axis=0); D /= np.linalg.norm(D, axis=1)[:, None]; U = np.cross(D, A(.03, .02, 1) if abs(D[0, 2]) < .9 else A(1, 0, 0)); U /= np.linalg.norm(U, axis=1)[:, None]; W = np.cross(D, U); q = np.linspace(0, 2*pi, n, endpoint=False)
    V = Q[:, None]+R[:, None, None]*(np.cos(q)[None, :, None]*U[:, None]+np.sin(q)[None, :, None]*W[:, None]); v, f = luoi_vong(V, nap=(True, True)); return v, [k[::-1] for k in f]


def banh_lon(s, t, x, y, r, w, lai, mam):
    """Bánh gai to, vành màu, nan xoáy mạ crôm."""
    nm = f'{s.ten}_BANHLON'; me = bpy.data.meshes.get(nm)
    if not me:
        G = Gom(); rm = r*.56; h = w/2; cs, vm, cr = s.M('cao_su'), s.M('mam', mau=mam, nham=.22, phu_bong=1, kim_loai=.35), s.M('crom')
        for g in T_.lop_xe(r, w, rm, 20):
            if g[2] == 0: G.them(g[:2], cs)
        ho = lambda g: (g[0], [k for k in g[1] if len(k) < 5])      # vành rỗng, thấy nan
        G.them(ho(tien([(rm+.045, h*.88), (rm+.05, h*.99), (rm-.01, h*1.03), (rm-.045, h*.90), (rm-.06, h*.45), (rm-.10, h*.30)], 64)), vm); G.them(ho(tien([(rm+.03, -h*.9), (rm-.03, -h*.86), (rm-.05, h*.4)], 48)), vm)
        G.them(tien([(rm-.05, h*.28), (.0001, h*.28)], 40), s.M('gam'))
        for i in range(7):
            q = i*2*pi/7; P = [(h*(.62+.26*(1-u)), rm*u*math.cos(q+.95*(u-.16)), rm*u*math.sin(q+.95*(u-.16))) for u in np.linspace(.14, .93, 10)]; G.them(quet(P, vuong_td(rm*.105, h*.15, h*.06), len_=(1, 0, 0)), cr)
        G.them(tien([(rm*.27, h*.3), (rm*.27, h*.80), (rm*.19, h*.96), (.0001, h*1.0)], 28), cr)
        for i in range(18): q = 2*pi*i/18; G.them(bien(cau((.020, .022, .022), n=8), None, (h*1.02, (rm+.018)*math.cos(q), (rm+.018)*math.sin(q))), cr)
        o = G.xong(nm, s.col, None, sac=34); me = o.data; me.name = nm; bpy.data.objects.remove(o)
    l = s.rong(f'LAI_{t}', s.goc, (x, y, r))
    if lai: s.dk(l, 'rotation_euler', f'a*{s.he[3]:.2f}', 2, a='lai')
    q = s.rong(f'QUAY_{t}', l); s.dk(q, 'rotation_euler', f'a/{r}', 0, a='quang_duong'); vat_the(f'{s.ten}_BANH_{t}', me, s.col, q, xoay=(0, 0, 0 if x >= 0 else pi))


def quai_thu(col):
    s = Xe('quai_thu', col, nh=.8, chui_=.6, ngh=.6, lai=.8); b = {**BO, **(s.tuy.get('quai') or {})}; DO = (.62, .035, .025); s.tam = .9; s.than.location.z = s.than['tam'] = .9
    s.lo, s.hi = (-1.62, -2.30, .98), (1.62, 2.16, 2.86); r, w = .84, .72; bx = 1.20; by = (-1.36, 1.34)
    ben = da_giac([(-1.72, 1.06), (-2.02, 1.20), (-2.08, 1.62), (-1.86, 1.98), (-1.20, 2.10), (-.50, 2.12), (.95, 2.06), (1.92, 2.12), (2.04, 1.80), (1.86, 1.16), (1.2, 1.10), (-1.0, 1.08)], [.12, .16, .24, .30, .4, .3, .3, .14, .2, .16, .2, .2])
    plan = da_giac([(-.66, -2.16), (-.92, -1.82), (-.80, -.9), (-.74, 0.), (-.84, 1.1), (-.80, 1.86), (-.62, 2.06), (.62, 2.06), (.80, 1.86), (.84, 1.1), (.74, 0.), (.80, -.9), (.92, -1.82), (.66, -2.16)], .24)
    mui = da_giac([(-.62, 2.0), (-.16, 2.62), (.10, 2.76), (.56, 2.74), (.76, 2.56), (.82, 2.0)], [.05, .2, .16, .16, .14, .05])
    def f0(x, y, z):
        ax = np.abs(x); d = smax(smax(ben(y, z), plan(x, y), .15), ax-.92, .08)
        for c in by: d = smin(d, smax(elip(ax, y, z, (1.12, c, 1.62), (.54, 1.10, .46)), 1.58-z+.16*np.abs(y-c)**1.5, .05), .10)      # vè phình ôm bánh
        d = smin(d, elip(ax, y, z, (.50, -1.70, 2.04), (.38, .46, .24)), .12)      # gò mắt
        return smin(d, smax(mui(y, z), ax-.64+.16*np.maximum(z-2.1, 0), .14), .07)
    def thung(x, y, z): return hop3(x, y, z, (0, 1.42, 2.22), (.60, .46, .52), .08)
    def f1(x, y, z):
        d = smax(f0(x, y, z), -thung(x, y, z), .03); ax = np.abs(x)
        for c in by: d = smax(d, -np.maximum(tru_x(y, z, c, r+.04, r+.16), .72-ax), .02)
        return d
    s.f0, s.f1 = f0, f1
    o1 = da_giac([(-.34, 2.16), (-.02, 2.58), (.16, 2.64), (.50, 2.62), (.60, 2.16)], .06); ot = da_giac([(-.52, 2.16), (-.42, 2.62), (.42, 2.62), (.52, 2.16)], .08)
    kinh_ = lambda x, y, z: np.minimum(np.maximum(o1(y, z), .40-np.abs(x)), np.maximum(ot(x, z), np.abs(y-.15)*-1+.20))
    def lua(x, y, z):
        """Lưỡi lửa liếm từ đầu xe về sau."""
        q = (y+1.9)/2.9; g = .5+.5*np.sin(z*24+.8*np.sin(y*3)+.5); return np.where((z > 1.15) & (z < 2.02), (q-.30-.62*g**1.6)*.5, 9.)+np.maximum(.60-np.abs(x), 0)*3+np.maximum(-.72-y, 0)*0
    s.lop = [dict(f=(lambda x, y, z: np.maximum(lua(x, y, z), .5*(-1.05-y))) if b['lua'] else (lambda x, y, z: 9.+0*x), mau=LUA, nham=.2, vien=(.018, (.95, .80, .18), 0.)),
             dict(f=kinh_, mau=(.016, .02, .028), nham=.1, bong=1., vien=(.022, (.03, .03, .035), 0.)),
             dict(f=lambda x, y, z: np.where((z < 2.12) & (np.abs(x) > .5), da_giac([(-.56, 1.30), (-.52, 2.3), (.70, 2.3), (.66, 1.30)], .08)(y, z), 9.), khe=.008),
             dict(f=lambda x, y, z: thung(x, y, z)-.012, mau=(.03, .03, .035), nham=.7, bong=0.)]
    s.nanh = b['rang'] == 'nanh'
    s.mieng(1.50, .90, .33, sau=.46, ha=.18, ban_le=1.0, bulge=.05, lip=.06, mau=ma_xe(DO), mau_moi=(.10, .012, .015), rang=(11, 10), can=dict(rong=.98, cao=.075, day=.10, z=1.085, vl=s.M('gam'), om=.45))
    s.M('mi', mau=tuple(.75*c for c in DO), nham=.25, phu_bong=1); s.M('may', mau=tuple(.55*c for c in DO), nham=.25, phu_bong=1)
    s.mat(.50, 2.06, .235, mong=(1., .58, .03), xoe=.20, mo=44, duoi=56, may_day=.30, ra=.12, xam=.26)
    for t, x, y in (('TT', bx, by[0]), ('TP', -bx, by[0]), ('ST', bx, by[1]), ('SP', -bx, by[1])): banh_lon(s, t, x, y, r, w, y < 0, VANG)
    G, g0 = s.g, s.g0; cr, th, gm = s.M('crom'), s.M('thep'), s.M('gam'); vg = s.M('vang', mau=VANG, nham=.22, kim_loai=.9); nga = s.M('nga', mau=NGA, nham=.42, phu_bong=.4)
    # gầm: trục, cầu vi sai vàng, khung ống, lò xo vàng
    for y in by:
        g0.them(ong([(-bx+.1, y, r), (bx-.1, y, r)], .075), gm); g0.them(bien(cau((.20, .19, .19), n=22), None, (0, y, r)), vg)
        for x in (-1, 1):
            a_, b_ = A(x*.74, y+.02, r+.06), A(x*.52, y-.16*np.sign(y), 1.34); G.them(T_.lo_xo(a_, b_, .085, .020, 6), vg); G.them(ong([a_, b_], .038), cr); G.them(ong([(x*.38, y-.34*np.sign(y), 1.08), (x*.78, y, r+.02)], .034), th)
    for x in (-1, 1): G.them(ong([(x*.42, -1.74, 1.10), (x*.46, -.9, 1.02), (x*.46, .9, 1.02), (x*.42, 1.74, 1.10)], .06), gm)
    tr = lambda x, y, ra=0.: s.tren(x, y, ra)
    if b['gai']:      # gai crôm trên vè và cản
        for y0 in by:
            for a in np.linspace(-.72, .72, 5):
                p = tr(1.30, y0+a*1.02, -.02); d = A(.35, .25*np.sign(a)*abs(a), 1.); d /= np.linalg.norm(d); G.them(_non([p, p+d*.09, p+d*.20], .050), cr, True)
        for x in np.linspace(.12, .88, 5): p = A(x, float(np.interp(x, s.can_P[:, 0], s.can_P[:, 1]))-.06, 1.085); s.gh.them(_non([p, p+A(0, -.07, .0), p+A(0, -.15, .015)], .045), cr, True)
    if b['sung'] != 'khong':
        L = {'bo': [(0, 0, -.06), (.22, -.02, .06), (.38, -.10, .28), (.34, -.20, .62)], 'de': [(0, 0, -.06), (.10, .10, .26), (.20, .34, .42), (.30, .62, .40)], 'quy': [(0, 0, -.06), (.10, -.06, .22), (.06, -.22, .44), (.16, -.30, .66)]}[b['sung']]; p = tr(.42, .02); G.them(_thon(cong([p+A(*q) for q in L], 16), .105*(1-np.linspace(0, 1, len(cong([p+A(*q) for q in L], 16))))**.75+.005, 16), nga, True)
        G.them(bien(tien([(.125, -.03), (.135, .02), (.11, .05)], 20, 'z'), None, p+A(.05, 0, 0)), cr, True)
    if b['dong_co']:      # động cơ nhô khỏi nắp ca pô, tám họng xả hất lên
        z0 = float(tr(0, -1.10)[2]); G.them(hop((.24, .30, .13), .03, (0, -1.02, z0+.06)), th); G.them(hop((.15, .24, .09), .03, (0, -1.02, z0+.25)), gm); G.them(hop((.18, .17, .10), .04, (0, -1.06, z0+.42)), cr)
        for x in (-.085, .085): G.them(bien(tien([(.0001, .01), (.062, .01), (.075, -.02), (.062, -.035)], 18, 'y'), None, (x, -1.225, z0+.43)), gm)
        xa_ = s.M('xa', mau=(.85, .42, .16), nham=.2, kim_loai=1.)
        for i in range(4): y = -1.26+i*.16; P = cong([(.20, y, z0+.08), (.36, y-.02, z0+.10), (.46, y+.02, z0+.24), (.50, y+.10, z0+.46)], 8); G.them(ong(P, .046), cr if i % 2 else xa_, True); G.them(bien(tien([(.046, -.01), (.060, .02), (.052, .03), (.040, .0)], 16, 'z'), None, P[-1]), cr, True)
    if b['vay']:      # vây đuôi nhọn
        vs = s.M('son2', mau=DO, nham=.2, phu_bong=1); K = [(0, 0), (.62, .06), (.74, .58), (.20, .22)]; v, f = tam_dung(K, .05); G.them((v+A(.74, 1.30, 2.02), f), vs, True)
    if b['den']:
        zc = float(tr(0, .16)[2]); G.them(hop((.46, .05, .04), .02, (0, .10, zc+.04)), gm)
        for x in (-.34, -.115, .115, .34): G.them(bien(tien([(.085, .06), (.088, -.05), (.07, -.06)], 20, 'y'), None, (x, .06, zc+.13)), cr); G.them(bien(cau((.072, .035, .072), n=14), None, (x, .015, zc+.13)), s.M('den_noc', (1, .93, .70), 2.2))
    for x in (.56,): G.them(ong(cong([(x, .88, 2.02), (x, .92, 2.66), (x, 1.10, 2.66), (x+.04, 1.94, 2.10)], 8), .042), gm, True)      # khung chống lật
    G.them(ong([(-.56, .94, 2.66), (.56, .94, 2.66)], .042), gm); G.them(ong([(.56, 1.0, 2.60), (-.56, 1.7, 2.24)], .030), gm); G.them(ong([(-.56, 1.0, 2.60), (.56, 1.7, 2.24)], .030), gm)
    sau_ = lambda x, z: tia(f0, A((x, 4, z)), (0, -1, 0), 3.)[0]; G.them(bien(hop((.13, .02, .05), .02), None, sau_(.58, 1.72)), s.M('den_hau', (.9, .03, .04), 2.), True); s.bien_so(sau_(0, 1.5)[1]+.012, 1.5, 'BOOM 1', rong=.22, cao=.07)
    s.ghe((0, .30, 2.79), .50); s.vo(DO, .027, 52000, nham=.16); s.goc['may'], s.goc['cuoi'] = -.9, .75; return s


def tam_dung(K, d):
    """Tấm dày d trong mặt phẳng (y, z), cạnh vát."""
    P = bo_goc(K, .05); n = len(P); c = P.mean(0); V = np.concatenate([np.c_[np.full(n, x), c+(P-c)*k] for x, k in ((-d/2, .94), (-d*.2, 1.), (d*.2, 1.), (d/2, .94))]); f = [(j*n+i, j*n+(i+1) % n, (j+1)*n+(i+1) % n, (j+1)*n+i) for j in range(3) for i in range(n)]+[tuple(range(n))[::-1], tuple(range(3*n, 4*n))]
    return V, f


# ───────────────────────── Xe ghép từ bộ phận mẫu (xe_quai.npz, làm bằng nap_xe_mau.py) ─────────────────────────
_BO = {}
def bo_mau():
    if not _BO:
        import os
        with np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'xe_quai.npz')) as d: _BO.update({k: d[k] for k in d.files})
    return _BO


SON_DO = (.56, .012, .004)      # sơn đỏ khi lên phim: bớt lam để ngoài nắng không ngả hồng
SON_GOC = A(.578, .007, .011)      # đỏ gốc của mẫu; mảnh nào gần màu này thì đổi theo màu sơn người dùng chọn
VL_QUAI = dict(Den=dict(mau=(.010, .010, .013), nham=.42), Lop=dict(mau=(.016, .016, .018), nham=.78), Thep=dict(mau=(.62, .64, .68), nham=.20, kim_loai=1.), Thep_toi=dict(mau=(.055, .06, .075), nham=.36, kim_loai=.85), Vang=dict(mau=(.95, .47, .03), nham=.30, phu_bong=.8), Hong=dict(mau=(.10, .004, .007), nham=.5),
    Rang=dict(mau=(.92, .84, .66), nham=.32, phu_bong=.6), Dong_tu=dict(mau=(.006, .002, .002), nham=.22, phu_bong=.8), Kinh=dict(mau=(.008, .012, .022), nham=.06, phu_bong=1.), Sung=dict(mau=(.79, .65, .38), nham=.42, phu_bong=.25), Mat=dict(mau=(1., .56, .02), nham=.22, phu_bong=1., phat_sang=.35), Lua=dict(mau=(1., .16, .0), nham=.5, phat_sang=1.6), Lua_vang=dict(mau=(1., .58, .03), nham=.5, phat_sang=2.2))


def _vl(s, ten, mau):
    """Vật liệu của một mảnh. mau: {vai: màu} người dùng chọn."""
    k = {'Son': 'son', 'Son_tron': 'son', 'Vang': 'mam', 'Mat': 'mat', 'Sung': 'sung'}.get(ten)
    if ten == 'Son': return s.M('q_Son', mau=(1, 1, 1), nham=.28, phu_bong=1., thuoc_tinh='Mau')
    if ten == 'Den_pha': return s.M('den_pha', (1, .90, .55), 2.4)
    if ten == 'Den_hau': return s.M('den_hau', (1, .03, .02), 2.2)
    b = dict(mau=SON_DO, nham=.28, phu_bong=1.) if ten == 'Son_tron' else dict(VL_QUAI[ten])
    if k in mau: b['mau'] = tuple(mau[k])
    return s.M('SON' if ten == 'Son_tron' else 'q_'+ten, **b)


def _manh(s, bo, cha, goc, mau, ten=None, chinh=None):
    """Một vật thể cho mỗi vật liệu của bộ phận bo; goc: gốc toạ độ của vật cha."""
    B = bo_mau(); ra = []
    for k in [k for k in B if k.startswith(bo+'|') and k.endswith('|v')]:
        vl = k.split('|')[1]; v, f = B[k].astype(float), B[k[:-1]+'f']
        if chinh: v = chinh(v, vl)
        c = None
        if k[:-1]+'c' in B:
            c = (B[k[:-1]+'c']/255.)**2; w = np.clip(1-np.linalg.norm(c-SON_GOC, axis=1)/.22, 0, 1)[:, None]
            c = c*(1-w)+A(*mau.get('son', SON_DO))*w
            if s.hinh == 'tron': c = np.tile(A(*mau.get('son', SON_DO)), (len(c), 1)); w = np.ones((len(c), 1))
            if 'lua' in mau: n = np.clip((c[:, 0]-.5)/.3, 0, 1)[:, None]*(1-w); c = c*(1-n)+A(*mau['lua'])*n*(.55+.45*c[:, 1:2]/max(1e-6, c[:, 1].max()))
            c = np.c_[c, np.ones(len(c))]
        me = mesh(f"{s.ten}_{'MIENG' if bo == 'than' and vl == 'Hong' else ten or {'than': 'VO'}.get(bo, bo.upper())}_{vl}", v-A(*goc), f, [_vl(s, vl, mau)], **({'mau': c} if c is not None else {})); me.set_sharp_from_angle(angle=math.radians(38)); ra.append(vat_the(me.name, me, s.col, cha))
    return ra


def quai_lua(col):
    """Xe quái thú từ bộ phận mẫu. s.tuy['quai'] chọn có hay không: sung, vay, dong_co, den, gai, lua."""
    s = Xe('quai_thu', col, nh=.8, chui_=.6, ngh=.6, lai=.8); b = {**dict(sung=True, vay=True, dong_co=True, den=True, gai=True), **(s.tuy.get('quai') or {})}; mau = b.get('mau') or {}; s.hinh = b.get('hinh', 'lua'); B = bo_mau(); s.tam = .9; s.than.location.z = s.than['tam'] = .9; T0 = A(0, 0, s.tam)
    goc = lambda k: B['goc|'+k].astype(float); bt = goc('Banh_truoc_P'); r = float(bt[2])
    s.lo, s.hi = (-1.45, -2.07, .95), (1.45, 2.10, 2.75)
    for o in _manh(s, 'than', s.than, T0, mau): pass
    for k in ('vay', 'dong_co', 'den', 'gai'):
        if b[k]: _manh(s, k, s.than, T0, mau)
    _sung(s, {True: 'mau', False: 'khong'}.get(b['sung'], b['sung']), T0, mau)
    _manh(s, 'truc', s.goc, (0, 0, 0), mau)
    for t, y in (('T', -1), ('S', 1)):
        for c, x in (('T', 1), ('P', -1)):
            l = s.rong(f'LAI_{t}{c}', s.goc, (x*abs(bt[0]), y*abs(bt[1]), r)); q = s.rong(f'QUAY_{t}{c}', l); s.dk(q, 'rotation_euler', f'a/{r:.4f}', 0, a='quang_duong')
            if y < 0: s.dk(l, 'rotation_euler', f'a*{s.he[3]:.2f}', 2, a='lai')
            if t+c == 'TT': banh = _manh(s, 'banh', q, bt, mau, 'BANH')
            else:
                for o in banh: vat_the(f'{o.name}_{t}{c}', o.data, s.col, q, xoay=(0, 0, 0 if x > 0 else pi))
    # hàm dưới há quanh bản lề sau
    s.ham_g = goc('Ham_duoi'); s.ha = .20; s.ham_e = s.rong('HAM', s.than, s.ham_g-T0); s.dk(s.ham_e, 'rotation_euler', '.44*a+.05*max(b,0)', 0, a='ham', b='cuoi'); _manh(s, 'ham', s.ham_e, s.ham_g, mau)
    for t, sg in (('T', 1), ('P', -1)):
        V = B[f'mat_{t}|Mat|v'].astype(float); tm = (V.min(0)+V.max(0))/2; _manh(s, 'mat_'+t, s.than, T0, mau, 'NHANCAU_'+t)
        n = B[f'nguoi_{t}|Dong_tu|v'].astype(float); cn = n.mean(0); e = s.rong('NGUOI_'+t, s.than, cn-T0); _manh(s, 'nguoi_'+t, e, cn, mau)
        x0, y0, z0 = cn-T0; s.dk(e, 'location', f'{x0:.4f}+.11*a', 0, a='nhin_x'); s.dk(e, 'location', f'{z0:.4f}+.045*a', 2, a='nhin_z'); s.dk(e, 'location', f'{y0:.4f}+{.035*sg:.4f}*a', 1, a='nhin_x')
        # mày: nhướng, chau; mí: tấm vỏ cùng màu thân kéo xuống theo hướng mày
        m = np.vstack([B[k] for k in B if k.startswith(f'may_{t}|') and k.endswith('|v')]).astype(float); cm = m.mean(0); y = s.rong('MAY_'+t, s.than, cm-T0); _manh(s, 'may_'+t, y, cm, mau)
        s.dk(y, 'location', f'{(cm-T0)[2]:.4f}+.085*max(a,0)-.015*b', 2, a='may', b='nham_mat'); s.dk(y, 'rotation_euler', f'{sg}*(.34*max(a,0)+.06*min(a,0))', 1, a='may')
        d = m-cm; g = math.atan2(*np.linalg.svd(d[:, [0, 2]], full_matrices=False)[2][0][::-1]); g = (g+pi/2) % pi-pi/2; u = A(-math.sin(g), 0, math.cos(g)); dinh = tm+u*((V-tm)@u).max()*1.15
        li = s.rong('MI_'+t, s.than, dinh-T0); li.rotation_euler = (0, -g, 0); R = A([math.cos(g), 0, math.sin(g)], [0, 1, 0], u); P = (tm+(V-tm)*(1.15, 1.32, 1.17)-dinh)@R.T; me = mesh(f'{s.ten}_MI_{t}', P, B[f'mat_{t}|Mat|f'], [s.M('mi', mau=tuple(.72*q for q in mau.get('son', SON_DO)), nham=.3, phu_bong=.8)]); vat_the(me.name, me, s.col, li)
        s.dk(li, 'scale', 'min(1,max(.02,a+.22*max(0,-b)*0))', 2, a='nham_mat', b='may')
    if b.get('lua', True):      # gầm há miệng thì ống xả phụt lửa
        c = A(0, -.60, 2.50); e = s.rong('LUA', s.than, c-T0); _manh(s, 'lua', e, c, mau); [s.dk(e, 'scale', 'max(.001,min(1,(a-.45)*3))', i, a='ham') for i in range(3)]
    _tia_luoi(s); s.mz, s.mW, s.mH, s.can_P = 1.40, .66, .20, np.array([(x, -2.02, 1.02) for x in np.linspace(-.6, .6, 41)])
    s.cho_ngoi('lai', (0, 1.16, 2.82), 2.40, (1.95, 1.10), (1.3, 1.12, 2.45), ('can', .26, .70, 3.06, (0, .70, 3.02), 90, 0.), tran=None, mat=3.55, truoc=.64); yen_nguoi(s, (0, 1.16, 2.40))      # cưỡi trên yên đặt ở lốp dự phòng sau cabin
    s.ghe((0, .30, 2.62), .50); s.xong(); s.goc['may'], s.goc['cuoi'] = 0., 0.; return s


SUNG = {'bo': ([(0, 0, -.05), (.20, -.02, .04), (.36, -.08, .24), (.34, -.16, .54)], .095), 'de': ([(0, 0, -.05), (.07, .08, .26), (.16, .34, .46), (.24, .66, .40)], .090), 'quy': ([(0, 0, -.05), (.09, -.04, .20), (.08, -.20, .40), (.18, -.34, .58)], .085), 'mot': ([(0, .04, -.05), (0, -.04, .22), (0, -.16, .48), (0, -.34, .74)], .105)}
def _sung(s, k, T0, mau):
    """Sừng: của mẫu, hoặc cong theo đường khác, thân có khía vòng."""
    if k == 'khong': return
    if k == 'mau': _manh(s, 'sung', s.than, T0, mau); return
    P, r = SUNG[k]; goc_ = A(0, -.30, 2.52) if k == 'mot' else A(.50, .02, 2.58); Q = cong([goc_+A(*p) for p in P], 26); t = np.linspace(0, 1, len(Q)); G = Gom()
    R = r*(1-t)**.72*(1+.055*np.sin(t*62)*(t < .72))+.004; G.them(_thon(Q, R, 20), _vl(s, 'Sung', mau), k != 'mot'); G.xong(f'{s.ten}_SUNG', s.col, s.than, tuple(T0))


def _tia_luoi(s):
    """Xe không có công thức vỏ: chiếu điểm lên lưới thật, để mũ, cờ, biển số đặt đúng chỗ."""
    from mathutils.bvhtree import BVHTree
    B = bo_mau(); v = np.vstack([B['than|Son|v'], B['than|Son_tron|v'], B['than|Kinh|v']]); n = np.cumsum([0, len(B['than|Son|v']), len(B['than|Son_tron|v'])]); f = np.vstack([B[f'than|{k}|f']+i for k, i in zip(('Son', 'Son_tron', 'Kinh'), n)]); cay = BVHTree.FromPolygons(v.tolist(), f.tolist())
    def chieu(a, b, dat, huong, ra, truc, sg):
        a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float)); P = []
        for p, q in zip(a.ravel(), b.ravel()): o = dat(p, q); h = cay.ray_cast(Vector(o), Vector(huong))[0]; P.append(tuple(h) if h else o)
        P = np.array(P); P[:, truc] += sg*ra; return P.reshape(*a.shape, 3)
    s.truoc = lambda x, z, ra=0.: chieu(x, z, lambda p, q: (p, -4., q), (0, 1, 0), ra, 1, -1); s.tren = lambda x, y, ra=0.: chieu(x, y, lambda p, q: (p, q, 5.), (0, 0, -1), ra, 2, 1); s.hong_ = lambda y, z, ra=0.: chieu(y, z, lambda p, q: (4., p, q), (-1, 0, 0), ra, 0, 1)


def to_mac_dinh(dung, col, ma):
    """Quái vật dựng xong thì to gấp 2 đến 3 lần xe thường. Xe tự tạo còn gắn thêm mũ, cờ nên tu_tao_nv phóng sau cùng."""
    s = dung(col)
    if not s.tuy.get('quai'): phong_to(s.goc, CO[ma])
    return s


XE = {'quai_thu': (lambda col: to_mac_dinh(quai_lua, col, 'quai_thu'), 'Quái Lửa', 7.3, 'xe quái thú bánh lớn, gầm gừ, thích đua')}
KIEU = {'quai_thu': dict(vl=dict(mi='than', may='phu', son2='than'), lop={0: 'phu'}, vien={0: 'ke'}, mu=(.20, None, .34), noc=(.36, 2.80, .40, .22), co=(.70, 1.9), tai=(.42, .02), bien=(.22, .07))}
XE.update({k: (lambda col, f=v[0], k=k: to_mac_dinh(f, col, k), *v[1:]) for k, v in xe_quai_mau.XE.items()}); KIEU.update(xe_quai_mau.KIEU)
