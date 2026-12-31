"""Diễn viên: nhân vật có tay chân đi lại, nhảy múa, diễn trong phim. Dùng chung mọi lệnh nét mặt, lời nói, máy quay với xe và thú.

    na = p.dien_vien('na', s=100, ngang=-2)
    na.di(0, s=104); na.lam(3, 'nhay_lac_hong', den=8, bpm=120); na.lam(8.2, {0: dict(tay_P=(.3, .3, .9)), ...}, nhip=2)
"""
import math, json, zlib, random
import numpy as np
import bpy
from mathutils import Vector
from chung import vat_the, bo_suu_tap
from phim import NhanVat, KHUNG_GIAY, _so, _moc, canh_bao, muot01
from xuong import *
from dong_tac_chay import *
from dong_tac_chay import _loi
import net_mat, tao_hinh, thu_vien_dt, nv_ghep
F_ = KHUNG_GIAY


class DienVien(NhanVat):
    def __init__(s, phim, t, ten, ma, s0, ngang, quay=0., co=1.):
        """t: Than đã nặn. s0, ngang: chỗ đứng (mét dọc đường, mét lệch tim đường, dương là trái)."""
        c = bo_suu_tap('DV_'+ma, phim.cot); goc = vat_the(ma, None, c); X = t.X
        for k, (g, a, b) in {'ham': (0, 0, 1), 'cuoi': (.3, -1, 1), 'tron': (0, 0, 1), 'nham_mat': (0, 0, 1), 'may': (0, -1, 1), 'nhin_x': (0, -1, 1), 'nhin_z': (0, -1, 1), 'quang_duong': (0, -1e5, 1e5)}.items(): goc[k] = float(g); goc.id_properties_ui(k).update(min=a, max=b, soft_min=a, soft_max=b)
        goc['ten_nhan_vat'] = ten; super().__init__(phim, goc, None, s0, ngang, 0.); s.ten, s.ma, s.X, s.t, s.co = ten, ma, X, t, co; s.la_nguoi = True; s.ghep = getattr(t, 'r', None) is not None
        if s.ghep: t._len(ma, c, goc); s.ox, s.luoi = t.ox, t.luoi; nv_ghep.moc_da(t)
        else: s.ox, s.luoi = tao_hinh.len_blender(t, ma, c, goc)
        s.lenh, s.di_, s.quay_ = [], [], []; s.huong0 = math.radians(quay); s.L = X.L*co; s._kq = None; s.kiem = {}; s.mau_nen = 'dung_tho'
        V = np.concatenate([*t.V, *(nv_ghep._dinh(o) for o in t.dau_vat)] if s.ghep else [m['v'] for m in t.manh])*co; s._V = V; s._cao, s._truoc = float(V[:, 2].max()), float(-V[:, 1].min())*.75; s._than_ = _Than(s); s._goc_ro = 90.

    # ── lệnh cho cảnh
    def di(self, t, s=None, ngang=None, kieu='di', toc=None, den=None, quay_mat=True):
        """Đi tới mét s, lệch ngang mét. Bắt đầu ở giây t; toc m/giây hoặc den: giây tới nơi. Trả về giây tới nơi.
        kieu: di, chay, ron_ren, nhun_nhay, hung_dung, met. quay_mat=False: vẫn nhìn hướng cũ (đi lùi, đi ngang)."""
        if kieu not in DANG_DI: raise _loi(kieu, list(DANG_DI), 'dáng đi')
        d = dict(t=_so(t, 'thời điểm'), s=None if s is None else _so(s, 's'), ngang=None if ngang is None else _so(ngang, 'ngang'), kieu=kieu, toc=toc and _so(toc, 'toc'), den=den and _so(den, 'den'), quay=quay_mat)
        self.di_.append(d); self._kq = None; return next(q['den'] for q in self._xep_di() if q['ma'] == id(d))

    def quay(s, t, goc=None, nhin=None, trong=.6):
        """Quay người: goc độ so với chiều đường (0 nhìn theo chiều chạy, 90 quay trái, 180 quay lại), hoặc nhin=nhân vật khác."""
        if (goc is None) == (nhin is None): raise ValueError('quay cần goc hoặc nhin')
        s.quay_.append((_so(t, 'thời điểm'), None if goc is None else math.radians(_so(goc, 'goc')), nhin, _so(trong, 'trong'))); s._kq = None

    def lam(s, t, dt, den=None, bpm=None, lan=None, nhip=None, to=1., vao=.35, ra=.4, guong=False, nhip_dau=0., chi=None, **bo):
        """Diễn động tác từ giây t. dt: tên trong thư viện, hoặc {nhịp: tư thế} kèm nhip. den: giây hết; lan: số lần lặp; bpm: nhịp nhạc. Trả về giây xong."""
        t = _so(t, 'thời điểm')
        if isinstance(dt, dict): dt = DongTac('rieng', nhip or max(dt) or 1, dt, lap=(den is not None or lan is not None), **bo)
        elif isinstance(dt, str): dt = s.tim_dt(dt)
        elif isinstance(dt, (list, tuple)): dt = s.dt_nhip(dt, bpm, den, lan, **bo)      # cú pháp chữ của dong_tac.py
        elif not hasattr(dt, 'duong'): raise ValueError('dt là tên động tác, dict {nhịp: tư thế} hoặc danh sách [(nhịp, dict)]')
        b = _so(bpm, 'bpm') if bpm else dt.bpm; dai = dt.nhip*60/b
        het = _so(den, 'den') if den is not None else t+dai*(lan or 1)
        if not dt.lap: het = min(het, t+dai*(lan or 1)+ra) if den is None else het
        dt = _guong_dt(dt) if guong else dt
        if s.X.kieu == 'bon_chan' and 'dung' not in dt.duong and any(k.startswith('tay') for k in dt.duong): dt = _dung_len(dt)      # động tác có tay: con bốn chân đứng lên mà diễn
        s.lenh.append(Lop(dt, t, het, b, vao, ra, to, nhip_dau, chi)); s._kq = None; return round(het, 3)

    def so_do(s):
        if not hasattr(s, '_sd'): import dong_tac; r = s.t.r; s._sd = dong_tac.do_tu_da(r['khop'], r['da'], r.get('cung', ()), r.get('cha'))
        return s._sd
    def tim_dt(s, ten):
        """Tìm động tác theo tên: thư viện của bộ này, thư viện động tác, rồi các điệu nhảy."""
        if ten in thu_vien_dt.KHO: return thu_vien_dt.lay(ten, s.X)
        kho = s.p.__dict__.setdefault('_dt_kho', {}); k = (s.ma, ten)
        if k not in kho:
            import nhay_mua, dong_tac
            if not s.ghep: raise _loi(ten, list(thu_vien_dt.KHO), 'động tác')
            if ten in nhay_mua.DIEU: kho[k] = nv_ghep.kenh_tu_dt(s.X, nhay_mua.nhay(ten, nhay_mua.so_do_tu(s.t.r['khop'])), s.t.r.get('he_so'))
            else:
                try: kho[k] = nv_ghep.kenh_tu_dt(s.X, dong_tac.lay(ten, so_do=s.so_do()), s.t.r.get('he_so'))
                except ValueError as e: raise LoiDongTac(f"{e} Điệu nhảy: {', '.join(nhay_mua.DIEU)}") from None
        return kho[k]
    def dt_nhip(s, nhip, bpm, den, lan, **bo):
        import dong_tac
        if not s.ghep: raise ValueError(f'{s.ten} chỉ nhận động tác dạng dict {{nhịp: tư thế}}')
        return nv_ghep.kenh_tu_dt(s.X, dong_tac.lam('rieng', nhip=list(nhip), bpm=bpm or 100, lap=den is not None or lan is not None, so_do=s.so_do(), **bo), s.t.r.get('he_so'))

    def cam_xuc(s, t, ten, trong=.3, _xe=False):
        """Nét mặt: tên, hoặc trộn {'vui': .6, 'ngac_nhien': .4}, hoặc từng phần {'may_T': 1, 'mi_P': 1}."""
        net_mat.mat_cua(ten); s.mat_doi.append((_so(t, 'thời điểm'), ten if isinstance(ten, str) else 'tron')); s.nm = getattr(s, 'nm', [])+[(_so(t, 'thời điểm'), ten, trong)]; s._kq = None

    # ── chỗ đứng
    def _toa(s, q, n):
        P, h = s.p.duong(min(max(q, 0.), s.p.dai)); return P+Vector((math.cos(h), math.sin(h), 0))*n, h
    def _xep_di(s):
        """Các quãng đi nối nhau: [(t, den, từ, tới)] theo (mét dọc, mét ngang)."""
        o = (s.s0, s.lan); ra = []; ban = -1e9
        for d in sorted(s.di_, key=lambda d: d['t']):
            t = max(d['t'], ban); q = (o[0] if d['s'] is None else d['s'], o[1] if d['ngang'] is None else d['ngang']); l = math.hypot(q[0]-o[0], q[1]-o[1]); v = d['toc'] or DANG_DI[d['kieu']]['chuan']*math.sqrt(s.L/.8)*.92; dai = l/v+.35 if not d['den'] else max(d['den']-t, .2)
            ra.append(dict(d, ma=id(d), t=t, den=round(t+dai, 3), a=o, b=q)); o = q; ban = t+dai
        return ra

    def _cho_dung(s, T):
        """(pos (n,3), hướng (n,), dáng đi) theo giây T."""
        ds = s._xep_di(); n = len(T); SN = np.tile(A((s.s0, s.lan), float), (n, 1)); kieu = np.full(n, 'di', object); hd = np.full(n, np.nan)
        for d in ds:
            a, b = A(d['a'], float), A(d['b'], float); D = d['den']-d['t']; e = min(.28, D*.3); x = np.clip(T-d['t'], 0, D); v = 1/(D-e); u = np.where(x < e, v*x*x/(2*e), np.where(x > D-e, 1-v*(D-x)**2/(2*e), v*(x-e/2))); g = T >= d['t']; SN[g] = a+(b-a)*u[g][:, None]; g2 = (T >= d['t']-.15) & (T <= d['den']+.2); kieu[T >= d['t']-.3] = d['kieu']
            if d['quay'] and np.linalg.norm(b-a) > .05: hd[(T >= d['t']-.30) & (T < d['den'])] = math.atan2((b-a)[1], (b-a)[0])
        pos, hr = np.empty((n, 3)), np.empty(n); nho = {}
        for i, (q, g) in enumerate(SN):
            k = (round(q, 4), round(g, 4))
            if k not in nho: P, h = s._toa(q, g); nho[k] = tuple(P), h
            pos[i], hr[i] = nho[k]
        hr = np.unwrap(hr); goc = np.empty(n); cu = s.huong0; ls = sorted(s.quay_, key=lambda x: x[0]); G = np.full(n, cu)      # hướng muốn quay, so với chiều đường
        moc = []
        for i in range(n):
            if not np.isnan(hd[i]): m = -hd[i] if False else hd[i]; moc.append((i, m))
        muon = np.full(n, np.nan)
        for i, m in moc: muon[i] = m
        for t, g, nhin, trong in ls:
            k = T >= t
            if nhin is not None:
                P2 = A([tuple(nhin._vi_tri(max(0, x))[0]) for x in T[k]]); D = P2-pos[k]; g = np.arctan2(D[:, 0], -D[:, 1])-hr[k]
            sau = [m for m in np.flatnonzero(~np.isnan(hd)) if T[m] > t+trong]; het = T[sau[0]] if sau else 1e9; k2 = k & (T < het); muon[k2] = (g if np.ndim(g) == 0 else np.asarray(g)[T[k] < het]); 
        cu = s.huong0
        for i in range(n):
            if np.isnan(muon[i]): muon[i] = cu
            cu = muon[i] = cu+math.remainder(muon[i]-cu, 2*math.pi)
        toc = em(muon, 6); return pos, hr+toc, kieu

    def _s(s, t):
        q = s._xep_di(); v = s.s0
        for d in q:
            if t >= d['t']: k = min(1, (t-d['t'])/max(d['den']-d['t'], .01)); v = d['a'][0]+(d['b'][0]-d['a'][0])*k
        return v-s.s0
    def _lan(s, t):
        v = s.lan
        for d in s._xep_di():
            if t >= d['t']: k = min(1, (t-d['t'])/max(d['den']-d['t'], .01)); v = d['a'][1]+(d['b'][1]-d['a'][1])*k
        return v

    def _dung_san(s):
        if s._kq is None: s._kq = s._giai(round((s.p.giay+s.p._dau_duoi/F_)*F_)+3)
        return s._kq
    def _vi_tri(s, t):
        k = s._noi_cho(); i = min(max(t*F_+1, 0), len(k[0])-1); a = int(i); b = min(a+1, len(k[0])-1); u = i-a; return Vector(k[0][a]*(1-u)+k[0][b]*u), float(k[1][a]*(1-u)+k[1][b]*u), 0., s._s(t)
    def _noi_cho(s):
        khoa = (len(s.di_), len(s.quay_), str(s.di_))
        if getattr(s, '_cho', (None,))[0] != khoa: s._cho = khoa, s._cho_dung((np.arange(round((s.p.giay+s.p._dau_duoi/F_)*F_)+3)-1)/F_)
        return s._cho[1]

    # ── giải cả phim
    def _giai(s, n):
        X, L, co = s.X, s.L, s.co; T = (np.arange(n)-1)/F_; dt = 1/F_; pos, h, kieu = s._noi_cho(); pos, h, kieu = pos[:n], h[:n], kieu[:n]; Z = quanh(LEN, h); tay = {}
        nen = Lop(thu_vien_dt.lay(s.mau_nen, X), -9, 1e4, 60, vao=.01); nen.nhip0 = (zlib.crc32(s.ma.encode()) % 100)/25; K, M, truot, can = tron_lop(X, [nen, *sorted(s.lenh, key=lambda l: l.t0)], T)
        dd = DuongDi(X, T, pos, h, kieu, co); D, w = dd.than(); chiem = np.zeros(n)      # chiem: phần tay đã có động tác riêng thì không vung theo bước
        for l in s.lenh:
            if any(k.startswith('tay') for k in l.dt.duong): chiem = np.maximum(chiem, l.nang(T))
        for k, v in D.items():
            if k.split('_')[0] in ('tay', 'long', 'ngon', 'gap', 'khuyu'): q = (w*(1-chiem))[:, None]; K[k] = K[k]*(1-q)+v*q
            else: K[k] = K[k]+v
        for (t0, ten, trong), sau in zip(getattr(s, 'nm', []), [*getattr(s, 'nm', [])[1:], (1e9, '', .3)]):
            q = muot((T-t0)/max(trong*1.5, .01))*(1-muot((T-sau[0])/max(sau[2]*1.5, .01)))
            for k, v in net_mat.mat_cua(ten)[1].items(): K[k] = K[k]+q[:, None]*A(v)*(.5 if X.kieu == 'bon_chan' else 1)
        # bàn chân: bước đi và động tác cùng nằm trong một hệ, rồi giữ yên chỗ chạm đất
        buoc_ = dd.giai(); dat = {}; s.kiem = bao = {}; bay = K['bay'][:, 0]*L
        for c in X.chi.values():
            if c.loai != 'chan': continue
            P, H, G, cham, cao = buoc_[c.ten]; t = c.ten[-1]; kc = 'chan_'+t if c.ten.startswith('chan') else 'truoc_'+t; kb = 'ban_'+t if c.ten.startswith('chan') else 'ban_truoc_'+t; o = K[kc]
            lech = nhan(quanh(LEN, H), np.stack([c.ben*o[:, 0], -o[:, 1], 0*o[:, 0]], 1))*L; W = P+lech; z = np.maximum(o[:, 2]*L, 0)+cao; W, them = giu_chan(W, z, L, dt, np.maximum(truot, np.clip(w*4, 0, 1)*(cao > 0)), bao); z = z+them; cham2 = np.clip(1-z/(.03*L), 0, 1)*cham; W[:, 2] = pos[:, 2]+z
            K[kb] = K[kb]+np.stack([G, 0*G], 1); q = nhan(T_(Z), W-pos)/co; q[:, 2] += bay/co; dat[c.ten] = (q, H-h, cham2*np.clip(1-bay/(.03*L), 0, 1))
        s._thang_bang(K, dat, can*(1-np.clip(w, 0, 1)), bay)
        # giải, đặt tay vào mốc, đẩy tay khỏi thân
        R = giai(X, K, n, {}, dat); dich = dich_tay(X, R, M, K); day = {}
        for lan in range(4):
            q = {k: (v[0]+day.get(k, 0), v[1], v[2], v[3]) for k, v in dich.items()}
            for k, v in day.items():
                if k not in q: c = X.chi[k]; g = np.linalg.norm(v, axis=1); q[k] = (goc_tay[k]+v, np.clip(g/.004, 0, 1), None, None)
            R = giai(X, K, n, q, dat)
            if lan == 0: goc_tay = {c.ten: R.P[:, c.ban].copy() for c in X.chi.values()}
            if lan == 0 and dich: dich = dich_tay(X, R, M, {k: v.copy() for k, v in K.items()}); 
            d, sau = day_ra(X, R, {k: v[1] for k, v in dich.items()}); bao.setdefault('xuyen_truoc', sau); bao['xuyen'] = sau
            if sau < .006 or lan == 3: break
            for k, v in d.items():
                if abs(v).max() > .003: day[k] = day.get(k, 0)+em(v*1.15, 2)
        for ten in X.chuoi:
            if ten.startswith(('toc', 'phu')) and not any('@'+X.ten[i] in K for i in X.chuoi[ten]): lo_xo_chuoi(X, R, ten, pos, h, F_, 55, 7.5, 1.0)
            elif ten.startswith('tai'): lo_xo_chuoi(X, R, ten, pos, h, F_, 140, 13, 0., s._dang_tai(ten, K, T))
            elif ten == 'duoi' and not any('@'+X.ten[i] in K for i in X.chuoi[ten]): lo_xo_chuoi(X, R, ten, pos, h, F_, 75, 9, 0., s._dang_duoi(K, T))
        s._theo(R); s._mat_xuong(R, T); s._do_kiem(R, dat, pos, Z, bao); return dict(R=R, pos=pos, h=h, K=K, T=T, dat=dat)

    def _dang_duoi(s, K, T):
        m = len(s.X.chuoi['duoi']); d = K['duoi']; vui = s._vui(T); g = d[:, 0]*28+(6+22*vui)*np.sin(T*(2.2+9*vui)*1.0); return np.stack([cnx(np.stack([-d[:, 1]*22, 0*g, g*(.6+.4*np.sin(j*.7))], 1)) for j in range(m)], 1)
    def _dang_tai(s, ten, K, T): m = len(s.X.chuoi[ten]); d = K['tai']; k = 0 if ten[-1] == 'T' else 1; return np.stack([cnx(np.stack([-d[:, k]*30, 0*T, 0*T], 1)) for j in range(m)], 1)
    def _vui(s, T):
        q = np.zeros(len(T))
        for (t0, ten, _), sau in zip(getattr(s, 'nm', []), [*getattr(s, 'nm', [])[1:], (1e9, '', .3)]): q[(T >= t0) & (T < sau[0])] = net_mat.mat_cua(ten)[0]['cuoi_T']
        return em(np.clip(q, 0, 1), 5)

    def _thang_bang(s, K, dat, can, bay):
        """Dồn trọng tâm về phía bàn chân trụ khi dáng sắp đổ."""
        X, L = s.X, s.X.L; ds = [(c, dat[c.ten]) for c in X.chi.values() if c.loai == 'chan' and c.ten in dat]
        if not ds: return
        if X.kieu == 'bon_chan': can = can*muot(K['dung'][:, 0]); ds = [q for q in ds if q[0].ten.startswith('chan')]
        w = np.stack([d[2] for _, d in ds])+1e-3; P = np.stack([d[0][:, :2]-A((0, .10*s.X.do['ban_chan'])) for _, d in ds]); S = (P*w[..., None]).sum(0)/w.sum(0)[:, None]; tru = w.max(0) > .5; R = giai(X, K, len(can), {}, dat)
        c = R.P[:, X.vai_tro['nguc']][:, :2]*.45+R.P[:, X.vai_tro['hong']][:, :2]*.35+R.P[:, X.vai_tro['dau']][:, :2]*.20; d = S-c; lech = np.linalg.norm(d, axis=1); rong = np.abs(P[0]-P[-1]).max(1)*.5*np.clip(w.min(0)*2, 0, 1)+.10*L; du = np.maximum(lech-rong, 0)*can*tru; s.kiem['nghieng_nga'] = float(du.max()/L)
        q = em(d/np.maximum(lech, 1e-6)[:, None]*du[:, None], 4)/L; K['hong'] = K['hong']+np.stack([q[:, 0], -q[:, 1], 0*q[:, 0]], 1)

    def _do_kiem(s, R, dat, pos, Z, bao):
        X = s.X; L = X.L; thap = 0.
        for c in X.chi.values():
            if c.loai == 'chan' and c.ten in dat:
                W = pos+nhan(Z, R.P[:, c.ban])*s.co; ch = (dat[c.ten][2] > .95) & ((R.dung < .05) | (c.goc == X.vai_tro['hong'])); bao['hut'] = max(bao.get('hut', 0), float((R.loi['hut_'+c.ten]*ch).max()/L))
            if c.loai != 'chan': bao['hut_tay'] = max(bao.get('hut_tay', 0), float(R.loi['hut_'+c.ten].max()/c.dai))
        for i in (X.vai_tro['hong'], X.vai_tro['dau'], *(c.ban for c in X.chi.values() if c.loai == 'tay')): thap = min(thap, float((R.P[:, i, 2]-X.r[i]*.5).min()))
        bao['chim'] = -thap/L

    # ── mặt
    def _mat_kenh(s, T):
        n = len(T); F = {k: np.zeros(n) for k in net_mat.KENH_MAT}; nm = [(-9, 'thuong', .3), *sorted(getattr(s, 'nm', []), key=lambda x: x[0])]
        for l in s.lenh:
            for t, m in l.dt.mat: pass
        for (t0, ten, trong), sau in zip(nm, [*nm[1:], (1e9, '', .3)]):
            q = muot((T-t0)/max(trong, .01))*(1-muot((T-sau[0])/max(sau[2], .01)))
            for k, v in net_mat.mat_cua(ten)[0].items(): F[k] += q*v
        for a, b, H, O in sorted(s.loi.get(s.mat.name, ()), key=lambda l: l[0]):      # đang nói: miệng theo lời, khoé vẫn giữ cảm xúc
            g = (T >= a) & (T < b); q = np.interp(T, [a-.08, a, b, b+.12], [0, 1, 1, 0]); ham, tr = np.interp(T, *H)*g, np.interp(T, *O)*g
            for k in ('mo', 'tron', 'be', 'mim', 'rang', 'buon_T', 'buon_P', 'luoi', 'phong_ma'): F[k] *= 1-q*(.6 if k[:4] == 'buon' else 1)
            F['cuoi_T'] *= 1-.45*q; F['cuoi_P'] *= 1-.45*q; F['mo'] += em(ham, 1)*.85; F['tron'] += tr*np.clip(ham*3, 0, 1)*.8; F['be'] += np.clip(ham*1.5, 0, 1)*(1-tr)*.22
        rg = random.Random(zlib.crc32(s.ma.encode())); chop = [a for a in s.nhay_mat.get(s.mat.name, ())]; t = rg.uniform(.8, 2.2)
        while t < T[-1]: chop.append(t); t += rg.uniform(2., 4.4)
        for a in chop:
            x = T-a; q = np.where((x >= 0) & (x <= .24), np.where(x < .08, x/.08, (.24-x)/.16), 0)
            for k in ('mi_T', 'mi_P'): F[k] = F[k]+np.maximum(1-F[k], 0)*np.clip(q, 0, 1)
        for (o, k), (_, _, d) in s.nut.items():      # nút đặt tay bằng dat(): dùng như thú và xe
            if not d.viec or k not in ('ham', 'tron', 'nham_mat', 'nhin_x', 'nhin_z', 'may'): continue
            v = A([d.tai(x) for x in T]); 
            for q in {'ham': ('mo',), 'nham_mat': ('mi_T', 'mi_P'), 'may': ('may_T', 'may_P')}.get(k, (k,)): F[q] = np.maximum(F[q], v) if k in ('ham', 'tron', 'nham_mat') else v
        x = np.zeros(n); t = rg.uniform(.6, 1.6)      # liếc nhẹ cho mắt sống
        while t < T[-1]: d = rg.uniform(.5, 1.2); g = (T >= t) & (T < t+d); x[g] = rg.choice((-1, 1))*rg.uniform(.12, .35); t += d+rg.uniform(1., 2.6)
        F['nhin_x'] = np.clip(F['nhin_x']+em(x, 1), -1, 1); return F

    def _theo(s, R):
        """Khớp phụ bắt chước khớp chính (cặp tay thứ hai của quái vật)."""
        X = s.X; th = (s.t.r.get('theo') or {}) if s.ghep else {}
        if not th: return
        I = np.broadcast_to(np.eye(3), (R.T, 3, 3)); rieng = {i: T_(R.G[:, X.cha[i]])@R.G[:, i] for i in range(X.n) if X.cha[i] >= 0}
        for i in range(X.n):
            k = X.ten[i]
            if k in th and th[k][0] in X.ten: a, he = th[k]; rieng[i] = tron_xoay(I, rieng[X.so(a)], np.full(R.T, float(he)))
            if X.cha[i] >= 0 and k.startswith('phu_') and (k in th or any(X.ten[X.cha[i]] == q for q in th)): R.dat(i, R.G[:, X.cha[i]]@rieng[i])

    def _mat_xuong(s, R, T):
        if s.ghep: s.F = s._mat_kenh(T); return
        X = s.X; d = X.vai_tro['dau']; F = s.F = s._mat_kenh(T); Gd = R.G[:, d]; m = X.mat; r = m['r']; hi = np.clip(F['hi'], 0, 1)
        for t, sg in BEN.items():
            E = quanh(LEN, sg*m['huong']); q = np.clip(F['mi_'+t], -.6, 1); mo = m['mo']; g = np.where(q >= 0, q*(mo+.42), q*(1.25-mo)*.8); tr = quanh(-TRUOC, sg*-m['nghieng'])
            for ten, w in ((('mi_tren_'), g), (('mi_duoi_'), -np.maximum(np.clip(q, 0, 1)*.42, hi*.36))): tr_ = E@quanh(-TRUOC, sg*(-m['nghieng'] if ten == 'mi_tren_' else m['nghieng']*.4)); R.dat(X.so(ten+t), Gd @ (tr_ @ quanh(TRAI, w) @ tr_.T))
            i = X.so('mat_'+t); R.dat(i, Gd @ quanh(LEN, np.clip(F['nhin_x'], -1, 1)*.42) @ quanh(TRAI, -np.clip(F['nhin_z'], -1, 1)*.32))
            i = X.so('may_'+t); c = F['cau_'+t]; R.dat(i, Gd @ quanh(-TRUOC, sg*(-c*.42))); R.P[:, i] += nhan(Gd, np.stack([-sg*np.maximum(c, 0)*.10*r, -r*(.24*np.maximum(c, 0)+.22*np.maximum(-F['may_'+t], 0)), r*(.34*F['may_'+t]-.16*np.maximum(c, 0)+.10*np.maximum(-c, 0))], 1))

    # ── ghi vào Blender
    def _chay(s, giay):
        k = s._dung_san(); R, pos, h, T = k['R'], k['pos'], k['h'], k['T']; X = s.X; n = len(T); g = np.clip(R.do_gian, -.35, .5); M = R.ma_tran(); x = s.xe; F = s.F
        ghi_khoa(x, 'location', pos); ghi_khoa(x, 'rotation_euler', np.stack([0*h, 0*h, h], 1)); b = 1/np.sqrt(1+g); ghi_khoa(x, 'scale', np.stack([b, b, 1+g], 1)*s.co)
        G0 = A([np.array(s.ox.data.bones[q].matrix_local) for q in X.ten]); S = np.zeros((n, X.n, 4, 4)); S[..., :3, :] = M; S[..., 3, 3] = 1; P = S @ G0; I0 = np.linalg.inv(G0)
        for i, b in enumerate(s.ox.pose.bones[q] for q in X.ten):      # Blender tự xếp lại thứ tự xương nên tra theo tên
            c = X.cha[i]; B = I0[i] @ (np.linalg.inv(S[:, c]) if c >= 0 else np.eye(4)) @ P[:, i]; b.rotation_mode = 'QUATERNION'; ten = f'pose.bones["{X.ten[i]}"].'; q = quat(B[:, :3, :3]); 
            if abs(B[:, :3, 3]).max() > 1e-6: ghi_khoa(s.ox, ten+'location', B[:, :3, 3])
            if abs(q-A((1, 0, 0, 0))).max() > 1e-6: ghi_khoa(s.ox, ten+'rotation_quaternion', q)
        for o in s.luoi:
            if not o.data.shape_keys or s.ghep: continue      # nhân vật ghép: khoá hình chạy theo nút trên mat
            for q in o.data.shape_keys.key_blocks[1:]:
                if abs(F[q.name]).max() > 1e-4: ghi_khoa(o.data.shape_keys, f'key_blocks["{q.name}"].value', np.clip(F[q.name], -1.2, 1.3)[:, None])
        ghi_khoa(x, '["ham"]', np.clip(F['mo'], 0, 1)[:, None])
        if s.ghep:
            m = s.t.mat; tb = lambda k: (F[k+'_T']+F[k+'_P'])/2; co_buon = 'buon' in m
            for kn, V in dict(ham=np.clip(F['mo']+.25*F['be']+.30*F['rang'], 0, 1), tron=np.clip(F['tron'], 0, 1), cuoi=np.clip(tb('cuoi')-(0 if co_buon else 1)*tb('buon'), -1, 1), buon=np.clip(tb('buon'), 0, 1), may=np.clip(tb('may')-.9*tb('cau'), -1, 1), nham_mat=np.clip(np.maximum(tb('mi'), .45*F['hi']), 0, 1), nhin_x=np.clip(F['nhin_x'], -1, 1), nhin_z=np.clip(F['nhin_z'], -1, 1)).items():
                if kn in m: ghi_khoa(m, f'["{kn}"]', V[:, None])
        v = np.linalg.norm(np.gradient(pos[:, :2], axis=0), axis=1)*F_
        for i in range(n): s.vet.append(dict(P=Vector(pos[i]), h=float(h[i]), h0=float(h[i]), v=float(v[i]), khong=float(np.clip(k['K']['bay'][i, 0]*3, 0, 1)), lan=0., nhac=0., z0=float(pos[i, 2]), M=np.block([[np.array(quanh(LEN, h[i]))*s.co, pos[i][:, None]], [np.zeros((1, 3)), np.ones((1, 1))]])))
        for loi in s.bao_kiem(): canh_bao(loi)

    def bao_kiem(s):
        b, ra = s.kiem, []
        if b.get('hut', 0) > .05: ra.append(f'{s.ten}: chân với không tới chỗ đặt, dáng đứng quá rộng')
        if b.get('xuyen', 0) > .03: ra.append(f'{s.ten}: tay còn chạm sâu vào người {b["xuyen"]*100:.0f} cm, đưa tay ra xa hơn')
        if b.get('chim', 0) > .03: ra.append(f'{s.ten}: người chìm xuống đất, nâng hông lên')
        return ra

    # ── cho máy quay, hiệu ứng
    def khuon_mat(s, t):
        k = s._dung_san(); i = min(max(round(t*F_)+1, 0), len(k['T'])-1); X, R = s.X, k['R']; Z = quanh(LEN, k['h'][i]); d = X.vai_tro['dau']; W = lambda p: Vector(k['pos'][i]+Z@(R.P[i, d]+R.G[i, d]@(A(p, float)-X.D[d]))*s.co); m = X.mat; c = X.co_mat; z = X.mieng_z; y = m['c'][1]-m['r']*.8
        return [(W(m['c']*(sg, 1, 1)), m['r']*s.co) for sg in (1, -1)]+[(W((x*c, y, z+u*c)), 0.) for x in (-.4, 0, .4) for u in (-.15, .15)]
    def _do(s):
        if not s._kt: s._kt = dict(lo=s._V.min(0), hi=s._V.max(0), banh=[[x, y, .05, .03] for x in (-.1, .1) for y in (-.05, .05)], truoc=-.05, sau=.05); m = s.X.mat['c']*s.co; c = s.X.co_mat*s.co; s._kt['mat'] = A([[x, m[1]-c*.2, z] for x in (-c, c) for z in (s.X.mieng_z*s.co-.4*c, m[2]+.6*c)])
        return s._kt


