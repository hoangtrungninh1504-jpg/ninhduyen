"""Trẻ em, thú thấp, robot lái xe hai bánh: mông trên yên, tay nắm ghi đông, chân theo bàn đạp cả vòng; xe người lớn lái và xe không người giữ nguyên từng đỉnh.
    python kiem_xe_tre_em.py      -> dòng cuối là JSON, khoảng cách tính bằng mét"""
import json, math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import numpy as np
import xuat_nhanh; xuat_nhanh.che_do_nhe()
from mathutils.bvhtree import BVHTree
from phim import *
import len_xe as LX, tuong_tac as TT

DS = [('be_bong', None), ('be_mit_tap_bo', 'anh_tuan'), ('cu_ti', None), ('be_na', 'anh_tuan'), ('ban_bin', None), ('Thỏ Bông', 'be_bong'), ('rb_ti_tach', None), ('anh_tuan', 'be_na')]; do = {}
def lon(k, v): do[k] = round(max(do.get(k, -9), float(v)), 4)
def co(x, t): return next((o for o in x.xe.children_recursive if o.type == 'MESH' and o.name.split('.')[0].endswith('_'+t)), None)
def dinh(o, dg): e = o.evaluated_get(dg); a = np.empty(len(e.data.vertices)*3, 'f'); e.data.vertices.foreach_get('co', a); M = np.array(e.matrix_world); return a.reshape(-1, 3)@M[:3, :3].T+M[:3, 3]
def nhom(o, dau, b):
    if o.parent_type == 'BONE': return list(range(len(o.data.vertices))) if o.parent_bone.startswith(dau) and b in o.parent_bone.split('_') else []      # robot: từng khối gắn vào xương
    g = {q.index: q.name for q in o.vertex_groups}; khop = lambda n: n.startswith(dau) and (not b or b in n.split('_'))
    return [v.index for v in o.data.vertices if sum(q.weight for q in v.groups if khop(g[q.group])) > .6]
def hinh(x):
    """Mọi đỉnh của xe so với gốc xe, để so hai chiếc."""
    bpy.context.view_layer.update(); I = np.linalg.inv(np.array(x.xe.matrix_world)); ra = {}
    for o in x.xe.children_recursive:
        if o.type == 'MESH': a = np.empty(len(o.data.vertices)*3, 'f'); o.data.vertices.foreach_get('co', a); M = I@np.array(o.matrix_world); ra[o.name.split('.')[0]] = a.reshape(-1, 3)@M[:3, :3].T+M[:3, 3]
    return ra
def khac(a, b): return 9. if a.keys() != b.keys() or any(len(a[k]) != len(b[k]) for k in a) else max(float(np.abs(a[k]-b[k]).max()) for k in a)

p = Phim('phong', giay=4); ds = []
for j, k in enumerate(('xe_dap', 'xe_may')):
    trong = p.them(k, s=40, lan=j, toc_do=0); goc = hinh(trong)
    for i, (c, sau) in enumerate(DS):
        x = p.them(k, s=60+12*i, lan=j, toc_do=0); n = p.dien_vien(c, s=60+12*i); n.len_xe(0, x, 'lai')
        if sau: p.dien_vien(sau, s=60+12*i).len_xe(0, x, 'sau')
        if c == 'anh_tuan': do['nguoi_lon_'+k] = khac(goc, {t: v for t, v in hinh(x).items() if 'GAC_sau' not in t})      # be_na ngồi sau: chỉ được thêm đôi gác chân, mọi phần có sẵn của xe giữ nguyên từng đỉnh
        x.toc(0, 1.6); x.dat(0, lai=0); x.dat(.3, lai=0); x.dat(.9, lai=.5); x.dat(1.8, lai=-.5); x.dat(2.4, lai=0); ds.append((k, c, x, n))
    do['xe_trong_'+k] = khac(goc, hinh(trong))
