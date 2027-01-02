"""Giọng tiếng Anh: chuẩn chữ, tách tiếng, và khi máy có bộ giọng thì đo cao độ từng nhân vật. Chạy: python kiem_giong_anh.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import numpy as np, giong_noi as G

for chu, can in (('Nooooo! Wait... what is THAT?', [('No', '!'), ('Wait, what is that', '?')]), ("Mr. Fox — I’m the KING!", [("Mr Fox, I'm the king", '!')]), ('...', []), ('It\'s 10:30, Café 😀', [("It's 10:30, Cafe", '.')]), ('Grrrr', [('gerr', '.')])):
    assert G.chuan_chu_anh(chu) == can, (chu, G.chuan_chu_anh(chu))
assert [G.cau_viet(c) for c in ('Chạy đi bạn ơi!', 'Run to the river!', 'Café time!', 'Bác Hổ ơi, okay nhé!', 'Tiger, wait!', '')] == [True, False, False, True, False, False]
# hát: từ tách thành âm tiết, mỗi âm tiết một nốt, chữ ghép lại nguyên vẹn, miệng theo vần
import hat as H
LOI = ['Little star up in the sky', 'Shining bright above the trees', 'Dancing, with my 2 best friends', 'Singing in the gentle breeze']; b = H.soan_bai(LOI, ngon_ngu='en')
cau = [H.ghep([q[3] for q in b['not'] if q[4] == i]) for i in range(4)]; assert cau == ['Little star up in the sky', 'Shining bright above the trees', 'Dancing with my two best friends', 'Singing in the gentle breeze'], cau
assert [sum(q[4] == i for q in b['not']) for i in range(4)] == [7, 7, 7, 7]; assert all(H._dang_mieng(q[3]) for q in b['not'])
d = H.soan_bai(['We are walking over the beautiful mountain together with our wonderful families today'], ngon_ngu='en'); assert all(next(q[3] for q in d['not'] if q[4] == i).k == 0 for i in {q[4] for q in d['not']}), 'câu dài phải ngắt ở đầu từ'
m = H.mieng_tu_chu([(1., 2., H.am_anh('moon')[0]), (2., 3., H.am_anh('star')[0])]); assert H.gia_tri(m['tron'], 1.5) > .7 and H.gia_tri(m['ham'], 2.5) > .7
assert [H.kieu_hop(c, 'en') for c in ('Sleep tight little bear', 'I love you, mom', 'Clap your hands and dance', 'The cat runs fast')] == ['ru', 'em', 'soi_dong', 'vui']
if not G.co_giong('en'):
    try: G.noi('Hello!', ra='x.wav', ngon_ngu='en'); sys.exit('thiếu giọng mà không báo')
    except G.LoiGiong as e: assert 'tiếng Anh' in str(e)
    print('BỎ QUA phần đo giọng: máy chưa có bộ giọng tiếng Anh (NTV_GIONG_ANH)'); sys.exit()
CAU = 'Hey there, my friend! Do you want to race me to the river?'; AI = {'hổ': dict(ma='a', ten='Hổ', loai='hai_chan', gia_tri={'cao': 1.6}), 'mèo': dict(ma='b', ten='Mèo', loai='hai_chan', gia_tri={'cao': 1.}), 'bé gái': dict(ma='c', ten='Na', loai='nguoi', gia_tri={'tuoi': 7, 'gioi': 'nu'}), 'cô': dict(ma='d', ten='Lan', loai='nguoi', gia_tri={'tuoi': 30, 'gioi': 'nu'}), 'chú': dict(ma='e', ten='Tuấn', loai='nguoi', gia_tri={'tuoi': 30, 'gioi': 'nam'}), 'ông': dict(ma='f', ten='Ông', loai='nguoi', gia_tri={'tuoi': 70, 'gioi': 'nam'})}
do = {}
for k, ct in AI.items():
    g = G.giong_hop(ct, ct['ma']); s = G.noi(CAU, g, ra='x.wav', ngon_ngu='en'); x = G._doc_wav('x.wav'); f, co = G._cao_do(x, G.HZ, 70., 520.); do[k] = float(np.median(f[co]))
    assert 2. < s < 6 and abs(12*np.log2(do[k]/g['f0'])) < 1.6, (k, s, do[k], g['f0'])
assert do['hổ']*1.7 < do['mèo'] and do['chú']*1.4 < do['cô'] < do['bé gái'], do
bo = {k: G.giong_hop(ct, ct['ma']) for k, ct in AI.items()}; khac = lambda a, b: abs(12*np.log2(a['f0']/b['f0'])) > .5 or abs(a['co']/b['co']-1) > .03; ds = list(bo.items())      # hai giọng trầm đo ra gần bằng nhau, lúc trùng lúc không: so thông số giọng, cao độ hoặc cỡ cổ họng phải khác nhau rõ
assert all(khac(a, b) for i, (_, a) in enumerate(ds) for _, b in ds[:i]), {k: (round(g['f0']), round(g['co'], 3)) for k, g in bo.items()}
print('Cao độ đo được (Hz):', ', '.join(f'{k} {v:.0f}' for k, v in do.items()))
x, t = H.tieng_hat(b, 'nu'); l = np.array([abs(v) for _, v, _ in H.do_cao_do(x, t['cao'])]); print(f'Hát: nốt lệch giữa {np.nanmedian(l):.1f} phần trăm nửa cung, {int((~(l < 35)).sum())}/{len(l)} nốt không đo được hoặc lệch'); assert np.nanmedian(l) < 8 and (~(l < 35)).sum() <= 4
