"""Video thử cho nguon/cover_tieng.py: lời do giọng đọc máy, nhạc và tiếng động do am_thanh.py tự dựng, nên không dính bản quyền và biết trước đáp án.

    python cover_tieng_thu.py tao <thư mục> [tên bài ...]          -> <tên>.mp4 và <tên>.dap_an.json
    python cover_tieng_thu.py cham <dap_an.json> <tieng.json>      -> sai số, một dòng JSON
Cần giọng đọc của các thứ tiếng trong bài (python cover_tieng.py --tai_giong <mã>) và NTV_GIONG cho tiếng Việt."""
import json, os, re, subprocess, sys, tempfile, unicodedata
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import am_thanh as A, cover_tieng as C

HZ = 48000
# mỗi câu: (người, câu); mỗi tiếng động: (giây, tên trong am_thanh.CO_SAN)
BAI = {
    'viet': dict(ngon_ngu='vi', nguoi=('nu', 'nam'), nhac=dict(khong_khi='vui', nhip=120), dong=[(1.0, 'coi_xe'), (12.6, 'tieng_no'), (24.0, 'cho_sua')], loi=[
        (0, 'Chào anh, hôm nay trời đẹp quá!'), (1, 'Ừ, mình cùng ra bờ sông chơi nhé.'), (0, 'Em có mang theo bánh mì và nước cam đây.'), (1, 'Tuyệt vời! Anh thì mang theo một con diều thật to.'),
        (0, 'Nhìn kìa, có con chó đang chạy về phía chúng ta.'), (1, 'Đừng sợ, nó chỉ muốn làm quen thôi.')]),
    'anh': dict(ngon_ngu='en', nguoi=('nu', 'nam'), nhac=dict(khong_khi='phieu_luu', nhip=132), dong=[(1.0, 'go_cua'), (13.5, 'kinh_vo'), (26.0, 'vo_tay')], loi=[
        (0, 'Good morning, did you hear that strange noise last night?'), (1, 'Yes, I think it came from the old house on the hill.'), (0, 'We should go and find out what happened there.'),
        (1, 'All right, but bring a flashlight and stay close to me.'), (0, 'Look, the door is already open.'), (1, 'Then somebody must be waiting for us inside.')]),
    'ba_nguoi': dict(ngon_ngu='vi', nguoi=('nu', 'khong_lo', 'be'), nhac=None, dong=[], loi=[
        (0, 'Các con ơi, đến giờ ăn cơm rồi.'), (2, 'Con muốn ăn trứng rán với cà chua.'), (1, 'Bố vừa nấu một nồi canh rất ngon.'), (0, 'Cả nhà ngồi vào bàn đi nào.'), (2, 'Con mời bố mẹ ăn cơm ạ.'), (1, 'Ngoan lắm, ăn xong bố đưa đi công viên.')]),
    'hai_tieng': dict(ngon_ngu='vi', nguoi=('nu', 'nam'), nhac=None, dong=[], loi=[(0, 'Chào bạn, bạn đến từ đâu vậy? Mình là người Việt Nam.'), (1, 'en:I come from a small town near the mountains.'), (0, 'Ồ hay quá, mình rất muốn đến đó một lần cho biết.'), (1, 'en:You are welcome to visit us next summer.')]),
    'tay_ban_nha': dict(ngon_ngu='es', nguoi=('nu', 'nam'), nhac=dict(khong_khi='le_hoi', nhip=118), dong=[], loi=[(0, 'Buenos días, hoy vamos a cocinar una sopa deliciosa.'), (1, 'Perfecto, yo voy a cortar las verduras.'), (0, 'No olvides la sal y un poco de aceite.')]),
    'phap': dict(ngon_ngu='fr', nguoi=('nu', 'nam'), nhac=dict(khong_khi='diu_dang', nhip=84), dong=[], loi=[(0, 'Bonjour, est-ce que vous avez du pain frais ce matin ?'), (1, 'Oui madame, il sort du four à l’instant.'), (0, 'Alors je voudrais deux baguettes, s’il vous plaît.')]),
    'duc': dict(ngon_ngu='de', nguoi=('nu', 'nam'), nhac=None, dong=[], loi=[(0, 'Guten Tag, wo finde ich bitte den Bahnhof?'), (1, 'Gehen Sie geradeaus und dann nach links.'), (0, 'Vielen Dank, das ist sehr freundlich von Ihnen.')]),
    'trung': dict(ngon_ngu='zh', nguoi=('nu', 'nam'), nhac=dict(khong_khi='vui', nhip=110), dong=[], loi=[(0, '今天的天气真好，我们去公园散步吧。'), (1, '好啊，我还想买一个冰淇淋。'), (0, '没问题，前面就有一家商店。')]),
    'nhat': dict(ngon_ngu='ja', nguoi=('nu', 'nam'), nhac=None, dong=[], loi=[(0, 'おはようございます。今日はとても寒いですね。'), (1, 'そうですね。温かいお茶を飲みましょう。'), (0, 'ありがとうございます。とても美味しいです。')]),
    'han': dict(ngon_ngu='ko', nguoi=('nu', 'nam'), nhac=None, dong=[], loi=[(0, '안녕하세요, 오늘 날씨가 정말 좋네요.'), (1, '네, 같이 공원에 산책하러 갈까요?'), (0, '좋아요, 커피도 한 잔 마시고 싶어요.')]),
    'chi_nhac': dict(ngon_ngu=None, nguoi=(), nhac=dict(khong_khi='ruot_duoi', nhip=150), dong=[(5.3, 'coi_tau'), (11.2, 'meo_keu'), (17.4, 'phanh_gap')], loi=[], dai=24),
    'im_lang': dict(ngon_ngu=None, nguoi=(), nhac=None, dong=[], loi=[], dai=4)}


