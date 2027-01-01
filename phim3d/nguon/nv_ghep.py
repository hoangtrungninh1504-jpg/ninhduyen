"""Ghép nhân vật và động tác theo hợp đồng (DOT_2.md) vào bộ xương chung.

    g = Ghep(con_vat.dung('...', cot), 'ma')      # g.X bộ xương, g.ox Armature, g.luoi các lưới da, g.mat gốc đầu mang nút mặt
    dt = kenh_tu_dt(g.X, dong_tac.lay('đi vui', ...))       # góc khớp -> kênh tư thế, đặt được vào Lop, trộn được với mọi lớp khác
"""
import math, re
import numpy as np
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from xuong import *
NGON_TEN = (('ngon_cai', 0), ('ngon_tro', 1), ('ngon_giua', 2), ('ngon_nhan', 3), ('ngon_ut', 4))
CHA = {'lung': 'hong', 'nguc': 'lung', 'co': 'nguc', 'dau': 'co', **{f'{a}_{t}': (f'{b}_{t}' if b not in ('nguc', 'hong') else b) for t in 'TP' for a, b in (('vai', 'nguc'), ('khuyu', 'vai'), ('co_tay', 'khuyu'), ('ban_tay', 'co_tay'), ('hang', 'hong'), ('goi', 'hang'), ('co_chan', 'goi'), ('mui_chan', 'co_chan'))},
       **{f'{n}_{t}_{i}': (f'ban_tay_{t}' if i == 1 else f'{n}_{t}_1') for t in 'TP' for n, _ in NGON_TEN for i in (1, 2)}, 'duoi_1': 'hong', **{f'duoi_{i}': f'duoi_{i-1}' for i in range(2, 9)}, 'tai_T': 'dau', 'tai_P': 'dau', **{f'canh_{t}_{i}': ('nguc' if i == 1 else f'canh_{t}_1') for t in 'TP' for i in (1, 2)}, 'vay_T': 'nguc', 'vay_P': 'nguc'}


def _dinh(o, M=None):
    a = np.empty(len(o.data.vertices)*3, 'f'); o.data.vertices.foreach_get('co', a); M = np.array(M if M is not None else o.matrix_world); return a.reshape(-1, 3).astype(float)@M[:3, :3].T+M[:3, 3]


