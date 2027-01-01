"""Nhạc phim thiếu nhi: một chủ đề nguyên bản 8 ô nhịp và các biến thể nối được với nhau theo bảng thời gian của phim.

    a = phim([{'kieu': 'mo_man', 'den': 21.4}, {'kieu': 'duoi', 'den': 58, 'nhan': [43.2]}, {'kieu': 'mung', 'den': 90}])
    python nhac_phim.py bang.json ra.wav [thư_mục_bè]      # bang.json: danh sách như trên, hoặc {"doan": [...], "giong": 0}

Mỗi chặng kết đúng giây `den`: app chọn số phách gần nhất rồi co giãn tốc độ rất ít. `nhan` là những giây cần một cú nhấn trùng với hình, `nghi` là [từ, đến] im lặng để nhường tiếng động.
Kiểu chặng: mo_man (tinh nghịch), chu_de (đầy đủ), duoi (rượt đuổi), ron_ren (hồi hộp), buon (chậm, ít nhạc cụ), mung (ăn mừng, nhảy múa), ket (câu chót rồi dừng), ket_em (kết nhẹ).
Mọi tiếng đều tổng hợp bằng toán, không có mẫu thu của ai; giai điệu viết riêng cho app. Giọng chỉ hát "na na" và hô "hê", không có lời.
"""
import json, math, os, sys
from functools import lru_cache
import numpy as np
from scipy.ndimage import uniform_filter1d
from scipy.signal import butter, lfilter, resample_poly, sosfilt
import am_thanh as A

F4, pi = np.float32, math.pi
HZ = 48000
DICH = -16.      # LUFS của cả bản
DINH = 10**(-1.3/20)

# ───────────────────────── chủ đề ─────────────────────────
# (phách bắt đầu, dài, nửa cung so với chủ âm ở quãng giữa). Ba nốt nhảy lên rồi trượt xuống là câu móc, lặp ở ô 1 và 3; ô 5, 6 đuổi nhau xuống một bậc.
CAU_A = [(0, .5, 0), (.5, .5, 4), (1, 1, 9), (2, .5, 7), (2.5, 1, 4),   (4, .5, 2), (4.5, .5, 2), (5, .5, 4), (5.5, 1, 2), (6.5, 1, -1),
         (8, .5, 0), (8.5, .5, 4), (9, 1, 9), (10, .5, 7), (10.5, 1.2, 12),   (12, .5, 11), (12.5, .5, 9), (13, 1, 7), (14, .5, 5), (14.5, 1, 2),
         (16, .5, 5), (16.5, .5, 5), (17, .5, 9), (17.5, .5, 9), (18, 1, 7), (19, .8, 5),   (20, .5, 4), (20.5, .5, 4), (21, .5, 7), (21.5, .5, 7), (22, 1, 5), (23, .8, 4),
         (24, .5, 2), (24.5, .5, 4), (25, .5, 5), (25.5, .5, 7), (26, 1, 9), (27, 1, 11),   (28, 1.4, 12), (29.5, .5, 7), (30, 1, 12)]
HOP_A = [(0, 0, 'M', 0), (4, 7, 'M', 11), (8, 9, 'm', 9), (12, 5, 'M', 5), (14, 7, 'M', 7), (16, 5, 'M', 5), (20, 0, 'M', 4), (24, 2, 'm', 2), (26, 7, '7', 7), (28, 0, 'M', 0)]      # phách, gốc, loại, nốt trầm
CAU_B = [(0, 1.5, 9), (1.5, .5, 12), (2, .5, 11), (2.5, 1.2, 9),   (4, 1, 5), (5, 1, 9), (6, .5, 7), (6.5, 1, 5),   (8, 1, 4), (9, .5, 7), (9.5, 1, 12), (10.5, 1, 7),   (12, 1, 2), (13, 1, 7), (14, 1.6, 11),
         (16, .5, 9), (16.5, .5, 12), (17, 1, 16), (18, .5, 14), (18.5, 1.2, 12),   (20, 1, 9), (21, .5, 12), (21.5, 1, 9), (22.5, 1, 7),   (24, .5, 5), (24.5, .5, 7), (25, .5, 9), (25.5, .5, 12), (26, 1, 11), (27, 1, 9),   (28, 1, 7), (29, 1, 9), (30, 1.6, 11)]
HOP_B = [(0, 9, 'm', 9), (4, 5, 'M', 5), (8, 0, 'M', 0), (12, 7, 'M', 7), (16, 9, 'm', 9), (20, 5, 'M', 5), (24, 2, 'm', 2), (28, 7, '7', 7)]
THU = {4: 3, 9: 8, 16: 15, -3: -4}      # chuyển sang giọng thứ cùng tên
BAC = {'M': (0, 4, 7), 'm': (0, 3, 7), '7': (0, 4, 7, 10), 'd': (0, 3, 6)}
HOP_THU = {(9, 'm'): (8, 'M', 8), (0, 'M'): (0, 'm', 0), (5, 'M'): (5, 'm', 5), (2, 'm'): (2, 'd', 2), (7, 'M'): (7, 'M', 7), (7, '7'): (7, '7', 7)}
KIEU = {'mo_man': 128, 'chu_de': 132, 'duoi': 140, 'ron_ren': 128, 'buon': 132, 'mung': 134, 'ket': 132, 'ket_em': 100}      # buon đếm gấp đôi, nghe ra 66


def cau(b, thu): x = CAU_A if b == 'A' else CAU_B; return [(t, d, THU.get(n, n) if thu else n) for t, d, n in x]


def hop(b, thu):
    """Hợp âm của câu: [(phách, dài, [nửa cung], nốt trầm)]."""
    x = HOP_A if b == 'A' else HOP_B; ra = []
    for i, (t, g, l, tr) in enumerate(x):
        if thu: g, l, tr = HOP_THU[(g, l)]
        ra.append((t, (x[i+1][0] if i+1 < len(x) else 32)-t, [g+k for k in BAC[l]], tr))
    return ra


# ───────────────────────── nhạc cụ ─────────────────────────
def _r(*k): import zlib; return np.random.default_rng(zlib.crc32(repr(k).encode()))
def _t(d): return np.arange(max(64, int(d*HZ)), dtype=F4)/HZ
def _loc(x, lo=None, hi=None, bac=2):
    if lo and hi: return sosfilt(butter(bac, [lo, hi], 'band', fs=HZ, output='sos'), x, axis=0).astype(F4)
    return sosfilt(butter(bac, lo or hi, 'high' if lo else 'low', fs=HZ, output='sos'), x, axis=0).astype(F4)
