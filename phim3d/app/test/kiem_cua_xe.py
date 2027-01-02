"""Nhiều người lên, xuống một cửa không đứng chồng nhau; đứng khác bên cửa thì tự đi vòng qua đầu hay đuôi xe, không xuyên thân xe, không cắt góc; xe đang chạy thì không vòng được, phải nhắc rõ."""
import itertools, json, math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import numpy as np, phim, len_xe as LX, xe_song
nhac = []; phim.canh_bao = lambda c: nhac.append(c)
AI = ('be_na', 'ong_noi', 'co_lan'); loi = []; gan = {}
def doi(ds, i): return min(float(np.linalg.norm((a._dung_san()['pos'][i]-b._dung_san()['pos'][i])[:2])) for a, b in itertools.combinations(ds, 2))
def tao(k): p = phim.Phim('phong', giay=12); return p, p.them(k, s=60, lan=0, toc_do=0)
for k, cho in (('bac_buyt', ('sau', 'sau_2', 'sau_3')), ('lam_lam', ('sau', 'sau_2', 'sau_3')), ('tau_hoa', ('lai', 'sau', 'sau_2')), ('thuyen', ('lai', 'sau', 'sau_2')), ('ben_ut', ('lai', 'sau', 'sau_2'))):
    for nhanh in (1.4, .1):      # xuống lần lượt, xuống gần như cùng lúc
        p, x = tao(k); ds = [p.dien_vien(n, s=60) for n in AI]; [a.len_xe(0, x, c) for a, c in zip(ds, cho)]; [a.xuong_xe(1+nhanh*i) for i, a in enumerate(ds)]; gan[f'xuong_{k}_{nhanh}'] = round(doi(ds, -1), 2)
    a, b, c = ds; a.di(8, ngang=b._cuoi_duong()[1]+math.copysign(1.5, b._cuoi_duong()[1])); gan[f'di_tiep_{k}'] = round(doi(ds, -1), 2)
    p, x = tao(k); q = LX.cac_cho(x)['sau_2']['cua']; cx, cy = q; ds = [p.dien_vien(n, s=60-cy-1+i*1., ngang=(cx or .01)*1.9 if abs(cx) > .3 else (i-1)*1., quay=0) for i, n in enumerate(AI)] if abs(cx) > .3 else [p.dien_vien(n, s=60-cy-1.6, ngang=i-1) for i, n in enumerate(AI)]
    cung = [c for c, v in LX.cac_cho(x).items() if math.hypot(v['cua'][0]-cx, v['cua'][1]-cy) < .1][:3]; ds = ds[:len(cung)]; [n.len_xe(.1, x, c) for n, c in zip(ds, cung)]
    if len(ds) > 1:      # lúc mọi người còn dưới đất, đang đi tới hay chờ nhảy
        T = ds[0]._dung_san()['T']; het = min(n.chuyen_xe[0].t0 for n in ds)+.15; gan[f'cho_len_{k}'] = round(min(doi(ds, i) for i in range(2, int(het*24))), 2)
def khit(ds, tu, den):      # khoảng cách ba chiều nhỏ nhất, kể cả lúc đang nhảy giữa không trung
    T = ds[0]._dung_san()['T']; g = (T >= tu) & (T <= den); return min(float(np.linalg.norm(a._dung_san()['pos'][g]-b._dung_san()['pos'][g], axis=1).min()) for a, b in itertools.combinations(ds, 2))
for k, cho in (('bac_buyt', ('sau', 'sau_2', 'sau_3')), ('lam_lam', ('sau', 'sau_2', 'sau_3')), ('ben_ut', ('sau', 'sau_2'))):
    p, x = tao(k); cx, cy = LX.cac_cho(x)[cho[0]]['cua']; ds = [p.dien_vien(n, s=60-cy-1-.9*i, ngang=cx+math.copysign(1.6, cx) if abs(cx) > .3 else .8*(i-1)) for i, n in zip(range(len(cho)), AI)]; [a.len_xe(.2+.3*i, x, c) for i, (a, c) in enumerate(zip(ds, cho))]; gan[f'nhay_len_{k}'] = round(khit(ds, .1, max(a.chuyen_xe[0].t1 for a in ds)), 2)
    for nhanh in (.1, .3): p, x = tao(k); ds = [p.dien_vien(n, s=60) for n in AI[:len(cho)]]; [a.len_xe(0, x, c) for a, c in zip(ds, cho)]; [a.xuong_xe(1+nhanh*i) for i, a in enumerate(ds)]; gan[f'nhay_xuong_{k}_{nhanh}'] = round(khit(ds, 1, 9), 2)