class Ghep:
    def __init__(s, r, ma):
        s.r, s.ma = r, ma; bpy.context.view_layer.update(); khop = {k: A(tuple(v), float) for k, v in r['khop'].items()}; cha = {k: v for k, v in CHA.items() if k in khop}; cha.update({k: v for k, v in (r.get('cha') or {}).items() if k in khop}); cha['hong'] = None
        for k in khop:      # khớp cha không có thì leo lên khớp ông
            c = cha.get(k, 'hong' if k != 'hong' else None)
            while c is not None and c not in khop: c = CHA.get(c)
            cha[k] = c
        thu_tu = []; con = sorted(khop, key=lambda k: list(khop).index(k))
        while con:
            sau = [k for k in con if cha[k] is None or cha[k] in thu_tu]
            if not sau: raise ValueError(f'khớp nối vòng: {con[:4]}')
            thu_tu += sau; con = [k for k in con if k not in sau]
        s.da = [(o, w) for o, w in r['da']]; s.cung = [(o, k if k in khop else 'dau') for o, k in r['cung']]; s.mat = r['mat']
        if not any(o == s.mat for o, _ in s.cung):
            q, co = s.mat.parent, [o for o, _ in s.cung]
            while q is not None and q not in co: q = q.parent
            if q is None: s.cung.append((s.mat, 'dau'))
        s.V = [_dinh(o) for o, _ in s.da]
        s.loai = r.get('loai') or r.get('loai_than') or ('bon_chan' if 'vai_T' in khop and khop['vai_T'][1] < khop['hong'][1]-.6*khop['hong'][2] else 'hai_chan')
        if s.loai not in ('bon_chan', 'ca', 'ran'): s.loai = 'bon_chan' if s.loai in ('bo_sat', 'ech') else 'hai_chan'
        s._xuong(khop, cha, thu_tu)

    def _xuong(s, kh, cha, tt):
        X = s.X = Xuong(); X.kieu = 'bon_chan' if s.loai == 'bon_chan' and 'co_tay_T' in kh else 'hai_chan'; X.do = {}; X.hop_dong = True; con = {}
        for k in tt: con.setdefault(cha[k], []).append(k)
        for k in tt:
            ds = [q for q in con.get(k, ()) if not q.startswith(('phu_', 'ngon_', 'canh_', 'vay_', 'tai_'))] or con.get(k, ()); e = {'hong': 'lung', 'nguc': 'co', 'ban_tay_T': 'ngon_giua_T_1', 'ban_tay_P': 'ngon_giua_P_1'}.get(k); e = e if e in kh else ds[0] if ds else None
            v = kh[e]-kh[k] if e else (kh[k]-kh[cha[k]])*(.9 if k[-1] == '2' or k[:3] in ('duo', 'phu') else .6) if cha[k] else A((0, 0, .1)); 
            if k == 'dau': v = A((0, 0, .2))
            if np.linalg.norm(v) < 1e-3: v = A((0, -.02, 0))
            X.them(k, cha[k], kh[k], kh[k]+v, .03)
        co = lambda *ds: [X.so(k) for k in ds if k in kh]; X.vai_tro = dict(hong=X.so('hong'), lung=co('lung'), nguc=(co('nguc') or co('lung') or [0])[0], co=co('co'), dau=(co('dau') or co('nguc') or [0])[0])
        if X.vai_tro['nguc'] in X.vai_tro['lung']: X.vai_tro['lung'] = []
        X.he_nguc = np.stack([TRAI, -LEN, TRUOC], 1) if X.kieu == 'bon_chan' else np.stack([TRAI, TRUOC, LEN], 1); X.long0 = {t: A((0, 0, -1.)) for t in 'TP'}
        def gap(a, b, c, mac): d = chuan(c-a); v = (b-a)-d*((b-a)@d); l = np.linalg.norm(v); v = A((0, v[1], v[2])); return v/np.linalg.norm(v) if l > .035*np.linalg.norm(c-a) and np.linalg.norm(v) > 1e-6 else A(mac, float)
        for t, sg in BEN.items():
            for ds, chan in (((f'hang_{t}', f'goi_{t}', f'co_chan_{t}', f'mui_chan_{t}'), True), ((f'vai_{t}', f'khuyu_{t}', f'co_tay_{t}', f'ban_tay_{t}'), False)):
                if not all(k in kh for k in ds[:3]): continue
                a, b, c = (kh[k] for k in ds[:3]); goc = X.so(cha[ds[0]]); i = co(*ds); la_chan = chan or X.kieu == 'bon_chan'; ten = ('chan_' if chan else 'truoc_' if la_chan else 'tay_')+t
                q = X.chi[ten] = Chi(ten, 'chan' if la_chan else 'tay', sg, goc, i[0], i[1], i[2], be=gap(a, b, c, (0, -1, 0) if chan else (0, 1, 0)), mui=i[3] if len(i) > 3 else None)
                if la_chan:
                    m = kh[ds[3]] if ds[3] in kh else c+A((0, -.6*c[2]-.02, 0)); f = max(np.linalg.norm((m-c)[:2]), .03); X.do.setdefault('ban_chan', f*2.); q.mui_diem, q.got_diem = (m[0], m[1], 0.), (c[0], c[1]+.45*f, 0.)
                    if q.mui is not None: X.cuoi[q.mui] = m+A((0, -.6*f, 0))
                elif len(i) > 3: X.cuoi[i[2]] = kh[ds[3]]
                if not la_chan or X.kieu == 'bon_chan': bt = np.linalg.norm((kh[ds[3]] if ds[3] in kh else c)-c); X.do['ban_tay'] = max(X.do.get('ban_tay', 0), 2.1*bt, .05*np.linalg.norm(c-a)*4)
                if not la_chan:
                    q.so_ngon, q.lech_ngon = [], []
                    for n, j in NGON_TEN:
                        k1, k2 = f'{n}_{t}_1', f'{n}_{t}_2'
                        if k1 in kh: q.ngon.append(co(k1, k2)); q.so_ngon.append(j); q.lech_ngon.append(sg*{0: .3, 1: .16, 2: 0., 3: -.09, 4: -.18}[j])
        from types import SimpleNamespace; X.chan_them = [SimpleNamespace(ten=n, loai='chan', tren=X.so(a), duoi=X.so(b), ban=X.so(c), goc=X.so(cha[a]), lech=float(l)) for n, (a, b, c, l) in (s.r.get('chan_them') or {}).items()]      # chân thứ 5 tới 8: dien_vien._chan_them giải sau cùng
        # bán kính phần thịt quanh từng xương, đo từ da thật
        X.xong()
        if not any(c.loai == 'chan' for c in X.chi.values()): X.L = max(.1, float(X.D[0][2]))
        X.L *= float(s.r.get('sai_chan') or 1)
        X.do.setdefault('ban_tay', .1); X.do.setdefault('ban_chan', .1); X.do['vai_x'] = abs(kh['vai_T'][0]) if 'vai_T' in kh else .1; X.do['tay'] = X.chi['tay_T'].dai if 'tay_T' in X.chi else .3
        for (o, w), V in zip(s.da, s.V):
            for k, u in w.items():
                if k not in kh: continue
                g = np.asarray(u) > .6; i = X.so(k)
                if g.sum() < 8: continue
                a, b = X.D[i], X.C[i]; l, _ = cach_(V[g], a, b); X.r[i] = max(X.r[i], float(np.percentile(l, 60))) if k in ('hong', 'lung', 'nguc') else float(np.median(l))
        # đầu
        i = X.vai_tro['dau']; Q = [V[np.asarray(w.get('dau', np.zeros(len(V)))) > .7] for (o, w), V in zip(s.da, s.V)]; s.dau_vat = [q for o, k in s.cung if k == 'dau' for q in [o, *o.children_recursive] if q.type == 'MESH' and len(q.data.vertices)]; Qm = [_dinh(o) for o in s.dau_vat]; Q = [q for q in Q+Qm if len(q)]
        P = np.concatenate(Q) if Q else X.D[i]+np.random.RandomState(0).normal(size=(20, 3))*.1; lo, hi = np.percentile(P, 3, 0), np.percentile(P, 97, 0); X.tam_dau = A((0, (lo[1]+hi[1])/2, (lo[2]+hi[2])/2)); X.co_mat = max(.03, min((hi[0]-lo[0])/2, (hi[2]-lo[2])/2*1.15)); c = X.co_mat; s.hop_dau = lo, hi
        m = [(o, _dinh(o)) for o in s.dau_vat if re.search(r'(^|_)(mat|nhancau|NHANCAU|hocden|tron|nhan)[_]?[TP]\b|_mat_[TP]|_NHANCAU_', o.name)]; m = [(A((abs(v.mean(0)[0]), *v.mean(0)[1:])), np.ptp(v, axis=0).max()/2) for _, v in m if abs(v.mean(0)[0]) > .12*c and np.ptp(v, axis=0).max() < 1.6*c]
        if m: k = max(m, key=lambda q: q[1]); tam, r = k
        else: tam, r = X.tam_dau+A((.42*c, -.75*c, .12*c)), .3*c
        X.mat = dict(c=tam, r=r); X.mieng_z = tam[2]-.62*c
        X.r[i] = c*.95; ch = {}
        for k in tt:      # tóc, váy, đuôi, tai: mềm
            g = re.match(r'(phu_\w+?|duoi|tai_[TP])_?(\d+)?$', k)
            if g and not re.search(r'banh|canh_quat|chan|tay|vai|khuyu', k): ch.setdefault(g[1], []).append(X.so(k))
        for t, ds in ch.items():
            c0 = [ds[0]]
            for i in ds[1:]:
                if X.cha[i] == c0[-1]: c0.append(i)
            X.chuoi[t] = c0

    def _len(s, ma, col, goc):
        """Dựng Armature và gắn da, vật cứng."""
        X = s.X; d = bpy.data.armatures.new(ma+'_xuong'); ox = s.ox = bpy.data.objects.new(ma+'_xuong', d); col.objects.link(ox); vl = bpy.context.view_layer; cu = vl.objects.active; vl.objects.active = ox
        with bpy.context.temp_override(active_object=ox, object=ox): bpy.ops.object.mode_set(mode='EDIT')
        for i in range(X.n):
            b = d.edit_bones.new(X.ten[i]); b.head, b.tail = X.D[i], X.C[i]
            if X.cha[i] >= 0: b.parent = d.edit_bones[X.cha[i]]
        ten = {}
        for i, b in enumerate(list(d.edit_bones)): ten[X.ten[i]] = b.name
        with bpy.context.temp_override(active_object=ox, object=ox): bpy.ops.object.mode_set(mode='OBJECT')      # cảnh tạm (kho_nv.canh_rieng) không gắn với cửa sổ nên phải chỉ rõ vật đang sửa
        vl.objects.active = cu; ox.hide_render = True; ox.parent = goc; s.luoi = []
        for o, w in s.da:
            M = o.matrix_world.copy(); o.parent = goc; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = M; o.vertex_groups.clear(); ds = [k for k in w if k in X.ten]; n = len(o.data.vertices); W = np.stack([np.asarray(w[k], float) for k in ds], 1); j = np.argsort(-W, 1)[:, :4]; Q = np.zeros_like(W); np.put_along_axis(Q, j, np.take_along_axis(W, j, 1), 1); Q /= np.maximum(Q.sum(1, keepdims=True), 1e-9)
            for c, k in enumerate(ds):
                g = o.vertex_groups.new(name=ten[k]); r = np.round(Q[:, c], 3)
                for q in np.unique(r[r > 0]): g.add(np.nonzero(r == q)[0].tolist(), float(q), 'REPLACE')
            md = o.modifiers.new('Xuong', 'ARMATURE'); md.object = ox; md.use_deform_preserve_volume = False; s.luoi.append(o)
        vl.update(); ds = [o for o, _ in s.cung]
        for o, k in s.cung:
            q = o.parent; theo = False
            while q: theo |= q in ds; q = q.parent
            if theo: continue      # đã là con của một món khác
            B = ox.data.bones[ten[k]]; M = o.matrix_world.copy(); o.parent = ox; o.parent_type = 'BONE'; o.parent_bone = ten[k]; o.matrix_parent_inverse = (Matrix(B.matrix_local) @ Matrix.Translation((0, B.length, 0))).inverted(); o.matrix_basis = M

    def bvh(s):
        V, T, n = [], [], 0
        for o, v in [*zip([o for o, _ in s.da], s.V), *((o, _dinh(o)) for o in s.dau_vat if len(o.data.polygons) > 60)]: V += v.tolist(); T += [[i+n for i in p.vertices] for p in o.data.polygons]; n += len(v)
        return BVHTree.FromPolygons(V, T)


