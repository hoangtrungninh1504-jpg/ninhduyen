"""Bốn xe quái vật khổng lồ dựng từ mẫu của người dùng: Buýt Ác Mộng, Hàm Độc, Võ Sĩ Cọp, Bác Đỏ. Bộ phận nằm trong xe_quai_<tên>.npz (làm bằng nap_xe_mau.py ma ...).

Cỡ: mọi xe quái vật dựng xong thì phong_to theo CO. p.them(..., co=.4) nhân thêm vào đó."""
import json, math, os, re
import numpy as np
from xe_song import *
from xe_song import A, pi
from mathutils import Matrix

O_LUOI = 2e-4      # bước làm tròn toạ độ trong npz, như nap_xe_mau.py
# Cỡ mặc định: bề dài, rộng, cao (trung bình nhân) gấp 2 đến 3 lần xe thường cùng loại SO_VOI
CO = {'quai_thu': 1.85, 'quai_buyt': 1.05, 'quai_ham_doc': 1.38, 'quai_cop': 1.25, 'quai_bac_do': 1.52}
SO_VOI = {'quai_thu': 'canh_sat', 'quai_buyt': 'bac_buyt', 'quai_ham_doc': 'canh_sat', 'quai_cop': 'ben_ut', 'quai_bac_do': 'canh_sat'}
_KHO = {}


def _doc(tep):
    if tep not in _KHO:
        with np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), f'xe_quai_{tep}.npz')) as d: _KHO[tep] = {k: d[k] for k in d.files}
        _KHO[tep]['vl'] = json.loads(str(_KHO[tep]['vl']))
    return _KHO[tep]


def _manh(B, k):
    """Một mảnh: đỉnh, mặt, pháp tuyến, màu còn lại, phần sơn, {nút: đỉnh}."""
    V = B[k+'v'].astype(float)*O_LUOI; F = np.cumsum(B[k+'f'].astype(np.int64)).reshape(-1, 3); N = B[k+'n']/127.
    return V, F, N, (B[k+'c']/255.)**2 if k+'c' in B else None, B[k+'w']/200. if k+'w' in B else None, {q[len(k)+2:]: V+B[q].astype(float)*O_LUOI for q in B if q.startswith(k+'k_')}


def _luoi(ten, V, F, vl, N=None, mau=None, son=None):
    """Lưới lớn: đổ thẳng mảng số, giữ pháp tuyến của mẫu để cạnh vát bắt sáng đúng."""
    me = bpy.data.meshes.new(ten); n = len(F); me.vertices.add(len(V)); me.vertices.foreach_set('co', np.asarray(V, 'f4').ravel()); me.loops.add(n*3); me.loops.foreach_set('vertex_index', np.asarray(F, 'i4').ravel())
    me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(0, n*3, 3, 'i4')); me.polygons.foreach_set('use_smooth', np.ones(n, bool)); me.materials.append(vl)
    if mau is not None: me.color_attributes.new('Mau', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.c_[mau, np.ones(len(V))].astype('f4').ravel())
    if son is not None: me.attributes.new('Phan_son', 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(son, 'f4'))
    me.update(); me.validate()
    if N is not None: me.normals_split_custom_set_from_vertices(np.asarray(N, float).tolist())
    return me


SON = {'quai_buyt': (.80, .36, .002), 'quai_ham_doc': (.012, .36, .095), 'quai_cop': (.84, .30, .016), 'quai_bac_do': (.42, .006, .004)}
MAM = {'quai_buyt': (.80, .36, .002)}
DOI = {      # chỉnh vật liệu mẫu cho máy vẽ của app: sáng vừa, sơn bóng như đồ chơi, kim loại không đen kịt
    'Son': dict(nham=.32, phu_bong=.8), 'Mam': dict(nham=.32, phu_bong=.7), 'Lop': dict(nham=.78), 'Toi_gi': dict(nham=.42, kim_loai=.55), 'Thep_gi': dict(nham=.30), 'Mat_do': dict(phat_sang=.9), 'Mat_cam': dict(phat_sang=1.6), 'Mat_vang': dict(phat_sang=1.7), 'Cua_lua': dict(phat_sang=1.5), 'Den_do': dict(phat_sang=1.2), 'Den_vang': dict(phat_sang=1.3),
    'Nuou': dict(nham=.75, phu_bong=0., mau=(.05, .004, .009)), 'Nhot': dict(phat_sang=.7), 'Vang': dict(nham=.34, phu_bong=.6), 'Loi': dict(nham=.32, phu_bong=.7), 'Trang_mat': dict(phat_sang=.10), 'Gai': dict(phu_bong=.6)}