for k in ('lam_lam', 'bac_buyt', 'thuyen', 'ben_ut'):      # ba người gọi lên gần như cùng lúc, đứng theo mọi thứ tự: ai cũng nhảy từ sát cửa, không bay ngang từ xa
    C = LX.cac_cho(tao(k)[1]); cho = [c for c, v in C.items() if math.dist(v['cua'], C['sau']['cua']) < 1.6][:3]; cx, cy = C['sau']['cua']; xa = 0; g_ = 9
    for thu, nhanh in itertools.product(itertools.permutations(range(len(cho))), (0, .3)):
        p, x = tao(k); ds = [p.dien_vien(AI[i], s=60-cy-2.5+j if abs(cx) < .3 else 58.5-cy+j, ngang=.9*(j-1) if abs(cx) < .3 else cx+math.copysign(1.5, cx)) for i, j in enumerate(thu)]; [a.len_xe(.2+nhanh*i, x, c) for i, (a, c) in enumerate(zip(ds, cho))]; g_ = min(g_, khit(ds, .2, max(a.chuyen_xe[0].t1 for a in ds)))
        for a in ds:
            q = a.chuyen_xe[0]; K = q.cua(q.t0); X, h = p.duong(K[0]); d = float(np.linalg.norm(a._dung_san()['pos'][int(q.t0*24)][:2]-(X[0]+math.cos(h)*K[1], X[1]+math.sin(h)*K[1]))); xa = max(xa, d)
    gan[f'nhay_ba_{k}'] = round(g_, 2)
    if xa > 1.5: loi.append(f'{k}: có người nhảy lên từ chỗ cách cửa {xa:.1f} m')
for t, v in gan.items():
    if v < (.4 if t.startswith('cho_len') else .3 if t.startswith('nhay') else .5):      # đang đi tới cửa thì được lướt sát nhau
        loi.append(f'{t}: hai người cách nhau có {v} m')
# xe đỗ: đứng sai bên thì tự vòng, khỏi nhắc; xe đang chạy: không vòng được, phải nhắc (đường vòng đo kỹ ở kiem_vong_xe.py)
def chui_gam(x, c):
    """Quái vật khổng lồ gầm cao hơn đầu người: lối thẳng dưới gầm, giữa hai bánh, thoáng hơn .2 m thì đi thẳng là đúng."""
    import numpy as np
    if 'co_xe' not in x.xe: return False
    V = LX._vet_xe(x, 1.1); P = np.stack([np.linspace(-abs(c['cua'][0]), abs(c['cua'][0]), 60), np.full(60, c['cua'][1])], 1); return np.linalg.norm(V[:, None]-P[None], axis=2).min() > .2
for k in xe_song.XE:
    for cho, c in ((a, b) for a, b in LX.cac_cho(tao(k)[1]).items() if abs(b['cua'][0]) > .3):
        for dung, toc in ((1, 0), (-1, 0), (-1, 3)):
            p = phim.Phim('phong', giay=12); x = p.them(k, s=60, lan=0, toc_do=toc); nhac.clear(); a = p.dien_vien('be_na', s=60-c['cua'][1], ngang=c['cua'][0]*dung+math.copysign(1.2, c['cua'][0]*dung)); a.len_xe(.1, x, cho); co = any('đi xuyên qua thân' in q for q in nhac)
            if co != bool(toc): loi.append(f'{k} {cho}: xe {"đang chạy" if toc else "đang đỗ"}, đứng {"đúng" if dung > 0 else "sai"} bên mà {"có" if co else "không"} nhắc')
            if not toc and (dung < 0) != any(d.get('vong') is not None for d in a._xep_di()) and dung < 0 and not chui_gam(x, c): loi.append(f'{k} {cho}: đứng sai bên, xe đỗ mà không đi vòng')
print(json.dumps(gan)); print('\n'.join(loi) or 'ĐẠT'); sys.exit(bool(loi))
