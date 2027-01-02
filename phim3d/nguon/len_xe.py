"""Diễn viên có tay chân lên xe, ngồi lái hoặc ngồi sau, đi cùng xe, xuống xe.

    xong = na.len_xe(2, xe)             # đi tới cửa, nhảy lên ghế lái (ghế trống đầu tiên); t=0: ngồi sẵn từ đầu phim
    ba.len_xe(2, xe, 'sau')             # 'lai' 'ben' 'sau' 'sau_2'...
    na.xuong_xe(9)                      # nhảy xuống cạnh cửa, rồi đi tiếp như thường

Cách làm: tư thế ngồi giải một lần bằng Kich (tuong_tac.py) theo đúng thân người đó và đúng ghế, vô lăng của xe; nhịp của động tác là góc lái nên tay luôn bám vành.
Chỗ ngồi tính trong hệ thân xe (gốc xe và các nút nhún, nghiêng, chúi, kể cả nút riêng trong driver của THAN), nên xe nhảy, xoay, bay kiểu gì người cũng bám theo.
Xe cũ có cabin kín: lần đầu có người lên thì đổi vỏ sang bản khoét rỗng (khoang_xe.py), xe không ai lên giữ nguyên.
"""
import bpy, json, math
import numpy as np
from mathutils import Matrix, Vector
import khoang_xe as KX, tuong_tac as TT, nv_ghep
from xuong import A, em, muot, quanh, nhan, LEN
from dong_tac_chay import DongTac, DuongDi, Lop

F_ = 24; LAI_MAX = .56      # góc lái lớn nhất của xe (rad), xem THUOC_TINH của xe_song
VO_CUC = 1e6
SOM = {'may_bay': 1.9, 'thuyen': 1.45, 'tau_hoa': 1.5}      # thành cao, có cánh: vọt lên trước rồi mới vào ghế, khỏi chui qua cánh, mạn thuyền, vách buồng lái
CO_CHAN = .30      # co chân lúc nhảy qua thành xe, phần của cỡ người
NHUONG = .8      # hai người cùng cửa: người sau nhảy khi người trước đã đi được chừng này quãng nhảy
CHUI = dict(lung=50., dau=16., z=.20, y=.85, giua=.30, quay=.42, xoay=.32, som=1.5, mu=5., tu=.0, den=1.)      # chui qua cửa xe có mui, cỡ người giữ nguyên: quay mặt vào cửa (xoay: giây), gập lưng, cúi đầu, co gối, hạ người; lọt cửa rồi mới quay về ghế. som: vọt lên trước khi vào cửa; mu: ghế xa cửa thì qua cửa rồi mới đi dọc xe
CUI = (60., 42., 24.)      # người cao ngồi dưới nóc thấp: gập lưng nhiều nhất, cúi thêm cổ nhiều nhất, và gập bao nhiêu chỉ để mặt lọt khung cửa (độ)
HAI_BANH = ('xe_dap', 'xe_may')      # xe chỉnh được yên, ghi đông theo người lái (chinh_xe.py)
TEN_CHO = {'lai': 'ghế lái', 'ben': 'ghế cạnh người lái', 'sau': 'ghế sau'}


# ───────────────────────── đi bộ tới cửa xe ─────────────────────────
class DuongDiXe(DuongDi):
    """Bước chân của người sắp lên xe: bước cuối đang dở thì đặt chân xuống kịp lúc nhảy. Bỏ hẳn bước đó thì bàn chân kẹt lại phía sau, kéo cả người khuỵu xuống đất."""
    DU = .30      # bước rút ngắn vẫn cần chừng này giây
    def _chen(s, quang):
        ra = []
        for a, b in quang:
            het = min([c-2 for c, _ in s.rieng if a < c <= b+1], default=b)
            if het < b: a = max(min(a, het-min(b-a, int(s.DU/s.dt))), ra[-1][1]+2 if ra else 1); b = het      # cất chân sát lúc nhảy quá thì cất sớm hơn, kẻo bàn chân phải vung vội
            if b-a >= 3: ra.append((a, b))
        return super()._chen(ra)


class DuongVong:
    """Đường gấp khúc mịn từ a qua các điểm tới b, theo phần quãng đường 0..1. Điểm là (mét dọc, mét ngang)."""
    def __init__(s, a, qua, b): s.P = A([a, *qua, b], float); s.c = np.r_[0, np.cumsum(np.maximum(np.linalg.norm(np.diff(s.P, axis=0), axis=1), 1e-9))]; s.dai = float(s.c[-1])
    def toi(s, u): return np.stack([np.interp(np.asarray(u)*s.dai, s.c, s.P[:, j]) for j in (0, 1)], -1)
    def huong(s, u): x = np.asarray(u)*s.dai; h = .12; d = s.toi(np.minimum(x+h, s.dai)/s.dai)-s.toi(np.maximum(x-h, 0)/s.dai); return np.arctan2(d[..., 1], d[..., 0])


def _vet_xe(xe, cao):
    """Các điểm vỏ xe thấp hơn đầu người, nhìn từ trên xuống, trong hệ gốc xe: người đi bộ phải tránh."""
    nho = xe.__dict__.setdefault('_vet_bo', {}); k = round(cao, 1)
    if k not in nho:
        bpy.context.view_layer.update(); I = np.linalg.inv(np.array(xe.xe.matrix_world)); ra = []
        for o in xe.xe.children_recursive:
            if o.type != 'MESH' or o.hide_render or not len(o.data.vertices): continue
            v = np.empty(len(o.data.vertices)*3, 'f'); o.data.vertices.foreach_get('co', v); M = I @ np.array(o.matrix_world); v = v.reshape(-1, 3)@M[:3, :3].T+M[:3, 3]; e = np.empty(len(o.data.edges)*2, 'i'); o.data.edges.foreach_get('vertices', e); e = e.reshape(-1, 2)
            d = np.linalg.norm(v[e[:, 0]]-v[e[:, 1]], axis=1); dai = e[d > .06]; ra.append(v)
            if len(dai): n = min(60, int(d.max()/.06)+1); ra += [v[dai[:, 0]]*(1-u)+v[dai[:, 1]]*u for u in np.linspace(0, 1, n+1)[1:-1]]
        v = np.concatenate(ra); v = v[(v[:, 2] > .08) & (v[:, 2] < k+.05), :2]; nho[k] = np.unique(np.round(v/.04), axis=0)*.04
    return nho[k]


def _yen_cho(x, t): return abs(x._s(t+.1)-x._s(t)) < .03


