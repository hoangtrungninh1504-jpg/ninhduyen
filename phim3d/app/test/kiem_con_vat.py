"""Kiểm con vật bằng số, không vẽ hình. Cần bpy; con_vat.test.mjs tự gọi khi máy có bộ dựng hình.

    python kiem_con_vat.py nhanh            mỗi loại một mẫu, công thức thiếu và sai
    python kiem_con_vat.py mau <i> <n>      phần i trong n phần của mọi mẫu, đủ độ mịn
    python kiem_con_vat.py chon <i> <n>     phần i trong n phần của mọi lựa chọn trong bảng, lưới thưa"""
import json, os, re, sys
NGUON = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'nguon'); sys.path.insert(0, NGUON)
import numpy as np
import bpy, chung, con_vat as C, xuat_nhanh
from mathutils import Euler, Matrix, Vector
xuat_nhanh.che_do_nhe()
NGON = [f'ngon_{n}_{b}_{i}' for n in ('cai', 'tro', 'giua', 'ut') for b in 'TP' for i in (1, 2)]
THAN = ['hong', 'lung', 'nguc', 'co', 'dau']; TAY = [f'{n}_{b}' for n in ('vai', 'khuyu', 'co_tay', 'ban_tay') for b in 'TP']; CHAN = [f'{n}_{b}' for n in ('hang', 'goi', 'co_chan', 'mui_chan') for b in 'TP']
CAN = {'hai_chan': THAN+TAY+CHAN, 'bon_chan': THAN+TAY+CHAN, 'ca': THAN, 'ran': THAN+[f'duoi_{i}' for i in range(1, 5)]}
CHUAN = re.compile(r'^(hong|lung|nguc|co|dau|(vai|khuyu|co_tay|ban_tay|hang|goi|co_chan|mui_chan|tai|vay)_[TP]|ngon_(cai|tro|giua|ut)_[TP]_[12]|duoi_[1-4]|canh_[TP]_[12]|phu_\w+)$')


def dinh(tap, k='co'): x = np.empty(len(tap)*3); tap.foreach_get(k, x); return x.reshape(-1, 3)


def xoay(kq, dang):
    """Ma trận mỗi khớp cho một dáng (độ, trục cha)."""
    G = {}
    def g(n):
        if n not in G:
            p = Vector(kq['khop'][n]); L = Matrix.Translation(p) @ Euler([np.radians(a) for a in dang.get(n, (0, 0, 0))]).to_matrix().to_4x4() @ Matrix.Translation(-p); c = kq['cha'][n]; G[n] = g(c) @ L if c else L
        return G[n]
    return {n: np.array(g(n)) for n in kq['khop']}


def nan(v, w, G): return sum(x[:, None]*(v @ G[j][:3, :3].T+G[j][:3, 3]) for j, x in w.items())