def cach_(p, a, b):
    d = b-a; t = np.clip(((p-a)@d)/max(d@d, 1e-9), 0, 1); q = a+t[:, None]*d; return np.linalg.norm(p-q, axis=1), q


def moc_da(g):
    """Mốc để tay chạm, dò bằng tia trên da thật."""
    X = g.X; cay = g.bvh(); v, d = X.vai_tro, X.D; R = {}; co = X.co_mat; m = X.mat['c']; D = X.tam_dau; zm = X.mieng_z; bon = X.kieu == 'bon_chan'; h0, n0 = d[v['hong']], d[v['nguc']]; vz = max(d[X.chi['tay_T'].tren][2] if 'tay_T' in X.chi else n0[2], h0[2]+.02); T = vz-h0[2]
    def do(ten, i, tu, huong, doi_=True):
        h = chuan(A(huong, float)); tu = A(tu, float); q = cay.ray_cast(Vector(tu+h*1.5*max(co*2, T)), Vector(-h), 3*max(co*2, T)); p = A(q[0]) if q[0] is not None else tu+h*X.r[i]
        for t, sg in (BEN.items() if doi_ else (('', 1),)): R[ten+('_'+t if t else '')] = (i, p*(sg, 1, 1) if t else p, h*(sg, 1, 1) if t else h)
    e = v['dau']; y = D[1]
    for ten, tu, h in (('ma', (.30*co, y, zm+.12*co), (.8, -.62, -.05)), ('tai', (0, y, m[2]-.1*co), (1, .02, 0)), ('thai_duong', (0, y, m[2]+.35*co), (1, -.35, .15)), ('sau_dau', (.2*co, y, m[2]), (.35, 1, .1)), ('dinh_dau', (.25*co, y, D[2]), (.25, 0, 1)), ('cam', (0, y, zm-.4*co), (.12, -1, -.45)), ('mieng', (.1*co, y, zm), (.1, -1, 0)), ('mat', (m[0], y, m[2]), (.12, -1, 0)), ('tran', (.15*co, y, m[2]+.5*co), (.1, -1, .2))): do(ten, e, tu, h)
    if bon:
        for ten, i, tu, h in (('hong', 'hong', h0, (1, 0, -.1)), ('bung', 'hong', (h0+n0)/2, (.1, 0, -1)), ('nguc', 'nguc', n0, (.2, -.3, -1)), ('tim', 'nguc', n0, (.35, -.3, -1)), ('vai', 'nguc', n0, (.8, -.3, .3)), ('mong', 'hong', h0, (.2, 1, .2)), ('lung', 'nguc', (h0+n0)/2, (.1, 0, 1))): do(ten, v[i], tu, h)
    else:
        for ten, i, tu, h in (('hong', 'hong', (0, 0, h0[2]+.2*T), (1, -.12, 0)), ('bung', 'hong', (.1*T, 0, h0[2]+.38*T), (.05, -1, 0)), ('nguc', 'nguc', (.12*T, 0, vz-.18*T), (0, -1, 0)), ('tim', 'nguc', (.22*T, 0, vz-.2*T), (0, -1, 0)), ('vai', 'nguc', (X.do['vai_x']*.85, 0, vz-.03*T), (.3, -.1, 1)), ('mong', 'hong', (.12*T, 0, h0[2]+.05*T), (.25, 1, 0)), ('lung', 'nguc', (.08*T, 0, vz-.3*T), (0, 1, 0))): do(ten, v[i], tu, h)
    for t in 'TP':
        c = X.chi.get('chan_'+t)
        if c: R['goi_'+t] = (c.duoi, d[c.duoi]+TRUOC*X.r[c.duoi], TRUOC); R['dui_'+t] = (c.tren, (d[c.tren]+d[c.duoi])/2+TRUOC*X.r[c.tren], TRUOC)
        else: R['goi_'+t] = R['dui_'+t] = R['bung_'+t]
        c = X.chi.get('tay_'+t) or X.chi.get('truoc_'+t)
        if c: R['khuyu_tay_'+t] = (c.duoi, d[c.duoi]+TRUOC*X.r[c.duoi], TRUOC)
    X.moc = R; return R


