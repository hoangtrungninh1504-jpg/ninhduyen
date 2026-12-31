"""So tiếng trộn theo chương với tiếng trộn một lần cho cả phim: python kiem_tieng_dai.py <thư mục tạm>"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon')); import phim, tieng_dai
goc = sys.argv[1]
class Nghe(tieng_dai._Ra):      # giữ lại tiếng thô, trước khi nén
    def __init__(s, ghi): s.kq = []; Nghe.nay = s; super().__init__(lambda b: (s.kq.append(b), ghi(b)))
tieng_dai._Ra = Nghe
def chuong(ten, giay, lop):
    d = os.path.join(goc, ten); os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, 'ke_hoach.json'), 'w') as f: json.dump(dict(lop=lop, tao={}, mon={}, ten={}), f)
    return dict(thu_muc=d, khung=round(giay*24), nhac=None)
lien = lambda D: [dict(kieu='nhac', ten='nhac_vui', t=0., den=D, mo=True, to=.3), dict(kieu='nen', ten='suoi', t=0., den=D, to=.4)]
def nghe(ds, ten):
    f = os.path.join(goc, ten); kq = tieng_dai.tron(ds, goc, f); assert kq['co'] and not kq['nhac_am'], kq; assert os.path.getsize(f) > 1000; return np.frombuffer(b''.join(Nghe.nay.kq), '<i2').reshape(-1, 2)/32767
coi = lambda t: dict(kieu='am', ten='coi_tau', t=t, den=8., mo=True, to=1.)
a = nghe([chuong('a1', 8, lien(8.)+[coi(7.5)]), chuong('a2', 9.5, lien(9.5)), chuong('a3', 10, lien(10.))], 'a.m4a')
b = nghe([chuong('b1', 27.5, lien(27.5)+[dict(coi(7.5), den=27.5)])], 'b.m4a')
# tiếng máy của cùng một xe qua chỗ cắt thẳng: không hụt; đổi xe hoặc nối bằng hiệu ứng thì vẫn tắt dần
may = lambda ten, D, ai: chuong(ten, D, [dict(kieu='dong_co', ten='dong_co', t=0., den=D, to=.7, mo=False, ai=ai, v=[12.]*round(D*24), may='xe_con', r=[1.]*round(D*24), g=[1.]*round(D*24), p=[0.]*round(D*24))])
def hut(ai, cat): x = nghe([may('m1', 6., 'ho'), dict(may('m2', 6., ai), cat=cat)], 'm.m4a'); f = lambda t: float(np.sqrt((x[int((t-.02)*48000):int((t+.02)*48000)]**2).mean())); return round(20*np.log10(min(f(6+k/50) for k in range(-15, 16))/np.median([f(3+k/10) for k in range(20)])), 1)
n = min(len(a), len(b)); lech = float(np.abs(a[:n]-b[:n]).max()); print(json.dumps(dict(dai=len(a)/48000, dai2=len(b)/48000, may_lien=hut('ho', True), may_doi=hut('soi', True), may_hieu_ung=hut('ho', False), lech=round(lech, 4), to=round(float(np.abs(b).max()), 3))))