def kiem(kq, day_du=True):
    ten = kq['ten']; J, cha = kq['khop'], kq['cha']; assert kq['loai'] in CAN and set(CAN[kq['loai']]) <= set(J), f'{ten}: thiếu khớp'
    assert all(CHUAN.match(n) for n in J), f'{ten}: tên khớp lạ {[n for n in J if not CHUAN.match(n)]}'; assert set(J) == set(cha) and cha['hong'] is None and all(c in J for n, c in cha.items() if n != 'hong'), f'{ten}: khớp cha'
    for n in J:
        k, i = n, 0
        while cha[k]: k = cha[k]; i += 1; assert i < 30, f'{ten}: khớp cha quay vòng'
        if '_T' in n: q = n.replace('_T', '_P'); assert q in J and np.allclose(A(J[q])*(-1, 1, 1), J[n], atol=1e-6), f'{ten}: {n} không đối xứng'
    if kq['goc_loai'] in ('hai_chan', 'con_trung', 'chim'): assert set(NGON) - {f'ngon_cai_{b}_{i}' for b in 'TP' for i in (1, 2)} <= set(J)
    for o, w in kq['da']:
        W = np.stack(list(w.values()), 1); v = dinh(o.data.vertices); assert W.shape[0] == len(v) and set(w) <= set(J) and np.isfinite(v).all(); assert abs(W.sum(1)-1).max() < 1e-3 and W.min() >= 0 and (W > 0).sum(1).max() <= 4, f'{ten}: trọng số của {o.name}'
        assert np.allclose(np.array(o.matrix_world), np.eye(4)), f'{ten}: lưới da phải nằm ở gốc'
    o, w = kq['da'][0]; me = o.data; v = dinh(me.vertices); t = np.empty(len(me.polygons)*3, 'i'); me.polygons.foreach_get('vertices', t); t = t.reshape(-1, 3)
    if day_du: tong = sum(len(q.data.polygons) for q, _ in kq['da']); assert 14000 <= tong <= 42000, f'{ten}: {tong} tam giác'
    e = np.sort(np.r_[t[:, :2], t[:, 1:], t[:, [2, 0]]], 1); _, so = np.unique(e, axis=0, return_counts=True); ho = (so != 2).sum(); assert ho <= 12, f'{ten}: lưới hở {ho} cạnh'
    assert v[:, 2].min() > -.03*np.ptp(v[:, 2]), f'{ten}: chìm đất {v[:, 2].min():.3f}'
    if kq['loai'] != 'ca': assert v[:, 2].min() < .04*np.ptp(v[:, 2]), f'{ten}: hở đất'
    # miệng: há thì cằm xuống, trán đứng yên; khoá hình chỉ động tới đầu
    B = me.shape_keys.key_blocks; assert {'ham', 'cuoi', 'buon', 'tron', 'chu_o'} <= set(B.keys()); d = dinh(B['ham'].data)-v; cao = J['dau'][2]; k = np.ptp(v[w['dau'] > .9], axis=0)[0]
    assert d[:, 2].min() < -.04*k and d[:, 2].max() < .035*k, f'{ten}: hàm dưới không mở'; assert np.linalg.norm(d[w['dau'] < .02], axis=1).max(initial=0) < 1e-6, f'{ten}: há miệng kéo cả thân'
    for b in B[1:]: assert np.isfinite(dinh(b.data)).all() and b.id_data.animation_data.drivers.find(f'key_blocks["{b.name}"].value') is not None
    assert all(n in kq['mat'] for n in 'may cuoi ham tron nham_mat nhin_x nhin_z buon'.split()) and (kq['mat'], 'dau') in kq['cung'] and all(j in J for _, j in kq['cung'])
    # gập từng khớp: không cạnh nào bị xé
    a, b = e[:, 0], e[:, 1]; L = np.linalg.norm(v[a]-v[b], axis=1); g = L > np.median(L)*.5; T = xoay(kq, {}); assert np.allclose(nan(v, w, T), v, atol=2e-3)
    for n, r in {'khuyu_T': (0, 0, 100), 'goi_T': (100, 0, 0), 'hang_T': (-80, 0, 0), 'vai_T': (0, 70, 0), 'dau': (0, 0, 40), 'ngon_giua_T_1': (0, 70, 0), 'duoi_2': (0, 0, 40)}.items():
        if n == 'hang_T' and (kq.get('vay') or kq['goc_loai'] == 'ech'): r = (-35, 0, 0)      # váy trải theo hai đùi; ếch ngồi đã gập đùi sẵn
        if n not in J or n.startswith('goi') and kq['goc_loai'] == 'ech': continue
        x = nan(v, w, xoay(kq, {n: r})); D = np.linalg.norm(x[a]-x[b], axis=1)-L; gioi = .085*(np.ptp(v, axis=0).max()); assert D[g].max() < gioi, f'{ten}: gập {n} xé da {D[g].max():.3f} m'


A = np.array
def moi(): chung.canh_moi(); return chung.bo_suu_tap('KIEM')
def dung(ct, mat_do=1.): c = moi(); kq = C.dung(ct, c, mat_do); bpy.context.view_layer.update(); return kq


def kiem_ba_sung(ct):
    """Ba sừng: đúng ba cái (hai trên mắt, một trên mũi), gắn ở nửa đầu trên, không che mắt, không đâm vào hàm dưới khi há miệng."""
    kq = dung(ct, .6); ds = [o for o in kq['mat'].children_recursive if o.type == 'MESH']; tim = lambda ten: next((o for o in ds if o.name.split('.')[0].endswith(ten)), None); o = tim('_sung'); assert o, f"{ct['ten']}: không có sừng"
    w = lambda o: np.c_[dinh(o.data.vertices), np.ones(len(o.data.vertices))]@np.array(o.matrix_world).T[:, :3]; me = o.data; cha = list(range(len(me.vertices)))
    def goc(i):
        while cha[i] != i: cha[i] = cha[cha[i]]; i = cha[i]
        return i
    for a, b in (e.vertices for e in me.edges): cha[goc(a)] = goc(b)
    V = w(o); nh = A([goc(i) for i in range(len(V))]); S = [V[nh == k] for k in np.unique(nh)]; assert len(S) == 3, f"{ct['ten']}: có {len(S)} sừng, phải là ba"
    mt = [w(tim('_mat_'+t)) for t in 'TP']; tam = [(v.min(0)+v.max(0))/2 for v in mt]; r = np.ptp(mt[0], axis=0).max()/2; mui = min(S, key=lambda s: abs(s[:, 0].mean())); tren = [s for s in S if s is not mui]
    assert abs(mui[:, 0].mean()) < .1*r and mui[:, 1].mean() < tam[0][1]-r and {np.sign(s[:, 0].mean()) for s in tren} == {1., -1.} and all(s[:, 2].min() > tam[0][2]+.6*r and s[:, 2].max() > mui[:, 2].max() for s in tren), f"{ct['ten']}: sừng đặt sai chỗ"
    for s in S:      # nhìn thẳng và chếch 30 độ hai bên: sừng không đè lên tròng mắt
        for g in np.radians((-30, 0, 30)):
            h = A((np.cos(g), np.sin(g), 0)); k = A((np.sin(g), -np.cos(g), 0)); assert all(((np.hypot((s-c)@h, s[:, 2]-c[2]) < .55*r) & ((s-c)@k > 0)).sum() == 0 for c in tam), f"{ct['ten']}: sừng che mắt khi nhìn chếch {np.degrees(g):.0f} độ"
    da, b = kq['da'][0][0], kq['da'][0][0].data.shape_keys.key_blocks; v = dinh(da.data.vertices); d = np.linalg.norm(dinh(b['ham'].data)-v, axis=1); ha = (dinh(b['ham'].data))[d > .2*d.max()]; assert np.linalg.norm(mui[:, None]-ha[None, ::2], axis=2).min() > .05*r, f"{ct['ten']}: há miệng chạm sừng mũi"