VAI = {'Mam': 'mam', 'Iris': 'mat', 'Mat_vang': 'mat', 'Moi': 'lua', 'Loi': 'lua', 'Cua_lua': 'lua'}      # vật liệu nào đổi theo màu người dùng chọn trong xưởng


def _dung(ma, tep, col, C):
    """Khung chung của bốn xe: bánh, thân, hàm, mắt, mày, mí, miệng dẻo, chỗ cưỡi."""
    B = _doc(tep); s = Xe(C.get('ten', ma), col, them=C.get('nut'), nh=.8, chui_=.5, ngh=.5, lai=.7); b = s.tuy.get('quai') or {}; mau = dict(b.get('mau') or {}); s.B = B; son = A(*mau.get('son', SON[ma])); mam = A(*mau.get('mam', MAM.get(ma, (0, 0, 0))))
    s.tam = float(C['tam']); s.than.location.z = s.than['tam'] = s.tam; T0 = A(0, 0, s.tam); goc = lambda k: B['goc|'+k].astype(float); SONV = s.M('SON', mau=tuple(son), nham=.32, phu_bong=.8)
    def vl(k, co_mau):
        if k in ('Den_pha', 'Den_hau'): return s.M('den_pha', (1, .90, .62), 2.) if k == 'Den_pha' else s.M('den_hau', (1, .03, .02), 1.9)
        q = {**B['vl'][k], **DOI.get(k, {})}; q['mau'] = tuple(q['mau'])
        if co_mau: q['mau'], q['thuoc_tinh'] = (1, 1, 1), 'Mau'
        elif VAI.get(k) in mau and ma != 'quai_bac_do': q['mau'] = tuple(mau[VAI[k]])
        elif k == 'Iris' and 'mat' in mau: q['mau'] = tuple(mau['mat'])
        return s.M('q_'+k, **{a: v for a, v in q.items() if v or a == 'mau' or a == 'nham'})
    def dat(bo, cha, goc_, ten=None, R=None, co=None, bien_=None):
        """Các mảnh của một bộ phận -> mỗi vật liệu một vật. goc_, R, co: chỗ đặt, hướng, cỡ của khung chứa."""
        ra = []; ds = sorted({k.split('|')[1] for k in B if k.startswith(bo+'|') and k.endswith('|v')}, key=lambda k: (k != 'Lop', k))      # lốp đứng đầu: app đo bán kính bánh ở vật đầu tiên
        for i, k in enumerate(ds):
            V, F, N, m, w, nut = _manh(B, f'{bo}|{k}|'); f = lambda X: (((X-A(*goc_)) if R is None else (X-A(*goc_))@R)/(A(1, 1, 1) if co is None else A(*co)))
            if m is not None and w is not None: m = m+w[:, None]*(mam if k == 'Mam' else son)
            elif m is not None and k != 'Lop' and VAI.get(k) in mau and ma != 'quai_bac_do': c = A(*B['vl'][k]['mau']); m = m@A(.3, .5, .2)[:, None]/max(float(c@A(.3, .5, .2)), .02)*A(*mau[VAI[k]])
            dep = 'MIENG' if bo == 'ham' and k == 'Hong_do' else ten if ten and (i == 0 and len(ds) == 1 or ten.endswith(('_T', '_P'))) else f'{ten or bo.upper()}_{k}'
            M = SONV if bo == 'moi' and k == 'Son' else vl(k, m is not None); n = None if R is not None or co is not None or bo in ('mem', 'xich') else N; n = N@R if R is not None and co is None else n
            me = _luoi(f'{s.ten}_{dep}', f(V), F, M, n, None if M is SONV else m, None if M is SONV else w if k == 'Son' else None); o = vat_the(me.name, me, s.col, cha)
            if nut:
                o.shape_key_add(name='Goc')
                for q, X in nut.items():
                    kb = o.shape_key_add(name=q); kb.data.foreach_set('co', f(X).astype('f4').ravel()); s.dk(kb, 'value', *{'cuoi': ('max(a,0)*(1-.8*b)*(1-.45*h)',), 'buon': ('max(-a,0)*(1-.8*b)*(1-.45*h)',), 'tron': ('b',), 'ham': ('h*(1-.5*b)' if bo != 'mem' and bo != 'xich' else 'h',)}[q], **{**({'a': 'cuoi'} if q in ('cuoi', 'buon') else {}), **({'b': 'tron'} if bo not in ('mem', 'xich') else {}), **({'h': 'ham'} if q != 'tron' else {})})
            ra.append(o)
        return ra
    s.dat, s.goc_ = dat, goc
    dat('than', s.than, T0, 'VO'); dat('truc', s.goc, (0, 0, 0))
    bt = goc('Banh_truoc_P'); banh = []
    for t in ('truoc', 'giua', 'sau'):
        for c, sg in (('T', 1), ('P', -1)):
            if f'goc|Banh_{t}_P' not in B: continue
            p = goc(f'Banh_{t}_P'); r = float(p[2]); l = s.rong(f'LAI_{t}{c}', s.goc, (sg*abs(p[0]), p[1], r)); q = s.rong(f'QUAY_{t}{c}', l); s.dk(q, 'rotation_euler', f'a/{r:.4f}', 0, a='quang_duong')
            if t == 'truoc': s.dk(l, 'rotation_euler', f'a*{s.he[3]:.2f}', 2, a='lai')
            if not banh: banh = dat('banh', q, bt)
            else:
                for o in banh: vat_the(f'{o.name}_{t}{c}', o.data, s.col, q, xoay=(0, 0, 0 if sg > 0 else pi))
    s.ham_g = goc('Ham_duoi'); s.ha = C.get('ha', .2); s.ham_e = s.rong('HAM', s.than, s.ham_g-T0); s.dk(s.ham_e, 'rotation_euler', C['ham'], 0, a='ham', b='cuoi'); dat('ham', s.ham_e, s.ham_g)
    ct = s.than
    if 'goc|Ham_tren' in B: ct = s.rong('HAMTREN', s.than, goc('Ham_tren')-T0); s.dk(ct, 'rotation_euler', C['hamtren'], 0, a='ham', b='cuoi'); dat('hamtren', ct, goc('Ham_tren')); dat('mem', s.than, T0, 'MIENG'); dat('xich', s.than, T0)
    gt = T0 if ct is s.than else goc('Ham_tren')
    if 'mieng' in B:
        for k, t in (('ma', 'MATMIENG'), ('moi', 'MOI'), ('mieng', 'MIENG'), ('rangtren', 'RANG_TREN')): dat(k, s.than, T0, t)
    for t, sg in (('T', 1), ('P', -1)): (_mat_cau if C['mat'] == 'cau' else _mat_phang)(s, C, t, sg, ct, gt, SONV)
    return s


