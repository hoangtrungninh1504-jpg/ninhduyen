"""Đứng khác bên cửa xe: tự đi vòng qua đầu hay đuôi, không xuyên thân xe, không cắt góc, không khựng, không quay tít; nhiều người cùng vòng không chồng nhau; bước cuối tới cửa không khuỵu sát đất.
    python kiem_vong_xe.py [xe...| --nhom]      -> xe: bốn phía, mọi ghế, xuôi và ngược chiều; --nhom: nhiều người cùng vòng, bước cuối"""
import itertools, json, math, os, sys
sys.path.insert(0, os.environ.get('NTV_NGUON') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import numpy as np, phim, len_xe as LX, xe_song
nhac = []; phim.canh_bao = lambda c: nhac.append(c)
AI = ('be_na', 'ong_noi', 'co_lan'); loi = []; gan = {}; NHOM = sys.argv[1:] == ['--nhom']; DS = [] if NHOM else sys.argv[1:] or list(xe_song.XE)
def doi(ds, i): return min(float(np.linalg.norm((a._noi_cho()[0][i]-b._noi_cho()[0][i])[:2])) for a, b in itertools.combinations(ds, 2))
def tao(k): p = phim.Phim('phong', giay=20); return p, p.them(k, s=60, lan=0, toc_do=0)
# đứng bốn phía xe, mọi ghế, xe xuôi và ngược chiều: cả đường tới cửa phải ngoài vỏ xe, đường không thừa vòng, người không khựng, không quay tít
from scipy.spatial import cKDTree
def toi_cua(p, x, a, cho, g, t0=.1):
    """Đo đường đi bộ từ chỗ đứng tới cửa."""
    nhac.clear(); a.len_xe(t0, x, cho); r = a.chuyen_xe[-1]; pos, huong = a._noi_cho()[:2]; T = (np.arange(len(pos))-1)/24; i = np.flatnonzero((T >= t0) & (T <= r.t0)); P = pos[i, :2]; X, h, _, _ = x._vi_tri(0); c, s = math.cos(h), math.sin(h); D = (P-np.array(X[:2]))@np.array([[c, -s], [s, c]])
    V = LX._vet_xe(x, a._cao); xa = cKDTree(V).query(D)[0]; v = np.linalg.norm(np.diff(P, axis=0), axis=1)*24; giua = v[10:-10]; H = np.unwrap(huong[i])
    return dict(xa=float(xa.min()), can=min(float(xa[0]), float(xa[-1])), dai=float(v.sum()/24), khung=float(giua.min()/max(giua.max(), .01)) if len(giua) > 4 else 1., quay=float(np.degrees(abs(np.diff(H))).max()*24), tong=float(np.degrees(abs(np.diff(H)).sum())), nhac=any('đi xuyên qua thân' in q for q in nhac), r=r)
so = {}
for k in DS:
    for nguoc in (False, True):
        g = -1 if nguoc else 1; p = phim.Phim('phong', giay=16); x = p.them(k, s=60, lan=0, toc_do=0, nguoc=nguoc); K = x._do()
        for cho, c in LX.cac_cho(x).items():
            if nguoc and cho not in ('lai', 'ben', 'sau'): continue
            for phia, (u, v) in dict(trai=(K['hi'][0]+1, c['cua'][1]), phai=(K['lo'][0]-1, c['cua'][1]), dau=(.2, K['lo'][1]-1), duoi=(.2, K['hi'][1]+1)).items():
                a = p.dien_vien('ong_noi' if phia in ('trai', 'dau') else 'be_na', s=60-v*g, ngang=u*g); d = toi_cua(p, x, a, cho, g); ten = f'{k}{"<" if nguoc else ""} {cho} từ phía {phia}'; p.nv.remove(a); so[ten] = d
                thang = math.dist((u, v), c['cua']); vong = thang+2*(K['hi'][1]-K['lo'][1]+K['hi'][0]-K['lo'][0])/2+2.2
                if d['xa'] < min(.17, d['can']-.07): loi.append(f"{ten}: đi cách vỏ xe có {d['xa']:.2f} m")
                if d['nhac']: loi.append(f'{ten}: tự vòng được mà vẫn nhắc')
                if d['dai'] > vong: loi.append(f"{ten}: đi vòng quá xa {d['dai']:.1f} m")
                if d['khung'] < .8: loi.append(f"{ten}: khựng giữa đường {d['khung']:.2f}")
                if d['quay'] > 420 or d['tong'] > 480: loi.append(f"{ten}: quay tít {d['quay']:.0f} độ/giây, cả thảy {d['tong']:.0f} độ")
gan['vong_xa_nho_nhat'] = round(min(d['xa'] for d in so.values()), 2) if so else 9
# ba người cùng đứng sai bên, cùng vòng sang: không đi chồng lên nhau; đường tới đó vẫn không xuyên xe
for k, cho in () if not NHOM else (('bac_buyt', ('sau', 'sau_2', 'sau_3')), ('canh_sat', ('lai', 'sau')), ('gio', ('lai', 'ben', 'sau')), ('xe_may', ('lai', 'sau'))):
    p, x = tao(k); cx, cy = LX.cac_cho(x)[cho[0]]['cua']; ds = [p.dien_vien(n, s=60-cy-.9+.9*i, ngang=-cx-math.copysign(1.2, cx)) for i, n in zip(range(len(cho)), AI)]; nhac.clear(); [a.len_xe(.1, x, c) for a, c in zip(ds, cho)]
    het = min(a.chuyen_xe[0].t0 for a in ds); gan[f'cho_len_vong_{k}'] = round(min(doi(ds, i) for i in range(2, int(het*24)+1)), 2); V = cKDTree(LX._vet_xe(x, 1.6)); X = np.array(x._vi_tri(0)[0][:2])
    for a in ds: P = a._noi_cho()[0]; g = (np.arange(len(P))-1)/24 < a.chuyen_xe[0].t0; xa = float(V.query(P[g][:, :2]-X)[0].min()); xa < .15 and loi.append(f'{k} {a.ten}: nhiều người cùng vòng mà đi cách vỏ xe có {xa:.2f} m')
    if gan[f'cho_len_vong_{k}'] < .4: loi.append(f"{k}: cùng vòng mà chồng nhau {gan[f'cho_len_vong_{k}']} m")
    if any('đi xuyên' in q for q in nhac): loi.append(f'{k}: nhiều người cùng vòng mà vẫn nhắc')
# đi sát tới xe hai bánh: bước cuối dở dang không được kéo cả người khuỵu xuống
for ai, k, s0, ng in () if not NHOM else (('cu_ti', 'xe_dap', 98, 2.2), ('cu_ti', 'xe_dap', 98, 1.5), ('ong_noi', 'tau_hoa', 98, 2.4), ('ong_noi', 'tau_hoa', 97, 3)):
    p = phim.Phim('phong', giay=6); x = p.them(k, s=100, lan=0, toc_do=0); a = p.dien_vien(ai, s=s0, ngang=ng); a.len_xe(.3, x); q = a._dung_san(); z = q['R'].P[:, a.X.vai_tro['hong'], 2]; m = (q['T'] > 0) & (q['T'] < a.chuyen_xe[0].t0-.1); gan[f'khuyu_{ai}_{k}_{ng}'] = v = round(float(z[m].min()/z[1]), 2)
    if v < .85: loi.append(f'{ai} đi tới {k} từ s={s0}, ngang={ng}: khuỵu còn {v} chiều cao hông')
print(json.dumps(gan)); print('\n'.join(loi) or 'ĐẠT'); sys.exit(bool(loi))