if __name__ == '__main__':
    kieu = sys.argv[1] if len(sys.argv) > 1 else 'nhanh'; M = C.mau_san(); assert len(M) >= 24 and C.MAU.keys() == M.keys() and len({m['ma'] for m in M.values()}) == len(M)
    if kieu == 'nhanh':
        kiem_ba_sung(M['Khủng Long Ba Sừng'])
        for l in C.bang(): kiem(dung(next(m for m in M.values() if m['loai'] == l), .6), False)
        kiem(dung({}, .6), False); kiem(dung({'ma': '../x y', 'loai': 'la_lung', 'gia_tri': {'cao': 1e9, 'duoi': 7, 'mau_chinh': 'do', 'than_beo': None, 'tai': 'khong_co'}}, .6), False)
        c = moi(); a, b = (C.dung(dict(M['Vịt Vàng'], ma=k), c, .35) for k in ('hai_a', 'hai_b')); a['mat']['ham'] = 1.; bpy.context.view_layer.update(); x, y = (q['da'][0][0].evaluated_get(bpy.context.evaluated_depsgraph_get()).data.shape_keys or q['da'][0][0].data.shape_keys for q in (a, b)); assert not {q.name for q in a['cot'].all_objects} & {q.name for q in b['cot'].all_objects}
        do = {q['ma']: q['do']['cao'] for q in (dung(dict(M['Vịt Vàng'], gia_tri=dict(M['Vịt Vàng']['gia_tri'], cao=h), ma=f'v{h}'), .35) for h in (1, 2))}; assert abs(do['v2']/do['v1']-2) < .02, 'chiều cao phải theo công thức'
    else:
        i, n = int(sys.argv[2]), int(sys.argv[3])
        if kieu == 'mau': ds = [(m, 1.) for m in M.values()]
        else:
            ds = []
            for l, b in C.bang().items():
                goc = next(m for m in M.values() if m['loai'] == l); nen = {t['ma']: t['mac_dinh'] for t in b['truong']}
                rieng = {t['ma'] for t in C.bang()['hai_chan']['truong']} if l != 'hai_chan' else set()
                for t in b['truong']:
                    if t['ma'] in rieng and t['nhom'] != 'Thân hình': continue      # mặt mũi, đồ đeo đã thử ở loại đầu
                    gt = [c['ma'] for c in t['chon'] if c['ma'] != t['mac_dinh']] if t['kieu'] == 'chon' else [t['min'], t['max']] if t['kieu'] == 'so' else [not t['mac_dinh']] if t['kieu'] == 'bat' else []
                    if t["ma"] == "giong": gt = []
                    them = {'nga': {'mom': 'voi'}, 'canh_to': {'canh': 'chim'}}.get(t['ma'], {})
                    for x in gt: ds.append((dict(ma='thu', loai=l, ten=f'{l} {t["ma"]}={x}', gia_tri={**nen, **them, t['ma']: x}), .6))
        loi = []
        for ct, md in ds[i::n]:
            try: kiem(dung(ct, md), md == 1.)
            except Exception as e: loi.append(f"{ct['ten']}: {type(e).__name__} {e}"); print('HỎNG', loi[-1], flush=True)
        print(len(ds[i::n]), 'con,', len(loi), 'hỏng')
        if loi: sys.exit(1)
    print('ok')
