"""Phần nặng của Cover: nghe lời, tách giọng khỏi nhạc, đọc lời nhiều thứ tiếng.

    python cover_ai.py <thư mục công cụ> tach <tieng.wav> <giong.wav> <nhac.wav>
    python cover_ai.py <thư mục công cụ> nghe <giong.wav> <ra.json> [mã tiếng hoặc -] [tieng.wav gốc]
    python cover_ai.py <thư mục công cụ> doc  <viec.json>          viec = [{chu, tieng, giong, dai, ra}]

Mọi thứ chạy trên máy này, bằng bộ xử lý, không gọi mạng.
"""
import json, math, os, re, sys, wave
import numpy as np

bao = lambda **k: print('@@COVER ' + json.dumps(k, ensure_ascii=False), flush=True)
LUONG = max(1, min(8, (os.cpu_count() or 4)-1))


def doc_wav(tep):
    with wave.open(tep, 'rb') as w:
        if w.getsampwidth() != 2: raise ValueError('cần WAV 16 bit')
        return np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32).reshape(-1, w.getnchannels())/32768, w.getframerate()


def ghi_wav(tep, a, hz):
    a = a if a.ndim == 2 else a[:, None]
    with wave.open(tep+'.dang', 'wb') as w: w.setparams((a.shape[1], 2, hz, 0, 'NONE', '')); w.writeframes((np.clip(a, -1, 1)*32767).astype('<i2').tobytes())
    os.replace(tep+'.dang', tep)


def ghi_json(tep, v):
    with open(tep+'.dang', 'w', encoding='utf-8') as f: json.dump(v, f, ensure_ascii=False)
    os.replace(tep+'.dang', tep)