# ───────────────────────── động tác theo hợp đồng -> kênh ─────────────────────────
def goc_cnx(M):
    """Ma trận -> (cúi, nghiêng, xoay) độ, liền mạch."""
    M = np.asarray(M, float); y = np.arcsin(np.clip(-M[:, 2, 0], -1, 1)); x = np.arctan2(M[:, 2, 1], M[:, 2, 2]); z = np.arctan2(M[:, 1, 0], M[:, 0, 0]); a = np.stack([x, y, z], 1); b = np.stack([x+math.pi, math.pi-y, z+math.pi], 1); ra = np.empty_like(a); t = np.zeros(3)
    for i in range(len(a)): ra[i] = t = min((q-2*math.pi*np.round((q-t)/(2*math.pi)) for q in (a[i], b[i])), key=lambda q: abs(q-t).sum())
    return np.degrees(ra)


class KenhDT:
    """Động tác dày mốc đã đổi sang kênh, có duong, mocs, lay như dong_tac_chay.DongTac."""
    kieu, truot, can, mem, nhom, bay_san = 'muot', False, False, 0., '', True
    def __init__(s, dt, b, K): s.dt, s.b, s.duong, s.mocs, s.kieu_moc = dt, b, K, {}, []; s.ten = s.ta = dt['ten']; s.bpm, s.lap, s.nhip = float(dt['bpm']), bool(dt['lap']), float(dt['dai']); s.di = tuple(dt.get('di') or (0, 0, 0)); s.nut = dt.get('nut') or {}; s.mat = ()
    def lay(s, k, x, thay=None): x = np.asarray(x, float); x = np.mod(x, s.nhip) if s.lap else np.clip(x, 0, s.nhip); V = s.duong[k]; return np.stack([np.interp(x, s.b, V[:, i]) for i in range(V.shape[1])], 1)


