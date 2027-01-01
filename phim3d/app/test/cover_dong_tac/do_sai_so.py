"""So kết quả cover_dong_tac.py với đáp án của dung_video.py.

    python do_sai_so.py <thư mục video thử> <thư mục kết quả> [tên đoạn ...] [--json tệp]
Mỗi người một dòng: sai khớp (cm, sau khi trừ giữa hông và chỉnh một tỉ lệ chung), sai khớp sau khi xoay khớp nhất, sai hướng xương (độ),
sai hướng quay mặt so với máy (độ), sai đường đi (cm, chỉnh một tỉ lệ), số lần đổi nhầm người, giật (cm mỗi khung bình phương, trên phần thật có).
"""
import json, os, sys
import numpy as np
CHINH = [11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28]
XUONG = [(11, 13), (13, 15), (12, 14), (14, 16), (23, 25), (25, 27), (24, 26), (26, 28)]


def doc(tep):
    d = json.load(open(tep, encoding='utf-8')); K = np.array([[p or [np.nan] * 3 + [0] for p in k] for k in d['khop']], float); return d, K[..., :3], K[..., 3], np.array(d['goc'], float)


def xoay_khop(a, b):
    """Ma trận quay đưa a về b tốt nhất."""
    u, _, v = np.linalg.svd(a.T @ b); d = np.sign(np.linalg.det(v.T @ u.T)); return v.T @ np.diag([1, 1, d]) @ u.T


def do(that, tep):
    """that: đáp án một đoạn. Trả số đo của một tệp kết quả."""
    d, K, T, G = doc(tep); i0 = round(d['bat_dau'] * 24); N = len(that['nguoi'][0]['khop']); n = min(len(K), N - i0); K, T, G = K[:n], T[:n], G[:n]
    B = [np.array(p['khop'])[i0:i0 + n] for p in that['nguoi']]; Bg = [np.array(p['goc'])[i0:i0 + n] for p in that['nguoi']]
    # đáp án ở hệ căn phòng; kết quả chỉ biết hướng so với máy quay, nên xoay đáp án cho máy đầu mỗi cú nhìn thẳng +Y
    dau = np.array([max(c for c in that['cu'] if c <= (i0 + i) / 24 + 1e-6) for i in range(n)]); may = np.array(that['may'])[np.round(dau * 24).astype(int)]; r = np.arctan2(may[:, 3] - may[:, 0], may[:, 4] - may[:, 1]); o = r * 0
    X = np.stack([np.stack([np.cos(r), -np.sin(r), o], -1), np.stack([np.sin(r), np.cos(r), o], -1), np.stack([o, o, o + 1], -1)], 1); B = [np.einsum('nab,njb->nja', X, b) for b in B]; Bg = [np.einsum('nab,nb->na', X, b) for b in Bg]
    ok = ~np.isnan(K[:, CHINH, 0]).any(1); Kc = K - K[:, [23, 24]].mean(1, keepdims=True); E = []
    for b, g in zip(B, Bg):
        bc = b - g[:, None]; x, y = Kc[ok][:, CHINH], bc[ok][:, CHINH]; s = (x * y).sum() / (x * x).sum(); E.append(np.linalg.norm(x * s - y, axis=-1).mean(1))
    ai = np.argmin(np.array(E), 0) if len(E) > 1 else np.zeros(ok.sum(), int)
    chon = int(np.bincount(ai).argmax()); b, g = B[chon], Bg[chon]; bc = b - g[:, None]; x, y = Kc[ok][:, CHINH], bc[ok][:, CHINH]; s = (x * y).sum() / (x * x).sum()
    rx = [np.linalg.norm((p * s) @ xoay_khop(p, q).T - q, axis=-1).mean() for p, q in zip(x, y)]
    h = lambda A, i, j: (A[:, j] - A[:, i]) / np.linalg.norm(A[:, j] - A[:, i], axis=-1, keepdims=True); bo = Kc[ok], bc[ok]
    xg = [np.degrees(np.arccos(np.clip((h(bo[0], i, j) * h(bo[1], i, j)).sum(-1), -1, 1))) for i, j in XUONG]
    huong = lambda A: np.arctan2(*(A[:, 11, :2] - A[:, 12, :2] + A[:, 23, :2] - A[:, 24, :2]).T[::-1]); q = np.degrees((huong(bo[0]) - huong(bo[1]) + np.pi) % (2 * np.pi) - np.pi)
    cu = [c for c in that['cu'] if i0 / 24 <= c < (i0 + n) / 24] or [i0 / 24]; moc = sorted({0, *[max(0, round(c * 24) - i0) for c in cu], n}); di, tl = [], []
    for a, e in zip(moc[:-1], moc[1:]):                # mỗi cú máy so riêng vì chỗ đứng qua cú cắt không so được
        if e - a < 6: continue
        p, r = G[a:e] - G[a:e].mean(0), g[a:e] - g[a:e].mean(0); dai = np.linalg.norm(np.ptp(r, axis=0)); di.append(np.linalg.norm(p * s - r, axis=1).mean()); tl.append((np.linalg.norm(np.ptp(p, axis=0)) * s, dai))
    gi = lambda A: np.nanmean(np.linalg.norm(np.diff(A, 2, axis=0), axis=-1)) if len(A) > 2 else 0
    cao = np.linalg.norm(b[:, :, 2].max(1).mean())
    return dict(nguoi=chon + 1, khung=int(n), thay=round(float(ok.mean()), 3), khop_cm=round(float(np.linalg.norm(x * s - y, axis=-1).mean() * 100), 1), khop_xoay_cm=round(float(np.mean(rx) * 100), 1), xuong_do=round(float(np.mean(xg)), 1),
                chan_do=round(float(np.mean(xg[4:])), 1), huong_do=round(float(np.abs(q).mean()), 1), huong_lech=round(float(np.median(q)), 1), di_cm=round(float(np.mean(di) * 100), 1), quang=[[round(float(a), 2), round(float(c), 2)] for a, c in tl], nham=round(float((ai != chon).mean()), 3),
                giat_cm=round(float((gi(Kc[:, CHINH]) - gi(bc[:, CHINH])) * 100), 2), tin=round(float(T[:, 11:].mean()), 2), may=[c['may'] for c in d['cu']], ngua=[c['ngua'] for c in d['cu']])


