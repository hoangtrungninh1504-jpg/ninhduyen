"""Xem thử người nặn bằng mã, vẽ bằng chính máy vẽ nhanh của app (cần NTV_TRINH_DUYET, node).

    python app/test/xem_nguoi.py ra.png '{"nguoi":[{"ct":{...} | "mau":"mã", "dang":"tên dáng", "net":{...}, "xoay":độ}], "goc":[x, y], "khung":"nguoi|mat", ...}'

Bộ xoay khớp ở đây chỉ để thử: trộn ma trận theo trọng số (LBS), góc theo trục cha, thứ tự X rồi Y rồi Z."""
import sys, os, json, math, subprocess, tempfile, time
G = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.join(G, 'nguon'))
from chung import *
import nguoi, xuat_nhanh, hieu_ung
from types import SimpleNamespace as NS

def R(g):
    x, y, z = (math.radians(a) for a in g); c, s = math.cos, math.sin
    return np.array([[c(z), -s(z), 0], [s(z), c(z), 0], [0, 0, 1]])@np.array([[c(y), 0, s(y)], [0, 1, 0], [-s(y), 0, c(y)]])@np.array([[1, 0, 0], [0, c(x), -s(x)], [0, s(x), c(x)]])

TAY_XUOI = {'vai_T': (0, 74, 0), 'vai_P': (0, -74, 0), 'khuyu_T': (0, 0, -14), 'khuyu_P': (0, 0, 14), **{f'ngon_{n}_{b}_{i}': (0, s*(16 if i == 1 else 22), 0) for n in ('tro', 'giua', 'nhan', 'ut') for b, s in (('T', 1), ('P', -1)) for i in (1, 2)}}
def nam(b, k=1.): s = 1 if b == 'T' else -1; return {**{f'ngon_{n}_{b}_{i}': (0, s*(80 if i == 1 else 95)*k, 0) for n in ('tro', 'giua', 'nhan', 'ut') for i in (1, 2)}, f'ngon_cai_{b}_1': (0, s*35*k, s*30*k), f'ngon_cai_{b}_2': (0, 0, s*45*k)}
DANG = {
    'T': {}, 'dung': TAY_XUOI,
    'xom': {**TAY_XUOI, 'hong': (8, 0, 0), 'lung': (14, 0, 0), 'nguc': (10, 0, 0), 'hang_T': (-118, 0, 14), 'hang_P': (-118, 0, -14), 'goi_T': (128, 0, 0), 'goi_P': (128, 0, 0), 'co_chan_T': (-22, 0, 0), 'co_chan_P': (-22, 0, 0), 'vai_T': (0, 50, -55), 'vai_P': (0, -50, 55), 'khuyu_T': (0, 0, -50), 'khuyu_P': (0, 0, 50), 'dau': (-20, 0, 0)},
    'gio_tay': {'vai_T': (0, -72, 0), 'vai_P': (0, 72, 0), 'khuyu_T': (0, -12, 0), 'khuyu_P': (0, 12, 0), 'dau': (-12, 0, 0)},
    'van': {**TAY_XUOI, 'lung': (0, 0, 28), 'nguc': (4, 0, 30), 'dau': (0, 0, 35), 'vai_T': (0, 40, -40), 'vai_P': (0, -55, -30), 'khuyu_T': (0, 0, -80), 'khuyu_P': (0, 0, 60)},
    'da_chan': {**TAY_XUOI, 'hang_T': (-95, 0, 0), 'goi_T': (8, 0, 0), 'co_chan_T': (15, 0, 0), 'lung': (-8, 0, 0), 'vai_T': (0, 20, 20), 'vai_P': (0, -25, 60), 'khuyu_P': (0, 0, 70), 'goi_P': (12, 0, 0), 'hang_P': (-6, 0, 0)},
    'chay': {**TAY_XUOI, 'hong': (10, 0, 0), 'hang_T': (-70, 0, 0), 'goi_T': (85, 0, 0), 'hang_P': (28, 0, 0), 'goi_P': (60, 0, 0), 'co_chan_P': (25, 0, 0), 'mui_chan_P': (-25, 0, 0), 'vai_T': (45, 70, 0), 'khuyu_T': (0, 0, -95), 'vai_P': (-40, -70, 0), 'khuyu_P': (0, 0, 95), 'lung': (0, 0, 8)},
    'ngoi': {**TAY_XUOI, 'hang_T': (-90, 0, 6), 'hang_P': (-90, 0, -6), 'goi_T': (90, 0, 0), 'goi_P': (90, 0, 0), 'vai_T': (0, 62, -30), 'vai_P': (0, -62, 30), 'khuyu_T': (0, 0, -45), 'khuyu_P': (0, 0, 45)},
    'khoanh': {**TAY_XUOI, 'vai_T': (0, 60, -45), 'vai_P': (0, -60, 45), 'khuyu_T': (0, 0, -115), 'khuyu_P': (0, 0, 115)},
    'cui': {**TAY_XUOI, 'hong': (30, 0, 0), 'hang_T': (-40, 0, 0), 'hang_P': (-40, 0, 0), 'lung': (25, 0, 0), 'nguc': (20, 0, 0), 'goi_T': (12, 0, 0), 'goi_P': (12, 0, 0), 'vai_T': (0, 20, -70), 'vai_P': (0, -20, 70), 'dau': (-30, 0, 0)},
    'cam': {**TAY_XUOI, 'vai_P': (0, -62, 30), 'khuyu_P': (0, 0, 118), 'co_tay_P': (-85, 0, 0), **nam('P')},
    'quay_dau': {**TAY_XUOI, 'co': (8, 0, 20), 'dau': (14, 0, 32)},
    'xoac': {**TAY_XUOI, 'hang_T': (0, -42, 0), 'hang_P': (0, 42, 0), 'vai_T': (0, -30, 0), 'vai_P': (0, 30, 0)},
}