def doi_hz(x, tu, den):
    from scipy.signal import resample_poly
    g = math.gcd(int(tu), int(den)); return x if tu == den else resample_poly(x, den//g, tu//g, axis=0).astype(np.float32)


# ---------------------------------------------------------------- tách giọng
def tach(goc, vao, ra_giong, ra_nhac):
    import sherpa_onnx as so
    a, hz = doc_wav(vao); a = doi_hz(a if a.shape[1] == 2 else np.repeat(a[:, :1], 2, 1), hz, 44100); n = len(a)
    s = so.OfflineSourceSeparation(so.OfflineSourceSeparationConfig(model=so.OfflineSourceSeparationModelConfig(uvr=so.OfflineSourceSeparationUvrModelConfig(os.path.join(goc, 'mo_hinh', 'uvr_hq4.onnx')), num_threads=LUONG)))
    # Từng khúc 30 giây, gối nhau 1 giây, để video dài không ngốn hết bộ nhớ và người dùng thấy tiến độ.
    K, G = 44100*30, 44100; V = np.zeros_like(a); W = np.zeros((n, 1), np.float32)
    for i in range(0, max(1, n-G), K-G):
        x = a[i:i+K]
        if len(x) < 44100: x = np.pad(x, ((0, 44100-len(x)), (0, 0)))
        o = s.process(44100, np.ascontiguousarray(x.T)); v = np.array(o.stems[1].data, np.float32).T; m = min(len(v), n-i, K)
        w = np.ones((m, 1), np.float32)
        if i: w[:G] = np.linspace(0, 1, min(G, m), dtype=np.float32)[:, None] if m >= G else 1
        if i+K < n: w[-G:] = np.linspace(1, 0, G, dtype=np.float32)[:, None]
        V[i:i+m] += v[:m]*w; W[i:i+m] += w; bao(phan=min(1, (i+m)/n))
    V /= np.maximum(W, 1e-3); ghi_wav(ra_nhac, a-V, 44100); ghi_wav(ra_giong, V, 44100)      # giọng ghi sau cùng: có giong.wav là đủ cả hai


def _tach_nghe(goc, a, hz):
    """Giọng đã lọc bớt nhạc, 16 kHz một kênh, chỉ để nghe lời: làm trong bộ nhớ, không ghi tệp nào. Spleeter của Deezer, nhẹ và nhanh.
    Qua sherpa-onnx, 10 ms cuối khúc bị phun một tiếng nổ to gấp nghìn lần, nên đệm nửa giây hai đầu rồi cắt bỏ."""
    import sherpa_onnx as so
    D = os.path.join(goc, 'mo_hinh', 'tach'); s = so.OfflineSourceSeparation(so.OfflineSourceSeparationConfig(model=so.OfflineSourceSeparationModelConfig(spleeter=so.OfflineSourceSeparationSpleeterModelConfig(*(os.path.join(D, f+'.fp16.onnx') for f in ('vocals', 'accompaniment'))), num_threads=LUONG)))
    n = len(a); K, G = 30*hz, hz; ra = np.zeros(-(-n*16000//hz)+1, np.float32); i = 0
    while i < n:
        p, q = max(0, i-G), min(n, i+K); x = doi_hz(a[p:q] if a.shape[1] > 1 else np.repeat(a[p:q], 2, 1), hz, 44100); m = len(x); o = s.process(44100, np.ascontiguousarray(np.pad(x, ((22050, 22050+max(0, 44100-m)), (0, 0))).T))
        v = np.array(o.stems[0].data, np.float32).mean(0)[22050:22050+m]; v = doi_hz(np.clip(np.nan_to_num(np.pad(v, (0, m-len(v)))), -1, 1), 44100, 16000); t = p*16000//hz; v = v[:len(ra)-t]
        if p < i: w = np.linspace(0, 1, 16000, dtype=np.float32); ra[t:t+16000] = ra[t:t+16000]*(1-w[:len(v)])+v[:16000]*w[:len(v)]; ra[t+16000:t+len(v)] = v[16000:]
        else: ra[t:t+len(v)] = v
        i = q; bao(phan=.15*i/n)
    return ra


# ---------------------------------------------------------------- nghe lời
def cao_do(x, hz=16000):
    """Cao độ giữa của giọng (Hz), 0 khi không đo được. Chỉ để đoán câu nào cùng người nói."""
    N = 640; ra = []
    for i in range(0, len(x)-N, N):
        k = x[i:i+N]-x[i:i+N].mean(); e = float((k*k).sum())
        if e < N*1e-5: continue
        F = np.fft.rfft(k, 2*N); c = np.fft.irfft(F*np.conj(F))[:N]; a, b = hz//400, hz//70; j = a+int(c[a:b].argmax())
        if c[j] > .5*c[0]: ra.append(hz/j)
    return round(float(np.median(ra)), 0) if len(ra) > 3 else 0


def _noi_doan(x, doan, hz=16000, co_nen=False):
    """Giọng đã tách khỏi nhạc hay bị bộ dò cắt sớm ở chỗ ngắt nhẹ. Nới mỗi đoạn theo độ to: còn tiếng cách chưa tới 0,45 giây thì vẫn là câu đó.
    co_nen: tiếng chưa tách, nhạc to suốt nên độ to không nói lên gì. Khi đó giữ mốc của bộ dò, chỉ nối hai đoạn sát nhau của một người."""
    if not doan: return []
    o = hz//20; n = len(x)//o; to = np.sqrt((x[:n*o].reshape(n, o)**2).mean(1)); co = to > max(.004, float(np.percentile(to, 98))*.08); ra = []
    cao = [cao_do(s, hz) for _, s in doan]
    for i in range(1, len(cao)): cao[i] = cao[i] or cao[i-1]
    # Cao hay trầm hơn hẳn đoạn trước là người khác nói: đừng gộp hai người vào một câu.
    doi = [i > 0 and cao[i-1] > 0 and max(cao[i], cao[i-1]) > 1.25*min(cao[i], cao[i-1]) and doan[i][0]-doan[i-1][0]-len(doan[i-1][1]) > .12*hz for i in range(len(doan))]
    if co_nen:
        for i, (d, s) in enumerate(doan):
            het = d+len(s)
            if ra and not doi[i] and d-ra[-1][1] < .45*hz and het-ra[-1][0] < 20*hz: ra[-1][1] = het
            else: ra.append([d, het])
        return [(a, x[a:b]) for a, b in ra]
    for i, (d, s) in enumerate(doan):
        a, b = d//o, min(n, -(-(d+len(s))//o)); sau = next((k for k in range(i+1, len(doan)) if doi[k]), None); het = n
        if sau is not None:
            het = doan[sau][0]//o
            while het > b and co[het-1]: het -= 1  # bộ dò hay bắt đầu trễ: lùi về chỗ lặng ngay trước người sau
        gioi = min((b-a)+int(6*hz/o), het-a)
        while b < n and b-a < min(gioi, 22*hz//o) and co[b:b+9].any(): b += int(np.flatnonzero(co[b:b+9])[0])+1
        b = max(a+1, min(b, het))
        while a > 0 and co[max(0, a-3):a].any(): a -= 1
        if ra and a <= ra[-1][1]+2 and not doi[i] and b-ra[-1][0] < 20*hz//o: ra[-1][1] = max(ra[-1][1], b)
        else: ra.append([max(a, ra[-1][1]) if ra else a, b])
    return [(a*o, x[a*o:b*o]) for a, b in ra if b > a]


def _che_cau(x, t0, het, chu, hz=16000, san=None, viet=False, chac=()):
    """Một khúc có nhiều câu có thể là hai người nói sát nhau. Chẻ ở chỗ hết câu trong chữ; giờ chẻ là chỗ giọng lắng nhất gần nơi câu đó đáng lẽ hết.
    san: các câu đã chẻ sẵn, chỉ cần tìm giờ. viet: tiếng Việt hay bị chép thiếu dấu câu, chữ hoa giữa dòng cũng là chỗ có thể hết câu, nhưng phải có chỗ lắng rõ."""
    ds, tu_hoa = [], False
    if viet and san is None and not re.search(r'[.!?…]\s', chu):
        w = chu.split(); i = next((i for i in range(2, len(w)-1) if w[i][:1].isupper() and w[i-1][:1].islower() and w[i+1][:1].islower() and len(w)-i >= 3), None)
        if i: ds, tu_hoa = [' '.join(w[:i]), ' '.join(w[i:])], True
    for c in san or ([] if tu_hoa else re.split(r'(?<=[.!?…])\s+|(?<=[。！？])', chu)):
        if not (c := c.strip()): continue
        if san is None and ds and (sum(k.isalnum() for k in c) < 4 or sum(k.isalnum() for k in ds[-1]) < 4): ds[-1] += ' '+c      # tiếng đệm một chữ thì không đứng riêng
        else: ds.append(c)
    d = het-t0
    if len(ds) < 2 or d < .5*len(ds): return [(chu, t0, het)]
    o = hz//50; k = x[int(t0*hz):int(het*hz)]; n = len(k)//o
    if n < 12: return [(chu, t0, het)]
    F = np.abs(np.fft.rfft(k[:n*o].reshape(n, o)*np.hanning(o), axis=1)); f = np.fft.rfftfreq(o, 1/hz); E = np.sqrt((F[:, (f > 250) & (f < 3600)]**2).sum(1)); E = np.convolve(np.pad(E, 2, 'edge'), np.ones(5)/5, 'valid'); E /= np.percentile(E, 75)+1e-9
    dai = np.array([len([w for w in c.split()]) if ' ' in c else max(1, len(c)/2) for c in ds], float); mong = np.cumsum(dai)[:-1]/dai.sum()*n; ra, dau = [], 0
    for i, c in enumerate(ds[:-1]):
        rong = max(15, .22*n); a, b = int(max(dau+8, mong[i]-rong)), int(min(n-8*(len(ds)-1-i), mong[i]+rong))
        if b <= a: return [(chu, t0, het)]
        # Có chỗ bộ dò khắt khe thấy hẳn là không ai nói thì chẻ ở đó, câu sau bắt đầu đúng lúc có tiếng trở lại.
        ho = [((d1-t0)*50, (d2-t0)*50) for d1, d2 in chac if (d2-d1) >= .1 and (d1-t0)*50 >= dau+4 and (d2-t0)*50 <= n-4 and abs((d1+d2)/2-t0-mong[i]/50)*50 < max(20, .15*n)]
        if ho:
            d1, d2 = max(ho, key=lambda h: .6*min(.7, (h[1]-h[0])/50)-3*abs((h[0]+h[1])/2-mong[i])/n); ra.append((c, t0+dau*.02, t0+d1*.02+.06)); dau = max(dau+4, int(d2)-3); continue
        t = np.arange(a, b); m = int(t[np.argmin(E[a:b]+.6*np.abs(t-mong[i])/rong)]); p = q = m
        if tu_hoa and E[m] > .3: return [(chu, t0, het)]
        while p > dau+8 and E[p-1] < E[m]+.12: p -= 1
        while q < n-8 and E[q+1] < E[m]+.12: q += 1
        ra.append((c, t0+dau*.02, t0+p*.02)); dau = q
    return ra+[(ds[-1], t0+dau*.02, het)]


# Câu bộ nghe hay bịa ra khi gặp nhạc hay chỗ lặng, học từ phụ đề trên mạng.
BIA = re.compile(r'subscribe|đăng ký (cho )?kênh|la la school|ghiền mì gõ|cảm ơn (các bạn|quý vị|mọi người) đã (theo dõi|xem|lắng nghe)|hẹn gặp lại (các bạn|quý vị)|thanks? (you )?for watching|amara\.org|ご視聴ありがとう|チャンネル登録|시청해 ?주셔서|请不吝点赞|字幕', re.I)


def _bia(chu):
    """Cả câu chỉ là lời bịa quen thuộc. Câu dài có lẫn cụm đó thì là lời thật."""
    m = BIA.search(chu); return bool(re.search(r'ghiền mì gõ|la la school|amara\.org|subscribe cho kênh|请不吝点赞', chu, re.I)) or bool(m) and (len(chu.split()) <= 8 or len(m.group(0)) > .6*len(chu))


def _gon_chu(chu):
    """Bỏ nhãn tiếng động như *music*, [nhạc]; bộ nghe bị lặp vòng thì giữ một lần. Lặp thật như "Cứu với, cứu với!" thì để nguyên."""
    t = re.sub(r'\*[^*]*(?:\*|$)|\[[^\]]*\]|\([^)]*\)|[♪♫]', ' ', str(chu))
    t = re.sub(r'(?i)\S*?([^\W\d_])\1{5,}\S*|\S*?([^\W\d_]{2,4})\2{4,}\S*', lambda m: ' ' if not re.search(r'[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7a3]', m[0]) else m[0], t).split()      # "Mmmmmmm", "Dogogogogo": tiếng kêu, không phải lời
    k = lambda w: ''.join(c for c in w.lower() if c.isalnum()); n = 4
    khoi = lambda i, n: [k(w) for w in t[i:i+n]]
    while n <= len(t)//2:
        i = 0
        while i+2*n < len(t):
            du = [k(w) for w in t[i+2*n:]]; dut = 2 <= len(du) < n and du[:-1] == khoi(i, len(du)-1) and khoi(i, n)[len(du)-1].startswith(du[-1])      # hai lần rồi cụt giữa chừng ở cuối câu
            if khoi(i, n) != khoi(i+n, n) or not (dut or khoi(i+n, n) == khoi(i+2*n, n)): i += 1; continue      # hát hay reo hai lần là lặp thật, từ ba lần mới là kẹt
            while len(t) >= i+2*n and khoi(i, n) == khoi(i+n, n): del t[i+n:i+2*n]
            duoi = t[i+n:]      # đuôi dở dang của vòng lặp, từ cuối hay bị đứt giữa chừng
            if duoi and len(duoi) < n and [k(w) for w in duoi[:-1]] == khoi(i, len(duoi)-1) and k(t[i+len(duoi)-1]).startswith(k(duoi[-1])): del t[i+n:]
        n += 1
    t = re.sub(r'([^\W\d_a-zA-ZÀ-ỹ]{4,40}?)(?:[、。，！!, ]*\1){2,}', r'\1', ' '.join(t))      # tiếng Trung, Nhật viết liền
    # Câu dài (từ 8 chữ) lặp liền y nguyên, kể cả lần cuối bị cụt, là bộ nghe bị vấp. Câu ngắn lặp hai lần thì có thể là nói thật.
    m = re.search(r'([^\W\d_a-zA-ZÀ-ỹ]{8,60}?)(?:[、。，！!, ]*\1)+', t)
    if m:
        duoi = t[m.end():]; g = duoi.strip('、。，！!, '); t = t[:m.end(1)]+('' if g and m.group(1).startswith(g) else duoi)
    return t


CHU_VIET = re.compile(r"[^\W\d_]+(?:['’-][^\W\d_]+)*|\d+(?:[.,:]\d+)*", re.U)
_VAN_NGOAI = re.compile(r'[fjwz]|^[bcdghklmnpqrstvx]{2,}[^h-i]|(?:[bdgklqrsvx]|[^aeiouyăâêôơưđ]{2}[^gh])$')


def _la_ngoai(w):
    """Từ không thể là một tiếng Việt: tên nước ngoài, số, chữ viết tắt."""
    import unicodedata
    if not w.isalpha() or (len(w) > 1 and w.isupper()) or len(w) > 7: return True
    k = ''.join(c for c in unicodedata.normalize('NFD', w.lower()) if not unicodedata.combining(c)); m = re.fullmatch(r'(ngh|ng|nh|gh|gi|kh|ph|qu|th|tr|ch|[bcdđghklmnprstvx])?[aeiouy]{1,3}(ng|nh|ch|[cmnpt])?', k); return not m


def _tron_viet(w_chu, z, tin=()):
    """Ghép hai bản nghe tiếng Việt. w_chu: Whisper, có dấu câu, chữ hoa, tên riêng. z: các từ của bộ nghe riêng tiếng Việt, đúng chữ hơn nhưng trần trụi.
    Trả về [(từ viết ra kèm dấu câu, chỉ số trong z hoặc None)]. Từ tiếng Việt lấy theo z; tên nước ngoài, con số, dấu câu, chữ hoa lấy theo Whisper."""
    W = [(m.group(0), m.end()) for m in CHU_VIET.finditer(w_chu)]; A = [w.lower() for w, _ in W]; B = [w.lower() for w in z]
    dau = [re.sub(r'[^.,!?…;:]', '', w_chu[e:(W[i+1][1]-len(W[i+1][0]) if i+1 < len(W) else len(w_chu))]) for i, (_, e) in enumerate(W)]
    import difflib
    ra = []
    if not B: return ra
    for op, a, b, c, d in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
        if op == 'equal': ra += [(W[i][0]+dau[i], c+i-a) for i in range(a, b)]; continue
        ngoai = [i for i in range(a, b) if _la_ngoai(W[i][0])]; cuoi = ''.join(dau[a:b])[-1:]
        du = sum(2*len(re.sub(r'\D', '', W[i][0])) or 4 for i in ngoai)+(b-a-len(ngoai))      # tên lạ đọc chừng bốn tiếng, mỗi chữ số chừng hai tiếng; bộ kia nghe ra nhiều hơn hẳn thế là Whisper nuốt mất lời
        if ngoai and len(ngoai)*2 >= b-a and d-c <= du: ra += [(W[i][0]+dau[i], c if i == a and c < d else None) for i in range(a, b)]; continue      # cả cụm là tên nước ngoài, con số
        x = [z[j].lower() for j in range(c, d)]
        if b-a == d-c: x = [q.capitalize() if W[a+k][0][:1].isupper() else q for k, q in enumerate(x)]; ra += [(q+dau[a+k], c+k) for k, q in enumerate(x)]; continue
        if not x:      # chỉ Whisper nghe thấy: một tới ba tiếng thường là tiếng bị lướt ở đầu câu, dài hơn thường là chữ bịa
            if b-a <= 3: ra += [(W[i][0]+dau[i], None) for i in range(a, b)]
            elif cuoi and ra and not ra[-1][0][-1:] in '.,!?…;:': ra[-1] = (ra[-1][0]+cuoi, ra[-1][1])
            continue
        if b > a and W[a][0][:1].isupper(): x[0] = x[0].capitalize()
        x[-1] += cuoi; ra += [(q, c+k) for k, q in enumerate(x)]
    if ra: ra[0] = (ra[0][0][:1].upper()+ra[0][0][1:], ra[0][1])
    return ra


NOI = re.compile(r'speech|speaking|conversation|monologue|whisper|babbling|shout|yell', re.I)
HAT = re.compile(r'^(male |female |child )?singing$|rapping|choir|chant|vocal music|capella', re.I)      # bỏ "Synthetic singing", "Bird song", "Singing bowl": nhạc và chim cũng ra các nhãn này


def _la_loi(diem):
    """diem: [(điểm nói, điểm hát, giây)] của từng khúc -> khúc nào có lời.
    Đo trên 420 khúc người nói thật và 108 khúc tiếng động, nhạc của app: tiếng động giả lời đều dài từ 1,8 giây và dưới 0,15, trừ một tiếng cười 0,41; khúc nói thật dài thấp nhất 0,20, khúc nói ngắn thì có khi chỉ 0,03."""
    if not any(n >= .5 or h >= .45 for n, h, _ in diem): return [False]*len(diem)      # cả video không chỗ nào rõ là tiếng người
    return [max(n, .5*h) >= (.18 if dai >= 1.8 else .03) for n, h, dai in diem]


def _thua_chu(chu, giay):
    """Quá ít chữ so với độ dài: "Oh, oh, oh" kéo bốn giây. Chỉ hỏi tới khi khúc đó không rõ là tiếng người."""
    n = sum(c.isalnum() for c in chu); return giay >= 2 and n < giay*(1.5 if re.search(r'[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7a3]', chu) else 3.5)


def _nghe_ra_nguoi(goc):
    """Hàm chấm một khúc 16 kHz: (giống tiếng nói, giống tiếng hát), mỗi số 0 tới 1. None khi chưa tải bộ nhận loại tiếng (CED)."""
    import sherpa_onnx as so
    D = os.path.join(goc, 'mo_hinh', 'loai'); f = [os.path.join(D, t) for t in ('model.int8.onnx', 'class_labels_indices.csv')]
    if not all(map(os.path.isfile, f)): return None
    may = so.AudioTagging(so.AudioTaggingConfig(model=so.AudioTaggingModelConfig(ced=f[0], num_threads=LUONG), labels=f[1], top_k=60))
    def cham(x):
        x = x[:160000]; x = x*min(30., .1/(float(np.sqrt((x**2).mean())) if len(x) else 1.) if x.any() else 1.); s = may.create_stream(); s.accept_waveform(16000, np.pad(x, (0, max(0, 16000-len(x)))).astype(np.float32)); ds = [(e.name, e.prob) for e in may.compute(s)]; return [max([p for t, p in ds if k.search(t) and 'synthesizer' not in t] or [0.]) for k in (NOI, HAT)]
    return lambda x: tuple(max(k) for k in zip(*(cham(x[i:i+160000]) for i in range(0, max(1, len(x)-8000), 160000))))


def _do_giong(so, c, x):
    """Các khúc có người nói: [(mẫu đầu, tiếng)]."""
    vad = so.VoiceActivityDetector(c, buffer_size_in_seconds=60); N = c.silero_vad.window_size; doan = []
    def lay():
        while not vad.empty(): doan.append((vad.front.start, np.array(vad.front.samples, np.float32))); vad.pop()
    for i in range(0, len(x)-N+1, N): vad.accept_waveform(x[i:i+N]); lay()
    vad.flush(); lay(); return doan


def _siet(a, b, chat):
    """Nhạc nền làm bộ dò thường mở sớm, đóng muộn: siết hai đầu câu về chỗ bộ dò khắt khe thấy có giọng, chỉ khi lệch rõ."""
    t = [(d, h) for d, h in chat if h > a+.05 and d < b-.05]
    if not t: return a, b
    d, h = t[0][0], t[-1][1]
    if d-a > .6 and b-d > .4: a = d-.08
    if b-h > 1.1 and h-a > .4: b = h+.3
    return a, b


NGUONG_TRON = 3.      # giọng to gấp mấy lần nhạc (theo năng lượng) thì chữ nghe thẳng bản gốc; thấp hơn thì nghe bản đã lọc nhạc


def nghe(goc, vao, ra, tieng='', tep_goc=''):
    import sherpa_onnx as so
    a, hz = doc_wav(vao); x = np.ascontiguousarray(doi_hz(a.mean(1), hz, 16000)).astype(np.float32); M = os.path.join(goc, 'mo_hinh'); W = os.path.join(M, 'whisper')
    c = so.VadModelConfig(); c.silero_vad.model = os.path.join(M, 'silero_vad.onnx'); c.silero_vad.threshold = .5; c.silero_vad.min_silence_duration = .35; c.silero_vad.min_speech_duration = .2; c.silero_vad.max_speech_duration = 20; c.sample_rate = 16000
    tieng = '' if tieng == '-' else tieng; g = None
    if tep_goc: b, hz2 = doc_wav(tep_goc); g = doi_hz(b.mean(1), hz2, 16000).astype(np.float32); g = np.pad(g, (0, max(0, len(x)-len(g))))[:len(x)]
    co_nen = not tep_goc or os.path.abspath(tep_goc) == os.path.abspath(vao)
    if co_nen and os.path.isfile(os.path.join(M, 'tach', 'vocals.fp16.onnx')): g = x; x = _tach_nghe(goc, a, hz); x = np.pad(x, (0, max(0, len(g)-len(x))))[:len(g)]; co_nen = False
    doan = _do_giong(so, c, x); chat = []
    doan = _noi_doan(x, doan, co_nen=co_nen)
    # Chó sủa, ếch kêu, tiếng rô bốt hay lọt qua bộ dò giọng, rồi Whisper đoán thành "Whoa", "Mmm". Khúc nào không có vẻ gì là tiếng người thì khỏi nghe.
    ra_nguoi = _nghe_ra_nguoi(goc); ngo = set()
    if ra_nguoi:
        diem = [(*ra_nguoi(x[max(0, d-1600):d+len(s)+1600]), len(s)/16000) for d, s in doan]; ngo = {d for (d, _), (n, h, _) in zip(doan, diem) if max(n, h) < .5}; doan = [q for q, co in zip(doan, _la_loi(diem)) if co]
    if not doan:
        return ghi_json(ra, {'tieng': None, 'cau': []})
    def doan_nghe(d, s, khac=False):
        # Giờ giấc lấy ở giọng đã tách; chữ thì nghe bản gốc, vì tách hay làm mất tiếng nhỏ cuối câu. Nhạc không nhỏ hơn hẳn giọng thì nghe bản đã tách.
        sau = min((k for k, _ in doan if k >= d+len(s)), default=len(x)); a, b = max(0, d-1600), min(len(x), d+len(s)+6400, max(d+len(s), sau-800)); v = x[a:b]
        if g is None: return v
        n = g[a:b]-v; ti = float((v*v).mean())/max(1e-12, float((n*n).mean()))
        if khac: return v if ti > NGUONG_TRON else g[a:b]
        return g[a:b] if ti > NGUONG_TRON else v
    may = {}
    def nhan(s, t, khac=False):
        if t not in may: bao(buoc='nap'); may.clear(); may[t] = so.OfflineRecognizer.from_whisper(*(os.path.join(W, f) for f in ('turbo-encoder.int8.onnx', 'turbo-decoder.int8.onnx', 'turbo-tokens.txt')), language=t, num_threads=LUONG, enable_segment_timestamps=True)
        st = may[t].create_stream(); st.set_option('max_tokens_per_second', '12')  # mặc định 6 quá ít cho tiếng Việt, tiếng Nhật: câu nói nhanh bị cụt đuôi
        st.accept_waveform(16000, np.concatenate([doan_nghe(*s, khac), np.zeros(4800, np.float32)])); may[t].decode_stream(st); return st.result
    kq = []
    for i, (d, s) in enumerate(doan): kq.append(nhan((d, s), tieng)); bao(phan=(i+1)/len(doan)*.95)
    dem = {}; co_viet = os.path.isfile(os.path.join(M, 'viet', 'encoder.onnx'))
    for (_, s), r in zip(doan, kq): dem[r.lang or tieng] = dem.get(r.lang or tieng, 0)+len(s)*(1 if len(s) > 24000 else .3)
    chinh = tieng or max(dem, key=dem.get)
    # Câu quá ngắn hay bị nhận nhầm tiếng: nghe lại bằng tiếng chính của video.
    for i, (d, s) in enumerate(doan):
        if not tieng and kq[i].lang != chinh and len(s) < 16000*2.5: kq[i] = nhan((d, s), chinh)
    for i, (d, s) in enumerate(doan):      # câu bịa: nghe thử bản kia, vẫn vậy thì bỏ ở dưới
        if g is not None and _bia(kq[i].text): kq[i] = nhan((d, s), chinh, True)
    chu_viet = {}
    if co_viet and any((r.lang or chinh) == 'vi' for r in kq):
        may.clear(); V = os.path.join(M, 'viet'); z = so.OfflineRecognizer.from_transducer(*(os.path.join(V, f) for f in ('encoder.onnx', 'decoder.onnx', 'joiner.onnx', 'tokens.txt')), num_threads=LUONG)
        for i, (d, s) in enumerate(doan):
            if (kq[i].lang or chinh) != 'vi': continue
            st = z.create_stream(); st.accept_waveform(16000, np.concatenate([np.zeros(1600, np.float32), doan_nghe(d, s), np.zeros(4800, np.float32)])); z.decode_stream(st); r = st.result
            tu = []
            for t, p in zip(r.tokens, r.ys_log_probs):
                if t[:1] in ' \u2581' or not tu: tu.append([t.strip(' \u2581'), p])
                else: tu[-1][0] += t; tu[-1][1] = min(tu[-1][1], p)
            chu_viet[i] = [w for w, _ in tu if w], [p for w, p in tu if w]
    if co_nen:
        c.silero_vad.threshold = .8; c.silero_vad.min_silence_duration = .12; c.silero_vad.min_speech_duration = .1
        chat = [(d/16000, (d+len(s))/16000) for d, s in _do_giong(so, c, x)]; ho = [(p[1], q[0]) for p, q in zip(chat, chat[1:])]
    def _che(m):
        y = _che_cau(x, m[1], m[2], m[0], viet=chinh == 'vi', chac=ho if co_nen else ())
        if co_nen or len(y) < 2: return y      # còn nhạc thì cao độ không chắc: cứ chẻ, Claude nhìn hình rồi gán người
        h = [cao_do(x[int(a*16000):int(b*16000)]) for _, a, b in y]; return y if any(p and q and max(p, q) > 1.25*min(p, q) for p, q in zip(h, h[1:])) else [m]
    cau, bo = [], []
    for i, ((d, s), r) in enumerate(zip(doan, kq)):
        t0, het = d/16000, (d+len(s))/16000; khuc = list(zip(r.segment_texts, r.segment_timestamps, r.segment_durations)) if len(s) > 16000*6 and len(r.segment_texts) > 1 else [(r.text, 0, len(s)/16000)]
        khuc = [m for chu, tu, dai in khuc for m in [(_gon_chu(chu), t0+max(0., float(tu)-.1), min(het, t0+float(tu)+float(dai)))]]
        if i in chu_viet and not chu_viet[i][0] and len(s) < 16000*1.5: bo += [m[0][:400] for m in khuc if m[0]]; continue      # tiếng ngắn mà bộ tiếng Việt không nghe ra chữ nào: chó sủa, tiếng động bị Whisper đoán thành lời
        if i in chu_viet and len(chu_viet[i][0]) > 1:
            toan = ' '.join(w for w, _ in _tron_viet(' '.join(m[0] for m in khuc if not _bia(m[0])), chu_viet[i][0]))
            if len(khuc) < 2: khuc = [(toan, t0, het)]
            else:      # Whisper chia đoạn theo giờ: chia chữ mới theo đúng tỉ lệ số từ ở chỗ hết đoạn
                n = np.cumsum([len(m[0].split()) for m in khuc]); w = toan.split(); moc = [0]+[int(round(k/n[-1]*len(w))) for k in n]; khuc = [(' '.join(w[p:q]), m[1], m[2]) for p, q, m in zip(moc, moc[1:], khuc)]
        for chu, a0, b0 in [y for m in khuc for y in _che(m)]:
            if co_nen: a0, b0 = _siet(a0, b0, chat)
            if _bia(chu): bo.append(chu[:400]); continue
            if not chu or b0-a0 < .15 or not any(k.isalnum() for k in chu): continue
            if d in ngo and _thua_chu(chu, b0-a0): bo.append(chu[:400]); continue
            cau.append(dict(tu=round(a0, 2), den=round(b0, 2), chu=chu[:400], tieng=r.lang or chinh, cao=cao_do(x[int(a0*16000):int(b0*16000)])))
    ghi_json(ra, {'tieng': chinh, 'cau': cau, 'bo': bo})


def che(goc, vao, viec, ra):
    """Claude đã chẻ chữ của một dòng thành nhiều câu: tìm giờ cho từng câu. viec: [{tu, den, ds: [chữ]}]."""
    a, hz = doc_wav(vao); x = doi_hz(a.mean(1), hz, 16000).astype(np.float32); kq = []
    with open(viec, encoding='utf-8') as f: ds = json.load(f)
    for v in ds:
        y = _che_cau(x, v['tu'], min(v['den'], len(x)/16000), '', san=v['ds'])
        kq.append([dict(tu=round(p, 2), den=round(q, 2), cao=cao_do(x[int(p*16000):int(q*16000)])) for _, p, q in y] if len(y) == len(v['ds']) else None)
    ghi_json(ra, kq)


# ---------------------------------------------------------------- đọc lời
def _gon(x, hz):
    """Bỏ khoảng lặng hai đầu, chừa một chút cho êm."""
    o = np.abs(x) > max(.004, float(np.abs(x).max())*.02); i = np.flatnonzero(o)
    return x if not len(i) else x[max(0, i[0]-int(.02*hz)):i[-1]+int(.06*hz)]


def doc(goc, viec):
    import sherpa_onnx as so
    D = os.path.join(goc, 'mo_hinh', 'supertonic'); m = so.OfflineTtsSupertonicModelConfig(*(os.path.join(D, f) for f in ('duration_predictor.int8.onnx', 'text_encoder.int8.onnx', 'vector_estimator.int8.onnx', 'vocoder.int8.onnx', 'tts.json', 'unicode_indexer.bin', 'voice.bin')))
    t = so.OfflineTts(so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(supertonic=m, num_threads=LUONG))); hz = t.sample_rate
    with open(viec, encoding='utf-8') as f: ds = json.load(f)
    ra = []
    for i, v in enumerate(ds):
        def ra_tieng(toc):
            g = so.GenerationConfig(); g.sid = int(v.get('giong', 0)) % t.num_speakers; g.num_steps = 8; g.speed = toc; g.extra = {'lang': v['tieng']}
            return _gon(np.array(t.generate(v['chu'], g).samples, np.float32), hz)
        x = ra_tieng(1.); dai = v.get('dai'); toc = 1.
        if dai and len(x)/hz > dai*1.03: toc = min(1.45, len(x)/hz/dai); x = ra_tieng(toc)      # quá chỗ thì đọc nhanh hơn, không quá 1,45 lần
        x = x/max(1e-6, float(np.abs(x).max()))*.8; ghi_wav(v['ra'], doi_hz(x, hz, 48000), 48000); ra.append(dict(dai=round(len(x)/hz, 3), toc=round(toc, 2))); bao(phan=(i+1)/len(ds))
    bao(xong=ra)


if __name__ == '__main__':
    for s in (sys.stdout, sys.stderr):
        try: s.reconfigure(encoding='utf-8')
        except Exception: pass
    goc, viec, *con = sys.argv[1:]; sys.path.insert(0, os.path.join(goc, 'goi'))
    {'tach': tach, 'nghe': nghe, 'che': che, 'doc': doc}[viec](goc, *con)
