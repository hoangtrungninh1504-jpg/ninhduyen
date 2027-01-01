"""Kiểm nguon/dong_tac.py bằng python thường (chỉ cần numpy). Lỗi thì in ra và thoát mã 1."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import dong_tac as d

loi = []
def dung(dk, ten):
    if not dk:
        loi.append(ten)


def than_dau_to(co_tay=1., dau=1.):
    """Thân hoạt hình: đầu to, tay chân ngắn dài tuỳ ý."""
    k = {j: np.array(v, float) for j, v in d.THAN_MAU['nguoi'].items()}
    for s in 'TP':
        g = k['vai_' + s].copy()
        for j in k:
            if j.endswith('_' + s) or f'_{s}_' in j:
                if j.startswith(('khuyu', 'co_tay', 'ban_tay', 'ngon')):
                    k[j] = g + (k[j] - g) * co_tay
    sd = d.do_than(k); c, r = sd.bau['dau']; sd.bau['dau'] = (c * dau, r * dau); return sd


# 1. Cả thư viện: đúng hợp đồng, chạy được trên từng loại thân, bộ kiểm không thấy lỗi
canh = [(loai, None) for loai in d.TEN]
for loai, _ in canh:
    sd = d.do_than(loai=loai)
    for ten in d.TEN[loai]:
        x = d.lay(ten, so_do=sd); json.dumps(x)
        dung({'ten', 'bpm', 'lap', 'dai', 'moc', 'cham', 'nut'} <= set(x), f'{ten}: thiếu trường')
        dung(all(a[0] < b[0] for a, b in zip(x['moc'], x['moc'][1:])) and abs(x['moc'][-1][0] - x['dai']) < 1e-4, f'{ten}: mốc sai thứ tự')
        dung(np.isfinite([v for _, k, h in x['moc'] for g in [*k.values(), h] for v in g]).all(), f'{ten}: có số hỏng')
        dung(all(j in sd.khop for j in x['moc'][0][1]), f'{ten}: khớp lạ')
        if x['lap']:                                                          # khung cuối trùng khung đầu
            a, b = x['moc'][0], x['moc'][-1]
            dung(max(np.abs(d._quay(a[1][j]) - d._quay(b[1][j])).max() for j in a[1]) < .02 and np.abs(np.subtract(a[2], b[2])).max() < .002, f'{ten}: vòng lặp hở')
        for q in d.kiem(x, sd):
            loi.append(f'{ten}: {q["cau"]}')

# 2. Thân đầu to, tay ngắn, tay dài
for tay, dau in ((.75, 1.8), (1.25, 1.)):
    sd = than_dau_to(tay, dau)
    for ten in ('đi vui', 'chạy', 'nhảy lên', 'vẫy', 'khoanh tay', 'uống nước', 'nhặt', 'ngồi'):
        q = [e for e in d.kiem(d.lay(ten, so_do=sd), sd) if e['muc'] > 1.5]; dung(not q, f'{ten} tay {tay} đầu {dau}: {[e["cau"] for e in q]}')

# 3. Chân đứng yên thật khi tính cả quãng đường đi
sd = d.do_than(); x = d.lay('đi', so_do=sd); K = d._nhap(x, sd); _, X = d._fk(K, sd)
P = X['co_chan_T'] + d._nen_di(K, K.di); b = K.cham['chan_T']; dung(b.sum() > 8 and np.ptp((X['mui_chan_T'] + d._nen_di(K, K.di))[b][:, 1]) < .05, 'đi: chân đứng bị trượt')

# 4. Bộ kiểm bắt được từng lỗi cố ý, tự sửa làm giảm
I = [(0, {}, (0, 0, 0)), (2, {}, (0, 0, 0))]; B = [(0, 2)]
def dt(moc, cham=(), **k): return dict(ten='hỏng', bpm=60, lap=False, dai=2, moc=moc, cham=list(cham), nut={}, than='nguoi', **k)
HA = {'vai_T': (0, 78, 0), 'vai_P': (0, -78, 0)}; CH = [('chan_T', 0, 2), ('chan_P', 0, 2)]
hong = {'trượt': dt([(0, HA, (0, 0, 0)), (2, HA, (0, .5, 0))], CH), 'chìm đất': dt([(0, HA, (0, 0, -.4)), (2, HA, (0, 0, -.4))], CH),
        'quá tầm': dt([(0, {**HA, 'dau': (0, 0, 0)}, (0, 0, 0)), (1, {**HA, 'dau': (0, 0, 150)}, (0, 0, 0)), (2, {**HA, 'dau': (0, 0, 0)}, (0, 0, 0))], CH),
        'xuyên thân': dt([(0, {'vai_T': (0, 78, 0), 'khuyu_T': (0, 100, 0)}, (0, 0, 0)), (2, {'vai_T': (0, 78, 0), 'khuyu_T': (0, 100, 0)}, (0, 0, 0))], CH),
        'mất thăng bằng': dt([(0, {**HA, 'hong': (-60, 0, 0), 'nguc': (-20, 0, 0), 'hang_T': (60, 0, 0), 'hang_P': (60, 0, 0)}, (0, 0, 0)), (2, {**HA, 'hong': (-60, 0, 0), 'nguc': (-20, 0, 0), 'hang_T': (60, 0, 0), 'hang_P': (60, 0, 0)}, (0, 0, 0))], CH),
        'giật': dt([(0, HA, (0, 0, 0)), (1, HA, (0, 0, 0)), (1.04, {'vai_T': (0, -80, 0), 'vai_P': (0, -78, 0)}, (0, 0, 0)), (1.08, HA, (0, 0, 0)), (2, HA, (0, 0, 0))], CH)}
for ten, x in hong.items():
    a = [q for q in d.kiem(x) if q['loai'] == ten]; dung(a, f'bộ kiểm không bắt được lỗi {ten}')
    s = d.tu_sua(x); b = [q for q in d.kiem(s) if q['loai'] == ten]
    dung(sum(q['muc'] for q in b) < .6 * sum(q['muc'] for q in a), f'tự sửa chưa giảm lỗi {ten}: {[q["cau"] for q in b]}')

# 5. Tự đặt động tác ngoài thư viện, soi gương, chồng lớp, nối, trộn
q = d.lam('bắn cung', [(0, dict(dang='tấn')), (1, dict(tay_T='dang ngang, nắm', tay_P='co ngực')), (2, dict(tay_P='má, cầm', than='quay phải 20', kieu='bật nảy')), (3, dict(tay_P='ra sau, xoè', kieu='bật', sk='thả'))], bpm=90)
dung(not d.kiem(q), d.bao_loi(q)); dung(q['su_kien'] == [(3.0, 'thả')], 'mất sự kiện')
g = d.guong_xong(q); dung(np.allclose(d._fk(d._nhap(g, sd), sd)[1]['co_tay_P'] * [-1, 1, 1], d._fk(d._nhap(q, sd), sd)[1]['co_tay_T'], atol=2e-3), 'soi gương sai')
n = d.nhip_cua('vẫy')['nhip']; w = d.lam('vẫy trái', d.guong(n), bpm=120, lap=True, dai=4); dung(d._fk(d._nhap(w, sd), sd)[1]['co_tay_T'][:, 2].max() > 1.2, 'soi gương nhịp sai')
b = d.di_bo('vui'); v = [(0, dict(tay_P=dict(o=(.6, .2, .6), long='trước'))), (1, dict(tay_P=dict(o=(.2, .2, .8), long='trước')))]
b['nhip'] = d.chong(b['nhip'], v); x = d.lam('vừa đi vừa vẫy', **b); dung(not d.kiem(x) and d._fk(d._nhap(x, sd), sd)[1]['co_tay_P'][:, 2].min() > 1.1, 'chồng lớp sai: ' + d.bao_loi(x))
x = d.noi(d.lay('đi'), d.lay('vẫy'), vong_a=2); dung(not d.kiem(x), 'nối: ' + d.bao_loi(x)); x = d.tron(d.lay('đi vui'), d.lay('đi buồn'), .5); dung(not d.kiem(x), 'trộn: ' + d.bao_loi(x))

# 6. Gõ sai thì báo rõ, có gợi ý
for f, chu in ((lambda: d.lay('nhay lenn'), 'nhay len'), (lambda: d.lam('x', [(0, dict(tay_P='gio caoo'))]), 'gio cao'), (lambda: d.lam('x', [(0, dict(tai_P=1))]), 'Không có phần'), (lambda: d.di_bo('vui', bouc=1), 'bouc'), (lambda: d.lam('x', []), 'nhịp')):
    try:
        f(); loi.append(f'không báo lỗi: {chu}')
    except ValueError as e:
        dung(chu in str(e), f'câu báo khó hiểu: {e}')

# 6b. Chống tay lộn ngược giữ đúng góc; treo giữa trời thì báo; tên khớp, nút mặt sai thì báo; chữ tính từ chỗ thân đang tới
x = d.lam('chống', dai=2, tho=False, nhip=[(0, dict(tay='đất, sau 0.2', xoay=(180, 0, 0), chan='duỗi'))]); dung(abs(abs(x['moc'][5][1]['hong'][0]) - 180) < 3, f"chống tay bị đổi góc: {x['moc'][5][1]['hong']}")
x = d.lam('lơ lửng', dai=2, nhip=[(0, dict(xoay=(180, 0, 0), hong='cao 0.8', chan='duỗi'))]); dung(any(q['loai'] == 'lơ lửng' for q in d.kiem(x)), 'không báo treo giữa trời')
for k in (dict(khop={'zzz': (1, 0, 0)}), dict(mat={'zzz': 1})):
    try:
        d.lam('x', [(0, k)]); loi.append(f'không báo tên sai {k}')
    except ValueError:
        pass
x = d.lam('đi chữ', lap=True, dai=4, di=(0, .8), nhip=[(0, dict(chan_T='bước trước', chan_P='bước sau')), (2, dict(chan_P='bước trước', chan_T='bước sau'))])
z = [h[2] for _, _, h in x['moc']]; dung(max(z) - min(z) < .12 and not d.kiem(x), 'đi viết bằng chữ bị sụp nửa vòng sau')

# 6c. Cử chỉ bàn tay: đúng hình trên tay 5 ngón, 4 ngón; thiếu ngón hoặc không có tay thì báo rõ
def bo_ngon(*bo): return d.do_than({j: v for j, v in d.THAN_MAU['nguoi'].items() if not any(f'ngon_{b}_' in j for b in bo)})
def dau_ngon(x, sd, nhip=3.2):
    K = d._nhap(x, sd); Rg, X = d._fk(K, sd); i = int(np.argmin(abs(K.t - nhip))); r = {}
    for s in 'TP':
        for a in d._ngon_co(sd, s): j1, j2 = f'ngon_{a}_{s}_1', f'ngon_{a}_{s}_2'; r[a + s] = X[j2][i] + Rg[j2][i] @ (sd.khop[j2] - sd.khop[j1]); r['goc_' + a + s] = X[j1][i]
        r['ct' + s] = X['co_tay_' + s][i]
    return r
def duoi(r, a, s='P', sd=None): return np.linalg.norm(r[a + s] - r['goc_' + a + s]) / np.linalg.norm(2 * (sd.khop[f'ngon_{a}_{s}_2'] - sd.khop[f'ngon_{a}_{s}_1'])) > .9
for ten_sd, sd5 in (('5 ngón', d.do_than()), ('4 ngón', bo_ngon('nhan'))):
    co = d._ngon_co(sd5, 'P'); bt = sd5.ban_tay
    for ten in d.CAC_CU_CHI:
        x = d.lay(ten, so_do=sd5); dung(x.get('cu_chi'), f'{ten}: thiếu cờ cu_chi'); loi += [f'{ten} {ten_sd}: {q["cau"]}' for q in d.kiem(x, sd5)]
    thang = lambda ten: {a for a in co if a != 'cai' and duoi(dau_ngon(d.lay(ten, so_do=sd5), sd5), a, sd=sd5)}
    dung(thang('chữ V') == {'tro', 'giua'} and thang('đếm 1') == {'tro'} and thang('nắm đấm') == set() and thang('gọi điện') == {'ut'} and len(thang('đếm 3')) == 3, f'ngón duỗi sai trên tay {ten_sd}')
    r = dau_ngon(d.lay('ok', so_do=sd5), sd5); dung(np.linalg.norm(r['caiP'] - r['troP']) < .22 * bt, f'ok {ten_sd}: ngón cái chưa chạm ngón trỏ')
    r = dau_ngon(d.lay('trái tim hai tay', so_do=sd5), sd5); dung(np.linalg.norm(r['troT'] - r['troP']) < .25 * bt and np.linalg.norm(r['caiT'] - r['caiP']) < .35 * bt and r['troP'][2] > r['caiP'][2], f'tim hai tay {ten_sd} chưa khép')
    r = dau_ngon(d.lay('ngón cái lên', so_do=sd5), sd5); q = dau_ngon(d.lay('ngón cái xuống', so_do=sd5), sd5); dung(r['caiP'][2] - r['goc_caiP'][2] > .15 * bt and q['caiP'][2] - q['goc_caiP'][2] < -.15 * bt, f'ngón cái lên xuống sai {ten_sd}')
for sd3, ten, chu in ((bo_ngon('cai', 'nhan'), 'ok', 'ngón cái'.split()[1]), (bo_ngon('cai', 'nhan'), 'gọi điện', 'cái'), (bo_ngon(*d._NGON), 'chữ V', 'không có ngón'), (d.do_than(d.THAN_MAU['bon_chan'], 'nguoi'), 'ok', 'hai tay')):
    try:
        d.lay(ten, so_do=sd3); loi.append(f'{ten}: tay thiếu ngón mà không báo')
    except ValueError as e:
        dung(chu in str(e) and ten in str(e), f'câu báo khó hiểu: {e}')
dung(d.lay('đếm 5', so_do=bo_ngon('cai', 'nhan'))['moc'], 'đếm 5 ba ngón')

# 6d. Bò: em bé đầu to, lưng dài, tay ngắn vẫn ngẩng mặt, tay chống dưới vai
def em_be():
    k = {j: np.array(v, float) for j, v in d.THAN_MAU['nguoi'].items()}
    for j in k:
        if j.startswith(('hang', 'goi', 'co_chan', 'mui_chan')): k[j] = k[j] * [1, .6, .5]
    for j in k:
        if not j.startswith(('hang', 'goi', 'co_chan', 'mui_chan')): k[j] = k[j] - [0, 0, .335]
    for s in 'TP':
        g = k['vai_' + s].copy()
        for j in k:
            if j.startswith(('khuyu_' + s, 'co_tay_' + s, 'ban_tay_' + s)) or j.startswith('ngon') and f'_{s}_' in j: k[j] = g + (k[j] - g) * .62
    return d.do_than(k)
for sd6 in (d.do_than(), em_be()):
    x = d.lay('bò', so_do=sd6); K = d._nhap(x, sd6); Rg, X = d._fk(K, sd6); cui_mat = np.degrees(np.arcsin(Rg['dau'][:, 2, 1])); duoi = np.stack([X['co_tay_' + s][:, 1] - X['vai_' + s][:, 1] for s in 'TP'])
    dung(not d.kiem(x, sd6) and cui_mat.max() < 25 and abs(duoi).max() < .75 * sd6.tay, f'bò: mặt cúi {cui_mat.max():.0f} độ, tay lệch vai {abs(duoi).max() / sd6.tay:.2f} bề dài tay; {d.bao_loi(x, sd6)}')

# 7. Mọi chữ ghi trong hướng dẫn đều dùng được, ví dụ đầu tệp chạy được
H = d.__doc__
def chu(tu, toi): return [q.strip() for q in H.split(tu, 1)[1].split(toi, 1)[0].replace(';', ',').replace('hoặc', '').replace('\n', ' ').split(',')]
for phan, tu, toi in (('dang', 'dang   cả người một lúc:', '.'), ('tay_P', 'dáng: buông,', '\n         đặt'), ('tay_P', 'đặt vào chỗ trên người:', '\n'), ('tay_P', 'bàn tay:', '\n         ngón tay'), ('chan_P', 'chan_T, chan_P, chan:', '('), ('chan_P', 'dưới chỗ đứng)', '(')):
    for q in chu(tu, toi):
        try:
            x = d.lam(q, [(0, dict(dang='đứng')), (1, {phan: q}), (2, {phan: q})]); dung(np.isfinite([h for _, _, h in x['moc']]).all(), f'{q}: số hỏng')
        except Exception as e:
            loi.append(f'hướng dẫn ghi "{q}" ({phan}) nhưng không dùng được: {e}')
x = d.lam('quạt nồi cơm', bpm=100, lap=True, dai=2, nhip=[(0, dict(dang='ngồi xổm', tay_P='trước thấp, cầm, lòng vào', tay_T='gối', dau='cúi 15')), (1, dict(tay_P='trước thấp, vào 0.35, cầm', than='xoay trái 8', kieu='bật'))])
dung(not d.kiem(x), 'ví dụ: ' + d.bao_loi(x))

print('\n'.join(loi) or f'đạt: {sum(map(len, d.TEN.values()))} động tác'); sys.exit(bool(loi))