def the(khop, cha, dang, doi_=(0, 0, 0)):
    """Ma trận thế giới của từng khớp và ma trận đưa điểm dáng gốc sang dáng mới."""
    M = {}
    def tinh(k):
        if k in M: return M[k]
        L = np.eye(4); L[:3, :3] = R(dang.get(k, (0, 0, 0))); p = np.array(khop[k], float); c = cha.get(k)
        if c: C = tinh(c); L[:3, 3] = p-np.array(khop[c], float); M[k] = C@L
        else: L[:3, 3] = p+np.array(doi_); M[k] = L
        return M[k]
    for k in khop: tinh(k)
    if 'vay_0_1' in khop:      # khung váy tính theo đùi như trong phim
        G = nguoi.xoay_vay(khop, M['hong'][:3, :3], {k: M[k][:3, 3] for k in khop}, set(khop))
        for k in sorted(G, key=lambda k: k[-1]): L = np.eye(4); L[:3, :3] = G[k]; c = cha[k]; L[:3, 3] = M[c][:3, 3]+M[c][:3, :3]@(np.array(khop[k], float)-np.array(khop[c], float)); M[k] = L
    return {k: m@np.block([[np.eye(3), -np.array(khop[k], float)[:, None]], [np.zeros((1, 3)), np.ones((1, 1))]]) for k, m in M.items()}

def dat_dang(nv, dang, G0=np.eye(4), dat_dat=True):
    """Áp dáng lên lưới (sửa hẳn đỉnh). Trả về vị trí đỉnh mới của từng lưới."""
    D = the(nv['khop'], nv['cha'], dang); ra = []
    def lay(o): v = np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co', v); return v.reshape(-1, 3)
    for o, w in nv['da']:
        v = np.c_[lay(o), np.ones(len(o.data.vertices))]; q = np.zeros((len(v), 3))
        for k, x in w.items(): q += np.asarray(x, float)[:, None]*(v@D[k][:3].T)
        ra.append(q)
    z = min([q[:, 2].min() for q in ra]) if dat_dat and ra else 0; S = np.eye(4); S[2, 3] = -z; S = G0@S
    from mathutils import Matrix
    for (o, w), q in zip(nv['da'], ra): o.data.vertices.foreach_set('co', (q@S[:3, :3].T+S[:3, 3]).ravel()); o.data.update()
    xong = set()
    for o, k in nv['cung']:
        r = o.parent if o.parent else o
        if r.name in xong: continue
        xong.add(r.name); r.matrix_world = Matrix((S@D[k]).tolist())@r.matrix_basis
    return S, D