def day_moc(dt, buoc=24):
    """Các mốc -> (nhịp dày, {khớp: ma trận (n, 3, 3)}, hông (n, 3)); nối bằng quaternion."""
    moc = sorted(dt['moc'], key=lambda m: m[0]); b0 = A([m[0] for m in moc], float); ten = list(dict.fromkeys(k for m in moc for k in m[1])); dai = float(dt['dai']); n = max(2, int(math.ceil(dai*60/dt['bpm']*buoc))+1); b = np.unique(np.r_[np.linspace(0, dai, n), b0[(b0 >= 0) & (b0 <= dai)]]); ho = A([m[2] if len(m) > 2 and m[2] is not None else (0, 0, 0) for m in moc], float); H = np.stack([np.interp(b, b0, ho[:, i]) for i in range(3)], 1); G = {}
    for k in ten:
        i = [j for j, m in enumerate(moc) if k in m[1]]; g = A([moc[j][1][k] for j in i], float); t = b0[i]
        if abs(g).max() < 1e-6: continue
        q = quat(cnx(g)); q = q if len(q) > 1 else np.repeat(q, 2, 0); t = t if len(t) > 1 else A((t[0], t[0]+1)); j = np.clip(np.searchsorted(t, b, 'right')-1, 0, len(t)-2); u = np.clip((b-t[j])/np.maximum(t[j+1]-t[j], 1e-9), 0, 1); G[k] = tron_xoay(tu_quat(q[j]), tu_quat(q[j+1]), u)
    return b, G, H