def _dung_len(dt):
    import copy
    q = copy.copy(dt); q.khoa = [(t, dict(p, dung=A((1.,)))) for t, p in dt.khoa]; q._lap(); return q
def _guong_dt(dt):
    import copy
    q = copy.copy(dt); q.khoa = [(t, guong(p)) for t, p in dt.khoa]; q._lap(); return q


class _Than:
    """Khối bao cho máy quay, đo từ dáng đứng (tay buông)."""
    def __init__(s, nv):
        from may_quay import _bao_loi as bl
        V = nv._V; X, co = nv.X, nv.co; r = X.do['vai_x']*co*1.9+.05; V = V[abs(V[:, 0]) < r]; s.lo, s.hi = V.min(0), V.max(0); s.dai, s.rong, s.cao = s.hi[1]-s.lo[1], s.hi[0]-s.lo[0], s.hi[2]; c = X.tam_dau*co; k = X.co_mat*co; D = V[V[:, 2] > c[2]-1.0*k]; Mx = D[D[:, 1] < c[1]]; m = X.mat; N = np.concatenate([m['c']*co*(sg, 1, 1)+HUONG_CAU*m['r']*co for sg in (1, -1)])
        s.than, s.tren, s.mat, s.nhin = bl(V), bl(V[V[:, 2] > X.D[X.vai_tro['nguc']][2]*co]), bl(Mx if len(Mx) > 8 else D), bl(N); y = N[:, 1].min(); e = m['c']*co; s.diem = A([(0, y, e[2]), (e[0], y, e[2]), (-e[0], y, e[2]), (0, y, X.mieng_z*co)]); s.giua = lambda q: (getattr(s, q).min(0)+getattr(s, q).max(0))/2
    def ra(s, tam, h):
        with np.errstate(divide='ignore', invalid='ignore'): t = np.where(h > 0, (s.hi-tam)/h, np.where(h < 0, (s.lo-tam)/h, np.inf))
        return np.maximum(t.min(-1), 0)
