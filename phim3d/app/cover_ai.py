"""Phần nặng của Cover: nghe lời, tách giọng khỏi nhạc, đọc lời nhiều thứ tiếng, bắt chuyển động người.

    python cover_ai.py <thư mục công cụ> tach <tieng.wav> <giong.wav> <nhac.wav>
    python cover_ai.py <thư mục công cụ> nghe <giong.wav> <ra.json> [mã tiếng hoặc -] [tieng.wav gốc]
    python cover_ai.py <thư mục công cụ> doc  <viec.json>          viec = [{chu, tieng, giong, dai, ra}]
    python cover_ai.py <thư mục công cụ> bat  <ffmpeg> <xem.mp4> <thư mục ra> [từ giây] [đến giây] [nhịp mỗi phút] [giây của phách đầu]   ra nguoi_1.dongtac.json... theo DONG_TAC.md

Mọi thứ chạy trên máy này, bằng bộ xử lý, không gọi mạng.
"""
import json, math, os, sys, types, wave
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


def _noi_doan(x, doan, hz=16000):
    """Giọng đã tách khỏi nhạc hay bị bộ dò cắt sớm ở chỗ ngắt nhẹ. Nới mỗi đoạn theo độ to: còn tiếng cách chưa tới 0,45 giây thì vẫn là câu đó."""
    if not doan: return []
    o = hz//20; n = len(x)//o; to = np.sqrt((x[:n*o].reshape(n, o)**2).mean(1)); co = to > max(.004, float(np.percentile(to, 98))*.08); ra = []
    for d, s in doan:
        a, b = d//o, min(n, -(-(d+len(s))//o)); gioi = (b-a)+int(6*hz/o)
        while b < n and b-a < min(gioi, 22*hz//o) and co[b:b+9].any(): b += int(np.flatnonzero(co[b:b+9])[0])+1
        while a > 0 and co[max(0, a-3):a].any(): a -= 1
        if ra and a <= ra[-1][1]+2 and b-ra[-1][0] < 20*hz//o: ra[-1][1] = max(ra[-1][1], b)
        else: ra.append([max(a, ra[-1][1]) if ra else a, b])
    return [(a*o, x[a*o:b*o]) for a, b in ra if b > a]


def nghe(goc, vao, ra, tieng='', tep_goc=''):
    import sherpa_onnx as so
    a, hz = doc_wav(vao); x = np.ascontiguousarray(doi_hz(a.mean(1), hz, 16000)).astype(np.float32); M = os.path.join(goc, 'mo_hinh'); W = os.path.join(M, 'whisper')
    c = so.VadModelConfig(); c.silero_vad.model = os.path.join(M, 'silero_vad.onnx'); c.silero_vad.threshold = .5; c.silero_vad.min_silence_duration = .35; c.silero_vad.min_speech_duration = .2; c.silero_vad.max_speech_duration = 20; c.sample_rate = 16000
    tieng = '' if tieng == '-' else tieng; g = None
    if tep_goc: b, hz2 = doc_wav(tep_goc); g = doi_hz(b.mean(1), hz2, 16000).astype(np.float32); g = np.pad(g, (0, max(0, len(x)-len(g))))[:len(x)]
    vad = so.VoiceActivityDetector(c, buffer_size_in_seconds=60); N = c.silero_vad.window_size; doan = []
    def lay():
        while not vad.empty(): doan.append((vad.front.start, np.array(vad.front.samples, np.float32))); vad.pop()
    for i in range(0, len(x)-N+1, N): vad.accept_waveform(x[i:i+N]); lay()
    vad.flush(); lay()
    doan = _noi_doan(x, doan)
    if not doan:
        return ghi_json(ra, {'tieng': None, 'cau': []})
    def doan_nghe(d, s):
        # Giờ giấc lấy ở giọng đã tách; chữ thì nghe bản gốc, vì tách hay làm mất tiếng nhỏ cuối câu. Nhạc to hơn giọng nhiều thì mới nghe bản đã tách.
        a, b = max(0, d-1600), min(len(x), d+len(s)+6400); v = x[a:b]
        if g is None: return v
        n = g[a:b]-v; return g[a:b] if float((v*v).mean()) > .25*float((n*n).mean()) else v
    may = {}
    def nhan(s, t):
        if t not in may: bao(buoc='nap'); may[t] = so.OfflineRecognizer.from_whisper(*(os.path.join(W, f) for f in ('turbo-encoder.int8.onnx', 'turbo-decoder.int8.onnx', 'turbo-tokens.txt')), language=t, num_threads=LUONG, enable_segment_timestamps=True)
        st = may[t].create_stream(); st.accept_waveform(16000, np.concatenate([doan_nghe(*s), np.zeros(4800, np.float32)])); may[t].decode_stream(st); return st.result
    kq = []
    for i, (d, s) in enumerate(doan): kq.append(nhan((d, s), tieng)); bao(phan=(i+1)/len(doan)*.95)
    dem = {}
    for (_, s), r in zip(doan, kq): dem[r.lang or tieng] = dem.get(r.lang or tieng, 0)+len(s)*(1 if len(s) > 24000 else .3)
    chinh = tieng or max(dem, key=dem.get)
    # Câu quá ngắn hay bị nhận nhầm tiếng: nghe lại bằng tiếng chính của video.
    for i, (d, s) in enumerate(doan):
        if not tieng and kq[i].lang != chinh and len(s) < 16000*2.5: kq[i] = nhan((d, s), chinh)
    cau = []
    for (d, s), r in zip(doan, kq):
        t0, het = d/16000, (d+len(s))/16000; khuc = list(zip(r.segment_texts, r.segment_timestamps, r.segment_durations)) if len(s) > 16000*6 and len(r.segment_texts) > 1 else [(r.text, 0, len(s)/16000)]
        for chu, tu, dai in khuc:
            chu = ' '.join(str(chu).split()).strip(); a0, b0 = t0+max(0., float(tu)-.1), min(het, t0+float(tu)+float(dai))
            if not chu or b0-a0 < .15 or not any(k.isalnum() for k in chu): continue
            cau.append(dict(tu=round(a0, 2), den=round(b0, 2), chu=chu[:400], tieng=r.lang or chinh, cao=cao_do(x[int(a0*16000):int(b0*16000)])))
    ghi_json(ra, {'tieng': chinh, 'cau': cau})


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


# ---------------------------------------------------------------- bắt chuyển động
def _mediapipe():
    # Chỉ dùng phần nhận dạng: các gói dưới đây chỉ phục vụ vẽ minh họa và thu âm nên không cần tải.
    for t in ('matplotlib', 'matplotlib.pyplot', 'sounddevice', 'cv2', 'flatbuffers', 'absl', 'absl.logging'):
        if t not in sys.modules: sys.modules[t] = types.ModuleType(t)
    sys.modules['matplotlib'].pyplot = sys.modules['matplotlib.pyplot']; sys.modules['absl'].logging = sys.modules['absl.logging']
    import mediapipe as mp
    if mp.__version__ != '0.10.32': raise SystemExit('Sai bản MediaPipe. Các bản mới gửi thống kê ra mạng nên app chỉ chạy đúng bản 0.10.32.')
    from mediapipe.tasks.python import BaseOptions, vision
    return mp, BaseOptions, vision


def lam_muot(P, tin, fps=24, cham=1.2, nhanh=.25):
    """Lọc One Euro chạy xuôi rồi ngược để không trễ. P: (khung, khớp, 3); tin: (khung, khớp). Đứng yên thì lọc mạnh, vung nhanh thì lọc nhẹ."""
    def mot(P, tin):
        ra, v = P.copy(), np.zeros_like(P[0]); al = lambda fc: 1/(1+fps/(2*math.pi*fc))
        for i in range(1, len(P)):
            v += al(1.)*((P[i]-ra[i-1])*fps-v); fc = cham+nhanh*np.linalg.norm(v, axis=-1, keepdims=True)*10; ra[i] = ra[i-1]+al(fc)*np.clip(tin[i][:, None], .15, 1)*(P[i]-ra[i-1])
        return ra
    if len(P) < 3: return P
    return (mot(P, tin)+mot(P[::-1], tin[::-1])[::-1])/2


def bat(goc, ffmpeg, tep, ra, tu=0, den=0, nhip=0, phach=0):
    from cover_do import FPS, doc_khung
    mp, Goc, V = _mediapipe(); M = os.path.join(goc, 'mo_hinh'); tu, den = float(tu), float(den) or 1e9
    rong, cao = 640, 360                                            # đọc cỡ thật từ ffmpeg
    import re, subprocess
    chu = subprocess.run([ffmpeg, '-hide_banner', '-nostdin', '-protocol_whitelist', 'file', '-i', tep], capture_output=True, stdin=subprocess.DEVNULL).stderr.decode('utf-8', 'replace'); m = re.search(r'Video:.*?\b(\d{2,5})x(\d{2,5})\b', chu)
    if m: k = 640/max(int(m[1]), int(m[2])); rong, cao = max(2, round(int(m[1])*k)), max(2, round(int(m[2])*k))
    md, luc = V.RunningMode, lambda i: int(i*1000/FPS); g = lambda t: Goc(model_asset_path=os.path.join(M, t))
    nguoi, khung = [], []; NHO = 12                                 # mất dấu quá nửa giây thì coi là người khác
    with V.PoseLandmarker.create_from_options(V.PoseLandmarkerOptions(base_options=g('pose_landmarker_heavy.task'), running_mode=md.VIDEO, num_poses=3)) as th, \
         V.HandLandmarker.create_from_options(V.HandLandmarkerOptions(base_options=g('hand_landmarker.task'), running_mode=md.VIDEO, num_hands=4)) as ta, \
         V.FaceLandmarker.create_from_options(V.FaceLandmarkerOptions(base_options=g('face_landmarker.task'), running_mode=md.VIDEO, num_faces=3, output_face_blendshapes=True)) as ma:
        for i, k in enumerate(doc_khung(ffmpeg, tep, rong, cao, 'rgb24')):
            if i < round(tu*FPS): continue
            if i >= den*FPS: break
            im = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(k)); t = luc(i); r, h, f = th.detect_for_video(im, t), ta.detect_for_video(im, t), ma.detect_for_video(im, t); dung = set()
            for hinh, the in zip(r.pose_landmarks, r.pose_world_landmarks):
                H = np.array([(p.x, p.y, p.z, p.visibility or 0) for p in hinh], np.float32); T = np.array([(p.x, p.y, p.z) for p in the], np.float32); tam = H[[11, 12, 23, 24], :2].mean(0)
                gan = [(float(np.abs(n['tam']-tam).sum()), j) for j, n in enumerate(nguoi) if j not in dung and i-n['cuoi'] <= NHO]; gan = min(gan, default=(9, -1))
                if gan[0] > .25: nguoi.append(dict(id=len(nguoi)+1, khung={}, tam=tam, cuoi=i)); j = len(nguoi)-1
                else: j = gan[1]
                dung.add(j); n = nguoi[j]; n['tam'], n['cuoi'] = tam, i; n['khung'][i] = (T, H)
            khung.append(dict(k=i, tay=[dict(ben=b[0].category_name, diem=[[round(p.x, 4), round(p.y, 4), round(p.z, 4)] for p in d]) for d, b in zip(h.hand_landmarks, h.handedness)],
                              mat=[dict(tam=[round(d[1].x, 4), round(d[1].y, 4)], net={c.category_name: round(c.score, 3) for c in b if c.score > .05}) for d, b in zip(f.face_landmarks, f.face_blendshapes)]))
            if len(khung) % 12 == 0: bao(khung=len(khung))
    kq = []; os.makedirs(ra, exist_ok=True)
    for t in os.listdir(ra):
        if t.endswith('.dongtac.json'): os.remove(os.path.join(ra, t))
    for n in sorted(nguoi, key=lambda n: -len(n['khung'])):
        ks = sorted(n['khung'])
        if len(ks) < 12 or len(kq) == 6: continue
        a, b = ks[0], min(ks[-1], ks[0]+7199); ks = [k for k in ks if k <= b]; T, tin0 = np.stack([n['khung'][k][0] for k in ks]), np.stack([n['khung'][k][1][:, 3] for k in ks]); q = np.arange(a, b+1)
        # Khung bị hụt thì nối thẳng giữa hai khung có thật, độ tin bằng 0 để bên dùng biết là đoán.
        noi = lambda X: np.stack([np.interp(q, ks, X[:, i].astype(np.float64)) for i in range(X.shape[1])], 1); T2 = noi(T.reshape(len(ks), -1)).reshape(-1, 33, 3).astype(np.float32); tin = noi(tin0)*np.isin(q, ks)[:, None]
        T2 = lam_muot(T2, tin); ten = f'nguoi_{len(kq)+1}.dongtac.json'
        d = dict(loai='ntv_dong_tac', phien_ban=1, ten=f'Người {len(kq)+1}', fps=FPS, he_truc='anh', khop=[[[round(float(v), 4) for v in p]+[round(float(min(1, max(0, c))), 3)] for p, c in zip(F, S)] for F, S in zip(T2, tin)], lap=False, guong=False, nguon='bắt từ video')
        if float(nhip): d['bpm'] = float(nhip); T0 = 60/float(nhip); d['nhip_dau'] = round((float(phach)-a/FPS) % T0, 3)
        with open(os.path.join(ra, ten), 'w', encoding='utf-8') as f: json.dump(d, f, ensure_ascii=False)
        kq.append(dict(tep=ten, tu=round(a/FPS, 3), den=round((b+1)/FPS, 3), khung=len(q), tin=round(float(tin.mean()), 2)))
    with open(os.path.join(ra, 'tay_mat.json'), 'w', encoding='utf-8') as f: json.dump(dict(fps=FPS, nguoi=kq, khung=khung), f, ensure_ascii=False)
    bao(xong=dict(nguoi=kq, khung=len(khung)))


if __name__ == '__main__':
    for s in (sys.stdout, sys.stderr):
        try: s.reconfigure(encoding='utf-8')
        except Exception: pass
    goc, viec, *con = sys.argv[1:]; sys.path.insert(0, os.path.join(goc, 'goi'))
    {'tach': tach, 'nghe': nghe, 'doc': doc, 'bat': bat}[viec](goc, *con)