def kenh_tu_dt(X, dt, he_so=None):
    """Góc khớp (hợp đồng DOT_2.md) -> KenhDT cho đúng thân X. Khớp nhân vật không có thì bỏ qua."""
    b, G, H = day_moc(dt); n = len(b); I = np.broadcast_to(np.eye(3), (n, 3, 3)); R = Dang(X, n); v = X.vai_tro; co = {k: i for i, k in enumerate(X.ten)}
    for i, k in enumerate(X.ten):
        g = G.get(k, I)
        if he_so and k in he_so: g = tron_xoay(I, g, np.full(n, float(he_so[k])))
        if X.cha[i] < 0: R.G[:, i] = g; R.P[:, i] = X.D[i]+H*X.L
        else: R.dat(i, R.G[:, X.cha[i]]@g)
    Gh, Gn, Gd = R.G[:, v['hong']], R.G[:, v['nguc']], R.G[:, v['dau']]; K = {'hong': H*(1, -1, 1), 'hong_x': goc_cnx(Gh), 'lung': goc_cnx(T_(Gh)@Gn), 'dau': goc_cnx(T_(Gn)@Gd), 'giu_dau': np.zeros((n, 1)), 'dung': np.zeros((n, 1)), 'vai': np.zeros((n, 2)), 'bay': np.zeros((n, 1)), 'gian': np.zeros((n, 1))}; N = Gn@X.he_nguc[None]; da = {v['hong'], *v['lung'], v['nguc'], *v['co'], v['dau']}
    if len(v['lung'])+1 > 1 and any(k in G for k in ('lung', 'nguc')): K['@chia'] = np.zeros((n, 1))
    for c in X.chi.values():
        da |= {c.mui}-{None}; t = c.ten[-1]; a, m, e = R.P[:, c.tren], R.P[:, c.duoi], R.P[:, c.ban]; da |= {c.tren, c.duoi, c.ban, *(q for f in c.ngon for q in f)}
        if c.loai == 'chan':
            sau = c.ten.startswith('chan'); xoay = R.G[:, c.ban]; g = goc_cnx(xoay); yaw = np.arctan2(xoay[:, 0, 1]*0+(xoay@(-TRUOC))[:, 0]*-1, (xoay@(-TRUOC))[:, 1]); pit = np.degrees(np.arcsin(np.clip(-(xoay@TRUOC)[:, 2], -1, 1))); san = A((X.D[c.ban][0], X.D[c.ban][1], 0.)); mui, got = A(c.mui_diem)-san, A(c.got_diem)-san; tua = np.where(pit[:, None] > 0, mui, got); Z = quanh(LEN, yaw); P = e-nhan(Z, tua+nhan(quanh(TRAI, np.radians(pit)), X.D[c.ban]-san-tua)); d = (P-san)/X.L
            K[('chan_' if sau else 'truoc_')+t] = np.stack([c.ben*d[:, 0], -d[:, 1], d[:, 2]], 1); K[('ban_' if sau else 'ban_truoc_')+t] = np.stack([pit, c.ben*np.degrees(np.unwrap(yaw))], 1)
            if sau:      # gối lệch so với chỗ mặc định
                Zf = nhan(Z, np.broadcast_to(c.be, (n, 3))); be = huong_goi(Zf, Gh, c.be, chuan(e-a)); K['goi_'+t] = _lech_goc(e-a, m-a, be, -c.ben, K, 'goi')
        else:
            w = nhan(T_(N), e-a)/(c.dai*.995); K['tay_'+t] = w*(c.ben, 1, 1); be = nhan(N, np.broadcast_to(A((c.ben*.42, -.62, -.62)), (n, 3))); K['khuyu_'+t] = _lech_goc(e-a, m-a, be, c.ben*-1, K, 'khuyu'); Gb = R.G[:, c.ban]; K['long_'+t] = nhan(T_(N), nhan(Gb, X.long0[t]))*(c.ben, 1, 1); fd = nhan(Gb, X.C[c.ban]-X.D[c.ban]); K['huong_'+t] = nhan(T_(N), chuan(fd))*(c.ben, 1, 1)
            K['gap_'+t] = np.zeros((n, 2)); g = {}
            for ds, j in zip(c.ngon, c.so_ngon):
                if not any(X.ten[i] in G for i in ds): continue      # động tác không tả ngón này (áp út): theo ngón bên cạnh
                q = np.stack([np.degrees(np.arccos(np.clip((np.einsum('nii->n', G.get(X.ten[i], I))-1)/2, -1, 1))) for i in ds], 1); g[j] = np.clip(q.max(1)/82, 0, 1.1)
            f = lambda j: g.get(j, g.get(2, g.get(1, np.full(n, .2)))); K['ngon_'+t] = np.stack([f(0)*1.3, f(1), f(2), g.get(3, (f(2)+f(4))/2), f(4), np.clip(1-np.max([f(1), f(2), f(4)], 0)*4, 0, 1)*.35], 1)
            if dt.get('cu_chi'):      # dáng tay riêng (OK, tim, chữ V...): kênh ngón chỉ có cuộn và xoè, phần còn lại ghi thêm theo từng đốt
                for ds, L0 in zip(c.ngon, ngon_rieng(X, c, K['ngon_'+t])):
                    for i, l0 in zip(ds, L0): K['@'+X.ten[i]] = goc_cnx(T_(l0)@G.get(X.ten[i], I))
    for k, i in co.items():
        if i not in da and k in G: K['@'+k] = goc_cnx(G[k])
    if getattr(X, 'chan_them', ()) and 'cóc' not in dt['ten']:      # nhện, bọ chân xoè ngang: góc chân của thú đứng thẳng làm gãy dáng, nên bàn chân đứng yên, thân nhún theo nhạc, chân trước chỉ nhấc lên
        for c in X.chi.values():
            sau = c.ten.startswith('chan'); t = c.ten[-1]; k = ('chan_' if sau else 'truoc_')+t; K[k] = np.stack([0*b, 0*b, 0*b if sau else np.clip(K[k][:, 2]-.10, 0, .6)], 1); K[('ban_' if sau else 'ban_truoc_')+t] = np.zeros((n, 2)); K.pop('goi_'+t, None)
    K.pop('@chia', None); k = KenhDT(dt, b, K)
    if dt.get('cu_chi'): them_dich(X, dt, k)      # tim, chắp tay, suỵt: bàn tay phải tới đúng chỗ
    return k


