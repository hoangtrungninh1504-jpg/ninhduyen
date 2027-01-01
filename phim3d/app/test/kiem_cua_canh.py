"""Cánh cửa xe quay mà có người đứng cạnh: người đang đứng trong tầm cánh, người vừa xuống còn đứng đó lúc xe sắp chạy, hai người chờ hai cửa liền nhau. Không cánh nào được xuyên qua ai.
    python kiem_cua_canh.py [xe...]      -> số đo từng cảnh; mã thoát khác 0 là hỏng"""
import os, sys
sys.path.insert(0, os.environ.get('NTV_NGUON') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import bpy, numpy as np
import xuat_nhanh; xuat_nhanh.che_do_nhe()
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import phim, dien_vien, cua_xe as C, len_xe as LX

def dinh(o, dg): e = o.evaluated_get(dg); a = np.empty(len(e.data.vertices)*3, 'f'); e.data.vertices.foreach_get('co', a); M = np.array(e.matrix_world); return a.reshape(-1, 3)@M[:3, :3].T+M[:3, 3]
def le(cay, w, h):
    n = 0
    while (c := cay.ray_cast(w, h))[0] is not None and n < 40: n += 1; w = c[0]+h*1e-4
    return n % 2 == 1
def trong_canh(o, V, dg):
    """Phần trăm điểm của người nằm trong khối cánh cửa, sâu hơn 1 cm."""
    cay = BVHTree.FromObject(o, dg); I = np.array(o.evaluated_get(dg).matrix_world.inverted()); W = V@I[:3, :3].T+I[:3, 3]; g = np.array(o.bound_box); W = W[((W > g.min(0)) & (W < g.max(0))).all(1)]
    return 100*sum(cay.find_nearest(w)[3] > .01 and le(cay, w, Vector((.97, .11, .21))) and le(cay, w, Vector((-.13, -.98, .17))) for w in map(Vector, W))/len(V)

nhac = []; phim.canh_bao = lambda c: nhac.append(c); dien_vien.canh_bao = phim.canh_bao; loi = []
def chay(ten, p, nhom):
    """nhom: [(tên cảnh, xe, những người quanh xe)]"""
    p.may_dung(p.ven_duong(50, 8, 4), p.ven_duong(70, 0, 1), 30); p.hoan_tat(); sc = bpy.context.scene; te = {}
    for f in range(3, p.so_khung+1, 2):
        dg = None
        for t, x, ng in nhom:
            sc.frame_set(f) if dg is None else None; dg = dg or bpy.context.evaluated_depsgraph_get()
            for o in x.xe.children_recursive:
                if '_CUAVO_' not in o.name: continue
                k = o.name.split('.')[0].split('_CUAVO_')[1]; v = float(x.xe['cua_'+(C.CUA[p._kieu_xe(x)][k]['nut'] or k)])
                if v < .02: continue
                for n in ng:
                    if (r := trong_canh(o, np.concatenate([dinh(q, dg)[::7] for q in n.luoi]), dg)) > te.get(t, (0.,))[0]: te[t] = round(r, 1), round((f-1)/24, 2), n.ten, k
    for t, _, _ in nhom:
        e = te.get(t, (0.,)); print(f'{t:34} nằm trong cánh nhiều nhất {e}', flush=True)
        if e[0] > 1: loi.append(f'{t}: giây {e[1]} có {e[0]}% người {e[2]} nằm trong cánh cửa {e[3]}')

for k in sys.argv[1:] or ('canh_sat', 'cuu_hoa', 'lam_lam', 'ben_ut', 'cuu_thuong', 'may_xuc', 'bac_buyt'):
    cho = [c for c in C.CHO_CUA[k] if c in ('lai', 'sau', 'ben')]; cho = cho[:2]
    # người đứng cạnh, trong tầm cánh: ba chỗ đứng quanh bản lề
    p = phim.Phim('phong', giay=7); nhom = []; i = 0
    for c in cho:
        y, l, chieu, b, goc = C.ban_le(k, c)[0]
        for u, g in ((.55, goc*.95), (.9, goc*.7), (.8, goc*.35)):
            s = 25+13*i; x = p.them(k, s=s, lan=0, toc_do=0); h = float(x._do()['hi'][0]); cx, cy = LX.cac_cho(x)[c]['cua']; a = p.dien_vien('anh_tuan', s=s-cy+3.2*chieu*-1, ngang=cx*1.5)
            q = np.array((b*h*.94, y))+max(.5, u*l)*np.array((b*np.sin(g), chieu*np.cos(g))); be = p.dien_vien('be_na', s=s-float(q[1]), ngang=float(q[0])+b*.05); a.len_xe(.6, x, c); nhom.append((f'{k} {c}, đứng cạnh chỗ {i%3+1}', x, [a, be])); i += 1
    chay(k, p, nhom)
    # vừa xuống còn đứng đó thì xe chạy, sớm và rất sớm
    p = phim.Phim('phong', giay=6); nhom = []; nhac.clear()
    for i, (c, cham) in enumerate((c, t) for c in cho for t in (1., .2)):
        s = 25+45*i; x = p.them(k, s=s, lan=0, toc_do=0); cx, cy = LX.cac_cho(x)[c]['cua']; a = p.dien_vien(('be_na', 'anh_tuan')[i % 2], s=s-cy, ngang=cx); a.len_xe(0, x, c); d = a.xuong_xe(1); x.toc(d+cham, 0); x.toc(d+cham+1.5, 5); nhom.append((f'{k} {c}, xuống xong {cham} giây xe chạy', x, [a]))
    chay(k, p, nhom)
    if sum('vừa xuống còn đứng sát cửa' in s for s in nhac) != len(cho): loi.append(f'{k}: xe chạy quá sớm phải nhắc đúng {len(cho)} lần, có {nhac}')
p = phim.Phim('phong', giay=9); nhom = []      # bốn người cùng lên bốn cửa một lúc
for i, k in enumerate(('canh_sat', 'cuu_hoa')):
    s = 40+20*i; x = p.them(k, s=s, lan=0, toc_do=0); ng = [p.dien_vien(n, s=s+2.6-1.1*j, ngang=(2.6 if j < 2 else -2.6)) for j, n in enumerate(('anh_tuan', 'be_na', 'co_lan', 'cu_ti'))]; [n.len_xe(.2, x, c) for n, c in zip(ng, ('lai', 'sau' if k == 'canh_sat' else 'sau_2', 'ben', 'sau_2' if k == 'canh_sat' else 'sau'))]; nhom.append((f'{k}, bốn người lên bốn cửa', x, ng))
if not sys.argv[1:] or 'canh_sat' in sys.argv: chay('bốn người', p, nhom)
print('\n'.join(loi) or 'ĐẠT'); sys.exit(bool(loi))