p.may_dung(p.ven_duong(50, 8, 4), p.ven_duong(70, 0, 1), 30); p.hoan_tat(); sc = bpy.context.scene
for t in np.arange(.2, 3.4, .2):      # 1,6 m/giây: hơn một vòng đạp (khoảng 2,9 giây)
    sc.frame_set(round(t*24)+1); dg = bpy.context.evaluated_depsgraph_get()
    for k, c, x, n in ds:
        m = f'{k}/{c}'; cay = lambda o: (BVHTree.FromObject(o, dg), o.evaluated_get(dg).matrix_world.inverted())
        def gan(o, dau, b):
            T, I = cay(o); ra = [T.find_nearest(I@Vector(V[j]))[3] for l in n.xe.children_recursive if l.type == 'MESH' for J in [nhom(l, dau, b)] if J for V in [dinh(l, dg)] for j in J[::3]]; return min(ra)
        for b in 'TP':
            lon('tay '+m, gan(co(x, 'TAYLAI0_LUOI'), ('ngon_', 'ban_tay', 'co_tay'), b))
            if k == 'xe_dap': lon('chan '+m, gan(co(x, f'GUOC_{b}') or co(x, f'BANDAP_{b}_LUOI'), ('co_chan', 'mui_chan', 'ban_chan'), b))
        # yên: khớp hông hạ xuống mặt ngồi phải nằm trên mặt yên, không ngồi ngoài mũi yên
        th = LX._than_xe(x).evaluated_get(dg).matrix_world; N = n.chuyen_xe[0].ngoi(); Y = dinh(co(x, 'YEN'), dg); W = np.array(th.inverted()); Y = Y@W[:3, :3].T+W[:3, 3]; y = N['goc'][1]
        mat = Y[(np.abs(Y[:, 0]) < .05) & (np.abs(Y[:, 1]-y) < .04)]; lon('yen '+m, abs(mat[:, 2].max()+LX.A((.5,))[0]-N['z']) if len(mat) else 9.)
        lon('mong '+m, gan(co(x, 'YEN'), ('hong', 'hang'), b='')) if c != 'rb_ti_tach' else None
        lon('mui_yen '+m, .07-(y-Y[:, 1].min()))      # dương: sau mũi yên chưa được 7 cm
p = Phim('phong', giay=2); ngoi_sau = []      # cảnh riêng cho người ngồi sau
for j, k in enumerate(('xe_dap', 'xe_may')):
    for i, c in enumerate(('cu_ti', 'be_na', 'be_bong', 'Thỏ Bông', 'anh_tuan')): x = p.them(k, s=60+6*i, lan=j, toc_do=0); p.dien_vien('co_lan', s=60+6*i).len_xe(0, x, 'lai'); n = p.dien_vien(c, s=60+6*i); n.len_xe(0, x, 'sau'); ngoi_sau.append((k, c, x, n))
p.may_dung(p.ven_duong(50, 8, 4), p.ven_duong(70, 0, 1), 30); p.hoan_tat(); bpy.context.scene.frame_set(31)
loi = []      # người ngồi sau: gối phải gập, bàn chân trên gác, mông sát mặt yên, chân ngoài thân xe
for k, c, x, n in ngoi_sau:
    q = n._dung_san(); X = n.X; P = q['R'].P[30]; g = {}
    for b in 'TP': u, v = P[X.so('hang_'+b)]-P[X.so('goi_'+b)], P[X.so('co_chan_'+b)]-P[X.so('goi_'+b)]; g[b] = math.degrees(math.acos(float(np.clip(u@v/np.linalg.norm(u)/np.linalg.norm(v), -1, 1))))
    do[f'goi_sau {k}/{c}'] = round(max(g.values()), 1)
    if max(g.values()) > 140: loi.append(f'{c} ngồi sau {k}: chân duỗi thẳng, góc gối {max(g.values()):.0f} độ')
    if c == 'anh_tuan': 'GAC_' in str([o.name for o in x.xe.children_recursive]) and loi.append(f'{k}: người lớn ngồi sau mà xe bị lắp gác trẻ em'); continue
    gac = [o for o in x.xe.children_recursive if 'GAC_sau' in o.name]; dg = bpy.context.evaluated_depsgraph_get()
    if not gac: loi.append(f'{k}: {c} chân chưa tới gác mà không có gác trẻ em'); continue
    T_ = BVHTree.FromObject(gac[0], dg); I = gac[0].evaluated_get(dg).matrix_world.inverted(); xa = {}
    for b in 'TP': xa[b] = min(T_.find_nearest(I@Vector(V[i]))[3] for o in n.xe.children_recursive if o.type == 'MESH' for J in [nhom(o, ('co_chan', 'mui_chan', 'ban_chan'), b)] if J for V in [dinh(o, dg)] for i in J[::3])
    do[f'chan_sau {k}/{c}'] = round(max(xa.values()), 3)
    if max(xa.values()) > .02: loi.append(f'{c} ngồi sau {k}: bàn chân cách gác {max(xa.values())*100:.0f} cm')
if loi: print('\n'.join(loi)); sys.exit(1)
print(json.dumps(do, ensure_ascii=False))
