"""Pháo hoa, màu tia lửa, khói bụi dưới mưa: đo bằng số liệu hạt, không cần vẽ."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import hieu_ung as hu
from phim import Phim

LOI = []
def dung(dk, loi):
    if not dk: LOI.append(loi)
def canh(bc, giay=4, toi=None):
    p = Phim(bc, giay=giay); x = p.them('gio', s=90, lan=-1.6, toc_do=0)
    if toi: p.thoi_tiet(toi)
    return p, x

for bc in ('mau_pho_tet', 'mau_dem_trang', 'rung', 'mau_pho_dem'):
    p, x = canh(bc); p.tu_dong(True); p.hieu_ung(.5, 'phao_hoa', dai=3); p.quay('bam_sau', x, tu=0, den=4, co='toan', cao=-12); p.hoan_tat()
    dung(not any('pháo hoa' in l for l in p.nhac_hu), f'{bc}: nhắc oan {p.nhac_hu}'); H = p.lam_hu()['hat']; dung(np.isfinite(H).all(), f'{bc}: hạt hỏng')
    bong = H[(H[:, 21] == hu.SANG) & (H[:, 7] < .31) & (H[:, 7] > .29) & (H[:, 11] > 3)]; luc = hu.luc_phao(dict(t=.5, dai=3.), 4); dung(len(bong) == len(luc) >= 4 and abs(bong[:, 3].min()-.5) < 1e-3, f'{bc}: {len(bong)} bông, cần {len(luc)}')
    for h in bong:      # tâm bông nằm trong khung, cao hơn chân trời; nhìn từ máy không bị nhà, cây che
        f = min(95, round((h[3]+.35)*24)); q = p._chieu(f, h[:3]); O = np.array(p._quay[p._may_o_k(f)[0], f][0]); dung(abs(q[0]) < .8 and -.1 < q[1] < hu._nua_cao() and h[2] > O[2], f'{bc}: bông ở {q}')
        import may_quay; dung(not may_quay.can(p).tia(O, h[:3].astype(float)), f'{bc}: bông giây {h[3]:.1f} bị che')
    no = [l for l in p.ke_hoach_am(True)['lop'] if l.get('ten') == 'tieng_no']; dung(len(no) == len([t for t in luc if t+.12 < 4]), f'{bc}: {len(no)} tiếng nổ')

p, x = canh('pho'); p.tu_dong(False); p.hieu_ung(1, 'phao_hoa', mau=(1, .3, .6)); p.quay('tren_cao', x, tu=0, den=4); p.hoan_tat()
dung(any('pháo hoa' in l for l in p.nhac_hu), 'máy nhìn xuống phải được nhắc'); dung(not any(l.get('ten') == 'tieng_no' for l in p.ke_hoach_am(True)['lop']), 'tắt tiếng tự động thì không nổ'); p.lam_hu()

p, x = canh('rung'); p.hieu_ung(1, 'phao_hoa', tai=x); p.hieu_ung(2, 'phao_hoa', tai=x, lech=(0, 90, 5), dai=.3); p.quay('bam_sau', x, tu=0, den=4, co='toan', cao=-12); p.hoan_tat()
dung(all(hu._nua_cao() > p._chieu(min(95, round((t+.35)*24)), C)[1] > 0 for t, C, _ in p._viec_hu[0]['bong']), 'tai=nhân vật: app vẫn tự tìm khoảng trời'); dung(any('ngoài khung' in l for l in p.nhac_hu), 'chỗ cố định ngoài khung phải được nhắc')
# cắt sang cận mặt giữa lúc bắn: không bông nào lơ lửng ngang đầu người, tiếng nổ vẫn đủ; cả lệnh đều khuất thì nhắc
for sau in (0, 3):
    p = Phim('mau_pho_tet', giay=8); x = p.dien_vien('ban_bin', s=100); p.tu_dong(True); p.hieu_ung(1, 'phao_hoa', dai=5)
    if sau: p.quay('bam_sau', x, tu=0, den=sau, co='toan', cao=-12)
    p.quay('ngang_mat', x, tu=sau, den=8, co='can'); p.hoan_tat(); bong = p._viec_hu[0]['bong']
    for t, C, R in bong: dung(C[2]-R > 4.5, f'phố Tết, cận mặt từ giây {sau}: bông giây {t:.1f} chỉ cao {C[2]-R:.1f} m')
    dung(bool(bong) == bool(sau), f'cận mặt từ giây {sau}: {len(bong)} bông'); dung(bool(sau) or any('không thấy được' in l for l in p.nhac_hu), 'pháo khuất hết phải nhắc'); dung(len([l for l in p.ke_hoach_am(True)['lop'] if l.get('ten') == 'tieng_no']) == len(hu.luc_phao(dict(t=1., dai=5.), 8)), 'khuất thì vẫn phải nghe tiếng'); p.lam_hu()
dung(len(hu.luc_phao(dict(t=0., dai=60), 60)) < 50 and hu.luc_phao(dict(t=0., dai=60), 60)[-1] > 56, 'bắn lâu phải kéo tới cuối')
try: p.hieu_ung(1, 'tia_lua', tai=x, mau=(1, .3)); LOI.append('mau thiếu số phải báo lỗi')
except ValueError as e: dung('ba số' in str(e), str(e))

ra = []
for mau in (None, (.1, .9, .2)):
    p, x = canh('pho', 2); p.hieu_ung(1, 'tia_lua', tai=x, mau=mau); p.quay('ngang_mat', x, tu=0, den=2); p.hoan_tat(); H = p.lam_hu()['hat']; ra.append(H[(H[:, 21] == hu.SANG) & (abs(H[:, 3]-1) < 1e-4)][:, [12, 13, 14, 16, 17, 18]])
dung(np.allclose(ra[0][0], (1, .95, .7, 1, .5, .1)) and np.allclose(ra[1], (.1, .9, .2)*2), 'màu tia_lua')

def khoi(bc, toi):
    p, x = canh(bc, 2, toi); p.hieu_ung(1, 'khoi', tai=x); p.hieu_ung(1, 'bui', tai=x); p.quay('ngang_mat', x, tu=0, den=2); p.hoan_tat(); H = p.lam_hu()['hat']; H = H[H[:, 21] == hu.KHOI]; return float((H[:, 12:15] @ [.3, .59, .11]).min())
for bc, toi, can in (('pho', 'mua', .5), ('rung', 'mua', .5), ('rung', 'u_am', .5), ('mau_dem_trang', 'mua', .25)): s = khoi(bc, toi); dung(s > can, f'khói {bc} {toi} tối quá: {s:.2f}')
print(json.dumps(dict(loi=LOI), ensure_ascii=False))