def _duong_vong(s, r, o, t, xa_them=0.):
    """Đi thẳng từ o tới cửa mà vướng xe đang đỗ thì tìm đường vòng ngắn nhất qua đầu hay đuôi xe -> [(mét dọc, mét ngang)]; không vướng thì None, không có lối nào thì False."""
    from scipy.spatial import cKDTree
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import dijkstra
    P = s.p; X, h, _, _ = r.xe._vi_tri(max(0., t)); R = A([[math.cos(h), -math.sin(h)], [math.sin(h), math.cos(h)]]); goc = A(X[:2]); cao = s._than_tt.cao*s.co
    def toa(q): Q, g = P.duong(min(max(q[0], 0.), P.dai)); return A((Q[0]+math.cos(g)*q[1], Q[1]+math.sin(g)*q[1]))
    a = (toa(o)-goc)@R; b = A(r.c['cua'])+r.lech_len; import cua_xe; V = [_vet_xe(r.xe, cao), cua_xe.canh_mo(_kieu(r.xe), r.cho, float(r.xe._do()['hi'][0]))]; M = []; nua = float(np.clip(TT.nua_vai(s._than_tt)*s.co+.06, .16, .42))
    for n in P.nv:
        if n is s or n is r.xe: continue
        if getattr(n, 'la_nguoi', False):      # người còn đứng đó thì đi tránh ra
            q = _cho_dang(n, t)
            if q is not None and not any(d['den'] > t for d in n._xep_di()): M.append(((toa(q)-goc)@R, .5*n._cao*.3))
        elif _yen_cho(n, max(0., t)):
            Y, g, _, _ = n._vi_tri(max(0., t))
            if (Y-X).length < 9: V.append((_vet_xe(n, cao)@A([[math.cos(g), math.sin(g)], [-math.sin(g), math.cos(g)]])+A(Y[:2])-goc)@R)
    V = np.concatenate(V); cay = cKDTree(V); cach = lambda p: cay.query(p)[0]; L = float(np.linalg.norm(b-a)); thang = a+(b-a)*np.linspace(0, 1, max(3, int(L/.04)))[:, None]; can = max(.06, min(nua, *cach(A([a, b])))-.04)
    if cach(thang).min() >= can: return None
    muon = nua+.14+xa_them; lo, hi = np.minimum(np.minimum(V.min(0), a), b)-1.6-xa_them, np.maximum(np.maximum(V.max(0), a), b)+1.6+xa_them; o_ = .08; n = np.ceil((hi-lo)/o_).astype(int)+1; G = np.stack(np.meshgrid(*(lo[j]+o_*np.arange(n[j]) for j in (0, 1)), indexing='ij'), -1).reshape(-1, 2); d = cach(G); gia = 1+5*np.clip(1-d/muon, 0, 1)+1e3*(d < can*.85)
    for m, rg in M: gia += 12*(np.linalg.norm(G-m, axis=1) < rg+nua)
    so = np.arange(len(G)).reshape(n); I, J, W = [], [], []
    for dx, dy in ((1, 0), (0, 1), (1, 1), (1, -1)):
        p = so[:n[0]-dx, max(-dy, 0):n[1]-max(dy, 0)].ravel(); q = so[dx:, max(dy, 0):n[1]+min(dy, 0)].ravel(); I.append(p); J.append(q); W.append((gia[p]+gia[q])/2*math.hypot(dx, dy)*o_)
    ia, ib = (int(np.linalg.norm(G-v, axis=1).argmin()) for v in (a, b)); _, truoc = dijkstra(coo_matrix((np.concatenate(W), (np.concatenate(I), np.concatenate(J))), shape=(len(G),)*2).tocsr(), directed=False, indices=ia, return_predecessors=True); i = ib; ds = [ib]
    while i != ia: i = int(truoc[i]); ds.append(i)
    if d[ds].min() < .03: return False      # đường nào cũng phải chui qua xe
    K = np.r_[[a], G[ds[::-1]][1:-1], [b]]; ho = lambda p: np.minimum(cach(p), np.min([np.linalg.norm(p-m, axis=1)-rg for m, rg in M], 0) if M else 9.); dk = ho(K); goc_ = [0]
    while goc_[-1] < len(K)-1:      # kéo căng dây: bỏ các điểm gãy thừa của lưới ô
        i = goc_[-1]; j = len(K)-1
        while j > i+1 and ho(K[i]+(K[j]-K[i])*np.linspace(0, 1, max(3, int(np.linalg.norm(K[j]-K[i])/.05)))[:, None]).min() < min(muon, dk[i:j+1].min())-.03: j -= 1
        goc_.append(j)
    D = DuongVong(K[goc_[0]], K[goc_[1:-1]], K[goc_[-1]]); m = max(8, int(D.dai/.05)); p = D.toi(np.linspace(0, 1, m+1))
    for sig in (.26, .18, .10, .05):      # bo tròn chỗ rẽ, hai đầu đứng yên
        w = int(3*sig/.05); g = np.exp(-.5*(np.arange(-w, w+1)*.05/sig)**2); g /= g.sum(); dem = np.concatenate([2*p[0]-p[1:w+1][::-1], p, 2*p[-1]-p[-w-1:-1][::-1]]) if len(p) > w+1 else None
        if dem is None: continue
        q = np.stack([np.convolve(dem[:, j], g, 'valid') for j in (0, 1)], 1); q[0], q[-1] = a, b
        if cach(q).min() >= can*.9: break
    else: q = p
    q = q[np.unique(np.r_[np.arange(0, len(q), 3), len(q)-1])][1:-1]@R.T+goc; s0 = r.xe.s0+r.xe._s(max(0., t)); return [tuple(round(float(v), 4) for v in nguoc_duong(P, Vector((*v_, X[2])), s0)) for v_ in q]


def _cho_dang(n, t):
    """(mét dọc, mét ngang) của một người dưới đất ở giây t; đang trên xe thì None."""
    if any((q.san or t > q.t0+.55) and t < q.t3-.2 for q in n.chuyen_xe): return None
    x = [d for d in n._xep_di() if d['t'] <= t]
    if not x: return n.s0, n.lan
    x = x[-1]; u = min(1., (t-x['t'])/max(x['den']-x['t'], .01)); return tuple(x['vong'].toi(u)) if x.get('vong') else tuple(i+(j-i)*u for i, j in zip(x['a'], x['b']))


def _sat_nhau(s, t0, t1):
    """Từ giây t0 tới t1 đi sát người khác nhất là mấy mét, tính hơn kém khoảng cần có (âm là chạm nhau)."""
    P = s.p; toa = lambda q: (lambda Q, g: A((Q[0]+math.cos(g)*q[1], Q[1]+math.sin(g)*q[1])))(*P.duong(min(max(q[0], 0.), P.dai))); ra = 9.
    for n in P.nv:
        if n is s or not getattr(n, 'la_nguoi', False): continue
        rong = .5*(s._than_tt.cao*s.co+n._cao)*.44
        for t in np.arange(t0, t1+.05, .1):
            q = _cho_dang(n, t)
            if q is not None: ra = min(ra, float(np.linalg.norm(toa(_cho_dang(s, t))-toa(q)))-rong)
    return ra


# ───────────────────────── xe: chỗ ngồi, khoét cabin ─────────────────────────
def _kieu(xe): return xe.p._kieu_xe(xe)


def cac_cho(xe):
    """{tên chỗ: số đo} của một xe biết nói."""
    if getattr(xe, 'la_nguoi', False): raise ValueError(f'{xe.ten} không phải là xe')
    if xe.xe_cam: return KX.CHO_THU      # xe bánh lớn của thú: thú ngồi choán giữa xe, khách ngồi trên hai chắn bùn sau
    return KX.CHO.get(_kieu(xe)) or json.loads(xe.xe.get('cho_ngoi') or '{}')


def _chon_cho(xe, cho):
    ds = cac_cho(xe); ban = {r.cho for n in xe.p.nv for r in getattr(n, 'chuyen_xe', ()) if r.xe is xe and r.t2 >= VO_CUC}
    if not ds: raise ValueError(f'{xe.ten} không có chỗ ngồi')
    if cho is None: cho = next((k for k in ds if k not in ban), None)
    if cho not in ds: raise ValueError(f"{xe.ten} {'đã hết chỗ' if cho is None else f'không có chỗ {cho!r}'}; các chỗ: {', '.join(ds)}")
    if cho in ban: raise ValueError(f"{'chỗ trên chắn bùn' if xe.xe_cam else TEN_CHO.get(cho, cho)} của {xe.ten} đang có người; còn trống: {', '.join(k for k in ds if k not in ban) or 'không chỗ nào'}")
    return cho, ds[cho]


def _dung_khoang(ten, ct, col):
    """Dựng cả xe ở bản khoét rỗng, tên vật có đuôi _khoang."""
    import xe_song as X
    X.KHOANG = True
    try:
        if ct is None: KX.KIEU, X.TUY = ten, {'ma': ten+'_khoang'}; return X.XE[ten][0](col).goc
        import tu_tao_nv as T
        ma, _, g = T.du(ct, 'xe'); KX.KIEU, X.TUY = g['kieu'], T._tuy_xe(ma+'_khoang', g); return X.XE[g['kieu']][0](col).goc
    finally: X.KHOANG, X.TUY, KX.KIEU = False, None, None


def mo_khoang(xe):
    """Đổi vỏ xe cũ sang bản cabin khoét rỗng; chỉ làm một lần."""
    k = _kieu(xe)
    if getattr(xe, '_mo_khoang', False) or k not in KX._MO: return
    xe._mo_khoang = True; import kho_dem
    ma = xe.ma[1]; ct = xe.p.rieng.get(ma); cot = bpy.data.collections.new('KHOANG_TAM'); bpy.context.scene.collection.children.link(cot)
    chu = '' if ct is None else json.dumps({a: b for a, b in ct.items() if a not in ('tinh', 'nhom')}, ensure_ascii=False, sort_keys=True, default=str)
    g2 = kho_dem.lay(f'xe_{ma}_khoang', 'xe_song' if ct is None else 'tu_tao_nv', cot, lambda: (0, [_dung_khoang(ma, ct, cot)]), them=chu)[1][0]; g1 = xe.xe
    duoi = lambda o: o.name.split('.')[0].split('_khoang_')[-1] if '_khoang_' in o.name else None; cu = {}
    for o in g1.children_recursive:
        for d in ('VO', 'CHITIET', 'THAN'):
            if o.name.split('.')[0].endswith('_'+d): cu[d] = o
    goc_vl = {m.name.split('.')[0].split('_', 1)[-1] if False else m.name.split('.')[0]: m for o in g1.children_recursive if o.type == 'MESH' for m in o.data.materials if m}
    moi = {duoi(o): o for o in g2.children_recursive}
    for d in ('VO', 'CHITIET'):
        me = moi[d].data; cu[d].data = me
        for i, m in enumerate(me.materials):      # đèn của xe phải theo nút sang của chính xe này
            q = goc_vl.get(m.name.split('.')[0].replace('_khoang', ''))
            if q is not None and d == 'CHITIET': me.materials[i] = q
    import cua_xe; giu = cua_xe.lap(g1, g2, cu); co_lai = any('TRUCLAI' in o.name for o in g1.children_recursive)
    for o in giu:
        if 'CUACT' in o.name or '_CUA' not in o.name:
            for i, m in enumerate(o.data.materials):
                if (q := goc_vl.get(m.name.split('.')[0].replace('_khoang', ''))) is not None: o.data.materials[i] = q
    for o in list(g2.children_recursive):
        t = duoi(o) or ''
        if t.startswith('TRUCLAI') and not co_lai: o.parent = cu['THAN']; giu.append(o); giu += list(o.children_recursive)
    for o in giu:
        for c in list(o.users_collection): c.objects.unlink(o)
        cu['VO'].users_collection[0].objects.link(o)
        for f in (o.animation_data.drivers if o.animation_data else ()):
            for v in f.driver.variables: v.targets[0].id = g1
            f.driver.expression = f.driver.expression
    for o in [*g2.children_recursive, g2]: o not in giu and bpy.data.objects.remove(o)
    def don(c):
        for x in list(c.children): don(x)
        bpy.data.collections.remove(c)
    don(cot)
    if getattr(xe, '_son', None): import mau_xe; mau_xe.xe_noi(g1, *xe._son)      # vỏ vừa thay còn màu gốc
    bpy.context.view_layer.update()
    for k_ in ('_than_', '_kt'):
        if k_ in xe.__dict__ and k_ != '_kt': del xe.__dict__[k_]


