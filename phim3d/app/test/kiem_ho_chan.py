"""Thú bốn chân giữ dáng ngồi, nằm, thu mình: bàn chân phải chạm đất, mõm không lún. Thu mình thì đầu còn phải thấp hẳn xuống, mắt nhắm, và cúi như nhau ở mọi nơi.  python kiem_ho_chan.py [i/n] [động tác...]"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import bpy, numpy as np
import con_vat as C
from phim import Phim

MAU = [m['ten'] for m in C.mau_san().values() if C.KHUNG[m['loai']][1] == 'bon_chan']
def dinh(o, dg): e = o.evaluated_get(dg); a = np.empty(len(e.data.vertices)*3, 'f'); e.data.vertices.foreach_get('co', a); M = np.array(e.matrix_world); return a.reshape(-1, 3)@M[:3, :3].T+M[:3, 3]

def cao_dau(a, k):
    """Độ cao khớp đầu và mặt (mét, so với đất) lúc đứng và lúc giữ dáng."""
    R = a._dung_san()['R']; X = a.X; d = X.vai_tro['dau']; m = np.asarray(X.mat['c'], float); return [float(R.diem(d, m*(0, 1, 1))[round(t*24)+1, 2]) for t in (0, k)]

def do(ten, dt, giay=2.5):
    """(khe hở lớn nhất của bốn bàn chân, chỗ lún sâu nhất, cỡ, độ cao mắt so với lúc đứng, mắt nhắm), mét, lúc giữ dáng."""
    p = Phim('phong', giay=4); a = p.dien_vien(ten, s=60); a.lam(.3, dt, den=3.8); p.may_dung(p.ven_duong(60, 5, 1), p.ven_duong(60, 0, .5), 30); p.hoan_tat(); bpy.context.scene.frame_set(round(giay*24)+1); dg = bpy.context.evaluated_depsgraph_get(); ho = {}; thap = 9.
    for o in a.luoi:
        V = dinh(o, dg); g = {q.index: q.name for q in o.vertex_groups}; i = [v.index for v in o.data.vertices if sum(q.weight for q in v.groups if g[q.group].startswith('duoi')) < .3]; thap = min(thap, V[i, 2].min()) if i else thap      # đuôi dài quét đất thì không sao
        for c in ('ban_tay_T', 'ban_tay_P', 'mui_chan_T', 'mui_chan_P', 'co_chan_T', 'co_chan_P'):
            i = [v.index for v in o.data.vertices if sum(q.weight for q in v.groups if g[q.group] == c) > .5]
            if i: k = c[-1]+('tr' if 'tay' in c else 'sau'); ho[k] = min(ho.get(k, 9.), float(V[i, 2].min()))
    c = cao_dau(a, giay); return max(ho.values()), -thap, a.X.L, c[1]/c[0], float(a.t.mat['nham_mat'])

if __name__ == '__main__':
    loi = []; ts = sys.argv[1:]; i, n = map(int, ts.pop(0).split('/')) if ts and '/' in ts[0] else (1, 1)
    for dt in ts or ('4 thu mình',):
        for m in MAU[i-1::n]:
            h, l, L, dau, nham = do(m, dt); print(f'{dt:12} {m:26} hở {h*100:5.1f} cm  lún {l*100:5.1f} cm  cỡ {L:.2f}  mắt cao {dau*100:3.0f}% lúc đứng  nhắm {nham:.2f}', flush=True)
            if h > max(.03, .05*L): loi.append(f'{m}, {dt}: chân hở {h*100:.0f} cm')
            if l > max(.04, .06*L): loi.append(f'{m}, {dt}: lún {l*100:.0f} cm')
            if dt == '4 thu mình' and dau > .75: loi.append(f'{m}: thu mình mà đầu còn cao {dau*100:.0f}% lúc đứng')
            if dt == '4 thu mình' and nham < .9: loi.append(f'{m}: thu mình mà mắt còn mở ({nham:.2f})')
    if i == 1:      # cúi như nhau dù đứng giữa đường, trên vỉa hè hay bãi cỏ
        for m in ('Mèo Vàng', 'Nhện Tơ Tím'):
            c = []
            for noi, g in (('phong', 0.), ('mau_pho_tet', 6.5), ('mau_rung_thu', 6.5)): a = Phim(noi, giay=4).dien_vien(m, s=100, ngang=g); d = a.tim_dt('4 thu mình').duong; c.append(np.r_[d['lung'][-1], d['dau'][-1]])
            if np.ptp(c, axis=0).max() > .5: loi.append(f'{m}: mỗi nơi cúi một kiểu, lệch {np.ptp(c, axis=0).max():.0f} độ')
    print('\n'.join(loi) or 'ĐẠT'); sys.exit(bool(loi))
