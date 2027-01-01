"""Giọng con vật đúng loài, đo ở nhân vật dựng thật trong phim chứ không chỉ ở công thức. python kiem_giong_con_vat.py [nghe]: đọc ra tiếng rồi đo cao độ (cần bộ giọng)."""
import os, sys, tempfile, wave
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
os.chdir(tempfile.mkdtemp())
import numpy as np
import giong_noi as G, kho_nv as K
from phim import Phim

NHO = ['Mèo Mướp', 'Thỏ Bông', 'Sóc Nâu Đuôi Xù', 'Chim Sẻ Nâu', 'Chuột Nhắt Anh Hùng', 'Gà Con Chiếp Chiếp', 'tho']
TO = ['Hổ Lửa', 'Gấu Nâu Bự', 'Voi Xám', 'Hà Mã Bụng Bự', 'Trâu Đồng Làng', 'Cá Voi Bự', 'Khủng Long Cổ Dài']
p = Phim('mau_pho_dem', giay=4); g = {}
def them(ma, ten=None): n = p.dien_vien(ma, s=40+len(g), ten=ten) if ten else p.dien_vien(ma, s=40+len(g)); g[ten or (ma if isinstance(ma, str) else ma['ten'])] = p._giong_cua(n); return g[ten or (ma if isinstance(ma, str) else ma['ten'])]
for x in NHO+TO: them(x)
f = lambda ds: {x: round(g[x]['f0']) for x in ds}
assert min(f(NHO).values()) > 250 and max(f(TO).values()) < 150, (f(NHO), f(TO))
# đổi tên thì vẫn là giọng loài đó; mẫu thú con đổi tên vẫn là giọng thú con
assert them({'mau': 'Hổ Lửa', 'ten': 'Lâm'})['f0'] < 150 and them({'mau': 'Mèo Mướp', 'ten': 'Miu'})['f0'] > 250 and them('Voi Xám', 'Tôm')['f0'] < 150
assert them({'mau': 'Sư Tử Con', 'ten': 'Simba'})['f0'] > 200 and them({'mau': 'Hổ Lửa', 'ten': 'Hổ Con'})['f0'] > 200 and them({'mau': 'Thỏ Bông', 'ten': 'Bà Ngoại'})['ten'] == 'Bà già'
# mọi mẫu con vật có sẵn, qua đúng đường dựng của app, phải ra giọng như khi biết đủ công thức
import kho_dem, nv_ghep
that = kho_dem.nhan_vat, nv_ghep.Ghep
class Trong:
    def __init__(s, *a): pass
kho_dem.nhan_vat, nv_ghep.Ghep = (lambda *a: None), Trong
try:
    for a, (m, ct, ten) in K._ghep().items():
        t, _, ma = K.dung(a, None); ct = t.ct
        assert isinstance(ct, dict) and ct.get('ten'), f'{a}: mất công thức nên chọn giọng bừa'
        if m.__name__ != 'nguoi': assert ct.get('loai') and G.giong_hop(ct, ma) == G.giong_hop(m.MAU[a], ma), a
finally: kho_dem.nhan_vat, nv_ghep.Ghep = that
print('độ cao giọng (Hz):', f(g))
if 'nghe' in sys.argv:
    assert G.co_giong(), 'máy chưa có bộ giọng'
    def cao(tep):
        with wave.open(tep) as w: y = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, w.getnchannels()).mean(1)/32768; hz = w.getframerate()
        f0, co = G._cao_do(y, hz, 70., 600.); return float(np.median(f0[co]))
    do = {}
    for x in ('Mèo Mướp', 'Thỏ Bông', 'Hổ Lửa', 'Voi Xám', 'Miu', 'Lâm'):
        G.noi('Xin chào các bạn, hôm nay trời đẹp quá', giong=g[x], ra=f'{len(do)}.wav'); do[x] = cao(f'{len(do)}.wav')
    print('đo trên tiếng thật (Hz):', {k: round(v) for k, v in do.items()}); assert min(do['Mèo Mướp'], do['Thỏ Bông'], do['Miu']) > max(do['Hổ Lửa'], do['Voi Xám'], do['Lâm'])*1.5, do