def _mat_cau(s, C, t, sg, cha, gt, SONV):
    """Mắt tròn trong kính lái: cầu dẹt, con ngươi trượt trên mặt cầu, mí trên và mí dưới là hai chỏm cầu xoay quanh nó. Nét buồn, giận nằm ở độ nghiêng và độ khép của mí."""
    B = s.B; V = _manh(B, f'mat_{t}|Trang_mat|')[0]; c, r = (V.min(0)+V.max(0))/2, np.ptp(V, axis=0)/2; s.dat('mat_'+t, cha, gt, f'NHANCAU_{t}')
    k = s.rong(f'KHUNGMAT_{t}', cha, c-gt); k.scale = r; k['khung_co'] = 1; n = s.rong(f'NGUOI_{t}', k); s.dat('nguoi_'+t, n, c, f'CONNGUOI_{t}', co=r); s.dk(n, 'rotation_euler', 'a*.34', 2, a='nhin_x'); s.dk(n, 'rotation_euler', '-.22*a', 0, a='nhin_z'); s.rong(f'MAY_{t}', k) if f'may_{t}|Ve_den|v' not in B else _may_ve(s, t, sg, cha, gt)
    vm = s.M('mi', mau=C['mau_mi'], nham=.36, phu_bong=.6) if 'mau_mi' in C else SONV; q0 = C['mi']      # (mở trên, mở dưới, nghiêng lúc thường)
    for duoi in (False, True):
        ng, tr = C.get('day_mi', 1.085), 1.02; tt = (ng+tr)/2; rr = (ng-tr)/2; a = np.linspace(pi/2, 0, 22); td = [(ng*math.cos(x)+1e-4, ng*math.sin(x)) for x in a]+[(tt+rr*math.cos(x), -rr*math.sin(x)*1.5) for x in np.linspace(0, pi, 9)[1:-1]]+[(tr*math.cos(x)+1e-4, tr*math.sin(x)) for x in a[::-1]]
        v, f = tien(td, 56, 'z'); v = v*(A(1, 1, -1) if duoi else 1.); f = [tuple(p[::-1]) for p in f] if duoi else f; F = np.array([(p[0], p[i], p[i+1]) for p in f for i in range(1, len(p)-1)]); g0 = (q0[1] if duoi else -q0[0]); R = np.array(Matrix.Rotation(g0, 3, 'X')); fn = np.cross(v[F[:, 1]]-v[F[:, 0]], v[F[:, 2]]-v[F[:, 0]]); N = np.zeros_like(v); [np.add.at(N, F[:, j], fn) for j in range(3)]
        if (N*v).sum() < 0: F = F[:, ::-1]; N = -N
        N = (N@R.T)/(r*r)@R; N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]      # máy vẽ nhân thẳng ma trận dẹt vào pháp tuyến: bù sẵn
        e = s.rong(f"{'MIDUOI' if duoi else 'MI'}KHUNG_{t}", k); me = _luoi(f"{s.ten}_{'MIDUOI' if duoi else 'MI'}_{t}", v, F, vm, N); vat_the(me.name, me, s.col, e)
        if duoi: s.dk(e, 'rotation_euler', f'({q0[1]:.3f}-.30*max(c,0))*(1-n)+.10*n', 0, c='cuoi', n='nham_mat'); s.dk(e, 'rotation_euler', f'{-sg}*(.10*max(-m,0)-.10*max(c,0))*(1-n)', 1, c='cuoi', m='may', n='nham_mat')
        else: s.dk(e, 'rotation_euler', f'-max(.05,{q0[0]:.3f}+.34*max(m,0)-.12*max(-m,0)+.10*max(c,0))*(1-n)+.13*n', 0, m='may', c='cuoi', n='nham_mat'); s.dk(e, 'rotation_euler', f'{-sg}*({q0[2]:.3f}*(1-.8*max(c,0))+.34*max(-m,0)-.85*max(0,min(m+.15,-c)))*(1-.7*n)', 1, m='may', c='cuoi', n='nham_mat')


