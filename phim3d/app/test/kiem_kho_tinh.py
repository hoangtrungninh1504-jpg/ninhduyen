"""Kiểm kho kết quả tính: nhớ đúng từng bit, tệp hỏng thì tính lại, nhiều tiến trình cùng ghi, giới hạn dung lượng; các phép tính viết lại cho nhanh ra đúng như cách cũ.

    python kiem_kho_tinh.py kho <thư mục tạm> | tinh <thư mục tạm> | canh <thư mục tạm>"""
import contextlib, io, json, os, pickle, subprocess, sys, time
phan, tam = sys.argv[1:3]; T = os.path.dirname(os.path.abspath(__file__)); NGUON = os.path.join(T, '..', '..', 'nguon'); sys.path.insert(0, NGUON)
for o in (sys.stdout, sys.stderr): o.reconfigure(encoding='utf-8', errors='replace')
KHO = os.path.join(tam, 'kho có dấu'); os.environ['NTV_KHO_DEM'] = KHO; TINH = os.path.join(KHO, 'tinh')


def tep(): return sorted(f for f in os.listdir(TINH)) if os.path.isdir(TINH) else []
def doc(f):
    with open(f, 'rb') as t: return t.read()


def kho():
    import numpy as np, kho_tinh as K
    X = dict(a=np.arange(12, dtype='f4').reshape(3, 4), b=[1, 1., True, None, 'chữ có dấu', (2, [np.float64(.1)])], c={'z': np.zeros((0, 3)), 'a': np.array([1, 2], 'u1')}); lan = [0]
    def tinh(): lan[0] += 1; time.sleep(.01); return X
    giong = lambda p, q: type(p) is type(q) and (p.dtype == q.dtype and p.shape == q.shape and p.tobytes() == q.tobytes() if isinstance(p, np.ndarray) else list(p) == list(q) and all(giong(p[k], q[k]) for k in p) if isinstance(p, dict) else len(p) == len(q) and all(map(giong, p, q)) if isinstance(p, (list, tuple)) else p == q)
    vao = ('x', np.arange(5)); doi = lambda: K.nho('thử', 'da_xuong', vao, tinh)
    assert giong(doi(), X) and giong(doi(), X) and lan[0] == 1, 'lần hai phải đọc từ kho'; assert len(tep()) == 1
    khac = [(1,), (1.,), (True,), ('1',), ([1, 2],), ((1, 2),), ([12],), (np.array([1, 2]),), (np.array([1, 2], 'i4'),), (np.array([[1, 2]]),), ({'a': 1, 'b': 2},), ({'b': 2, 'a': 1},), ([[1], 2],), ([1, [2]],), (None,), ()]
    assert len({K.bam(x) for x in khac}) == len(khac), 'hai đầu vào khác nhau mà trùng khoá'; assert K.bam({'a', 'b', 'c'}) == K.bam({'c', 'b', 'a'})
    # hỏng: cụt, sai một byte, rỗng, tệp lạ
    f = os.path.join(TINH, tep()[0]); goc = doc(f); dem = lan[0]
    for b in (goc[:len(goc)//2], goc[:-1]+bytes([goc[-1] ^ 1]), b'', b'x'*100):
        with open(f, 'wb') as t: t.write(b)
        with contextlib.redirect_stderr(io.StringIO()): assert giong(doi(), X)
        dem += 1; assert lan[0] == dem and doc(f) == goc, 'tệp hỏng phải được tính và cất lại'
    # tệp có tổng kiểm đúng nhưng chứa kiểu lạ: không được chạy mã trong đó
    class Xau:
        def __reduce__(s): return os.mkdir, (os.path.join(tam, 'bi_chay'),)
    b = pickle.dumps(Xau())
    with open(f, 'wb') as t: t.write(K.DAU+K._tong(b)+b)
    with contextlib.redirect_stderr(io.StringIO()): assert giong(doi(), X)
    assert not os.path.exists(os.path.join(tam, 'bi_chay'))
    # khoá theo mã nguồn
    cu = K._ma_nguon('da_xuong'); K._ma.clear(); nguon = K.kho_dem._nguon
    def sua(m, d=None): d = nguon(m, d); d['da_xuong'] = d.get('da_xuong', b'')+b'#'; return d
    K.kho_dem._nguon = sua; assert K._ma_nguon('da_xuong') != cu; K.kho_dem._nguon = nguon; K._ma.clear(); assert K._ma_nguon('da_xuong') == cu
    # tính nhanh hơn đọc đĩa thì không cất; tắt kho
    n = len(tep()); K.nho('nhanh', 'da_xuong', 1, lambda: np.zeros(1000)); assert len(tep()) == n
    for k, v in (('NTV_KHO_DEM', 'tat'), ('NTV_KHO_TINH_MB', '0')):
        giu = os.environ.get(k); os.environ[k] = v; a = lan[0]; doi(); doi(); assert lan[0] == a+2; os.environ.pop(k); giu and os.environ.update({k: giu})
    # giới hạn: món lâu không dùng bị xóa trước, tệp tạm cũ bị dọn, tệp tạm mới thì để yên
    for i in range(6):
        with open(os.path.join(TINH, f'cu_{i}.dem'), 'wb') as t: t.write(bytes(1000))
        os.utime(os.path.join(TINH, f'cu_{i}.dem'), (1e9+i, 1e9+i))
    for t_, luc in (('tam_cu.dem', 1e9), ('tam_moi.dem', time.time())):
        with open(os.path.join(TINH, t_), 'wb'): pass
        os.utime(os.path.join(TINH, t_), (luc, luc))
    K.don(toi_da=len(goc)+4000); co = tep(); assert 'tam_cu.dem' not in co and 'tam_moi.dem' in co and 'cu_0.dem' not in co and 'cu_5.dem' in co and os.path.basename(f) in co, co
    # kho không ghi được: vẫn ra kết quả
    os.environ['NTV_KHO_DEM'] = os.path.join(f, 'la_tep')
    with contextlib.redirect_stderr(io.StringIO()): assert giong(K.nho('y', 'da_xuong', 2, tinh), X)
    os.environ['NTV_KHO_DEM'] = KHO
    # năm tiến trình cùng tính, cùng ghi, cùng đọc một loạt món
    ma = "import sys, time; sys.path.insert(0, sys.argv[1]); import numpy as np, kho_tinh as K\nfor v in range(3):\n    for i in range(25):\n        x = K.nho('dua', 'da_xuong', i, lambda: (time.sleep(.004), np.full(20000, i))[1]); assert len(x) == 20000 and (x == i).all()\nprint('ok')"
    ds = [subprocess.Popen([sys.executable, '-c', ma, NGUON], stdout=subprocess.PIPE, stderr=subprocess.PIPE, env={**os.environ, 'PYTHONUTF8': '1'}) for _ in range(5)]
    for p in ds: a, b = p.communicate(timeout=200); assert p.returncode == 0 and a.strip() == b'ok', b.decode('utf-8', 'replace'); assert 'hỏng' not in b.decode('utf-8', 'replace'), b.decode('utf-8', 'replace')
    assert sum(t.startswith('dua-') for t in tep()) == 25 and not [t for t in tep() if t.startswith('tam_') and t != 'tam_moi.dem']


def tinh():
    """So với cách tính cũ, chép nguyên ở đây."""
    import numpy as np, xuat_nhanh as X, tuong_tac as TT
    r = np.random.default_rng(3)
    def tinh_cu(s, P, N):
        o = s.O; _, k = X._gop(X._khoa(np.floor(P / (.09*s.ti)), np.round(N * 1.5))); n = int(k.max()) + 1; w = np.bincount(k, minlength=n); tb = lambda Y: np.stack([np.bincount(k, Y[:, i], n) for i in range(3)], 1) / w[:, None]
        p, m = tb(P), tb(N); m /= np.maximum(np.linalg.norm(m, axis=1), 1e-9)[:, None]; W = np.maximum(m @ s.H.T, 0); W[W < .22] = 0; chua = W > 0; g = p + m * o * 2.3 - s.lo; tran = s.n - 1
        i, j = np.nonzero(chua); q = ((g[i] + s.H[j] * 0) / o).astype('f4'); v = (s.H[j] * 1.5).astype('f4'); B = np.array([s.n[1] * s.n[2], s.n[2], 1], 'i4'); G = s.G.ravel(); tran = np.asarray(tran, 'f4'); che = np.zeros(len(i), 'f4'); con = np.arange(len(i))
        for b in range(int(s.XA / o / 1.5)):
            trong = ((q >= 0) & (q <= tran)).all(1); q, v, con = q[trong], v[trong], con[trong]
            if not len(con): break
            h = G[q.astype('i4') @ B]; che[con[h]] = 1 - b * 1.5 * o / s.XA; k_ = ~h; q, v, con = q[k_] + v[k_], v[k_], con[k_]
        return (1 - np.bincount(i, che * W[i, j], n) / np.maximum(W.sum(1), 1e-9))[k] if n < 8 else X._noi_suy(np.c_[p, m * .12*s.ti], 1 - np.bincount(i, che * W[i, j], n) / np.maximum(W.sum(1), 1e-9), np.c_[P, N * .12*s.ti])
    for lan in range(6):      # vài quả cầu méo lồng nhau, có và không có mặt đường
        n = 400; z = r.normal(size=(3, n, 3)); z /= np.linalg.norm(z, axis=2)[..., None]; V = np.concatenate([q*r.uniform(.2, 1, 3)+r.uniform(-.5, .5, 3) for q in z]); T_ = r.integers(0, len(V), (500, 3)); N = np.concatenate(z); c = X.CheTroi(V, T_, None if lan % 2 else -.6, .03 if lan > 3 else None)
        assert np.array_equal(c._tinh(V, N), tinh_cu(c, V, N)), 'phần trời che khác cách cũ'
    for n in (1, 7, 2000):
        for _ in range(30): R = np.stack([r.integers(0, r.integers(1, 4), n)/7. for _ in range(4)], 1); a, k = np.unique(R, axis=0, return_inverse=True); b, l = X._hang_rieng(R); assert np.array_equal(a, b) and np.array_equal(k.ravel(), l)
    # bỏ qua khối ở xa: độ lún không đổi
    A, B = TT.Than(TT.khop_mau(1.6)), TT.Than(TT.khop_mau(1.1, .3)); co = 0
    for _ in range(400):
        the = B.the({k: TT.quay(*r.uniform(-90, 90, 3)) for k in B.thu_tu[1:]}, r.uniform(-.6, .6, 3), TT.quay(*r.uniform(-180, 180, 3))); k, m = A.khoi[r.integers(len(A.khoi))][0], A._mau[r.integers(len(A._mau))]+r.uniform(-.4, .4, 3); m[:, 2] += .6
        cu = 0.
        for q in B.khoi: p, R = the[q[0]]; cu = max(cu, -float(TT.sdf_khoi(q, (m-p) @ R).min()))
        assert TT.do_sau(B, the, m) == cu; co += cu > 0
    assert 20 < co < 390, f'phép thử phải có cả lún và không lún ({co})'


CANH = '''from phim import Phim
def tao():
    p = Phim('mau_pho_tet', giay=5)
    a = p.dien_vien('co_lan', s=200, ngang=.8); b = p.dien_vien('rb_ti_tach', s=202, ngang=-.4, quay=180); x = p.them('mau_xe_kem', s=206, lan=-2, toc_do=3)
    a.cam_xuc(0, 'vui'); a.noi(.3, 'Chào bạn!'); x.nhay(1, cao=.4, doc=False); p.tuong_tac('bat_tay', 1.5, a, b); p.hieu_ung(3, 'phao_giay', tai=a)
    p.may_theo(a, lech=(1.8, -3, 1.1), nhin=(0, 0, .8), tu=0, den=3); p.may_dung(p.ven_duong(MAY, 1, 1.6), a, 32, tu=3, den=5)
    return p
'''


def ta_lech(f, **ban):
    """Hai lượt dựng khác nhau ở đâu: cặp nào, mấy byte, lệch tối đa bao nhiêu, thuộc mảng nào của lưới nào. Để lần sau trượt là thấy gốc."""
    import json, numpy as np
    def muc(j):      # [(vị trí byte, tên)] theo thứ tự trong canh.bin
        ra = []
        def di(x, ten):
            if isinstance(x, dict):
                for k, v in x.items(): di(v, f"{ten}/{x.get('ten') or ''}.{k}" if x.get('ten') else f'{ten}.{k}')
            elif isinstance(x, list): [di(v, f'{ten}[{i}]') for i, v in enumerate(x)]
            elif isinstance(x, int) and not isinstance(x, bool) and (ten.split('.')[-1] in ('pos', 'nor', 'mau', 'uv', 'off', 'ma_tran', 'an', 'loc', 'quay') or '.bien_dang.' in ten or '.tham_so.' in ten): ra.append((x, ten))
        di(j, ''); return sorted(ra)
    ra = []
    for a, b in (('khong', 'trong'), ('trong', 'day'), ('khong', 'day')):
        x, y = (np.frombuffer(ban[q][f], 'u1') for q in (a, b))
        if len(x) != len(y): ra.append(f'  {a} và {b}: dài {len(x)} và {len(y)} byte'); continue
        i = np.flatnonzero(x != y)
        if not len(i): ra.append(f'  {a} và {b}: giống hệt'); continue
        d = np.abs(x[i].astype(int)-y[i]).max(); o = []
        if f == 'canh.bin':
            m = muc(json.loads(ban[a]['canh.json'])); vt = np.array([q for q, _ in m]); k, n = np.unique(np.searchsorted(vt, i, 'right')-1, return_counts=True); o = [f'{m[q][1]} ({c} byte)' for q, c in zip(k[:12], n)]
        ra.append(f'  {a} và {b}: {len(i)} byte khác, mỗi byte lệch tối đa {d}, từ byte {i[0]} tới {i[-1]}; '+'; '.join(o))
    return '\n'.join(ra)


def canh():
    """Dựng thật một cảnh có người, robot, xe, bắt tay: không kho, kho trống, kho đầy đều ra đúng từng byte; đổi máy quay thì kho không trả hình cũ."""
    d = os.path.join(tam, 'việc'); os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, 'chuong.json'), 'w') as f: json.dump(dict(dau=True, cuoi=True), f)
    def dung(ten, may=206, **mt):
        with open(os.path.join(d, 'canh.py'), 'w', encoding='utf-8') as f: f.write(CANH.replace('MAY', str(may)))
        ra = os.path.join(d, 'ra_'+ten); t = time.time(); r = subprocess.run([sys.executable, os.path.join(T, '..', 'chay_canh.py'), 'nhanh', os.path.join(d, 'canh.py'), '640', '360', '5', ra], capture_output=True, env={**os.environ, 'PYTHONHASHSEED': '0', 'PYTHONUTF8': '1', **mt}, timeout=250); loi = r.stderr.decode('utf-8', 'replace')
        assert r.returncode == 0, r.stdout.decode('utf-8', 'replace')[-600:]+loi[-1500:]; assert 'kho đệm' not in loi, loi[-1500:]; print(f'   {ten} {time.time()-t:.1f} giây', flush=True); return {f: doc(os.path.join(ra, f)) for f in ('canh.json', 'canh.bin', 'ke_hoach.json')}
    K0 = dict(NTV_KHO_TINH_MB='0'); dau = dung('dau', **K0); assert not tep(); khong = dung('khong_kho', **K0); trong = dung('kho_trong'); assert tep(); day = dung('kho_day')      # lần đầu dựng bối cảnh, người bằng mã, các lần sau nạp từ kho: cũng phải giống
    for f in khong: assert dau[f] == khong[f], f'{f} dựng bằng mã khác nạp từ kho\n'+ta_lech(f, khong=dau, trong=khong, day=khong)
    for f in khong: assert khong[f] == trong[f] == day[f], f'{f} khác khi dùng kho\n'+ta_lech(f, khong=khong, trong=trong, day=day)
    moi, chuan = dung('doi_may', 208), dung('doi_may_khong_kho', 208, **K0)
    for f in moi: assert moi[f] == chuan[f], f'{f} khác sau khi đổi máy quay'
    assert moi['canh.bin'] != day['canh.bin']


{'kho': kho, 'tinh': tinh, 'canh': canh}[phan](); print('TỐT', phan)
