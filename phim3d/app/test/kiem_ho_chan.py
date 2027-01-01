"""Thú bốn chân giữ dáng ngồi, nằm, thu mình: bàn chân phải chạm đất, mõm không lún.  python kiem_ho_chan.py [i/n] [động tác...]"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import bpy, numpy as np
import con_vat as C
from phim import Phim

MAU = [m['ten'] for m in C.mau_san().values() if C.KHUNG[m['loai']][1] == 'bon_chan']
def dinh(o, dg): e = o.evaluated_get(dg); a = np.empty(len(e.data.vertices)*3, 'f'); e.data.vertices.foreach_get('co', a); M = np.array(e.matrix_world); return a.reshape(-1, 3)@M[:3, :3].T+M[:3, 3]

def do(ten, dt, giay=2.5):
    """(khe hở lớn nhất của bốn bàn chân, chỗ lún sâu nhất), mét, lúc giữ dáng."""
    p = Phim('phong', giay=4); a = p.dien_vien(ten, s=60); a.lam(.3, dt, den=3.8); p.may_dung(p.ven_duong(60, 5, 1), p.ven_duong(60, 0, .5), 30); p.hoan_tat(); bpy.context.scene.frame_set(round(giay*24)+1); dg = bpy.context.evaluated_depsgraph_get(); ho = {}; thap = 9.
    for o in a.luoi:
        V = dinh(o, dg); g = {q.index: q.name for q in o.vertex_groups}; i = [v.index for v in o.data.vertices if sum(q.weight for q in v.groups if g[q.group].startswith('duoi')) < .3]; thap = min(thap, V[i, 2].min()) if i else thap      # đuôi dài quét đất thì không sao
        for c in ('ban_tay_T', 'ban_tay_P', 'mui_chan_T', 'mui_chan_P', 'co_chan_T', 'co_chan_P'):
            i = [v.index for v in o.data.vertices if sum(q.weight for q in v.groups if g[q.group] == c) > .5]
            if i: k = c[-1]+('tr' if 'tay' in c else 'sau'); ho[k] = min(ho.get(k, 9.), float(V[i, 2].min()))
    return max(ho.values()), -thap, a.X.L

if __name__ == '__main__':
    loi = []; ts = sys.argv[1:]; i, n = map(int, ts.pop(0).split('/')) if ts and '/' in ts[0] else (1, 1)
    for dt in ts or ('4 thu mình',):
        for m in MAU[i-1::n]:
            h, l, L = do(m, dt); print(f'{dt:12} {m:26} hở {h*100:5.1f} cm  lún {l*100:5.1f} cm  cỡ {L:.2f}', flush=True)
            if h > max(.03, .05*L): loi.append(f'{m}, {dt}: chân hở {h*100:.0f} cm')
            if l > max(.04, .06*L): loi.append(f'{m}, {dt}: lún {l*100:.0f} cm')
    print('\n'.join(loi) or 'ĐẠT'); sys.exit(bool(loi))