def _may_ve(s, t, sg, cha, gt):
    """Lông mày vẽ trên trán: nhướng, chau, rủ hai đuôi khi buồn."""
    Q = _manh(s.B, f'may_{t}|Ve_den|')[0]; c = (Q.min(0)+Q.max(0))/2; e = s.rong(f'MAY_{t}', cha, c-gt); s.dat('may_'+t, e, c, f'LONGMAY_{t}'); z = float((c-gt)[2])
    s.dk(e, 'location', f'{z:.4f}+.05*max(m,0)-.03*max(-m,0)', 2, m='may'); s.dk(e, 'location', f'{float((c-gt)[1]):.4f}-.012-.03*abs(m)', 1, m='may'); s.dk(e, 'rotation_euler', f'{sg}*(.10*max(m,0)+.10*max(c,0)+.62*max(0,min(m+.15,-c))-.10*max(-m,0))', 1, m='may', c='cuoi')


def _mat_phang(s, C, t, sg, cha, gt, SONV):
    """Mắt khe phát sáng: mí là tấm vỏ cùng dáng mắt kéo từ trên xuống, mày là khối rời xoay được."""
    B = s.B; k = next(q for q in B if q.startswith(f'mat_{t}|') and q.endswith('|v')); V, F, N, *_ = _manh(B, k[:-1]); c = (V.min(0)+V.max(0))/2; n = N.sum(0); n /= np.linalg.norm(n); s.dat('mat_'+t, cha, gt, f'NHANCAU_{t}')
    P = np.vstack([_manh(B, q[:-1])[0] for q in B if q.startswith(f'nguoi_{t}|') and q.endswith('|v')]); cn = (P.min(0)+P.max(0))/2; e = s.rong(f'NGUOI_{t}', cha, cn-gt); s.dat('nguoi_'+t, e, cn, f'CONNGUOI_{t}'); x0, y0, z0 = cn-gt
    bx, bz = C['liec']; s.dk(e, 'location', f'{z0:.4f}+{bz}*a', 2, a='nhin_z')
    if abs(n[1]) > .7: s.dk(e, 'location', f'{x0:.4f}+{bx}*a', 0, a='nhin_x')
    else: s.dk(e, 'location', f'{y0:.4f}+{bx*sg}*a', 1, a='nhin_x')
    Q = np.vstack([_manh(B, q[:-1])[0] for q in B if q.startswith(f'may_{t}|') and q.endswith('|v')]); cm = (Q.min(0)+Q.max(0))/2; y = s.rong(f'MAY_{t}', cha, cm-gt); s.dat('may_'+t, y, cm, f'LONGMAY_{t}'); truc = 1 if abs(n[1]) > .7 else 0
    s.dk(y, 'location', f'{(cm-gt)[2]:.4f}+{C["may"][0]}*max(m,0)-{C["may"][1]}*max(-m,0)-.02*n', 2, m='may', n='nham_mat'); s.dk(y, 'rotation_euler', f'{sg if truc else -1}*({C["may"][2]}*max(m,0)+{C["may"][2]*.8:.3f}*max(0,min(m,-c)))', truc, m='may', c='cuoi')
    # khung mí: trục dài theo mắt, mép trên là bản lề
    d = V-c; u1 = np.linalg.svd(d-np.outer(d@n, n), full_matrices=False)[2][0]; u1 = u1 if u1[0 if truc else 1] > 0 else -u1; u2 = np.cross(n, u1); u2 = u2 if u2[2] > 0 else -u2; u1 = np.cross(u2, n); R = np.stack([u1, n, u2], 1); X = d@R; ra = C['mi_ra']
    for duoi in (False, True):
        bien_z = X[:, 2].min() if duoi else X[:, 2].max(); h = np.ptp(X[:, 2]); dinh = c+u2*bien_z*1.10; W = X*A(1.08, 1, 1.16)-A(0, 0, bien_z*1.10); W[:, 1] = X[:, 1]*1.0+ra*np.clip(1.25-((X[:, 0]/np.abs(X[:, 0]).max())**2+(X[:, 2]/np.abs(X[:, 2]).max())**2)*.55, .35, 1); ra_ = s.rong(f"{'MIDUOI' if duoi else 'MI'}KHUNG_{t}", cha, dinh-gt); ra_.rotation_euler = Matrix(R.tolist()).to_euler()
        me = _luoi(f"{s.ten}_{'MIDUOI' if duoi else 'MI'}_{t}", W, F, SONV); vat_the(me.name, me, s.col, ra_); s.dk(ra_, 'scale', 'min(1,.001+8*a)' if not duoi else 'min(1,.001+8*max(c,0)*(1-a))', 1, **({'a': 'nham_mat'} if not duoi else {'a': 'nham_mat', 'c': 'cuoi'})); s.dk(ra_, 'scale', '.02+.98*a' if not duoi else 'max(.02,.24*max(c,0)*(1-a))', 2, **({'a': 'nham_mat'} if not duoi else {'a': 'nham_mat', 'c': 'cuoi'}))


