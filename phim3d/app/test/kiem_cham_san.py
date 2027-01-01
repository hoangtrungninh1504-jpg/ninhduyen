"""Ngồi bệt, ngã, nằm, lăn: mông, lưng hoặc đầu phải chạm đất, không lún; đuôi, tay nằm trên mặt đất chứ không đội cả thân lên hay chui xuống. Nhào lộn: đầu không chìm. Bốn chân ngồi, nằm: đuôi cũng vậy.
    python kiem_cham_san.py hai|bon [i/n] [tên...]      # không ghi tên: các con tiêu biểu;  HET=1: mọi thú, robot, quái vật, đồ vật sống"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import numpy as np
import con_vat as C, may_moc as M
from phim import Phim

XEM = {'hai': ('Tê Đá', 'Hổ Lửa', 'Kỳ Lân Mơ', 'Khủng Long Bạo Chúa Nhí', 'Heo Hồng', 'Vẹt Xanh', 'qv_khung_long', 'rb_ti_tach', 'rb_tivi', 'rb_tho_han', 'nh_phi_hanh', 'dv_tra_sua'), 'bon': ('Khủng Long Ba Sừng', 'Khủng Long Cổ Dài', 'Ngựa Nâu', 'Voi Xám', 'Trâu Đồng Làng', 'Cá Sấu Sông', 'Tắc Kè Hoa', 'Bò Sữa Đồng Cỏ', 'Mèo Vàng')}
_dang = lambda d: [(0, dict(dang='đứng')), (1.5, dict(dang=d)), (6, dict(dang=d))]
VIEC = {'hai': {'ngã': ('ngã', 2.4, 4.3), 'ngồi bệt': (_dang('ngồi bệt'), 2.4, 5.5), 'nằm ngửa': (_dang('nằm ngửa'), 2.4, 5.5), 'nằm sấp': (_dang('nằm sấp'), 2.4, 5.5), 'lăn': ('lăn', 1., 4.3), 'nhào lộn': ('nhào lộn', .7, 2.1)}, 'bon': {'4 ngồi': ('4 ngồi', 1.5, 4.5), '4 nằm': ('4 nằm', 1.5, 4.5)}}
BO = ('canh', 'vay', 'phu_', 'toc')

def nhom(k): return 'duoi' if k.startswith('duoi') else '' if k.startswith(BO) else 'than' if k in ('hong', 'lung', 'nguc', 'co', 'dau') or k.startswith(('hang', 'tai')) else 'tay' if k.startswith(('vai', 'khuyu', 'co_tay', 'ban_tay', 'ngon')) else 'chan'
def da(a):
    """[(đỉnh, trọng số, số xương, nhóm của từng đỉnh)]"""
    ra = []
    for o, w in a.t.da:
        V = np.empty(len(o.data.vertices)*3, 'f'); o.data.vertices.foreach_get('co', V); ds = [k for k in w if k in a.X.ten]; W = np.stack([np.asarray(w[k], float) for k in ds], 1); ra.append((np.c_[V.reshape(-1, 3), np.ones(len(V)//3)], W/np.maximum(W.sum(1, keepdims=True), 1e-9), [a.X.so(k) for k in ds], np.array([nhom(k) for k in ds])[W.argmax(1)]))
    for o, k in a.t.cung:      # đầu hộp, mũ kính, vỏ ngực robot là khối cứng gắn vào khớp, không nằm trong da; sừng, mào, ăng ten thì thôi
        if o.type != 'MESH' or '_c_' not in o.name or not nhom(k): continue
        V = np.empty(len(o.data.vertices)*3, 'f'); o.data.vertices.foreach_get('co', V); M = np.array(o.matrix_world); V = V.reshape(-1, 3)@M[:3, :3].T+M[:3, 3]
        if k != 'dau' or ((V.min(0) < a.X.tam_dau) & (a.X.tam_dau < V.max(0))).all(): ra.append((np.c_[V, np.ones(len(V))], np.ones((len(V), 1)), [a.X.so(k)], np.full(len(V), 'dau_cung' if k == 'dau' else nhom(k))))
    return ra
def do(a, D, lenh, tu, den):
    """{nhóm: điểm thấp nhất mỗi khung, mét} trong lúc đã ở dáng đó."""
    a.lenh, a.di_, a.nut_dt, a._kq, a._cho, a._doi = [], [], [], None, (None,), (None,); a.lam(.3, lenh, **(dict(den=5) if isinstance(lenh, str) else dict(bpm=60, dai=6)))
    k = a._dung_san(); F = np.unique(np.linspace(tu*24+1, den*24+1, 22).astype(int)); G = k['R'].ma_tran()[F]; z = {}
    for V, W, I, g in D:
        Z = np.einsum('vj,tjb,vb->tv', W, G[:, I, 2], V, optimize=True)
        for q in set(g)-{''}: z[q] = np.minimum(z.get(q, 9.), Z[:, g == q].min(1))
    return z
def giat(a):
    """Đuôi đổi hướng nhiều nhất bao nhiêu độ trong một khung (đúng lúc hết động tác đi chỗ khác thì không tính)."""
    R = a._dung_san()['R']; ra = 0.
    for i in a.X.chuoi.get('duoi', ()): d = (R.duoi(i)-R.P[:, i])[:118]; d = d/np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9); ra = max(ra, float(np.degrees(np.arccos(np.clip((d[1:]*d[:-1]).sum(1), -1, 1))).max()))
    return ra

def kiem(kieu, ten):
    """Các lỗi của một con."""
    p = Phim('phong', giay=7); a = p.dien_vien(ten, s=60); loi = []
    if (a.X.kieu == 'bon_chan') != (kieu == 'bon') or not any(c.loai == 'chan' for c in a.X.chi.values()): return loi
    D = da(a); co = a._cao
    for v, (lenh, tu, den) in VIEC[kieu].items():
        try: z = do(a, D, lenh, tu, den)
        except ValueError as e:
            if 'Không có dáng' in str(e): continue      # côn trùng, chim bay không có dáng này
            raise
        if 'dau_cung' in z:
            if (s := float(-z['dau_cung'].min())) > max(.03, .03*co): loi.append(f'{a.ten}, {v}: đầu chìm xuống đất {s*100:.0f} cm')
            z['than'] = np.minimum(z['than'], z['dau_cung'])
        t = z['than']; tam = t if v != 'lăn' else np.minimum(t, z.get('chan', t)); ho, lun, duoi, tay = float(np.percentile(tam, 92)), float(-t.min()), float(-z.get('duoi', np.zeros(1)).min()), float(-z.get('tay', np.zeros(1)).min())
        print(f'{v:10} {a.ten:24} hở {ho*100:5.1f}  lún {lun*100:5.1f}  đuôi lún {duoi*100:5.1f}  tay lún {tay*100:5.1f} cm  đuôi quay {(g := giat(a)):3.0f} độ/khung', flush=True)
        if g > 45 and v != 'nhào lộn': loi.append(f'{a.ten}, {v}: đuôi bật {g:.0f} độ trong một khung')
        if kieu == 'hai':
            if v == 'nhào lộn': continue      # chống tay, lộn vòng: cả mình quay nhanh, chỉ xét đầu không chìm
            if ho > max(.03, .025*co): loi.append(f'{a.ten}, {v}: thân hở đất {ho*100:.0f} cm')
            if lun > max(.03, .03*co): loi.append(f'{a.ten}, {v}: thân lún {lun*100:.0f} cm')
            if tay > max(.06, .06*co): loi.append(f'{a.ten}, {v}: tay lún {tay*100:.0f} cm')
        if duoi > max(.03, .03*co): loi.append(f'{a.ten}, {v}: đuôi chui xuống đất {duoi*100:.0f} cm')
    return loi

if __name__ == '__main__':
    kieu, ts = sys.argv[1], sys.argv[2:]; i, n = map(int, ts.pop(0).split('/')) if ts and '/' in ts[0] else (1, 1); loi = []
    for m in ts or ([*(t for t, m in C.mau_san().items() if (C.KHUNG[m['loai']][1] == 'bon_chan') == (kieu == 'bon')), *(M.MAU if kieu == 'hai' else ())] if os.environ.get('HET') else XEM[kieu])[i-1::n]: loi += kiem(kieu, m)
    print('\n'.join(loi) or 'ĐẠT'); sys.exit(bool(loi))