def _than_xe(xe):
    return next(o for o in xe.xe.children_recursive if o.name.split('.')[0].endswith(('_THAN', '_than')))


class DuongXe:
    """Ma trận gốc xe và thân xe theo khung. that=True: đọc từ mốc đã ghi (sau khi xe _chay), còn lại là ước theo đường chạy để máy quay ngắm trước."""
    def __init__(s, xe, T, that):
        n = len(T); s.M = np.tile(np.eye(4), (n, 1, 1)); s.lai = np.zeros(n); s.v = A([xe._s(max(0., t)) for t in T]); th = _than_xe(xe); tam = float(th.get('tam', .5)) if th.name.split('.')[0].endswith('_THAN') else 0.; s.goc = A((0, 0, tam)); s.B = np.tile(np.eye(4), (n, 1, 1)); s.q = np.zeros(n)
        if that:
            nut = _nut_theo_khung(xe.xe, n); s.lai = nut('lai'); s.q = nut('quang_duong')
            for i in range(n): s.M[i] = xe.vet[min(i, len(xe.vet)-1)]['M']
            dk = {(f.data_path, f.array_index): f.driver for f in th.animation_data.drivers}; E = np.zeros((n, 3)); L = np.tile(A(th.location, float), (n, 1))
            for (d, j), v in dk.items():
                bien = {x.name: nut(x.targets[0].data_path[2:-2]) for x in v.variables}; ma = compile(v.expression, 'driver', 'eval'); ham = {k: getattr(math, k) for k in ('sin', 'cos', 'tan', 'sqrt', 'pi', 'radians', 'exp', 'floor')} | dict(max=max, min=min, abs=abs, pow=pow)
                (E if d == 'rotation_euler' else L)[:, j] = [eval(ma, {'__builtins__': {}}, {**ham, **{k: float(x[i]) for k, x in bien.items()}}) for i in range(n)]
            for i in range(n): s.B[i] = np.array(Matrix.Translation(L[i]) @ Matrix.Rotation(E[i, 2], 4, 'Z') @ Matrix.Rotation(E[i, 1], 4, 'Y') @ Matrix.Rotation(E[i, 0], 4, 'X') @ Matrix.Translation((0, 0, -tam)))
        else:
            for i, t in enumerate(T): P, h, doc, _ = xe._vi_tri(t); s.M[i] = np.array(Matrix.Translation(P+Vector((0, 0, xe._bay(t)))) @ Matrix.Rotation(h, 4, 'Z') @ Matrix.Rotation(doc, 4, 'X'))
        s.W = s.M @ s.B


def _nut_theo_khung(o, n):
    """Hàm đọc giá trị nút của gốc xe ở mọi khung (khung i là giờ (i-1)/24)."""
    fc = {}
    if o.animation_data and o.animation_data.action:
        for l in o.animation_data.action.layers:
            for st in l.strips:
                for cb in st.channelbags: fc.update({(f.data_path, f.array_index): f for f in cb.fcurves})
    def nut(k): f = fc.get((f'["{k}"]', 0)); return A([f.evaluate(i) for i in range(n)]) if f else np.full(n, float(o[k]))
    return nut


# ───────────────────────── một lần đi xe ─────────────────────────
class ChuyenXe:
    """t0 bắt đầu nhảy, t1 ngồi yên, t2 bắt đầu xuống, t3 chạm đất."""
    def __init__(s, nv, xe, cho, c, t0, t1): s.nv, s.xe, s.cho, s.c, s.t0, s.t1, s.t2, s.t3 = nv, xe, cho, c, t0, t1, VO_CUC, VO_CUC; s.san = t1 <= 0; s._ng = None; s._d = {}; s.lech = s.lech_len = (0., 0.)

    def __iter__(s): return iter((s.t0-(1 if s.san else 0), s.t3, True))      # nằm trong DienVien.cat: đồ cầm tay cất đi trong lúc ngồi xe
    def khoa(s): x = s.xe; return s.t0, s.t1, s.t2, s.t3, s.lech, s.lech_len, tuple(x.moc_toc), tuple(x.moc_lan), str([(w['loai'], w['t']) for w in x.viec_hd]+[q[2].viec for (_, k), q in x.nut.items() if k == 'bay']), len(x.vet), len(x.p._cham)

    def ngoi(s):
        if s._ng is None: s._ng = giai_ngoi(s.nv, s.xe, s.cho, s.c)
        return s._ng

    def duong(s, T, that):
        k = (s.khoa(), that, len(T), float(T[0]))
        if s._d.get('k') != k: s._d = dict(k=k, D=DuongXe(s.xe, T, that))
        return s._d['D']

    def cua(s, t, lech=(0., 0.)):
        """Chỗ đứng cạnh cửa xe ở giây t: (mét dọc đường, lệch ngang). lech: nhích sang trái, về đuôi xe, để nhường người khác."""
        P, h, _, _ = s.xe._vi_tri(max(0., t)); c, n = math.cos(h), math.sin(h); x, y = s.c['cua'][0]+lech[0], s.c['cua'][1]+lech[1]; return nguoc_duong(s.xe.p, P+Vector((x*c-y*n, x*n+y*c, 0)), s.xe.s0+s.xe._s(max(0., t)))

    def w(s, T):
        """Độ ngồi 0..1 (tư thế) và độ rời đất: u 0 ở chỗ đứng, 1 ở ghế."""
        D1, D2 = max(s.t1-s.t0, .01), max(s.t3-s.t2, .01); a, b = (T-s.t0)/D1, (T-s.t2)/D2
        vao = np.ones(len(T)) if s.san else muot((a-.20)/.34); ra = 1-muot((b-.34)/.40); u1 = np.ones(len(T)) if s.san else np.clip((a-.20)/.68, 0, 1); u2 = 1-np.clip((b-.16)/.68, 0, 1)
        return np.minimum(vao, ra), np.minimum(u1, u2)


def nguoc_duong(p, P, s0):
    """Điểm ngoài đời -> (mét dọc đường, lệch ngang)."""
    s = s0
    for _ in range(6):
        Q, h = p.duong(min(max(s, 0.), p.dai)); d = Vector(P)-Q; s += d.x*math.sin(h)-d.y*math.cos(h)
    s = min(max(s, 0.), p.dai); Q, h = p.duong(s); d = Vector(P)-Q; return s, d.x*math.cos(h)+d.y*math.sin(h)