def _xong(s, ma, C):
    """Chỗ cưỡi, chỗ gắn mũ, biển, tia chiếu lên vỏ; gọi cuối mỗi xe."""
    _tia(s, C['vo']); s.lo, s.hi = map(tuple, C['hop']); x, y, z = C['yen']; s.cho_ngoi('lai', (x, y, z+.42), z, C['cua'], C.get('qua'), ('can', .26, y-.46, z+.66, (0, y-.46, z+.62), 90, 0.), tran=None, mat=z+1.15, truoc=y-.52)
    yen_nguoi(s, (x, y, z)); s.ghe((x, y, z+.02), .55); y_, z_ = C['can']; s.can_P = np.array([(q, y_, z_) for q in np.linspace(-.6, .6, 41)]); s.mz, s.mW, s.mH = C['ria']; s.xong(); s.goc['may'], s.goc['cuoi'] = C.get('net', (0., 0.)); s.goc['nguoi_cuoi'] = 1; return s


def yen_nguoi(s, p):
    """Yên và tay nắm cỡ người, chỉ hiện khi có người cưỡi (len_xe.py). Xe to nhỏ thế nào yên vẫn vừa người."""
    G = Gom(); da, cr = s.M('yen', mau=(.10, .025, .018), nham=.45, phu_bong=.4), s.M('crom')
    G.them(hop((.25, .27, .075), .06, (0, .02, .345)), da); G.them(hop((.23, .06, .16), .05, (0, .29, .50)), da); G.them(hop((.16, .18, .15), .03, (0, .02, .14)), s.M('thep')); G.them(hop((.30, .52, .03), .02, (0, -.10, .012)), s.M('thep'))
    for x in (-.17, .17): G.them(ong(cong([(x, -.46, 0), (x, -.47, .35), (x, -.46, .655)], 8), .020), cr)
    G.them(ong([(-.33, -.46, .66), (.33, -.46, .66)], .018), cr)
    for x in (-.28, .28): G.them(ong([(x-.055, -.46, .66), (x+.055, -.46, .66)], .027), s.M('nhua'))
    o = G.xong(f'{s.ten}_YEN', s.col, s.than); o.location = A(*p)-A(0, 0, s.tam); o['co_nguoi'] = 1; o.hide_render = True; return o


