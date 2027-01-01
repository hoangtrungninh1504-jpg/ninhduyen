"""Đồ vật tự lăn, nảy, bay, trôi, rơi, lăn dốc, không cần người: không chìm đất, không lơ lửng lúc dừng, không xuyên rào, không giật."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import bpy, numpy as np
from mathutils import Vector
from phim import Phim
noi = sys.argv[1]; loi = []


def sai(ham, chu):
    try: ham()
    except ValueError as e:
        if chu not in str(e): loi.append(f'báo lỗi lạ: {e}')
    else: loi.append(f'không báo lỗi: {chu}')


p = Phim(noi, giay=9); mon = {}; bong = lambda s, n, ma='dv_bongda', **k: p.mon_do(ma, s, n, **k)
if noi == 'rung':
    mon['lăn'] = (m := bong(150, -1)); m.lan(.5, (156, 1)); mon['trượt'] = (m := bong(160, 1, 'dv_hopqua')); m.lan(.5, (162, 1)); mon['nảy'] = (m := bong(165, 0, 'dv_bongbi')); m.nay(.5, (170, 2)); mon['gió'] = (m := bong(175, 0, 'dv_cayooo')); m.bay(.5, (183, 5)); mon['rơi'] = (m := bong(190, 0, cao=4)); m.roi(1)
    mon['rào'] = (m := bong(129, 4)); m.lan(.5, (129, 11)); rao = [m.nhac]; mon['cọc'] = (m := bong(283, 5.3)); m.lan(.5, (294, 5.3)); rao.append(m.nhac); p.do_vat('dv_leutri', 210, 0); mon['lều'] = (m := bong(205, 0)); m.nay(.5, (213, 0), cao=.5); rao.append(m.nhac)
    mon['dốc'] = (m := bong(260, -30)); m.lan_doc(.5)
    sai(lambda: bong(150, 2).troi(1), 'không có biển'); sai(lambda: bong(150, 2).roi(1), 'nằm trên đất'); sai(lambda: bong(150, 2, cao=3).lan(1, (152, 2)), 'trên cao'); sai(lambda: bong(150, 2).lan_doc(1), 'bằng phẳng'); sai(lambda: bong(150, 2).lan(1, (150, 2)), 'từ 0,2')
    for i, x in enumerate(rao):
        if not any('chạm' in q for q in x): loi.append(f'{("hàng rào", "cọc tiêu", "lều")[i]}: món không dừng lại')
else:
    mon['trôi'] = (m := bong(200, -50, 'dv_bongbi')); m.troi(.5, den=7)
p.dien_vien('be_na', s=140, ngang=0); p.may_dung(p.ven_duong(150, -7, 2), p.ven_duong(150, 0, 1), 30); p.hoan_tat(); cay = p.kho_tn.cay_cua_rao() if noi == 'rung' else []; sc = bpy.context.scene
for t, m in mon.items():
    P = m.duong_; v = np.linalg.norm(np.diff(P, axis=0), axis=1)*24; a = np.linalg.norm(np.diff(P, 2, axis=0), axis=1)*24
    if v.max() > 14: loi.append(f'{t}: nhảy chỗ {v.max():.0f} m/s')
    if np.linalg.norm(P[-1]-P[0]) < .3: loi.append(f'{t}: không đi đâu cả')
    thap = []
    for f in range(1, len(P)-3, 6):
        sc.frame_set(f); M = m.o.matrix_world; W = np.array([M @ x.co for x in m.o.data.vertices]); i = W[:, 2].argmin(); c = W.mean(0); q, n = None, None; z = p.kho_tn.mat_dat(c[0], c[1], c[2]); thap.append(W[i, 2]-z)
        for k in cay:
            if k.find_nearest(Vector(c), m.ro*.6)[0] is not None: loi.append(f'{t}: chui vào rào ở khung {f}'); break
    if t == 'trôi':
        b = m._bien()
        if not (b-.6 < P[-1, 2]-m.r < b+.05 and P[-1, 2]+m.r > b): loi.append(f'trôi: cuối phim không nổi trên mặt nước, đáy {P[-1, 2]-m.r:.2f}, mặt nước {b}')
        if np.ptp(P[-24:, 2]) < .005: loi.append('trôi: cuối phim không còn dập dềnh')
        continue
    if min(thap) < -.14: loi.append(f'{t}: chìm đất {-min(thap):.2f} m')
    if not -.14 < thap[-1] < .06: loi.append(f'{t}: lúc dừng cách đất {thap[-1]:.2f} m')
if 'dốc' in mon and mon['dốc'].duong_[0, 2]-mon['dốc'].duong_[-1, 2] < .4: loi.append('dốc: không xuống thấp hơn')
print(json.dumps(dict(so=len(mon), loi=loi), ensure_ascii=False))
