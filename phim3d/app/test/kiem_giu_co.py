"""Lên, ngồi, xuống xe có mui: người giữ nguyên cỡ suốt; ngồi thì đầu, tóc, sừng nằm trong xe, không lọt thì app phải nhắc rõ. Đo trên lưới thật sau khi dựng phim.
    python kiem_giu_co.py [xe...]      -> bảng số đo; mã thoát khác 0 là hỏng"""
import os, sys
sys.path.insert(0, os.environ.get('NTV_NGUON') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import bpy, numpy as np
import xuat_nhanh; xuat_nhanh.che_do_nhe()
import phim, dien_vien, len_xe as LX
from mathutils import Vector
from mathutils.bvhtree import BVHTree

AI = ('anh_tuan', 'co_lan', 'ong_noi', 'Hươu Cao Ráo', 'Gấu Nâu Bự', 'rb_tivi')
XE = {'lam_lam': ('lai', 'sau'), 'bac_buyt': ('lai', 'sau'), 'cuu_hoa': ('lai', 'sau'), 'ben_ut': ('lai', 'ben'), 'canh_sat': ('lai', 'sau'), 'cuu_thuong': ('ben', 'sau'), 'may_xuc': ('lai',), 'tau_hoa': ('lai',), 'may_bay': ('lai', 'sau'), 'thuyen': ('lai',)}
def dinh(o, dg): e = o.evaluated_get(dg); a = np.empty(len(e.data.vertices)*3, 'f'); e.data.vertices.foreach_get('co', a); M = np.array(e.matrix_world); return a.reshape(-1, 3)@M[:3, :3].T+M[:3, 3]

loi = []
for k in sys.argv[1:] or XE:
    for dot in range(0, len(AI), 3):
        nhac = []; phim.canh_bao = dien_vien.canh_bao = nhac.append; p = phim.Phim('phong', giay=5); nhom = []
        for i, (c, n) in enumerate((c, n) for c in XE[k] for n in AI[dot:dot+3]):
            s = 30+12*i; x = p.them(k, s=s, lan=0, toc_do=0); cx, cy = LX.cac_cho(x)[c]['cua']; a = p.dien_vien(n, s=s-cy, ngang=cx); t = a.len_xe(.1, x, c); d = a.xuong_xe(t+.5); nhom.append((c, n, x, a, t, d))
        p.may_dung(p.ven_duong(20, 8, 4), p.ven_duong(30, 0, 1), 30); p.hoan_tat(); sc = bpy.context.scene; co = {i: [] for i in range(len(nhom))}
        for f in range(4, p.so_khung+1, 1):      # mọi khung: cỡ thật của cả người
            sc.frame_set(f)
            for i, q in enumerate(nhom): co[i].append(np.linalg.norm(np.array(q[3].xe.matrix_world)[:3, :3], axis=0))
        for i, (c, n, x, a, t, d) in enumerate(nhom):
            sc.frame_set(int((t+.3)*24)+1); dg = bpy.context.evaluated_depsgraph_get(); ten = f'{k} {c} {a.ten}'; S = np.array(co[i])/co[i][0]; be = float(S.prod(1).min()**(1/3)); lon = float(S.prod(1).max()**(1/3))
            vo = [o for o in x.xe.children_recursive if o.type == 'MESH' and o.name.split('.')[0].endswith('_VO')]; X = a.X; P = a._dung_san(); j = int((t+.3)*24)+1; goc = Vector(a.vet[min(j, len(a.vet)-1)]['P']); ho = 0.
            V = np.concatenate([dinh(o, dg) for o in dict.fromkeys([*a.luoi, *(o for o in a.t.dau_vat if len(o.data.polygons) > 60)])]); M = np.array(a.ox.evaluated_get(dg).matrix_world); R = P['R']; co_ = M[:3, :3]@R.P[j, X.so('dau')]+M[:3, 3]; V = V[V[:, 2] > co_[2]]; V = V[::max(1, len(V)//1500)]
            for o in vo:
                cay = BVHTree.FromObject(o, dg); I = o.evaluated_get(dg).matrix_world.inverted(); g = I@Vector(co_)
                for v in V: q = I@Vector(v)-g; l = q.length; h = cay.ray_cast(g, q/l, l) if l > .02 else (None,); ho = max(ho, l-h[3] if h[0] is not None else 0.)
            bao = any(a.ten in s and 'chạm nóc' in s for s in nhac); print(f'{ten:36} cỡ {be:.2f} tới {lon:.2f}   đầu qua vỏ xe {ho*100:4.1f} cm {"(app có nhắc)" if bao else ""}', flush=True)
            if be < .97 or lon > 1.03: loi.append(f'{ten}: người đổi cỡ, {be*100:.0f} tới {lon*100:.0f}% lúc lên, ngồi, xuống')
            if ho > .05 and not bao: loi.append(f'{ten}: đầu thò ra ngoài vỏ xe {ho*100:.0f} cm mà app không nhắc')
print('\n'.join(loi) or 'ĐẠT'); sys.exit(bool(loi))