def _tia(s, ds):
    """Chiếu điểm lên lưới thật, để mũ, cờ, biển số đặt đúng chỗ."""
    from mathutils.bvhtree import BVHTree
    V, F, n = [], [], 0
    for bo, k in ds: v, f, *_ = _manh(s.B, f'{bo}|{k}|'); V.append(v); F.append(f+n); n += len(v)
    cay = BVHTree.FromPolygons(np.vstack(V).tolist(), np.vstack(F).tolist())
    def chieu(a, b, dat, huong, ra, truc, sg):
        a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float)); P = []
        for p, q in zip(a.ravel(), b.ravel()): o = dat(p, q); h = cay.ray_cast(Vector(o), Vector(huong))[0]; P.append(tuple(h) if h else tuple(0 if i == truc else w for i, w in enumerate(o)))
        P = np.array(P); P[:, truc] += sg*ra; return P.reshape(*a.shape, 3)
    s.truoc = lambda x, z, ra=0.: chieu(x, z, lambda p, q: (p, -9., q), (0, 1, 0), ra, 1, -1); s.tren = lambda x, y, ra=0.: chieu(x, y, lambda p, q: (p, q, 12.), (0, 0, -1), ra, 2, 1); s.hong_ = lambda y, z, ra=0.: chieu(y, z, lambda p, q: (9., p, q), (-1, 0, 0), ra, 0, 1)