def _mep(x, vao=.001, ra=.01): n = len(x); a, b = min(n//2, max(1, int(vao*HZ))), min(n//2, max(1, int(ra*HZ))); x[:a] *= np.linspace(0, 1, a, dtype=F4).reshape(-1, *[1]*(x.ndim-1)); x[-b:] *= (np.linspace(1, 0, b, dtype=F4)**1.5).reshape(-1, *[1]*(x.ndim-1)); return x
def _hz(m): return 440*2**((m-69)/12)


def _day(m, d, v, r, hoa, tau, diem, mu=.9, cung=.00006, dap=.25, than=()):
    """Dây gảy: hòa âm theo chỗ gảy, hòa âm cao tắt nhanh hơn, hơi lệch cao như dây thật, thêm tiếng móng và cộng hưởng thùng đàn."""
    f = _hz(m); tau = tau*(220/f)**.35; t = _t(min(d+.16, tau*5)); x = np.zeros(len(t), F4); sang = .45+.55*v
    for i in range(1, hoa+1):
        g = f*i*math.sqrt(1+cung*i*i)
        if g > 15000: break
        a = abs(math.sin(pi*i*diem))/i**(1.25-.35*sang); x += F4(a)*np.exp(-t*i**mu/tau)*np.sin(2*pi*(g*t % 1)+F4(r.uniform(0, 6.3)))
    k = _t(.012); x[:len(k)] += dap*v*_loc(r.standard_normal(len(k)).astype(F4), 1800)*np.exp(-k/.003)
    for g, q, to in than: b = butter(1, [g/q, g*q], 'band', fs=HZ, output='sos'); x = x+to*sosfilt(b, x).astype(F4)
    return _mep(x*np.exp(-np.maximum(t-d, 0)/.03).astype(F4), .0008, .02)


def _thanh(m, d, v, r, he, to, tau, bua=.3, khung=2500):
    """Thanh gõ (mộc cầm, chuông phiến): vài bậc dao động riêng, cộng tiếng đầu dùi."""
    f = _hz(m); tau = tau*(520/f)**.5; t = _t(min(d+.5, tau*6)); x = np.zeros(len(t), F4)
    for h, a, k in zip(he, to, (1, .35, .18, .1)):
        if f*h < 16000: x += F4(a*(1 if h == 1 else .35+.65*v))*np.exp(-t/(tau*k))*np.sin(2*pi*(f*h*t % 1))
    k = _t(.015); x[:len(k)] += bua*v*_loc(r.standard_normal(len(k)).astype(F4), khung/2, khung*2)*np.exp(-k/.002); return _mep(x, .0006, .03)


def _rang(f, t, r, lech):
    """Sóng răng cưa không răng cưa giả: cộng hòa âm tới 14 kHz; f là số hoặc mảng."""
    p = (np.cumsum(f)/HZ if np.ndim(f) else f*t)*2**(lech/1200)+r.random(); dt = np.broadcast_to(np.asarray(f)/HZ, t.shape); q = (p % 1); y = 2*q-1
    a = q < dt; u = q/dt; y = y-np.where(a, u+u-u*u-1, 0); b = q > 1-dt; u = (q-1)/dt; y = y-np.where(b, u*u+u+u+1, 0); return y.astype(F4)


def _quet(x, diem, q=.9):
    """Lọc thông thấp có tần số chạy theo thời gian, hai bậc nối nhau."""
    return A.loc_dong(x, HZ, diem, 'thap', q)


def _bo(m, d, v, r, so, lech, loc, vao, ra, rung=0., rong=.8):
    """Dàn kèn, dàn dây, dàn sóng điện tử: nhiều tiếng răng cưa lệch nhau chút, trải hai bên."""
    t = _t(d+ra); f = _hz(m); x = np.zeros((len(t), 2), F4)
    for i in range(so):
        g = f*(1+rung*np.sin(2*pi*(5+.5*r.random())*t+r.uniform(0, 6))*np.minimum(t/.3, 1)) if rung else f
        p = (i/(so-1)*2-1 if so > 1 else 0)*rong; y = _rang(g, t, r, lech*(i/(max(1, so-1))*2-1)+r.uniform(-2, 2)); x += np.stack([y*math.cos((p+1)*pi/4), y*math.sin((p+1)*pi/4)], 1)
    n = len(t); cat = np.interp(t, [q[0]*(d if q[0] <= 1 else 1) for q in loc], [q[1]*(.55+.45*v) for q in loc]); x = np.stack([_quet(x[:, c], np.clip(cat, 80, 18000)) for c in (0, 1)], 1)
    e = np.minimum(1, t/vao)*np.where(t > d, np.maximum(0, 1-(t-d)/ra)**2, 1); return _mep(x*e[:, None].astype(F4), .0005, .005)


DANG = {'n': ((260, 90, 1.), (1100, 260, .09), (2500, 400, .05), (3600, 500, .02)), 'a': ((980, 190, 1.), (1560, 220, .62), (3150, 340, .3), (4500, 500, .17)), 'e': ((560, 130, 1.), (2450, 280, .5), (3300, 380, .32), (4600, 500, .15))}


def _giong(m, d, v, r, dau='n', chinh='a', so=5, truot=0.):
    """Tốp trẻ em hát "na": hòa âm của thanh quản đi qua cộng hưởng khoang miệng nhỏ, mở từ âm mũi sang nguyên âm. Tổng hợp hoàn toàn, không giống giọng ai."""
    t = _t(d+.09); x = np.zeros((len(t), 2), F4); mo = np.clip((t-.035)/.06, 0, 1)**1.3; mo = mo.astype(F4) if dau else np.ones_like(t)
    for s in range(so):
        co = 1+r.uniform(-.05, .05); tre = r.uniform(0, .014); lech = r.uniform(-11, 11); u = np.maximum(t-tre, 0); f = _hz(m)*2**((lech-45*np.exp(-u/.045)+truot*100*np.minimum(u/d, 1)+13*np.sin(2*pi*r.uniform(5, 6)*t+r.uniform(0, 6))*np.clip((u-.15)/.25, 0, 1))/1200)
        p = np.cumsum(f)/HZ+r.random(); y = np.zeros(len(t), F4); f0 = _hz(m)
        for i in range(1, 40):
            g = f0*i
            if g > 9000: break
            a, n = (sum(b*math.exp(-.5*((g-c*co)/w)**2)+.025*b/(1+((g-c*co)/(2.5*w))**2) for c, w, b in DANG[q]) for q in (chinh, dau or chinh)); y += (F4(n*.5)*(1-mo)+F4(a)*mo)*np.sin(2*pi*((p*i) % 1)).astype(F4)/i**.35
        y += .05*_loc(r.standard_normal(len(t)).astype(F4), 2500, 7000)*mo; q = r.uniform(-.8, .8)
        x += np.stack([y*math.cos((q+1)*pi/4), y*math.sin((q+1)*pi/4)], 1)
    e = np.minimum(1, t/.022)*np.where(t > d, np.maximum(0, 1-(t-d)/.085), 1); return _mep(x*e[:, None].astype(F4))


def _huyt(m, d, v, r):
    t = _t(d+.08); f = _hz(m)*2**((-90*np.exp(-t/.022)+14*np.sin(2*pi*5.6*t)*np.clip((t-.12)/.2, 0, 1))/1200); p = np.cumsum(f)/HZ
    x = np.sin(2*pi*(p % 1))+.05*np.sin(2*pi*(2*p % 1))+.1*_loc(r.standard_normal(len(t)).astype(F4), min(_hz(m)*.8, 9000), min(_hz(m)*1.6, 16000)); return _mep((x*np.minimum(1, t/.03)*np.where(t > d, np.maximum(0, 1-(t-d)/.075), 1)).astype(F4))


def _sao(m, d, v, r):
    t = _t(d+.1); f = _hz(m)*2**((-30*np.exp(-t/.03)+11*np.sin(2*pi*5.2*t)*np.clip((t-.18)/.25, 0, 1))/1200); p = np.cumsum(f)/HZ; h = np.minimum(1, t/.045)*np.where(t > d, np.maximum(0, 1-(t-d)/.095), 1)
    x = sum(a*np.sin(2*pi*(p*i % 1)) for i, a in enumerate((1, .3, .13, .04), 1))+.12*_loc(r.standard_normal(len(t)).astype(F4), min(_hz(m)*1.2, 8000), min(_hz(m)*4, 18000))*(1+2*np.exp(-t/.03)); return _mep((x*h).astype(F4))


def _tram(m, d, v, r):
    """Trầm điện: sóng răng cưa qua lọc đóng nhanh cho rõ nốt, dưới có sóng tròn cho dày, hơi bão hòa để loa nhỏ vẫn nghe ra."""
    t = _t(d+.04); f = _hz(m); y = _rang(f, t, r, 0)+.5*_rang(f, t, r, 7); y = _quet(y, np.clip((350+2300*v*np.exp(-t/.07))*(f/60)**.3, 80, 9000), 1.1)
    x = np.tanh(2.3*(.6*y+.8*np.sin(2*pi*(f*t % 1))))+.12*np.sin(2*pi*(3*f*t % 1))+.08*np.sin(2*pi*(4*f*t % 1))+.12*np.exp(-t/.006)*np.sin(2*pi*1900*t); return _mep((x*(.72+.28*np.exp(-t/.16))*np.exp(-np.maximum(t-d, 0)/.012)).astype(F4), .002, .012)


def _tuba(m, d, v, r):
    t = _t(d+.05); f = _hz(m)*2**(-35*np.exp(-t/.03)/1200); p = np.cumsum(f)/HZ; x = sum(a*np.sin(2*pi*(p*i % 1))*(1-np.exp(-t/(.006*i))) for i, a in enumerate((1, .85, .6, .38, .22, .13, .07), 1))
    return _mep((x*np.minimum(1, t/.014)*(.7+.3*np.exp(-t/.1))*np.exp(-np.maximum(t-d, 0)/.018)).astype(F4), .002, .012)


def _dan(m, d, v, r):
    """Đàn phím: mỗi nốt hai dây lệch nhẹ, búa gõ, hòa âm cao tắt nhanh."""
    a, b = (_day(m+c, d, v, r, 22, 1.5, .12, .75, .00025, .12) for c in ((-.02, .025) if m >= 55 else (0., 0.))); n = min(len(a), len(b)); return np.stack([a[:n]+.5*b[:n], .5*a[:n]+b[:n]], 1)


def _chop(m, d, v, r): t = _t(d+.25); f = _hz(m); return _mep((np.sin(2*pi*(f*t % 1)+2.2*v*np.exp(-t/.09)*np.sin(2*pi*(f*3.01*t % 1)))*np.exp(-t/.28)+.5*np.exp(-t/.05)*_rang(f*2, t, r, 5)).astype(F4), .001, .03)      # tiếng gảy điện tử sáng


NC = {
    'uke': (lambda m, d, v, r: _day(m, d, v, r, 18, .42, .23, .85, .00003, .35, ((290, 1.25, 1.2), (560, 1.3, .6))), -14.),
    'guitar': (lambda m, d, v, r: _day(m, d, v, r, 26, .8, .17, .8, .00005, .3, ((110, 1.3, .8), (230, 1.3, .7))), -14.),
    'bup': (lambda m, d, v, r: _day(m, min(d, .12), v, r, 16, .17, .29, .8, .00008, .25, ((300, 1.4, .9), (900, 1.3, .3))), -11.),      # dây bật (pizzicato)
    'moc': (lambda m, d, v, r: _thanh(m, d, v, r, (1, 3.93, 9.2), (1, .3, .1), .2, .25, 1800), -11.), 'xylo': (lambda m, d, v, r: _thanh(m, d, v, r, (1, 3., 6.1), (1, .45, .2), .13, .5, 3500), -13.),
    'chuong': (lambda m, d, v, r: _thanh(m, d, v, r, (1, 2.76, 5.4), (1, .35, .12), .75, .15, 6000), -18.), 'hop_nhac': (lambda m, d, v, r: _thanh(m, d, v, r, (1, 2.01, 6.2), (1, .2, .1), .9, .12, 5000), -14.),
    'dan': (_dan, -13.), 'gay': (_chop, -16.), 'tram': (_tram, -10.), 'tuba': (_tuba, -11.), 'huyt': (_huyt, -14.),
    'ken': (lambda m, d, v, r: _bo(m, d, v, r, 3, 9, ((0, 900), (.035, 5200), (.3, 3400), (1, 2600)), .012, .07, .0025, .5), -13.),
    'ken_to': (lambda m, d, v, r: _bo(m, d, v, r, 3, 8, ((0, 500), (.05, 1900), (1, 1100)), .018, .08, 0, .3), -13.),
    'day': (lambda m, d, v, r: _bo(m, d, v, r, 5, 13, ((0, 2600), (1, 3400)), .09, .28, .0035, .9), -17.), 'day_ngat': (lambda m, d, v, r: _bo(m, min(d, .13), v, r, 4, 12, ((0, 5200), (1, 1500)), .006, .08, 0, .8), -14.),
    'nen': (lambda m, d, v, r: _bo(m, d, v, r, 5, 15, ((0, 900), (.5, 1500), (1, 1000)), .22, .5, .002, 1.), -20.), 'sieu': (lambda m, d, v, r: _bo(m, d, v, r, 7, 22, ((0, 7500), (1, 4200)), .004, .09, 0, 1.), -17.),
    'thep': (lambda m, d, v, r: _thanh(m+.12*r.uniform(-1, 1), d, v, r, (1, 2.003, 3.01, 4.2), (1, .75, .3, .12), .55, .2, 2600), -13.), 'sao': (_sao, -15.), 'tranh': (lambda m, d, v, r: _day(m, d, v, r, 24, .75, .1, .7, .00004, .4, ((420, 1.3, .6),)), -14.), 'phong_cam': (lambda m, d, v, r: _bo(m, d, v, r, 3, 10, ((0, 3200), (1, 4200)), .02, .06, 0, .5), -15.),
    'na': (_giong, -13.), 'he': (lambda m, d, v, r: _giong(m, d, v, r, '', 'e', 7, -3.), -13.),
}


# trống: (tiếng, dB)
def _tr_cai(v, r): t = _t(.38); p = 47*t+5.2*(1-np.exp(-t/.016))*.5+1.1*(1-np.exp(-t/.05)); return np.tanh(1.7*np.sin(2*pi*p)*np.exp(-t/.13))+.5*v*_loc(r.standard_normal(len(t)).astype(F4), 2000, 9000)*np.exp(-t/.004)+.25*np.sin(2*pi*(170*t+1.5*(1-np.exp(-t/.006))))*np.exp(-t/.03)
def _tr_con(v, r): t = _t(.26); n = r.standard_normal(len(t)).astype(F4); return .8*np.sin(2*pi*(188*t+.9*(1-np.exp(-t/.01))))*np.exp(-t/.055)+.4*np.sin(2*pi*331*t)*np.exp(-t/.035)+.75*_loc(n, 1400, 9500)*np.exp(-t/(.05+.03*v))+.5*_loc(n, 5000)*np.exp(-t/.012)
def _vo_tay(v, r):
    t = _t(.3); x = np.zeros((len(t), 2), F4)
    for i in range(7):      # nhiều đôi tay, không đều tăm tắp
        s = r.uniform(0, .022); e = np.where(t >= s, np.exp(-(t-s).clip(0)/r.uniform(.006, .018)), 0); q = r.uniform(-.9, .9); f = r.uniform(950, 1900); y = _loc(r.standard_normal(len(t)).astype(F4), f*.7, f*1.9)*e; x += np.stack([y*(1-q), y*(1+q)], 1).astype(F4)
    return x+.16*_loc(r.standard_normal((len(t), 2)).astype(F4), 1200, 6000)*np.exp(-t/.07)[:, None]
def _mu(v, r, dai=.035): t = _t(dai*6); k = sum(np.sign(np.sin(2*pi*f*t+r.uniform(0, 6))) for f in (3217, 4421, 5233, 6011, 7349, 8117)); return _loc((.35*k+r.standard_normal(len(t))).astype(F4), 7200, None, 3)*np.exp(-t/dai)
def _xoc(v, r): t = _t(.09); return _loc(r.standard_normal(len(t)).astype(F4), 5200, 13000)*np.sin(pi*np.clip(t/.085, 0, 1)**.55)**2
def _luc_lac(v, r): t = _t(.2); k = sum(np.sin(2*pi*f*t+r.uniform(0, 6))*np.exp(-t/r.uniform(.03, .08)) for f in r.uniform(6000, 12500, 9)); return .3*k+.7*_loc(r.standard_normal(len(t)).astype(F4), 7000)*np.exp(-t/.03)
def _cham(v, r, dai=1.9):
    t = _t(dai); k = sum(np.sin(2*pi*f*t+r.uniform(0, 6))*np.exp(-t/r.uniform(.2, .7)) for f in r.uniform(2800, 11000, 24)); x = np.stack([.12*k+_loc(r.standard_normal(len(t)).astype(F4), 3200)*np.exp(-t/(dai*.24)) for _ in (0, 1)], 1); return x
def _tom(v, r, f=110): t = _t(.45); return np.sin(2*pi*(f*t+1.3*(1-np.exp(-t/.03))))*np.exp(-t/.13)+.25*_loc(r.standard_normal(len(t)).astype(F4), 800, 5000)*np.exp(-t/.012)
def _go(v, r, f=880): t = _t(.12); return (np.sin(2*pi*f*t)+.5*np.sin(2*pi*f*2.57*t))*np.exp(-t/.022)+.3*_loc(r.standard_normal(len(t)).astype(F4), 1500, 6000)*np.exp(-t/.003)
def _bung_tay(v, r): t = _t(.14); return _loc(r.standard_normal(len(t)).astype(F4), 1700, 3600)*np.exp(-t/.011)+.5*np.sin(2*pi*2250*t)*np.exp(-t/.008)
def _dang_len(v, r, d=1.): t = _t(d); u = t/d; x = np.stack([A.loc_dong(r.standard_normal(len(t)).astype(F4), HZ, 500*(16**u), 'dai', 1.2) for _ in (0, 1)], 1); return x*(u**2.2)[:, None]


def _conga(v, r, f=210): t = _t(.3); return np.sin(2*pi*(f*t+.35*(1-np.exp(-t/.012))))*np.exp(-t/.075)+.4*np.sin(2*pi*f*2.4*t)*np.exp(-t/.02)+.35*_loc(r.standard_normal(len(t)).astype(F4), 1200, 5000)*np.exp(-t/.006)
def _chuong_xe(v, r): t = _t(.28); return sum(np.sin(2*pi*f*t+r.uniform(0, 6))*np.exp(-t/r.uniform(.05, .12)) for f in r.uniform(4200, 9500, 14))*(1+.5*np.sin(2*pi*31*t))


TRONG = {'cai': (_tr_cai, -6., 0), 'con': (_tr_con, -9., .03), 'vo': (_vo_tay, -11., 0), 'mu': (_mu, -24., .28), 'mu_mo': (lambda v, r: _mu(v, r, .13), -22., .28), 'xoc': (_xoc, -25., -.4), 'lac': (_luc_lac, -23., .5), 'cham': (_cham, -16., -.15),
         'tom1': (lambda v, r: _tom(v, r, 165), -12., .35), 'tom2': (lambda v, r: _tom(v, r, 122), -11., 0), 'tom3': (lambda v, r: _tom(v, r, 88), -10., -.35), 'go': (_go, -19., .35), 'go2': (lambda v, r: _go(v, r, 640), -19., -.35), 'bung': (_bung_tay, -17., -.2), 'dang': (lambda v, r: _dang_len(v, r, 1.8), -20., 0), 'conga': (_conga, -14., -.35), 'conga2': (lambda v, r: _conga(v, r, 155), -14., .3), 'chuong_xe': (_chuong_xe, -23., .3)}
BE = {'tram': 'tram', 'tuba': 'tram', 'na': 'giong', 'he': 'giong', **dict.fromkeys(('uke', 'guitar', 'dan', 'sieu', 'gay', 'nen', 'day', 'day_ngat'), 'hoa')}      # còn lại là 'giai'; trống là 'trong'
VANG = {'giai': .2, 'hoa': .16, 'giong': .26, 'tram': 0., 'trong': .07}
LECH = {'uke': -.45, 'guitar': .45, 'chuong': .3, 'xylo': .25, 'moc': -.1, 'bup': .15, 'huyt': -.15, 'gay': .25}


def _to_tai(x):
    """Độ to một tiếng ở 0,1 giây to nhất (lọc theo tai người), để cân nhạc cụ với nhau."""
    y = sosfilt(A._loc_k(HZ), x if x.ndim == 2 else np.stack([x, x], 1), axis=0); p = (y**2).sum(1); w = min(len(p), int(.1*HZ)); c = np.concatenate([[0.], np.cumsum(p, dtype=np.float64)]); return math.sqrt(max(1e-12, float((c[w:]-c[:-w]).max())/(.1*HZ)))


@lru_cache(6000)
def _tieng(ten, m, d, v, lan):
    r = _r(ten, m, v, lan)
    if ten in TRONG: f, db, _ = TRONG[ten]; x = np.asarray(f(v/3, r), F4); x = _mep(x.copy(), .0003, .01)
    else: f, db = NC[ten]; x = np.asarray(f(m, d, v/3, r), F4)
    return x*F4(10**(db/20)/_to_tai(x))


# ───────────────────────── phối khí từng kiểu chặng ─────────────────────────
class Ban:
    """Các nốt của một chặng, tính theo phách."""
    def __init__(s, B, thu=None): s.mau_nhac = thu; s.B, s.tu, s.not_, s.trong = B, 0, [], []
    def thu(s, md): return md if s.mau_nhac is None else s.mau_nhac      # giọng thứ hay trưởng: theo kiểu chặng, trừ khi người dùng chọn
    def n(s, nc, t, d, m, v=.8):
        if s.tu-.001 <= t < s.B-.02: s.not_.append((t, min(d, s.B-t), nc, int(m), v))
    def t(s, ten, t, v=.8):
        if s.tu-.001 <= t < s.B-.02: s.trong.append((t, ten, v))
    def mau(s, t0, hang, v=1., nua=.25):
        """Một ô trống viết bằng chữ: X mạnh, x vừa, o nhẹ, mỗi chữ một phần tư phách."""
        for ten, h in hang.items():
            for i, c in enumerate(h):
                if c in 'Xxo': s.t(ten, t0+i*nua, {'X': 1., 'x': .72, 'o': .42}[c]*v)


def _the(ns, goc, lo, hi):
    """Xếp hợp âm gọn trong khoảng lo..hi."""
    return sorted({(lambda m: m+12 if m < lo else m-12 if m > hi else m)(lo+(goc+k-lo) % 12) for k in ns})


def _duoi_bac(m, ns, goc): return next(x for x in range(m-3, m-10, -1) if (x-goc) % 12 in {k % 12 for k in ns})


def _hop_tai(H, t): return next(h for h in reversed(H) if h[0] <= t+1e-6)


def _khoi(p, gon=32):
    """Lần lượt từng câu: (thứ tự, phách đầu câu). Câu cuối thiếu chỗ thì bỏ phần đầu chứ không cắt phần kết, nên chặng nào cũng khép câu đúng lúc hết."""
    for k, t0 in enumerate(range(0, p.B, gon)): p.tu = t0; yield k, min(t0, p.B-gon)
    p.tu = 0


def _lan_trong(p, t, kieu='day'):
    """Câu trống dẫn sang chặng sau, kết đúng phách t."""
    for i, (x, v) in enumerate((('tom1', .6), ('tom1', .7), ('tom2', .8), ('tom3', 1.)) if kieu == 'nhe' else (('con', .5), ('con', .6), ('tom1', .8), ('tom1', .85), ('tom2', .9), ('tom2', .95), ('tom3', 1.), ('tom3', 1.))): p.t(x, t-(1 if kieu == 'nhe' else 2)+i*.25, v)


def _nen_vui(p, t0, H, goc, muc, uke=True, sac='uke'):
    """Trầm và đệm của các chặng vui. muc 0..3 là độ dày."""
    for t, d, ns, tr in H:
        b = goc-24+tr; b = b-12 if b > 52 else b; b = b+12 if b < 36 else b; k5 = b+7 if b < 46 else b-5
        for u in np.arange(0, d, 4): [p.n('tram', t0+t+u+x, l, m, v) for x, l, m, v in ((0, .9, b, 1.), (1.5, .4, b, .8), (2, .9, k5 if d >= 4 else b, .9), (3, .4, b, .75), (3.5, .4, b+12, .7)) if u+x < d]
        V = _the(ns, goc, 62, 74)
        if uke:
            for u, l, v in ((0, .5, .85), (1, .3, .6), (1.5, .4, .8), (2.5, .4, .85), (3, .3, .6), (3.5, .35, .75)):
                if u < d or d < 4 and u < d:
                    for c, m in enumerate(V if u % 1 == 0 else V[::-1]): p.n(sac, t0+t+u+c*.022, l, m, v)
        if muc >= 2:
            for x in np.arange(.5, d, 1): [p.n('guitar', t0+t+x+c*.015, .22, m-12, .6) for c, m in enumerate(V)]
        if muc >= 3: [p.n('nen', t0+t, d, m, .7) for m in _the(ns, goc, 57, 70)]


TRONG_VUI = {'cai': 'X.....x.X.......', 'con': '....X.......X..o', 'vo': '....X.......X...', 'mu': 'x.o.x.o.x.o.x.o.', 'xoc': 'oxoxoxoxoxoxoxox', 'lac': '..x...x...x...x.'}
TRONG_MUNG = {'cai': 'X...X...X...X...', 'con': '....X.......X.oo', 'vo': '....X.......X...', 'mu': 'o.o.o.o.o.o.o.o.', 'mu_mo': '..x...x...x...x.', 'xoc': 'oxoxoxoxoxoxoxox', 'lac': 'x.x.x.x.x.x.x.x.'}
TRONG_DUOI = {'cai': 'X..x..X.X..x..X.', 'con': '....X..o.o..X...', 'mu': 'xoxoxoxoxoxoxoxo', 'xoc': '..x...x...x...x.', 'tom3': '............x.x.'}


def _mo_man(p, goc, **k):
    for i, t0 in _khoi(p):
        b = 'A'; H = hop(b, p.thu(False)); M = cau(b, p.thu(False)); day = i > 0 or p.B < 40
        for t, d, n in M:
            m = goc+n; p.n('moc', t0+t, min(d, .5), m, .8); p.n('bup', t0+t, .2, m-12, .8)
            if t >= 16 or i: p.n('chuong', t0+t, .4, m+12, .55)
        for t, d, ns, tr in H:
            a = goc-24+tr; a = a-12 if a > 50 else a; q = a+7 if a < 43 else a-5
            for u in np.arange(0, d, 2): p.n('tuba', t0+t+u, .55, a if u % 4 == 0 else q, .9); [p.n('bup', t0+t+u+1, .2, m, .65) for m in _the(ns, goc, 60, 72)]
            if t >= 16 or i: [p.n('uke', t0+t+u+c*.02, .3, m, .6) for u in np.arange(.5, d, 1) for c, m in enumerate(_the(ns, goc, 62, 74))]
        for o in range(8):
            u = t0+4*o; p.mau(u, {'bung': '....X.......X...', 'xoc': 'o.x.o.x.o.x.o.x.'}, .9)
            if o % 2: p.mau(u, {'go': '..........x.xx..', 'go2': '............x...'}, .7)
            if o >= 4 or i: p.mau(u, {'cai': 'X.......X.....o.', 'vo': '....x.......X...', 'mu': 'o.o.o.o.o.o.o.o.'}, .85)
        for t, n in ((7.5, 7), (15.5, 12)): p.n('huyt', t0+t-.35, .28, goc+n+5, .7); p.n('huyt', t0+t, .42, goc+n+12, .8)      # huýt sáo trả lời


def _chu_de(p, goc, muc=2, **k):
    for i, t0 in _khoi(p):
        b = 'AB'[i % 2] if p.B > 40 else 'A'; H = hop(b, p.thu(False)); M = cau(b, p.thu(False)); _nen_vui(p, t0, H, goc, muc+(i > 0))
        for t, d, n in M:
            m = goc+n; ns = _hop_tai(H, t)[2]; p.n('moc', t0+t, d, m, .85); p.n('chuong', t0+t, d, m+12, .6)
            if b == 'B' or t >= 16 or i: p.n('na', t0+t, d*.92, m if m <= 79 else m-12, .8)
            if b == 'B' or i: p.n('ken', t0+t, d*.8, m-12, .65)
            if d >= 1: p.n('huyt', t0+t, d*.9, m+12, .6) if b == 'B' else p.n('bup', t0+t, .2, _duoi_bac(m, ns, goc), .6)
        for o in range(8): p.mau(t0+4*o, TRONG_VUI, .95)
        p.t('cham', p.tu, .8); _lan_trong(p, t0+32, 'day' if i % 2 else 'nhe')


def _duoi(p, goc, **k):
    for i, t0 in _khoi(p):
        b = 'AB'[i % 2]; H = hop(b, p.thu(True)); M = cau(b, p.thu(True))
        for t, d, ns, tr in H:
            a = goc-24+tr; a = a-12 if a > 49 else a; V = _the(ns, goc, 57, 69)
            for j, u in enumerate(np.arange(0, d, .5)): p.n('tram', t0+t+u, .38, a+(12 if j % 4 == 3 else 0), 1. if j % 2 == 0 else .8); [p.n('day_ngat', t0+t+u, .12, m, .85 if j % 4 in (0, 3) else .55) for m in V]
            for u in ((0, 1.5, 3) if d >= 4 else (0, 1.5)): [p.n('ken', t0+t+u, .22, m+12, .9) for m in V[-2:]]; p.n('ken_to', t0+t+u, .25, a+12, .9)
        for t, d, n in M:
            m = goc+n; p.n('xylo', t0+t, .3, m+12, .9); p.n('ken', t0+t, d*.7, m, .85)
            if d >= 1: p.n('xylo', t0+t+.5, .2, m+12, .6); p.n('xylo', t0+t+.25, .2, _duoi_bac(m+12, _hop_tai(H, t)[2], goc), .55)
        for o in range(8):
            p.mau(t0+4*o, TRONG_DUOI, .95)
            if i: p.mau(t0+4*o, {'lac': 'x.x.x.x.x.x.x.x.', 'vo': '....x.......x...'}, .8)
            if o % 4 == 3: [p.n('bup', t0+4*o+2+j*.25, .15, goc+12+x, .75) for j, x in enumerate((0, 2, 3, 5, 7, 8, 10 if b == 'B' else 11, 12))]      # chạy thang âm lên
        p.t('cham', p.tu, .9); p.t('cham', t0+16, .55); _lan_trong(p, t0+32)


def _ron_ren(p, goc, **k):
    for i, t0 in _khoi(p):
        H = hop('A', p.thu(True)); M = cau('A', p.thu(True))
        for t, d, ns, tr in H:
            a = goc-24+tr; a = a-12 if a > 47 else a
            for u, x in ((0, 0), (1, 7), (2, 12), (3, 6)):      # bước chân rón rén, có nốt lạc nửa cung
                if u < d: p.n('bup', t0+t+u, .2, a+12+x, .8); p.n('tuba', t0+t+u, .28, a, .45) if u % 2 == 0 else None
            [p.n('nen', t0+t, d, m, .5) for m in _the(ns, goc, 55, 66)[:2]]
        for t, d, n in M:
            if t % 8 < 4: p.n('moc', t0+t, .3, goc+n-12, .7); p.n('hop_nhac', t0+t, .4, goc+n+12, .45)      # chỉ hỏi, để trống câu trả lời
            elif t % 8 >= 6.5: p.n('hop_nhac', t0+t, .8, goc+n+12, .5)
        for o in range(8):
            p.mau(t0+4*o, {'go': 'x.......x.......', 'go2': '....x.......x...', 'xoc': '..o...o...o...o.'}, .75)
            if o % 2: p.n('bup', t0+4*o+2.5, .12, goc+11, .6); p.n('bup', t0+4*o+3, .12, goc+12, .7)
            if i or o >= 4: p.mau(t0+4*o, {'tom3': 'x.......o.x.....'}, .6)
        for x in range(0, 8): p.t('mu', t0+30+x*.25, .25+.08*x)


def _buon(p, goc, **k):      # chậm một nửa: một ô của chủ đề trải thành hai
    for i, t0 in _khoi(p, 64):
        H = hop('A', p.thu(True)); M = cau('A', p.thu(True))
        for t, d, ns, tr in H:
            t, d = t*2, d*2; a = goc-24+tr; a = a+12 if a < 41 else a; p.n('dan', t0+t, d, a, .6); p.n('dan', t0+t, d, a-12, .5); V = _the(ns, goc, 55, 68); L = [V[0], V[1], V[-1], V[1]+12, V[-1], V[1]]
            for j, u in enumerate(np.arange(1, d, 1)): p.n('dan', t0+t+u, 1.6, L[j % len(L)], .42)
            if t >= 16 or i: [p.n('day', t0+t, d, m, .5) for m in V[:3]]; p.n('day', t0+t, d, a, .5)
        for t, d, n in M:
            if d <= .5 and t % 1: continue      # bỏ nốt lướt cho thoáng
            p.n('dan', t0+2*t, max(2., 2*d), goc+n, .68)
            if t >= 8 or i: p.n('hop_nhac', t0+2*t, 2*d, goc+n+12, .38)
            if t >= 16: p.n('day', t0+2*t, max(1.8, 2*d)*.98, goc+n, .7)


def _mung(p, goc, **k):
    for i, t0 in _khoi(p):
        b = 'ABA'[i % 3]; H = hop(b, p.thu(False)); M = cau(b, p.thu(False)); _nen_vui(p, t0, H, goc, 2)
        for t, d, ns, tr in H:
            V = _the(ns, goc, 60, 73)
            for u, l, v in ((0, .6, .95), (.75, .55, .8), (1.5, .4, .9), (2.5, .4, .85), (3.25, .6, .9)):
                if u < d: [p.n('sieu', t0+t+u, l, m, v) for m in V]; [p.n('ken', t0+t+u, l*.7, m, v*.8) for m in V[-2:]] if i or t >= 16 else None
            L = [*V, V[0]+12]; [p.n('gay', t0+t+j*.25, .2, L[(j*3) % len(L)]+12, .7 if j % 4 == 0 else .48) for j in range(int(d*4))]
        for t, d, n in M:
            m = goc+n; c = m if m <= 79 else m-12; ns = _hop_tai(H, t)[2]; p.n('na', t0+t, d*.92, c, .95); p.n('na', t0+t, d*.92, _duoi_bac(c, ns, goc), .6); p.n('ken', t0+t, d*.8, m-12, .65); p.n('moc', t0+t, d, m, .7); p.n('chuong', t0+t, d, m+12, .7)
        for o in range(8):
            p.mau(t0+4*o, TRONG_MUNG, 1.)
            if o % 4 == 3: p.n('he', t0+4*o+3, .42, goc+4, .95); p.n('he', t0+4*o+3, .42, goc-3, .7)
        p.t('cham', p.tu, 1.); p.t('cham', t0+16, .7); _lan_trong(p, t0+32)


def _ket(p, goc, **k):
    """Câu chót: nửa sau chủ đề rồi một cú dừng, ngân tới hết."""
    B = p.B; n = max(0, min(16, int((B-4)//4)*4)); H = hop('A', p.thu(False)); M = cau('A', p.thu(False)); ba = 3 if p.thu(False) else 4; t0 = n-28      # ô 8 của chủ đề rơi đúng vào nốt dừng
    for t, d, m in M:
        if 0 <= t0+t < n: p.n('na', t0+t, d*.9, goc+m, .9); p.n('ken', t0+t, d*.8, goc+m, .85); p.n('moc', t0+t, d, goc+m, .8); p.n('chuong', t0+t, d, goc+m+12, .7)
    q = Ban(n)
    if n: _nen_vui(q, t0, H, goc, 2); [q.mau(4*o, TRONG_MUNG, 1.) for o in range(n//4)]; _lan_trong(q, n)
    p.not_ += q.not_; p.trong += q.trong
    for nc, ms, v in (('sieu', (0, ba, 7, 12), .9), ('ken', (0, ba, 7, 12), 1.), ('uke', (0, ba, 7), 1.), ('dan', (-24, -12, 0, ba, 7), 1.), ('tram', (-24,), 1.), ('chuong', (12, 12+ba, 24), .8), ('na', (ba, 7, 0), .9)):
        for m in ms: p.n(nc, n, B-n if nc in ('dan', 'uke', 'chuong') else min(1.1 if nc != 'na' else 2., B-n), goc+m+(12 if nc == 'tram' and goc+m < 33 else 0), v)
    for x in ('cai', 'con', 'vo', 'cham'): p.t(x, n, 1.)


def _ket_em(p, goc, **k):
    """Kết nhẹ cho chặng êm: một hợp âm rải chậm rồi tắt dần."""
    ba = 3 if p.thu(True) else 4
    for i, (nc, m, v) in enumerate((('dan', -24, .6), ('dan', -12, .5), ('dan', 0, .6), ('dan', ba, .5), ('dan', 7, .5), ('hop_nhac', 12, .5), ('hop_nhac', 24, .4))): p.n(nc, i*.12, p.B, goc+m, v)
    [p.n('day', 0, p.B*.7, goc-12+m, .5) for m in (0, ba, 7)]


PHOI = {'mo_man': _mo_man, 'chu_de': _chu_de, 'duoi': _duoi, 'ron_ren': _ron_ren, 'buon': _buon, 'mung': _mung, 'ket': _ket, 'ket_em': _ket_em}
MUC = {'mo_man': -1.5, 'chu_de': 0., 'duoi': .5, 'ron_ren': 1.5, 'buon': 2.5, 'mung': 1., 'ket': 1., 'ket_em': 0.}      # dB; hai chặng êm vốn đã ít nhạc cụ nên không hạ thêm


# ───────────────────────── dựng tiếng ─────────────────────────
def _nen_muot(x, nguong, ti, vao=.01, nha=.15, bu=0.):
    """Nén theo độ to chung hai kênh, cửa sổ mềm. Trả về hệ số từng mẫu."""
    b = 48; n = len(x)//b+1; p = np.abs(x).max(1); e = np.maximum.reduceat(p, np.arange(0, len(p), b)) if len(p) else p; L = 20*np.log10(e+1e-6); qua = L-nguong; w = 6.; g = np.where(qua < -w/2, 0, np.where(qua > w/2, qua, (qua+w/2)**2/(2*w)))*(1/ti-1)
    a, c = math.exp(-b/HZ/vao), math.exp(-b/HZ/nha); y = np.empty(len(g)); s = 0.
    for i, v in enumerate(g): k = a if v < s else c; s = k*s+(1-k)*v; y[i] = s
    return (10**((np.interp(np.arange(len(x)), np.arange(len(y))*b+b/2, y)+bu)/20)).astype(F4)[:, None]


def _ke(x, hz, db, q=.7, loai='chuong'):
    """Chỉnh âm sắc: 'chuong' quanh một tần số, 'thap', 'cao' là hai đầu dải."""
    G = 10**(db/40); w = 2*pi*hz/HZ; c, s = math.cos(w), math.sin(w)/(2*q)
    if loai == 'chuong': b, a = (1+s*G, -2*c, 1-s*G), (1+s/G, -2*c, 1-s/G)
    else:
        d = 1 if loai == 'thap' else -1; r = 2*math.sqrt(G)*s; b = (G*((G+1)-d*(G-1)*c+r), d*2*G*((G-1)-d*(G+1)*c), G*((G+1)-d*(G-1)*c-r)); a = ((G+1)+d*(G-1)*c+r, -d*2*((G-1)+d*(G+1)*c), (G+1)+d*(G-1)*c-r)
    return lfilter(np.array(b)/a[0], np.array(a)/a[0], x, axis=0).astype(F4)


def dinh_that(x):
    """Đỉnh giữa các mẫu (đo ở tần số gấp bốn), vì loa phát ra sóng liền chứ không phải từng mẫu."""
    return max(float(np.abs(resample_poly(x[i:i+HZ*20], 4, 1, axis=0)).max()) for i in range(0, max(1, len(x)), HZ*20))


def xep(doan):
    """Bảng chặng -> [(kiểu, từ, đến, số phách, giây mỗi phách, chặng)]. Mỗi chặng kết đúng giây đã hẹn."""
    ra = []; t = float(doan[0].get('tu', 0)) if doan else 0.
    for d in doan:
        if d.get('kieu') not in KIEU: raise ValueError(f"không có kiểu nhạc '{d.get('kieu')}', chọn trong: {', '.join(KIEU)}")
        den = float(d['den']); dai = den-t
        if not .9 <= dai <= 900: raise ValueError(f"chặng {d['kieu']} dài {dai:.1f} giây, cần từ 0,9 giây trở lên")
        nhip = float(d.get('nhip') or KIEU[d['kieu']]); B = max(2, round(dai*nhip/60)); ra.append((d['kieu'], t, den, B, dai/B, d)); t = den
    return ra


NC_APP = {'mo_go': 'moc', 'chuong_nho': 'hop_nhac', 'sao': 'sao', 'huyt_sao': 'huyt', 'dan_tranh': 'tranh', 'dan_piano': 'dan', 'dan_guitar': 'guitar', 'day_keo': 'day', 'gay_day': 'bup', 'ken': 'ken', 'phong_cam': 'phong_cam'}      # tên nhạc cụ trong app


def _moc(B, q, nhan):
    """Các mốc (phách, giây) của chặng: co giãn nhẹ từng khúc để phách gần nhất rơi đúng vào mỗi cú nhấn. Chỗ nào phải co giãn quá 12% thì để nguyên, cú nhấn đứng lệch phách."""
    m = [(0, 0.), (B, B*q)]
    for x in sorted(nhan):
        k = round(x/q); i = next((j for j in range(1, len(m)) if m[j][0] > k), 0)
        if i and 0 < k and m[i-1][0] < k and all(abs((b[1]-a[1])/((b[0]-a[0])*q)-1) < .12 for a, b in ((m[i-1], (k, x)), ((k, x), m[i]))): m.insert(i, (k, x))
    return [a for a, _ in m], [b for _, b in m]


def soan(doan, giong=0, chinh=None, thu=None, hat=1):
    """Viết cả bản thành nốt: {'not': [(giây, dài, nhạc cụ, midi, mạnh)], 'trong': [(giây, tiếng, mạnh)], 'phach': [...], 'chang': [...]}."""
    N, T, P, C, NG = [], [], [], [], []; X = xep(doan); r = _r('nguoi', len(doan), hat)
    for i, (kieu, t0, t1, B, q, d) in enumerate(X):
        goc = 72+giong+(2 if kieu == 'mung' or (kieu == 'ket' and i and X[i-1][0] == 'mung') else 0)+int(d.get('giong', 0)); p = Ban(B, thu); PHOI[kieu](p, goc); g = 10**(MUC[kieu]/20)
        if i+1 < len(X) and kieu in ('mo_man', 'ron_ren') and X[i+1][0] not in ('buon', 'ron_ren'): _lan_trong(p, B, 'day')
        if i+1 < len(X) and kieu in ('mo_man', 'ron_ren', 'buon') and X[i+1][0] in ('mung', 'duoi', 'chu_de') and B > 8: p.t('dang', B-4, 1.)
        if chinh: p.not_ = sorted({(t, l, chinh if nc in ('moc', 'xylo', 'na', 'hop_nhac') or (nc, kieu) == ('dan', 'buon') and v > .6 else nc, m, v) for t, l, nc, m, v in p.not_}, key=lambda q: (q[0], q[2], q[3], q[4], q[1]))      # nhạc cụ chính do người dùng chọn
        nghi = [tuple(map(float, x)) for x in d.get('nghi', ())]; NG += nghi; im = lambda t: any(a-.005 <= t < b-.02 for a, b in nghi); lac = .06 if kieu == 'mo_man' else 0.; moc = _moc(B, q, [float(x)-t0 for x in d.get('nhan', ())]); gio = lambda u: t0+float(np.interp(u+(lac if abs(u % 1-.5) < .02 else 0), *moc))      # mở màn hơi lắc lư
        cat = lambda t, l: min([l]+[max(.03, a-t) for a, b in nghi if t < a])
        for u, l, nc, m, v in p.not_:
            t = gio(u)+(0 if u < .01 else r.normal(0, .0035))
            if not im(t): N.append((max(0., t), cat(t, max(.05, l*q)), nc, m, v*(1+r.normal(0, .04)), g))
        for u, x, v in p.trong:
            t = gio(u)+(0 if u < .01 else r.normal(0, .002))
            if not im(t): T.append((max(0., t), x, v*(1+r.normal(0, .05)), g))
        for x in d.get('nhan', ()):      # cú nhấn trùng hình: nhịp đã giãn để một phách rơi đúng giây này
            x = float(x); ns = [0, 3 if kieu in ('duoi', 'ron_ren', 'buon') else 4, 7]; [N.append((x, .28, nc, goc+k+o, 1., 1.)) for nc, o in (('ken', 0), ('day_ngat', -12), ('ken_to', -24)) for k in ns]; T += [(x, 'cai', 1., 1.), (x, 'cham', .8, 1.), (x, 'tom3', 1., 1.)]
        P += [gio(j) for j in range(B)]; C.append({'kieu': kieu, 'tu': t0, 'den': t1, 'phach': B, 'nhip': 60/q})
    return {'not': N, 'trong': T, 'phach': P, 'nghi': NG, 'chang': C, 'dai': X[-1][2] if X else 0.}


def tron(b, duoi=0., vong=False):
    """Nốt -> các bè đã cân, mỗi bè (n, 2). duoi: giây thừa để vang tắt hẳn. vong: đuôi quay về đầu để lặp liền."""
    n = int(round((b['dai']+duoi)*HZ)); be = {}; w = np.zeros((n, 2), F4); dem = {}
    def dat(ten, x, t, to, lech=0.):
        if ten not in be: be[ten] = np.zeros((n, 2), F4)
        if x.ndim == 1: x = A.hai_ben(x, lech)
        A.dat(be[ten], x, t*HZ, to, vong)
    def lan(*k): dem[k] = dem.get(k, -1)+1; return dem[k] % 3      # ba bản khác nhau của mỗi tiếng, khỏi nghe như máy
    for t, d, nc, m, v, g in b['not']: k = int(np.clip(round(v*3), 1, 3)); dat(BE.get(nc, 'giai'), _tieng(nc, m, round(d*25)/25 or .04, k, lan(nc, m)), t, g*(.35+.65*v), LECH.get(nc, 0.))
    for t, x, v, g in b['trong']: k = int(np.clip(round(v*3), 1, 3)); dat('trong', _tieng(x, 0, 0, k, lan(x)), t, g*v**1.3, TRONG[x][2])
    # trống cái đánh thì trầm và đệm lùi nhẹ cho thoáng
    lui = np.zeros(n//48+2, F4); e = np.exp(-np.arange(0, 300)/90.)*np.minimum(np.arange(300)/4., 1)
    for t, x, v, g in b['trong']:
        if x == 'cai': i = int(t*1000); m = min(300, len(lui)-i); lui[i:i+m] = np.maximum(lui[i:i+m], v*e[:m])
    lui = np.interp(np.arange(n)/48, np.arange(len(lui)), lui).astype(F4)[:, None]
    for ten, sau in (('tram', .45), ('hoa', .28)):
        if ten in be: be[ten] *= 1-sau*lui
    if 'trong' in be: y = be['trong']; be['trong'] = .75*y*_nen_muot(y, -20, 2.5, .012, .12, 2)+.35*np.tanh(3*y)/1.6
    if 'hoa' in be: be['hoa'] = _loc(be['hoa'], 130)
    if 'giai' in be: be['giai'] = _loc(be['giai'], 130)
    if 'giong' in be: be['giong'] = _ke(_loc(be['giong'], 180), 3200, 2.)
    for ten, x in be.items():
        if VANG.get(ten, 0): w += x*F4(VANG[ten])
    be['vang'] = _loc(.9*(A.vang(w, HZ, 1., 1.7, 6500, vong)-w)+.5*(A.vang(w, HZ, 1., .45, 8000, vong)-w), 220)
    for a, c in b.get('nghi', ()):      # im lặng thật: cắt cả đuôi vang
        i, j = max(0, int(a*HZ)), min(n, int(c*HZ)); m = min(j-i, int(.12*HZ)); e = np.zeros(j-i, F4); e[:m] = np.linspace(1, 0, m)**2; k = min(len(e), int(.004*HZ)); e[-k:] = np.maximum(e[-k:], np.linspace(0, 1, k))
        for x in be.values(): x[i:j] *= e[:, None]
    return be


def hoan_thien(be, dich=DICH, vong=False):
    """Trộn các bè rồi làm bản cuối: chỉnh âm sắc, nén nhẹ, ghìm đỉnh, đưa về độ to chuẩn. Trả về (bản trộn, {bè: cùng hệ số})."""
    a = sum(be.values()); a = a*F4(10**((-18-A.do_to(a, HZ))/20)); g0 = None
    a = _loc(a, 30); a = _ke(a, 75, 1., .7, 'thap'); a = _ke(a, 320, -1.5, .9); a = _ke(a, 9500, 2., .7, 'cao')
    a = a*_nen_muot(a, -14, 2., .025, .2, 1.5); k = F4(1.15); a = np.tanh(a*k)/k
    a = a*F4(10**((dich-A.do_to(a, HZ))/20)); tran = DINH
    for _ in range(5):
        y = A.chan_dinh(a, HZ, tran, vong); d = dich-A.do_to(y, HZ); tp = dinh_that(y)
        if abs(d) < .12 and tp <= 10**(-1/20): break
        a = a*F4(10**(d/20)); tran *= min(1., 10**(-1.05/20)/tp)
    return y


KHI = {'nhi_mo_man': 'mo_man', 'nhi_chu_de': 'chu_de', 'nhi_duoi': 'duoi', 'nhi_ron_ren': 'ron_ren', 'nhi_buon': 'buon', 'nhi_mung': 'mung'}      # tên trong tuy_chon_am.json


def mot_bai(g):
    """Một bản lẻ cho kho nhạc của app, theo công thức loại 'nhac'. Dài đúng g['dai'] giây."""
    k = KHI[g['khong_khi']]; D = float(g['dai']); hat = int(g['hat']); lap = g['ket'] == 'lap'; r = _r('bai', k, hat); nhip = {'nhip': float(np.clip(g['nhip'], 60, 190))*(2 if k == 'buon' and g['nhip'] < 100 else 1)} if g['nhip'] else {}
    chu = int(g['chu_am'][1:]) if g['chu_am'] != 'tu' else 0 if hat == 1 else int(r.choice((-3, -2, 0, 2, 3))); chu = chu-12 if chu > 5 else chu; nc = NC_APP.get(g['nhac_cu']) or (None if hat == 1 else r.choice((None, 'sao', 'huyt', 'phong_cam', 'gay')))
    em = k in ('buon', 'ron_ren'); duoi = min(3.2, D*.3) if em else min(60/132*(8 if D >= 14 else 4)+1.2, D*.5)
    b = soan([{'kieu': k, 'den': D, **nhip}] if lap else [{'kieu': k, 'den': D-duoi, **nhip}, {'kieu': 'ket_em' if em else 'ket', 'den': D}], chu, nc, {'tu': None, 'truong': False, 'thu': True}[g['giong']], hat)
    if not g['trong']: b['trong'] = []
    be = tron(b, vong=lap)
    for x, db in (('trong', 8.), ('hoa', 4.)):
        if x in be: be[x] = be[x]*F4(10**(db*(g['soi_dong']-.5)/20))
    if not lap: y = hoan_thien(be); m = int(min(.6, D/10)*HZ); y[-m:] *= (np.linspace(1, 0, m, dtype=F4)**1.5)[:, None]; return y
    n = len(be['vang']); return hoan_thien({x: np.concatenate([y, y]) for x, y in be.items()})[n:]      # xử lý hai vòng liền, lấy vòng sau: chỗ nối như đang chơi tiếp


def phim(doan, giong=0, dich=DICH, be=False):
    """Cả bản nhạc, dài đúng tới `den` của chặng cuối. be=True thì trả thêm các bè chưa làm bản cuối."""
    b = soan(doan, giong); x = tron(b); y = hoan_thien(x, dich); m = min(len(y), int(.02*HZ)); y[-m:] *= np.linspace(1, 0, m, dtype=F4)[:, None]; return (y, x, b) if be else y


def main(d):
    for s in (sys.stdout, sys.stderr):
        try: s.reconfigure(encoding='utf-8')
        except Exception: pass
    if len(d) not in (2, 3): print('Cách dùng: python nhac_phim.py <bang.json> <ra.wav> [thư mục để từng bè]', file=sys.stderr); return 2
    try:
        with open(d[0], encoding='utf-8-sig') as f: x = json.load(f)
        x = x if isinstance(x, dict) else {'doan': x}; y, be, b = phim(x['doan'], int(x.get('giong', 0)), be=True); A.ghi_wav(d[1], y, HZ)
        if len(d) == 3:
            os.makedirs(d[2], exist_ok=True); k = .8/max(1e-6, *(float(np.abs(v).max()) for v in be.values())); [A.ghi_wav(os.path.join(d[2], f'{t}.wav'), v*F4(k), HZ) for t, v in be.items()]
        print(json.dumps({'dai': round(len(y)/HZ, 3), 'chang': b['chang']}, ensure_ascii=False)); return 0
    except (OSError, ValueError, KeyError, TypeError) as e: print(f'Không dựng được nhạc: {e}', file=sys.stderr); return 1


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