def tao(d, ten):
    b = BAI[ten]; os.makedirs(d, exist_ok=True); loi, khuc, t = [], [], 2.4
    with tempfile.TemporaryDirectory() as tam:
        for i, (ng, chu) in enumerate(b['loi']):
            nn, _, c = chu.rpartition(':') if re.match(r'[a-z]{2}:', chu) else ('', '', chu); chu = c; w = os.path.join(tam, f'{i}.wav'); C.doc_cau(chu, nn or b['ngon_ngu'], w, None, b['nguoi'][ng]); x, _ = A.doc_wav(w); x = x[:, :1] if x.ndim > 1 else x[:, None]
            loi.append({'tu': round(t+.03, 3), 'den': round(t+len(x)/HZ-.07, 3), 'chu': chu, 'nguoi': ng}); khuc.append((t, x)); t += len(x)/HZ+(.55, .9, .7)[i % 3]
        dai = max(b.get('dai', 0), t+1, *[s+4 for s, _ in b['dong']]); n = int(dai*HZ); a = np.zeros((n, 2), np.float32)
        def dat(x, s, g): i = int(s*HZ); m = min(n-i, len(x)); a[i:i+m] += np.asarray(x[:m], np.float32)*g
        for s, x in khuc: dat(np.repeat(x, 2, 1), s, 1.)
        nhip = []
        if b['nhac']:
            ct = {'nhom': 'am_thanh', 'loai': 'nhac', 'gia_tri': {**b['nhac'], 'dai': float(min(60, dai-.5))}}; s = A.soan(ct); buoc = s['o']/{'diu_dang': 3}.get(b['nhac']['khong_khi'], 4)
            dat(A.tao(ct), .5, .38 if loi else .8); nhip = [round(.5+k*buoc, 3) for k in range(int(s['o']*s['so_o']/buoc)+1)]
        for s, m in b['dong']: dat(A.tao(m), s, .9)
        a *= min(1, .95/max(1e-6, float(np.abs(a).max()))); w = os.path.join(tam, 'tieng.wav'); A.ghi_wav(w, a, HZ)
        subprocess.run([C._ffmpeg(), '-y', '-loglevel', 'error', '-f', 'lavfi', '-i', f'testsrc2=s=320x180:r=12:d={dai:.3f}', '-i', w, '-c:v', 'libx264', '-preset', 'ultrafast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '128k', os.path.join(d, ten+'.mp4')], check=True)
    da = {'ten': ten, 'ngon_ngu': b['ngon_ngu'], 'dai': dai, 'loi': loi, 'bpm': b['nhac'] and round(60/buoc, 2), 'nhip': nhip, 'dong': b['dong']}
    with open(os.path.join(d, ten+'.dap_an.json'), 'w', encoding='utf-8') as f: json.dump(da, f, ensure_ascii=False, indent=1)
    return da


def _tu(s, chu_roi):
    s = unicodedata.normalize('NFC', s).lower().replace('’', "'"); return re.findall(r'\w', s) if chu_roi else re.findall(r"[\w']+", s)


def _khac(a, b):
    """Số chỗ phải sửa để biến b thành a."""
    d = list(range(len(b)+1))
    for i, x in enumerate(a, 1):
        t, d[0] = d[0], i
        for j, y in enumerate(b, 1): t, d[j] = d[j], min(d[j]+1, d[j-1]+1, t+(x != y))
    return d[-1]


def cham(da, tj):
    r = {'ten': da['ten'], 'ngon_ngu': f"{da['ngon_ngu']}>{tj['ngon_ngu']}"}; roi = da['ngon_ngu'] in ('zh', 'ja')
    a = [x for c in da['loi'] for x in _tu(c['chu'], roi)]; b = [x for c in tj['loi'] for x in _tu(c['chu'], roi)]
    if a: r['sai_chu_%'] = round(100*_khac(a, b)/len(a), 1)
    elif b: r['bia_chu'] = len(b)
    g = lambda x, y: max(0, min(x['den'], y['den'])-max(x['tu'], y['tu']))
    if da['loi'] and tj['loi']:
        cap = [(c, max(tj['loi'], key=lambda y: g(c, y))) for c in da['loi']]; cap = [(c, y) for c, y in cap if g(c, y) > 0]
        # mỗi câu đáp án có thể bị chia thành vài câu, nên so mép đầu và mép cuối gần nhất
        dau = [min(abs(y['tu']-c['tu']) for y in tj['loi']) for c in da['loi']]; cuoi = [min(abs(y['den']-c['den']) for y in tj['loi']) for c in da['loi']]
        r |= {'so_cau': f"{len(da['loi'])}>{len(tj['loi'])}", 'lech_dau_s': round(float(np.mean(dau)), 3), 'lech_dau_max': round(max(dau), 3), 'lech_cuoi_s': round(float(np.mean(cuoi)), 3)}
        # người nói: đếm theo cách ghép tên tốt nhất
        import itertools
        ten = sorted({y['nguoi'] for y in tj['loi']}); that = sorted({c['nguoi'] for c in da['loi']}); dt = {(p, q): sum(g(c, y) for c in da['loi'] for y in tj['loi'] if c['nguoi'] == p and y['nguoi'] == q) for p in that for q in ten}
        ds = that+[None]*max(0, len(ten)-len(that)); tot = max(sum(dt.get((p, q), 0) for p, q in zip(x, ten)) for x in itertools.permutations(ds, len(ten)))
        r |= {'so_nguoi': f'{len(that)}>{len(ten)}', 'dung_nguoi_%': round(100*tot/sum(c['den']-c['tu'] for c in da['loi']), 1)}
    if da['bpm']:
        nh = [x for m in tj['nhac'] for x in m['nhip']]; r['bpm'] = f"{da['bpm']}>{[m['bpm'] for m in tj['nhac']]}"
        if nh: l = [min(abs(x-y) for y in nh) for x in da['nhip']]; r |= {'nhip_dung_%': round(100*float(np.mean([x < .07 for x in l])), 1), 'nhip_thua': sum(min(abs(x-y) for y in da['nhip']) >= .07 for x in nh), 'nhip_lech_ms': round(1000*float(np.median(l)), 1)}
    elif tj['nhac']: r['bia_nhac'] = len(tj['nhac'])
    td = tj['tieng_dong']; r['tieng_dong'] = [(m, next((round(y['t']-s, 2) for y in td if y['loai'] == m and abs(y['t']-s) < .6), 'thiếu, có '+','.join(y['loai'] for y in td if abs(y['t']-s) < .6))) for s, m in da['dong']]
    r['tieng_dong_thua'] = [(y['t'], y['loai']) for y in td if not any(abs(y['t']-s) < 2.5 for s, _ in da['dong'])]
    return r


if __name__ == '__main__':
    if sys.argv[1:2] == ['tao'] and len(sys.argv) > 2:
        for t in sys.argv[3:] or BAI: tao(sys.argv[2], t); print('đã tạo', t, flush=True)
    elif sys.argv[1:2] == ['cham'] and len(sys.argv) == 4: print(json.dumps(cham(*[json.load(open(p, encoding='utf-8')) for p in sys.argv[2:]]), ensure_ascii=False))
    else: sys.exit(__doc__)
