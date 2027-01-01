"""Cửa xe mở trước khi người tới, đóng kín lúc xe chạy, mở cho người xuống, đóng lại khi người đã đi; không cánh nào quét qua người.
    python kiem_cua_mo.py [--cong | --doc] [xe...]   (--cong: khúc cua gắt trong rừng, --doc: đoạn dốc trên phố)   -> in từng số đo; mã thoát khác 0 là hỏng. Không có người lên thì xe không có cánh rời."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import bpy, numpy as np
import xuat_nhanh; xuat_nhanh.che_do_nhe()
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import cua_xe as C, len_xe as LX
from phim import Phim

NGUOI = ('anh_tuan', 'be_na', 'cu_ti')
def dinh(o, dg): e = o.evaluated_get(dg); a = np.empty(len(e.data.vertices)*3, 'f'); e.data.vertices.foreach_get('co', a); M = np.array(e.matrix_world); return a.reshape(-1, 3)@M[:3, :3].T+M[:3, 3]

def le(cay, w, h):
    """Tia từ w theo hướng h cắt lưới số lần lẻ: w nằm trong khối."""
    n = 0
    while (c := cay.ray_cast(w, h))[0] is not None and n < 40: n += 1; w = c[0]+h*1e-4
    return n % 2 == 1

NOI = {'--cong': ('rung', 39), '--doc': ('pho', 433)}.get((sys.argv[1:] or [''])[0]); ds = [a for a in sys.argv[1:] if a[:2] != '--'] or list(C.CUA); loi = []; nhom = []; i = 0
q = Phim('phong', giay=2); trong = q.them(ds[0], s=60); assert not [o for o in trong.xe.children_recursive if '_CUA_' in o.name], 'không ai lên xe mà cửa đã tách rời'
p = Phim(NOI[0] if NOI else 'phong', giay=12); viec = [(k, c) for k in ds for c in C.CHO_CUA[k]]
if NOI: viec = viec[:4]      # một xe, xếp nối đuôi quanh đúng khúc đường đó
for k, cho in viec:
        S0 = NOI[1]+7*(i-(len(viec)-1)/2) if NOI else 40+12*i; x = p.them(k, s=S0, lan=0, toc_do=0); cx, cy = LX.cac_cho(x)[cho]['cua']; a = p.dien_vien(NGUOI[i % 3], s=S0-cy+(2.6 if i % 2 else -2.2), ngang=cx*1.15 if i % 2 else cx*1.9)      # người từ phía đuôi, người từ phía đầu xe đi dọc sát hông tới
        t = a.len_xe(.6, x, cho); x.toc(t+.6, 0); x.toc(t+1.2, 0 if NOI else 5); x.toc(t+2, 0 if NOI else 5); x.toc(t+2.6, 0); d = a.xuong_xe(t+3.2); a.di(d+.2, s=None, ngang=cx+np.sign(cx)*3, den=d+2); nhom.append((k, cho, x, a, t, d)); i += 1
p.may_dung(p.ven_duong(50, 8, 4), p.ven_duong(70, 0, 1), 30); p.hoan_tat(); sc = bpy.context.scene
for f in range(6, p.so_khung, 3):
    sc.frame_set(f); t = (f-1)/24; dg = None
    for k, cho, x, a, t1, d in nhom:
        r = a.chuyen_xe[0]; nut = C.nut_cua(k, cho); v = float(x.xe[nut]); ten = f'{k} {cho}'
        if r.t0 <= t <= r.t0+.5 and v < .98: loi.append(f'{ten}: giây {t:.2f} người đang nhảy vào mà cửa mới mở {v:.2f}')
        if r.t2+.05 <= t <= r.t3 and v < .98: loi.append(f'{ten}: giây {t:.2f} người đang xuống mà cửa mới mở {v:.2f}')
        if t1+.6 <= t <= t1+2.6 and v > .01: loi.append(f'{ten}: giây {t:.2f} xe đang chạy mà cửa còn mở {v:.2f}')
        if t > d+2.6 and v > .01: loi.append(f'{ten}: người đi rồi mà cửa chưa đóng ({v:.2f})')
        if v < .02: continue
        dg = dg or bpy.context.evaluated_depsgraph_get()
        canh = [o for o in x.xe.children_recursive if '_CUAVO_' in o.name and (C.CUA[k][(n := o.name.split('.')[0].split('_CUAVO_')[1])]['nut'] or n) == nut[4:]]; V = np.concatenate([dinh(o, dg)[::7] for o in a.luoi]); n = 0
        for o in canh:
            cay = BVHTree.FromObject(o, dg); I = np.array(o.evaluated_get(dg).matrix_world.inverted()); W = V@I[:3, :3].T+I[:3, 3]; g = np.array(o.bound_box); W = W[((W > g.min(0)) & (W < g.max(0))).all(1)]
            for w in map(Vector, W): n += cay.find_nearest(w)[3] > .01 and le(cay, w, Vector((.97, .11, .21))) and le(cay, w, Vector((-.13, -.98, .17)))
        if n/len(V) > .01: loi.append(f'{ten}: giây {t:.2f} (nhảy vào {r.t0:.2f}-{r.t1:.2f}, xuống {r.t2:.2f}-{r.t3:.2f}) {n/len(V)*100:.1f}% người {a.ten} nằm trong cánh cửa')
print(len(nhom), 'cửa;', 'ĐẠT' if not loi else '\n'.join(loi)); sys.exit(1 if loi else 0)
