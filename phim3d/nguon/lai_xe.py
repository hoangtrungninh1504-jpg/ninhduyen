"""Lái xe tự do: chạy ngược chiều, lùi, quay đầu, rẽ vào đường nhánh, tấp lề, drift, húc nhau cho vui.

    bu = p.them('bac_buyt', s=150, lan=1.8, toc_do=10, nguoc=True)      # chạy ngược lại, s giảm dần
    bu.lui(2); bu.quay_dau(4); bu.re(7, 'phai'); bu.tap_le(10)          # bu.drift(3, 'trai'); ho.va(bu, 5, roi='hop_qua')

Cách làm: lệnh chỉ ghi vào viec_lai. Khi cảnh viết xong, chot() đi qua mọi việc theo giờ, sửa mốc tốc độ và ghép đường chạy thành
từng khúc: trên đường chính (cùng chiều hoặc ngược chiều), khúc cua, trên đường nhánh. Chỗ đứng là hàm của mét bánh lăn nên bánh xe,
tay lái, khói, tiếng máy tự khớp. Xe không dùng lệnh nào ở đây thì không đi qua tệp này, cảnh cũ giữ y nguyên.
`lan` luôn tính theo đường chính (âm là bên phải của chiều s tăng); vào đường nhánh thì âm là bên phải của xe.
"""
import math
import numpy as np
from mathutils import Vector

NUA = {'pho': 5.9, 'rung': 5.1}      # nửa bề rộng chỗ xe đứng được, m
HAI_BEN = {'pho': 5.45, 'rung': 5.3}      # từ tim đường tới cây, đèn, lan can gần nhất ở tầm thân quái vật, đo ở mọi bối cảnh


def _so(x, ten, a=-1e9, b=1e9):
    if isinstance(x, bool) or not isinstance(x, (int, float, np.number)) or not math.isfinite(x): raise ValueError(f'{ten} phải là một số, đang là {x!r}')
    return min(b, max(a, float(x)))


def muot(k): k = min(1., max(0., k)); return k*k*(3-2*k)
def _ben(ben):
    if ben not in ('trai', 'phai'): raise ValueError("ben phải là 'trai' hoặc 'phai'")
    return 1 if ben == 'trai' else -1
def _bao(p, loi):
    if loi not in p.nhac_hu: p.nhac_hu.append(loi)
def ham(x, het):
    """Quãng x mét, gần hết chỗ (het) thì hãm êm."""
    E = min(25., max(het/2, .01)); return x if x <= het-E else het-E*math.exp(-(x-het+E)/E)


