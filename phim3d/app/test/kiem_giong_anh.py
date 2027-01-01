"""Giọng tiếng Anh: chuẩn chữ, tách tiếng, và khi máy có bộ giọng thì đo cao độ từng nhân vật. Chạy: python kiem_giong_anh.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import numpy as np, giong_noi as G

for chu, can in (('Nooooo! Wait... what is THAT?', [('No', '!'), ('Wait, what is that', '?')]), ("Mr. Fox — I’m the KING!", [("Mr Fox, I'm the king", '!')]), ('...', []), ('It\'s 10:30, Café 😀', [("It's 10:30, Cafe", '.')]), ('Grrrr', [('gerr', '.')])):
    assert G.chuan_chu_anh(chu) == can, (chu, G.chuan_chu_anh(chu))
assert [G.cau_viet(c) for c in ('Chạy đi bạn ơi!', 'Run to the river!', 'Café time!', 'Bác Hổ ơi, okay nhé!', 'Tiger, wait!', '')] == [True, False, False, True, False, False]
if not G.co_giong('en'):
    try: G.noi('Hello!', ra='x.wav', ngon_ngu='en'); sys.exit('thiếu giọng mà không báo')
    except G.LoiGiong as e: assert 'tiếng Anh' in str(e)
    print('BỎ QUA phần đo giọng: máy chưa có bộ giọng tiếng Anh (NTV_GIONG_ANH)'); sys.exit()
CAU = 'Hey there, my friend! Do you want to race me to the river?'; AI = {'hổ': dict(ma='a', ten='Hổ', loai='hai_chan', gia_tri={'cao': 1.6}), 'mèo': dict(ma='b', ten='Mèo', loai='hai_chan', gia_tri={'cao': 1.}), 'bé gái': dict(ma='c', ten='Na', loai='nguoi', gia_tri={'tuoi': 7, 'gioi': 'nu'}), 'cô': dict(ma='d', ten='Lan', loai='nguoi', gia_tri={'tuoi': 30, 'gioi': 'nu'}), 'chú': dict(ma='e', ten='Tuấn', loai='nguoi', gia_tri={'tuoi': 30, 'gioi': 'nam'}), 'ông': dict(ma='f', ten='Ông', loai='nguoi', gia_tri={'tuoi': 70, 'gioi': 'nam'})}
do = {}
for k, ct in AI.items():
    g = G.giong_hop(ct, ct['ma']); s = G.noi(CAU, g, ra='x.wav', ngon_ngu='en'); x = G._doc_wav('x.wav'); f, co = G._cao_do(x, G.HZ, 70., 520.); do[k] = float(np.median(f[co]))
    assert 2. < s < 6 and abs(12*np.log2(do[k]/g['f0'])) < 1.6, (k, s, do[k], g['f0'])
assert do['hổ']*1.7 < do['mèo'] and do['chú']*1.4 < do['cô'] < do['bé gái'] and len({round(v) for v in do.values()}) == len(do), do
print('Cao độ đo được (Hz):', ', '.join(f'{k} {v:.0f}' for k, v in do.items()))
