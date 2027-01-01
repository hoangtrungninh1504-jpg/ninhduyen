"""Ghép phim: khung hình đã vẽ + tiếng động app dựng + nhạc -> một mp4, rồi đo.
    python ghep.py tieng  <thư mục ra>                      -> tieng_dong.wav (app trộn 7 chương)
    python ghep.py tron   <nhac.wav> <thư mục ra>           -> tieng.wav (-16 LUFS, đỉnh dưới -1,5 dBTP)
    python ghep.py phim   <thư mục khung> <thư mục ra> <tệp mp4> <cao ra> [crf]
    python ghep.py do     <tệp mp4>                          -> số đo: dài, LUFS, đỉnh, khung đen, khung đứng, chớp"""
import json, os, shutil, subprocess, sys
import numpy as np
G = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); APP = os.path.join(G, '../phim3d/app'); HZ = 48000
DAI = [json.load(open(f'{G}/chuong_{i}/viec.json'))['dai'] for i in range(1, 8)]

# đoạn biển (44-72) bị quầng nắng làm bạc màu: kéo tương phản, độ rực vào êm sau chỗ quét màu và nhả ra trước chỗ quét sau
_K = 'clip((t-44.6)/.6,0,1)*clip((71.4-t)/.6,0,1)'
MAU = f"eq=eval=frame:contrast='1+.10*{_K}':brightness='-.05*{_K}':saturation='1+.16*{_K}':gamma='1-.14*{_K}'"


def ff(*a, **k):
    r = subprocess.run(['ffmpeg', '-y', '-nostdin', '-hide_banner', *a], capture_output=True, text=not k.get('tho')); 
    if r.returncode: raise SystemExit(str(r.stderr)[-1500:])
    return r


def doc(t):
    r = ff('-loglevel', 'error', '-i', t, '-f', 'f32le', '-ac', '2', '-ar', str(HZ), '-', tho=True); return np.frombuffer(r.stdout, '<f4').reshape(-1, 2).copy()


def do_to(t):
    r = ff('-i', t, '-vn', '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-').stderr; return json.loads(r[r.rindex('{'):r.rindex('}')+1])


def tieng(ra):
    os.makedirs(ra, exist_ok=True); ds = []
    for i, d in enumerate(DAI, 1):
        m = json.load(open(f'{G}/chuong_{i}/chuong.json')); k = f'{G}/chuong_{i}/ke_hoach.json'; kh = json.load(open(k)); kh['lop'] = [l for l in kh['lop'] if l.get('ten') != 'tinh_tang']; json.dump(kh, open(k, 'w'))      # chuông đã có trong nhạc
        ds.append(dict(thu_muc=f'{G}/chuong_{i}', khung=d*24, cat=not m['vao']))
    v = os.path.join(ra, 'tieng.json'); json.dump(dict(chuong=ds, goc=G), open(v, 'w')); r = subprocess.run([sys.executable, f'{APP}/chay_canh.py', 'tieng', v, f'{ra}/tieng_dong.m4a'], capture_output=True, text=True)
    print(r.stdout[-800:], r.stderr[-800:] if r.returncode else ''); ff('-i', f'{ra}/tieng_dong.m4a', '-ar', str(HZ), f'{ra}/tieng_dong.wav')