class CuaXe:
    """Lệnh lái xe của NhanVat, và chỗ đứng của xe khi có dùng tới chúng."""
    viec_lai = ()      # người, thú đi bộ không có lệnh lái

    def _lai(s, loai, t, **k):
        if getattr(s, 'la_nguoi', False): raise ValueError('lệnh này chỉ dành cho xe (p.them)')
        t = _so(t, 'thời điểm')
        if loai != 'nguoc' and not 0 <= t < s.p.giay: _bao(s.p, f'{loai} của {s.ten} đặt ở giây {t:g}, ngoài đoạn dài {s.p.giay:g} giây')
        v = dict(loai=loai, t=max(0., t), **k)
        v.setdefault('den', t)
        s.viec_lai.append(v); return v

    def _sau(s, t, d):
        """Giây phim mà từ giây t đã trôi d giây, kể cả đang quay chậm."""
        if not s.p._cham: return t+d
        u = s.p.gio(t)+d; return float(next((x for x in np.arange(t, t+6*d+1, 1/96) if s.p.gio(x) >= u), t+d))

    def lui(s, t, met=5, trong=2):
        """Dừng lại rồi lùi thẳng `met` mét trong `trong` giây, xong đứng yên. Đi tiếp bằng toc(). Trả về giây lùi xong."""
        met, trong = _so(met, 'met', .5, 40), _so(trong, 'trong', .6, 12); t = _so(t, 'thời điểm'); h = min(1., max(.15, abs(s._vt(t))/11)); a = s._sau(t, h+.12)
        v = s._lai('lui', t, met=met, dung=s._sau(t, h), lui=a); v['den'] = s._sau(a, trong); return round(v['den'], 2)

    def quay_dau(s, t, trong=2.2, lan=None, drift=False):
        """Quay đầu: từ giây t vòng sang làn bên kia rồi chạy ngược lại. lan: làn sau khi quay. drift: văng đuôi khói mù. Trả về giây quay xong."""
        trong = _so(trong, 'trong', .9, 8); v = s._lai('quay_dau', t, lan=None if lan is None else s.p._lan(lan), drift=bool(drift)); v['den'] = s._sau(v['t'], trong); return round(v['den'], 2)

    def re(s, t, ben='phai', trong=1.8, drift=False, o=None):
        """Rẽ vào đường nhánh gần nhất; giây t bắt đầu vào cua. o: mét của chỗ rẽ nếu muốn chọn. App chỉnh nhẹ tốc độ để tới đúng chỗ rẽ. Trả về giây rẽ xong."""
        _ben(ben); trong = _so(trong, 'trong', .9, 8); v = s._lai('re', t, ben=ben, drift=bool(drift), o=None if o is None else _so(o, 'o')); v['den'] = s._sau(v['t'], trong); return round(v['den'], 2)

    def tap_le(s, t, ben='phai', trong=1.8):
        """Tấp vào lề bên `ben` của xe rồi dừng hẳn. Trả về giây dừng."""
        _ben(ben); v = s._lai('tap_le', t, ben=ben); v['den'] = s._sau(v['t'], _so(trong, 'trong', .8, 8)); return round(v['den'], 2)

    def drift(s, t, ben='trai', dai=2, vong=0):
        """Drift: văng đuôi, mũi xe quay về phía `ben`, dài từ 3 giây thì văng qua văng lại. vong=1, 2: quay vòng tròn tại chỗ. Trả về giây xong."""
        b = _ben(ben); dai = _so(dai, 'dai', .8, 12); vong = round(_so(vong, 'vong', 0, 6))
        if vong:
            dai = max(dai, 1.3*vong); v = s._lai('vong', t, ben=ben, vong=vong, drift=True); v['den'] = s._sau(v['t'], dai); return round(v['den'], 2)
        v = s._lai('drift', t, ben=ben, drift=True); n = max(1, round(dai/1.6)); d = dai/n
        for i in range(n): s._hd('truot', s._sau(v['t'], i*d), dai=max(.7, d-.1), goc=.8*b*(-1)**i)
        v['den'] = s._sau(v['t'], dai); return round(v['den'], 2)

    def va(s, khac, t, roi='hop_qua', manh=1):
        """Húc vui vào xe `khac` đúng giây t: hai xe bẹp lại rồi bật phồng, nảy lên, sao quay quanh đầu, đồ rơi lăn lóc. roi=None: không rơi gì."""
        if khac not in s.p.nv or khac is s or getattr(khac, 'la_nguoi', False): raise ValueError('va cần một xe khác, vd ho.va(bu, 3)')
        import do_roi
        if roi is not None and roi not in do_roi.KIEU: raise ValueError(f"không có đồ rơi '{roi}', chọn một trong: {', '.join(do_roi.KIEU)}")
        manh = _so(manh, 'manh', .4, 1.5); t = _so(t, 'thời điểm')
        for a, b in ((s, khac), (khac, s)):
            v = a._lai('va', t, khac=b, chinh=a is s, roi=roi, manh=manh); v['den'] = t+.9
            a.cam_xuc(max(0, t-.02), 'ngac_nhien', trong=.1); a.bieu_tuong(t+.35, 'sao')
        return round(t+.9, 2)

    # ── chỗ đứng ──
    def _dat_lai(s, nguoc): s.viec_lai, s._khuc, s._cua, s._lan_them = [], [dict(t=-1e9, kieu='duong', q=0., s=None, c=-1 if nguoc else 1)], [], []; nguoc and s._lai('nguoc', 0.)

    def _vt(s, t):
        m = {}
        for a, v in s.moc_toc: m[a] = v
        m = sorted(m.items()); return float(np.interp(t, [a for a, _ in m], [v for _, v in m]))

    def _q(s, t):
        """Mét bánh xe đã lăn, lùi thì giảm."""
        return s._vi_tri(t)[3] if s.viec_lai else s._s(t)

    def _chieu(s, t):
        """+1 cùng chiều s tăng, -1 ngược chiều, 0 đang ở đường nhánh. Nửa sau khúc quay đầu tính là chiều mới."""
        if not s.viec_lai: return 1
        k = s._khuc_luc(t); return k['c'] if k['kieu'] != 'cua' else k['c'] if t < (k['t']+k['den'])/2 else k['c1']

    def _khuc_cua(s): return list(s._cua) if s.viec_lai else []

    def _khuc_luc(s, t):
        r = s._khuc[0]
        for k in s._khuc:
            if k['t'] <= t: r = k
        return r

    def _cac_lan(s, k):
        """Mốc làn dùng trong khúc k: làn lúc vào khúc rồi tới các lệnh đổi làn sau đó."""
        giu = {t: 1 for _, t, _ in s.lan_cham}; het = next((x['t'] for x in s._khuc if x['t'] > k['t']), 1e9); m = {}
        for t, v in s.moc_lan: m[t] = None if t in giu else v
        for t, v in s._lan_them: m[t] = v
        ds = [(k['t'], k['lan'])] if 'lan' in k else []; ra = []
        for t, v in ds+[x for x in sorted(m.items()) if (x[0] > k['t'] or not ds) and x[0] <= het]: ra.append((t, (ra[-1][1] if ra else 0.) if v is None else v))
        return ra

    def _lan_lai(s, t):
        k = s._khuc_luc(t)
        if k['kieu'] == 'cua': e = muot((t-k['t'])/max(k['den']-k['t'], 1e-3)); return k['l0']+(k['l1']-k['l0'])*e
        m = s._cac_lan(k); tr = m[0]; g = s.p.gio
        for q in m:
            if q[0] > t: return tr[1]+(q[1]-tr[1])*muot((g(t)-g(tr[0]))/(g(q[0])-g(tr[0]))) if q[0] > tr[0] else q[1]
            tr = q
        return tr[1]

    def _met(s, k, t):
        """Mét đi được trong khúc k tính tới giây t, hết đường thì hãm."""
        q = s._tien(t)-k['q']
        if k['kieu'] == 'nhanh': het = k['cho']['dai']-4-k['d']
        else: m = s.s0 if k['s'] is None else k['s']; het = s.p.dai-4-m if k['c'] > 0 else m-4
        r = ham(q, max(1., het))
        if q-r > 1 and not s._bao: s._bao = True; _bao(s.p, f'{s.ten} đi hết {"đường nhánh" if k["kieu"] == "nhanh" else "đường"} ở khoảng giây {t:.1f}, xe tự dừng lại: chạy chậm hơn hoặc rẽ, quay đầu muộn hơn')
        return r

    def _s_lai(s, t):
        k = s._khuc_luc(t)
        if k['kieu'] == 'nhanh': return k['cho']['s']-s.s0
        if k['kieu'] == 'cua': return float(np.interp(s._phan(k, t), k['u'], k['ms']))-s.s0
        return (s.s0 if k['s'] is None else k['s'])+k['c']*s._met(k, t)-s.s0

    def _phan(s, k, t): return min(1., max(0., (s._tien(t)-k['q'])/max(k['q1']-k['q'], 1e-6)))

    def _cho_dung(s, t):
        k = s._khuc_luc(t); g = s._ghe_ngang(t)
        if k['kieu'] == 'cua':
            e = s._phan(k, t); P = Vector([float(np.interp(e, k['u'], k['P'][:, i])) for i in range(3)]); h = float(np.interp(e, k['u'], k['h'])); d = float(np.interp(e, k['u'], k['doc'])); q = s._tien(t)
        elif k['kieu'] == 'nhanh':
            import cho_re
            r = s._met(k, t); x = k['d']+r; u = s._lan_lai(t); P = cho_re.diem(s.p, k['cho'], x, u); h = k['h']; q = k['q']+r
            d = -math.atan2(cho_re.diem(s.p, k['cho'], x+1.5, u).z-cho_re.diem(s.p, k['cho'], x-1.5, u).z, 3.)
        else:
            r = s._met(k, t); m = (s.s0 if k['s'] is None else k['s'])+k['c']*r; P0, h0 = s.p.duong(m); P = P0+Vector((math.cos(h0), math.sin(h0), 0))*s._lan_lai(t); q = k['q']+r
            d = -math.atan2(s.p.duong(m+1.5)[0].z-s.p.duong(m-1.5)[0].z, 3.)*k['c']; h = h0+k.get('them', math.pi if k['c'] < 0 else 0.)
        return P+Vector((math.cos(h), math.sin(h), 0))*g, h, d, q

    def _lech_mui(s, t, di, h, dq):
        """Mũi xe chếch theo hướng lăn khi đổi làn; lùi thì chếch ngược lại; trong khúc cua mũi đã theo đường."""
        if di.length < .05 or abs(dq) < .05 or s._khuc_luc(t)['kieu'] == 'cua': return 0.
        return max(-.35, min(.35, math.remainder(math.atan2(di.x, -di.y)-h+(math.pi if dq < 0 else 0), 2*math.pi)))

    # ── sửa mốc tốc độ ──
    def _thay_toc(s, a, b, ds):
        """Bỏ các mốc trong khoảng a..b, thay bằng ds; hai bên giữ tốc độ như cũ."""
        va, vb = s._vt(a), s._vt(b); giu = [(t, v) for t, v in s.moc_toc if t < a or t > b]; s.moc_toc = giu+[(a, va)]*(all(t > a for t, _ in ds))+list(ds)+[(b, vb)]*(all(t < b for t, _ in ds))

    def _truoc_do(s, v): return max([0., *(x['den'] for x in s.viec_lai if x.get('xong') and x is not v and x['t'] < v['t']+1e-6)])

    def _nan(s, v, can, viec):
        """Chỉnh tốc độ trước việc v để lúc đó xe đi thêm (can > 0) hay bớt đúng ngần ấy mét."""
        t, a = v['t'], min(s._truoc_do(v), v['t']); qua = s._tien(t)-s._tien(a); x = np.linspace(a, t, max(3, int((t-a)*12)+2)); dau = all(k['kieu'] == 'duong' and k['t'] < 0 for k in s._khuc) and not any(x['loai'] == 'va' and x.get('xong') and x is not v for x in s.viec_lai); du = can
        if t-a > .3 and abs(can) > .01:
            w = np.sin(np.pi*(x-a)/(t-a)); v0 = np.array([s._vt(y) for y in x]); nh = s.p._nhip(x) if s.p._cham else np.ones(len(x)); I = float((((w*nh)[1:]+(w*nh)[:-1])/2*np.diff(x)).sum())
            K = can/I; tran, san = (.3*max(3., v0.mean()), -.3*v0.mean()) if dau else (.6*max(3., v0.max()), -.7*v0.mean()); K = min(tran, max(san, K)); v1 = np.maximum(v0+K*w, 0); s.moc_toc = [m for m in s.moc_toc if m[0] < a or m[0] > t]+[(float(y), float(z)) for y, z in zip(x, v1)]; du = can-(s._tien(t)-s._tien(a)-qua)
        if abs(du) < .25: return
        c = s._khuc[0]['c']; moi = s.s0+c*du
        if dau and 5 <= moi <= s.p.dai-8:
            s.s0 = moi; _bao(s.p, f'{s.ten}: muốn {viec} ở giây {t:g} thì phải bắt đầu ở mét {moi:.0f}, app đã tự dời xe tới đó. Ghi s={moi:.0f} hoặc đổi giờ')
        else: _bao(s.p, f'{s.ten}: chưa tới kịp chỗ để {viec} ở giây {t:g}, còn lệch {abs(du):.0f} m: {"chạy nhanh hơn hoặc" if du > 0 else "chạy chậm lại hoặc"} dời giờ')

    def _them_cua(s, v, B, l0, l1, c1, goc, sau):
        """Ghép khúc cua: B là (n,3) điểm, từ giây t tới den; sau: khúc nối tiếp."""
        t, den = v['t'], v['den']; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(B[:, :2], axis=0), axis=1))]; dai = float(L[-1]); vc = dai/max(s.p.gio(den)-s.p.gio(t), .2); a = max(s._truoc_do(v), t-.7)
        k = s._khuc_luc(t); v['dai'] = dai; cu = s._vt(min(den+.8, 1e6)); s._thay_toc(t, den+.8, [(t, vc), (den, vc), (den+.8, cu)])
        D = np.gradient(B, axis=0); h = np.unwrap(np.arctan2(D[:, 0], -D[:, 1])); h0 = s._cho_dung(t-1e-6)[1]; h += 2*math.pi*round((h0-h[0])/(2*math.pi)); q = s._tien(t); q1 = s._tien(den)
        s._khuc.append(dict(t=t, den=den, kieu='cua', q=q, q1=q1, P=B, u=L/dai, h=h, doc=-np.arctan2(np.gradient(B[:, 2]), np.maximum(np.hypot(D[:, 0], D[:, 1]), 1e-6)), ms=v.pop('_ms'), l0=l0, l1=l1, c=k['c'], c1=c1))
        hc = float(h[-1]); n = dict(sau, t=den, q=q1, lan=l1)
        if n['kieu'] == 'duong': hr = s.p.duong(n['s'])[1]; n['them'] = (math.pi if n['c'] < 0 else 0.)+2*math.pi*round((hc-hr-(math.pi if n['c'] < 0 else 0.))/(2*math.pi))
        else: n['h'] = n['cho']['h']+2*math.pi*round((hc-n['cho']['h'])/(2*math.pi))
        s._khuc.append(n); s._cua.append((t, den, goc, v['loai']))
        if v.get('drift'):
            g = math.copysign(.62 if v['loai'] != 'vong' else .7, goc); s._hd('truot', max(0., t-.1), dai=max(.7, s.p.gio(den)-s.p.gio(t)-.05), goc=g)

    def _cham_dan(s, v, vc):
        """Giảm tốc êm trước khúc cua."""
        t = v['t']; a = max(s._truoc_do(v), t-.8)
        if t-a > .1: s._thay_toc(a, t, [(t, vc)])

    # ── làm từng việc ──
    def _lam_lui(s, v):
        t, a, b, h = v['t'], v['lui'], v['den'], v['dung']; T = b-a; vr = v['met']/(.7*max(.1, s.p.gio(b)-s.p.gio(a))); vt = s._vt(t); s.moc_toc = [m for m in s.moc_toc if m[0] < t or m[0] > b]+[(t, vt), (h, 0.), (a, 0.), (a+.3*T, -vr), (b-.3*T, -vr), (b, 0.)]

    def _lam_tap_le(s, v):
        t, b = v['t'], v['den']; k = s._khuc_luc(t); K = s._do(); rong = (K['hi'][0]-K['lo'][0])/2; nua = k['cho']['nua'] if k['kieu'] == 'nhanh' else NUA[s.p.loai]
        l = max(0. if s.lan_max is not None else .5, nua-rong-.2)*_ben(v['ben'])*(1 if k['kieu'] == 'nhanh' else k['c']); T = b-t; s._lan_them += [(t, s._lan_lai(t)), (t+.85*T, l)]; vt = s._vt(t); s.moc_toc = [m for m in s.moc_toc if m[0] < t or m[0] > b]+[(t, vt)]+([(t+.35*T, 4.)] if vt < 3 else [(t+.45*T, vt*.6)])+[(b, 0.)]

    def _lam_drift(s, v): pass
    def _lam_nguoc(s, v): pass

    def _tren_duong(s, v, viec):
        k = s._khuc_luc(v['t'])
        if k['kieu'] == 'duong': return k
        _bao(s.p, f'{s.ten}: đang {"ở đường nhánh" if k["kieu"] == "nhanh" else "giữa khúc cua"} thì không {viec} được ở giây {v["t"]:g}, lệnh này bị bỏ qua'); v['hong'] = True

    def _lam_quay_dau(s, v):
        k = s._tren_duong(v, 'quay đầu')
        if not k: return
        c, t = k['c'], v['t']; rong = s._do()['hi'][0]-s._do()['lo'][0]; l = s._lan_lai(t); phia = (1 if l > 0 else -1) if abs(l) > .3 else -c; l1 = -phia*max(2., abs(l)) if v['lan'] is None else v['lan']
        if abs(l1-l) < 1.: l1 = -phia*2.
        phia = 1 if l > l1 else -1; can = min(5.4, 2*(NUA[s.p.loai]-rong/2)); l0 = l+phia*max(0., can-abs(l-l1))      # lấy rộng ra lề trước khi bẻ lái
        a = max(s._truoc_do(v), t-1.); xa = .35*(s._tien(t)-s._tien(a)); l0 = max(l-xa, min(l+xa, max(-3.4, min(3.4, l0))))      # xe đứng yên thì không trượt ngang được
        if v['lan'] is None: l1 = l0-phia*min(can, abs(l0+phia*3)) if abs(l0-l1) < can else l1
        if abs(l0-l) > .05 and t-a > .3: s._lan_them += [(a, s._lan_lai(a)), (t, l0)]
        else: l0 = l
        R = abs(l0-l1)/2; s._cham_dan(v, math.pi*1.25*R/max(v['den']-t, .3)); m = s.s0+s._s(t); P, h = s.p.duong(m); trai = np.array([math.cos(h), math.sin(h)]); di = np.array([math.sin(h), -math.cos(h)])*c; A = np.array(P[:2])
        u = np.linspace(0, 1, 97); tay = 1.75*R; p0, p1, p2, p3 = trai*l0, trai*l0+di*tay, trai*l1+di*tay, trai*l1; u_ = u[:, None]; X = p0*(1-u_)**3+3*p1*u_*(1-u_)**2+3*p2*u_**2*(1-u_)+p3*u_**3; ms = m+c*(X @ di); z = np.array([s.p.duong(x)[0].z for x in ms]); v['_ms'] = ms
        s._them_cua(v, np.c_[A+X, z], l0, l1, -c, math.pi*(1 if (l1-l0)*c > 0 else -1), dict(kieu='duong', s=m, c=-c))

    def _lam_vong(s, v):
        k = s._tren_duong(v, 'quay vòng')
        if not k: return
        c, t, n = k['c'], v['t'], v['vong']; b = _ben(v['ben']); l = s._lan_lai(t); K = s._do(); R = max(2.4, .42*(K['hi'][1]-K['lo'][1])); s._cham_dan(v, 2*math.pi*R*n/max(v['den']-t, .3)); m = s.s0+s._s(t); P, h = s.p.duong(m); h += math.pi*(c < 0); tam = l*c+b*R
        if abs(tam)+R > NUA[s.p.loai]+1.2: _bao(s.p, f'{s.ten} quay vòng ở giây {t:g} lấn ra ngoài lòng đường: đổi ben, hoặc đứng ở làn bên kia')
        f = np.linspace(0, 2*math.pi*n, 64*n+1); ngang, doc = b*R*(1-np.cos(f)), R*np.sin(f); tr, di = np.array([math.cos(h), math.sin(h)]), np.array([math.sin(h), -math.cos(h)])
        ms = m+c*doc; B = np.array(P[:2])+tr*(l*c+ngang)[:, None]+di*doc[:, None]; v['_ms'] = ms; s._them_cua(v, np.c_[B, [s.p.duong(x)[0].z for x in ms]], l, l, c, 2*math.pi*n*b, dict(kieu='duong', s=m, c=c))

    def _lam_re(s, v):
        k = s._tren_duong(v, 'rẽ')
        if not k: return
        import cho_re
        c, t = k['c'], v['t']; m = s.s0+s._s(t); b = _ben(v['ben']); cho = cho_re.tim(s.p, (m+6*c) if v['o'] is None else v['o'], v['ben'], c)
        if not cho: v['hong'] = True; _bao(s.p, f"{s.ten}: gần mét {m:.0f} không có chỗ rẽ {'trái' if b > 0 else 'phải'}, lệnh rẽ bị bỏ qua. Chỗ rẽ xem app/TRA_CUU.md"); return
        v['cho'] = cho; K = s._do(); rong = K['hi'][0]-K['lo'][0]; u1 = -min(1.6, max(0., cho['nua']-rong/2-.5)); vao = 7.+.25*(K['hi'][1]-K['lo'][1]-4); d1 = NUA[s.p.loai]+4.; l = s._lan_lai(t); cu = s.moc_toc
        s._cham_dan(v, (vao+d1)*.85/max(v['den']-t, .3)); s._nan(v, c*(cho['s']-c*vao-(s.s0+s._s(t))), f"rẽ {'trái' if b > 0 else 'phải'} vào chỗ rẽ mét {cho['s']:.0f}")
        if abs(cho['s']-c*vao-(s.s0+s._s(t))) > 8: s.moc_toc = cu; v['hong'] = True; _bao(s.p, f'{s.ten}: lệnh rẽ ở giây {t:g} bị bỏ qua vì xe không ở gần chỗ rẽ mét {cho["s"]:.0f}'); return
        m = s.s0+s._s(t); P, h = s.p.duong(m); h += math.pi*(c < 0)
        tr, di = np.array([math.cos(h), math.sin(h)]), np.array([math.sin(h), -math.cos(h)]); A = np.array(P[:2])+tr*l*c; E = np.array(cho_re.diem(s.p, cho, d1, u1)); hb = cho['h']; db = np.array([math.sin(hb), -math.cos(hb)])
        # giao của hai tim chạy làm đỉnh cua
        M = np.array([di, -db]).T; x = np.linalg.solve(M, E[:2]-A) if abs(np.linalg.det(M)) > .2 else np.array([vao, -vao]); a1, a2 = max(1.5, x[0]), max(1.5, -x[1]); u = np.linspace(0, 1, 97)[:, None]
        X = A*(1-u)**3+3*(A+di*a1*.62)*u*(1-u)**2+3*(E[:2]-db*a2*.62)*u**2*(1-u)+E[:2]*u**3; goc = math.remainder(hb-h, 2*math.pi); C = np.array(cho_re.diem(s.p, cho, 0.))[:2]; f = (X-np.array(P[:2])) @ di; dd = (X-C) @ db; ms = np.clip(m+c*f, min(m, cho['s']), max(m, cho['s'])); nua = NUA[s.p.loai]-.6
        z = np.array([(lambda w, zc, zn: zc*(1-w)+zn*w)(muot((d-nua+2)/3.), s.p.duong(y)[0].z, cho_re.diem(s.p, cho, max(d, 0.)).z) for d, y in zip(dd, m+c*f)]); v['_ms'] = ms
        s._them_cua(v, np.c_[X, z], l, u1, 0, goc, dict(kieu='nhanh', cho=cho, d=d1, c=0))

    def _lam_va(s, v):
        if not v['chinh']: return
        b, t, m = v['khac'], v['t'], v['manh']; w = next(x for x in b.viec_lai if x['loai'] == 'va' and x['khac'] is s and abs(x['t']-t) < 1e-6); dx = s._cach_cham(b, t)
        if dx is None:      # lệch làn: lạng sang cho chạm
            k = s._khuc_luc(t); a = max(s._truoc_do(v), t-1.)
            if k['kieu'] != 'cua' and b._khuc_luc(t)['kieu'] == k['kieu'] and t-a > .3:
                lb = b._lan_lai(t) if b.viec_lai else b._lan(t); la = s._lan_lai(t); nua = (s._do()['hi'][0]+b._do()['hi'][0])*.45; s._lan_them += [(a, s._lan_lai(a)), (t, lb+math.copysign(min(abs(la-lb), nua), la-lb))]; dx = s._cach_cham(b, t)
        if dx is None: _bao(s.p, f"{s.ten} và {b.ten} không chạm nhau được ở giây {t:g}: cho {s.ten} chạy thẳng về phía {b.ten}, cùng làn"); v['hong'] = w['hong'] = True; return
        s._nan(v, dx+.06, f'húc {b.ten}'); P, h, _, _ = s._cho_dung(t); Q, hb, _, _ = b._cho_dung(t); fa = Vector((math.sin(h), -math.cos(h), 0)); cos = math.cos(h-hb); va, vb = s._vt(t), b._vt(t); K = s._do()
        r = -2.6*m if vb*cos < 1 else vb*cos*.5; sau = [x for x in s.moc_toc if x[0] > t+.55]; s._thay_toc(t, t+.55, [(t, max(va, 1.)), (t+.05, r), (t+.55, max(0., r))])
        if not sau: s.moc_toc = [x for x in s.moc_toc if x[0] <= t+.55]
        v['truc'], w['truc'] = 'dai', 'dai' if abs(cos) > .7 else 'ngang'; v['dau'] = 1
        if abs(cos) > .7:
            day = (4.5 if cos > 0 else -3.)*m; ve = vb if cos > 0 else 0.; sau = [x for x in b.moc_toc if x[0] > t+.75]; b._thay_toc(t, t+.75, [(t, vb), (t+.05, (vb if cos > 0 else 0)+day), (t+.75, ve)]); w['dau'] = -1 if cos > 0 else 1
            if not sau: b.moc_toc = [x for x in b.moc_toc if x[0] <= t+.75]
        else: w['dau'] = 1 if fa.dot(Vector((math.cos(hb), math.sin(hb), 0))) > 0 else -1
        for n, x in ((s, v), (b, w)): n.viec_hd.append(dict(loai='va', t=t, truc=x['truc'], dau=x['dau'], manh=m))
        C = P+fa*(-K['lo'][1]); C.z += .9; v['cham'] = w['cham'] = C; p = s.p; p.hieu_ung(t, 'bui', tai=tuple(C), to=.9*m); p.hieu_ung(t, 'tia_lua', tai=tuple(C), to=.7*m)
        if v['roi']:      # đồ văng ngang về phía lòng đường cho khỏi chui vào xe; dựng sau khi mọi xe đã chạy xong
            ben = 1 if s._lan_lai(t)*(s._chieu(t) or 1) <= 0 else -1; _, _, doc, _ = s._cho_dung(t); k = -math.tan(doc); x0, y0, z0 = P
            p._do_roi = [*getattr(p, '_do_roi', ()), (v['roi'], t, C+Vector((0, 0, .6)), Vector((math.cos(h), math.sin(h), 0))*ben, lambda x, y: z0+k*((x-x0)*fa.x+(y-y0)*fa.y), hash_(s.ten, t))]

    def _cach_cham(s, b, t):
        """Xe phải tiến thêm mấy mét (âm là bớt) theo hướng mũi để vừa chạm xe b lúc t; None: không trúng."""
        P, h, _, _ = s._cho_dung(t); Q, hb, _, _ = b._cho_dung(t); A, B = s._do(), b._do(); nho = lambda K: (K['lo'][:2]*[.9, 1], K['hi'][:2]*[.9, 1])
        def goc(P, h, K, d=0.): (x0, y0), (x1, y1) = nho(K); c, e = math.cos(h), math.sin(h); return np.array([[P.x+d*e+x*c-y*e, P.y-d*c+x*e+y*c] for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))])
        W = goc(Q, hb, B); xa = float((np.array(Q[:2])-np.array(P[:2])) @ [math.sin(h), -math.cos(h)])
        def chong(d):
            V = goc(P, h, A, d); return min(min((V @ e).max(), (W @ e).max())-max((V @ e).min(), (W @ e).min()) for q in (V, W) for e in ((q[1]-q[0])/np.linalg.norm(q[1]-q[0]), (q[3]-q[0])/np.linalg.norm(q[3]-q[0]))) > 0
        return next((float(d) for d in np.arange(xa-16, xa+4, .05) if chong(d)), None)


def hash_(*a): import zlib; return zlib.crc32('|'.join(map(str, a)).encode())


def chot(p):
    """Xếp mọi việc lái xe theo giờ rồi làm lần lượt. Gọi khi mọi lệnh của cảnh đã ghi."""
    viec = sorted(((v['t'], i, n, v) for n in p.nv for i, v in enumerate(n.viec_lai)), key=lambda x: (x[0], x[1]))
    mo = []
    for t, _, n, v in viec:
        if t > p.giay+2: continue
        getattr(n, '_lam_'+v['loai'])(v); v['xong'] = True
        if v['loai'] == 're' and 'cho' in v and not any(c['s'] == v['cho']['s'] and c['phia'] == v['cho']['phia'] for c in mo): mo.append(v['cho'])
    for c in mo:
        import cho_re
        cho_re.mo(p, c)