def phong_to(goc, k):
    """Phóng cả chiếc xe lên k lần: lưới, chỗ khớp, chỗ cưỡi, bề lăn của bánh. Vật cỡ người (yên) chỉ dời chỗ."""
    k = float(k); xong = set(); bo = {o for q in goc.children_recursive if 'khung_co' in q for o in q.children_recursive}
    for o in goc.children_recursive:
        if o in bo: continue
        o.location = o.location*k
        if 'khung_co' in o: o.scale = o.scale*k
        for f in (o.animation_data.drivers if o.animation_data else ()):
            if f.data_path == 'location': f.driver.expression = f'({f.driver.expression})*{k:.4f}'
            elif any(v.targets[0].data_path == '["quang_duong"]' for v in f.driver.variables): f.driver.expression = f'({f.driver.expression})/{k:.4f}'
        if 'tam' in o: o['tam'] = float(o['tam'])*k
        if o.type == 'MESH' and 'co_nguoi' not in o and o.data not in xong:
            xong.add(o.data); ds = [o.data.vertices, *([kb.data for kb in o.data.shape_keys.key_blocks] if o.data.shape_keys else [])]
            for d in ds: a = np.empty(len(d)*3, 'f4'); d.foreach_get('co', a); d.foreach_set('co', a*k)
            o.data.update()
    cho = json.loads(goc.get('cho_ngoi', '{}'))
    for c in cho.values():      # ghế dời theo vỏ xe, còn tầm tay, tầm chân giữ nguyên cỡ người
        g = A(*c['ngoi']); san = float(c['san']); moi = A(g[0]*k, g[1]*k, san*k+g[2]-san); d = moi-g; c['ngoi'] = moi.tolist(); c['san'] = san*k; c['cua'] = [c['cua'][0]*k+math.copysign(.45*abs(1-k), c['cua'][0]), c['cua'][1]*k]
        if c.get('qua'): c['qua'] = [v*k for v in c['qua']]
        if c.get('tay'): t = c['tay']; c['tay'] = [t[0], t[1]+d[0], t[2]+d[1], t[3]+d[2], [t[4][0]+d[0], t[4][1]+d[1], t[4][2]+d[2]], *t[5:]]
        for a, i in (('mat', 2), ('truoc', 1), ('tran', 2)):
            if c.get(a) is not None: c[a] = c[a]+d[i]
    if cho: goc['cho_ngoi'] = json.dumps(cho)
    goc['co_xe'] = float(goc.get('co_xe', 1.))*k; bpy.context.view_layer.update(); return goc


def son_lai(goc, moi, cu):
    """Đổi màu thân theo lời kể: phần sơn của từng đỉnh ghi sẵn nên vết gỉ, bụi, mảng màu khác giữ nguyên."""
    for o in goc.children_recursive:
        if o.type != 'MESH' or 'Phan_son' not in o.data.attributes: continue
        o.data = o.data.copy(); w = np.empty(len(o.data.vertices), 'f4'); o.data.attributes['Phan_son'].data.foreach_get('value', w); a = o.data.color_attributes['Mau'].data; c = np.empty(len(a)*4, 'f4'); a.foreach_get('color', c); c = c.reshape(-1, 4); c[:, :3] = np.clip(c[:, :3]+w[:, None]*(np.asarray(moi)-np.asarray(cu)), 0, 1); a.foreach_set('color', c.ravel())


# ───────────────────────── từng xe ─────────────────────────
def quai_buyt(col):
    C = dict(tam=1.9, ham='.22*a+.03*max(b,0)', ha=.5, mat='phang', liec=(.09, .05), mi_ra=.075, may=(.14, .05, .30), vo=(('than', 'Son'), ('than', 'Toi_gi')), hop=((-2.9, -4.2, .9), (2.9, 4.85, 6.0)), yen=(0, -1.66, 5.83), cua=(3.45, -.35), qua=(2.15, -1.0, 4.9), can=(-5.12, 2.12), ria=(3.30, .80, .30),
        nut=dict(cua=(0., 0., 1e4, 'lưỡi cưa đã quay mấy vòng; để trống thì tự quay chậm')))
    s = _dung('quai_buyt', 'buyt', col, C); B = s.B; T0 = A(0, 0, s.tam); cua = None
    for t, k, sg in (('T', 'P', 1), ('P', 'T', -1)):      # lưỡi cưa quay quanh trục của tay máy
        M = Matrix(B['mt|Cua_'+k].tolist()); e = s.rong(f'CUA_{t}', s.than, A(*M.to_translation())-T0); e.rotation_euler = M.to_euler(); q = s.rong(f'CUA_QUAY_{t}', e); s.dk(q, 'rotation_euler', f'{2*pi:.5f}*a', 0, a='cua')
        if cua is None: cua = s.dat('cua', q, (0, 0, 0), 'LUOICUA')
        else: [vat_the(f'{o.name}_{t}', o.data, s.col, q, xoay=(0, 0, pi)) for o in cua]
    return _xong(s, 'quai_buyt', C)