def ve(ds, tep, may, dich, fov=30, rong=1400, cao=900, nen=(.62, .80, .95), dat=(.42, .52, .40)):
    """ds: [(ct, dáng, nét, xoay độ, (x, y))]."""
    s = canh_moi(); cot = bo_suu_tap('NV'); nvs = []; so = []
    for i, (ct, dang, net, xoay, cho) in enumerate(ds):
        t = time.time(); nv = nguoi.dung({**ct, 'ma': f"{ct.get('ma', 'n')}{i}"}, cot); tg = time.time()-t; tam = sum(len(o.data.loop_triangles) or (o.data.calc_loop_triangles() or len(o.data.loop_triangles)) for o in {o.name: o for o, _ in [*nv['da'], *nv['cung']] if o.type == 'MESH'}.values()); so.append((ct.get('ten'), tam, round(tg, 1)))
        G0 = np.eye(4); G0[:3, :3] = R((0, 0, xoay)); G0[:3, 3] = (*cho, 0); dat_dang(nv, {**(DANG[dang] if isinstance(dang, str) else dang)}, G0)
        for k, x in (net or {}).items(): nv['mat'][k] = float(x)
        nvs.append(nv)
    w = bpy.data.worlds.new('W'); s.world = w; w.use_nodes = True; b = w.node_tree.nodes['Background']; b.inputs[0].default_value = (*nen, 1); b.inputs[1].default_value = .7
    mat_troi(42, -32, 2.5, (1, .95, .88)); me = mesh('San', [(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [(0, 1, 2, 3)], [vat_lieu('San', dat, .9)]); vat_the('San', me, s.collection)
    m = may_quay(may, dich); m.data.sensor_fit = 'VERTICAL'; m.data.angle = math.radians(fov); bpy.context.view_layer.update()
    P = NS(hoan_tat=lambda: None, hinh_goc=[(1, None)], so_khung=1, cot=cot, may_luc=None, _tk=None, _tt_troi=None, gio=lambda t: t, cu_hien=lambda: [dict(khung=0)], nv=[NS(xe=nv['mat'], mat=nv['mat'], _vi_tri=lambda t: (NS(z=0.),)) for nv in nvs]); hieu_ung.xuat = lambda *a: None
    tm = tempfile.mkdtemp(prefix='ntv_ng_'); xuat_nhanh.xuat_canh(P, tm, rong, cao); tep = os.path.abspath(tep)
    js = f"import {{veNhanh}} from {json.dumps('file://'+os.path.join(G, 'app', 've_nhanh.mjs'))}; await veNhanh({{thuMucCanh:{json.dumps(tm)},tepRa:{json.dumps(tep)},rong:{rong},cao:{cao},tong:1,anhTai:1,hanMoMs:120000,hanKhungMs:240000}}); process.exit(0)"
    r = subprocess.run(['node', '--input-type=module', '-e', js], capture_output=True, text=True); print(so, r.stderr[-600:] if r.returncode else 'ok', flush=True)
    import shutil; shutil.rmtree(tm, True)

if __name__ == '__main__':
    tep, j = sys.argv[1], json.loads(sys.argv[2]); ds = []; n = j['nguoi']; kc = j.get('cach', 1.1)
    for i, a in enumerate(n): ds.append(({**(nguoi.MAU[a['mau']] if 'mau' in a else {}), **a.get('ct', {})}, a.get('dang', 'dung'), a.get('net'), a.get('xoay', 0), a.get('cho', ((i-(len(n)-1)/2)*kc, 0))))
    d = j.get('dich', [0, 0, .85]); x = j.get('may', [0, -6, 1.1]); ve(ds, tep, x, d, j.get('fov', 24), *j.get('co', [1400, 900]))
