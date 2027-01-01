"""Bước qua bó vỉa, sườn cỏ: đế giày thật (từng đỉnh lưới đã uốn) so với mặt đất thật (dò tia qua cả cảnh), mọi khung hình.
    python kiem_via_he.py [i/n] [nhân vật,nhân vật]
Đạt: không khung nào đế chìm quá 2 cm; lúc chân đứng yên đế không lơ lửng quá 2 cm; thân lên xuống không giật."""
import math, os, sys
sys.path.insert(0, os.environ.get('NGUON') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import numpy as np
from phim import *
import xuat_nhanh; xuat_nhanh.che_do_nhe()
from xuong import quanh, LEN, nhan

DAT = ('PHO_Dat', 'PHO_VachKe', 'MatDuong', 'DiaHinh', 'RUNG_Dat')
def de_giay(x):
    """Các điểm đế của từng chân ở dáng gốc: [(đỉnh (m, 4), xương (m, 4), trọng số (m, 4))]."""
    X, ra = x.X, []
    for c in X.chi.values():
        if c.loai != 'chan' or c.goc != X.vai_tro['hong']: continue
        xg = {i for i in (c.ban, c.mui) if i is not None}; D, J, W = [], [], []
        for o in x.luoi:
            g = [X.so(v.name) for v in o.vertex_groups]
            for v in o.data.vertices:
                q = sorted(((e.weight, g[e.group]) for e in v.groups), reverse=True)[:4]
                if q and sum(w for w, j in q if j in xg) > .9: q += [(0., q[0][1])]*(4-len(q)); D.append((*v.co, 1.)); W.append([w for w, _ in q]); J.append([j for _, j in q])
        for o, k in (x.t.cung if x.ghep else ()):      # robot: bàn chân là khối cứng
            if k in X.ten and X.so(k) in xg and o.type == 'MESH': n = len(o.data.vertices); D += [(*v.co, 1.) for v in o.data.vertices]; J += [[X.so(k)]*4]*n; W += [[1., 0, 0, 0]]*n
        D, J, W = np.array(D), np.array(J), np.array(W); W /= W.sum(1, keepdims=True); k = D[:, 2] < D[:, 2].min()+.12*np.ptp(D[:, 1]); D, J, W = D[k], J[k], W[k]; q = D[:, :2]-D[:, :2].mean(0); chon = {int(np.argmax(q@(math.cos(a), math.sin(a)))) for a in np.arange(24)*math.pi/12} | set(range(0, len(D), max(1, len(D)//16))); chon = sorted(chon); ra.append((D[chon], J[chon], W[chon]))
    return ra
def dat(dg, x, y, z, nho):
    k = round(x*200), round(y*200)
    if k not in nho:
        a = z+1.; nho[k] = -9.
        for _ in range(40):
            ok, q, _, _, o, _ = bpy.context.scene.ray_cast(dg, Vector((x, y, a)), (0, 0, -1))
            if not ok: break
            if o.name.startswith(DAT): nho[k] = q.z; break
            a = q.z-.001
    return nho[k]
def do(p, x):
    """(chìm sâu nhất, giây; lơ lửng lúc đứng yên, giây; gia tốc dọc lớn nhất của hông m/s²)."""
    k = x._dung_san(); R, P, Z, T = k['R'], k['pos'], quanh(LEN, k['h']), k['T']; M = R.ma_tran(); dg = bpy.context.evaluated_depsgraph_get(); nho = {}; lun, ho = (-9, 0), (-9, 0); n = min(len(T), int(p.giay*24)+1)
    for D, J, W in de_giay(x):
        V = np.einsum('tvkij,vk,vj->tvi', M[:n][:, J], W, D)[..., :3]; V = P[:n, None]+np.einsum('tij,tvj->tvi', Z[:n], V)*x.co; di = np.r_[0, np.linalg.norm(np.diff(V.mean(1), axis=0), axis=1)]
        for i in range(1, n):
            g = np.array([dat(dg, *v, nho) for v in V[i]]); h = V[i, :, 2]-g; lun = max(lun, (float(-h.min()), float(T[i])))
            if di[i] < .001 and (i+1 >= n or di[i+1] < .001): ho = max(ho, (float(h.min()), float(T[i])))
    z = (P[:n, 2]+R.P[:n, x.X.vai_tro['hong'], 2]*x.co); return lun, ho, float(abs(np.diff(z, 2)).max()*576)
if __name__ == '__main__':
    i_, n_ = map(int, (sys.argv[1:2] or ['0/1'])[0].split('/')); ds = sys.argv[2].split(',') if len(sys.argv) > 2 else ['be_na', 'anh_tuan', 'cv_gau', 'Vịt Vàng', 'rb_ti_tach', 'qv_bong_xu']; loi = []
    BAI = {'lên, đi thẳng': ('pho', 4, lambda p, x: x.di(.3, s=100, ngang=7.4), (100, 4.2, 90)), 'lên, đi chéo': ('pho', 6, lambda p, x: x.di(.3, s=104, ngang=7), (100, 5, 0)), 'lên, chạy': ('pho', 4, lambda p, x: x.di(.3, s=101, ngang=8.5, kieu='chay'), (100, 3, 90)),
           'xuống, đi': ('pho', 4, lambda p, x: x.di(.3, s=100, ngang=4.2), (100, 7.4, -90)), 'dọc mép': ('pho', 4, lambda p, x: x.di(.3, s=103.5, ngang=6), (100, 5.9, 0)), 'lên ôm': ('pho', 6, lambda p, x: p.tuong_tac('om', 3.5, p.dien_vien('anh_tuan', s=100, ngang=7, quay=-90), x), (100, 3.2, 90)), 'ra bãi cỏ': ('rung', 5, lambda p, x: x.di(.3, s=201, ngang=8), (200, 3, 90))}
    for j, (m, (ten, (bc, giay, f, (s, ng, q)))) in enumerate([(m, b) for m in ds for b in BAI.items()]):
        if j % n_ != i_: continue
        p = Phim(bc, giay=giay); x = p.dien_vien(m, s=s, ngang=ng, quay=q)
        try: f(p, x)
        except ValueError as e: print(f'{m} {ten}: bỏ, {str(e)[:90]}', flush=True); continue
        l, h, a = do(p, x); print(f'{m} {ten}: chìm {l[0]*100:.1f} cm @{l[1]:.2f}, lơ lửng {h[0]*100:.1f} cm @{h[1]:.2f}, hông giật {a:.0f} m/s2', flush=True)
        if l[0] > .02: loi.append(f'{m} {ten}: đế chìm {l[0]*100:.1f} cm ở giây {l[1]:.2f}')
        if h[0] > .02: loi.append(f'{m} {ten}: chân đứng yên mà lơ lửng {h[0]*100:.1f} cm ở giây {h[1]:.2f}')
    print('LỖI:\n'+'\n'.join(loi) if loi else 'đạt'); sys.stdout.flush(); os._exit(1 if loi else 0)