# ───────────────────────── tư thế ngồi ─────────────────────────
def giai_ngoi(nv, xe, ten, c):
    """Giải dáng ngồi của nv ở ghế c. Trả về dict(dt: động tác có nhịp là góc lái, goc: chỗ gốc nhân vật trong hệ xe, f: cỡ (luôn 1, người không bị thu nhỏ), quay, dau: đầu thấp hơn lúc đứng bao nhiêu)."""
    import dien_vien
    if not hasattr(nv, '_than_tt'): nv._than_tt = dien_vien._than(nv)
    th = nv._than_tt; B, gx, gy, gz = TT.BEN, *c['ngoi']; san = c['san']; qy = float(c.get('quay', 0)); tay = c.get('tay'); dh = TT.day_hong(th); ngoi_cao = th.cao-th.P['hong'][2]+dh; L = TT.tay_day(th); co0 = nv.co
    f = co0      # người giữ nguyên cỡ: nóc thấp thì cúi (cui ở dưới), không thu nhỏ
    z = gz
    if c.get('mat'):      # kê ghế cho mặt lọt khung cửa
        mat = (nv.X.mat['c'][2]-th.P['hong'][2]+dh)*f; z = gz+min(c.get('ke', 0), max(0., c['mat']-gz-mat))
        if c.get('tran'): z = min(z, max(gz, c['tran']-(ngoi_cao+.01)*f))
    dinh_ = nv._V/co0; dinh_ = dinh_[dinh_[:, 2] > th.P['dau'][2]]-th.P['dau']; huong_ = np.stack(np.meshgrid(*[np.linspace(-1, 1, 7)]*3), -1).reshape(-1, 3); dinh_ = np.concatenate([dinh_[::max(1, len(dinh_)//500)], dinh_[np.unique((dinh_@huong_.T).argmax(0))]])      # từ cổ trở lên: tóc, tai, kể cả đầu nhọn của sừng
    t0, t1 = c.get('truot', (0., 0.)); vai_z = z+(dh+TT.cao_vai(th)-th.P['hong'][2])*f; bung = TT.bung_truoc(th)*f; y = gy; vat = None; gap = 0.
    if tay:
        loai = tay[0]; tx, ty, tz = tay[1:4]
        if loai == 'vanh':
            r, nga, he = tay[4:]; dich = c.get('dich', .12); e = xe.__dict__.setdefault('_vo_lang_da', {}).get(ten)
            if e is None:      # dời vô lăng (trục ống lồng) tới chỗ hợp người lái nhất trong phạm vi cho phép
                my = gy-max(.70*L*f, bung+r*.55+.05); mz = vai_z-.40*L*f; e = (float(np.clip(my-ty, -dich, dich)), float(np.clip(mz-tz, -dich*.6, dich*.9))); xe._vo_lang_da[ten] = e; _doi_vo_lang(xe, (tx, ty, tz), e)
            ty, tz = ty+e[0], tz+e[1]; truc = (tx, ty, tz); nam_ = A((tx+r*math.cos(.38), ty, tz)); can_y = ty+bung+r*.35+.02; nam_y, nam_z = ty+r*.18, tz+r*.2
        else: truc, nga, he = tay[4:]; nam_y, nam_z, can_y = ty, tz, ty+bung*.6+.05
        dx = abs(tx-gx if loai != 'vanh' else r*.93)-TT.nua_vai(th)*f; dz = vai_z-nam_z; d = math.sqrt(max((.86*L*f)**2-dz*dz-dx*dx, .0)); y = float(np.clip(max(min(nam_y+d, gy), can_y), gy+t0, gy+t1)); thieu = y-nam_y-math.sqrt(max((.95*L*f)**2-dz*dz-dx*dx, 0.))
        if thieu > 0: gap = min(38., math.degrees(math.asin(min(.95, thieu*1.08/max((TT.cao_vai(th)-th.P['hong'][2])*f, .05)))))
    goc = A((gx, y, san)); Rq = TT.quay(0, 0, qy); ve = lambda p: Rq.T@(A(p, float)-goc)/f*co0      # hệ xe -> hệ nhân vật (mét của thân chưa thu)
    zg = (z-san)/f*co0; k = TT.Kich('ngồi xe', [th], 2, 60., True); k.tho = [0.]; zh = zg+dh; ho = (0, 0, (zh-th.P['hong'][2])/th.dai_chan)
    A_lai = LAI_MAX*(he if tay else 0)
    def than(cui, guc=0.):      # cui: gập lưng bao nhiêu độ cho đầu thấp hơn nóc; guc: cúi riêng cổ. -> (đỉnh đầu, giữa mặt) cao hơn mặt ghế mấy mét
        k.moc[0].clear(); g = max(gap, cui)      # đã vươn tới tay lái thì phần vươn ấy cũng là cúi
        for i in range(5):
            u = (i-2)/2*(1 if A_lai else 0); k.dang(0, i/2, {'hong': (-5+gap*.45+(g-gap)*.30, 0, 0), 'lung': (3+gap*.25+(g-gap)*.35, 0, u*4), 'nguc': (4+gap*.3+(g-gap)*.35, 0, u*6), 'dau': (-gap*.75-(g-gap)*.80+guc, 0, u*8)}, ho)
        p, R = k.tinh(1.)['the'][0]['dau']; return (float((dinh_@R.T)[:, 2].max()+p[2])-zg)*f, (float((R@(nv.X.mat['c']-th.P['dau']))[2]+p[2])-zg)*f
    cui = guc = 0.; cao_, mat_ = than(0.); thua = 0.
    if c.get('tran') or c.get('mat'):
        ho_ = .01 if nv._than_nguoi() else .06      # tai, sừng thú còn ve vẩy, đầu còn nghiêng ngó: chừa rộng hơn
        du = lambda q: max(q[0]-(c['tran']-z-ho_) if c.get('tran') else -9., 0.); ngo = lambda q: max(q[1]-(c['mat']+.16-z), 0.) if c.get('mat') else 0.      # đầu phải dưới nóc; mặt nên còn nằm trong khung cửa
        while cui < CUI[0] and (du((cao_, mat_)) > 0 or cui < CUI[2] and ngo((cao_, mat_)) > 0): cui += 3; cao_, mat_ = than(cui)
        while guc < CUI[1] and du((cao_, mat_)) > 0: guc += 4; cao_, mat_ = than(cui, guc)
        thua = du((cao_, mat_))
        lot = _lot_vo(xe, k, dinh_, goc, Rq, f) if c.get('tran') and cui <= 30 else 0.
        if lot > .03:      # đầu to, tóc phồng: dưới nóc ở giữa xe mà vẫn lấn mép nóc, kính: cúi thêm chút cho lọt hẳn
            tot = (lot, cui, guc)
            for c_, g in ((cui, guc+8), (cui+6, guc), (cui+6, guc+8), (cui+12, guc), (cui+12, guc+10), (cui+18, guc+6)):
                if c_ > CUI[0] or g > CUI[1]: continue
                than(c_, g); h = _lot_vo(xe, k, dinh_, goc, Rq, f)
                if h < tot[0]-.005: tot = h, c_, g
                if h <= .02: break
            lot, cui, guc = tot; cao_, mat_ = than(cui, guc); thua = max(thua, lot if lot > .05 else 0.)
        elif cui > 30:      # cúi nhiều thì đầu chồm tới chỗ nóc, kính thấp hơn giữa xe: thử với vỏ xe thật, lấy độ cúi cổ ít thò ra nhất
            tot = None
            for g in np.arange(0., CUI[1]+.1, 6.):
                q = than(cui, float(g)); h = max(du(q), _lot_vo(xe, k, dinh_, goc, Rq, f))
                if tot is None or h < tot[0]-.005: tot = h, float(g)
                if h <= .02: break
            thua, guc = tot; cao_, mat_ = than(cui, guc)
    k.cui, k.guc = cui, guc
    # chân
    hz = zh+th.P['hang_P'][2]-th.P['hong'][2]-th.P['co_chan_P'][2]; chan = {}; l = sum(th.chan['P'])
    for b, g in (('T', 1), ('P', -1)):
        x0 = th.P[f'hang_{b}'][0]
        if c.get('chan'):
            cx, cy, cz = c['chan']; p = ve((gx+g*cx, cy, cz))
        else:
            xa = .93*l if hz < .9*l else l*.985; yc = -math.sqrt(max(xa*xa-min(hz, .97*xa)**2, (.25*l)**2)); gioi = (c['truoc'] if qy else c['truoc']-y)/f*co0+.55*abs(th.P[f'mui_chan_{b}'][1]-th.P[f'co_chan_{b}'][1])+.03 if 'truoc' in c else -9.; p = A((x0*1.15, max(yc, gioi), max(0., hz-math.sqrt(max(xa*xa-yc*yc, 0)))))
        v = p+A((0, 0, th.P[f'co_chan_{b}'][2]))-A((x0, 0, zh+th.P['hang_P'][2]-th.P['hong'][2])); n = np.linalg.norm(v)
        if n > l*.975: p = p-v*(1-l*.975/n)      # chân ngắn không tới: buông lơ lửng theo hướng chỗ để chân
        chan[b] = (float(p[0]), float(p[1]), g*6. if not c.get('yen') else g*10., float(max(p[2], 0.)))
    k.ban_dau[0] = chan; k.goi_mo[0] = .55 if c.get('yen') else (.25 if c.get('chan') else .05)
    # tay
    if tay:
        P0 = ve(truc); R0 = TT.quay(-(90-nga), 0, 0); k.vat['vo_lang'] = dict(loai='vo_lang', chan=False, duong=[(i/2, TT.cho(P0, R0 @ TT.quay(0, 0, math.degrees((i-2)/2*A_lai)))) for i in range(5)], hinh=[('vong', (r if loai == 'vanh' else .01)/f*co0, .016/f*co0)])
        for b, g in (('T', 1), ('P', -1)):
            if loai == 'vanh':
                rr, tr = r/f*co0, .016/f*co0; a = .38; d = A((g*math.cos(a), math.sin(a), 0)); ph = .72*d+A((0, 0, .69)); hg = .69*d-A((0, 0, .72)); k.tay(0, b, TT.cho(d*rr+ph*tr, th.xoay_tay(b, hg, -ph), ('vat', 'vo_lang')), 0, 0, 2, 2, ban_kinh=tr)
            else:
                q = R0.T@(ve((tx if g > 0 else 2*truc[0]-tx, ty, tz))-P0); ph = A((0, .18, 1)); ph /= np.linalg.norm(ph); rn = .018/f*co0; k.tay(0, b, TT.cho(q+R0.T@(ph*rn), R0.T @ th.xoay_tay(b, (0, -1, -.15), -ph), ('vat', 'vo_lang')), 0, 0, 2, 2, ban_kinh=rn)
        k.chon_khuyu()
    else:
        for b, g in (('T', 1), ('P', -1)):
            j = f'goi_{b}'; q = th.khoi[th.theo_khop[f'hang_{b}'][0]]; u = .62; s_ = A(q[3], float)*(1-u)+A(q[4], float)*u; day = float(np.median(s_))
            st = k.tinh(1.)['the'][0]; P_, R_ = st[f'hang_{b}']; doc = R_ @ th.lech[j]; doc = doc/np.linalg.norm(doc); n = A((0, 0, 1.))-doc*doc[2]; n = n/np.linalg.norm(n); p = P_+R_ @ th.lech[j]*u+n*day; d = k.tay(0, b, TT.cho(p, th.xoay_tay(b, doc-g*A((.35, 0, 0)), -n)), 0, 0, 2, 2, nam_tay=.2)
            tam = np.linalg.norm(p-st[f'vai_{b}'][0]); dai = th.dai_tay+th.dai_ban*.5
            if tam > dai*.97: d['dich']['p'] = tuple(p+(st[f'vai_{b}'][0]-p)*(1-dai*.93/tam))
        k.chon_khuyu()
    k._nho.clear(); dt = k.nuong(6)[0]; dt['lap'] = False; kc = nv_ghep.kenh_tu_dt(nv.X, dt); nv_ghep.them_dich(nv.X, dt, kc); kc.truot = True
    st = k.tinh(1.)['the'][0]; p, R = st['dau']; lech = (R @ th.dau_c+p)-(th.P['dau']+th.dau_c)
    hut = max(k.tinh(t)['qua'][j] for t in (0, 1, 2) for j in range(len(k.dich)))*f/co0 if tay else 0.
    return dict(dt=kc, goc=goc, f=f/co0, quay=math.radians(qy), dau=A(lech)*f, hut=float(hut), cao=zg*f/co0, ngoi=min(ngoi_cao*f, cao_+.02), thua=thua, cui=cui, A=A_lai, he=he if tay else 0., z=z, k=k, mat_lech=(z-gz))


def _lot_vo(xe, k, dinh_, goc, Rq, f):
    """Tóc, sừng của người đang ngồi dáng k thò ra ngoài vỏ xe xa nhất mấy mét."""
    from mathutils.bvhtree import BVHTree
    if '_cay_vo' not in xe.__dict__:
        bpy.context.view_layer.update(); V, F, n = [], [], 0; I = np.linalg.inv(np.array(xe.xe.matrix_world))
        for o in xe.xe.children_recursive:
            if o.type == 'MESH' and o.name.split('.')[0].endswith('_VO'): M = I @ np.array(o.matrix_world); v = np.empty(len(o.data.vertices)*3, 'f'); o.data.vertices.foreach_get('co', v); V.append(v.reshape(-1, 3)@M[:3, :3].T+M[:3, 3]); F += [tuple(a+n for a in p.vertices) for p in o.data.polygons]; n += len(v)//3
        xe._cay_vo = BVHTree.FromPolygons(np.concatenate(V).tolist(), F) if V else None
    if xe._cay_vo is None: return 0.
    p, R = k.tinh(1.)['the'][0]['dau']; ve = lambda q: goc+f*(Rq@q); a = Vector(ve(np.asarray(p, float))); xa = 0.
    for q in dinh_:
        d = Vector(ve(R@q+p))-a; l = d.length; h = xe._cay_vo.ray_cast(a, d/l, l) if l > .01 else (None,)
        if h[0] is not None: xa = max(xa, l-h[3])
    return float(xa)


def _doi_vo_lang(xe, tam, e):
    for o in xe.xe.children_recursive:
        if '_TRUCLAI' in o.name and (o.location+o.parent.matrix_basis.translation-Vector(tam)).length < .6: o.location += Vector((0, e[0], e[1]))


# ───────────────────────── móc vào DienVien ─────────────────────────
def _ho_doan(a, b, c):
    d = b-a; return float(np.linalg.norm(a+d*np.clip((c-a)@d/max(d@d, 1e-9), 0, 1)-c))


GAN_CUA = 1.25      # chỉ nhảy lên từ chỗ cách cửa chừng này mét; xa hơn là bay ngang xuyên hông xe


def _cho_trong(s, r, t, len_, tu=None):
    """Nhiều người lên, xuống một cửa: người sau đứng nhích dọc thân xe (cửa sau đuôi thì nhích ngang) tới chỗ trống gần nhất, khỏi chồng khít lên nhau -> (chỗ nhích, có trống thật không). Lên xe chỉ tính chỗ sát cửa."""
    P = s.p; toa = lambda q: np.array(P.duong(min(max(q[0], 0.), P.dai))[0][:2])+np.array([math.cos(h_ := P.duong(min(max(q[0], 0.), P.dai))[1]), math.sin(h_)])*q[1]; co = []
    for n in P.nv:
        if n is s or not getattr(n, 'la_nguoi', False): continue
        rong = .5*(s._than_tt.cao*s.co+getattr(n, '_cao', 1.5))*.46; ngoi = [q for q in n.chuyen_xe if (q.san or t >= q.t0) and t <= q.t3]
        roi = max([q.t0 for q in n.chuyen_xe if not q.san and q.t0 >= t], default=9e9)      # lúc người này nhảy lên xe, rời chỗ đứng
        if not ngoi: q = (n.s0, n.lan); co.append((toa(_cho_dang(n, t) or q), rong, roi))
        for q in n.chuyen_xe:      # người kia xuống, lên sau mình một chút cũng ở quanh cửa đó
            if not len_ and q.t3 < VO_CUC and q.t3 > t: co.append((toa(q.cua(q.t3, q.lech)), rong, 9e9))
            if len_ and not q.san and abs(q.t0-t) < 1.1: co.append((toa(q.cua(q.t0, q.lech_len)), rong, q.t0))
    cx = r.c['cua'][0]; doc = abs(cx) >= .3; ra = math.copysign(.9, cx) if doc else .9; B = (0., .85, -.85, 1.7, -1.7, 2.55, -2.55, 3.4, -3.4); ds = [(0., b) if doc else (b, 0.) for b in B]+[(ra, b) if doc else (b, ra) for b in B]; ds.sort(key=lambda l: math.hypot(l[0], l[1])+.3*(ra in l)); ds = [l for l in ds if not len_ or math.hypot(*l) <= GAN_CUA]; tot = None
    if len_ and len(C_ := __import__('cua_xe').canh_mo(_kieu(r.xe), r.cho, float(r.xe._do()['hi'][0]))):      # không đứng bên kia cánh cửa đang mở rồi nhảy xuyên qua nó
        cach = lambda l: float(np.linalg.norm(C_[:, None]-(A(r.c['cua'])+np.linspace(0, 1, 9)[:, None]*A(l))[None], axis=2).min()); g_ = min(.22, cach((0., 0.))-.02); ds = [l for l in ds if cach(l) >= g_]
    if tu is not None: o = toa(tu); ds.sort(key=lambda l: .5*math.hypot(*l)+float(np.linalg.norm(toa(r.cua(t, l))-o)) if any(l) else 0.)      # lên xe: chỗ trống gần phía mình đang đứng, khỏi đi cắt ngang nhau
    cua = toa(r.cua(t)); nhay = _cho_luot(s, r, t, 1.) if len_ else t
    for l in ds:
        q = toa(r.cua(t, l)); ho = min([float(np.linalg.norm(q-c))-k for c, k, _ in co] or [9.])
        if ho >= 0 and (tu is None or all(_ho_doan(o, q, c) >= .42 and (roi < nhay or _ho_doan(q, cua, c) >= .42) for c, _, roi in co)): return l, True      # chỗ trống mà đường tới đó, rồi cú nhảy vào cửa, không giẫm qua người đang đợi
        if tot is None or ho > tot[0]+1e-6: tot = ho, l
    return tot[1], False


def _cho_luot(s, r, t, dai, hs=NHUONG):
    """Người khác đang nhảy qua đúng cửa này thì đợi họ vào ghế, xuống tới đất rồi mới nhảy, khỏi nhập vào nhau giữa không trung. Xe đang chạy thì không đợi được."""
    for _ in range(12):
        t_ = t
        for n in s.p.nv:
            for q in getattr(n, 'chuyen_xe', ()) if n is not s else ():
                if q.xe is not r.xe or math.dist(q.c['cua'], r.c['cua']) > .8: continue
                for a, b in ([] if q.san else [(q.t0, q.t1)])+([(q.t2, q.t3)] if q.t2 < VO_CUC else []):
                    if a-hs*dai < t_ < a+hs*(b-a): t_ = round(a+hs*(b-a), 3)
        if t_ == t: return t
        if math.dist(r.cua(t_, r.lech_len), r.cua(t, r.lech_len)) > .08: return t
        t = t_
    return t


def _sai_ben(s, r, o, t):
    """Đi thẳng từ o tới cửa mà cắt ngang thân xe thì nhắc, nói rõ cửa ở bên nào."""
    from phim import canh_bao
    P = s.p; X, h, _, _ = r.xe._vi_tri(max(0., t)); Q, g = P.duong(min(max(o[0], 0.), P.dai)); d = Vector(Q)+Vector((math.cos(g), math.sin(g), 0))*o[1]-X; a = np.array([d.x*math.cos(h)+d.y*math.sin(h), -d.x*math.sin(h)+d.y*math.cos(h)]); b = np.array(r.c['cua'])+r.lech_len; K = r.xe._do(); lo, hi = np.array(K['lo'][:2])+.12, np.array(K['hi'][:2])-.12
    if abs(r.c['cua'][0]) > .3: m = abs(r.c['cua'][0])-.2; lo[0], hi[0] = max(lo[0], -m), min(hi[0], m)      # cánh máy bay không phải thân
    u = np.linspace(0, 1, 60)[:, None]; D = a+(b-a)*u
    if not ((D > lo) & (D < hi)).all(1).any(): return
    cx = r.c['cua'][0]; n = P.duong(min(max(r.xe.s0+r.xe._s(max(0., t)), 0.), P.dai))[1]; trai = cx*math.cos(h-n) > 0; v = r.cua(t); chu = 'sau đuôi xe' if abs(cx) < .3 else f"bên {'trái' if trai else 'phải'} đường xe"
    canh_bao(f"{s.ten} đi xuyên qua thân {r.xe.ten} để lên {TEN_CHO.get(r.cho, r.cho)}: cửa chỗ đó ở {chu}. Đặt {s.ten} cùng phía với cửa, chẳng hạn s={v[0]:.1f}, ngang={v[1]+(0 if abs(cx) < .3 else math.copysign(1.2, 1 if trai else -1)):.1f}, hoặc cho đi vòng qua đầu hay đuôi xe trước rồi mới len_xe")


def _lau_nhay(xe, c, moi=.12):
    """Cú nhảy lên, xuống dài bao lâu: lưng quái vật cao 4 đến 6 mét thì bay lâu hơn, khỏi vụt như đạn bắn."""
    return .95+moi*max(0., c['ngoi'][2]-.6)+(.17*max(0., c['ngoi'][2]-2.2) if 'co_xe' in xe.xe else 0.)


def len_xe(s, t, xe, cho=None):
    from phim import _so
    import dien_vien
    if not s.ghep or s.X.kieu != 'hai_chan' or 'tay_T' not in s.X.chi: raise ValueError(f'{s.ten} không có hai tay hai chân nên không ngồi xe được; thú bốn chân thì chở bằng p.them hoặc cho chạy theo xe')
    if xe not in s.p.nv: raise ValueError('xe phải là xe biết nói do p.them(...) trả về')
    t = _so(t, 'thời điểm')
    if s.chuyen_xe and s.chuyen_xe[-1].t2 >= VO_CUC: raise ValueError(f'{s.ten} đang ngồi trên {s.chuyen_xe[-1].xe.ten}, gọi xuong_xe trước')
    if not hasattr(s, '_than_tt'): s._than_tt = dien_vien._than(s)
    if s._than_tt.bon_chan: raise ValueError(f'{s.ten} đứng bốn chân nên không ngồi xe được')
    cho, c = _chon_cho(xe, cho); mo_khoang(xe)
    if cho != 'lai' and c.get('yen') and c.get('chan'): import chinh_xe; c = chinh_xe.gac_sau(s, xe, cho, c)
    if cho == 'lai':
        for o in xe.xe.children_recursive:
            if o.name.split('.')[0].endswith('_RAU'): o.hide_render = True      # râu che mặt người lái
        if c['tay'][0] == 'can' and _kieu(xe) in HAI_BANH:
            import chinh_xe
            goc = c; c = chinh_xe.vua(s, xe, c, lambda c: giai_ngoi(s, xe, cho, c))
            for n in s.p.nv:      # người lái trước trên cùng xe ngồi theo cỡ mới
                for r in getattr(n, 'chuyen_xe', ()):
                    if r.xe is xe and r.cho == 'lai' and getattr(xe, '_chinh', None): r.c = chinh_xe.ghe(goc, xe._chinh['q'], chinh_xe.SoDo(n._than_tt, n.co)); r._ng = None; n._kq = None
    for o in xe.xe.children_recursive:
        if 'co_nguoi' in o: o.hide_render = False      # yên cỡ người trên lưng quái vật chỉ hiện khi có người cưỡi
    nv = s.p.nv
    if nv.index(xe) > nv.index(s): nv.remove(s); nv.insert(nv.index(xe)+1, s)      # xe phải chạy trước để người bám theo
    r = ChuyenXe(s, xe, cho, c, t, t); s._kq = None
    if t <= 0: s.chuyen_xe.append(r); s.cat.append(r); return 0.
    a = s._xep_di(); den = bat = max([t, *(d['den'] for d in a)]) if a and a[-1]['den'] > t else t; q = r.cua(den); o = s._cuoi_duong(); xa = math.dist(q, o); vong = None; dung = _yen_cho(xe, den)
    def toi(t, q, xa, vong):      # đi thử xem mấy giờ tới nơi
        if xa <= .2: return t
        ra = di(t, q, xa, vong); s.di_.pop(); s._kq = None; return ra
    def di(t, q, xa, vong): return s.di(t, s=q[0], ngang=q[1], toc=None if xa < 8 else 2.6, kieu='di' if xa < 8 else 'chay', _qua=vong)
    for cho_ in np.arange(0, 12.1, .25) if dung else (0.,):      # quanh cửa hết chỗ: đứng yên đợi người trước lên rồi mới đi tới cửa
        den = bat+float(cho_); vong = None; q = r.cua(den); xa = math.dist(q, o)
        for _ in range(2):      # biết đường vòng dài bao nhiêu mới biết lúc tới nơi ai đang đứng ở cửa
            cu = r.lech_len; r.lech_len, trong = _cho_trong(s, r, toi(den, q, xa, vong), True, o); q = r.cua(den, r.lech_len); xa = math.dist(q, o)
            if vong is not None and cu == r.lech_len: xa = DuongVong(o, vong, q).dai; break
            vong = _duong_vong(s, r, o, den) if dung and xa > .2 else None
            if not vong: break
            xa = DuongVong(o, vong, q).dai
        if trong: bat = den; break
        if not cho_: dau = r.lech_len, vong, q, xa
    else: (r.lech_len, vong, q, xa), den = dau, bat      # có người đứng hẳn ở cửa không đi: đành chen
    if not dung or vong is False: _sai_ben(s, r, o, den)      # xe đang chạy, hoặc bị vây kín không có lối vòng
    if xa > .2:
        if vong or any((d.get('vong') or any(q.xe is xe for q in n.chuyen_xe)) and d['den'] > bat for n in s.p.nv if n is not s and getattr(n, 'la_nguoi', False) for d in n._xep_di()):      # cùng đi tới xe, cùng vòng quanh xe: người sau chờ một chút hoặc đi vòng rộng hơn, khỏi dẫm lên nhau
            tot = None; rong = _duong_vong(s, r, o, den, .45) if vong else None
            for cho in np.arange(0, 3.3, .3):
                for v in ([vong, rong] if rong else [vong]):
                    d = di(bat+float(cho), q, xa, v); ho = min(0., _sat_nhau(s, bat, d+.3)); s.di_.pop(); s._kq = None
                    if tot is None or ho > tot[0]+.03: tot = ho, float(cho), v
                if tot[0] >= 0: break
            den = di(bat+tot[1], q, xa, tot[2])
        else: den = di(bat, q, xa, vong)
        r.di_tu = bat
    den = _cho_luot(s, r, den, _lau_nhay(xe, c))
    r.t0 = den; r.t1 = round(den+_lau_nhay(xe, c), 3); s.chuyen_xe.append(r); s.cat.append(r); s._kq = None; return r.t1


def xuong_xe(s, t):
    from phim import _so
    t = _so(t, 'thời điểm')
    if not s.chuyen_xe or s.chuyen_xe[-1].t2 < VO_CUC: raise ValueError(f'{s.ten} đang không ngồi trên xe nào')
    r = s.chuyen_xe[-1]
    if t < r.t1: raise ValueError(f'{s.ten} tới giây {r.t1:g} mới ngồi xong, xuống xe sau đó')
    t = _cho_luot(s, r, t, _lau_nhay(r.xe, r.c, .10), .4)
    r.t2, r.t3 = t, round(t+_lau_nhay(r.xe, r.c, .10), 3); s._kq = None; r.lech = _cho_trong(s, r, r.t3, False)[0]
    P, h, _, _ = r.xe._vi_tri(r.t3); g = _huong_ra(r.c); s.quay_.append((t, h+g-s.p.duong(min(max(r.xe.s0+r.xe._s(r.t3), 0), s.p.dai))[1], None, .3)); return r.t3


def doan(s):
    """Các quãng ngồi xe, chen vào chuỗi đi của DienVien._xep_di."""
    return [dict(chuyen=r, t=-1. if r.san else r.t0, den=min(r.t3, s.p.giay+9.)) for r in s.chuyen_xe]


def khoa(s): return tuple(r.khoa() for r in s.chuyen_xe)


def _huong_ra(c):
    """Hướng nhìn từ ghế ra cửa, so với đầu xe (rad)."""
    x, y = c['cua']; return math.atan2(x, -(y-c['ngoi'][1])) if abs(x) < .3 else math.copysign(math.pi/2, x)


def chui(r, u):
    """0..1: đang lách mình qua khung cửa xe có mui bao nhiêu, theo độ rời đất u. Người ngồi thấp thì chui vừa, khỏi co."""
    if not r.c.get('tran') or not r.c.get('qua'): return np.zeros(len(u))
    a, b = CHUI['tu'], CHUI['den']; return muot((u-a)/.25)*muot((b-u)/.28)*float(np.clip((r.ngoi()['ngoi']-.50)/.25, 0, 1))


def khung(s, r, T): return (T >= (-9 if r.san else r.t0)) & (T <= r.t3)


def dat_cho(s, T, pos, h):
    """Ghi đè chỗ đứng trong lúc đi xe: gốc nhân vật nằm trên sàn xe dưới chỗ ngồi. Ghi s._nghieng (xoay đủ ba trục), s._co_xe, s._ha."""
    n = len(T); s._nghieng = quanh(LEN, h); s._co_xe = np.ones((n, 3)); s._ha = np.zeros((n, 3))
    for r in s.chuyen_xe:
        g = khung(s, r, T); i = np.flatnonzero(g)
        if not len(i): continue
        D = r.duong(T, getattr(s, '_that', False)); N = r.ngoi(); wt, u = r.w(T[i]); W = D.W[i]; Rq = quanh(LEN, np.full(len(i), N['quay'])); ve = lambda p: nhan(W[:, :3, :3], np.broadcast_to(p, (len(i), 3)))+W[:, :3, 3]
        ghe = ve(N['goc']); G = W[:, :3, :3]@Rq; G = G/np.linalg.norm(G, axis=1, keepdims=True); hx = np.unwrap(np.arctan2(G[:, 1, 0], G[:, 0, 0])); P = ghe.copy(); H = hx.copy(); R = G.copy()
        cu = chui(r, u); co_mui = cu.max() > 0; doc_ = co_mui and abs(r.c['cua'][0]) > .3
        for xuong in (False, True):      # lúc nhảy lên, lúc nhảy xuống
            m = (T[i] > r.t2) if xuong else (T[i] < r.t1) & (not r.san)
            if not m.any(): continue
            j = min(i[-1]+1, n-1) if xuong else max(i[0]-1, 0); dat = pos[j].copy(); hd = h[j]; q = r.c.get('qua')
            if q is not None: q = ve(A(q, float)-A((0, 0, N['cao']+(CHUI['giua'] if co_mui else .42)*N['ngoi'])))
            else: q = (ghe+dat)/2; q[:, 2] = np.maximum(ghe[:, 2], dat[2])+.30
            c = 2*q-(ghe+dat)/2; k = u[m][:, None]; k = k*.72+muot(k)*.28; k = np.concatenate([k, k, 1-(1-k)**SOM.get(_kieu(r.xe), 1+(CHUI['som']-1)*float(cu.max()) if doc_ else 1.)], 1); P[m] = ((1-k)**2*dat+2*k*(1-k)*c[m]+k*k*ghe[m])
            if doc_:      # ghế xa cửa theo dọc xe: qua hẳn khung cửa rồi mới đi dọc trong xe, kẻo chéo người quệt trụ cửa
                d_ = W[m][:, :3, 1]; d_ = d_/np.linalg.norm(d_, axis=1, keepdims=True); a_ = (dat*d_).sum(1); b_ = (ghe[m]*d_).sum(1); q_ = (q[m]*d_).sum(1); w_ = np.clip((abs(b_-a_)-.5)/.4, 0, 1); k1 = k[:, 0]; e_ = CHUI['mu']; y_ = a_+(b_-a_)*k1**e_+(q_-a_-(b_-a_)*.5**e_)*4*k1*(1-k1); P[m] += d_*((y_-(P[m]*d_).sum(1))*w_)[:, None]
            kh = muot(np.clip((u[m]-.1-CHUI['quay']*co_mui)/(.7-CHUI['quay']*co_mui*.8), 0, 1)); hq = hd+np.remainder(hx[m]-hd+math.pi, 2*math.pi)-math.pi
            if co_mui and not xuong:      # lên xe có mui: vừa nhún vừa quay mặt vào cửa, cúi đầu chui vào trước, trong xe rồi mới xoay về ghế
                gan = lambda g, o: o+np.remainder(g-o+math.pi, 2*math.pi)-math.pi; hv = gan(hx[m]-N['quay']+_huong_ra(r.c)+math.pi, hd); hq = gan(hx[m], hv); H[m] = hd+(hv-hd)*muot((T[i][m]-r.t0-.04)/CHUI['xoay'])+(hq-hv)*kh
            else: H[m] = hd+(hq-hd)*kh
            nga = G[m]@np.swapaxes(quanh(LEN, hx[m]), 1, 2); nga = np.eye(3)+(nga-np.eye(3))*muot(u[m])[:, None, None]; nga = nga/np.linalg.norm(nga, axis=1, keepdims=True); R[m] = nga@quanh(LEN, H[m])
        H = np.unwrap(H); H += 2*math.pi*round((h[max(i[0]-1, 0)]-H[0])/(2*math.pi)) if i[0] else 0; pos[i] = P; h[i] = H; s._nghieng[i] = R; uu = muot(u)[:, None]; bep = np.linalg.norm(W[:, :3, :3], axis=1); bep = bep[:, [1, 0, 2]] if abs(math.sin(N['quay'])) > .7 else bep; s._co_xe[i] = (1+(N['f']-1)*uu)*(1+(bep-1)*uu)      # cỡ người giữ nguyên; chỉ xe bẹt, giãn lúc nhảy thì người co giãn theo
        if i[-1]+1 < n: h[i[-1]+1:] += 2*math.pi*round((h[i[-1]]-h[i[-1]+1])/(2*math.pi))
        s._ha[i] = nhan(R, np.broadcast_to(N['dau'], (len(i), 3)))*wt[:, None]


def euler(R, h):
    """Ma trận xoay -> góc Euler XYZ liền mạch, góc z theo h."""
    ra = np.empty((len(R), 3)); cu = None
    for i, M in enumerate(R): e = Matrix(M).to_euler('XYZ', cu) if cu else Matrix(M).to_euler('XYZ'); cu = e; ra[i] = e[:]
    ra[:, 2] += 2*math.pi*round((h[0]-ra[0, 2])/(2*math.pi)); return ra


def tron(s, T, K, M, tron_lop, nen, truot, can):
    """Thân, chân theo dáng ngồi; tay, đầu vẫn nhận động tác khác. K, M là kết quả đã chồng mọi động tác thường. Trả về phần bám vô lăng của từng tay."""
    dich = {}
    for r in s.chuyen_xe:
        N = r.ngoi(); D = r.duong(T, getattr(s, '_that', False)); wt, u = r.w(T); wt = wt*khung(s, r, T)
        if wt.max() <= 0: continue
        x = 1+np.clip(D.lai/LAI_MAX, -1, 1) if N['A'] else np.ones(len(T)); K2, _, _, _ = tron_lop(s.X, [nen, Lop(N['dt'], -9, 1e9, 60, vao=.01, pha=lambda t, x=x: np.interp(t, T, x))], T); w = wt[:, None]
        v = em(np.gradient(D.v, 1/F_), 2); gia = em(np.gradient(v, 1/F_), 5); rung = np.clip(v/10, 0, 1); phu = np.zeros((len(T), 3)); phu[:, 0] = np.clip(-gia*.9, -9, 9)+rung*(1.2*np.sin(D.v*2.1)+.7*np.sin(D.v*5.3+1)); phu[:, 1] = rung*1.5*np.sin(D.v*1.3+2)
        lai = r.cho == 'lai'; gi = {}
        for b in 'TP':
            g = np.zeros(len(T))
            for l in s.lenh:
                if any(k[:3] == 'tay' and k[-1] == b for k in l.dt.duong) and (not l.chi or any(k in l.chi for k in ('tay', 'tay_'+b))): g = np.maximum(g, l.nang(T))
            gi[b] = g*(0 if lai and b == 'T' else 1)*muot((T-r.t1+.1)/.3)*(1 if r.t2 >= VO_CUC else 1-muot((T-r.t2+.2)/.3))      # người lái luôn giữ một tay trên vô lăng
        for k in K:
            if k not in K2: continue
            q = k.split('_')[0]; b = k[-1]
            if q in ('tay', 'khuyu', 'long', 'gap', 'huong', 'ngon'): g = (w*(1-gi[b][:, None])); K[k] = K[k]*(1-g)+K2[k]*g
            elif k == 'dau': K[k] = K[k]+w*(K2[k]-phu*.6)
            elif k == 'lung': K[k] = K[k]*(1-.55*w)+w*(K2[k]+phu)
            elif k == 'giu_dau' and N['cui']: K[k] = K[k]*(1-w)      # đang cúi dưới nóc thấp: đầu theo đúng dáng đã đo, không tự ngẩng lên chạm nóc
            elif k in ('gian', 'giu_dau', 'duoi', 'tai') or k[0] == '@' or q == 'canh': pass
            else: K[k] = K[k]*(1-w)+K2[k]*w
        cu = chui(r, u)*khung(s, r, T)
        if cu.max() > 0:
            cg_ = cu*(1-wt*min(1., N['cui']/CUI[0])*.7); K['lung'] = K['lung']+np.stack([CHUI['lung']*cg_, 0*cu, 0*cu], 1); K['dau'] = K['dau']+np.stack([CHUI['dau']*cg_, 0*cu, 0*cu], 1)      # dáng ngồi đã cúi sẵn thì gập thêm ít thôi
            for b in 'TP': q = K['chan_'+b]; K['chan_'+b] = np.stack([q[:, 0]*(1-.3*cu), q[:, 1]*(1-CHUI['y']*cu), q[:, 2]+CHUI['z']*cu], 1)
        if r.c.get('tran'):      # giơ tay, vẫy trong cabin thì không chọc thủng trần
            th = s._than_tt; cao = (r.c['tran']-N['z'])/(N['f']*s.co)-TT.day_hong(th)-(TT.cao_vai(th)-th.P['hong'][2])-1.1*th.dai_ban
            for b in 'TP': z = K['tay_'+b][:, 2]; K['tay_'+b] = np.stack([K['tay_'+b][:, 0], K['tay_'+b][:, 1], z-np.maximum(z-max(cao/th.dai_tay, -.2), 0)*wt], 1)
        if r.cho == 'lai' and _kieu(r.xe) == 'xe_dap':      # chân đạp theo đùi đĩa
            import xe_hai_banh as HB
            a = HB.goc_dap(D.q); R_ = r.c.get('dai_dap', HB.BAN_DAP['dai'])
            for b, sg in (('T', 1), ('P', -1)): K['chan_'+b] = K['chan_'+b]+np.stack([0*a, sg*np.cos(a), -sg*np.sin(a)], 1)*R_/(N['f']*s.co*s.X.L)*wt[:, None]
        for k, ds in M.items():
            for a, _ in ds.values(): a *= 1-wt*(1-gi[k[-1]])
        for ten, V in N['dt'].dich.items(): P = np.stack([np.interp(x, N['dt'].b, V[:, j]) for j in range(3)], 1); g = np.clip(wt*1.6-.6, 0, 1)*(1-gi[ten[-1]]); dich.setdefault(ten, []).append((P, g))
        if r.cho and not {'xe_may', 'xe_dap'} & {_kieu(r.xe)}:      # qua thành xe, ngưỡng cửa: co hai chân lên
            co_ = np.sin(math.pi*np.clip((u-.12)/.80, 0, 1))**2*khung(s, r, T)*CO_CHAN*(.25 if _kieu(r.xe) == 'dom_dom' else 1)      # Đom Đóm thấp, không có thành: bước lên là tới, co nhiều thì giày ngang bàn tay
            for b in 'TP': K['chan_'+b] = K['chan_'+b]+np.stack([0*co_, 0*co_, co_], 1)
        if r.c.get('co_goi'):      # xe mui trần: ôm gối hạ xuống ghế, ngồi yên rồi mới duỗi chân vào gầm, khỏi quét qua vô lăng, kính gió; lúc xuống thì rút chân ra trước
            cg = muot((u-.2)/.25)*(muot((r.t1+.22-T)/.30) if not r.san else 0*T)+(muot((T-r.t2+.28)/.28)*muot((u-.2)/.25) if r.t2 < VO_CUC else 0); cg = np.clip(cg, 0, 1)*khung(s, r, T)*r.c['co_goi']; tha = .62*cg/r.c['co_goi']*muot((u-.26)/.18)*muot((1-u)/.28)      # đã qua thành xe thì buông bàn chân xuống dưới gối, tới ghế mới đặt lên sàn
            for b in 'TP': q = K['chan_'+b]; K['chan_'+b] = np.stack([q[:, 0], q[:, 1]*(1-cg), q[:, 2]-tha], 1)
        # lấy đà; chạm đất thì gối nhún xuống ngay khi bàn chân tới đất, không khựng cứng
        for t_, a in ((r.t0, not r.san), (r.t3-.16*(r.t3-r.t2), r.t3 < VO_CUC)):
            if a: qt = np.sin(math.pi*np.clip((T-t_+.12)/.34, 0, 1))**2*(1-wt); x_ = np.clip(T-t_, 0, 9)/.085; q = qt if t_ == r.t0 else 1.1*x_*np.exp(1-x_)*(1-wt); K['hong'] = K['hong']-np.stack([0*q, 0*q, .17*q], 1); K['lung'] = K['lung']+np.stack([14*qt, 0*q, 0*q], 1); K['tay_T'] = K['tay_T']+np.stack([0*q, -.35*qt, .15*qt], 1); K['tay_P'] = K['tay_P']+np.stack([0*q, -.35*qt, .15*qt], 1)
        truot[:] = np.maximum(truot, khung(s, r, T)); can *= 1-khung(s, r, T)
    return {k: (sum(P*g[:, None] for P, g in ds)/np.maximum(sum(g for _, g in ds), 1e-6)[:, None], np.clip(sum(g for _, g in ds), 0, 1)) for k, ds in dich.items()}


def dam_bao(s, loi):
    """Lời nhắc sửa cho người viết cảnh."""
    for r in s.chuyen_xe:
        x = r.xe; v = lambda t: abs(x._s(t+.1)-x._s(t))*10
        if not r.san and max(v(r.t0), v(r.t1)) > .6: loi.append(f'{s.ten} lên {x.ten} lúc xe đang chạy (giây {r.t0:g} đến {r.t1:g}): cho xe đứng yên, sau giây {r.t1:g} hãy nv.toc')
        if r.t3 < VO_CUC and max(v(r.t2), v(r.t3)) > .6: loi.append(f'{s.ten} xuống {x.ten} lúc xe đang chạy (giây {r.t2:g}): phanh cho xe dừng hẳn trước đó')
        q = getattr(x, '_chinh', None)
        if q and r.cho == 'lai' and q['q']['nguoi'] is not s: loi.append(f"{x.ten} đã hạ yên, kéo ghi đông cho {q['q']['nguoi'].ten} cả phim, nên {s.ten} lái trông chật: cho {s.ten} ngồi sau, lái xe khác, hoặc tách sang cảnh khác")
        if r._ng and r._ng['thua'] > .06: loi.append(f'{s.ten} cao quá, ngồi {TEN_CHO.get(r.cho, r.cho)} {x.ten} cúi hết mức đầu vẫn chạm nóc, thò ra ngoài ({r._ng["thua"]*100:.0f} cm): cho ngồi xe cao hơn, xe mui trần, hoặc đổi người thấp hơn')
        if r._ng and r._ng['hut'] > .03: loi.append(f'{s.ten} tay ngắn, với chưa tới tay lái của {x.ten} ({r._ng["hut"]*100:.0f} cm): cho ngồi ghế khác hoặc đổi xe')
    return loi


def canh_cua(a, b, t, them=1.6):
    """Người đang tới cửa, nhảy lên, hay vừa nhảy xuống chính chiếc xe kia: đứng sát xe là đúng, không phải đâm nhau."""
    return any((r.san or t >= min(r.t0-them, getattr(r, 'di_tu', 1e9)-.5)) and t <= r.t3+them for n, x in ((a, b), (b, a)) for r in getattr(n, 'chuyen_xe', ()) if r.xe is x)


def cung_xe(a, b, t=None):
    """Hai nhân vật này là xe và người đang ngồi trên nó, hoặc hai người cùng xe."""
    x = lambda n: {r.xe for r in getattr(n, 'chuyen_xe', ()) if t is None or (r.san or t >= r.t0) and t <= r.t3}
    return a in x(b) or b in x(a) or bool(x(a) & x(b))


def dang_goc(s):
    """{tên vật: ma trận so với gốc nhân vật} ở dáng dựng hình, chưa tạo dáng."""
    a = s.ox.data; cu = a.pose_position; a.pose_position = 'REST'; bpy.context.view_layer.update(); I = s.xe.matrix_world.inverted()
    try: return {o.name: np.array(I @ o.matrix_world) for o in s.xe.children_recursive if o.type == 'MESH' and o not in [q[0] for q in s.cam_do]}
    finally: a.pose_position = cu; bpy.context.view_layer.update()
