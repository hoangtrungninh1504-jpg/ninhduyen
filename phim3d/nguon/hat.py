"""Ca hát: nhép miệng theo bài hát người dùng đưa, và app tự hát bằng giọng đọc Piper có sẵn.

    m = nhep('bai_hat.mp3')                              # đoán chỗ có người hát, độ há miệng, tròn môi
    m = nhep('bai_hat.mp3', loi=doc_loi('bai.lrc'))      # có lời kèm mốc giây thì khớp từng chữ
    nut = m['nut']                                       # {'ham': [(giây, 0..1)], 'tron': [(giây, 0..1)]}, cùng tên nút mặt trong DOT_2.md
    b = soan_bai(['Nắng lên rồi, dậy thôi nào', ...])    # giai điệu nguyên bản kiểu thiếu nhi, lên xuống theo dấu thanh của lời
    k = tu_hat(b, giong='be', ra='hat.wav')              # ra tiếng hát có nhạc đệm; k có 'nut' để nhép miệng, 'nhip' để đưa cho nhay_mua.nhay_theo_nhac()
    python hat.py "Lời câu một / Lời câu hai" be hat.wav

Bài hát trộn sẵn: app tách giọng khỏi nhạc rồi mới nghe, bằng Spleeter (app/tach_giong.mjs, tải riêng khi người dùng đồng ý) hoặc UVR nếu người dùng đã tự tải trong phần Cover. Máy chưa có bộ nào thì chỉ đoán được gần đúng, kèn và đàn dây dễ bị nhầm là giọng: nên đưa `giong_rieng`
hoặc đưa lời kèm mốc giây. Tiếng tự hát chỉ dùng giọng Piper đi kèm app (CC BY 4.0) và nhạc cụ tổng hợp trong am_thanh.py; không bắt chước giọng người thật.
"""
import json, math, os, re, sys, time, unicodedata
import numpy as np
from scipy.ndimage import gaussian_filter1d, maximum_filter1d, median_filter, minimum_filter1d, uniform_filter1d

FPS = 24
PHIEN_BAN = 5      # đổi số này khi tiếng hát hay cách soạn bài thay đổi, để không dùng lại tệp cũ
HZ_NGHE = 22050

# ───────────────────────── miệng của từng tiếng Việt ─────────────────────────
# nguyên âm: (há, tròn)
NGUYEN_AM = {'a': (.95, 0.), 'ă': (.85, 0.), 'â': (.55, .05), 'e': (.68, 0.), 'ê': (.45, 0.), 'i': (.26, 0.), 'y': (.26, 0.), 'o': (.72, .62), 'ô': (.52, .88), 'ơ': (.52, .15), 'u': (.26, 1.), 'ư': (.28, .08)}
MOI_KHEP = {'b', 'm', 'p'}           # hai môi chạm nhau
MOI_RANG = {'v', 'ph', 'f'}          # răng chạm môi dưới
_DAU = re.compile(r'(ngh|ng|nh|gh|gi|kh|ph|qu|th|tr|ch|[bcdđghklmnprstvxfjwz])?([aăâeêioôơuưy]*)(.*)')
_THANH = {'\u0300': 'huyen', '\u0301': 'sac', '\u0303': 'nga', '\u0309': 'hoi', '\u0323': 'nang'}


class Anh(str):
    """Một âm tiết của lời hát tiếng Anh: tu là cả từ, k là âm tiết thứ mấy. Ra nốt, ra miệng như một tiếng Việt; ghép lại bằng ghep()."""
    def __new__(c, chu, tu, k): s = str.__new__(c, chu); s.tu, s.k = tu, k; return s
    def strip(s, *a): return Anh(str.strip(s, *a), s.tu, s.k)


SO_ANH = 'zero one two three four five six seven eight nine ten eleven twelve'.split()
VAN_ANH = {'ee': 'i', 'ea': 'i', 'ie': 'i', 'ey': 'i', 'oo': 'u', 'ue': 'u', 'ui': 'u', 'ew': 'u', 'eu': 'u', 'ai': 'êi', 'ay': 'êi', 'ei': 'êi', 'oa': 'ôu', 'oe': 'ôu', 'ow': 'ôu', 'ou': 'au', 'oi': 'oi', 'oy': 'oi', 'au': 'o', 'aw': 'o', 'eau': 'iu', 'uy': 'ai', 'ye': 'ai', 'eye': 'ai'}
DAI_ANH, NGAN_ANH = {'a': 'êi', 'e': 'i', 'i': 'ai', 'y': 'ai', 'o': 'ôu', 'u': 'u'}, {'a': 'a', 'e': 'e', 'i': 'i', 'y': 'i', 'o': 'o', 'u': 'ơ'}      # chữ cái đọc dài (shine, go), đọc ngắn (bit, top)


def _tach_anh(tu):
    """Âm tiết tiếng Anh -> cùng dạng với _tach_tieng. Chỉ để đặt miệng và ngân nốt nên vần lấy gần đúng."""
    m = re.match(r'(y(?=[aeiou])|qu|[^aeiouy]*)([aeiouy]*)(.*)', re.sub('[^a-z]', '', tu.lower())); dau, v, c = m.groups()
    if not v: return dau, ['ơ'] if 'l' in dau or 'r' in dau else [], '', 'ngang'      # lit-tle
    dai = bool(re.fullmatch('[^aeiouy]+es?', c)) or c in ('gh', 'ght', 'nd') and v == 'i' or not c and (tu.k > 0 or v != 'a'); c = re.sub('es?$', '', c) if dai else c
    if v[0] in 'aeo' and c[:1] == 'w': v, c = v[0]+'w', c[1:]
    van = ('i' if v == 'y' and tu.k else 'ơ' if c[:1] == 'r' and v in ('e', 'i', 'u') else VAN_ANH.get(v) or (DAI_ANH if dai else NGAN_ANH)[v[0]])
    if dau[:1] == 'w' or dau == 'qu': van = 'u'+van
    cuoi = 'ng' if c[:2] == 'ng' else c[:1] if c[:1] in ('m', 'n') else {'p': 'p', 't': 't', 'd': 't', 'k': 'c', 'c': 'c', 'g': 'c', 'b': 'p'}.get(c[-1:], c[:1])
    return 'ph' if dau[:2] == 'ph' else dau[:1] if dau[:1] in ('b', 'm', 'p', 'v', 'f') else dau, list(van), cuoi, 'ngang'


def am_anh(cau):
    """Một câu tiếng Anh -> các âm tiết, dấu phẩy nằm ở âm tiết cuối của từ."""
    from giong_noi import chuan_chu_anh, tieng_anh
    ra = []
    for w in ', '.join(q for q, _ in chuan_chu_anh(cau)).split():
        if re.search(r'\d', w): w = re.sub(r'\d+', lambda m: ' '+(SO_ANH[int(m[0])] if int(m[0]) < 13 else ' '.join(SO_ANH[int(c)] for c in m[0]))+' ', w)
        for t in re.sub(r'\s+(?=[,.])', '', w.strip()).split():
            if any(c.isalpha() for c in t): ra += [Anh(x, t.strip(',.;'), k) for k, x in enumerate(tieng_anh(t.replace('.', '')))]
    return ra


def ghep(ds):
    """Các tiếng của một câu -> chữ để đọc, từ tiếng Anh viết liền."""
    return ' '.join(w.tu if isinstance(w, Anh) else w for w in ds if not isinstance(w, Anh) or w.k == 0)


def _tach_tieng(tu):
    """'nghiêng' -> (phụ âm đầu, [nguyên âm], phụ âm cuối, thanh)."""
    if isinstance(tu, Anh): return _tach_anh(tu)
    d = unicodedata.normalize('NFD', str(tu).lower()); th = next((_THANH[c] for c in d if c in _THANH), 'ngang'); k = unicodedata.normalize('NFC', ''.join(c for c in d if c not in _THANH)); k = re.sub(r'[^a-zăâđêôơư]', '', k)
    m = _DAU.match(k); dau, van, cuoi = m[1] or '', m[2], m[3]
    if dau == 'gi' and not van: dau, van = 'g', 'i'
    if dau == 'qu': van = 'u'+van if van else 'u'
    return dau, list(van), cuoi, th


def _dang_mieng(tu):
    """Các dáng miệng của một tiếng: [(chỗ 0..1 trong tiếng, há, tròn)]; 0 là lúc bắt đầu ngân nguyên âm."""
    dau, van, cuoi, _ = _tach_tieng(tu)
    if not van: return [(0., .22, .1), (.8, .12, .1)] if dau or cuoi else []
    chinh = 1 if len(van) > 1 and (dau == 'qu' or van[0] in 'ou' and van[1] in 'aăâeêơy' or van[0] in 'iy' and van[1] == 'ê' or van[0] in 'uư' and van[1] in 'ôơ') else 0; ra = []
    if chinh: h, t = NGUYEN_AM[van[0]]; ra.append((0., h*.9, t)); h, t = NGUYEN_AM[van[1]]; ra += [(.22, h, t), (.62, h, t)]
    else: h, t = NGUYEN_AM[van[0]]; ra += [(.0, h*.85, t), (.15, h, t), (.62, h, t)]
    if van[chinh+1:]: h, t = NGUYEN_AM[van[chinh+1]]; ra.append((.88, h*.9, t))
    if cuoi[:1] in MOI_KHEP and cuoi: ra.append((.94, 0., 0.))
    elif cuoi: ra.append((.92, min(.24, h*.6), t*.4))
    return ra


def _la_chu(w): return any(c.isalpha() for c in unicodedata.normalize('NFD', w))


def _so(x, ten='mốc giây'):
    if isinstance(x, bool) or not isinstance(x, (int, float, np.number)) or not math.isfinite(x): raise ValueError(f'{ten} phải là một số, đang là {x!r}')
    return float(x)