def quai_ham_doc(col):
    C = dict(ten='quai_hdoc', tam=1.3, ham='.0873+.175*a', hamtren='-.3316-.349*a-.03*max(b,0)', ha=.35, mat='phang', liec=(.07, .025), mi_ra=.095, may=(.07, .03, .22), vo=(('than', 'Son'),), hop=((-1.35, -2.7, 1.1), (1.35, 2.5, 4.2)), yen=(0, .47, 4.12), cua=(2.75, .05), qua=(1.55, .28, 3.45), can=(-3.45, 1.66), ria=(2.75, .70, .30), net=(-.1, .2))
    return _xong(_dung('quai_ham_doc', 'ham_doc', col, C), 'quai_ham_doc', C)


def quai_cop(col):
    C = dict(tam=2.0, ham='.19*a', ha=.15, mat='cau', mi=(.34, .34, .16), vo=(('than', 'Son'),), hop=((-1.1, -2.3, 1.9), (1.1, 2.6, 4.7)), yen=(0, -.06, 4.66), cua=(3.35, 0.), qua=(1.95, -.03, 3.9), can=(-2.42, 2.74), ria=(3.17, .62, .22), net=(-.1, .1))
    return _xong(_dung('quai_cop', 'cop', col, C), 'quai_cop', C)


def quai_bac_do(col):
    C = dict(tam=1.1, ham='.26*a', ha=.25, mat='cau', mi=(.66, .58, .16), mau_mi=(.50, .44, .38), vo=(('than', 'Son'),), hop=((-1.05, -2.5, .9), (1.05, 2.5, 3.8)), yen=(0, .30, 3.72), cua=(2.28, .0), qua=(1.6, .15, 3.15), can=(-2.66, 1.9), ria=(2.20, .58, .16), net=(0., .1))
    return _xong(_dung('quai_bac_do', 'bac_do', col, C), 'quai_bac_do', C)


XE = {'quai_buyt': (quai_buyt, 'Buýt Ác Mộng', 11.5, 'xe buýt quái vật khổng lồ, hai tay cưa, cười khùng khục'), 'quai_ham_doc': (quai_ham_doc, 'Hàm Độc', 7.8, 'quái vật hàm há khổng lồ, háu ăn, rít lên'),
      'quai_cop': (quai_cop, 'Võ Sĩ Cọp', 8.4, 'xe cẩu quái vật sọc cọp, lì lợm, thật thà'), 'quai_bac_do': (quai_bac_do, 'Bác Đỏ', 7.3, 'bán tải già khổng lồ, gắt gỏng mà tốt bụng')}
KIEU = {'quai_buyt': dict(vl={}, lop={}, vien={}, mu=(-1.72, None, .60), noc=(1.5, 5.3, .7, .8), co=(.80, 4.1), tai=(.86, -1.72), bien=(.40, .12)), 'quai_ham_doc': dict(vl={}, lop={}, vien={}, mu=(.42, None, .40), noc=(1.9, 2.9, .34, .3), co=(.30, 1.6), tai=(.48, .42), bien=(.24, .07)),
        'quai_cop': dict(vl={}, lop={}, vien={}, mu=(-.10, None, .46), noc=(1.5, 3.45, .5, .4), co=(.72, 2.2), tai=(.60, .10), bien=(.26, .08)), 'quai_bac_do': dict(vl={}, lop={}, vien={}, mu=(.10, None, .50), noc=(1.5, 3.0, .5, .4), co=(.72, .55), tai=(.66, .10), bien=(.26, .08))}