def _lech_goc(u, m, be, dau, K, ten):
    """Góc xoay khớp giữa quanh trục gốc-ngọn, so với hướng gập mặc định be."""
    u = chuan(u); vg = lambda q: chuan(q-u*(q*u).sum(1, keepdims=True)); l = np.linalg.norm(m-u*(m*u).sum(1, keepdims=True), axis=1); a, b = vg(be), vg(m); g = np.unwrap(np.arctan2((np.cross(a, b)*u).sum(1), (a*b).sum(1)))*dau; g = np.where(l > 1e-3*np.linalg.norm(m, axis=1).max(), g, np.nan); i = np.arange(len(g)); ok = ~np.isnan(g); g = np.interp(i, i[ok], g[ok]) if ok.any() else g*0+0; g = np.nan_to_num(g); return np.degrees(g-2*math.pi*np.round(np.median(g)/(2*math.pi)))[:, None]


def them_dich(X, dt, k):
    """Ghi thêm chỗ cổ tay (trong hệ nhân vật) để bàn tay tới đúng điểm chạm, không lệch vì thân chia góc khác đi."""
    b, G, H = day_moc(dt); n = len(b); I = np.broadcast_to(np.eye(3), (n, 3, 3)); R = Dang(X, n)
    for i, t in enumerate(X.ten):
        if X.cha[i] < 0: R.G[:, i] = G.get(t, I); R.P[:, i] = X.D[i]+H*X.L
        else: R.dat(i, R.G[:, X.cha[i]]@G.get(t, I))
    k.dich = {c.ten: R.P[:, c.ban].copy() for c in X.chi.values() if c.loai == 'tay'}
