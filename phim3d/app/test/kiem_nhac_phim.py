"""Kiểm bộ nhạc phim thiếu nhi: đúng giây, đủ to, không vỡ, không chói, lặp liền, tất định."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import am_thanh as A, nhac_phim as N

HZ = N.HZ
BANG = [{'kieu': 'mo_man', 'den': 9.7}, {'kieu': 'ron_ren', 'den': 19.3, 'nghi': [[15., 15.6]]}, {'kieu': 'duoi', 'den': 31.15, 'nhan': [26.43]}, {'kieu': 'buon', 'den': 42.}, {'kieu': 'chu_de', 'den': 50.}, {'kieu': 'mung', 'den': 60.2}, {'kieu': 'ket', 'den': 65.}]


def phim():
    x = N.xep(BANG); assert all(abs(c[3]*c[4]-(c[2]-c[1])) < 1e-9 for c in x) and all(abs(60/c[4]/N.KIEU[c[0]]-1) < .07 for c in x), 'nhịp bị co giãn quá nhiều'
    y, be, b = N.phim(BANG, be=True); assert len(y) == round(65*HZ) and np.isfinite(y).all(); d = A.do_to(y); tp = 20*np.log10(N.dinh_that(y)); assert abs(d-N.DICH) < .4 and tp <= -.9, (d, tp)
    assert abs(y[int(15.25*HZ):int(15.55*HZ)]).max() < .12*abs(y[int(10*HZ):int(15*HZ)]).max(), 'khoảng nghỉ vẫn còn tiếng'
    t = [u for u, k, v, g in b['trong'] if k == 'cai']; assert min(abs(u-26.43) for u in t) < 1e-6, 'cú nhấn lệch giây'; assert min(abs(u-26.43) for u in b['phach']) < 1e-6, 'cú nhấn không rơi vào phách'
    for c in b['chang']: assert min(abs(n[0]-c['tu']) for n in b['not']) < .002, 'đầu chặng không có nốt đúng giây'
    for c in b['chang'][:-1]: z = y[int(c['tu']*HZ):int(c['den']*HZ)]; assert -25 < A.do_to(z) < -11, c      # chặng êm vẫn phải nghe thấy
    mono = y.mean(1); assert A.do_to(mono[:, None].repeat(2, 1)) > d-1.5, 'gộp một loa thì mất tiếng'
    f = np.abs(np.fft.rfft(y.mean(1)))**2; q = np.fft.rfftfreq(len(y), 1/HZ); db = lambda a, b_: 10*np.log10(f[(q >= a) & (q < b_)].sum()/f.sum()); assert -9 < db(40, 160) < -1 and db(4000, 16000) > -22 and db(0, 30) < -18, (db(40, 160), db(4000, 16000), db(0, 30))      # có trầm, có sáng, không ù
    print(f'cả bản {d:.1f} LUFS, đỉnh thật {tp:.1f} dB, {len(b["not"])} nốt, {len(b["trong"])} tiếng trống')


def nhac_ly():
    """Nốt dài và nốt đầu phách mạnh của giai điệu hợp với hợp âm; không bè nào ngân cách nhau nửa cung."""
    for thu in (False, True):
        for b in 'AB':
            H = N.hop(b, thu); M = N.cau(b, thu); assert all(0 <= t and t+d <= 32 for t, d, _ in M); sai = [(t, n) for t, d, n in M if t % 4 == 0 and n % 12 not in {k % 12 for k in N._hop_tai(H, t)[2]} and d >= 1]; assert not sai, sai
            assert max(n for *_, n in M)-min(n for *_, n in M) <= 17
    b = N.soan(BANG); L = sorted(b['not']); xau = 0; tong = 0
    for i, (t, d, nc, m, v, g) in enumerate(L):
        for t2, d2, n2, m2, v2, g2 in L[i+1:i+90]:
            if t2 > t+d: break
            tong += 1; xau += min(t+d, t2+d2)-t2 > .3 and abs(m-m2) in (1, 13) and v > .5 and v2 > .5
    assert xau <= tong*.004, f'{xau} cặp nốt chói trên {tong}'
    for s in ([{'kieu': 'la', 'den': 9}], [{'kieu': 'mung', 'den': 5}, {'kieu': 'ket', 'den': 5.1}]):
        try: N.xep(s); assert 0, 'bảng sai mà không báo'
        except ValueError: pass


def kho():
    """Sáu bài trong kho nhạc của app."""
    for k in N.KHI:
        t = {'loai': 'nhac', 'gia_tri': {'khong_khi': k, 'dai': 16}}; a = A.tao(t); assert len(a) == 16*HZ and abs(A.do_to(a)-A.MUC_CHUAN) < .4 and np.abs(a[-200:]).max() < .02 and np.array_equal(a, A.tao(t)), k
        t['gia_tri'] |= {'ket': 'lap', 'dai': 15}; a = A.tao(t); d = np.abs(np.diff(np.concatenate([a[-4800:], a[:4800]]), axis=0)).max(1); assert len(a) == 15*HZ and d[4799] <= np.percentile(d, 99.5)*1.5+.01, f'{k}: chỗ lặp bị giật'
        x, y = (A.tao({'loai': 'nhac', 'gia_tri': {'khong_khi': k, 'dai': 6, **o}}, 24000) for o in ({'nhac_cu': 'sao'}, {'trong': False, 'giong': 'truong', 'hat': 5})); assert len(x) == len(y) == 6*24000 and np.abs(x-y).max() > .05
    assert all(f'nhac_{k}' in A.CO_SAN for k in N.KHI)


if __name__ == '__main__':
    for ten in sys.argv[1:] or ('phim', 'nhac_ly', 'kho'): {'phim': phim, 'nhac_ly': nhac_ly, 'kho': kho}[ten](); print('đạt', ten)
