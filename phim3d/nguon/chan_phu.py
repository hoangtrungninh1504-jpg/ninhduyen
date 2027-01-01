"""Chân phụ và tay giơ sẵn cho con vật nhiều chân (cua, ốc mượn hồn...). Con vật khai trong kq:

    chan_phu = [(khớp gốc, khớp gối, điểm chân chạm đất, chi mẫu)]      bước theo chi mẫu ('chan_T'...), chân chạm đất không trượt
    tay_nang = dict(goc=(thấp, ngang, cao), ngang=(ra ngoài, ra trước), co=.8)      tay ngắn không buông xuống được: đổi góc giơ tay từ -90..90 độ sang khoảng này"""
import numpy as np
from xuong import A, LEN, chuan, khung, nhan, quanh, hai_doan, T_


def _bot_nghieng(x, c):
    """Nghiêng ít thì bớt còn c phần; lộn trọn vòng 360 độ thì vẫn trọn vòng, kẻo tiếp đất xong còn dở vòng rồi giật về."""
    v = 360*np.floor(x/360); return v+np.interp(x-v, (0, 60, 300, 360), (0, 60*c, 360-60*c, 360))


def hop_dang(K, r):
    """Đổi kênh tay, chân cho con thân thấp: tay buông thành càng giơ trước ngực, vẫn vẫy, nhảy theo cùng động tác."""
    if r.get('chan_phu'):      # chân đã xoè rộng: thế đứng của người không được kéo chân vào giữa, kẻo vướng các chân khác
        toi = (np.asarray(K['chan_T'])[:, 1]+np.asarray(K['chan_P'])[:, 1])/2*.7      # cả thân đi tới (lộn nhào, nhảy xa) thì chân đi theo đủ, không tụt lại
        for t in 'TP': K['chan_'+t] = np.asarray(K['chan_'+t])*(.3, .3, 1.)+np.stack([0*toi, toi, 0*toi], 1)
        z = np.asarray(K['hong'])[:, 2]; K['hong'] = np.c_[np.asarray(K['hong'])[:, :2], np.where(z < 0, -.17*np.tanh(-z/.17), z)]      # ngồi, nhún sâu: bụng sát đất là vừa
        for q in ('hong_x', 'lung'): K[q] = np.stack([_bot_nghieng(np.asarray(K[q])[:, i], c) for i, c in enumerate((.3, .6, .35))], 1)      # thân bẹt cúi nhiều là miệng chúi xuống đất
    k = r.get('tay_nang')
    if not k: return
    for t in 'TP':
        v = np.array(K['tay_'+t], float); l = np.linalg.norm(v, axis=1); u = v/np.maximum(l, 1e-6)[:, None]; e = np.degrees(np.arcsin(np.clip(u[:, 2], -1, 1))); g = np.radians(np.interp(e, (-90, 0, 90), k['goc'])); h = u[:, :2]+A(k['ngang'])*(1-np.linalg.norm(u[:, :2], axis=1))[:, None]; h[:, 0] = np.maximum(h[:, 0], k.get('ra', .12)); h = chuan(h)
        d = np.clip(l, k.get('dai', .55), 1)*np.interp(e, (-90, 0, 90), (k.get('co', .8), .95, 1.)); K['tay_'+t] = np.c_[h*np.cos(g)[:, None], np.sin(g)]*d[:, None]; K['long_'+t] = np.tile(A(k.get('long', (1., 0, -.45)), float), (len(v), 1)); K['huong_'+t] = np.zeros((len(v), 3)); K['gap_'+t] = np.asarray(K['gap_'+t])*.5
        K['khuyu_'+t] = np.asarray(K['khuyu_'+t])*.4


def buoc_theo(X, R, r, dat, cao_dat):
    """Đặt các chân phụ: cùng quãng dời với chân mẫu nên đứng yên khi chân mẫu đứng yên, kể cả lúc bò ngang và quay người."""
    for a, b, p, mau in r.get('chan_phu') or ():
        if mau not in dat or a not in X.ten: continue
        c = X.chi[mau]; q, phi = dat[mau][0], dat[mau][1]; ia, ib = X.so(a), X.so(b); g = X.cha[ia]; G = R.G[:, g]; Z = quanh(LEN, np.asarray(phi, float)); san = A((X.D[c.ban][0], X.D[c.ban][1], 0.)); P0 = A(p, float); goc_q = q-np.stack([0*phi, 0*phi, cao_dat(q)], 1); dich = goc_q+nhan(Z, P0-san); dich[:, 2] += cao_dat(dich)      # bỏ phần đất dưới chân mẫu, lấy đất dưới chính chân này
        D0, D1 = X.D[ia], X.D[ib]; d1, d2 = np.linalg.norm(D1-D0), np.linalg.norm(P0-D1); tren = nhan(G, np.broadcast_to(LEN, (R.T, 3))); goc = R.diem(g, D0); B, C, _, be = hai_doan(goc, dich, d1, d2, tren); be0 = chuan(D1-D0-(P0-D0)*((D1-D0)@(P0-D0))/((P0-D0)@(P0-D0)))
        if be0[2] < .2: be0 = A((0, 0, 1.))
        R.dat(ia, khung(B-goc, be)@khung(D1-D0, be0).T); R.dat(ib, khung(C-B, be)@khung(P0-D1, be0).T); R.P[:, ib] = B