_g = np.arange(24)+.5; HUONG_CAU = np.stack([np.sin(np.arccos(1-2*_g/24))*np.cos(2.4*_g), np.sin(np.arccos(1-2*_g/24))*np.sin(2.4*_g), 1-2*_g/24], 1)


def ghi_khoa(o, duong, V, dau=0):
    """Ghi cả dãy khung một lượt, nhanh hơn keyframe_insert hàng trăm lần. V (n, k), khung đầu = dau."""
    from bpy_extras import anim_utils
    if not o.animation_data: o.animation_data_create()
    ad = o.animation_data
    if not ad.action: a = bpy.data.actions.new(o.name+'_dt'); ad.action = a; khe = a.slots.new(o.id_type, o.name) if not a.slots else a.slots[0]; ad.action_slot = khe
    cb = anim_utils.action_ensure_channelbag_for_slot(ad.action, ad.action_slot); V = np.asarray(V, float); n = len(V); mot = duong.endswith('.value') or duong.startswith('["')
    for j in range(V.shape[1]):
        f = cb.fcurves.find(duong, index=j) or cb.fcurves.new(duong, index=j); f.keyframe_points.clear()
        x = V[:, j]; doi = np.flatnonzero(np.abs(np.diff(x)) > 1e-7); i = np.unique(np.r_[0, doi, doi+1, n-1]); f.keyframe_points.add(len(i)); f.keyframe_points.foreach_set('co', np.stack([i+dau, x[i]], 1).ravel()); f.keyframe_points.foreach_set('interpolation', np.ones(len(i), 'i')); f.update()