def tron(nhac, ra):
    a, b = doc(nhac), doc(f'{ra}/tieng_dong.wav'); n = sum(DAI)*HZ; cat = lambda x: np.pad(x, ((0, max(0, n-len(x))), (0, 0)))[:n]; a, b = cat(a), cat(b)
    # tiếng động nổi lên trên nhạc: nhạc lùi tối đa 3 dB khi tiếng động to, vào nhanh ra chậm
    k = 480; e = np.sqrt(np.mean(b[:n//k*k].reshape(-1, k*2)**2, 1)); m = np.zeros(len(e)); x = 0.
    for i, v in enumerate(e): x = v if v > x else x*.965+v*.035; m[i] = x
    nho = 10**(-3*np.clip((m-.03)/.12, 0, 1)/20); nho = np.interp(np.arange(n), np.arange(len(nho))*k+k/2, nho)[:, None]; y = a*nho+b*float(os.environ.get('TO_TIENG', '.8'))
    w = os.path.join(ra, 'tho.wav'); subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', str(HZ), '-ac', '2', '-i', '-', '-c:a', 'pcm_f32le', w], input=y.astype('<f4').tobytes(), check=True)
    d = do_to(w); g = -16-float(d['input_i']); ff('-i', w, '-af', f'volume={g:.2f}dB,aresample=192000,alimiter=limit=.8:attack=3:release=60:level=disabled,aresample={HZ}', '-c:a', 'pcm_s16le', f'{ra}/tieng.wav'); os.remove(w); d = do_to(f'{ra}/tieng.wav'); print('LUFS', d['input_i'], 'đỉnh', d['input_tp'], 'LRA', d['input_lra'])


def phim(khung, ra, tep, cao, crf='19'):
    ds = []
    for i, d in enumerate(DAI, 1):
        t = [f'{khung}/c{i}/f_{k:05d}.jpg' for k in range(d*24)]; thieu = [x for x in t if not os.path.exists(x)]
        if thieu: raise SystemExit(f'chương {i} thiếu {len(thieu)} khung, đầu tiên {thieu[0]}')
        ds += t
    l = os.path.join(ra, 'noi'); shutil.rmtree(l, ignore_errors=True); os.makedirs(l)      # một dãy số liền nhau: danh sách concat làm tròn giờ từng ảnh nên có khung bị lặp, khung bị bỏ
    for i, x in enumerate(ds): os.symlink(os.path.abspath(x), f'{l}/k_{i:05d}.jpg')
    ff('-loglevel', 'error', '-framerate', '24', '-i', f'{l}/k_%05d.jpg', '-i', f'{ra}/tieng.wav', '-vf', f'scale=-2:{cao}:flags=lanczos:in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p,setparams=range=tv,{MAU}', '-c:v', 'libx264', '-preset', 'medium', '-crf', crf, '-maxrate', '8M', '-bufsize', '16M', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-c:a', 'aac', '-b:a', '192k', '-t', str(sum(DAI)), '-movflags', '+faststart', tep); print(tep, round(os.path.getsize(tep)/1e6, 1), 'MB')


def do(tep):
    print(subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-show_entries', 'stream=codec_name,width,height,nb_read_packets,duration', '-of', 'csv=p=0', tep], capture_output=True, text=True).stdout.strip()); d = do_to(tep); print('LUFS', d['input_i'], 'đỉnh thật', d['input_tp'], 'dBTP')
    r = ff('-loglevel', 'error', '-i', tep, '-an', '-vf', 'scale=64:36,format=gray', '-f', 'rawvideo', '-', tho=True).stdout; F = np.frombuffer(r, 'u1').reshape(-1, 36, 64).astype(float); s = F.mean((1, 2)); h = np.abs(np.diff(F, axis=0)).mean((1, 2)); gi = lambda k: f'{k/24:.2f}'
    print('tối dưới 12:', [gi(k) for k in np.nonzero(s < 12)[0]][:12]); d1 = np.diff(s); ch = [k for k in range(1, len(d1)) if abs(d1[k]) > 20 and abs(d1[k-1]) > 20 and d1[k]*d1[k-1] < 0]; print('chớp một khung:', [gi(k) for k in ch]); dao = [k for k in range(len(d1)) if abs(d1[k]) > 20]
    print('quá 3 lần nhảy sáng trong 1 giây:', sorted({gi(a) for a, b in zip(dao, dao[3:]) if b-a < 24})); lap = np.nonzero(h < .02)[0]; print('khung đứng y hệt:', len(lap), [gi(k) for k in lap[:10]])


if __name__ == '__main__': dict(tieng=tieng, tron=tron, phim=phim, do=do)[sys.argv[1]](*sys.argv[2:])
