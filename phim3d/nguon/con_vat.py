"""Con vật có tay chân, nặn từ công thức JSON (hợp đồng: DOT_2.md, bảng tuỳ chọn: tuy_chon_con_vat.json).

    kq = dung(ct, col)        # ct = {'ma', 'loai', 'ten', 'gia_tri': {...}} hoặc tên một mẫu trong MAU; thiếu trường thì lấy mặc định
    kq['khop'] {tên: (x, y, z)}   kq['cha'] {tên: khớp cha}      mọi khớp của con vật này, kể cả khớp chuẩn
    kq['da']   [(lưới, {khớp: trọng số theo đỉnh})]              tổng 1, tối đa 4 khớp mỗi đỉnh
    kq['cung'] [(vật, khớp)]      vật gắn cứng. Vật là gốc của cả cụm: con của nó đi theo nó
    kq['mat']  gốc đầu, có trong cung với khớp 'dau'; mang nút may cuoi ham tron nham_mat nhin_x nhin_z buon sang
    kq['loai'] 'hai_chan' | 'bon_chan' | 'ca' | 'ran'            loại thân cho động tác
    kq['do']   số đo: cao, chan (hông tới đất), tay, vai (nửa bề ngang), dau (nửa bề ngang đầu)

Loại trong bảng: hai_chan, bon_chan, chim, ca, bo_sat, ech, ran, con_trung.
Đầu, mắt, miệng, mũ, kính dùng lại thu.py và tu_tao_nv.py (chỉ gọi hàm) nên cùng nét mặt với nhân vật xe.
Thân, tay chân, đuôi và đầu là MỘT lưới liền nên khớp nào gập cũng không hở; hàm dưới và nét miệng là khoá hình.
Mép hoa văn, áo quần được cắt thẳng vào lưới nên sắc nét."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from math import pi, sin, cos, sqrt, radians as rad
from scipy import sparse
from scipy.ndimage import map_coordinates
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
import thu as T_
import tu_tao_nv as N_
import con_can as K_
import con_nho as KN_
import vay_thu
from chung import vat_lieu, vat_the, mesh, bo_suu_tap
from thu import A, ell, cap, smin, doi, buoc, nhieu, tien, hop, ong, nhom, noi, rong, lai_theo, hinh_non
from tu_tao_nv import mau as ma_mau, cau, cham, he, bien, guong

GOC_NGUON = os.path.dirname(os.path.abspath(__file__))
_BANG = None


# ───────────────────────── công thức ─────────────────────────
def bang():
    global _BANG
    if _BANG is None:
        with open(os.path.join(GOC_NGUON, 'tuy_chon_con_vat.json'), encoding='utf-8') as f: _BANG = json.load(f)['loai']
    return _BANG


def du(ct):
    """Điền trường thiếu, đưa giá trị lạ về mặc định hoặc trong khoảng. Trả về (mã, loại, tên, giá trị)."""
    B = bang(); loai = ct.get('loai'); loai = loai if loai in B else 'hai_chan'; v = ct.get('gia_tri') or {}; v = v if isinstance(v, dict) else {}; g = {}
    for t in B[loai]['truong']:
        k, x, md = t['kieu'], v.get(t['ma']), t['mac_dinh']; ok = False
        if k == 'chon': ok = x in [c['ma'] for c in t['chon']]
        elif k == 'so':
            ok = isinstance(x, (int, float)) and not isinstance(x, bool) and np.isfinite(x); x = float(min(t['max'], max(t['min'], x))) if ok else x
        elif k == 'mau': ok = isinstance(x, str) and len(x) == 7 and x[0] == '#' and all(c in '0123456789abcdefABCDEF' for c in x[1:])
        elif k == 'bat': ok = isinstance(x, bool)
        elif k == 'chu': ok = isinstance(x, str); x = ' '.join(''.join(c for c in x if c.isprintable()).split())[:t['dai']] if ok else x
        g[t['ma']] = x if ok else md
    ma = ''.join(c for c in str(ct.get('ma') or 'cv') if c.isalnum() or c == '_') or 'cv'
    return ma, loai, str(ct.get('ten') or ma), g


def mau_san():
    """{tên mẫu: công thức} từ bảng tuỳ chọn."""
    return {m['ten']: dict(ma=m['ma'], loai=l, ten=m['ten'], gia_tri=m['gia_tri']) for l, b in bang().items() for m in b['mau_san']}


# ───────────────────────── nặn lưới ─────────────────────────
def smax(k, a, b): return -smin(k, -a, -b)


class No:
    """Không gian nở quanh vài tâm (đầu, bàn tay): ô lưới đều ở đây thành ô nhỏ hơn ở chỗ cần chi tiết."""
    def __init__(s, tam): s.tam = [(A(c, float), R, m) for c, R, m in tam]
    def xuoi(s, q):
        for c, R, m in s.tam:
            d = q-c; r = np.linalg.norm(d, axis=1); q = c+d*np.where(r < R*m, 1/m, 1-R*(m-1)/np.maximum(r, 1e-9))[:, None]
        return q
    def nguoc(s, p):
        for c, R, m in s.tam[::-1]:
            d = p-c; r = np.linalg.norm(d, axis=1); p = c+d*np.where(r < R, m, 1+R*(m-1)/np.maximum(r, 1e-9))[:, None]
        return p


def _o(f, no, lo, hi, h):
    """Giá trị trường trên ô đều, chỉ tính kỹ gần mặt."""
    c = 4; n = np.ceil((hi-lo)/(h*c)).astype(int)+1; ax = [lo[i]+np.arange(n[i])*h*c for i in range(3)]
    g = np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3); V = f(no.xuoi(g)).reshape(n)
    m = (n-1)*c+1; I = np.stack(np.meshgrid(*[np.arange(k) for k in m], indexing='ij')); W = map_coordinates(V, I.reshape(3, -1)/c, order=1).reshape(m)
    o = abs(V); lan = np.minimum.reduce([o[a:n[0]-1+a, b:n[1]-1+b, d:n[2]-1+d] for a in (0, 1) for b in (0, 1) for d in (0, 1)]) < h*c*1.75      # ô thô nào mặt có thể đi qua
    k = np.minimum(I//c, (n-2)[:, None, None, None]); gan = lan[k[0], k[1], k[2]]; q = lo+np.argwhere(gan)*h; r = np.empty(len(q))
    for i in range(0, len(q), 200000): r[i:i+200000] = f(no.xuoi(q[i:i+200000]))
    W[gan] = r; return W


def nan(f, lo, hi, dich, tam=(), h0=.03, lan=5):
    """Lưới tam giác kín của mặt f = 0, chừng `dich` tam giác."""
    no = No(tam); lo, hi = A(lo, float), A(hi, float); u = np.linspace(0, 1, 9); g = np.stack(np.meshgrid(u, u, u), -1).reshape(-1, 3); g = g[((g == 0) | (g == 1)).any(1)]; b = no.nguoc(lo+g*(hi-lo)); lo, hi = b.min(0), b.max(0)
    v, t, *_ = marching_cubes(_o(f, no, lo, hi, h0), 0, gradient_direction='ascent'); h = h0*sqrt(len(t)/dich)
    v, t, *_ = marching_cubes(_o(f, no, lo, hi, h), 0, gradient_direction='ascent'); v = no.xuoi(lo+v*h)
    v, t = _manh_chinh(v, t)
    if np.einsum('ij,ij->i', v[t[:, 0]], np.cross(v[t[:, 1]], v[t[:, 2]])).sum() < 0: t = t[:, ::-1]
    e = np.r_[t[:, :2], t[:, 1:], t[:, [2, 0]]]; n = len(v); W = sparse.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)); W = W+W.T; W = sparse.diags(1/np.maximum(A(W.sum(1)).ravel(), 1))@W
    for i in range(lan):      # dàn đều điểm rồi kéo về đúng mặt
        v = v+.5*(W@v-v); d = f(v); G = grad(f, v); v = v-np.clip(d, -h, h)[:, None]*.9*G/np.maximum((G*G).sum(1), .3)[:, None]
    return v, t


def grad(f, v, e=1.5e-3):
    K = A([(1, -1, -1), (-1, -1, 1), (-1, 1, -1), (1, 1, 1)]); return sum(f(v+k*e)[:, None]*k for k in K)/(4*e)


def _manh_chinh(v, t):
    """Bỏ các mảnh vụn rời khỏi khối lớn nhất."""
    n = len(v); k, nh = sparse.csgraph.connected_components(sparse.csr_matrix((np.ones(len(t)*2), (np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]])), (n, n)), False)
    if k == 1: return v, t
    g = nh == np.bincount(nh).argmax(); m = np.cumsum(g)-1; t = t[g[t[:, 0]]]; return v[g], m[t]


def phap_dinh(v, t):
    n = np.cross(v[t[:, 1]]-v[t[:, 0]], v[t[:, 2]]-v[t[:, 0]]); j = t.ravel(); n = n.repeat(3, 0); N = np.stack([np.bincount(j, n[:, i], len(v)) for i in range(3)], 1); return N/np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]


def nhiet(v, t, xuong, cach, c=1.):
    """Trọng số khớp kiểu loang nhiệt trên mặt lưới: mượt, đi theo da nên hai chân, các ngón không dính nhau.
    cach: (đỉnh, xương) khoảng cách đã trừ bán kính xương để tìm xương gần nhất; xương thật cách bao xa thì loang mạnh yếu theo đó."""
    n = len(v); a, b, d = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]; R, Cc, K = [], [], []; S = np.linalg.norm(np.cross(b-a, d-a), axis=1)/2
    for i, j, k in ((0, 1, 2), (1, 2, 0), (2, 0, 1)):
        x, y = v[t[:, i]]-v[t[:, k]], v[t[:, j]]-v[t[:, k]]; ct = np.clip((x*y).sum(1)/np.maximum(np.linalg.norm(np.cross(x, y), axis=1), 1e-12), .05, 5)/2; R += [t[:, i], t[:, j]]; Cc += [t[:, j], t[:, i]]; K += [ct, ct]
    W = sparse.csr_matrix((np.concatenate(K), (np.concatenate(R), np.concatenate(Cc))), (n, n)); L = sparse.diags(A(W.sum(1)).ravel())-W
    M = np.bincount(t.ravel(), S.repeat(3)/3, n); gan = cach[0].argmin(1); H = c/np.clip(cach[1][np.arange(n), gan], .012, .06)**2; P = np.zeros((n, cach[0].shape[1])); P[np.arange(n), gan] = 1
    w = splu((L+sparse.diags(M*H)).tocsc()).solve((M*H)[:, None]*P); w = np.maximum(w, 0); return w/np.maximum(w.sum(1, keepdims=True), 1e-9)


# ───────────────────────── màu cắt sắc ─────────────────────────
def _tach(v, t, X, e, n):
    """Chia tam giác theo các điểm mới n, n+1... nằm trên cạnh e; hai tam giác chung cạnh luôn chia giống nhau."""
    so = sparse.csr_matrix((np.arange(1, len(e)+1), (e[:, 0], e[:, 1])), (n, n)); c = np.sort(np.stack([t, np.roll(t, -1, 1)], -1), -1); m = A(so[c[..., 0].ravel(), c[..., 1].ravel()]).reshape(-1, 3)      # điểm cắt trên từng cạnh, 0 = không
    nc = (m > 0).sum(1); ra = [t[nc == 0]]; q = nc == 1; r = m[q].argmax(1)[:, None]; h = np.arange(q.sum())[:, None]; T = t[q][h, (r+np.arange(3)) % 3]; p = m[q][h, r][:, 0]+n-1      # một cạnh bị cắt
    ra += [np.stack([T[:, 0], p, T[:, 2]], 1), np.stack([p, T[:, 1], T[:, 2]], 1)]
    q = nc == 2; r = (m[q].argmin(1)+2)[:, None] % 3; h = np.arange(q.sum())[:, None]; T = t[q][h, (r+np.arange(3)) % 3]; M = m[q][h, (r+np.arange(3)) % 3]+n-1      # đỉnh đứng riêng lên đầu
    ra += [np.stack([T[:, 0], M[:, 0], M[:, 2]], 1), np.stack([M[:, 0], T[:, 1], T[:, 2]], 1), np.stack([M[:, 0], T[:, 2], M[:, 2]], 1)]
    q = nc == 3; T, M = t[q], m[q]+n-1; ra += [np.stack([T[:, 0], M[:, 0], M[:, 2]], 1), np.stack([M[:, 0], T[:, 1], M[:, 1]], 1), np.stack([M[:, 2], M[:, 1], T[:, 2]], 1), M]; return v, np.concatenate(ra), X


def min_quanh(v, t, X, g):
    """Chia bốn các tam giác có cờ g, để đốm nhỏ vẫn tròn."""
    if not g.any(): return v, t, X
    e = np.sort(np.r_[t[g][:, :2], t[g][:, 1:], t[g][:, [2, 0]]], 1); e = np.unique(e, axis=0); n = len(v); return _tach(np.r_[v, (v[e[:, 0]]+v[e[:, 1]])/2], t, np.r_[X, (X[e[:, 0]]+X[e[:, 1]])/2], e, n)


class LopMau:
    """Chồng lớp màu. lop(p) -> (màu nền, [(độ phủ 0..1, màu)]); lớp có mép gọn thì cắt lưới đúng theo mép."""
    def __init__(s, lop): s.lop = lop

    def phu(s, p, j): return s.lop(p)[1][j][0]

    def cat(s, v, t, X):
        """Cắt mọi lớp mép gọn. X: ma trận thuộc tính đi kèm đỉnh (trọng số)."""
        _, L = s.lop(v); cung = [j for j, (k, _) in enumerate(L) if k.max(initial=0) > .75 and k.min(initial=1) < .25]; s.cung = set(cung)
        for j in cung: v, t, X = s._cat(v, t, X, j)
        return v, t, X

    def _cat(s, v, t, X, j):
        k = s.phu(v, j)-.5; e = np.sort(np.r_[t[:, :2], t[:, 1:], t[:, [2, 0]]], 1); e = np.unique(e[(k[e[:, 0]] > 0) != (k[e[:, 1]] > 0)], axis=0)
        if not len(e): return v, t, X
        a, b = v[e[:, 0]], v[e[:, 1]]; x0, x1 = np.zeros(len(e)), np.ones(len(e)); d0 = k[e[:, 0]] > 0
        for _ in range(5): m = (x0+x1)/2; g = (s.phu(a+(b-a)*m[:, None], j) > .5) == d0; x0, x1 = np.where(g, m, x0), np.where(g, x1, m)
        x = (x0+x1)/2; dau = np.where(k > 0, 1, -1); sat = np.r_[e[x < .16, 0], e[x > .84, 1]]; q = np.r_[(a+(b-a)*x[:, None])[x < .16], (a+(b-a)*x[:, None])[x > .84]]      # mép đi sát đỉnh nào thì kéo đỉnh đó vào mép
        v = v.copy(); v[sat] = q; dau[sat] = 0; g = (dau[e[:, 0]]*dau[e[:, 1]]) < 0; e, x = e[g], x[g]; n = len(v)
        if not len(e): return v, t, X
        a, b = v[e[:, 0]], v[e[:, 1]]; x = np.clip(x, .1, .9)[:, None]; v = np.r_[v, a+(b-a)*x]; X = np.r_[X, X[e[:, 0]]*(1-x)+X[e[:, 1]]*x]
        return _tach(v, t, X, e, n)

    def to(s, v, t):
        """Màu mỗi góc tam giác (T, 3, 3)."""
        nen, L = s.lop(v); C = np.broadcast_to(nen, (len(v), 3))[t].copy(); _, G = s.lop(v[t].mean(1))
        for j, ((k, m), (kt, _)) in enumerate(zip(L, G)):
            f = np.where(kt > .5, 1., 0.)[:, None, None] if j in s.cung else k[t][..., None]; C = C*(1-f)+(m[t] if np.ndim(m) == 2 else A(m, float))*f
        return C


class _Ghi:
    """Chạy một hàm tô màu của thu.py, tu_tao_nv.py và ghi lại từng lớp nó phủ."""
    def __init__(s, *mo): s.mo = mo
    def __enter__(s):
        s.lop, s.nen, s.cu = [], None, [m.pha for m in s.mo]; goc = s.cu[0]
        def pha(a, b, t):
            if s.nen is None: s.nen = a
            t = np.broadcast_to(np.asarray(t, float), (len(a),)); s.lop.append((t, b)); return goc(a, b, t)
        for m in s.mo: m.pha = pha
        return s
    def __exit__(s, *_):
        for m, c in zip(s.mo, s.cu): m.pha = c


# ───────────────────────── đầu ─────────────────────────
class DauTuTao(N_.Thu):
    """Đầu theo công thức của tu_tao_nv, bỏ phần thân nằm bò, thêm vài kiểu của riêng con vật có tay chân."""
    def __init__(s, ma, ten, g):
        s.voi = g['mom'] == 'voi'; s.khong_mui = g['mui'] == 'khong'; s.them_hv = g['hoa_van'] if g['hoa_van'] in ('mat_khi', 'canh_cut', 'ma_do', *K_.HOA_VAN) else None; s.mo_rieng = g['mom'] if g['mom'] in K_.MO else None; s.mao_rieng = g['bom'] == 'mao_cong'; s.bom_kin = g['bom'] == 'bom_tron' and 'co_vuon' in g; g = dict(g, duoi='khong', gam='ho', mau_xe='#ffffff', mau_xe2='#ffffff', mau_mam='#ffffff', khan='khong', mau_pk=g['mau_phu_kien'], mau_pk2=g['mau_phu_kien2'])
        if g['sung'] == 'bo_hung': g['sung'] = 'khong'      # con_nho.sung_bo dựng
        if s.voi: g.update(mom='tron', mom_dai=0., mui='lo')
        if s.them_hv: g['hoa_van'] = 'tron'
        if s.mo_rieng: g['mom'] = K_.MO[s.mo_rieng]
        if s.mao_rieng: g['bom'] = 'khong'
        super().__init__(ma, ten, g); s.tay = None
        if s.long_may and g['may'] == 'khong': s.long_may = None
        elif s.long_may and g['may'] == 'day': s.long_may = (s.long_may[0], .24)
    def _dau(s):
        super()._dau()
        if s.mo_rieng: K_.mo(s, s.mo_rieng)
        P = A([(0, 1.6, 2.4), (.34, .5, 2.42), (.48, 1.7, 2.32)]); s.khoi = [f for f in s.khoi if (f(P) > 0).all()]
        if s.mo: s.mieng['rong'] = (.29 if s.g['mom'] == 'mo_nhon' else .48)*s.g['mom_to']      # miệng nằm gọn trên mỏ
        if s.voi: s.khoi.append(lambda p: ell(p, (0, -1.38, 2.34), (.34, .36, .34)))
    def _mat(s):
        if s.g['mat_kieu'] != 'cuong': return super()._mat()
        s.g = dict(s.g, mat_kieu='loi'); super()._mat(); KN_.mat_cuong(s)
    def _mui(s):
        super()._mui()
        if s.khong_mui or s.voi: s.mui = None; s.lo = []; s.vung = []
    def _khan(s, *a): pass
    def them(s, c, root, than, ham, kh, mz):
        super().them(c, root, than, ham, kh, mz)
        if s.g['rau'] == 'cam': K_.rau_cam(s, c, ham, kh, lambda x, m, *a, **k: vat_lieu(f'{x}_{s.cm}', m, *a, **k), lambda x: f'{s.cm}_{x}')
    def _sung(s, c, than, T, V):
        if s.mao_rieng: K_.mao_cong(s, c, than, V, T)
        if s.g['sung'] == 'trau': K_.sung_trau(s, c, than, V, T)
        elif s.g['sung'] == 'ba_sung': K_.ba_sung(s, c, than, V, T)
        else: super()._sung(c, than, T, V)
    def _gai(s, *a): pass
    def mau(s, p):
        c = super().mau(p); q = doi(p); e = s.mat['c']; r = s.mat['r']; pha = N_.pha
        if s.them_hv == 'mat_khi':      # mặt sáng hình tim quanh mắt, mũi, miệng
            v = smin(.06, ell(q, (e[0]*.92, -1.45, e[2]+.03), (r*1.55, .9, r*1.62)), ell(p, (0, -1.55, 2.02), (.74, 1., .46))); c = pha(c, s.c2, buoc(.02, -.02, v)*(p[:, 1] < -.5))
        if s.them_hv == 'canh_cut':     # má và cằm trắng, đỉnh đầu nhọn xuống trán
            v = smin(.10, ell(q, (e[0]*1.05, -1.3, e[2]-.02), (r*1.5, .95, r*1.62)), ell(p, (0, -1.2, 1.92), (.62, .9, .42))); v = np.maximum(v, s.zm*0+p[:, 1]+.45); c = pha(c, s.c2, buoc(.02, -.02, v))
            for f, m, k in s.vung: c = pha(c, m, buoc(k, -k, f(q)))
        if s.bom_kin: c = pha(c, s.cb, buoc(-.16, -.10, p[:, 1]))
        if s.them_hv in K_.HOA_VAN: c = K_.mau_dau(s, c, p, q, pha)
        if s.them_hv == 'ma_do': c = pha(c, s.c3, buoc(.02, -.02, ell(q, (e[0]+r*.80, -1.12, e[2]-r*1.45), (.20, .5, .17))))
        return c


def _dau_san(ma, k, g):
    """Đầu của bốn nhân vật xe có sẵn."""
    s = T_.THU[k](); s.kieu, s.cm = k, ma; s.tay = None; H0 = s.H; w = {'te': 1.2, 'sau': .95}.get(k, 1.)
    s.H = lambda p: smin(.12, smax(.22, H0(p), p[:, 1]-.27+.10*(p[:, 0]**2+(p[:, 2]-2.4)**2)), ell(p, (0, -.52, 2.42), (.86*w, .80, .74 if k != 'sau' else .60)))
    s.c1, s.c2, s.c3, s.cb = {'ho': (T_.CAM, T_.KEM, T_.DEN, T_.DEN), 'soi': ((.13, .12, .20), (.78, .76, .72), (.17, .16, .25), (.17, .16, .25)), 'te': ((.37, .325, .50), (.62, .56, .72), (.20, .17, .30), (.95, .58, .12)), 'sau': ((.11, .47, .05), (.95, .85, .36), (.05, .30, .035), (.05, .11, .035))}[k]
    s.so_r = (1., .95, .85); return s


class Dau:
    """Đầu đã đặt vào thân. k: cỡ (mét mỗi đơn vị), c: chỗ gắn vào cổ (mét), g: điểm gắn đó trong hệ của đầu."""
    def __init__(s, ma, ten, g, k, c, goc):
        s.ma, s.k, s.c, s.goc, s.g = ma, k, A(c, float), A(goc, float), g; kc = g['dau_rieng']; s.kc = kc
        s.s = _dau_san(ma, kc, g) if kc != 'khong' else DauTuTao(ma, ten, g); m = s.m = s.s.mieng; s.e = s.s.mat; s.tam = A(s.e['c']); s.ho = max(m['ho'], .034); s.W = m.get('rong'); s.bl = m['ban_le']
        s.voi = []
        if getattr(s.s, 'voi', False):      # vòi: ống cong thả trước miệng, chót hất lên
            t = g['mom_dai']; s.voi = [A(q, float) for q in ((0, -1.45, 2.38), (0, -1.98, 2.10), (0, -2.22-.1*t, 1.62), (0, -2.38-.2*t, 1.18-.25*t), (0, -2.72-.25*t, 1.02-.25*t))]
    def vao(s, p): return (p-s.c)/s.k+s.goc
    def ra(s, p): return (A(p, float)-s.goc)*s.k+s.c
    def mz(s, p): m = s.m; return m['z']+m['cong']*np.clip(p[:, 1]-m['yt'], 0, 3)**1.6
    def H0(s, q):
        d = s.s.H(q)
        if s.voi:
            r = (.30, .235, .195, .165, .15); d = smin(.10, d, *[cap(q, a, b, x, y) for a, b, x, y in zip(s.voi, s.voi[1:], r, r[1:])])
            u = s.voi[-1]-s.voi[-2]; u /= np.linalg.norm(u); d = np.maximum(d, -cap(q, s.voi[-1]+u*.10, s.voi[-1]+u*.4, .075, .10))
        if s.g['mat_kieu'] in ('loi', 'cuong') and s.kc == 'khong':      # mắt lồi: gọt phẳng mép hốc mắt cho gọn
            x = doi(q)-s.tam; r_ = s.e['r']; cg = s.g['mat_kieu'] == 'cuong'; d = smax(.05, d, -np.maximum.reduce([np.linalg.norm(x, axis=1)-1.5*r_, x[:, 1]+(-.30 if cg else .12)*r_, (-9 if cg else -.62)*r_-x[:, 2]]))      # mắt trên cuống: cắt hẳn nửa trước của chén mắt
        return d
    def __call__(s, p):
        """Khoảng cách tới đầu, chưa khoét miệng, theo mét."""
        q = s.vao(p); d = s.H0(q); return smax(.05, d, s.e['r']*1.08-np.linalg.norm(doi(q)-s.tam, axis=1))*s.k
    def mieng(s, p):
        """Trường của khe môi và khoang miệng (âm ở trong), theo mét."""
        q = s.vao(p); r = np.full(len(q), 9.); g = np.flatnonzero((q[:, 1] < s.bl+.6) & (abs(q[:, 2]-2.1) < 1.2) & (q[:, 2] < 3.1))
        if not len(g): return r
        q = q[g]; h = s.s.H(q); z = q[:, 2]-s.mz(q); y = q[:, 1]; W = s.W
        ngang = lambda ho: -9. if W is None else (np.sqrt((q[:, 0]/W)**2+(z/.75)**2+1e-9)-1)*W+ho
        khe = np.maximum.reduce([abs(z)-s.ho*np.sqrt(np.clip((s.bl-y)/.10, 0, 1)), y-s.bl, ngang(0.)*np.ones(len(q)), h-.25]); hoc = np.maximum.reduce([h+.13, abs(z)-.25, y-s.bl-.12, ngang(.05)*np.ones(len(q))])
        if getattr(s.s, 'mo_rieng', None) == 'mo_khoam': khe, hoc = (np.maximum(x, s.s.yf+.32-y) for x in (khe, hoc))
        r[g] = np.minimum(khe, hoc)*s.k; return r

    def mau(s, p):
        """(nền, [lớp]) của da đầu tại các điểm (mét)."""
        q = s.vao(p); S = s.s; m, e = s.m, s.e
        with _Ghi(T_, N_) as gh: S.mau(q)
        L = list(gh.lop); i = 0 if s.kc == 'khong' else len(L)-1 if s.kc == 'sau' else None
        if i is not None: L[i] = (L[i][0]*np.maximum(buoc(-.42, -.62, q[:, 1]), buoc(2.2, 2.4, q[:, 2])), L[i][1])      # màu bụng dưới cằm không vòng ra sau gáy
        h = S.H(q); z = abs(q[:, 2]-s.mz(q)); W = s.W; trong = buoc(-.045, -.075, h)*(q[:, 1] < s.bl+.35)*(z < .5)
        if W is not None: trong = trong*(abs(q[:, 0]) < W*1.1)
        mv = S.mau(A([[e['c'][0], e['c'][1]-.05, e['c'][2]-e['r']*1.25]]))[0]
        if s.voi:
            o = s.tren_voi(q); trong = trong*(1-o); u = s.voi[-1]-s.voi[-2]; L.append((buoc(.05, .07, (q-s.voi[-1])@(u/np.linalg.norm(u))), S.c2))
        L.append(((0 if getattr(S, 'mo', False) else 1)*buoc(.040, .012, z-s.ho)*(q[:, 1] < s.bl-.02)*(1 if not s.voi else 1-o)*(1 if W is None else buoc(W+.05, W-.02, abs(q[:, 0])))*.86, (.05, .02, .02)))
        L.append((buoc(e['r']*1.17, e['r']*1.11, np.linalg.norm(doi(q)-s.tam, axis=1)), tuple(.35*x for x in mv))); L.append((trong, (.16, .018, .025))); return gh.nen, L

    def tren_voi(s, q): return buoc(.04, .02, np.minimum.reduce([cap(q, a, b, x, x) for a, b, x in zip(s.voi[1:], s.voi[2:], (.21, .18, .17))]))
    def dai_long(s, p):
        q = s.vao(p); S = s.s; e = s.e
        if not S.long: return np.zeros(len(p))
        d = np.where(S.H(q) < -.05, 0, S.dai(q)); hm = np.linalg.norm(doi(q)-s.tam, axis=1); z = abs(q[:, 2]-s.mz(q)); d = d*buoc(.0, .05, z-s.ho+.6*(q[:, 1] > s.bl)+(0 if s.W is None else .6*(abs(q[:, 0]) > s.W+.02)))
        d = np.where(hm < e['r']*1.16, 0, d*(.45+.55*buoc(e['r']*1.16, e['r']*1.5, hm)))
        if S.mui: d = np.where(ell(q, S.mui[0], A(S.mui[1])*1.35) < 0, 0, d)
        if hasattr(S, 'cat_long'): d = d*S.cat_long(q)
        return d*s.k*.8

    def khoa(s, p, w):
        """Độ dời của da cho há miệng và các nét miệng. w: trọng số khớp đầu (mét)."""
        q = s.vao(p); m = s.m; S = s.s; z = q[:, 2]-s.mz(q); y = q[:, 1]; ax = abs(q[:, 0]); S._khoe = T_.tim_khoe(q, S, s.mz); truoc = buoc(s.bl+.35, s.bl-.02, y)
        duoi = np.where((y < s.bl) & (ax < (9 if s.W is None else s.W)), z < 0, z < -.02)
        ben = 1. if s.W is None else 1-np.exp(-(z/.30)**2)*buoc(s.W*.45, s.W*1.02, ax); xuong = np.where((y < s.bl) & (ax < (9 if s.W is None else s.W)), z < 0, buoc(.02, -.22, z))      # ngoài khoé miệng thì má giữ chỗ
        kh = s.khop_ham(); d = q-kh; d[:, 1] = np.minimum(d[:, 1], 0); d[:, 2] = np.maximum(d[:, 2], -.6); a = m.get('goc', .5); hq = np.stack([0*z, d[:, 1]*(cos(a)-1)-d[:, 2]*sin(a), d[:, 1]*sin(a)+np.maximum(d[:, 2], 0)*(cos(a)-1)], 1)*(xuong*ben*truoc)[:, None]
        if s.voi: g_ = buoc(.10, .30, np.minimum.reduce([cap(q, a_, b_, .2, .2) for a_, b_ in zip(s.voi[1:], s.voi[2:])])); hq = hq*g_[:, None]
        R = {'ham': hq}
        A_, B_ = T_.lech_mieng(q, S, s.mz, False), T_.lech_mieng(q, S, s.mz, True); co = buoc(1.25, .8, abs(z))[:, None]
        for k in A_: R[k] = np.where(duoi[:, None], B_[k], A_[k])*co*(1 if not s.voi else g_[:, None])
        if getattr(S, 'mo_rieng', None) == 'mo_khoam': R = {k: x*K_.chua_moc(S, q)[:, None] for k, x in R.items()}
        return {k: x*s.k for k, x in R.items()}

    def khop_ham(s): m = s.m; return A((0, s.bl-.05, float(s.mz(A([[0, s.bl, 0.]]))[0])-.1))

    def dung(s, c, T):
        """Mắt, mí, mày, răng, lưỡi, mũi, sừng, mũ, kính. Trả về gốc đầu mang các nút."""
        S = s.s; e, m = s.e, s.m; root = rong(T('mat_nut'), c, None, vi_tri=tuple(s.khop)); T_.them_tt(root, ('ham', 'cuoi', 'tron', 'nham_mat', 'may', 'nhin_x', 'nhin_z', 'sang')); root['buon'] = 0.; root.id_properties_ui('buon').update(min=0, max=1); root['ten_nhan_vat'] = S.ten
        for k, v in getattr(S, 'nghi', {}).items(): root[k] = float(v)
        than = rong(T('dau'), c, root, vi_tri=tuple(s.c-A(s.khop)-s.goc*s.k), ti_le=(s.k,)*3); kh = s.khop_ham(); ham = rong(T('ham'), c, than, vi_tri=kh); lai_theo(ham, 'rotation_euler', 0, f"a*{m.get('goc', .5)}", root, a='ham'); s._rang(c, T, root, than, ham, kh)
        r = e['r']; vm = T_.vl_mat(S); n_ = vm.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']; d = n_.driver_add('default_value').driver; q = d.variables.new(); q.name = 'a'; q.targets[0].id = root; q.targets[0].data_path = '["sang"]'; d.expression = 'a*1.8'
        cg = tien([(max(r*sin(x), 1e-6), -r*cos(x)) for x in np.linspace(0, pi, 19)], 36, 'y'); k_mi = r*1.055
        mi = tien([(max(k_mi*sin(x), 1e-6), k_mi*cos(x)) for x in np.linspace(0, pi/2, 11)]+[(r*1.005*sin(x), r*1.005*cos(x)) for x in np.linspace(pi/2, .2, 7)], 32, 'z')
        mc = S.mau(A([[e['c'][0], e['c'][1]-.1, e['c'][2]+r+.10]]))[0]; vmi = vat_lieu('Mi_'+s.ma, tuple(getattr(S, 'mau_mi', None) or (np.clip(mc, 0, 1) if s.kc != 'ho' else (.95, .27, .015))), .6)
        for sg, tn in ((-1, 'P'), (1, 'T')):
            o = rong(T('hoc_mat_'+tn), c, than, vi_tri=(sg*e['c'][0], e['c'][1], e['c'][2]), xoay=(0, 0, sg*.16)); nc = vat_the(T('mat_'+tn), mesh(T('mat_'+tn), *cg, [vm]), c, o)
            lai_theo(nc, 'rotation_euler', 2, f'{-sg*.16}+a*0.45', root, a='nhin_x'); lai_theo(nc, 'rotation_euler', 0, '-a*0.35', root, a='nhin_z')
            g = rong(T('goc_mi_'+tn), c, o); lai_theo(g, 'rotation_euler', 1, f'({-sg*e["nghieng"]}+a*{sg*.5}+u*{sg*.42})*(1-b)', root, a='may', b='nham_mat', u='buon')
            lm = vat_the(T('mi_tren_'+tn), mesh(T('mi_tren_'+tn), *mi, [vmi]), c, g); lai_theo(lm, 'rotation_euler', 0, f'{-e["mo"]:.3f}-b*0.26-{2*max(0, getattr(S, "mo_cuoi", 0)-e["mo"]):.3f}*max(c-.5,0)*(1-a)+a*({e["mo"]+.35:.3f}+b*0.26)', root, a='nham_mat', b='may', c='cuoi')
            ld = vat_the(T('mi_duoi_'+tn), lm.data, c, o); ld.scale = (.995, .995, -.995); lai_theo(ld, 'rotation_euler', 0, '(.80-.32*max(c-.3,0))*(1-a)+.35*a', root, a='nham_mat', c='cuoi'); T_.dom_mat(S, c, nc, T('dom_mat_'+tn)); T_.may_mat(S, c, o, than, root, sg, T('may_'+tn))
        if S.mui:
            q, rr, cl = S.mui; f = lambda p: smin(.05, ell(doi(p), (0, q[1], q[2]), rr), ell(doi(p), (rr[0]*.6, q[1]+.03, q[2]-.02), A(rr)*.7)); g = lambda p: np.maximum(f(p), -ell(doi(p), (rr[0]*.5, q[1]-rr[1]*.85, q[2]-.03), (.045, .07, .035)))
            vv, tt = T_.luoi(g, A(q)-.4, A(q)+.4, .026, 2); vat_the(T('mui'), mesh(T('mui'), vv, tt, [vat_lieu('Mui_'+s.ma, cl, .22, phu_bong=.8)]), c, than)
        s._rieng(c, T, than)
        if hasattr(S, 'them'): S.them(c, root, than, ham, kh, s.mz)
        return root

    def _rang(s, c, T, root, than, ham, kh):
        S = s.s; m = s.m; R = S.rang; mz = s.mz; ho = s.ho; tam = A(m['tam']); ngoai = R.get('ngoai', 0); rt, rd = [], []
        def vien(a, dz, ra=0.):
            k = np.linspace(.05, 2.6, 300); P = np.stack([tam[0]+k*sin(a), tam[1]-k*cos(a), 0*k], 1); P[:, 2] = mz(P)+dz; j = np.flatnonzero(S.H(P) < -.075+ngoai+ra); return P[j[-1]] if len(j) else None
        lim = pi/2+np.arctan2(m['tam'][1]*-1+s.bl-.24, .85); aa = A([(x, *p) for x in np.linspace(-lim, lim, 240) for p in [vien(x, 0)] if p is not None]).reshape(-1, 4); aa, PP = aa[:, 0], aa[:, 1:]; dd = np.r_[0, np.cumsum(np.linalg.norm(np.diff(PP, axis=0), axis=1))]
        if hasattr(S, 'xep_rang'): rt, rd = S.xep_rang(vien, aa, dd)
        else:
            an = np.interp(np.linspace(0, dd[-1], R['n']*2+1), dd, aa); P_ = [vien(x, 0) for x in an]; rong_r = np.median(np.linalg.norm(np.diff(A(P_), axis=0), axis=1))
            for i, (a, p) in enumerate(zip(an, P_)):
                len_ = i % 2 == 0; h = R['cao']; nanh = abs(i-R['n']) in ((3, 4) if s.kc in ('ho', 'soi') else (2, 7, 8, 13) if s.kc == 'sau' else ())
                if nanh: h = R['nanh'] if len_ else R['cao']*1.25
                if nanh and len_: p = vien(a, 0, .085)
                h *= .78+.22*cos(a) if s.kc != 'sau' else (.85+.12*(i % 3)); g = T_.tien_rang(h+.10, rong_r*(1.12 if R.get('vuong') else .98)*(1.12 if nanh else 1), R.get('vuong')); vv = g[0]@A([[cos(a), sin(a), 0], [-sin(a), cos(a), 0], [0, 0, 1]])
                if len_: rt.append((vv*(1, 1, -1)+p+A((0, 0, ho+.10)), [list(q)[::-1] for q in g[1]]))
                else: rd.append((vv+p-A((0, 0, ho+.10)), g[1]))
        S._khoe = s.khoe; ng = vat_lieu('Rang', (.95, .94, .90), .25, phu_bong=.5)
        for t_, q_, ch, vt in (('rang_tren', rt, than, (0, 0, 0)), ('rang_duoi', rd, ham, -kh)):
            if q_: o = nhom(T(t_), q_, [ng], c, ch, vi_tri=vt); v = np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co', v); T_.bieu_cam(o, v.reshape(-1, 3), S, mz, root, ch is ham, True)
        if getattr(S, 'mo_rieng', None): return      # mỏ cò, mỏ quặp hẹp, không chứa nổi lưỡi
        y0, y1 = m['yt']+min(.42, .55*(s.bl-m['yt'])), s.bl-.1; z0 = m['z']-.13; L = ong([(0, y1, float(mz(A([[0, y1, 0.]]))[0])-.2), (0, (y0+y1)/2, z0+m['cong']*.35), (0, y0, z0)], np.interp(np.arange(17), [0, 11, 16], [.15, .15, .05]), 12); z_ = L[0][:, 2].mean()
        vat_the(T('luoi'), mesh(T('luoi'), (L[0]-A((0, 0, z_)))*(1.6*m.get('luoi', 1.)*(1 if s.W is None else min(1, s.W/.55)), 1, .55)+A((0, 0, z_-.03)), L[1], [vat_lieu('Luoi', (.62, .10, .12), .32, phu_bong=.5)]), c, ham, vi_tri=-kh)

    def _rieng(s, c, T, than):
        """Sừng tê, ria hổ, ngà voi, râu côn trùng: những thứ không có trong bảng của tu_tao_nv."""
        g = s.g; V = lambda x, m, *a, **k: vat_lieu(f'{x}_{s.ma}', m, *a, **k)
        if s.kc == 'te':
            nhom(T('sung'), [ong([(0, -1.85, 2.40), (0, -2.16, 2.78), (0, -2.22, 3.18), (0, -2.10, 3.62)], np.interp(np.arange(25), [0, 3, 24], [.27, .24, .008]), 18), ong([(0, -1.42, 2.80), (0, -1.55, 3.02), (0, -1.55, 3.30)], np.interp(np.arange(17), [0, 16], [.17, .008]), 14)], [V('Sung', (.30, .22, .15), .35, phu_bong=.3)], c, than)
            nhom(T('vong_sung'), [ong([(0, -2.02, 2.60), (0, -2.09, 2.68)], .245, 20), ong([(0, -2.10, 2.72), (0, -2.14, 2.78)], .228, 20)], [V('VongVang', (.95, .58, .12), .22, 1.)], c, than)
        if s.kc == 'ho':
            ds = []; rr = np.random.RandomState(1)
            for sg in (-1, 1):
                for i in range(4): a = A((sg*.52, -1.68+.04*i, 2.26-.06*i)); b = a+A((sg*(.55+.1*rr.rand()), .12, .16-.10*i)); ds.append(ong([a, (a+b)/2+A((0, -.03, .05)), b], np.interp(np.arange(17), [0, 16], [.011, .003]), 5))
            nhom(T('ria'), ds, [V('Ria', (.9, .88, .82), .4)], c, than)
        if s.voi and g['nga'] > 0:
            ds = [ong([(sg*.36, -1.42, 2.10), (sg*.45, -1.85, 1.92), (sg*.44, -2.02-.35*g['nga'], 2.00+.12*g['nga'])], np.interp(np.arange(17), [0, 16], [.105, .018]), 14) for sg in (-1, 1)]; nhom(T('nga'), ds, [V('Nga', (.93, .89, .78), .28, phu_bong=.4)], c, than)
        if g['rau'] in ('tron', 'cong'):
            q0 = cham(s.s.H, (.30, -.78, 5), (0, 0, -1)); ds, dk = [], []
            if q0 is not None:
                for sg in (-1, 1):
                    M = A((sg, 1, 1)); b = q0+A((0, 0, -.06))
                    if g['rau'] == 'dai': ds.append(ong(KN_.rau_dai(q0, M), np.interp(np.arange(25), [0, 24], [.050, .014]), 8)); dk.append(cau(.06, b*M, 12)); continue
                    P = [b*M, (b+A((.10, -.10, .42)))*M, (b+A((.34, -.34, .74)))*M]; ds.append(ong(P, np.interp(np.arange(17), [0, 16], [.050, .034]), 8)); dk.append(cau(.115, P[-1], 14) if g['rau'] == 'tron' else ong([P[-1], P[-1]+A((sg*.10, -.16, .10)), P[-1]+A((sg*.10, -.30, .02))], np.interp(np.arange(17), [0, 8, 16], [.05, .085, .02]), 8))
                nhom(T('rau'), ds, [V('Rau', s.s.c3, .5)], c, than); nhom(T('dau_rau'), dk, [V('DauRau', s.s.cb, .4)], c, than)


# ───────────────────────── thân ─────────────────────────
class Than:
    """Bộ gom: khối nặn, khớp, xương, lớp màu, áo quần, vật gắn cứng."""
    def __init__(s):
        s.khoi, s.duoi, s.khop, s.cha, s.xuong, s.lop, s.ao, s.gan, s.da_them, s.tam, s.lung_diem = [], [], {}, {}, [], [], [], [], [], [], []
        s.kt = s.k4 = s.bung_f = s.moc_mau = s.co_day = s.vay = s.goc_canh = s.vo = s.canh4 = s.mat_phu = None; s.kq_them, s.chan_them = {}, {}; s.dau_ngon, s.vuot_chan = [], []
    def noi(s, ten, cha, p): s.khop[ten] = tuple(float(x) for x in p); s.cha[ten] = cha
    def hai(s, ten, cha, p):
        for d, sg in (('_T', 1), ('_P', -1)): s.noi(_ben(ten, d), _ben(cha, d) if s.cap_doi(cha) else cha, (sg*p[0], p[1], p[2]))
    def cap_doi(s, cha): return _ben(cha, '_T') in s.khop
    def moc(s, ten, a, b, r, doi_=False):
        """Xương để chia trọng số: đoạn thẳng từ a tới b, da quanh nó dày chừng r."""
        a, b = A(a, float), A(b, float)
        for d, sg in ((('_T', 1), ('_P', -1)) if doi_ else (('', 1),)): s.xuong.append((_ben(ten, d) if d else ten, a*(sg, 1, 1), b*(sg, 1, 1), r))


def _ben(ten, d):
    """'ngon_tro_1' + '_T' -> 'ngon_tro_T_1'."""
    k = ten.rsplit('_', 1); return f'{k[0]}{d}_{k[1]}' if k[-1].isdigit() else ten+d


def tay_nam_ngon(B, co, r, to, kieu):
    """Bàn tay bốn ngón ngửa ngang, lòng úp xuống, ngón hướng +X. co: cổ tay. Trả về hàm khoảng cách trên |x|."""
    c = A(co, float); f = []; mang = kieu == 'mang'; rn = .0195*to*(1.08 if kieu != 'mang' else .72); L = .072*to*(1 if not mang else 1.25); g = c+A((.075*to, 0, 0))
    f.append(lambda p: ell(p, c+A((.052*to, -.002, 0)), (.064*to, .062*to, .036*to)))
    for ten, dy, goc, dai in (('ngon_tro', -.043, -.22, .96), ('ngon_giua', 0., 0., 1.06), ('ngon_ut', .043, .22, .90)):
        a = g+A((0, dy*to, 0)); u = A((cos(goc), sin(goc), -.03)); m, b = a+u*L*.52*dai, a+u*L*dai; f.append((lambda a, m: lambda p: cap(p, a, m, rn, rn*1.04))(a, m)); f.append((lambda m, b: lambda p: cap(p, m, b, rn*1.04, rn*(.92 if not mang else 1.25)))(m, b))
        if mang: f.append((lambda b: lambda p: ell(p, b, (rn*1.75, rn*1.75, rn*1.2)))(b))
        B.hai(ten+'_1', 'ban_tay', a); B.hai(ten+'_2', ten+'_1', m); B.moc(ten+'_1', a, m, rn, True); B.moc(ten+'_2', m, b, rn, True)
        B.dau_ngon.append((ten+'_2', b, u, rn))
    a = c+A((.030*to, -.050*to, -.006*to)); u = A((.62, -.76, -.14)); u /= np.linalg.norm(u); m, b = a+u*L*.50, a+u*L*.88; f.append(lambda p: cap(p, a-u*.02*to, m, rn*1.1, rn*1.08)); f.append(lambda p: cap(p, m, b, rn*1.08, rn*.95))
    B.hai('ngon_cai_1', 'ban_tay', a); B.hai('ngon_cai_2', 'ngon_cai_1', m); B.moc('ngon_cai_1', a, m, rn, True); B.moc('ngon_cai_2', m, b, rn, True); B.dau_ngon.append(('ngon_cai_2', b, u, rn)); B.tam.append((c+A((.09*to, 0, 0)), .12*to, 1.75))
    k = .010*to
    def mang_(p): q = p-g; return np.maximum(np.maximum(abs(q[:, 2]+.002)-.007*to, np.hypot(q[:, 0]+.03*to, q[:, 1])-.078*to), .9*abs(q[:, 1])-.42*(q[:, 0]+.10*to))
    return (lambda p: smin(k, smin(.02*to, f[0](p), f[-2](p), *(h(p) for h in f[1::3 if mang else 2][:3])), *(h(p) for h in f[1:]), *([mang_(p)] if mang else [])))


def ban_chan(B, x, y, z, to, kieu):
    """Bàn chân đặt trên đất. (x, y, z) là cổ chân. Trả về hàm trên |x|."""
    B.hai('co_chan', 'goi', (x, y, z)); yt = y-.085*to; B.hai('mui_chan', 'co_chan', (x*1.04, yt, .030*to)); B.moc('co_chan', (x, y+.01, z*.7), (x*1.03, yt+.012, .035*to), .05*to, True)
    san = lambda d, p, k=.018: smax(k, d, -p[:, 2]+.001)
    if kieu == 'chim':      # ba ngón có màng
        ds = [(A((x+dx*to, y-dl*to, .016)), A((dx, -dl, 0))) for dx, dl in ((-.050, .130), (.018, .15), (.085, .118))]; B.moc('mui_chan', (x, yt, .015), (x, yt-.07*to, .015), .03*to, True)
        def f(p):
            d = smin(.018, cap(p, (x, y, z), (x, y-.012, .022), .022*to, .025*to), *[cap(p, (x, y, .018), b, .020*to, .0165*to) for b, _ in ds], cap(p, (x, y, .018), (x, y+.05*to, .016), .02*to, .015*to)); q = p-A((x, y, 0)); r = np.hypot(q[:, 0], q[:, 1])
            return smin(.01, d, np.maximum.reduce([abs(p[:, 2]-.012)-.009, r-.115*to, q[:, 1]+1.75*abs(q[:, 0]-.018*to)]))
        return lambda p: san(f(p), p, .006)
    B.moc('mui_chan', (x*1.04, yt-.01, .035*to), (x*1.06, yt-.065*to, .035*to), .05*to, True)
    if kieu == 'mong':      # móng guốc chẻ đôi
        def f(p): u = p-A((x*1.04, y-.045*to, 0)); d = ell4_(u, (0, 0, .050*to), (.072*to, .105*to, .058*to)); return np.maximum(d, -cap(u*(1, 1, .5), (0, -.13*to, .0), (0, -.06*to, .02), .010*to, .004))
        return lambda p: san(f(p), p)
    if kieu == 'mang':
        ds = [(-.052, .155), (.018, .185), (.092, .150)]
        def f(p):
            q = p-A((x, y, 0)); return smin(.02, ell(q, (0, -.03*to, .034*to), (.050*to, .085*to, .036*to)), *[cap(q, (dx*.3*to, -.03*to, .024), (dx*to, -dl*to, .016), .022*to, .017*to) for dx, dl in ds], *[ell(q, (dx*to, -dl*to, .017), (.030*to, .030*to, .018)) for dx, dl in ds],
                        np.maximum.reduce([abs(q[:, 2]-.013)-.009, np.hypot(q[:, 0], q[:, 1])-.145*to, q[:, 1]+1.35*abs(q[:, 0])-.01]))
        return lambda p: san(f(p), p, .006)
    ngon = [(-.045, .118), (.002, .130), (.047, .117)]
    def f(p):
        q = p-A((x*1.04, y, 0)); d = smin(.03, ell(q, (0, -.035*to, .046*to), (.074*to, .108*to, .056*to)), ell(q, (0, .018*to, .05*to), (.062*to, .062*to, .058*to)))
        return smin(.010*to, d, *[ell(q, (dx*to, -dl*to, .034*to), (.0275*to, .034*to, .034*to)) for dx, dl in ngon])
    B.vuot_chan = [((sg*(x*1.04+dx*to), y-(dl+.026)*to, .034*to), '_T' if sg > 0 else '_P') for dx, dl in ngon for sg in (-1, 1)]
    return lambda p: san(f(p), p)


def ell4_(p, c, r, n=3.): q = abs(p-A(c))/A(r, float); return ((q**n).sum(1)**(1/n)-1)*min(r)


DUOI = {  # đường giữa (theo cỡ), bán kính từng điểm
    'dai': ([(0, 0, 0), (0, .13, .015), (0, .26, .07), (0, .35, .18), (0, .37, .32)], (.036, .030, .028, .027, .024)),
    'su_tu': ([(0, 0, 0), (0, .13, -.03), (0, .26, -.02), (0, .36, .08), (0, .39, .22)], (.032, .024, .021, .020, .020)),
    'xu': ([(0, 0, 0), (0, .11, .03), (0, .22, .10), (0, .31, .22), (0, .33, .38)], (.045, .075, .105, .100, .020)),
    'cut': ([(0, 0, 0), (0, .02, .005), (0, .04, .010), (0, .055, .015), (0, .07, .02)], (.05, .058, .062, .062, .058)),
    'to': ([(0, -.04, 0), (0, .16, -.09), (0, .34, -.17), (0, .52, -.20), (0, .70, -.17)], (.125, .098, .070, .045, .014)),
    'ngua': ([(0, 0, 0), (0, .07, .02), (0, .13, -.06), (0, .15, -.20), (0, .15, -.36)], (.030, .045, .055, .055, .015)),
    'bo': ([(0, 0, 0), (0, .06, .0), (0, .10, -.10), (0, .115, -.22), (0, .12, -.33)], (.026, .021, .017, .017, .028)),
    'quat': ([(0, 0, 0), (0, .06, .03), (0, .12, .06), (0, .17, .085), (0, .22, .11)], (.05, .05, .05, .045, .04)),
    'ga': ([(0, 0, 0), (0, .06, .07), (0, .12, .13), (0, .19, .17), (0, .26, .15)], (.04, .05, .05, .045, .03)),
    'xoan': ([(0, -.02, 0), (.0, .035, .0), (.032, .06, .035), (.0, .075, .066), (-.028, .09, .036)], (.022, .020, .018, .017, .014)),
}

DUOI.update(K_.DUOI)


def them_duoi(B, kieu, goc, t, cha='hong', nang=0.):
    if kieu == 'khong': return
    if kieu == 'cong': B.cong = True; kieu, t = 'quat', .8
    P, R = DUOI[kieu]; P = A(P)*t; R = A(R)*(t if kieu != 'to' else t**.8); c, k = cos(nang), sin(nang); P = np.stack([P[:, 0], P[:, 1]*c-P[:, 2]*k, P[:, 1]*k+P[:, 2]*c], 1)+A(goc)
    q = np.linspace(0, 4, 13); m = [np.interp(q, range(5), P[:, i]) for i in range(3)]; Q = np.stack(m, 1)
    for _ in range(2): Q[1:-1] = (Q[:-2]+2*Q[1:-1]+Q[2:])/4
    Rq = np.interp(q, range(5), R)
    if kieu == 'quat':
        L = [(A((x*.20, P[0][1]-.01, P[0][2])), A((x*.62, P[0][1]+.10*t, P[0][2]+.05*t)), A((x*1.05, P[-1][1]-.45*abs(x), P[-1][2]-.10*abs(x)))) for x in A((-.13, -.068, 0, .068, .13))*t]; K = A((1, 1, 2.2)); f = lambda p: smin(.010, *[g for a, b, c_ in L for g in (cap(p*K, a*K, b*K, .034*t, .040*t), cap(p*K, b*K, c_*K, .040*t, .031*t))])/1.6
    elif kieu == 'ga':      # lông đuôi gà trống: nhiều lông dài cong vồng
        L = [[A(goc)+t*A((x*k**.8, .33*sin(a)*k, .36*cos(a)*k-.17*k**3*sin(a))) for k in (0, .25, .5, .75, 1.)] for x, a in ((0, .30), (.045, .65), (-.045, .65), (.055, 1.0), (-.055, 1.0), (.0, 1.3))]; f = lambda p: smin(.008, *[cap(p, a, b, x*t, y*t) for l in L for a, b, x, y in zip(l, l[1:], (.030, .032, .030, .024), (.032, .030, .024, .010))])
    else: f = lambda p: smin(.012, *[cap(p, Q[i], Q[i+1], Rq[i], Rq[i+1]) for i in range(12)])
    if kieu == 'su_tu': f0 = f; f = lambda p: smin(.02, f0(p), ell(p, P[-1]+A((0, .0, .03*t)), (.045*t, .045*t, .075*t)))
    if kieu == 'bo': f0 = f; f = lambda p: smin(.02, f0(p), ell(p, P[-1], (.036*t, .036*t, .07*t)))
    B.duoi.append(f); B.f_duoi = f; B.p_duoi = P; B.kieu_duoi = kieu
    for i in range(4): B.noi(f'duoi_{i+1}', f'duoi_{i}' if i else cha, P[i]); B.moc(f'duoi_{i+1}', P[i], P[i+1], R[i]*.8)


def doc_duoi(B, p):
    """Vị trí 0..4 dọc đuôi."""
    P = B.p_duoi; d = np.stack([np.linalg.norm(p-(a+np.clip(((p-a)@(b-a))/((b-a)@(b-a)), 0, 1)[:, None]*(b-a)), axis=1) for a, b in zip(P, P[1:])], 1); i = d.argmin(1); a, b = P[i], P[i+1]; return i+np.clip(((p-a)*(b-a)).sum(1)/((b-a)**2).sum(1), 0, 1)


# ───────────────────────── khung hai chân ─────────────────────────
def hai_chan(B, g, D, chim=False, trung=False):
    """Đứng thẳng, tay dang ngang. D(k, c, goc): hàm tạo đầu."""
    S = g['cao']/1.5; F = {}; B.dau_ngon = []; B.vuot_chan = []; cd, bo, tay, to = g['chan_dai'], g['than_beo'], g['tay_dai'], g['tay_chan_to']; k = .268*g['dau_to']; B.S = S; tr_ = trung
    zh = .20+.20*cd; zg, zc = .075+(zh-.075)*.50, .072; dt = .40*g['than_dai']; zv = zh+dt*.80; zn = zh+dt; xh = .078*(.6+.4*bo); xv = .128*(.72+.28*bo); bung = g['bung']
    ra = (.052 if not chim else .040)*to; rl = (.066 if not chim else .023)*to; La = (.185 if not chim else .165)*tay
    B.noi('hong', None, (0, 0, zh+.02)); B.noi('lung', 'hong', (0, .0, zh+dt*.28)); B.noi('nguc', 'lung', (0, 0, zh+dt*.58)); B.noi('co', 'nguc', (0, 0, zn-.03)); B.noi('dau', 'co', (0, 0, zn+.035))
    F['than'] = lambda p: smin(.09, ell(p, (0, .005, zh+dt*.30), (.165*bo, .140*bo+.02*bung, dt*.50+.035)), ell(p, (0, -.035*bung, zh+dt*.30), (.140*bo, .13*bo+.05*bung, dt*.40)), cap(p, (0, 0, zh+dt*.45), (0, 0, zn-.03), .118*(.55+.45*bo), .092*(.7+.3*bo)), cap(p, (0, 0, zn-.05), (0, 0, zn+.06), .085, .085))
    v, kh, ct = A((xv, 0, zv)), A((xv+La, .012, zv)), A((xv+2*La, 0, zv)); B.hai('vai', 'nguc', v); B.hai('khuyu', 'vai', kh); B.hai('co_tay', 'khuyu', ct); hx = .040*to; B.hai('ban_tay', 'co_tay', ct+A((hx, 0, 0)))
    B.moc('vai', v, kh, ra, True); B.moc('khuyu', kh, ct, ra*.9, True); B.moc('co_tay', ct, ct+A((hx, 0, 0)), ra*.75, True); B.moc('ban_tay', ct+A((hx, 0, 0)), ct+A((.075*to, 0, 0)), ra*.8, True)
    canh = g['ban_tay'] == 'canh'
    if canh: F['tay'] = (KN_.canh_doi if g.get('kieu_canh') == 'mang' else canh_tay)(B, g, v, kh, ct, to, ra)
    else:
        ban = tay_nam_ngon(B, ct, ra, to*g['ban_tay_to'], g['ban_tay']); F['tay'] = lambda p: smin(.035, smin(.02, cap(p, v-A((.03, 0, 0)), kh, ra*1.10, ra), cap(p, kh, ct+A((.01, 0, 0)), ra, ra*.76)), ban(p))
    tf = to*g['ban_chan_to']; xf = max(xh+.008, (.084*tf+.013)/1.04); xh = max(xh, xf-.022); h, gl = A((xh, 0, zh)), A(((xh+xf)/2+.002, -.012, zg)); B.hai('hang', 'hong', h); B.hai('goi', 'hang', gl); bc = ban_chan(B, xf, .008, zc, tf, g['ban_chan']); cc = A((xf, .008, zc))
    B.moc('hang', h-A((0, 0, .02)), gl, rl*1.1, True); B.moc('goi', gl, cc, rl, True)
    F['chan'] = lambda p: smin(.03, smin(.02, cap(p, h, gl, rl*(1.32 if not chim else 2.2), rl), cap(p, gl, cc, rl, rl*(.86 if not chim else 1.))), bc(p))
    B.moc('hong', (0, 0, zh), (0, 0, zh+dt*.24), .13*bo); B.moc('lung', (0, 0, zh+dt*.28), (0, 0, zh+dt*.55), .13*bo); B.moc('nguc', (0, 0, zh+dt*.60), (0, 0, zn-.05), .10); B.moc('co', (0, 0, zn-.03), (0, 0, zn+.03), .085)
    d = D(k, (0, -.004, zn-.004), (0, -.50, 1.66)); d.khop = B.khop['dau']; zd = zh+dt*.30
    B.than_ = F; B.kt = dict(zh=zh, dt=dt, zv=zv, zn=zn, xv=xv, La=La, ct=ct, xh=xh, zg=zg, zc=zc, bo=bo, to=to, ra=ra, rl=rl, k=k, chim=chim, bung=bung)
    kd = g['duoi']; them_duoi(B, kd, (0, (.115+.03*(kd == 'to')*-1)*bo+(.02 if kd not in ('cut', 'xoan') else .035), zh+.055+(.03 if kd == 'to' else 0)), g['duoi_to']*(1. if kd != 'to' else (zh+.10)/.44), nang=rad(55) if g['trang_phuc'] == 'vay' and kd in ('ngua', 'bo') else 0.)
    kb = 1.28 if g['hoa_van'] == 'canh_cut' else 1.; B.bung_f = lambda p: np.maximum(ell(p, (0, -.17*bo-.03*bung, zd-.004), (.128*bo*kb, .15*kb, dt*.46*kb)), p[:, 1]+.02); B.moc_mau = dict(chan=lambda p: np.where((abs(p[:, 0]) < .25) & (p[:, 2] < zh), zc+.045-p[:, 2], -1), tay=lambda p: abs(p[:, 0])-ct[0]+.004)
    mv = ma_mau(g['mau_vuot'])
    if g['ban_chan'] == 'mong': B.lop.append((lambda p: buoc(.004, -.004, p[:, 2]-.060*to)*(p[:, 1] < .10), mv))
    if g['ban_chan'] == 'chim': B.lop.append((lambda p: buoc(.004, -.004, p[:, 2]-zh+.055)*(abs(p[:, 0]) < .3)*(B.bung_f(p) > .0)*(B.f_duoi(p) > .015 if B.duoi else 1), ma_mau(g['mau_mui']))); B.khong_long = [lambda p: p[:, 2]-zh+.055]
    if g['ban_tay'] == 'mong': B.lop.append((lambda p: buoc(.003, -.003, np.minimum.reduce([cap(doi(p), b-u*rn*.2, b+u*.03, rn*1.22, rn*1.22) for _, b, u, rn in B.dau_ngon])), mv))
    for i, z in enumerate(np.linspace(zn-.05, zh+dt*.18, 5)): B.lung_diem.append(('nguc' if z > zh+dt*.56 else 'lung' if z > zh+dt*.26 else 'hong', (0, 0, z), (0, 1, .25), .052+.012*sin(i*.8)))
    gai_duoi(B); B.goc_canh = ('nguc', A((.045, .095*bo, zv-.03)), 1.)
    if g.get('tui_bung', 'khong') != 'khong': K_.tui_bung(B, g)
    if g.get('nga_truoc', 0) or g.get('co_dai', 0): K_.nga(B, g, d, chim)
    return d


def gai_duoi(B):
    if B.duoi and B.kieu_duoi == 'to':
        for i in range(4):
            for t in (.15, .65): a, b = B.p_duoi[i], B.p_duoi[i+1]; u = b-a; n = A((0, -u[2], u[1])); n = n/np.linalg.norm(n)*(1 if n[2] >= 0 else -1); B.lung_diem.append((f'duoi_{i+1}', a+u*t, n, .056-.0055*(2*i+t*2)))


def canh_tay(B, g, v, kh, ct, to, ra):
    """Cánh chim thay cho tay: bẹt theo mặt ngang, ba lông lớn ở chót nằm chỗ ba ngón, lông xoè ra sau."""
    for ten, dx, dy in (('ngon_tro', .125, .005), ('ngon_giua', .105, .062), ('ngon_ut', .06, .108)):
        a = ct+A((.03*to, dy*.45*to, 0)); b = ct+A((dx*to, dy*to, -.004)); m = (a+b)/2; B.hai(ten+'_1', 'ban_tay', a); B.hai(ten+'_2', ten+'_1', m); B.moc(ten+'_1', a, m, .02, True); B.moc(ten+'_2', m, b, .02, True)
    K = A((1, 1, 2.1)); n = 6; vt = v*K; L = [(v+(ct-v)*t+A((0, .01, 0)), v+(ct-v)*min(1.02, t+.10)+A((0, (.150-.035*t)*to, -.004))) for t in np.linspace(.22, .98, n)]
    chot = [(ct, ct+A((x*to, y*to, -.004))) for x, y in ((.125, .005), (.105, .062), (.06, .108))]; B.tam.append((ct+A((0, .05, 0)), .2*to, 1.35))
    return lambda p: smin(.018, *[cap(p*K, a*K, b*K, r0*to, r1*to) for a, b, r0, r1 in [(v-A((.03, 0, 0)), kh, .062, .058), (kh, ct, .058, .050)]+[(a, b, .040, .030) for a, b in L]+[(a, b, .042, .026) for a, b in chot]])/1.55


# ───────────────────────── hoa văn thân ─────────────────────────
def hoa_van_than(B, g, S, d_dau, d_than):
    """Trả về hàm lớp màu của thân, cùng bộ màu với đầu."""
    hv = g['hoa_van']; c1, c2, c3 = S.c1, S.c2, S.c3; L = []; kc = g['dau_rieng']; hv = {'ho': 'soc', 'sau': 'mang', 'soi': 'tron', 'te': 'tron'}.get(kc, hv); r = np.random.RandomState(4); bung = B.bung_f; ngoai = lambda p: buoc(-.004, .012, bung(p)) if bung else np.ones(len(p)); T = lambda f, m: L.append((f, m)); K = B.kt
    if hv == 'dom': P = A(list(B.khop.values())); C = r.uniform(P.min(0)-.16, P.max(0)+.16, (22000, 3)); C = C[abs(d_than(C)) < .035]; giu = []; [giu.append(q) for q in C if all(np.linalg.norm(q-k) > .078 for k in giu)]; cay = cKDTree(A(giu)) if giu else None; Rd = r.uniform(.015, .027, max(1, len(giu)))
    if hv in ('soc',) and K:
        def soc(p): q = doi(p); w = nhieu(p, 5., 3); tay = q[:, 0] > K['xv']+.04; v = np.sin(74*q[:, 0]+2*w)-.30; chan = p[:, 2] < K['zh']-.02; u = np.sin(78*p[:, 2]+2.2*w+9*q[:, 0])-.25; u = np.where(chan, u, u-.9*buoc(.05, -.05, p[:, 1]+.02)); v = np.where(tay, v, u); return buoc(-.12, .12, v)*ngoai(p)*(q[:, 0] < K['ct'][0]-.02)*(p[:, 2] > K['zc']+.05)
        T(soc, c3)
    if hv == 'soc' and B.k4:
        Q = B.k4
        def soc4(p): w = nhieu(p, 5., 3); chan = p[:, 2] < Q['zc']; v = np.where(chan, np.sin(70*p[:, 2]+2*w)-.2, np.sin(Q['soc']*p[:, 1]+1.8*w+5*abs(p[:, 2]-Q['zb']))-Q.get('soc_day', .30)); return buoc(-.12, .12, v)*ngoai(p)*(p[:, 2] > Q.get('mong', 0))
        T(soc4, c3)
    if hv == 'dom' and cay is not None: T(lambda p: (lambda k: buoc(.003, -.003, k[0]-Rd[k[1]]))(cay.query(p))*ngoai(p), c3)
    if hv in ('mang', 'vach_tran'): T(lambda p: buoc(.08, .15, nhieu(p+A((.35, .1, .2)), 4.2 if kc == 'khong' else 7., 11)-(.0 if hv == 'mang' else .12))*ngoai(p), c3)
    if hv == 'vanh_mat' and K: T(lambda p: np.maximum.reduce([buoc(-.006, .006, abs(p[:, 0])-K['xv']*.62)*(p[:, 2] > K['zv']-.12), buoc(.006, -.006, abs(p[:, 2]-K['zv']-.01-.25*p[:, 1])-.058), buoc(.006, -.006, p[:, 2]-K['zh']+.055-.35*abs(p[:, 0]))*(abs(p[:, 0]) < .3)]), c3)
    if hv in ('ngua_van', 'da_giac') and getattr(B, 'hv_rieng', None): T(lambda p: B.hv_rieng(p)*(ngoai(p) if hv == 'da_giac' else 1), c3); bung = bung if hv == 'da_giac' else None
    if hv == 'than_sam':
        bung = None; T(K_.than_sam(B, d_dau), c3)
        if B.duoi: T(lambda p: buoc(.012, .004, B.f_duoi(p)), c2)
    if hv == 'lung': T(lambda p: buoc(-.01, .01, (B.lung_f(p) if hasattr(B, 'lung_f') else p[:, 1]-.035 if not B.k4 else p[:, 2]-B.k4['zb']-.03)-.02*nhieu(p, 5, 4)), c3)
    if bung: T(lambda p: buoc(.004, -.004, bung(p)), c2)
    if g['tat'] != 'khong' and B.moc_mau:
        m = {'phu': c2, 'hoa_van': c3}[g['tat']]
        for k in B.moc_mau: T((lambda f: lambda p: buoc(-.004, .004, f(p)))(B.moc_mau[k]), m)
    if B.duoi:
        fd = B.f_duoi; o = lambda p: buoc(.012, .004, fd(p))
        if hv in ('soc', 'mat_na'): T(lambda p: o(p)*buoc(-.1, .1, np.sin(9.5*doc_duoi(B, p))-.1), c3)
        if B.kieu_duoi in ('su_tu', 'bo', 'ngua'): T(lambda p: o(p)*buoc(-.02, .02, doc_duoi(B, p)-(3.35 if B.kieu_duoi != 'ngua' else .35)), S.cb)
        elif B.kieu_duoi == 'ga': T(lambda p: o(p)*buoc(-.02, .02, doc_duoi(B, p)-.25), c3)
        elif g['chop'] or kc == 'ho': T(lambda p: o(p)*buoc(-.02, .02, doc_duoi(B, p)-3.05+.12*np.sin(14*p[:, 0]/.08)), c3 if B.kieu_duoi != 'xu' else c2)
    for f, m in B.lop: T(f, m)
    return lambda p: [(f(p), m) for f, m in L]


# ───────────────────────── áo quần ─────────────────────────
# Khoảng vóc đã kiểm mặc váy kín khi đứng, ngồi, chạy, nhảy, lộn (kiem_vay_thu.py). Chân dài hơn thì lúc thụp xuống gót còn chọc qua lưng váy. Ngoài khoảng này váy đổi thành yếm và app nhắc.
VAY_VOC = dict(than_beo=(.85, 1.35), than_dai=(1., 1.4), bung=(0, 1), chan_dai=(1., 1.05), tay_chan_to=(.75, 1.3), ban_chan_to=(.8, 1.25), nga_truoc=(0, 0))


def mac_vay_duoc(g):
    """Váy may theo thân nên vừa mọi vóc trong khoảng đã kiểm, không đòi khớp từng số với một mẫu có sẵn. Chuột túi bế con trước bụng và chim (trường co_dai chỉ loài chim có) thì chưa mặc được; thân ngả trước, chân quá to so với thân cũng chưa."""
    return 'co_dai' not in g and g.get('tui_bung', 'khong') == 'khong' and g['tay_chan_to'] <= 1.15*g['than_beo'] and all(a-1e-6 <= g.get(k, a) <= b+1e-6 for k, (a, b) in VAY_VOC.items())


def mac_ao(B, g):
    """Áo quần phồng lên từ chính da nên không bao giờ thủng: (vùng âm bên trong, dày, màu)."""
    k = g['trang_phuc']; K = B.kt
    if k == 'khong' or not K: return
    a, q = ma_mau(g['mau_ao']), ma_mau(g['mau_quan'])
    if k == 'vay' and not mac_vay_duoc(g): k, q, B.doi_ao = 'yem', a, 'yem'      # người kể tả màu váy bằng mau_ao nên yếm thay váy mang đúng màu đó
    n0 = len(B.ao); nga, nguoc = (_thang(B) if getattr(B, 'nga', False) else (None, None)); zh, dt, xv, La, zn, zg, zc, to, zv = (K[x] for x in ('zh', 'dt', 'xv', 'La', 'zn', 'zg', 'zc', 'to', 'zv')); eo = zh+dt*.30; ax = lambda p: abs(p[:, 0]); M = np.maximum.reduce; tay_ = K['ct'][0] if B.kt.get('chim') else 9
    khong_duoi = (lambda p: .022-B.f_duoi(nguoc(p) if nga else p)) if B.duoi and B.kieu_duoi != 'to' else (lambda p: -9.)
    if B.duoi and B.kieu_duoi == 'to' and (nga or k == 'vay'):      # đuôi to liền mông: đồ chỉ trùm tới gốc đuôi, không thành ống quần dọc đuôi
        def khong_duoi(p): x = nguoc(p) if nga else p; return np.where(B.f_duoi(x) < .05, (doc_duoi(B, x)-.45)*.12, -9.)
    def ao(day, tay_dai, lau=.0, col=a, cd=.012, suon=0.): B.ao.append((lambda p: M([eo-lau-p[:, 2], ax(p)-np.where(p[:, 2] < zv-.09, max(xv+tay_dai, suon), xv+tay_dai), p[:, 2]-(zn-.012-.10*np.maximum(0, -p[:, 1]))-9*(ax(p) > .16), np.broadcast_to(khong_duoi(p), len(p))]), day, col))
    def quan(xuong, tren=eo+.012, col=q, day=.013): B.ao.append((lambda p: M([p[:, 2]-tren, xuong-p[:, 2], ax(p)-.34, np.broadcast_to(khong_duoi(p), len(p))]), day, col))
    ngan = La*.62; dui = zg+.035; dai = zc+.050
    if B.kt.get('chim'): ngan = min(ngan, La*.35)
    if k == 'ao_thun': ao(.013, ngan)
    elif k == 'quan_dui': quan(dui)
    elif k == 'ao_quan': quan(dui); ao(.017, ngan, .02)
    elif k == 'the_thao':
        quan(dui); ao(.017, ngan*.55, .02); B.ao.append((lambda p: M([abs(ax(p)-(xv+ngan*.55)+.008)-.007, abs(p[:, 2]-zv)-.09]), 0, q)); B.ao.append((lambda p: M([abs(p[:, 2]-(zh+dt*.56))-.016, ax(p)-xv*.98]), 0, q))
    elif k == 'yem':
        ao(.012, ngan, .0, ma_mau(g['mau_phu_kien'])); quan(dai); zb = zh+dt*.66; B.ao.append((lambda p: M([p[:, 2]-zb, eo-.02-p[:, 2], ax(p)-.075, p[:, 1]]), .017, q))
        B.ao.append((lambda p: M([abs(ax(p)-.062-.12*np.maximum(0, p[:, 2]-zb))-.013, zb-.02-p[:, 2], p[:, 2]-zn+.02, -9*np.ones(len(p))]), .017, q)); B.khuy = (.056, zb-.018)
    elif k == 'ba_ba': quan(dai); ao(.016, La*1.72, .042); B.ao.append((lambda p: M([ax(p)-.0035, eo-.042-p[:, 2], p[:, 2]-zn, p[:, 1]]), 0, tuple(.35*x for x in a))); B.khuy = (0, None)
    elif k == 'khoac':
        quan(dai); ao(.022, La*1.75, .04); B.ao.append((lambda p: M([ax(p)-.045-.16*np.maximum(0, p[:, 2]-eo), eo-.02-p[:, 2], p[:, 2]-zn, p[:, 1]]), -.014, ma_mau(g['mau_phu_kien'])))
    elif k == 'vay':
        ao(.014, ngan*.6, .055, suon=.165*K['bo']+.04); z0, z1 = eo+.03, zg+.02; B.vay = V = vay_thu.Khuon(B, z0, z1, eo-.055); vay_thu.them_khop(B, V)      # váy là tấm lưới riêng may quanh thân (_may_vay), không nặn chung với da nên không thủng
        B.ao.insert(0, (lambda p: M([dui-p[:, 2], p[:, 2]-z0+.02, V.trong(p)*.86]), .010, tuple(.86*x for x in q)))      # quần trong cùng tông màu, dài gần gối, kín cả chỗ gốc đuôi: váy bay kiểu nào cũng kín
        B.ao.insert(1, (lambda p: M([eo-.095-p[:, 2], p[:, 2]-z0+.02, V.trong(p)*.86-.05, np.broadcast_to(khong_duoi(p), len(p))]), .010, q))      # cạp váy ôm sát da: chỗ áo gặp váy không hở da
    elif k == 'giap':
        quan(dui, col=tuple(.4*x for x in q)); ao(.020, La*.30, .0); zg_ = zh+dt*.30; B.ao.append((lambda p: M([abs(p[:, 2]-zg_)-.017, ax(p)-.3]), .026, q)); B.ao.append((lambda p: M([abs(ax(p)-(xv+La*1.55))-.035, abs(p[:, 2]-zv)-.09]), .012, a)); B.ao.append((lambda p: M([abs(ax(p)-(xv+La*.27))-.010, abs(p[:, 2]-zv)-.09]), .024, q))
    if nga: B.ao[n0:] = [((lambda p, f=f: f(nga(p))), day, m) for f, day, m in B.ao[n0:]]; B.khuy = None      # thân ngả trước: áo may theo thân đã dựng thẳng


def _thang(B):
    """Thân ngả trước (con_can.nga): hàm đưa điểm phần thân trên về dáng đứng thẳng, và hàm ngược lại; chân giữ nguyên."""
    K = B.kt; zh, dt = K['zh'], K['dt']; P0 = A((0, 0, zh+.02)); C0, n = A(B.khop['hong']), A(B.khop['nguc']); u = (n-C0)/np.linalg.norm(n-C0); c, s = u[2], -u[1]; R = A([(1, 0, 0), (0, c, -s), (0, s, c)]); k = lambda p: buoc(zh+dt*.24, zh+dt*.42, p[:, 2])[:, None]
    return (lambda p: p*(1-k(p))+((p-C0)@R+P0)*k(p)), (lambda q: q*(1-k(q))+((q-P0)@R.T+C0)*k(q))


def _may_vay(B, g, c, T, da):
    """Tấm váy: lưới hai lớp quanh thân, đi theo tám nan và hông."""
    v, t, vien = B.vay.luoi(); C = np.where(vien[:, None], A(ma_mau(g['mau_phu_kien']), float), A(ma_mau(g['mau_quan']), float)); me = mesh(T('vay'), v, t, [da.data.materials[0]]); a = me.color_attributes.new('Mau', 'FLOAT_COLOR', 'CORNER'); a.data.foreach_set('color', np.c_[C.repeat(3, 0), np.ones(len(t)*3)].astype('f').ravel())
    N8 = vay_thu.chia(B.kt, v); B.da_them.append((vat_the(T('vay'), me, c), {**{f'phu_vay_{i}': N8[:, i] for i in range(8)}, 'hong': 1-N8.sum(1)}))


def phu_kien(B, g, c, T, V, d_da):
    """Đồ đeo cổ, đeo lưng, khuy: gắn cứng vào khớp, hoặc lưới riêng có khớp phụ."""
    K = B.kt if not getattr(B, 'nga', False) else None; p1, p2 = ma_mau(g['mau_phu_kien']), ma_mau(g['mau_phu_kien2']); k = g['deo_co']; ma = B.ma
    if K: zc_, r0 = K['zn']-.030, .112*(.75+.25*K['bo']); tr = (0, 0, 1.); R = np.eye(3); cho = A((0, 0, zc_)); khop = 'nguc'
    elif B.co_day: cho, tr, r0 = B.co_day; R = he(tr); khop = 'co'
    else: return
    def truoc(z, x=0.):      # điểm trên da phía trước ngực
        q = cham(d_da, (x, -1.2, z), (0, 1, 0), 2.); return A((x, -.12, z)) if q is None else q
    # vòng quanh cổ dò theo da
    def vanh(dz=0., ra=.0, n=36):
        P = []
        for t in np.arange(n)*2*pi/n:
            u = R@A((sin(t), -cos(t), 0)); q0 = cho+R@A((0, 0, dz)); x = np.linspace(0, .5, 160); h = d_da(q0+x[:, None]*u); j = np.flatnonzero(h > 0); P.append(q0+u*(min(x[j[0]] if len(j) else r0, r0*1.30)+ra))
        P = A(P)
        for _ in range(3): P = (np.roll(P, 1, 0)+2*P+np.roll(P, -1, 0))/4
        return P
    def vong_ong(P, a, b): tam_ = P.mean(0); n = P-tam_; n -= np.outer(n@(R[:, 2]), R[:, 2]); n /= np.linalg.norm(n, axis=1)[:, None]; return N_.vong(P, n, np.tile(R[:, 2], (len(P), 1)), a, b, 10)
    gan = lambda ten, ds, vl, kh: B.gan.append((nhom(T(ten), ds, vl, c, None), kh)); a, b = V('PK', p1, .6), V('PK2', p2, .5)
    if k == 'khan':
        P = vanh(ra=.012); ds = [(*vong_ong(P, .024, .034), 0)]; f = P[len(P)//24+1]; u0 = A((f[0]*0+.045, f[1]-.018, f[2]-.01)) if K else f; ds.append((*cau((.032, .026, .030), u0, 14), 0)); gan('khan', [(x[0], x[1], 0) for x in ds], [a, b], khop)
        L = .20 if K else .16; n = 9; x = np.linspace(-1, 1, 5); V_, F_ = [], []      # đuôi khăn: tấm mềm hai khớp phụ
        for m_, y in ((0, -.006), (1, .006)):
            for i in range(n): t = i/(n-1); V_ += [(u0[0]+.012*t+.028*(1+.35*t)*q, u0[1]-.012+y-.018*sin(t*2.2)+.02*t, u0[2]-L*t) for q in x]
        for i in range(n-1):
            for j in range(4): q = [i*5+j, i*5+j+1, i*5+j+6, i*5+j+5]; F_ += [q, [z+n*5 for z in q[::-1]]]
        m = n*5; vien_ = [i*5 for i in range(n)]+[(n-1)*5+j for j in range(1, 5)]+[i*5+4 for i in range(n-2, -1, -1)]+[3, 2, 1]; F_ += [(p_, q_, q_+m, p_+m) for p_, q_ in zip(vien_, vien_[1:]+vien_[:1])]; V_ = A(V_); q = (u0[2]-V_[:, 2])/L; s1 = buoc(.0, .30, q); s2 = buoc(.40, .75, q)
        B.noi('phu_khan_1', khop, u0); B.noi('phu_khan_2', 'phu_khan_1', u0-A((0, 0, L*.5))); mi = [1 if min(z % m for z in f_) >= 5*(n-2) else 0 for f_ in F_]; o = vat_the(T('duoi_khan'), mesh(T('duoi_khan'), V_, F_, [a, b], mi), c); B.da_them.append((o, {khop: 1-s1, 'phu_khan_1': s1-s2, 'phu_khan_2': s2}))
    elif k in ('vong_co', 'chuong'):
        P = vanh(ra=.004); gan('vong_co', [(*vong_ong(P, .008, .016), 0)], [a], khop); f = P[0]; z = A((0, -1, 0)); q = he(z); G = tien([(.0, .008), (.020, .006), (.024, 0), (.020, -.006), (0, -.008)], 18, 'z') if k == 'vong_co' else cau(.026, n=16); gan('the_co', [bien((G[0], [list(x)[::-1] for x in G[1]] if k == 'vong_co' else G[1]), q if k == 'vong_co' else None, f+A((0, -.014, -.030)))], [V('Vang', p2, .25, .8)], khop)
    elif k == 'no_co':
        f = vanh(ra=.012)[0]; R2 = he((0, -1, .12), (1, 0, 0)); ds = [(*bien((x[0], x[1]), R2, f, .30), x[2]) for x in N_._mu('no', lambda n_, m_, *z: V(n_+'No', m_, .5), p1, p2)[0]]; gan('no_co', ds, [a, b], khop)
    elif k == 'ca_vat' and K:
        f = vanh(ra=.010); gan('co_ao', [(*vong_ong(f, .006, .013), 0)], [a], 'nguc'); z0 = f[0][2]; zz = np.linspace(z0, z0-K['dt']*.42, 9); w = np.interp(np.linspace(0, 1, 9), [0, .06, .12, .85, 1], [.018, .016, .012, .026, .003]); C = A([truoc(z)+A((0, -.024, 0)) for z in zz]); n = np.tile(A((0, -1., 0)), (9, 1)); v = np.concatenate([np.stack([C+A((sg*1., 0, 0))*w[:, None]+A((0, dy, 0)) for sg in (-1, 1)], 1).reshape(-1, 3) for dy in (-.006, .006)]); F = [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(8)]; F = [q[::-1] for q in F]+[tuple(x+18 for x in q) for q in F]; vv = [0]+[2*i+1 for i in range(9)]+[2*i for i in range(8, 0, -1)]; F += [(x, x+18, y+18, y) for x, y in zip(vv, vv[1:]+vv[:1])]; gan('ca_vat', [(v, F)], [b], 'nguc')
    elif k == 'vong_hoa':
        P = vanh(ra=.014, n=48); ds = []
        for i in range(0, 48, 4):
            n = P[i]-P.mean(0); n[2] += .06; C, Nh = N_.hoa(.040); Rh = he(n); m = 0 if i % 8 else 1; ds += [(*bien(x, Rh, P[i]), m) for x in C]+[(*bien(Nh, Rh, P[i]), 1-m)]
        gan('vong_hoa', [(*vong_ong(P, .007, .007), 2)]+ds, [a, b, V('La', (.08, .35, .06), .6)], khop)
    elif k == 'huy_chuong' and K:
        f = vanh(ra=.006); z1 = K['zh']+K['dt']*.52; q = truoc(z1)+A((0, -.020, 0)); Q = [f[-5], truoc((f[0][2]+z1)/2, -.028)+A((0, -.012, 0)), q, truoc((f[0][2]+z1)/2, .028)+A((0, -.012, 0)), f[5]]; gan('day_huy_chuong', [(*ong(Q, .0065, 6), 0), (*vong_ong(f, .005, .009), 0)], [a], 'nguc'); G = tien([(1e-4, .010), (.026, .009), (.034, .010), (.037, .004), (.037, -.004), (.030, -.008), (1e-4, -.008)], 28, 'z'); gan('huy_chuong', [bien((G[0], [list(x)[::-1] for x in G[1]]), he((0, -1, .05)), q+A((0, -.004, -.02)))], [V('Vang', p2, .25, .85)], 'nguc')
    k = g['deo_lung']
    if k == 'balo' and K:
        z = K['zh']+K['dt']*.52; q = cham(d_da, (0, 1.2, z), (0, -1, 0), 2.); y = q[1] if q is not None else .12; f = lambda p: ell4_(p, (0, y+.050, z), (.098, .066, .118), 3.2); v, t = T_.luoi(f, (-.13, y-.05, z-.15), (.13, y+.18, z+.15), .011, 3); t0 = lambda p: ell4_(p, (0, y+.118, z-.036), (.066, .032, .052), 3.2); v2, t2 = T_.luoi(t0, (-.09, y+.06, z-.11), (.09, y+.17, z+.04), .010, 3); vat = nhom(T('balo'), [(v, t, 0), (v2, t2, 1)], [a, b], c, None); B.gan.append((vat, 'nguc')); ds = []
        for sg in (-1, 1):
            x = sg*.074; Q = [(x, y+.02, z+.085), (x*1.06, .02, K['zn']-.004)]+[tuple(truoc(zz, x*1.05)+A((0, -.012, 0))) for zz in (z+.06, z, z-.07)]+[(sg*.125*K['bo']+sg*.02, .03, z-.085), (x, y+.02, z-.09)]; W = ong(Q, .0095, 8); ds.append(W)
        gan('quai_balo', ds, [b], 'nguc')
    elif k == 'ao_choang' and K: tam_choang(B, g, c, T, a, b)
    if getattr(B, 'khuy', None):
        x, z = B.khuy; G = tien([(1e-4, .006), (.012, .004), (.014, 0), (1e-4, -.003)], 14, 'z'); G = (G[0], [list(q)[::-1] for q in G[1]]); C = [truoc(z, sg*x) for sg in (-1, 1)] if z else [truoc(zz) for zz in np.linspace(K['zn']-.075, K['zh']+K['dt']*.30, 4)]
        for q in C: B.gan.append((nhom(T('khuy'), [bien(G, he((0, -1, .1)), q+A((0, -.003, 0)))], [b], c, None), 'nguc' if q[2] > K['zh']+K['dt']*.5 else 'lung'))


def tam_choang(B, g, c, T, a, b):
    """Áo choàng sau lưng: tấm hai lớp, ba khớp phụ."""
    K = B.kt; z0, z1 = K['zn']-.035, K['zg']-.02; n, m = 15, 13; P = []
    for lop in (0, 1):
        for i in range(n):
            t = i/(n-1); r = (.118*(.75+.25*K['bo'])+.02)*(1-t)+(.235+.02*K['bo'])*t; q = 1.45-.25*t
            for j in range(m): u = (j/(m-1)*2-1)*q; rr = r*(1+.045*t*cos(9*u))-lop*.010; P.append((rr*sin(u), rr*cos(u)*(1+.10*t)+.015+.05*t, z0-(z0-z1)*t))
    F = []
    for i in range(n-1):
        for j in range(m-1): q = [i*m+j, (i+1)*m+j, (i+1)*m+j+1, i*m+j+1]; F += [q, [x+n*m for x in q[::-1]]]
    vien = [j for j in range(m)]+[i*m+m-1 for i in range(1, n)]+[(n-1)*m+j for j in range(m-2, -1, -1)]+[i*m for i in range(n-2, 0, -1)]; F += [(x, y, y+n*m, x+n*m) for x, y in zip(vien, vien[1:]+vien[:1])]; P = A(P); L = (z0-z1)/3
    for i in range(3): B.noi(f'phu_choang_{i+1}', f'phu_choang_{i}' if i else 'nguc', (0, .13+.03*i, z0-L*i))
    t = (z0-P[:, 2])/(z0-z1)*3; s0, s1, s2 = buoc(.0, .55, t), buoc(.7, 1.3, t), buoc(1.7, 2.3, t); mi = [1 if min(f) >= n*m else 0 for f in F]; o = vat_the(T('ao_choang'), mesh(T('ao_choang'), P, F, [a, b], mi), c); B.da_them.append((o, {'nguc': 1-s0, 'phu_choang_1': s0-s1, 'phu_choang_2': s1-s2, 'phu_choang_3': s2}))
    Q = A([(.105*sin(u)*(.75+.25*K['bo']), -.112*(.8+.2*K['bo'])*cos(u), z0-.012) for u in np.linspace(-1.6, 1.6, 9)]); B.gan.append((nhom(T('day_choang'), [ong(Q, .011, 8)], [b], c, None), 'nguc'))


# trường mà vài loại không có trong bảng
CHUNG = dict(nga=0., trang_phuc='khong', deo_lung='khong', deo_co='khong', ban_tay='mem', ban_chan='mem', ban_tay_to=1., ban_chan_to=1., duoi='khong', duoi_to=1., gai_lung='khong', canh='khong', canh_to=1., mau_canh='#ffffff', tat='khong', chop=False, mai='khong', dau_rieng='khong', mau_vuot='#ece0c0')


# ───────────────────────── lắp ráp ─────────────────────────
def dung(ct, col, mat_do=1.):
    """Dựng con vật. ct: công thức hoặc tên mẫu. mat_do: nhân số tam giác."""
    if isinstance(ct, str): ct = mau_san()[ct]
    ma, loai, ten, g = du(ct); g = {**CHUNG, **g}; c = bo_suu_tap('CV_'+ma, col); T = lambda x: f'{ma}_{x}'; V = lambda x, m, *a, **k: vat_lieu(f'{x}_{ma}', m, *a, **k); B = Than(); B.ma = ma
    gd = dict(g, hoa_van='tron') if loai in ('ca', 'con_trung') and g['hoa_van'] == 'soc' else g; D = lambda k, c_, goc: Dau(ma, ten, gd, k, c_, goc); khung = KHUNG[loai]; chon = g['trang_phuc']; d = khung[0](B, g, D); S = d.s
    if getattr(B, 'nga', False) and B.kt and not B.kt['chim']: g['trang_phuc'] = chon
    B.doi_ao = None if g['trang_phuc'] == chon else 'khong'; F = B.than_
    B.mem = getattr(B, 'mem', .045); d_than0 = lambda p: (lambda q: smin(B.mem, F['than'](q), *(F[k](q) for k in F if k != 'than'), *(f(p) for f in B.duoi)))(doi(p)); mac_ao(B, g)
    def d_than(p):
        x = d_than0(p); r = x
        for f, day, _ in B.ao:
            if day: v = f(p); r = np.where(v < .02, np.minimum(r, smax(.006, x-day, v)) if day > 0 else np.where(v < 0, np.maximum(r, x+0*day), r), r)
        if B.kt:      # hai đùi, hai ống quần luôn có khe giữa thì mới bước, ngồi được
            z = B.kt['zh']; r = np.where((p[:, 2] < z) & (abs(p[:, 1]) < .13), smax(.008, r, -.06+.076*buoc(z-.03, z-.090, p[:, 2])-abs(p[:, 0])), r)
        return r
    noi_dau = getattr(B, 'noi_dau', .04)
    def da_ngoai(p): return smin(noi_dau, d_than(p), d(p))
    def f(p): return np.maximum(da_ngoai(p), -d.mieng(p))
    # khung bao: đo bằng khối thô
    P = A([q for n_, q in B.khop.items() if n_ not in ('phu_chan_T_3', 'phu_chan_P_3')]); lo, hi = P.min(0)-.42, P.max(0)+.42; dau_hi = d.ra(getattr(S, 'hop', ((-1.75, -3.15, 1.3), (1.75, 3.5, 4.)))[1]); dau_lo = d.ra(getattr(S, 'hop', ((-1.75, -3.15, 1.3), (1.75, 3.5, 4.)))[0]); hi = np.maximum(hi, (dau_hi[0], hi[1], dau_hi[2])); lo = np.minimum(lo, (dau_lo[0], dau_lo[1], lo[2])); lo[2] = max(lo[2], -.02) if loai != 'ca' else lo[2]
    q = np.stack(np.meshgrid(*[np.arange(a, b, .035) for a, b in zip(lo, hi)], indexing='ij'), -1).reshape(-1, 3); q = q[da_ngoai(q) < .035]; lo, hi = q.min(0)-.045, q.max(0)+.045
    v, t = nan(f, lo, hi, (21000 if g['hoa_van'] != 'dom' else 15500)*mat_do*(1. if S.long else 1.8)*(1.35 if hasattr(B, 'min_dau') else 1), [(d.ra((0, -.95, 2.35)), 1.05*d.k*(1 if not hasattr(B, 'min_dau') else 1.25), getattr(B, 'min_dau', 1.55)), *[(A(c_)*(sg, 1, 1), R, m) for c_, R, m in B.tam for sg in (-1, 1)]])
    # trọng số
    dd = d(v); q = d.vao(v); X = B.xuong; phu_dau = []
    if d.voi:
        for i in range(4): n_ = f'phu_voi_{i+1}'; B.noi(n_, f'phu_voi_{i}' if i else 'dau', d.ra(d.voi[i])); X.append((n_, d.ra(d.voi[i]+(0 if i else A((0, -.25, -.12)))), d.ra(d.voi[i+1]), .17*d.k)); phu_dau.append(n_)
    if d.kc == 'khong' and g['tai'] in ('dai', 'cup', 'quat', 'la', 'to_nhon', 'nhon') and hasattr(S, 'f_tai'): _khop_tai(B, d, g, X); phu_dau += ['tai_T', 'tai_P']
    ten_x = [x[0] for x in X]+['dau']; cach = np.empty((len(v), len(X)+1)); xa = np.empty_like(cach)
    for i, (_, a, b, r) in enumerate(X): xa[:, i] = cap(v, a, b, 0, 0) if np.linalg.norm(b-a) > 1e-6 else np.linalg.norm(v-a, axis=1); cach[:, i] = xa[:, i]-r
    trong_dau = dd < d_than0(v)+.004; cach[:, -1] = np.where(trong_dau, -.5, .5); xa[:, -1] = .10*d.k/.268
    for i, n_ in enumerate(ten_x[:-1]):
        if n_ in phu_dau: g_ = _vung_phu(d, g, S, n_, v, q); cach[:, i] = np.where(g_, -1+np.maximum(cach[:, i], -.4), 9)
    w = nhiet(v, t, X, (cach, xa), getattr(B, 'c_nhiet', 1.)); J = list(dict.fromkeys(ten_x)); w = np.stack([w[:, [i for i, x in enumerate(ten_x) if x == n_]].sum(1) for n_ in J], 1)
    cung_ = buoc(1.35, 1.12, np.linalg.norm(doi(q)-d.tam, axis=1)/d.e['r'])*(q[:, 1] < -.3); cung_ = np.maximum(cung_, (d.mieng(v) < .02*d.k)*(q[:, 1] < d.bl+.2)); m = np.zeros(len(J)); m[J.index('dau')] = 1; w = w*(1-cung_[:, None])+m*cung_[:, None]      # quanh mắt, trong miệng đứng yên theo đầu
    # màu, áo
    hv = hoa_van_than(B, g, S, d, d_than0)
    def lop(p):
        nen = np.tile(A(S.c1, float), (len(p), 1)); L = hv(p); x = d_than0(p); o = buoc(.003, -.003, d(p)-x-.004); n0, Ld = d.mau(p); L.append((o, n0)); L += [(k*o, m) for k, m in Ld]; thap = 1-o*(d(p) < .02)
        for f_, day, m in B.ao: L.append((buoc(.004, .0025, f_(p))*thap*1., m))
        if g.get('gai_lung') == 'nhim' and B.k4: L.append((buoc(-.003, .003, KN_.vung_gai(B, d, d_than0, p)), tuple(.8*x for x in ma_mau(g['mau_mao']))))
        for f_, m in getattr(B, 'lop_cuoi', []): L.append((f_(p), m))
        return nen, L
    M = LopMau(lop)
    if g['hoa_van'] == 'dom':      # mép đốm ngang qua đâu thì chia nhỏ ở đó
        c0 = lop(v)[1]; x = np.zeros(len(t), bool)
        for k_, m_ in c0:
            if np.ndim(m_) == 1 and np.allclose(m_, S.c3): a = k_[t]; x |= (a.max(1) > .02) & (a.min(1) < .98)
        v, t, w = min_quanh(v, t, w, x)
    v, t, w = M.cat(v, t, w); C = M.to(v, t)
    # lưới
    w = np.maximum(w-np.maximum(np.sort(w, 1)[:, -5:-4] if w.shape[1] > 4 else 0, .008), 0); w /= w.sum(1, keepdims=True)      # bớt dần tới còn bốn khớp, không bỏ đột ngột kẻo da bị khấc
    me = mesh(T('da'), v, t, [vat_lieu('Da_'+ma, nham=.75 if S.long else .44, thuoc_tinh='Mau', phu_bong=0. if S.long else .35)]); a = me.color_attributes.new('Mau', 'FLOAT_COLOR', 'CORNER'); a.data.foreach_set('color', np.c_[C.reshape(-1, 3), np.ones(len(t)*3)].astype('f').ravel()); da = vat_the(T('da'), me, c)
    w_dau = w[:, [J.index(x) for x in J if x == 'dau' or x in phu_dau]].sum(1); Kh = d.khoa(v, w_dau); d.khoe = S._khoe; root = d.dung(c, T); da.shape_key_add(name='Goc')
    for k_, x in Kh.items():
        x = x*np.clip((w_dau-.04)*1.6, 0, 1)[:, None]
        b = da.shape_key_add(name=k_); b.data.foreach_set('co', (v+x).ravel())
        if k_ == 'ham': lai_theo(b, 'value', None, 'a', root, a='ham')
        else: lai_theo(b, 'value', None, T_.NET_MIENG[k_][0], root, **T_.NET_MIENG[k_][1])
    if g.get('long', 0) or d.kc in ('ho', 'soi'): _ghi_long(me, v, t, g, B, d, S, M, d_than0)
    kq = dict(ma=ma, ten=ten, loai=khung[1], goc_loai=loai, khop=B.khop, cha=B.cha, da=[(da, {n_: w[:, i] for i, n_ in enumerate(J) if w[:, i].max() > 1e-4})], cung=[(root, 'dau')], mat=root, cot=c, vay=B.vay is not None, **getattr(B, 'them_kq', {}))
    if B.vay is not None: _may_vay(B, g, c, T, da)
    phu_kien(B, g, c, T, V, lambda p: np.minimum(d_than(p), 9)); _phu_than(B, g, c, T, V, S, d_than, d)
    if g.get('tui_bung') == 'co_con': K_.con_trong_tui(B, g, c, T, V)
    if getattr(B, 'cong', False): K_.duoi_cong(B, g, c, T)
    if g.get('canh', 'khong') != 'khong': them_canh(B, g, c, T, V, S)
    if B.vo: KN_.vo_xoan(B, c, T)
    if B.canh4: KN_.bon_canh(B, g, c, T)
    if B.mat_phu: KN_.mat_phu(B, c, T, d)
    if g['sung'] == 'bo_hung': KN_.sung_bo(B, g, T, c, d)
    if g.get('gai_lung') == 'nhim' and B.k4: KN_.gai_nhim(B, g, c, T, v, t, w, J, d, d_than0)
    if g.get('kieu_canh') == 'mang': kq['tay_dang'] = True
    kq.update(B.kq_them)
    if B.doi_ao: kq['doi_ao'] = [chon, B.doi_ao]      # đồ không mặc được: dien_vien nhắc người dùng
    con_bien.phu(B, g, c, T, V, d)
    kq['da'] += B.da_them; kq['cung'] += B.gan; z = B.khop; kq['do'] = dict(cao=float(v[:, 2].max()), chan=float(z['hang_T'][2]) if 'hang_T' in z else float(z['hong'][2]), tay=float(z['co_tay_T'][0]-z['vai_T'][0]) if 'co_tay_T' in z else 0., vai=float(z['vai_T'][0]) if 'vai_T' in z else 0., dau=float(S.so_r[0]*d.k), duoi='duoi_1' in z)
    if B.vay is not None: kq['do'].update(vay_thu.do_sau(B.vay, v))
    s_ = getattr(B, 'S', 1.)
    if abs(s_-1) > 1e-6: _co(kq, s_)
    return kq


def _co(kq, s):
    """Phóng cả con theo chiều cao đã chọn."""
    kq['khop'] = {k: tuple(x*s for x in p) for k, p in kq['khop'].items()}; kq['do'] = {k: x*s if isinstance(x, float) else x for k, x in kq['do'].items()}
    for o, _ in kq['da']:
        for b in (o.data.shape_keys.key_blocks if o.data.shape_keys else ()): x = np.empty(len(o.data.vertices)*3, 'f'); b.data.foreach_get('co', x); b.data.foreach_set('co', x*s)
        x = np.empty(len(o.data.vertices)*3, 'f'); o.data.vertices.foreach_get('co', x); o.data.vertices.foreach_set('co', x*s); a = o.data.attributes.get('dai_long')
        if a: x = np.empty(len(a.data), 'f'); a.data.foreach_get('value', x); a.data.foreach_set('value', x*s)
        o.data.update()
    for o, _ in kq['cung']: o.location = tuple(x*s for x in o.location); o.scale = tuple(x*s for x in o.scale)


def _khop_tai(B, d, g, X):
    """Khớp tai: gốc tai và chiều dài đo trên hình đã dựng."""
    f = d.s.f_tai; r = np.random.RandomState(1); p = r.uniform((0, -1.5, 1.2), (2.2, .6, 4.6), (60000, 3)); p = p[f(p) < 0]
    if not len(p): return
    so = d.s.so(p); a = p[so < np.quantile(so, .12)].mean(0); b = p[so > np.quantile(so, .90)].mean(0); d.tai_goc = a, b; a_, b_ = d.ra(a), d.ra(b); B.hai('tai', 'dau', a_)
    for n_, sg in (('tai_T', 1), ('tai_P', -1)): X.append((n_, a_*(sg, 1, 1), b_*(sg, 1, 1), .03))


def _vung_phu(d, g, S, ten, v, q):
    if ten.startswith('tai'):
        a, b = d.tai_goc; u = (b-a)/np.linalg.norm(b-a); Q = doi(q); return (S.f_tai(Q) < .03) & ((v[:, 0] > 0) == (ten == 'tai_T')) & ((Q-a)@u > .10) & (S.so(Q) > .06)
    return (np.minimum.reduce([cap(q, a, b, .24, .22) for a, b in zip(d.voi[1:], d.voi[2:])]) < 0) | (cap(q, d.voi[0]+A((0, -.3, -.1)), d.voi[1], .25, .24) < 0) & (q[:, 1] < -1.72)


def _ghi_long(me, v, t, g, B, d, S, M, d_than0):
    """Độ dài và hướng lông trên da: đầu theo thú gốc, thân ngắn hơn, chừa bàn tay, bàn chân, áo quần."""
    x = d_than0(v); dd = d(v); o = buoc(.01, -.01, dd-x-.004); long = (g['long'] if d.kc == 'khong' else S.long)*d.k; L = np.full(len(v), long*.62); K = B.kt
    if K: L = L*buoc(K['ct'][0]+.035, K['ct'][0]-.03, abs(v[:, 0]))*np.where(abs(v[:, 0]) < .3, buoc(.03, .13, v[:, 2]), 1)
    if B.duoi and B.kieu_duoi in ('xu', 'cut', 'ngua', 'soc'): L = np.where(B.f_duoi(v) < .012, long*1.25, L)
    for f, day, _ in B.ao: L = L*buoc(-.002, .022, f(v))
    for f in getattr(B, 'khong_long', []): L = L*buoc(.0, .015, f(v))
    L = np.minimum(L*(1-o)+d.dai_long(v)*o, .034); N = phap_dinh(v, t); chai = np.where((o > .5)[:, None], A((0, 1., -.45)), A((0, .25, -1.)))
    if K: tay = (abs(v[:, 0]) > K['xv']+.03) & (v[:, 2] > K['zv']-.12) & (o < .5); chai = np.where(tay[:, None], np.stack([np.sign(v[:, 0]), 0*v[:, 0]+.25, 0*v[:, 0]-.2], 1), chai)
    else: chai = np.where((o > .5)[:, None], chai, A((0, 1., -.35)))
    chai = chai+.35*np.stack([nhieu(v, 22, 4), 0*v[:, 0], nhieu(v, 22, 9)], 1); h = chai-N*(chai*N).sum(1)[:, None]; h /= np.maximum(np.linalg.norm(h, axis=1), .2)[:, None]
    me.attributes.new('dai_long', 'FLOAT', 'POINT').data.foreach_set('value', np.where(L < .0015, 0, L).astype('f')); me.attributes.new('huong_long', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', h.astype('f').ravel())


def _phu_than(B, g, c, T, V, S, d_than, d):
    """Vuốt, gai lưng gắn cứng vào từng khớp."""
    k = g.get('ban_tay'); mv = V('Vuot', ma_mau(g['mau_vuot']), .3, phu_bong=.4)
    if k == 'vuot':
        for ten, b, u, rn in B.dau_ngon:
            for d_, sg in (('_T', 1), ('_P', -1)): R = he(A((u[0]*sg, u[1], u[2]-.35))); G = hinh_non(rn*.52, rn*2.3); B.gan.append((nhom(T('vuot'), [bien(G, R, (b+u*rn*.35)*(sg, 1, 1))], [mv], c, None), _ben(ten, d_)))
    if g.get('ban_chan') == 'vuot':
        for p, d_ in B.vuot_chan: to = g.get('tay_chan_to') or g['chan_to']*.85; G = hinh_non(.011*to, .042*to); B.gan.append((nhom(T('vuot_chan'), [bien(G, he((0, -1, -.28)), A(p)+A((0, .008, .004)))], [mv], c, None), d_ if d_ not in ('_T', '_P') else 'mui_chan'+d_))
    G_ = list(B.lung_diem) if g.get('gai_lung', 'khong') not in ('khong', 'nhim') else []
    if G_ or getattr(S, 'gai', None):
        m = V('Gai', S.cb, .45); kg = g['gai_lung'] if G_ else 'nhon' if g['bom'] == 'gai' else 'vay'; G_ += [('dau', d.ra((0, y, 2.5)), (0, .25*(y > -.3), 1), .20*k_*d.k*1.3) for y, k_ in getattr(S, 'gai', []) if y < .1]
        for kh, o, u, h in G_:
            u = A(u, float)/np.linalg.norm(u); q = cham(d if kh == 'dau' else d_than, A(o)+u*.8, -u, 1.2)
            if q is None: continue
            R = he(u, (0, 1, .01)); G = hinh_non(1., h*1.25) if kg == 'nhon' else cau((h*.75, h*.17, h*.95), (0, 0, h*.30), 14); G = (G[0]*(h*.48, h*.40, 1), G[1]) if kg == 'nhon' else G; B.gan.append((nhom(T('gai'), [bien(G, R, q-A(u)*.012)], [m], c, None), kh))


# ───────────────────────── cánh ─────────────────────────
def _hinh_canh(k, s):
    """Cánh trái nhìn thẳng: hàm khoảng cách trên mặt phẳng (x ra ngoài, z lên), khung (lo, hi), lớp màu."""
    e = lambda q, c, r, g=0.: ell(np.c_[q[:, 0], 0*q[:, 0], q[:, 1]], (c[0], 0, c[1]), (r[0], 9., r[1]), ry=g); d = lambda q, a, b, x, y: cap(np.c_[q[:, 0], 0*q[:, 0], q[:, 1]], (a[0], 0, a[1]), (b[0], 0, b[1]), x, y)
    if k == 'chim':
        L = [((.02+.31*t, .02+.17*sin(t*2.2)), (.10+.42*t, -.16+.20*t**1.5), .036, .026) for t in np.linspace(0, 1, 7)]; f = lambda q: smin(.012, d(q, (0, 0), (.18, .16), .040, .046), d(q, (.18, .16), (.35, .17), .046, .034), *[d(q, *x) for x in L]); g = lambda q: smin(.02, d(q, (0, 0), (.18, .16), .052, .060), d(q, (.18, .16), (.33, .17), .060, .040)); return f, (-.05, -.24), (.60, .25), [(lambda q: g(q), .72)]
    if k == 'buom':
        f = lambda q: smin(.02, e(q, (.20, .15), (.13, .22), .75), e(q, (.15, -.12), (.105, .15), -.55), d(q, (0, .0), (.10, .03), .025, .04)); g = lambda q: f(q)+.030; o = lambda q: np.minimum.reduce([e(q, (.27, .23), (.042, .042)), e(q, (.17, .13), (.034, .034)), e(q, (.19, -.17), (.034, .034))]); return f, (-.05, -.32), (.44, .42), [(lambda q: -g(q), 'vien'), (o, 'dom')]
    if k == 'ong':
        f = lambda q: smin(.012, e(q, (.19, .11), (.075, .205), .95), e(q, (.13, -.03), (.055, .14), 1.35), d(q, (0, 0), (.06, .03), .018, .02)); g = lambda q: np.minimum.reduce([abs(d(q, (0, 0), (.32, .20), 0, 0))-.0075, abs(d(q, (.10, .06), (.30, .10), 0, 0))-.0065, abs(d(q, (0, 0), (.22, -.05), 0, 0))-.0065]); return f, (-.04, -.16), (.44, .33), [(g, .6), (lambda q: -f(q)-.010, .6)]
    P = [(.0, .0), (.17, .24), (.50, .16), (.40, -.14), (.22, -.17), (.05, -.12)]      # cánh rồng: xương và màng
    def da_giac(q):
        p = A(P); x = np.full(len(q), 1e9); trong = np.zeros(len(q), bool)
        for a, b in zip(p, np.roll(p, -1, 0)):
            u = b-a; w = q-a; t = np.clip(w@u/(u@u), 0, 1); x = np.minimum(x, np.linalg.norm(w-t[:, None]*u, axis=1)); c_ = (a[1] > q[:, 1]) != (b[1] > q[:, 1]); trong ^= c_ & (q[:, 0] < (b[0]-a[0])*(q[:, 1]-a[1])/((b[1]-a[1]) or 1e-9)+a[0])
        return np.where(trong, -x, x)
    x = lambda q: np.minimum.reduce([d(q, (0, 0), (.17, .24), .024, .020), *[d(q, (.17, .24), b, .019, .008) for b in ((.50, .16), (.40, -.14), (.22, -.17))]])
    f = lambda q: np.minimum(np.maximum(da_giac(q), -np.minimum.reduce([e(q, c, (r, r)) for c, r in (((.50, .0), .105), ((.315, -.205), .075), ((.12, -.20), .085))])), x(q)); return f, (-.04, -.24), (.56, .30), [(x, .55)]


def them_canh(B, g, c, T, V, S):
    """Đôi cánh sau lưng: tấm mỏng hai khớp mỗi bên, xoè ngang."""
    k = g['canh']; kh, o, ti = B.goc_canh; s = g['canh_to']*ti; f2, lo, hi, L = _hinh_canh(k, s); day = {'chim': .020, 'rong': .016}.get(k, .013); C = ma_mau(g['mau_canh']); vien = S.c3; lui = .16
    f = lambda p: smax(.010, f2(p[:, [0, 2]]), abs(p[:, 1])-day*np.clip(1.25-p[:, 0], .6, 1.2)); v, t = T_.luoi(f, (lo[0], -.034, lo[1]), (hi[0], .034, hi[1]), .0155, 3)
    X = buoc(.12, .24, v[:, 0])[:, None]; dam = lambda m, k_: tuple(x*k_ for x in m)
    def lop(p): return np.tile(A(C, float), (len(p), 1)), [(buoc(.003, -.003, h(p[:, [0, 2]])), vien if m == 'vien' else S.c2 if m == 'dom' else dam(C, m)) for h, m in L]
    M = LopMau(lop); v, t, X = M.cat(v, t, X); K = M.to(v, t); m = vat_lieu('Canh_'+B.ma, nham=.45, thuoc_tinh='Mau'); x1 = .17*s
    for d_, sg in (('_T', 1), ('_P', -1)):
        P = v*s; P = np.stack([P[:, 0]*sg, P[:, 1]+lui*P[:, 0], P[:, 2]], 1)+o*(sg, 1, 1); q = t if sg > 0 else t[:, ::-1]; Kc = K if sg > 0 else K[:, ::-1]; me = mesh(T('canh'+d_), P, q, [m]); a = me.color_attributes.new('Mau', 'FLOAT_COLOR', 'CORNER'); a.data.foreach_set('color', np.c_[Kc.reshape(-1, 3), np.ones(len(q)*3)].astype('f').ravel())
        B.noi('canh'+d_+'_1', kh, o*(sg, 1, 1)); B.noi('canh'+d_+'_2', 'canh'+d_+'_1', o*(sg, 1, 1)+A((sg*x1, lui*x1, .10*s))); B.da_them.append((vat_the(T('canh'+d_), me, c), {'canh'+d_+'_1': 1-X[:, 0], 'canh'+d_+'_2': X[:, 0]}))


# ───────────────────────── khung bốn chân ─────────────────────────
def ban4(x, y, to, kieu):
    """Bàn chân thú bốn chân, đáy ở z = 0."""
    san = lambda d, p, k: smax(k, d, -p[:, 2]+.001)
    if kieu == 'mong': return lambda p: san(np.maximum(smin(.012, cap(p, (x, y-.012*to, .012), (x, y, .060*to), .043*to, .031*to)), p[:, 2]-.066*to), p, .004)
    if kieu == 'voi': return lambda p: san(smin(.02, cap(p, (x, y, .05*to), (x, y, .12*to), .060*to, .052*to), cap(p, (x, y-.004, .02), (x, y, .05*to), .066*to, .060*to)), p, .012)
    return lambda p: san(smin(.009*to, smin(.02, ell(p, (x, y-.012*to, .034*to), (.050*to, .062*to, .042*to)), cap(p, (x, y, .05*to), (x, y+.004, .09*to), .036*to, .034*to)), *[ell(p, (x+dx*to, y-dy*to, .024*to), (.0205*to, .026*to, .025*to)) for dx, dy in ((-.032, .056), (0, .066), (.032, .056))]), p, .012)


def bon_chan(B, g, D, xoe=0., sau_chan=False, ech=False):
    """Đứng bốn chân, đầu về -Y. Chân trước mang tên khớp tay, chân sau mang tên khớp chân. xoe: chân dang ngang kiểu bò sát."""
    bo, ld, to = g['than_beo'], g['than_dai'], g['chan_to']; ch = .36*g['chan_dai']; L = .54*(ld if not sau_chan else max(ld, 1.)); rb = .132*bo; zb = ch+rb*.62; S = g['cao']/(zb+rb); B.S = S; F = {}; k = .200*g['dau_to']; ys, yh = -L/2, L/2; kb = g['ban_chan']; x0 = max(.078*(.45+.55*bo), (.070 if kb == 'voi' else .056)*to+.010); r1, r2 = .046*to, .033*to
    B.noi('hong', None, (0, yh-.05, zb+.01)); B.noi('lung', 'hong', (0, .02, zb+.02)); B.noi('nguc', 'lung', (0, ys+.09, zb+.01)); co = A((0, ys-.01, zb+rb*.42)); B.noi('co', 'nguc', co); a = rad(12+68*g['co_vuon']); u = A((0, -cos(a), sin(a))); Lc = .055+.30*g['co_dai']; E = co+u*Lc; B.noi('dau', 'co', E); rc = .083*(.6+.4*bo)*(1-.10*g['co_dai'])
    v = g['co_vuon']*min(1., .35+g['co_dai']); goc = A((0, -.02, 2.38))*(1-v)+A((0, -.34, 1.86))*v
    F['than'] = lambda p: smin(.08, ell(p, (0, ys+.05, zb+.005), (rb*.98, .135*(.7+.3*ld), rb*1.10)), ell(p, (0, 0, zb-.012*bo), (rb*.98, L*.50+.04, rb*.98)), ell(p, (0, yh-.055, zb+.01), (rb*1.0, .13*(.7+.3*ld), rb*1.04)))
    F['co'] = lambda p: smin(.05, cap(p, co+A((0, .05, -.03)), co+u*Lc*.5, rc*1.35, rc*1.08), cap(p, co+u*Lc*.5, E+u*.03, rc*1.08, rc*.98))
    if g['bom'] == 'bom_dung':
        n = A((0, u[2], -u[1])); n = n if n[1] > 0 else -n; Q = [co+A((0, .05, 0))*(1-t)+u*Lc*t+n*rc*(1.12-.10*t)+n*.012*(i % 2) for i, t in enumerate(np.linspace(-.15, 1.25, 9))]; f_ = lambda p: smin(.012, *[ell(p, q, (.022, .042, .046)) for q in Q]); F['bom'] = f_; B.lop.append((lambda p: buoc(.010, .003, f_(p)), ma_mau(g['mau_mao'])))
    if ech:      # ếch ngồi: chân sau gấp, đùi to
        t = [A(q) for q in ((x0+.035, ys+.03, zb), (x0+.080, ys+.0, zb*.62), (x0+.060, ys-.055, .055), (x0+.070, ys-.07, .02))]; s_ = [A(q) for q in ((x0+.02, yh-.05, zb-.015), (x0+.150, yh-.165, zb*.74), (x0+.120, yh+.020, .050), (x0+.150, yh-.085, .018))]
    elif xoe:
        d = xoe; t = [A(q) for q in ((x0+.03*d, ys+.03, zb-.01), (x0+.125*d, ys+.055, zb*(.55+.32*d)), (x0+.150*d, ys+.03, ch*.36), (x0+.165*d, ys+.0, .035))]; s_ = [A(q) for q in ((x0+.03*d, yh-.06, zb-.01), (x0+.130*d, yh-.085, zb*(.55+.32*d)), (x0+.155*d, yh-.035, ch*.36), (x0+.17*d, yh-.075, .035))]
    else:
        cong = min(1., g['chan_dai']); t = [A(q) for q in ((x0, ys+.045, zb-.02), (x0+.004, ys+.062*cong+.0, ch*.66), (x0+.002, ys+.034, ch*.34), (x0, ys+.026, .040*to))]; s_ = [A(q) for q in ((x0, yh-.055, zb-.01), (x0+.006, yh-.095*cong, ch*.66), (x0+.004, yh+.005*cong, ch*.36), (x0, yh-.030, .040*to))]
    if g.get('chan_nhay'): s_ = KN_.chan_nhay(g, x0, yh, zb); B.kq_them['sai_chan'] = 1-.62*g['chan_nhay']
    for q, ten, cha in ((t, ('vai', 'khuyu', 'co_tay', 'ban_tay'), 'nguc'), (s_, ('hang', 'goi', 'co_chan', 'mui_chan'), 'hong')):
        for i, n in enumerate(ten): B.hai(n, ten[i-1] if i else cha, q[i])
        for i in range(3): B.moc(ten[i], q[i], q[i+1], (r1, r2, r2)[i], True)
        B.moc(ten[3], q[3], q[3]+A((0, -.035*to, -.012)), r2, True)
    voi = kb == 'voi'; mang = kb == 'mang' or ech
    def chan_mang(q): return lambda p: smax(.005, smin(.012, *[cap(p, q[2], q[3]+A((dx*.5, .0, 0)), .020*to, .015*to) for dx in (0,)], *[cap(p, q[3], q[3]+A((dx, -dl, -.003)), .016*to, .0145*to) for dx, dl in ((-.045, .065), (.005, .085), (.05, .06))], *[ell(p, q[3]+A((dx, -dl, -.002)), (.022*to, .022*to, .016)) for dx, dl in ((-.045, .065), (.005, .085), (.05, .06))]), -p[:, 2]+.001)
    def chan_(q, dui, bap, b): f_ = chan0(q, dui, bap, b); return lambda p: smax(.004, f_(p), -p[:, 2]+.001)
    def chan0(q, dui, bap, b): return lambda p: smin(.02, smin(.045, cap(p, q[0], q[1], dui, bap), cap(p, q[1], q[2], bap, r2*(1.45 if voi else 1.))), cap(p, q[2], q[3]+A((0, 0, .02 if not mang else 0)), r2*(1.45 if voi else 1.), r2*(1.4 if voi else .95 if not mang else .8)), b(p))
    ban = (lambda q: chan_mang(q)) if mang else (lambda q: ban4(q[3][0], q[3][1], to, kb)); ma_ = 1.45 if voi else 1.
    F['truoc'] = chan_(t, r1*1.30, r1*(.98 if not voi else 1.4), ban(t)); F['sau'] = chan_(s_, r1*(1.75 if not ech else 1.5), r1*(1.12 if not voi else 1.4), ban(s_))
    if g.get('chan_nhay'): f0_, f1_ = F['sau'], KN_.dui_nhay(g, s_, to); F['sau'] = lambda p: smin(.02, f0_(p), f1_(p))
    if sau_chan:
        m = [A(q) for q in ((x0+.03, .0, zb-.02), (x0+.14, .01, zb*.80), (x0+.17, .0, .03))]; B.hai('phu_chan_1', 'lung', m[0]); B.hai('phu_chan_2', 'phu_chan_1', m[1]); B.hai('phu_chan_3', 'phu_chan_2', m[2]+A((0, 0, .012))); B.kq_them['chan_them'] = {f'phu_chan_{b}': [*(f'phu_chan_{b}_{i}' for i in (1, 2, 3)), x] for b, x in (('T', .55), ('P', .05))}; B.moc('phu_chan_1', m[0], m[1], r2, True); B.moc('phu_chan_2', m[1], m[2], r2, True); F['giua'] = lambda p: smax(.006, smin(.02, cap(p, m[0], m[1], r1, r2), cap(p, m[1], m[2], r2, r2*.9), ell(p, m[2]+A((0, -.012, -.008)), (.032*to, .040*to, .026*to))), -p[:, 2]+.001)
    B.moc('hong', (0, yh, zb), (0, yh-.12, zb), rb*.9); B.moc('lung', (0, yh-.17, zb), (0, .0, zb), rb*.9); B.moc('nguc', (0, -.04, zb), (0, ys+.02, zb+.01), rb*.9); B.moc('co', co+u*.03, E-u*.01, rc)
    d = D(k, E, goc); d.khop = B.khop['dau']; B.than_ = F; kd = g['duoi']; them_duoi(B, kd, (0, yh+.045+(0 if kd != 'to' else -.02), zb+rb*(.55 if kd != 'to' else .15)), g['duoi_to']*(1. if kd != 'to' else 1.), nang=0. if kd != 'to' else rad(14 if zb > .2 else 9))
    if kd == 'to' and zb < .24: B.p_duoi[:, 2] = np.maximum(B.p_duoi[:, 2], .035)
    B.bung_f = lambda p: (lambda q: np.maximum(np.where(p[:, 2] < zb, ell(p, (0, -.01, zb-rb*.86), (rb*.86, L*.60, rb*.60)), .05), F['than'](q)-np.minimum(F['truoc'](q), F['sau'](q))+.012))(doi(p)); zm = ch*.30 if not (xoe or ech) else .045; B.moc_mau = dict(chan=lambda p: np.where(p[:, 2] < zb, zm-p[:, 2], -1)); B.k4 = dict(zb=zb, zc=ch*.74, soc=46/ld if not xoe else 34/ld, mong=.066*to if kb == 'mong' else 0)
    mv = ma_mau(g['mau_vuot'])
    if kb == 'mong': B.lop.append((lambda p: buoc(.003, -.003, p[:, 2]-.055*to), mv)); B.khong_long = [lambda p: p[:, 2]-.055*to]
    if voi: B.lop.append((lambda p: buoc(.003, -.003, np.minimum.reduce([ell(doi(p), (q[3][0]+dx*to, q[3][1]-(.066-9*dx*dx)*to, .018*to), (.017*to, .022*to, .020*to)) for q in (t, s_) for dx in (-.036, 0, .036)])), mv))
    if kb == 'vuot': B.vuot_chan = [((sg*(q[3][0]+dx*to), q[3][1]-(dy+.018)*to, .022*to), n) for q, n in ((t, 'ban_tay'), (s_, 'mui_chan')) for dx, dy in ((-.032, .056), (0, .066), (.032, .056)) for sg in (-1, 1)]; B.vuot_chan = [(p_, n+('_T' if p_[0] > 0 else '_P')) for p_, n in B.vuot_chan]
    for i, y in enumerate(np.linspace(ys+.02, yh-.02, 6)): B.lung_diem.append(('nguc' if y < -.03 else 'lung' if y < yh-.14 else 'hong', (0, y, zb), (0, .15, 1), .050+.010*sin(i*.6)))
    gai_duoi(B); B.co_day = (co+u*Lc*.55, u, rc*1.1); B.goc_canh = ('nguc', A((.04, ys+.13, zb+rb*.75)), 1.); mai(B, g, zb, rb, L); K_.bon_chan(B, g, zb, rb, L, co, u, Lc, rc, ch); return d


def mai(B, g, zb, rb, L):
    """Mai rùa chia ô, hoặc cánh cứng bọ rùa có chấm."""
    k = g['mai']
    if k == 'khong': return
    if k in ('canh_dai', 'canh_cung'): return KN_.mai(B, g, zb, rb, L)
    m = ma_mau(g['mau_mai']); R = (rb*1.42, L*.60+.03, rb*1.42 if k == 'rua' else rb*1.30); c = A((0, .015, zb-.005)); f = lambda p: smax(.018, ell(p, c, R), c[2]+.004-p[:, 2]); B.than_['mai'] = lambda p: f(p) if k != 'rua' else np.minimum(f(p), smax(.010, ell(p, c+A((0, 0, .012)), (R[0]*1.10, R[1]*1.08, rb*.30)), c[2]-.012-p[:, 2])); B.mem = .012
    if k == 'rua':
        T = [A(q) for q in ((0, -.56, .8), (0, 0, 1), (0, .56, .8), (.62, -.42, .5), (.75, .02, .5), (.62, .45, .5), (-.62, -.42, .5), (-.75, .02, .5), (-.62, .45, .5))]; T = A([q/np.linalg.norm(q) for q in T])
        def ke(p): q = (p-c)/A(R); q = q/np.maximum(np.linalg.norm(q, axis=1), 1e-6)[:, None]; x = np.sort(-q@T.T, 1); return (x[:, 1]-x[:, 0])*.5-.030
        B.lop += [(lambda p: buoc(.012, .006, B.than_['mai'](p)), tuple(.45*x for x in m)), (lambda p: buoc(.012, .006, f(p))*buoc(-.006, .006, ke(p))*(p[:, 2] > c[2]+.030), m)]
    else:
        r = [(0, -.45, .30), (.52, -.20, .20), (.40, .38, .20), (.80, .15, .14), (0, .30, .0)]
        def cham_(p): q = doi((p-c)/A(R)); return np.minimum.reduce([np.linalg.norm(q[:, :2]-A((a, b)), axis=1)-x for a, b, x in r[1:4]]+[np.maximum(abs(q[:, 0])-.028, -9)])
        B.lop += [(lambda p: buoc(.012, .006, f(p)), m), (lambda p: buoc(.012, .006, f(p))*buoc(.012, -.012, cham_(p)), ma_mau(g['mau_hoa_van']))]
    B.khong_long = getattr(B, 'khong_long', [])+[f]


# ───────────────────────── cá, bạch tuộc, rắn ─────────────────────────
def vay_det(goc, u, n, L, r0, r1, day):
    """Vây mỏng: viên con nhộng ép dẹt theo n."""
    goc, u, n = (A(x, float) for x in (goc, u, n)); u /= np.linalg.norm(u); n = n-u*(n@u); n /= np.linalg.norm(n); k = r0/day; b = goc+u*L
    def f(p): q = p-goc; q = q+np.outer(q@n, n)*(k-1); return cap(q, (0, 0, 0), b-goc, r0, r1)/k**.6
    return f


def ca(B, g, D):
    """Bơi lơ lửng, đầu về -Y. Thân sau quẫy bằng duoi_1..4."""
    if g['than'] == 'bach_tuoc': return bach_tuoc(B, g, D)
    if g['than'] in con_bien.THAN_CA: return con_bien.THAN_CA[g['than']](B, g, D)
    bo, dai = g['than_beo'], g['than_dai']; k = .225*g['dau_to']; S = g['dai']/1.15; B.S = S; z = .36+.05*bo; F = {}; day = g['vay_to']; r = .190*bo; Y = A((-.04, .14, .30, .46, .60))*dai; R = A((1.02, 1.0, .72, .42, .24))*r; ep = .80 if g['duoi_ca'] == 'dung' else 1.
    B.noi('hong', None, (0, .06*dai, z)); B.noi('lung', 'hong', (0, -.01, z)); B.noi('nguc', 'lung', (0, -.08, z)); B.noi('co', 'nguc', (0, -.13, z)); B.noi('dau', 'co', (0, -.17, z+.005)); M = A((1/ep, 1, 1))
    yq = np.linspace(Y[0], Y[-1], 15); rq = np.interp(yq, Y, R)
    for _ in range(6): rq[1:-1] = (rq[:-2]+2*rq[1:-1]+rq[2:])/4
    zq = z+.02*buoc(Y[1], Y[-1], yq); F['than'] = lambda p: smin(.006, *[cap(p*M, (0, yq[i], zq[i]), (0, yq[i+1], zq[i+1]), rq[i], rq[i+1]) for i in range(14)])*ep
    dd = [(0, Y[1]+.02, z), (0, Y[2], z), (0, Y[3], z), (0, Y[4]-.01, z+.02), (0, Y[4]+.17, z+.02)]; B.p_duoi = A(dd); B.kieu_duoi = 'ca'
    for i in range(4): B.noi(f'duoi_{i+1}', f'duoi_{i}' if i else 'hong', dd[i]); B.moc(f'duoi_{i+1}', dd[i], dd[i+1], R[min(i+1, 4)]*.8)
    e = A((0, Y[4]-.03, z+.02)); v = []; kd = g['duoi_ca']
    if kd == 'dung': v += [vay_det(e, (0, .62, sg*(.78 if sg > 0 else .70)), (1, 0, 0), (.21 if sg > 0 else .17)*day, .050, .030, .016) for sg in (1, -1)]
    else: v += [vay_det(e, (.80, .55, 0), (0, 0, 1), .19*day, .055, .026, .018)]
    kl = g['vay_lung']; y0 = .05*dai
    if kl == 'tron': v += [vay_det((0, y0-.03+.07*i, z+r*.78), (0, .5, 1), (1, 0, 0), (.15-.02*abs(i-1))*day, .052, .036, .016) for i in range(3)]
    if kl == 'nhon': v += [vay_det((0, y0, z+r*.72), (0, .62, 1), (1, 0, 0), .20*day, .085, .016, .018)]
    if kl == 'dai': v += [vay_det((0, y0-.09+.075*i, z+r*(.86-.10*i)), (0, .35, 1), (1, 0, 0), .10*day, .045, .030, .016) for i in range(5)]
    vg = A((r*ep*.86, -.0, z-r*.38)); vu = A((.82, .52, -.26)); v += [vay_det(vg-vu*.03, vu, (.1, .35, 1), .20*day, .050, .038, .016)]; B.hai('vay', 'nguc', vg); B.moc('vay', vg+vu*.02, vg+vu*.22*day, .03, True)
    if kl != 'khong' and kd == 'dung': v += [vay_det((0, Y[2]-.02, z-R[2]*.8), (0, .7, -1), (1, 0, 0), .09*day, .045, .026, .015)]
    F['vay'] = lambda p: np.minimum.reduce([f(p) for f in v]); B.mem = .022
    B.moc('hong', (0, .10*dai, z), (0, .03, z), r); B.moc('lung', (0, .0, z), (0, -.06, z), r); B.moc('nguc', (0, -.09, z), (0, -.12, z), r); d = D(k, (0, -.02, z), (0, -.06, 2.36)); d.khop = B.khop['dau']; B.noi_dau = .07; B.than_ = F
    if g['hoa_van'] == 'soc': vach = [(-.105, .030), (.115*dai, .036), (.33*dai, .028)]; c3 = ma_mau(g['mau_hoa_van']); B.lop_cuoi = [(lambda p: buoc(.004, -.004, np.minimum.reduce([abs(p[:, 1]-y-.05*np.cos(9*(p[:, 2]-z)))-w for y, w in vach])), c3)]
    B.bung_f = lambda p: p[:, 2]-(z-r*.42+.10*np.maximum(0, p[:, 1]-.1)); B.k4 = dict(zb=z, zc=-1, soc=16.5/dai, soc_day=9.); mv = ma_mau(g['mau_vay']); B.lop_cuoi = getattr(B, 'lop_cuoi', [])+[(lambda p: buoc(.004, -.004, F['vay'](doi(p))-.002)*buoc(.0, .01, F['than'](p)-.004)*buoc(-.004, .010, d(p)), mv)]; return d


def bach_tuoc(B, g, D):
    """Bạch tuộc: đầu to, tám xúc tu, mỗi cái ba khớp phụ."""
    k = .30*g['dau_to']; S = g['dai']/1.15; B.S = S; F = {}; z = .30; bo = g['than_beo']; to = g['vay_to']; B.noi('hong', None, (0, 0, z)); B.noi('lung', 'hong', (0, 0, z+.03)); B.noi('nguc', 'lung', (0, 0, z+.06)); B.noi('co', 'nguc', (0, 0, z+.09)); B.noi('dau', 'co', (0, 0, z+.12)); B.moc('hong', (0, 0, z-.02), (0, 0, z+.01), .13); B.moc('co', (0, 0, z+.08), (0, 0, z+.10), .13); C = []
    for i in range(8):
        a = pi/8+i*pi/4; u = A((sin(a), -cos(a), 0)); P = [u*.08*bo+A((0, 0, z-.02)), u*.20*bo+A((0, 0, z*.52)), u*.33+A((0, 0, .055)), u*.47+A((0, 0, .032)), u*.57+A((0, 0, .075))]; r = A((.062, .050, .040, .029, .014))*to*(.8+.2*bo); Q = [[np.interp(t, range(5), A(P)[:, j]) for j in range(3)] for t in np.linspace(0, 4, 13)]; Q = A(Q)
        for _ in range(3): Q[1:-1] = (Q[:-2]+2*Q[1:-1]+Q[2:])/4
        Q[:, 2] = np.maximum(Q[:, 2], np.interp(np.linspace(0, 4, 13), range(5), r)+.001); C.append((Q, np.interp(np.linspace(0, 4, 13), range(5), r)))
        for j in range(3): n = f'phu_xuc_{i+1}_{j+1}'; p = Q[(1, 5, 9)[j]]; B.noi(n, f'phu_xuc_{i+1}_{j}' if j else 'hong', p); B.moc(n, p, Q[(5, 9, 12)[j]], r[j+1]*.8)
    F['than'] = lambda p: ell(p, (0, 0, z+.02), (.155*bo, .150*bo, .10)); T = [[(q[i], q[i+1], r[i], r[i+1]) for i in range(12)] for q, r in C]
    def xuc(p): return smin(.012, *[np.minimum.reduce([cap(p, *x) for x in t]) for t in T])
    F['xuc'] = xuc; B.mem = .05; d = D(k, (0, -.0, z+.05), (0, -.55, 1.72)); d.khop = B.khop['dau']; B.noi_dau = .08; B.than_ = F; B.duoi = []
    giac = [(q[i]*.5+q[i+1]*.5+A((0, 0, -r[i]*.9)), r[i]*.42) for q, r in C for i in range(4, 11)]; cay = cKDTree(A([x for x, _ in giac])); Rg = A([x for _, x in giac]); B.lop.append((lambda p: (lambda k_: buoc(.003, -.003, k_[0]-Rg[k_[1]]))(cay.query(p)), ma_mau(g['mau_phu']))); return d


def ran(B, g, D):
    """Rắn, sâu: nằm dài trên đất, đầu ngóc lên phía -Y."""
    bo, dai = g['than_beo'], g['than_dai']; S = g['dai']/1.55; B.S = S; F = {}; k = .150*g['dau_to']; h = g['ngoc']; dot = g['dot']; r = A((.058, .060, .068, .074, .070, .058, .040, .010))*bo; r = r if not dot else A((.080, .084, .088, .088, .086, .082, .070, .045))*bo; L = g['luon']*(.35 if dot else 1.)
    P = A([(0, -.30, .16+.34*h), (0, -.27, .09+.20*h), (0, -.12, .078), (.075*L, .08, .078), (-.085*L, .30*dai+.02, .075), (.075*L, .52*dai+.03, .062), (-.03*L, .72*dai+.03, .045), (0, .92*dai+.03, .016)]); q = np.linspace(0, 7, 43); m = np.stack([np.interp(q, range(8), P[:, i]) for i in range(3)], 1)
    for _ in range(5): m[1:-1] = (m[:-2]+2*m[1:-1]+m[2:])/4
    R = np.interp(q, range(8), r); R0 = R.copy(); m[:, 2] = np.maximum(m[:, 2], R+.001)
    if dot: R = R*(1+.10*np.cos(q*2*pi*1.25))
    F['than'] = lambda p: smin(.014, *[cap(p, m[i], m[i+1], R[i], R[i+1]) for i in range(42)]); I = lambda t: m[int(round(t*6))]
    B.noi('hong', None, I(2.6)); B.noi('lung', 'hong', I(1.9)); B.noi('nguc', 'lung', I(1.25)); B.noi('co', 'nguc', I(.6)); B.noi('dau', 'co', I(0)); D_ = [3.1, 4., 5., 6., 7.]
    for i in range(4): B.noi(f'duoi_{i+1}', f'duoi_{i}' if i else 'hong', I(D_[i])); B.moc(f'duoi_{i+1}', I(D_[i]), I(D_[i]*.5+D_[i+1]*.5), .04); B.moc(f'duoi_{i+1}', I(D_[i]*.5+D_[i+1]*.5), I(D_[i+1]), .04)
    B.moc('hong', I(3.), I(2.3), .05); B.moc('lung', I(2.), I(1.5), .05); B.moc('nguc', I(1.2), I(.8), .05); B.moc('co', I(.6), I(.1), .05)
    if g['mang_banh']: q0 = I(.55); F['banh'] = lambda p: ell(p, q0+A((0, .015, 0)), (.155, .038, .15)); B.mem = .03
    if dot:      # sâu: chân nhỏ hai bên
        ds = [(I(t), .030*bo) for t in np.arange(1.9, 6.3, .55)]; F['chan'] = lambda p: smax(.004, np.minimum.reduce([ell(doi(p-A((q_[0], 0, 0))), (.052*bo, q_[1], .022), (r_, r_, .028)) for q_, r_ in ds]), -p[:, 2]+.001); B.mem = .014
    d = D(k, m[0], (0, -.22, 2.02)); d.khop = B.khop['dau']; B.than_ = F; cay = cKDTree(m)
    def doc(p): return cay.query(p)[1]/6
    def bung(p): x, i = cay.query(p); t = np.gradient(m, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; n = A((0, 0, -1.))-t*(-t[:, 2:3]); n = np.where(abs(t[:, 2:3]) > .55, A((0, -1., 0))-t*(-t[:, 1:2]), n); n /= np.linalg.norm(n, axis=1)[:, None]; return R0[i]*.42-((p-m[i])*n[i]).sum(1)
    B.bung_f = bung; hv = g['hoa_van']; c3 = ma_mau(g['mau_hoa_van']); ngoai = lambda p: buoc(-.003, .006, bung(p))
    if hv == 'soc': B.k4 = None; B.lop.append((lambda p: buoc(-.12, .12, np.sin(2*pi*1.25*(doc_min(m, p)/6))-.1)*ngoai(p), c3))
    B.co_day = (I(.45), I(.1)-I(.9), .06); return d


def doc_min(m, p):
    """Vị trí liên tục dọc đường giữa m."""
    a, b = m[:-1], m[1:]; r = np.empty(len(p))
    for k in np.array_split(np.arange(len(p)), max(1, len(p)//20000)):
        w = p[k][:, None]-a[None]; u = (b-a)[None]; t = np.clip((w*u).sum(2)/(u*u).sum(2), 0, 1); d = np.linalg.norm(w-t[..., None]*u, axis=2); i = d.argmin(1); r[k] = i+t[np.arange(len(k)), i]
    return r


def _bo_sat(B, g, D): return bon_chan(B, g, D, xoe=g['chan_xoe'])
def _ech(B, g, D): return bon_chan(B, g, D, ech=True)
def _sau_chan(B, g, D): g.update(chan_to=min(g['chan_to'], 1.35)); return bon_chan(B, g, D, xoe=.75, sau_chan=True)
def _chim(B, g, D): g.update(ban_tay='canh', ban_chan='chim'); return hai_chan(B, g, D, chim=True)
DUOI.update(KN_.DUOI)
KHUNG = {**KN_.KHUNG, 'hai_chan': (hai_chan, 'hai_chan'), 'bon_chan': (bon_chan, 'bon_chan'), 'chim': (_chim, 'hai_chan'), 'ca': (ca, 'ca'), 'bo_sat': (_bo_sat, 'bon_chan'), 'ech': (_ech, 'bon_chan'), 'ran': (ran, 'ran'), 'con_trung': (hai_chan, 'hai_chan'), 'con_trung_bo': (_sau_chan, 'bon_chan')}

import con_bien      # cua, rùa biển, hải cẩu, sao biển và các thân 'tom', 'muc', 'sua', 'ca_ngua' của loại ca
CHUNG = {**con_bien.CHUNG, **CHUNG}; KHUNG.update(con_bien.KHUNG)

def __getattr__(ten):
    if ten == 'MAU': return mau_san()
    raise AttributeError(ten)