def doc_loi(nguon):
    """Lời bài hát có mốc giây -> [(từ giây, tới giây hoặc None, chữ)]. Nhận: tệp hoặc chuỗi .lrc ([01:02.50] lời, kể cả <01:02.80> từng chữ), .srt, tệp tieng.json của cover, hoặc danh sách
    [(giây, chữ)], [(từ, tới, chữ)], [{'tu', 'den', 'chu'}]."""
    if isinstance(nguon, dict): nguon = nguon.get('loi') or []
    if isinstance(nguon, (list, tuple)):
        ra = []
        for q in nguon:
            if isinstance(q, dict): a, b, c = q.get('tu'), q.get('den'), q.get('chu')
            elif len(q) == 2: (a, c), b = q, None
            else: a, b, c = q[:3]
            ra.append((_so(a), None if b is None else _so(b), str(c or '')))
        return sorted(ra, key=lambda q: q[0])
    s = str(nguon)
    if '\n' not in s and len(s) < 1000 and os.path.isfile(s):
        with open(s, encoding='utf-8-sig', errors='replace') as f: s = f.read()
        if s.lstrip()[:1] in '{[' and not re.match(r'\s*\[\d+:', s) and not re.match(r'\s*\[[a-z]+:', s): return doc_loi(json.loads(s))
    elif '\n' not in s and not re.search(r'\[\d+:', s): raise ValueError('không tìm thấy tệp lời, hoặc lời không có mốc giây')
    g = lambda m: int(m[0])*60+float(m[1].replace(',', '.')); ra = []
    if '-->' in s:
        for m in re.finditer(r'(?:(\d+):)?(\d+):(\d+[.,]\d+)\s*-->\s*(?:(\d+):)?(\d+):(\d+[.,]\d+)[^\n]*\n(.*?)(?=\n\s*\n|\Z)', s.replace('\r', ''), re.S): ra.append((int(m[1] or 0)*3600+g((m[2], m[3])), int(m[4] or 0)*3600+g((m[5], m[6])), ' '.join(re.sub(r'<[^>]*>', '', m[7]).split())))
    else:
        lech = re.search(r'\[offset:\s*([+-]?\d+)\s*\]', s); lech = -int(lech[1])/1000 if lech else 0.
        for d in s.splitlines():
            moc = re.findall(r'\[(\d+):(\d+(?:[.,:]\d+)?)\]', d); chu = re.sub(r'\[[^\]]*\]', '', d).strip()
            for m in moc:
                t = g((m[0], m[1].replace(':', '.')))+lech; tung = re.findall(r'<(\d+):(\d+(?:[.,]\d+)?)>\s*([^<]*)', chu)
                if tung:
                    dau = re.sub(r'<.*', '', chu).strip(); ra += ([(t, None, dau)] if dau else [])+[(g(q)+lech, None, q[2].strip()) for q in tung]
                else: ra.append((t, None, chu))
        ra.sort(key=lambda q: q[0]); ra = [(a, ra[i+1][0] if i+1 < len(ra) else None, c) for i, (a, _, c) in enumerate(ra)]; ra = [q for q in ra if q[2]]
    if not ra: raise ValueError('lời không có mốc giây nào đọc được')
    return ra


def tung_chu(loi, giong=None):
    """Chia lời theo câu thành từng tiếng [(từ, tới, chữ)]. giong: kết quả nghe_giong(), để đặt từng tiếng vào chỗ giọng bật lên thật; thiếu thì chia đều theo độ dài hợp lý của mỗi tiếng."""
    ra = []
    for i, (a, b, chu) in enumerate(loi):
        w = [q for q in str(chu).split() if _la_chu(q)]
        if not w: continue
        sau = loi[i+1][0] if i+1 < len(loi) else a+1e9; can = [(1.45 if q[-1] in ',.!?;:' or j == len(w)-1 else 1.)*(1. if _tach_tieng(q)[2] not in ('c', 'ch', 'p', 't') else .85) for j, q in enumerate(w)]
        b = min(b if b is not None else a+.42*sum(can)+.25, sau, a+1.6*sum(can)+1); b = max(b, a+.08*len(w)); 
        if giong and len(w) > 1:      # câu dài hơn chỗ có giọng thì thu lại cho vừa
            k = [(max(a, u), min(b, v)) for u, v in giong['quang'] if v > a+.05 and u < b-.05]
            if k and sum(v-u for u, v in k) > .12*len(w): a, b = max(a, k[0][0]-.03), min(b, k[-1][1])
        c = np.concatenate([[0], np.cumsum(can)])/sum(can)*(b-a)+a; bd = c[:-1].copy()
        if giong and len(w) > 1:      # quy hoạch động trên lưới 10 ms: tiếng bắt đầu ở chỗ giọng bật lên, dài ngắn không lệch quá so với dự kiến
            t = np.arange(int(a*100), int(b*100)+1)/100; bat = np.interp(t, giong['t'], giong['bat']); n = len(t); m = len(w); tb = (b-a)/m; d = np.where(t-a < .3, 3*(t-a)-.6*bat, 1e9); ve = []
            dt = t[:, None]-t[None]; lg = np.log(np.maximum(dt, 1e-3)/tb); phat = np.where(dt < max(.07, .22*tb), 1e9, 1.1*lg*lg)
            for j in range(1, m): E = d[None]+phat; k = E.argmin(1); d = E[np.arange(n), k]-1.5*bat; ve.append(k)
            cuoi = np.maximum(b-t, 1e-3)/tb; d = d+np.where(cuoi < .3, 1e9, .35*np.log(cuoi/1.8)**2); j = int(d.argmin()); bd = [j]
            for v in ve[::-1]: j = int(v[j]); bd.append(j)
            bd = t[np.array(bd[::-1])]
        for j, q in enumerate(w): e = bd[j+1] if j+1 < len(w) else b; ra.append((round(float(bd[j]), 4), round(float(max(e, bd[j]+.06)), 4), q))
    return ra


def mieng_tu_chu(tieng, luc=1.):
    """[(từ, tới, chữ)] -> {'ham': [(giây, giá trị)], 'tron': [...]}. Miệng đi trước tiếng chừng một khung hình như người thật; m, b, p khép môi."""
    H, T = [], []; truoc = -9.
    for i, (a, b, chu) in enumerate(tieng):
        ds = _dang_mieng(chu); dau = _tach_tieng(chu)[0]; d = b-a
        if not ds or d <= 0: continue
        noi = a-truoc < .14
        if not noi:
            if H: H.append((truoc+.09, 0.)); T.append((truoc+.12, 0.))
            H.append((max(a-.13, truoc+.091), 0.)); T.append((max(a-.15, truoc+.121), 0.))
        if dau in MOI_KHEP: H.append((a-.045, 0.)); T.append((a-.045, ds[0][2]*.5))
        elif dau in MOI_RANG: H.append((a-.045, .07)); T.append((a-.045, 0.))
        elif dau: H.append((a-.045, min(.2, ds[0][1]*.45))); T.append((a-.045, ds[0][2]*.7))
        ngan = max(.35, min(1., d/.16))
        for x, h, t in ds:
            y = a-.02+(x*d if x < .5 or d < .5 else d-(1-x)*min(d, .45)); H.append((y, h*luc*ngan)); T.append((y, t))      # tiếng ngân dài: giữ nguyên âm, chỉ khép ở cuối
        truoc = b-.02
    if H: H.append((truoc+.09, 0.)); T.append((truoc+.12, 0.))
    def gon(ds):
        ra = []
        for t, v in sorted(ds, key=lambda q: q[0]):
            t, v = round(max(0., t), 4), round(min(1., max(0., v)), 3)
            if ra and t-ra[-1][0] < .004: ra[-1] = (ra[-1][0], min(v, ra[-1][1])) if v == 0 else (ra[-1][0], v)
            else: ra.append((t, v))
        return ra or [(0., 0.)]
    return {'ham': gon(H), 'tron': gon(T)}


