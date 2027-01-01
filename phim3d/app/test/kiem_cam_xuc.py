"""Kiểm cảm xúc và tương tác trên bốn cỡ thân thử: chạm đúng chỗ, không lún, chân không trượt, đổi cảm xúc không giật. Chỉ cần numpy.
    python kiem_cam_xuc.py [tuong_tac | cam_xuc | chong]     (bỏ trống: cả ba)"""
import json, math, os, sys, traceback
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import xem_dang as X, tuong_tac as T, cam_xuc_than as C
DOI = [('lon', 'lon'), ('lon', 'be'), ('be', 'lon'), ('be', 'tron'), ('tron', 'khung'), ('khung', 'be')]


def tt(a):
    ten, c = a
    if ten == 'cong' and c in (('be', 'lon'), ('be', 'tron'), ('tron', 'khung')):
        try: T.tao(ten, *map(X.than, c)); return 'phải báo người được cõng quá to'
        except ValueError as e: return None if 'đổi vai' in str(e) else str(e)
    k = T.tao(ten, *map(X.than, c)); q = k.kiem(); loi = list(q['loi'])
    if (k.bpm, k.dai) and ten in ('lai_xe', 'cuoi', 'day_xe', 'khoac_vai', 'dat_tay', 'cong', 'khieu_vu') and not k.lap: loi.append('phải lặp được')
    d = k.nuong(12); json.dumps([d, k.nuong_vat(12), k.lich()])
    for i, (th, m) in enumerate(zip(k.nv, d)):
        # bản nướng dựng lại phải ra đúng chỗ như lời giải
        for j in (0, len(m['moc'])//2, len(m['moc'])-1):
            t, g, h = m['moc'][j]; x, y, z = m['cho'][j][1:]; Z = T.quay(0, 0, z); P = th.the({q_: T.quay(*v) for q_, v in g.items()}, np.array([x, y, 0])+Z @ (th.P['hong']+np.array(h)*th.dai_chan), Z @ T.quay(*g['hong'])); S = k.tinh(t)['the'][i]
            e = max(float(np.linalg.norm(P[q_][0]-S[q_][0])) for q_ in P)
            if e > .002*th.cao: loi.append(f'bản nướng lệch {e*100:.1f} cm')
        if k.lap:
            a, b = m['moc'][0], m['moc'][-1]; e = max(np.linalg.norm(T.quay(*a[1][q_])-T.quay(*b[1][q_])) for q_ in a[1])
            if e > .06 or np.abs(np.array(a[2])-b[2]).max() > .01: loi.append(f'vòng lặp không khớp đầu cuối ({e:.2f})')
        else:
            v = [np.array(q_[2]) for q_ in m['moc']]
            if max(np.linalg.norm(p-q_) for p, q_ in zip(v, v[1:])) > .22: loi.append('hông nhảy')
    for i, (th, m) in enumerate(zip(k.nv, k.nuong_xuong(24))):
        for b in 'TP':
            p = m[f'co_tay_{b}'][0]; e = np.linalg.norm(np.diff(p, 2, axis=0), axis=1)/th.cao; j = int(e.argmax())
            if e[j] > k.muc_giat:       # đấm, đập thì được nhanh hơn
                loi.append(f'nhân vật {i} tay {b} giật {e[j]:.3f} ở nhịp {(j+1)*k.bpm/1440:.2f}')
    return f"{ten} {c}: {loi}" if loi else None


def cx(a):
    n, ten = a; th = X.than(n); d = C.dung_im(th, ten, 3); q = C.kiem(th, d); json.dumps(d); nhe = C.dung_im(th, {ten: .25}, .5)
    if ten != 'binh_thuong':
        e = lambda x: sum(abs(v[-1][1]) for k, v in x['nut'].items() if k != 'nham_mat')
        if not e(nhe) < e(d)+1: return f'{ten}: mức nhẹ không nhẹ hơn mức mạnh'
    return None if q['dat'] else f'{ten} {n}: {q}'


def di(th, nhip=8., bpm=110, sai=.62):
    k = T.Kich('đi', [th], nhip, bpm, True); v = sai*th.dai_chan; k.cho[0] = [(-4, 0, 4*v, 0), (nhip+4, 0, -(nhip+4)*v, 0)]; k.di_deu(0)
    for i in range(int(nhip)*2+1): s = (1 if (i//2) % 2 == 0 else -1)*(i % 2); k.dang(0, i/2, {'hong': (2, 2*s, 7*s), 'nguc': (0, -2*s, -12*s), **{f'vai_{b}': (26*s*g, g*77, -g*3) for b, g in (('T', 1), ('P', -1))}}, (0, 0, .02*(i % 2)-.02))
    return k.nuong()[0]


def nhay(th):
    m = [(i, {'hong': (0, 6*s, 10*s), 'nguc': (0, -8*s, 0), 'vai_T': (0, -30*s, -20), 'vai_P': (0, -30*s, 20), 'khuyu_T': (0, -60, -30), 'khuyu_P': (0, 60, 30)}, (.05*s, 0, -.06*(i % 2))) for i, s in ((i, 1 if i % 2 else -1) for i in range(9))]
    return dict(ten='nhảy', bpm=120, lap=True, dai=8, moc=m, cham=[('co_chan_T', 0, 8), ('co_chan_P', 0, 8)], nut={'ham': [(0, .5), (8, .5)]})


def ch(n):
    th = X.than(n); loi = []; goc = di(th); xa = {}
    for ten in ('binh_thuong', 'buon', 'met', 'gian', 'say', 'so'):
        d = C.chong(th, goc, ten, 4); q = C.kiem(th, d); xa[ten] = -d['cho'][-1][2]
        if not q['dat']: loi.append(f'đi {ten} {q}')
        for k, a, e in d['cham']:       # bàn chân chạm đất phải đứng yên trong không gian
            if e-a < .15: continue
            p = []
            for i in range(math.ceil(a*24)+1, int(e*24)): t_, _ = C.tu_the(th, d, i); x, y, h = d['cho'][i][1:]; p.append((T.quay(0, 0, h) @ t_[k][0]+[x, y, 0])[:2])
            if len(p) > 1 and np.ptp(np.array(p), 0).max() > .012*th.cao: loi.append(f'đi {ten}: {k} trượt {np.ptp(np.array(p), 0).max()*100:.1f} cm'); break
    if not xa['buon'] < .75*xa['binh_thuong'] < xa['gian']: loi.append(f'buồn phải đi chậm, giận phải đi nhanh: {xa}')
    d = C.chong(th, nhay(th), 'nguong', giu_nhip=True); q = C.kiem(th, d); d0 = C.chong(th, nhay(th), 'binh_thuong', giu_nhip=True)
    if not q['dat']: loi.append(f'nhảy ngượng {q}')
    if abs(d['dai']-4) > .05 or abs(d['nhip_goc'][-1]-8) > .1: loi.append('giữ nhịp nhạc hỏng')
    if d['nut']['ham'][30][1] != .5: loi.append('miệng hát của động tác gốc phải thắng')
    tay = np.mean([np.linalg.norm(C.tu_the(th, d, i)[0]['co_tay_P'][0]-C.tu_the(th, d0, i)[0]['co_tay_P'][0]) for i in range(10, 90, 8)])/th.cao
    if tay > .15: loi.append(f'tay đang nhảy phải được giữ, lệch {tay:.2f}')
    # đổi và trộn cảm xúc liên tiếp, đổi khi lần trước chưa xong
    d = C.dung_im(th, C.DongCam('vui').dat(.8, 'khoc', trong=.7).dat(1.2, {'tuc_dien': .6, 'nham_hiem': .4}, trong=.6).dat(2.2, 'nguong', .5), 3.5); q = C.kiem(th, d, .035)
    if not q['dat']: loi.append(f'đổi cảm xúc {q}')
    v = {k: np.abs(np.diff([x for _, x in u])).max() for k, u in d['nut'].items() if k != 'nham_mat'}
    if max(v.values()) > .4: loi.append(f'mặt đổi giật {v}')
    return f'{n}: {loi}' if loi else None


def chay(a):
    f, x = a
    try: return globals()[f](x)
    except Exception: return f'{f} {x}: {traceback.format_exc(limit=-3)}'


if __name__ == '__main__':
    chon = sys.argv[1:] or ['tuong_tac', 'cam_xuc', 'chong']; V = []
    if 'tuong_tac' in chon: V += [('tt', (t, c)) for t in ('om', 'khoac_vai', 'cong', *T.TUONG_TAC) for c in (DOI if T.TUONG_TAC[t][1] == 2 else [(n,) for n in X.THAN])][:]; V = list(dict.fromkeys(V))+[('tt', (t, c)) for t in ('om', 'khoac_vai', 'khieu_vu', 'dau_vo') for c in (('bung', 'lon'), ('bung', 'bung'), ('tron', 'bung'), ('be', 'bung'))]
    if 'chong' in chon: V += [('ch', n) for n in X.THAN]
    if 'cam_xuc' in chon: V += [('cx', (n, c)) for c in C.CAM_XUC for n in X.THAN]
    loi = []
    if len(C.CAM_XUC) < 24: loi.append('phải có ít nhất 24 cảm xúc')
    for f, x in ((lambda: C.DongCam().dat(1, 'khong_co'), "không có cảm xúc"), (lambda: C.DongCam().dat(1, 'vui', 3), 'mức cảm xúc'), (lambda: T.tao('bat_tay', X.than('lon')), 'cần 2 nhân vật'), (lambda: T.Than({'hong': (0, 0, 1)}), 'thiếu khớp')):
        try: f(); loi.append(f'phải báo lỗi: {x}')
        except ValueError as e: x in str(e) or loi.append(f'báo lỗi chưa rõ: {e}')
    with Pool(max(1, min(8, os.cpu_count() or 1))) as p: loi += [q for q in p.imap_unordered(chay, V) if q]
    print(f'{len(V)} mục, {len(loi)} lỗi'); print('\n'.join(loi)); sys.exit(1 if loi else 0)