def main(a):
    ra = None
    if '--json' in a: i = a.index('--json'); ra = a[i + 1]; del a[i:i + 2]
    ten = a[2:] or sorted(f[:-10] for f in os.listdir(a[0]) if f.endswith('.that.json')); tat = {}
    print(f"{'đoạn':<11}{'người':>5}{'thấy':>6}{'khớp':>7}{'xoay':>6}{'xương':>7}{'chân':>6}{'hướng':>7}{'lệch':>7}{'đi cm':>7}{'nhầm':>6}{'giật':>6}{'tin':>5}  quãng đo/thật, máy, ngửa")
    for t in ten:
        that = json.load(open(os.path.join(a[0], t + '.that.json'))); d = os.path.join(a[1], t, 'dong_tac'); tep = sorted(f for f in os.listdir(d) if f.endswith('.dongtac.json')) if os.path.isdir(d) else []
        if not tep: print(f'{t:<11} KHÔNG RA NGƯỜI NÀO')
        for f in tep:
            r = do(that, os.path.join(d, f)); tat[f'{t}/{f[0]}'] = r
            print(f"{t:<11}{r['nguoi']:>5}{r['thay']:>6.2f}{r['khop_cm']:>7}{r['khop_xoay_cm']:>6}{r['xuong_do']:>7}{r['chan_do']:>6}{r['huong_do']:>7}{r['huong_lech']:>7}{r['di_cm']:>7}{r['nham']:>6}{r['giat_cm']:>6}{r['tin']:>5}  {r['quang']} {r['may']} {r['ngua']}")
    if tat: print('trung bình', {k: round(float(np.mean([r[k] for r in tat.values()])), 1) for k in ('khop_cm', 'khop_xoay_cm', 'xuong_do', 'huong_do', 'di_cm')})
    if ra: json.dump(tat, open(ra, 'w'), indent=1)
    return tat


if __name__ == '__main__': main(sys.argv[1:])