# ───────────────────────── nghe bài hát ─────────────────────────
def _doc_nhac(tep, ra=HZ_NGHE):
    """Tệp hoặc (mảng, hz) -> (n, 2) ở `ra` Hz; bài một kênh thì hai cột như nhau."""
    from fractions import Fraction
    from scipy.signal import resample_poly
    if isinstance(tep, (str, os.PathLike)):
        try: import am_thanh; a, hz = am_thanh.doc_wav(tep)
        except (ImportError, ValueError):
            import subprocess, phim
            r = subprocess.run([phim.tim_ffmpeg(), '-v', 'error', '-i', os.path.abspath(tep), '-vn', '-ac', '2', '-ar', str(ra), '-f', 'f32le', '-'], capture_output=True, stdin=subprocess.DEVNULL, **phim._an()); a, hz = np.frombuffer(r.stdout[:len(r.stdout)//8*8], '<f4').reshape(-1, 2), ra
            if r.returncode or not len(a): raise ValueError(f'không đọc được tệp nhạc {os.path.basename(str(tep))}')
    else: a, hz = tep
    a = np.nan_to_num(np.asarray(a, float)); a = np.stack([a, a], 1) if a.ndim == 1 else a[:, [0, min(1, a.shape[1]-1)]]
    if int(hz) != ra: f = Fraction(ra, int(hz)); a = resample_poly(a, f.numerator, f.denominator, axis=0)
    return a


def _stft(x, n=1024, b=220):
    k = np.lib.stride_tricks.sliding_window_view(np.pad(x, (n//2, n)), n)[::b]; w = np.hanning(n); return np.concatenate([np.fft.rfft(k[i:i+2048]*w, axis=1).astype('c8') for i in range(0, len(k), 2048)])


def nghe_giong(tep, rieng=False):
    """Nghe chỗ có giọng hát. rieng: tệp chỉ có giọng (đã tách nhạc).
    Trả về {'t': [giây, cách nhau 10 ms], 'co': 0..1 có giọng, 'to': độ to của giọng 0..1, 'tron': 0..1 tròn môi, 'bat': chỗ bật tiếng 0..1, 'quang': [(từ, tới)], 'tin': 0..1}."""
    a = _doc_nhac(tep); n = len(a); buoc = 220; t = np.arange(n//buoc+1)*buoc/HZ_NGHE; m = len(t); khong = np.zeros(m)
    if n < HZ_NGHE*.3 or np.abs(a).max() < 1e-4: return dict(t=t, co=khong, to=khong, tron=khong, bat=khong, quang=[], tin=0., dai=n/HZ_NGHE)
    L, R = _stft(a[:, 0])[:m], _stft(a[:, 1])[:m]; f = np.fft.rfftfreq(1024, 1/HZ_NGHE); G = np.abs(L+R)/2; hep = np.abs(L-R)
    if not rieng and hep.mean() > .02*G.mean(): G = np.maximum(0, G-1.15*hep/2*1.6)      # giọng hát thường nằm chính giữa hai loa
    vung = (f > 180) & (f < 5000); V = G[:, vung].astype('f4'); fv = f[vung]
    if not rieng:      # bỏ tiếng trống (vạch dọc) rồi bỏ tiếng đàn ngân thẳng băng (vạch ngang bất động)
        ngang = median_filter(V, (15, 1)); doc = median_filter(V, (1, 13)); V = V*(ngang**2/(ngang**2+doc**2+1e-9)); dai = minimum_filter1d(median_filter(V, (9, 1)), 41, axis=0); V = np.maximum(0, V-1.0*uniform_filter1d(dai, 21, axis=0))
    dai_ = lambda a_, b_: np.sqrt((V[:, (fv >= a_) & (fv < b_)]**2).sum(1)); lon = dai_(180, 4000); lon = gaussian_filter1d(lon, 1.5); tong = np.sqrt((np.abs(L+R)[:, (f > 60)]**2).sum(1)/4)
    chuan = np.percentile(lon, 95)+1e-9; to = np.clip(lon/chuan, 0, 1.2)
    # hòa âm của giọng rung và lượn nên năng lượng nhảy qua lại giữa các vạch tần số gần nhau; đàn thì đứng yên
    p = V/(np.linalg.norm(V, axis=1, keepdims=True)+1e-6); luon = np.zeros(m); luon[4:] = 1-(p[4:]*p[:-4]).sum(1); luon = uniform_filter1d(luon, 25); ti = lon/(tong+1e-9)
    P2 = V.astype(float)**2; P2 = P2/(P2.sum(1, keepdims=True)+1e-12); day = uniform_filter1d(-(P2*np.log(P2+1e-9)).sum(1), 15)      # giọng người nhiều hòa âm; đàn gõ, chuông, sáo thì năng lượng dồn vào một hai vạch
    if rieng: diem = to; nguong = .10
    else:
        z = lambda v, a_, b_: np.clip((v-a_)/(b_-a_), 0, 1); diem = z(to, .08, .45)*(.35+.65*z(luon, .04, .22))*(.35+.65*z(ti, .10, .42)); nguong = max(.10, .38*np.percentile(diem, 90))
    dm = gaussian_filter1d(diem, 4 if rieng else 9); co = dm > nguong; co = _lap_lo(co, 22 if rieng else 32, 9 if rieng else 22)
    nen = np.percentile(to[co], 10)*.6 if co.any() else 0; cuc = maximum_filter1d(to, 200); cuc = gaussian_filter1d(cuc, 60); to2 = np.clip((to-nen)/(np.maximum(cuc, .35)-nen+1e-6), 0, 1)
    g1, g2 = dai_(250, 750), dai_(900, 2600); tr = np.clip((g1/(g2+g1*.02+1e-9)-2.2)/6, 0, 1)*(to > .1); tr = gaussian_filter1d(tr, 3)
    lg = np.log1p(40*np.stack([dai_(x, y) for x, y in ((180, 400), (400, 800), (800, 1500), (1500, 2600), (2600, 5000))], 1)/chuan); bat = np.zeros(m); bat[3:] = np.maximum(0, lg[3:]-lg[:-3]).sum(1); bat = gaussian_filter1d(bat, 1.2); bat = np.where(bat >= maximum_filter1d(bat, 7), bat, bat*.35); bat = np.clip(bat/(np.percentile(bat[co], 97) if co.any() else 1+bat.max()), 0, 1)
    d = np.diff(np.concatenate([[0], co.astype(int), [0]])); q = [(round(float(t[i]), 3), round(float(t[min(m-1, j)]), 3)) for i, j in zip(np.flatnonzero(d > 0), np.flatnonzero(d < 0))]
    tin = float(np.clip((dm[co].mean()-(dm[~co].mean() if (~co).any() else 0))/.45, 0, 1)) if co.any() else 0.
    if co.any() and not rieng: tin *= float(np.clip((np.median(day[co & (to > .3)] if (co & (to > .3)).any() else 0.)-1.2)/.5, 0, 1))
    return dict(t=t, co=gaussian_filter1d(co.astype(float), 3), to=to2, tron=tr, bat=bat, quang=q, tin=round(tin, 3), dai=n/HZ_NGHE)


# ───────────────────────── tách giọng khỏi nhạc ─────────────────────────
HZ_TACH = 44100
RI = {'uvr': (-27., 6.), 'spleeter': (-20., 9.)}      # giọng tách ra nhỏ hơn cả bài chừng ấy dB thì chỉ là nhạc rỉ sang; cả bài không chỗ nào vượt mức đó thêm mấy dB nữa thì không có ai hát


def _bo_tach():
    """(tên bộ tách, thư mục gói sherpa-onnx, các tệp mô hình) đã có trên máy, chưa có thì None. Ai đã tự tải UVR trong phần Cover thì dùng UVR vì sạch hơn, không thì Spleeter do app tải khi người dùng đồng ý."""
    o = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); mt = os.environ.get('NTV_MOI_TRUONG') or os.path.join(o, '.moi_truong'); ds = [os.path.abspath(q) for q in (os.environ.get('NTV_COVER_CONG_CU'), os.path.join(mt, 'cover')) if q]
    goi = next((g for g in (os.path.join(d, 'goi') for d in ds) if os.path.isfile(os.path.join(g, 'sherpa_onnx', '__init__.py'))), None)
    if not goi: return None
    for ten, tep in (('uvr', ('uvr_hq4.onnx',)), ('spleeter', ('spleeter/vocals.fp16.onnx', 'spleeter/accompaniment.fp16.onnx'))):
        for d in ds:
            f = [os.path.join(d, 'mo_hinh', *t.split('/')) for t in tep]
            if all(map(os.path.isfile, f)): return ten, goi, f
    return None


def co_tach():
    """Máy có phần tách giọng hát khỏi nhạc hay không."""
    return _bo_tach() is not None


def _tach(x, bo):
    """(n, 2) ở 44100 Hz -> giọng hát cùng cỡ. Từng khúc 30 giây, mép chồng nhau một giây; đệm nửa giây im hai đầu vì mô hình hay nổ ở mép."""
    ten, goi, mo = bo; uvr = ten == 'uvr'
    if goi not in sys.path: sys.path.append(goi)
    dll = os.path.join(goi, 'sherpa_onnx', 'lib', 'onnxruntime.dll')
    if os.name == 'nt' and os.path.isfile(dll): import ctypes; ctypes.CDLL(dll)      # Windows có sẵn một onnxruntime.dll cũ, phải nạp đúng bản đi kèm trước
    import sherpa_onnx as S
    may = S.OfflineSourceSeparation(S.OfflineSourceSeparationConfig(model=S.OfflineSourceSeparationModelConfig(num_threads=max(1, min(8, (os.cpu_count() or 2)-1)), **({'uvr': S.OfflineSourceSeparationUvrModelConfig(*mo)} if uvr else {'spleeter': S.OfflineSourceSeparationSpleeterModelConfig(*mo)})))); H = HZ_TACH; D = H//2; n = len(x); ra = np.zeros_like(x); i = 0
    while i < n:
        a, b = max(0, i-H), min(n, i+30*H); k = may.process(H, np.ascontiguousarray(np.pad(x[a:b], ((D, D+max(0, H-(b-a))), (0, 0))).T)); y = np.asarray(k.stems[1 if uvr else 0].data, 'f4').T[D:D+b-a]; y = np.clip(np.nan_to_num(np.pad(y, ((0, b-a-len(y)), (0, 0)))), -1.5, 1.5)
        if a < i: v = np.linspace(0, 1, i-a, dtype='f4')[:, None]; ra[a:i] = ra[a:i]*(1-v)+y[:i-a]*v
        ra[i:b] = y[i-a:]; i = b
    return ra


def _giong_trong_bai(tep):
    """Kết quả nghe_giong() sau khi tách giọng khỏi nhạc; None nếu máy chưa có phần tách. Cất lại theo nội dung bài, vì bài ba phút mất chừng một phút để tách."""
    bo = _bo_tach()
    if not bo: return None
    import hashlib
    x = _doc_nhac(tep, HZ_TACH).astype('f4')
    if len(x) < .3*HZ_TACH or np.abs(x).max() < 1e-4: return nghe_giong((x, HZ_TACH), rieng=True)
    d = os.environ.get('NTV_KHO_DEM', ''); kho = None if d.lower() in ('tat', '0') else os.path.join(os.path.abspath(d or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '.kho_dem')), 'giong_hat'); f = kho and os.path.join(kho, hashlib.sha256(b'tach 2 '+bo[0].encode()+x.tobytes()).hexdigest()[:24]+'.npy')
    v = None
    if f and os.path.isfile(f):
        try: v = np.load(f).astype('f4')/32767; os.utime(f)
        except (OSError, ValueError): v = None
    if v is None:
        try: v = _tach(x/max(1e-6, float(np.abs(x).max()))*.9, bo).mean(1)
        except (ImportError, OSError, RuntimeError, AttributeError) as e: print(f'CẢNH BÁO: phần tách giọng hát không chạy được nên chỉ đoán gần đúng ({e})', file=sys.stderr, flush=True); return None
        from scipy.signal import resample_poly
        v = resample_poly(v, 1, 2).astype('f4')
        if f:
            try:
                os.makedirs(kho, exist_ok=True); tam = f'{f}.{os.getpid()}.tam'
                with open(tam, 'wb') as g: np.save(g, (np.clip(v, -1, 1)*32767).astype('<i2'))
                os.replace(tam, f); cu = sorted((e for e in os.scandir(kho) if e.name.endswith('.npy')), key=lambda e: e.stat().st_mtime)
                for e in cu[:-30]: os.remove(e.path)
            except OSError: pass
    return _bo_ri(v, x/max(1e-6, float(np.abs(x).max()))*.9, *RI[bo[0]])


def _bo_ri(v, x, ri, them):
    """v: giọng đã tách ở 22050 Hz, x: cả bài ở 44100 Hz. Tắt những chỗ giọng chỉ là nhạc rỉ sang rồi mới nghe."""
    b = 441; m = min(len(v)//b, len(x)//(2*b)); ev = np.sqrt((v[:m*b].reshape(-1, b)**2).mean(1)); ex = np.sqrt((x[:2*m*b].mean(1).reshape(-1, 2*b)**2).mean(1)); san = np.percentile(ex, 90)*10**(ri/20); mo = maximum_filter1d(gaussian_filter1d(ev, 2), 15) > san; co = gaussian_filter1d(mo.astype(float), 2)
    g = np.interp(np.arange(len(v))/b-.5, np.arange(m), co) if m else np.zeros(len(v)); k = nghe_giong((v*g, HZ_NGHE), rieng=True)
    if not mo.any() or np.percentile(ev[mo], 95) < san*10**(them/20): k = {**k, **{q: k[q]*0 for q in ('co', 'to', 'tron', 'bat')}, 'quang': [], 'tin': 1.}      # cả bài không có ai hát, và biết chắc điều đó
    return k


def _lap_lo(co, lo, ngan):
    """Lấp chỗ hở ngắn hơn lo khung, bỏ quãng ngắn hơn ngan khung."""
    co = co.copy()
    for gt, dai in ((False, lo), (True, ngan)):
        d = np.diff(np.concatenate([[0], (co == gt).astype(int), [0]]))
        for i, j in zip(np.flatnonzero(d > 0), np.flatnonzero(d < 0)):
            if j-i < dai and (gt or (i > 0 and j < len(co))): co[i:j] = not gt
    return co


def nhep(tep, loi=None, giong_rieng=None, luc=1.):
    """Nhép miệng theo bài hát. loi: lời có mốc giây (xem doc_loi), khớp từng tiếng; không có thì đoán từ tiếng.
    Trả về {'nut': {'ham', 'tron'}, 'quang': chỗ có giọng, 'chu': [(từ, tới, chữ)], 'tin': 0..1, 'dai': giây, 'tach': đã tách giọng khỏi nhạc chưa}.
    Có phần tách giọng (co_tach) thì nhạc nền to vẫn nghe đúng; chưa có thì chỉ là đoán, 'tin' không quá 0,4."""
    g = nghe_giong(giong_rieng, rieng=True) if giong_rieng is not None else _giong_trong_bai(tep); tach = g is not None; chu = []
    if not tach: g = nghe_giong(tep); g['tin'] = min(g['tin'], .4)      # không tách được nhạc thì kèn, đàn dây rất dễ bị nhầm là giọng: đừng tỏ ra chắc chắn
    if loi:
        chu = tung_chu(doc_loi(loi), g if g['tin'] > .15 else None); nut = mieng_tu_chu(chu, luc)
    else:
        k = np.arange(int(g['dai']*FPS)+1)/FPS; x = g['to']**.75*g['co']; x = gaussian_filter1d(x, 1.6); day = -maximum_filter1d(-x, 13); sau = np.clip((x-day)*1.4+x*.45, 0, 1)      # rõ chỗ khép giữa hai tiếng
        lay = lambda v: np.interp(k, g['t']-.02, v); H = np.clip(lay(sau)*.92*luc, 0, 1); H[H < .05] = 0; T = np.clip(lay(g['tron']*g['co']), 0, 1); nut = {'ham': [(round(float(a), 4), round(float(b), 3)) for a, b in zip(k, H)], 'tron': [(round(float(a), 4), round(float(b), 3)) for a, b in zip(k, T)]}
    return dict(nut=nut, quang=g['quang'], chu=chu, tin=g['tin'], dai=g['dai'], tach=tach)


def gia_tri(moc, t):
    """Giá trị một nút mặt ở giây t."""
    return float(np.interp(t, [q[0] for q in moc], [q[1] for q in moc]))


# ───────────────────────── soạn bài hát thiếu nhi ─────────────────────────
BAI = {      # lời do app tự đặt
    'nang_sang': ('Nắng sáng', ['Nắng lên rồi, dậy thôi nào', 'Chú gà con gọi ngoài rào', 'Mình cùng chải răng thật trắng', 'Rồi cười lên, xin chào, xin chào']),
    'mua_roi': ('Mưa rơi tí tách', ['Tí tách, tí tách, mưa rơi', 'Con ếch xanh ngồi trên lá', 'Mưa ơi mưa đừng vội vã', 'Cho em chơi với bạn mưa nha']),
    'di_choi': ('Đi chơi', ['Xe bon bon trên đường xa', 'Qua cây cầu, qua mái nhà', 'Bạn ngồi bên, mình cùng hát', 'Đi thật vui, la la la la']),
    'ngu_ngon': ('Ngủ ngon', ['Trăng nghiêng nghiêng ngoài hiên', 'Ru bông hoa ngủ yên', 'Gấu con ơi nằm nhé', 'Mai mình chơi tiếp liền']),
}
BAI_ANH = ['Good morning, little sunshine', 'The birds all sing along', 'Come and play beside the river', 'And sing a happy song']
CAO_THANH = {'sac': 2.6, 'nga': 2.0, 'ngang': .9, 'hoi': -1.2, 'huyen': -2.2, 'nang': -2.6}
HOP_AM = {0: (0, 4, 7), 5: (5, 9, 0), 7: (7, 11, 2), 9: (9, 0, 4), 2: (2, 5, 9)}


def _nhip_cau(tu, r, phach=4):
    """Trường độ (phần tám) của một câu dài hai ô. Dấu phẩy và cuối câu được ngân."""
    o = 4*phach; n = len(tu); d = [2]*n; nghi = [0]*n
    for i, w in enumerate(tu):
        if w[-1] in ',;' and i < n-1: d[i] = 3 if n > 6 else 4
    d[-1] = 3; nghi[-1] = 1; soan = 0
    while sum(d)+sum(nghi) > o and soan < 200:
        soan += 1; ung = [i for i in range(n-1) if d[i] > 1]
        if not ung: break
        i = max(ung, key=lambda j: (d[j], -(sum(d[:j]) % 4 == 0), -j)); d[i] -= 1
    if sum(d)+sum(nghi) > o: o *= 2      # câu dài quá: kéo ra bốn ô
    con = o-sum(d)-sum(nghi); uu = [i for i, w in enumerate(tu) if w[-1] in ',;' and i < n-1]
    for i in uu:
        if con >= 1 and d[i] < 4: k = min(con, 4-d[i]); d[i] += k; con -= k
    if con > 4 and n > 1:
        for i in sorted(range(n-1), key=lambda j: (sum(d[:j]) % 4 != 0, j)):
            if con > 3 and d[i] == 2: d[i] += 2; con -= 2
    k = min(con, 5); d[-1] += k; nghi[-1] += con-k
    return d, nghi, o


NHANH_NHAT = 126.      # nhanh hơn nữa thì nghe không ra lời
DANG_CAU = [      # đường đi của giai điệu trong một câu, nửa cung so với chủ âm ở 0, 1/3, 2/3 và cuối câu; mỗi bài một bộ: mở, đáp, lên cao, về
    ((0, 5, 9, 7), (9, 7, 4, 2), (4, 9, 12, 9), (7, 4, 2, 0)), ((4, 9, 7, 4), (2, 5, 7, 7), (7, 12, 9, 7), (9, 5, 2, 0)), ((7, 4, 9, 7), (4, 0, 4, 2), (0, 7, 12, 9), (12, 7, 4, 0)), ((-3, 2, 7, 9), (7, 9, 4, 2), (5, 9, 12, 7), (4, 7, 2, 0))]


def soan_bai(loi='nang_sang', hat=0, nhip=None, ten=None, phach=4, dao=2, giay=None, nhanh_nhat=None, ngon_ngu='vi'):
    """Soạn một bài hát ngắn nguyên bản. loi: tên trong BAI, danh sách câu, hoặc chuỗi các câu cách nhau bằng '/' hay xuống dòng.
    giay: bài phải xong trong ngần ấy giây: bớt dạo đầu, rồi nhanh hơn, vẫn thừa thì bỏ câu cuối ('bo' là những câu đã bỏ).
    Trả về {'ten', 'nhip', 'phach', 'not': [(nhịp bắt đầu, số nhịp, cao độ nửa cung so với chủ âm, tiếng, câu thứ mấy)], 'hop_am': [mỗi ô một bậc], 'so_nhip'}."""
    from giong_noi import chuan_chu
    if isinstance(loi, str) and loi in BAI: ten, loi = ten or BAI[loi][0], BAI[loi][1]
    if isinstance(loi, str): loi = re.split(r'[/\n]+', loi)
    cau = []
    for c in loi:
        w = am_anh(c) if ngon_ngu == 'en' else [q for q in ' '.join(q for q, _ in chuan_chu(c)).replace(',', ', ').split() if _la_chu(q)]
        while len(w) > 14: k = len(w)//2 if len(w) <= 28 else 12; k = next((i+1 for i in range(k+2, 3, -1) if w[i][-1] == ','), k); k -= getattr(w[k], 'k', 0); cau.append(w[:k]); w = w[k:]
        if w: cau.append(w)
    if not cau: raise ValueError('lời bài hát chưa có chữ nào')
    if len(cau) > 40: raise ValueError('lời dài quá, mỗi bài tối đa 40 câu')
    if phach not in (3, 4): raise ValueError('phách phải là 3 hoặc 4')
    bo_cau = []
    if giay:      # cỡ bài tính bằng phách: dạo đầu, các câu, rồi hai phách hợp âm cuối
        nn = float(nhanh_nhat or NHANH_NHAT); rr = np.random.default_rng(0); moi = [_nhip_cau(w, rr, phach)[2]/2 for w in cau]; muon = float(nhip or 106); nhanh = lambda d: (d*phach+sum(moi)+2)*60/max(1., float(giay)-.35)
        while len(cau) > 1 and nhanh(1) > nn: moi.pop(); bo_cau.insert(0, ghep(cau.pop()))
        dao = 0 if len(cau) == 1 and nhanh(1) > nn else 2 if nhanh(2) <= muon*1.04 and 2*phach*60/muon <= .22*float(giay) else 1;      # dạo đầu không quá một phần năm bài
        nhip = min(max(nn, 138.) if dao == 0 else nn, max(min(muon, 84.), muon*.8, min(nhanh(dao), muon*1.2) if nhanh(dao) > muon else muon, nhanh(dao)))
    r = np.random.default_rng([sum(map(ord, ''.join(map(''.join, cau)))) % 65536, int(hat)]); nhip = float(nhip or r.integers(100, 117)); nhip = min(170., max(60., nhip)); vong = [(0, 5), (7, 0), (9, 5), (7, 0)] if r.random() < .5 else [(0, 9), (5, 7), (0, 5), (7, 0)]
    NOT, HA, b0, truoc = [], [], dao*phach, 4; cao = (-5, -3, 0, 2, 4, 7, 9, 12)
    net = {}; dang = DANG_CAU[int(r.integers(len(DANG_CAU)))]
    HA += [0, 7][:dao] if dao <= 2 else [0]*(dao-1)+[7]
    for ci, w in enumerate(cau):
        cuoi_bai = ci == len(cau)-1; d, nghi, o = _nhip_cau(w, r, phach); so_o = o//(2*phach); h = list(vong[ci % 4]); h = [h[i*2//so_o] for i in range(so_o)]
        if cuoi_bai: h[-1] = 0
        n = len(w); vt = np.concatenate([[0], np.cumsum(np.array(d)+nghi)])[:-1]; th = [CAO_THANH[_tach_tieng(x)[3]] for x in w]; duong_ = dang[3 if cuoi_bai else min(ci % 4, 2) if ci % 4 < 3 else 3]; C = np.zeros((n, len(cao)))
        for i in range(n):
            ha = HOP_AM[h[min(so_o-1, int(vt[i]//(2*phach)))]]; manh = vt[i] % (2*phach) == 0 or d[i] >= 3; uon = float(np.interp(i/max(1, n-1), (0, 1/3, 2/3, 1), duong_))
            for j, c in enumerate(cao): C[i, j] = .2*abs(c-uon-th[i]*.6)+(0 if c % 12 in ha else 1.5 if manh else .35)+r.random()*.5+(.5 if c in (-5, 12) else 0)+(.16*abs(c-np.interp(vt[i], *net[ci % 2])) if ci >= 2 and not cuoi_bai else 0)
        if cuoi_bai: C[-1] += [0 if c == 0 else 5 for c in cao]
        elif ci % 4 == 1: C[-1] += [0 if c % 12 in (2, 7) else 1.2 for c in cao]
        D = C[0]+[.12*abs(c-truoc) for c in cao]; ve = []
        for i in range(1, n):
            E = np.empty((len(cao), len(cao)))
            for j, c in enumerate(cao):
                for k, e in enumerate(cao):
                    q, mu = c-e, th[i]-th[i-1]; E[j, k] = D[k]+.07*max(0, abs(q)-4)**1.3+(.42+.45*(abs(mu) > 1) if q == 0 else 0)+(1.4 if mu > 1.4 and q < 0 or mu < -1.4 and q > 0 else 0)      # dấu sắc thì đi lên, dấu huyền dấu nặng thì đi xuống: hát mới nghe ra lời
            ve.append(E.argmin(1)); D = C[i]+E.min(1)
        j = int(D.argmin()); ds = [j]
        for v in ve[::-1]: j = int(v[j]); ds.append(j)
        ds = ds[::-1]
        net.setdefault(ci, (list(vt), [cao[q] for q in ds])); NOT += [(float(b0+vt[i]/2), d[i]/2, int(cao[ds[i]]), w[i].strip(',;'), ci) for i in range(n)]; truoc = cao[ds[-1]]; b0 += o/2; HA += h
    for i in range(1, len(NOT)-2):      # ba nốt liền bằng nhau thì nghe đều đều: nhấc nốt giữa sang bậc kề, theo dấu thanh
        if NOT[i-1][2] == NOT[i][2] == NOT[i+1][2]: d = [CAO_THANH[_tach_tieng(NOT[k][3])[3]] for k in (i-1, i, i+1)]; k = cao.index(NOT[i][2])+(1 if 2*d[1] >= d[0]+d[2] else -1); NOT[i] = (*NOT[i][:2], int(cao[min(len(cao)-1, max(0, k))]), *NOT[i][3:])
    return dict(ten=ten or ghep(cau[0][:4]).strip(','), nhip=nhip, phach=phach, hop_am=HA+[0], so_nhip=float(b0+phach), het=float(b0+2), bo=bo_cau, giay=giay, **{'not': NOT})


# ───────────────────────── hát ─────────────────────────
def _de_ngan(w):
    """Dấu nặng, ngã, hỏi làm cổ họng thắt lại, ngân không được: đọc bằng thanh gần giống rồi uốn cao độ sau."""
    dau, van, cuoi, th = _tach_tieng(w); doi = {'nga': '\u0301', 'hoi': '\u0300', 'nang': '\u0300'}
    if th not in doi or cuoi in ('c', 'ch', 'p', 't'): return w
    return unicodedata.normalize('NFC', ''.join(doi[th] if c in _THANH else c for c in unicodedata.normalize('NFD', w)))


def _net(x, hz):
    """Nét âm sắc từng 5 ms: 14 hệ số kiểu cepstrum trên dải mel, bỏ cao độ, kèm độ biến đổi."""
    from scipy.fft import dct
    b, n = int(hz*.005), 512; k = np.lib.stride_tricks.sliding_window_view(np.pad(x, (n//2, n)), n)[::b][:max(1, len(x)//b)]; P = np.abs(np.fft.rfft(k*np.hanning(n), axis=1))**2; f = np.fft.rfftfreq(n, 1/hz); mel = lambda q: 1127*np.log1p(q/700); m = np.linspace(mel(80), mel(8000), 28); B = np.clip(np.minimum((mel(f)-m[:-2, None])/(m[1]-m[0]), (m[2:, None]-mel(f))/(m[1]-m[0])), 0, 1)
    E = np.log(P@B.T+1e-6*P.mean()+1e-9); C = dct(E, norm='ortho', axis=1)[:, :14]; C[:, 0] *= .5; C[:, 1:] *= .9; d = np.zeros_like(C); d[2:-2] = (C[4:]-C[:-4])*.7; return np.concatenate([C-C.mean(0), d], 1)


def _do_moc(cau, roi, hz):
    """Chỗ bắt đầu và kết thúc (giây) của từng tiếng trong câu đọc liền, dò bằng cách co giãn cho khớp với các tiếng đọc rời xếp nối nhau."""
    A_, moc = _net(np.concatenate(roi), hz), np.cumsum([0]+[len(q) for q in roi])/hz/.005; B = _net(cau, hz); D = np.sqrt(np.maximum(0, (A_*A_).sum(1)[:, None]+(B*B).sum(1)[None]-2*A_@B.T)); n, m = D.shape; C = np.full((n+1, m+1), np.inf); C[0, 0] = 0; H = np.zeros((n+1, m+1), 'i1'); phat = .25*np.median(D)
    for i in range(1, n+1):      # tiếng đọc rời dài hơn nên cho phép nhảy qua khung của nó
        d = D[i-1]; cheo, xuong = C[i-1, :-1]+d, C[i-1, 1:]+d*.6+phat*.3; g = np.where(cheo <= xuong, 0, 1); v = np.minimum(cheo, xuong); hang = C[i]; h = H[i]; ngang = np.inf
        for j in range(m):
            q = ngang+d[j]+phat
            if q < v[j]: ngang = hang[j+1] = q; h[j+1] = 2
            else: ngang = hang[j+1] = v[j]; h[j+1] = g[j]
    i, j = n, m; ve = np.zeros(n+1)
    while i > 0 and j > 0:
        ve[i] = j; k = H[i, j]
        if k == 0: i -= 1; j -= 1
        elif k == 1: i -= 1
        else: j -= 1
    e = np.sqrt(np.convolve(cau*cau, np.ones(110)/110, 'same'))[::int(hz*.005)][:m]; ra = [0.]
    for q in moc[1:-1]:      # dời tới chỗ tiếng nhỏ nhất gần đó: ranh giới giữa hai tiếng
        c = int(ve[min(n, int(round(q)))]); lo, hi = max(int(ra[-1]/.005)+12, c-5), min(m-8, c+6); ra.append((lo+int(np.argmin(e[lo:hi])) if hi > lo else max(c, lo))*.005)
    return list(zip(ra, ra[1:]+[m*.005]))


def _tuoi(tep):
    try: return time.time()-os.path.getmtime(tep)
    except OSError: return 0.      # một lần chạy khác vừa dọn xong


def _doc_cham(ds, cham, nn='vi'):
    """Đọc cả loạt câu chậm lại `cham` lần. Piper tự ngân dài cả phụ âm lẫn nguyên âm như người đọc chậm, rõ hơn hẳn so với đọc thường rồi kéo giãn.
    Một tiến trình riêng, đọc xong thì tắt; đứng trong thư mục giọng và chỉ dùng tên tệp không dấu, như giong_noi._Piper."""
    import giong_noi as G
    import shutil, stat, subprocess, tempfile
    d = G._thu_muc(nn); mh = G.MO_HINH_ANH if nn == 'en' else G.MO_HINH
    if not d: raise G.LoiGiong('Chưa có bộ giọng đọc tiếng Anh' if nn == 'en' else 'Chưa có bộ giọng đọc (thư mục bo_chay/giong)')
    loi = None
    for t in os.listdir(d):      # lần trước bị tắt ngang thì còn sót thư mục tạm
        x = os.path.join(d, t)
        if re.fullmatch(r'tam_hat_\w+', t) and _tuoi(x) > 3600: shutil.rmtree(x, ignore_errors=True)
    for lan in range(2):      # lần hai: bản sao ở thư mục tên không dấu, ghi được
        ra = None
        try:
            g = d if lan == 0 else G._ban_sao(d, mh); chay = os.path.join(g, G.CHAY); ra = tempfile.mkdtemp(prefix='tam_hat_', dir=g); ten = os.path.basename(ra); k = {'creationflags': 0x08000000} if os.name == 'nt' else {}
            if os.name != 'nt' and not os.access(chay, os.X_OK): os.chmod(chay, os.stat(chay).st_mode | stat.S_IXUSR)
            vao = b''.join(json.dumps({'text': c, 'output_file': f'{ten}/{i}.wav'}).encode('ascii')+b'\n' for i, c in enumerate(ds))
            p = subprocess.run([chay, '--model', mh, '--config', mh+'.json', '--espeak_data', 'espeak-ng-data', '--json-input', '--sentence_silence', '0', '--noise_scale', '0.4', '--noise_w', '0.333', '--length_scale', f'{cham:.2f}', '--output_dir', '.'], cwd=g, input=vao, capture_output=True, timeout=60+4*len(ds), **k)
            if p.returncode: raise G.LoiGiong('bộ đọc dừng giữa chừng: '+p.stderr.decode('utf-8', 'replace').strip()[-200:])
            return [G._doc_wav(os.path.join(ra, f'{i}.wav')) for i in range(len(ds))]
        except (OSError, subprocess.SubprocessError, G.LoiGiong) as e: loi = e
        finally:
            if ra: shutil.rmtree(ra, ignore_errors=True)
    raise G.LoiGiong(f'Không đọc được lời bài hát: {loi}')


def _cat_tu(x, n, hz):
    """Tiếng đọc một từ n âm tiết -> n khúc: cắt ở những chỗ nhỏ tiếng nhất mà các khúc dài ngắn không lệch nhau quá."""
    if n < 2: return [x]
    from scipy.signal import butter, sosfiltfilt
    b = int(hz*.005); y = sosfiltfilt(butter(2, (250, 3200), 'band', fs=hz, output='sos'), x) if len(x) > 200 else x; e = np.convolve(y*y, np.hanning(7*b)/np.hanning(7*b).sum(), 'same')[::b]; E = 10*np.log10(e/max(1e-12, np.percentile(e, 95))+1e-4); m = len(E); tb = m/n
    if m < 8*n: return np.array_split(x, n)
    phat = lambda d: np.where(d < .3*tb, 1e9, 5*np.log(np.maximum(d, 1)/tb)**2); t = np.arange(m); D = np.where(t == 0, 0., 1e9); ve = []
    for _ in range(n-1): C = D[None]+phat(t[:, None]-t[None]); k = C.argmin(1); D = C[t, k]+E; ve.append(k)
    j = int((D+phat(m-t)).argmin()); cat = [j]
    for v in ve[:0:-1]: j = int(v[j]); cat.append(j)
    return np.split(x, [c*b for c in cat[::-1]])


def _goc_anh(cau, cham):
    """Như _goc_tieng cho lời tiếng Anh: dò mốc từng từ trong câu đọc liền, rồi cắt từ thành âm tiết."""
    import giong_noi as G
    doc = [[(w.tu, sum(1 for _ in g)) for w, g in _tung_tu(c)] for c in cau]; khac = list(dict.fromkeys(w for c in doc for w, _ in c)); cum = list(dict.fromkeys(' '.join(w for w, _ in c) for c in doc))
    tho = _doc_cham([w+'.' for w in khac+cum], cham, 'en'); roi = {w: G._cat_lang(np.asarray(x, float), G.HZ_GOC, .01, .01) for w, x in zip(khac, tho)}; lien = {c: G._cat_lang(np.asarray(x, float), G.HZ_GOC, .02, .04) for c, x in zip(cum, tho[len(khac):])}; tach = {}; ra = []
    for c in doc:
        k = ' '.join(w for w, _ in c)
        if k not in tach:
            x, q = lien[k], []
            for (a, b), (_, n) in zip(_do_moc(x, [roi[w] for w, _ in c], G.HZ_GOC) if len(c) > 1 else [(0., len(x)/G.HZ_GOC)], c):
                for y in _cat_tu(x[int(max(0, a-.004)*G.HZ_GOC):int((b+.004)*G.HZ_GOC)], n, G.HZ_GOC): y = y.copy(); m = min(80, len(y)//4); y[:m] *= np.linspace(0, 1, m); y[len(y)-m:] *= np.linspace(1, 0, m); q.append(y)
            tach[k] = q
        ra.append(tach[k])
    return ra


def _tung_tu(c):
    """Gom các âm tiết của một câu theo từ: [(âm tiết đầu, các âm tiết)]."""
    ra = []
    for w in c: ra.append((w, [w])) if w.k == 0 or not ra else ra[-1][1].append(w)
    return ra


def _goc_tieng(cau, cham=2.8):
    """Nhờ Piper đọc trọn từng câu cho tròn vành rõ chữ, rồi tách ra từng tiếng. cau: [[tiếng, ...], ...] -> [[(mảng 22050 Hz), ...], ...]."""
    import giong_noi as G
    if isinstance(cau[0][0], Anh): return _goc_anh(cau, CHAM_ANH)
    doc = [[_de_ngan(w.lower()) for w in c] for c in cau]; khac = list(dict.fromkeys(w for c in doc for w in c)); cum = list(dict.fromkeys(' '.join(c) for c in doc))
    tho = _doc_cham([w.capitalize()+'.' for w in khac]+[c.capitalize()+'.' for c in cum], cham)
    roi = {w: G._cat_lang(np.asarray(x, float), G.HZ_GOC, .01, .01) for w, x in zip(khac, tho)}; lien = {c: G._cat_lang(np.asarray(x, float), G.HZ_GOC, .02, .04) for c, x in zip(cum, tho[len(khac):])}; tach = {}
    for c in doc:
        k = ' '.join(c)
        if k in tach: continue
        x = lien[k]; q = []
        for a, b in _do_moc(x, [roi[w] for w in c], G.HZ_GOC) if len(c) > 1 else [(0., len(x)/G.HZ_GOC)]: y = x[int(max(0, a-.004)*G.HZ_GOC):int((b+.004)*G.HZ_GOC)].copy(); m = min(80, len(y)//4); y[:m] *= np.linspace(0, 1, m); y[len(y)-m:] *= np.linspace(1, 0, m); q.append(y)
        tach[k] = q
    return [tach[' '.join(c)] for c in doc]


def _mo_tieng(x, co_hong, cuoi=''):
    """Phân tích một tiếng đã đọc: mốc từng chu kỳ, chỗ bắt đầu nguyên âm, quãng ngân được."""
    import giong_noi as G
    from fractions import Fraction
    from scipy.signal import resample_poly
    x = np.pad(x, (int(.01*G.HZ_GOC), int(.02*G.HZ_GOC))); f0, co = G._cao_do(x, G.HZ_GOC); ti = Fraction(G.HZ/G.HZ_GOC/co_hong).limit_denominator(320); y = resample_poly(x, ti.numerator, ti.denominator); r = float(ti)/(G.HZ/G.HZ_GOC); buoc = len(y)/len(f0); M, V = G._moc_chu_ky(y, G.HZ, f0/r, co, buoc); d = 1/G.HZ
    if not V.any(): return dict(y=y, M=M, V=V, a=0., h0=len(y)*d*.3, h1=len(y)*d*.6, e=len(y)*d, r=r, dau=0., mui=False, b=-1.)
    n5 = int(.005*G.HZ); e = np.sqrt(np.convolve(y*y, np.ones(4*n5)/(4*n5), 'same'))[::n5]; tv = M[V]*d; ds = np.split(tv, np.flatnonzero(np.diff(tv) > .035)+1); ds = max(ds, key=lambda q: np.interp(q, np.arange(len(e))*.005, e).sum()); a, b = ds[0], ds[-1]
    i0, i1 = int(a/.005), max(int(a/.005)+3, int(b/.005)); k = e[i0:i1]; dinh = np.percentile(k, 90); va = a+.005*int(np.argmax(k > .62*dinh)); vb = b-.005*int(np.argmax(k[::-1] > .30*dinh)); L = max(.04, vb-va)
    # quãng ngân: chỗ tiếng đều nhất trong phần đầu và giữa nguyên âm
    w = min(.10, L*.4); ung = np.linspace(va+min(.045, L*.18), max(va+.05*L, va+L*.62-w), 9); do = [np.std(np.log(e[int(u/.005):int((u+w)/.005)+2]+1e-5))-.55*np.log(np.mean(e[int(u/.005):int((u+w)/.005)+2])/dinh+1e-3)*.3 for u in ung]; h0 = float(ung[int(np.argmin(do))])
    return dict(y=y, M=M, V=V, b=b, a=va, h0=h0, h1=h0+w, e=min(len(y)*d, b+.05), r=r, dau=max(0., va-max(0., M[0]*d)), to=dinh, mui=cuoi in ('m', 'n', 'ng', 'nh'))


CHAM = 2.8      # Piper đọc chậm lại mấy lần trước khi đặt vào nốt: càng ít phải kéo giãn thì lời càng rõ
CHAM_ANH = 1.5      # giọng tiếng Anh đọc chậm quá thì méo: thử 1.5, 2.2, 2.8 rồi cho máy chép lại, 1.5 sai ít nhất
KEO = .5        # phần kéo thêm: 0 là dồn hết vào một chỗ của nguyên âm, 1 là chia đều cả vần
UON = {'sac': (-1.6, .13), 'nga': (-1.2, .15), 'hoi': (-1.0, .16), 'huyen': (.9, .13), 'nang': (1.1, .10), 'ngang': (-.35, .06)}      # đi vào nốt từ lệch mấy nửa cung, trong mấy giây


def _hat_tieng(p, dai, f_dich, g, rng):
    """Một tiếng hát: vào nguyên âm ở giây 0, dài `dai` giây. f_dich(t): cao độ muốn có (Hz). Trả về (mảng, số mẫu đứng trước giây 0)."""
    import giong_noi as G
    y, M, V, H = p['y'], p['M'], p['V'], G.HZ; toc = p['r']      # cổ họng to thì tiếng dài ra r lần, đọc nhanh lại cho đúng
    dau = min(.20, p['dau']); vao = (p['h0']-p['a'])/toc; ra_ = min(.32 if p['mui'] else .24, (p['e']-p['h1'])/toc*(1.15 if p['mui'] else 1.)); con = dai-vao-ra_      # phụ âm cuối m n ng nh giữ dài, nuốt mất là nghe ra chữ khác
    if con < .03: k = max(.3, (dai-.03-.8*ra_)/vao) if ra_*.8+.03 < dai*.75 else max(.3, (dai-.03)/(vao+ra_)); k2 = min(1., max(.3, (dai-.03-vao*min(k, 1))/ra_)); vao *= min(k, 1); ra_ *= k2; con = max(.03, dai-vao-ra_)
    X = np.array([-dau, 0, vao, vao+con, vao+con+ra_]); Y = np.array([p['a']-p['dau'], p['a'], p['h0'], p['h1'], p['e']]); X[2:4] += KEO*(np.interp(Y[2:4], [p['a'], p['e']], [0, X[4]])-X[2:4]); vao, con = X[2], X[3]-X[2]; goc = int(.03*H); truoc = int(dau*H)+goc; out = np.zeros(truoc+int((dai+.06)*H)+goc); n = len(y)
    kh = np.diff(M); trai = np.concatenate([[kh[0]], kh]); phai = np.concatenate([kh, [kh[-1]]]); giua = (M[1:]+M[:-1])/2; rung_ = np.flatnonzero(V); t = -dau
    while t < dai+.02 and t < X[-1]:
        q = np.interp(t, X, Y)
        if vao < t < vao+con: lac = .30*(p['h1']-p['h0'])*np.sin(2*np.pi*1.9*(t-vao)); q = min(p['h1'], max(p['h0'], q+lac))      # đi qua đi lại một chút cho tiếng ngân khỏi đơ như máy
        i = int(np.searchsorted(giua, q*H))
        if not V[i] and p['a'] <= q <= p['b']: i = int(rung_[np.argmin(np.abs(M[rung_]-q*H))])      # khe nhỏ giữa nguyên âm bị nghe là vô thanh: dùng chu kỳ rung gần nhất, không thì tiếng ngân tụt về 200 Hz
        if V[i]:
            T = H/max(50., f_dich(t))*(1+.0025*rng.standard_normal()); a, b = trai[i], phai[i]
            if a > 1.6*b or b > 1.6*a: a = b = max(a, b) if max(a, b) < H/90 else min(a, b)
            w = min(1.3, max(.7, (T/((a+b)/2))**.5))
        else: T, a, b, w = H*.005*rng.uniform(.6, 1.4), trai[i], phai[i], 1.      # bước không đều để tiếng xì không thành một cao độ
        a, b = int(min(a, H*.018)), int(min(b, H*.018)); c = int(M[i]); d0 = truoc+t*H; e = int(d0); le = d0-e; t += T/H
        if c-a < 1 or c+b+1 >= n or a < 2 or b < 2 or e-a < 0 or e+b+1 >= len(out): continue
        o = y[c-a:c+b]*(1-le)+y[c-a-1:c+b-1]*le; cua = np.concatenate([.5-.5*np.cos(np.pi*np.arange(a)/a), .5+.5*np.cos(np.pi*np.arange(b)/b)]); out[e-a:e+b] += o*cua*w
    k = np.arange(len(out))/H-truoc/H; out *= np.clip((dai+.03-k)/.05, 0, 1)*np.clip((k+dau+.02)/.012, 0, 1); return out/max(p.get('to', .1), 1e-3)*.12, truoc


def _bac_giong(g):
    """Chủ âm hợp giọng (số MIDI): để giữa giai điệu nằm hơi cao hơn giọng nói thường."""
    return int(round(69+12*math.log2(g['f0']*1.12/440)-3.5-3*(g['f0'] > 285)))      # giọng trẻ em hát thấp hơn chút thì lời rõ hơn hẳn


def tieng_hat(bai, giong='be', chu_am=None, rung=.22, to_am=0.):
    """Chỉ phần giọng hát, một kênh 48 kHz. Trả về (mảng, thông tin): thông tin có chu_am, cao [(từ, tới, Hz)] để đo lại, chu [(từ, tới, chữ)]."""
    import giong_noi as G
    g = dict(G.chon_giong(giong)); chu_am = int(chu_am if chu_am is not None else _bac_giong(g)); o = 60/bai['nhip']; N = bai['not']; cs = sorted({q[4] for q in N}); goc = [x for c in _goc_tieng([[q[3] for q in N if q[4] == i] for i in cs], CHAM) for x in c]; mo = [_mo_tieng(x, g['co'], _tach_tieng(q[3])[2]) for q, x in zip(N, goc)]; rng = np.random.default_rng(5)
    dai = int((bai['so_nhip']*o+.6)*G.HZ); ra = np.zeros(dai+G.HZ); cao, chu = [], []; hz = [440*2**((chu_am+q[2]+to_am-69)/12) for q in N]
    for i, (b, d, _, w, ci) in enumerate(N):
        t0 = b*o; cuoi_van = _tach_tieng(w)[2] in ('c', 'ch', 'p', 't'); lien = i+1 < len(N) and abs(N[i+1][0]-b-d) < .01; dt = d*o*(1. if lien else .96); sau = mo[i+1]['dau'] if lien else 0.
        dt = max(.09, min(dt, dt-min(.20, sau)*.9) if lien else dt); dt = max(.09, dt*(.72 if cuoi_van and dt > .3 else .95 if cuoi_van else 1)); lech, lau = UON[_tach_tieng(w)[3]]; lau = min(lau, dt*.3); f = hz[i]
        def fd(t, f=f, lech=lech, lau=lau, dt=dt):
            u = min(1., max(0., t/lau)); s = lech*(1-u*u*(3-2*u)); v = rung*min(1., max(0., (t-.28)/.25))*math.sin(2*math.pi*5.4*(t-.28)) if dt > .5 else 0.
            return f*2**((s+v)/12)
        x, tr = _hat_tieng(mo[i], dt, fd, g, rng); x = x*(1.12 if b % bai['phach'] == 0 else 1.); a = int(t0*G.HZ)-tr; s = max(0, -a); ra[a+s:a+len(x)] += x[s:len(ra)-a if a+len(x) > len(ra) else None][:len(ra)-a-s]; cao.append((float(t0), float(t0+dt), f, float(lau))); chu.append((round(float(t0), 4), round(float(t0+dt), 4), w))
    ra = G._ke(G._ke(ra[:dai], G.HZ, 220, g['tram'], True), G.HZ, 2800, g['sang'], False); return G._deu(ra, -17.), dict(chu_am=chu_am, cao=cao, chu=chu)


KIEU_DEM = {      # mỗi kiểu nhạc đệm: (nhịp thường, nhịp nhanh nhất, trống một ô 4 phách; 3 phách thì lấy 12 chữ đầu)
    # số đầu: nhịp thường, số sau: nhanh nhất, bài êm mà ép nhanh thì mất tình cảm
    'vui': (106, 126, {'cai': 'X.......X.......', 'vo': '....x.......x...', 'xoc': 'o.x.o.x.o.x.o.x.', 'lac': '......o.......o.'}), 'em': (88, 104, {'cai': 'x.......o.......', 'go': '....o.......o...', 'xoc': 'o.o.x.o.o.o.x.o.'}),
    'ru': (76, 88, {}), 'soi_dong': (116, 130, {'cai': 'X...X...X...X...', 'con': '....x.......x...', 'vo': '....X.......X...', 'mu_mo': '..o...o...o...o.', 'xoc': 'o.x.o.x.o.x.o.x.'})}


def kieu_hop(loi, ngon_ngu='vi'):
    """Đoán kiểu nhạc đệm theo lời, khi cảnh không nói rõ."""
    if ngon_ngu == 'en':
        t = (' '.join(loi) if isinstance(loi, (list, tuple)) else str(loi)).lower(); co = lambda w: re.search(rf'\b({w})\b', t)
        return 'ru' if co('lullaby|good ?night|sleep|sleepy|sweet dreams|close your eyes|hush') else 'em' if co('miss you|sad|alone|goodbye|i love you|tears?|far away|quiet|mother|moonlight') else 'soi_dong' if co('dance|dancing|party|clap|stomp|winners?|champions?|hooray|hurray|race|jump') else 'vui'
    t = unicodedata.normalize('NFC', ' '.join(loi) if isinstance(loi, (list, tuple)) else str(loi)).lower(); bo = lambda s: ''.join(c for c in unicodedata.normalize('NFD', s.replace('đ', 'd')) if not unicodedata.combining(c)); tran = t == bo(t)      # lời gõ không dấu thì so không dấu; có dấu thì "nhỏ" không phải "nhớ"
    co = lambda *w: any(re.search(rf'(?<!\w){bo(x) if tran else x}(?!\w)', t) for x in w)
    return 'ru' if co('ngủ ngon', 'ngủ đi', 'ngủ nào', 'ngủ nhé', 'ru', 'à ơi', 'ầu ơ', 'ngủ yên') else 'em' if co('nhớ', 'buồn', 'xa xôi', 'mẹ ơi', 'yêu', 'thương', 'đêm trăng', 'lặng lẽ', 'quê hương') else 'soi_dong' if co('nhảy', 'chiến thắng', 'vỗ tay', 'tiệc', 'hội hè', 'reo', 'ngày hội') else 'vui'


def nhac_dem(bai, chu_am, kieu='vui'):
    """Nhạc đệm đi đúng nhịp, đúng hòa âm của bài, bằng nhạc cụ thật của nhac_phim. Trả về các bè riêng (n, 2) ở 48 kHz."""
    import nhac_phim as N
    o = 60/bai['nhip']; P = bai['phach']; goc = 72+(chu_am+5) % 12-5; so = len(bai['hop_am']); tong = so*P; p = N.Ban(tong); dau = int(bai['not'][0][0]) if bai['not'] else 0; trong = KIEU_DEM[kieu][2]; em = kieu in ('em', 'ru')
    for i, h in enumerate(bai['hop_am']):
        b = i*P; ns = HOP_AM[h]; V = N._the(ns, goc, 55, 67); tr = goc-36+h; tr += 12 if tr < 34 else 0; tr -= 12 if tr > 47 else 0; q = tr+7 if tr < 41 else tr-5      # đệm nằm dưới quãng giọng hát
        if i == so-1:
            [p.n(c, b+.03*j, 3.4, m, .8) for c in (('dan',) if em else ('uke', 'guitar')) for j, m in enumerate([*V, V[0]+12])]; p.n('tram' if not em else 'dan', b, 3, tr, .9); p.n('hop_nhac' if em else 'chuong', b, 2, goc+12, .6); em or [p.t(x, b, .8) for x in ('cai', 'vo', 'cham')]; break
        if kieu == 'ru':
            L = [*V, V[0]+12, V[2], V[1]]; [p.n('hop_nhac', b+j/2, .9, L[j % 6]+12, .42) for j in range(2*P)]; p.n('dan', b, P, tr, .5); [p.n('day', b, P, m, .5) for m in V[:2]]
        elif kieu == 'em':
            L = [tr+12, V[0], V[1], V[2], V[1], V[0]]; [p.n('guitar', b+j/2, 1., L[j % 6], .6 if j % 2 == 0 else .48) for j in range(2*P)]; p.n('tram', b, P*.55, tr, .6); [p.n('day', b, P, m, .5) for m in V]
        else:
            [p.n('tram', b+u, l, m, v) for u, l, m, v in ((0, .9, tr, 1.), (1.5, .4, tr, .7), (2, .9, q, .85), (3.5, .35, tr+12, .6)) if u < P]
            [p.n('uke', b+u+.018*j, l, m, v) for u, l, v in ((0, .5, .8), (1, .3, .6), (1.5, .35, .75), (2.5, .35, .8), (3, .3, .6), (3.5, .3, .7)) if u < P for j, m in enumerate(V if u % 1 == 0 else V[::-1])]
            if kieu == 'soi_dong': [p.n('sieu', b+u, .3, m, .7) for u in (.5, 1.5, 2.5, 3.5) if u < P for m in V]
        if b >= dau or kieu == 'soi_dong': p.mau(b, {k: v[:4*P] for k, v in trong.items()}, .9)
    mel = bai['not']
    if dau >= 2:      # dạo đầu bằng chính nét nhạc mở bài, để người nghe quen giai điệu
        for b, d, c, *_ in mel:
            if b-mel[0][0] < dau-.4: p.n('moc' if not em else 'hop_nhac', b-mel[0][0], d, goc+c+(12 if em else 0), .85)
    for b, d, c, *_ in mel:
        if d >= 1.5 and b+d < bai['so_nhip']-P: p.n('chuong' if not em else 'hop_nhac', b+d-.5, .4, goc+c+12, .5)      # đáp nhẹ ở cuối câu, lúc giọng đã dứt
    be = N.tron({'not': [(t*o, max(.05, d*o), nc, m, v, 1.) for t, d, nc, m, v in p.not_], 'trong': [(t*o, x, v, 1.) for t, x, v in p.trong], 'dai': bai['so_nhip']*o}, .8); return be


def thong_tin_nhip(bai):
    """Cùng dạng với nhay_mua.bat_nhip(), nên đưa thẳng được cho nhay_theo_nhac() mà không phải nghe lại."""
    o = 60/bai['nhip']; n = int(bai['so_nhip'])+1; cau = sorted({q[4] for q in bai['not']}); d = {c: [q for q in bai['not'] if q[4] == c] for c in cau}; ct = [(d[c][0][0]*o, (d[c][-1][0]+d[c][-1][1])*o) for c in cau if len(cau) > 2 and c % 4 >= 2]
    return dict(bpm=bai['nhip'], nhip=[round(i*o, 4) for i in range(n)], nhip_dau=0., i_dau=0, phach=bai['phach'], cao_trao=ct, nang=[.7]*n, tin=1., dai=(n-1)*o, deu=True)


DEM_DUOI, DEM_LUI = 8., 7.      # nhạc đệm nhỏ hơn giọng mấy dB; đang hát thì lùi thêm mấy dB


def tu_hat(bai='nang_sang', giong='be', ra=None, dem=True, chu_am=None, to_nhac=0., kieu=None, **k):
    """App tự hát. bai: kết quả soan_bai(), hoặc tên, lời (khi đó tự soạn, nhận thêm hat, nhip, phach). giong: một giọng trong giong_noi.GIONG, hoặc danh sách giọng để cùng hát.
    ra: tệp WAV 48 kHz hai kênh (bỏ trống thì trả mảng trong 'tieng'). to_nhac: nhạc đệm to thêm mấy dB. kieu: kiểu nhạc đệm trong KIEU_DEM, bỏ trống thì đoán theo lời.
    Trả về {'dai', 'nut': {'ham','tron'}, 'chu', 'nhip': dạng bat_nhip, 'cao': [(từ, tới, Hz, giây uốn vào)], 'bai'}. Chưa cài bộ giọng thì ném giong_noi.LoiGiong."""
    import am_thanh as A
    from giong_noi import chon_giong
    kieu = kieu or kieu_hop(ghep([q[3] for q in bai['not']]), 'en' if isinstance(bai['not'][0][3], Anh) else 'vi') if isinstance(bai, dict) else kieu or kieu_hop(BAI[bai][1] if isinstance(bai, str) and bai in BAI else bai)
    if kieu not in KIEU_DEM: raise ValueError(f"không có kiểu nhạc đệm '{kieu}', chọn trong: {', '.join(KIEU_DEM)}")
    bai = bai if isinstance(bai, dict) else soan_bai(bai, **{'nhip': KIEU_DEM[kieu][0], 'nhanh_nhat': KIEU_DEM[kieu][1], **k}); ds = list(giong) if isinstance(giong, (list, tuple)) else [giong]
    if not ds: raise ValueError('chưa chọn giọng hát')
    goc = int(chu_am if chu_am is not None else _bac_giong(chon_giong(ds[0]))); lop, tt = [], None
    for i, g in enumerate(ds):
        can = _bac_giong(chon_giong(g)); c = goc+12*round((can-goc)/12) if i else goc; x, q = tieng_hat(bai, g, c, to_am=.04*((i % 3)-1)*(i > 0)); tt = tt or q; tre = int(48000*.013*i); lop.append((np.pad(x, (tre, 0))[:len(x)]*(1. if i == 0 else .4), 0. if len(ds) == 1 else (-.35, .35, -.6, .6, 0.)[(i-1) % 5] if i else 0.))
    v = np.zeros((len(lop[0][0]), 2), 'f4')
    for x, l in lop: v += A.hai_ben(x.astype('f4'), l)[:len(v)]
    v = v+.10*(A.vang(v, 48000, 1., 1.1, 4500)[:len(v)]-v)
    if dem:
        import nhac_phim as N
        be = nhac_dem(bai, tt['chu_am'], kieu); m = sum(be.values()); n = min(len(m), len(v)); v, m = v[:n], m[:n]; m = N._ke(m, 2600, -5., .6)      # nhường dải phụ âm cho lời
        e = np.sqrt(np.convolve((v.mean(1)**2)[::480], np.ones(12)/12, 'same')); co = np.clip(e/max(1e-6, np.percentile(e, 90))*2.5, 0, 1); co = np.convolve(co, np.hanning(21)/np.hanning(21).sum(), 'same'); lui = np.interp(np.arange(n)/480, np.arange(len(co)), co)[:, None]
        dv, dm = A.do_to(v, 48000), A.do_to(m, 48000); v = v+m*(10**((dv-DEM_DUOI+float(to_nhac)-dm)/20)*10**(-DEM_LUI*lui/20)).astype('f4')      # lúc đang hát thì nhạc lùi thêm, hết câu lại đầy
    if k.get('giay') or bai.get('giay'): v = v[:int(float(k.get('giay') or bai['giay'])*48000)]
    m = min(len(v), int(.5*48000)); v[-m:] *= (np.linspace(1, 0, m)**1.5)[:, None].astype('f4'); v = A.ve_chuan(v, -16, 48000); kq = dict(kieu=kieu, dai=round(len(v)/48000, 3), nut=mieng_tu_chu(tt['chu']), chu=tt['chu'], nhip=thong_tin_nhip(bai), cao=tt['cao'], chu_am=tt['chu_am'], bai=bai)
    if ra: A.ghi_wav(ra, v, 48000); kq['tep'] = ra
    else: kq['tieng'] = v
    return kq


def chi_nhac(bai, kieu, ra):
    """Bài không có giọng: nhạc đệm và mộc cầm đánh giai điệu. Dùng khi máy chưa có bộ giọng đọc."""
    import am_thanh as A, nhac_phim as N
    o = 60/bai['nhip']; be = nhac_dem(bai, 60, kieu); x = sum(be.values()); g = N.tron({'not': [(b*o, d*o, 'moc' if kieu in ('vui', 'soi_dong') else 'sao', 72+c, .95, 1.) for b, d, c, *_ in bai['not']], 'trong': [], 'dai': bai['so_nhip']*o}, .8); y = sum(g.values()); x = x+y*np.float32(10**((A.do_to(x, 48000)+1-A.do_to(y, 48000))/20))
    if bai.get('giay'): x = x[:int(bai['giay']*48000)]
    m = min(len(x), 24000); x[-m:] *= np.linspace(1, 0, m, dtype='f4')[:, None]; return A.ghi_wav(ra, A.ve_chuan(x, -18, 48000), 48000)


def do_cao_do(x, cao, hz=48000):
    """Đo lại cao độ thật của từng nốt trên giọng hát chưa có nhạc đệm (chu kỳ ngắn nhất giống gần bằng chu kỳ giống nhất; mốc .96 thấp hơn nữa thì bắt nhầm hòa âm bậc hai): [(chữ thứ mấy, lệch tính bằng phần trăm nửa cung, tỉ lệ thời gian có thanh)]."""
    from scipy.signal import resample_poly
    y = np.asarray(x, float); y = y.mean(1) if y.ndim > 1 else y; y = resample_poly(y, 1, 3); h = hz/3; ra = []
    for i, (a, b, f, lau) in enumerate(cao):
        u, v = a+lau+.02, b-.05
        if v-u < .05: u, v = a+.3*(b-a), b-.02
        w = int(max(.03, min(.05, 5/f))*h); T0 = h/f; do, tong = [], 0
        for c in np.arange(u, v, .01):
            j = int(c*h); s = y[max(0, j-w):j+w]; tong += 1
            if len(s) < 2*w: continue
            s = (s-s.mean())*np.hanning(len(s)); q = np.fft.irfft(np.abs(np.fft.rfft(s, 4*w))**2)[:2*w]; hs = np.hanning(2*w); q0 = np.fft.irfft(np.abs(np.fft.rfft(hs, 4*w))**2)[:2*w]; q = q/(q[0]+1e-12)/np.maximum(q0/q0[0], .05); lo, hi = int(T0*.45), min(len(q)-2, int(T0*2.3)); z = q[lo:hi]
            if not len(z) or z.max() < .5: continue
            m = np.arange(lo+1, hi-1); m = m[(q[m] >= q[m-1]) & (q[m] > q[m+1])]
            if not len(m): continue
            d = np.minimum(q[m-1]-2*q[m]+q[m+1], -1e-9); le = .5*(q[m-1]-q[m+1])/d; cao_ = q[m]-.25*(q[m-1]-q[m+1])*le; k = int(np.argmax(cao_ > .96*cao_.max())); m = m[k]+le[k]; do.append(1200*math.log2(h/m/f))
        ra.append((i, float(np.median(do)) if do else float('nan'), len(do)/max(1, tong)))
    return ra


def main(d):
    for s in (sys.stdout, sys.stderr):
        try: s.reconfigure(encoding='utf-8')
        except Exception: pass
    if len(d) == 3:
        try: k = tu_hat(d[0], d[1], d[2]); print(f"{k['dai']:.2f} giây, {k['bai']['nhip']:.0f} nhịp mỗi phút"); return 0
        except (ValueError, RuntimeError, OSError) as e: print(e, file=sys.stderr); return 1
    if len(d) == 2 and d[0] == 'nhep': m = nhep(d[1]); print(json.dumps(m, ensure_ascii=False)); return 0
    print('Dùng: python hat.py "Câu một / Câu hai" <giọng> <ra.wav>   hoặc   python hat.py nhep <tệp bài hát>', file=sys.stderr); return 2


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
