"""Đồ vật trong kho mà diễn viên cầm, nhặt, chuyền, ném, đá, đặt xuống được.

    bong = p.mon_do('dv_bongda', s=103, ngang=1)        # nằm trên đất
    t = bong.da(na, 1, toi=ben)                          # Na tự bước tới, sút cho Ben; trả về giây bóng tới nơi
    qua = p.mon_do('dv_hopqua', cam=na)                  # Na ôm sẵn từ đầu phim
    t = qua.nem(2, toi=ben)                              # tung cho Ben, Ben tự đưa tay bắt rồi ôm

Dáng người đặt bằng DienVien.di, quay, lam như mọi động tác khác. Đường đi của món dựng SAU khi mọi diễn viên đã giải xong dáng:
lúc cầm thì bám giữa hai lòng bàn tay thật, lúc bay thì rơi đúng trọng lực từ chỗ buông tới chỗ bắt, lúc lăn thì xoay đúng quãng đường.
"""
import math
import numpy as np
from xuong import A, LEN, TRAI, TRUOC, chuan, nhan, quanh, quat, khung, muot
F_, G_ = 24, 9.8
TRON = {'dv_bongda', 'dv_bongbi', 'dv_duahau'}      # lăn được
NAY = {'dv_bongda': .55, 'dv_bongbi': .6, 'dv_duahau': .12}
MOT_TAY = {'dv_bongby': .42, 'dv_cayooo': .14}      # cầm dây bằng một tay, cao chỗ nắm tính từ đáy
O = {'dv_cayooo': .66}      # ô che đầu: (mép tán cao bao nhiêu tính từ đáy)
DEO = {'dv_balooo'}      # đeo sau lưng được
CHO_NAM = {'dv_khomho': (.10, .10)}      # (cao chỗ nắm, nửa bề ngang) khi khác giữa món
NHE, TO, CAO = 1.25, .95, 1.1      # cỡ lớn nhất ôm được, mét


class MonDo:
    def __init__(s, p, ma, q=None, ngang=None, cam=None, co=1., xoay=0., deo=None):
        import chung
        s.p, s.ma, s.co = p, ma, co; me, s.ten = p.kho_tn.lay(ma, 'do_vat'); s.V = A([v.co[:] for v in me.vertices])*co; s.cao = float(s.V[:, 2].max()); s.tron = ma in TRON; s.mot = ma in MOT_TAY
        R = float(np.abs(s.V[:, :2]).max()); s.vua = 1. if deo is None or not getattr(deo, 'ghep', False) else (lambda q: min(1., 1.1*(q[1]-q[2])*deo.co/s.cao))(s._than(deo))      # ba lô vừa lưng trẻ con
        if not s.mot and deo is None and (2*R > TO or s.cao > CAO): raise ValueError(f'{s.ten} to {2*R:.1f} m, cao {s.cao:.1f} m nên không cầm được: dùng p.do_vat để bày, hoặc giảm co')
        if s.mot: s.zn, s.ro = MOT_TAY[ma]*co, 0.
        elif ma in CHO_NAM: s.zn, s.ro = (v*co for v in CHO_NAM[ma])
        else: s.zn = s.cao*(.5 if s.tron else .42); g = np.abs(s.V[:, 2]-s.zn) < max(.12*s.cao, .03); s.ro = float(np.abs(s.V[g if g.any() else slice(None), 0]).max())
        s.day = float(np.abs(s.V[:, 1]).max()); s.r = s.cao/2; s.goc0 = math.radians(xoay); s.nhac = []; s.viec = []
        if (cam is not None)+(q is not None)+(deo is not None) != 1: raise ValueError("mon_do cần một trong ba: chỗ nằm (s, ngang), cam=diễn viên đang cầm sẵn, deo=diễn viên đeo sau lưng")
        if deo is not None:
            if ma not in DEO: raise ValueError(f'{s.ten} không đeo sau lưng được; đeo được: ba lô (dv_balooo). Muốn cầm thì ghi cam=')
            if not getattr(deo, 'ghep', False) or deo.X.kieu != 'hai_chan': raise ValueError(f'{deo.ten} không đứng hai chân nên không đeo {s.ten} được')
            s.viec.append(dict(k='deo', t=-1., nv=deo))
        elif cam is not None: s._du_tay(cam); s.viec.append(dict(k='cam', t=-1., nv=cam)); s._om(cam, 0.)
        else: q, ngang = p._cho(q, ngang or 0.); s.viec.append(dict(k='nam', t=-1., q=q, n=ngang))
        s.o = chung.vat_the(f'MON_{ma}_{len(p._mon_do)}', me, p.kho_tn.bo(), None, (0, 0, 0), (0, 0, 0), (co,)*3)

    # ---- trạng thái
    def _gan(s): return s.viec[-1]
    def _sau(s, t):
        a = s._gan()
        if a['k'] == 'deo': raise ValueError(f"{s.ten} đang đeo trên lưng {a['nv'].ten}, không cầm hay ném được")
        if a['k'] == 'len': raise ValueError(f'{s.ten} đã bay lên trời, không gọi thêm việc được')
        if t < a['t']-1e-6: raise ValueError(f"{s.ten} còn đang {dict(cam='được cầm', nam='nằm yên', bay='bay')[a['k']]} tới giây {a['t']:.1f}: gọi các việc theo đúng thứ tự giờ")
        return float(t)
    def _dang_cam(s, t, lam):
        s._sau(t); a = s._gan()
        if a['k'] != 'cam': raise ValueError(f'{s.ten} đang nằm trên đất nên chưa {lam} được: gọi nhat(diễn viên, giây) trước')
        return a['nv']
    def _dang_nam(s, t, lam):
        s._sau(t); a = s._gan()
        if a['k'] == 'cam': raise ValueError(f"{s.ten} đang ở trong tay {a['nv'].ten} nên không {lam} được")
        return a
    def _du_tay(s, nv):
        if not getattr(nv, 'ghep', False) or nv.X.kieu != 'hai_chan' or 'tay_T' not in nv.X.chi or 'chan_T' not in nv.X.chi: raise ValueError(f'{nv.ten} không có hai tay hai chân để cầm, ném, đá {s.ten}')
    def _duoi(s, toi, a):
        """Chỗ đến: diễn viên, hoặc (s, ngang)."""
        if hasattr(toi, '_cuoi_duong'): return None
        try: q, n = toi
        except Exception: raise ValueError('toi là diễn viên, hoặc (s, ngang) chỗ món rơi xuống') from None
        return s.p._cho(q, n)
    def _toi_gan(s, nv, t, dich, goc):
        """Đi tới chỗ đứng rồi quay mặt. Trả về giây sẵn sàng."""
        a = nv._cuoi_duong(t); d = math.hypot(dich[0]-a[0], dich[1]-a[1])
        if d > .12: t = nv.di(t, s=dich[0], ngang=dich[1], kieu='chay' if d > 6 else 'di')
        nv.quay(t, goc=math.degrees(goc), trong=.35); return t+.4

    # ---- dáng
    def _tay(s, nv, mo=0., truoc=0., cao=0., ngon='cầm'):
        """Hai tay ôm hai bên món trước bụng; số đo tính từ vai, theo bề dài tay. mo: dang thêm cho rộng hơn món."""
        X = nv.X; u = X.do['tay']; b = X.do['ban_tay']; c = nv.co
        if s.ma in O:      # cán dựng cạnh mặt, vừa đủ cao cho tán trùm trên đầu
            V = nv._V/c; vai = float(X.D[X.vai_tro['co'][0]][2]); g = V[V[:, 2] > vai]; r = float(np.percentile(np.hypot(g[:, 0], g[:, 1]), 97)) if len(g) else .15; d = r+.3*b+.02; z = min(.60, max(-.45, (nv._cao/c+.08-(O[s.ma]*s.co-s.zn)/c-vai)/u)); x, y = (.72*d-X.do['vai_x'])/u, .69*d/u; k = min(1., .97/math.sqrt(x*x+y*y+z*z)); return dict(tay_P=dict(o=(x*k, y*k+truoc, z*k+cao), ngon='nắm', long='vào'))
        if s.mot: return dict(tay_P=dict(o=(.22, .46+truoc, -.10+cao), ngon='nắm', long='vào'))
        x = (s.ro/c+.10*b-X.do['vai_x'])/u+mo; y = min(.74, max(.40, (nv._truoc/c*.9+s.day/c)/u))+truoc; z = -.40+cao; d = math.sqrt(x*x+y*y+z*z); k = min(1., .97/d); return dict(tay=dict(o=(x*k, y*k, z*k), ngon=ngon, long='vào'))
    def _lam(s, nv, t, dt, **k): x = nv.lam(t, dt, **k); nv.lenh[-1].uu = 5; return x      # đang cầm đồ thì tay giữ đồ, động tác khác chỉ lo phần thân còn lại
    def _giu_tay(s, nv, t, den, vao):
        s._lam(nv, t, [(0, s._tay(nv))], den=den, vao=vao, ra=.3); l = nv.lenh[-1]; l.chi = [k for k in l.dt.duong if k.split('_')[0] in ('tay', 'khuyu', 'long', 'gap', 'huong', 'vai', 'ngon', '@ngon') and any(k.endswith('_'+b) or f'_{b}_' in k for b in ('P' if s.mot else 'TP'))]
    def _om(s, nv, t, vao=.3): s._giu = (nv, t); s._cho_lam = lambda den: den-t > .05 and s._giu_tay(nv, t, den, vao)
    def _het_om(s, den):
        if getattr(s, '_cho_lam', None): s._cho_lam(den); s._cho_lam = None

    # ---- việc
    def nhat(s, nv, t):
        """nv bước tới, cúi nhặt món lên rồi ôm. Trả về giây đã đứng dậy."""
        a = s._dang_nam(t, 'nhặt'); s._du_tay(nv); o = nv._cuoi_duong(t); d = (a['q']-o[0], a['n']-o[1]); l = math.hypot(*d); d = (d[0]/l, d[1]/l) if l > .05 else (1., 0.); L = nv.X.L*nv.co; xa = .62*L+s.day*.6
        t = s._toi_gan(nv, t, (a['q']-d[0]*xa, a['n']-d[1]*xa), math.atan2(d[1], d[0])); x = max(.06, s.ro/L-.02); z = max(.03, s.zn/L); y = xa/L; tay = dict(tay_P=dict(dat=(.04, y, z), ngon='nắm')) if s.mot else dict(tay=dict(dat=(x-.10, y, z), ngon='cầm', long='vào')); mo = dict(tay_P=dict(dat=(.06, y, z+.06), ngon='xoè')) if s.mot else dict(tay=dict(dat=(x+.06, y, z+.08), ngon='xoè', long='vào'))
        thap = dict(dang='ngồi xổm', chan_T='đứng, trước 0.14, ra 0.12', chan_P='đứng, sau 0.16, gót 34, ra 0.12', than=(30, 0, 0), dau=(4, 0, 0))
        s._lam(nv, t, [(0, dict(dang='đứng')), (.35, dict(dau=(22, 0, 0), than=(8, 0, 0))), (1.05, {**thap, **mo}), (1.35, {**thap, **tay}), (1.55, {**thap, **tay}), (2.2, dict(dang='đứng', chan='đứng', hong=(0, 0, 0), than=(-2, 0, 0), dau=(8, 0, 0), **s._tay(nv))), (2.6, dict(than=(0, 0, 0), dau=(0, 0, 0), **s._tay(nv)))], bpm=60, vao=.2, ra=.3)
        s.viec.append(dict(k='cam', t=t+1.4, nv=nv, tu='nhat')); s._om(nv, t+2.25); return round(t+2.5, 3)
    def dat(s, t, xa=None):
        """Người đang cầm cúi đặt món xuống đất ngay trước mặt. Trả về giây đứng dậy xong."""
        nv = s._dang_cam(t, 'đặt xuống'); s._het_om(t+.3); L = nv.X.L*nv.co; y = .62+s.day*.6/L; x = max(.06, s.ro/L-.02); z = max(.03, s.zn/L); tay = dict(tay_P=dict(dat=(.04, y, z), ngon='nắm')) if s.mot else dict(tay=dict(dat=(x-.10, y, z), ngon='cầm', long='vào')); mo = dict(tay_P=dict(dat=(.06, y, z+.10), ngon='xoè')) if s.mot else dict(tay=dict(dat=(x+.10, y, z+.10), ngon='xoè', long='vào'))
        thap = dict(dang='ngồi xổm', chan_T='đứng, trước 0.14, ra 0.12', chan_P='đứng, sau 0.16, gót 34, ra 0.12', than=(30, 0, 0), dau=(4, 0, 0))
        s._lam(nv, t, [(0, dict(dang='đứng', **s._tay(nv))), (.85, {**thap, **tay}), (1.1, {**thap, **tay}), (1.35, {**thap, **mo}), (2.1, dict(dang='đứng', chan='đứng', tay='buông', hong=(0, 0, 0), than=(0, 0, 0), dau=(6, 0, 0)))], bpm=60, vao=.25, ra=.3)
        s.viec.append(dict(k='nam', t=t+1.1, tu=nv)); a = nv._cuoi_duong(t); g = nv._goc_luc(t); s._gan().update(q=a[0]+math.cos(g)*y*L, n=a[1]+math.sin(g)*y*L); return round(t+2.2, 3)
    def nem(s, t, toi, cao=0.):
        """Người đang cầm tung món bằng hai tay. toi: diễn viên (tự đưa tay bắt rồi ôm) hoặc (s, ngang). cao: tung bổng thêm, mét. Trả về giây món tới nơi."""
        nv = s._dang_cam(t, 'ném'); c = s._duoi(toi, 'ném')
        if toi is nv: raise ValueError('không tự ném cho chính mình được')
        if s.mot: raise ValueError(f'{s.ten} cầm một tay nên không ném được: dùng dat(giây)' + (', hoặc tha(giây) cho bay lên trời' if s.ma == 'dv_bongby' else ''))
        if c is None: s._du_tay(toi)
        a = nv._cuoi_duong(t); b = c or toi._cuoi_duong(t+1.5); d = math.hypot(b[0]-a[0], b[1]-a[1])
        if not .9 <= d <= 14: raise ValueError(f'{nv.ten} cách chỗ nhận {d:.1f} m; ném được từ 0,9 đến 14 m')
        g = math.atan2(b[1]-a[1], b[0]-a[0]); nv.quay(t-.3 if t > .3 else t, goc=math.degrees(g), trong=.4); s._het_om(t+.3); tha = t+.62; bay = min(1.7, max(.42, .34+d*.075))+.18*max(0., float(cao)); den = tha+bay
        s._lam(nv, t, [(0, dict(**s._tay(nv))), (.36, dict(hong=(0, -.03, -.10), than=(-5, 0, 0), dau=(0, 0, 0), chan_T='đứng, trước 0.12', chan_P='đứng, sau 0.12', **s._tay(nv, truoc=-.10, cao=.02))), (.62, dict(hong=(0, .08, .0), than=(8, 0, 0), dau=(-6, 0, 0), chan_P='đứng, sau 0.14, gót 30', kieu='dồn', **s._tay(nv, truoc=.20, cao=.42))),
                   (.86, dict(hong=(0, .08, -.02), than=(10, 0, 0), kieu='bật', **s._tay(nv, mo=.16, truoc=.18, cao=.50, ngon='xoè'))), (1.6, dict(dang='đứng', chan='đứng', tay='buông'))], bpm=60, vao=.2, ra=.3)
        s.viec.append(dict(k='bay', t=tha, den=den, tu=nv))
        if c is None:
            a2 = (a[0]-b[0], a[1]-b[1]); toi.quay(max(0., tha-.5), goc=math.degrees(math.atan2(a2[1], a2[0])), trong=.35)
            s._lam(toi, max(0., den-.75), [(0, dict(dang='đứng')), (.45, dict(hong=(0, .02, -.08), chan='đứng, ra 0.05', dau=(-5, 0, 0), **s._tay(toi, mo=.14, truoc=.16, cao=.14, ngon='xoè'))), (.75, dict(hong=(0, .0, -.08), kieu='dồn', **s._tay(toi, truoc=.10, cao=.08))), (1.0, dict(hong=(0, -.04, -.12), than=(6, 0, 0), dau=(8, 0, 0), kieu='bật', **s._tay(toi))), (1.5, dict(hong=(0, 0, 0), than=(0, 0, 0), dau=(0, 0, 0), **s._tay(toi)))], bpm=60, vao=.3, ra=.3)
            s.viec.append(dict(k='cam', t=den, nv=toi, tu='bat')); s._om(toi, den+.45)
        else: s._roi(den, c, (b[0]-a[0], b[1]-a[1]), d/bay)
        return round(den, 3)
    def da(s, nv, t, toi):
        """nv bước tới sau món rồi sút bằng chân phải. toi: diễn viên (bóng lăn tới trước chân) hoặc (s, ngang). Trả về giây món tới nơi."""
        a = s._dang_nam(t, 'đá'); s._du_tay(nv); c = s._duoi(toi, 'đá')
        if not s.tron: raise ValueError(f'{s.ten} không phải quả bóng nên không đá được; đá được: bóng đá, bóng bãi biển')
        b = c or toi._cuoi_duong(t+2); d = (b[0]-a['q'], b[1]-a['n']); l = math.hypot(*d)
        if c is None: l -= .75; b = (a['q']+d[0]/(l+.75)*l, a['n']+d[1]/(l+.75)*l)
        if not 1.2 <= l <= 25: raise ValueError(f'{s.ten} cách chỗ cần tới {l:.1f} m; đá được từ 1,2 đến 25 m')
        d = (d[0]/math.hypot(*d), d[1]/math.hypot(*d)); L = nv.X.L*nv.co; lui, lech = XA_DA*L+s.r, LECH_DA*L      # chân phải chạm bóng
        t = s._toi_gan(nv, t, (a['q']-d[0]*lui-d[1]*lech, a['n']-d[1]*lui+d[0]*lech), math.atan2(d[1], d[0])); s._lam(nv, t, 'đá bóng', den=t+2.4, ra=.5); cham = t+1.75*60/110; bay = .30+l/16; s.viec.append(dict(k='bay', t=cham, den=cham+bay, tu=nv, da=True))
        if c is None: toi.quay(max(0., t), goc=math.degrees(math.atan2(-d[1], -d[0])), trong=.35)
        s._roi(cham+bay, b, d, l/bay, .25 if c is None else 1.); return round(cham+bay, 3)
    def tha(s, t):
        """Buông tay: bóng bay thì bay lên trời, món khác thì rơi xuống chân. Trả về giây buông."""
        nv = s._dang_cam(t, 'thả')
        if s.mot and s.ma != 'dv_bongby': raise ValueError(f'{s.ten} thì đặt xuống bằng dat(giây)')
        s._het_om(t+.15); s._lam(nv, t, [(0, s._tay(nv)), (.25, s._tay(nv, mo=.15, truoc=.06, cao=.12, ngon='xoè')), (.8, dict(tay_P='buông') if s.mot else dict(tay='buông'))], bpm=60, vao=.15, ra=.3)
        if s.mot: s.viec.append(dict(k='len', t=t+.2, tu=nv))
        else: a = nv._cuoi_duong(t); g = nv._goc_luc(t); x = (nv._truoc+s.day+.1); s.viec.append(dict(k='bay', t=t+.2, den=t+.2+math.sqrt(2*.55*nv._cao/G_), tu=nv)); s._roi(s._gan()['den'], (a[0]+math.cos(g)*x, a[1]+math.sin(g)*x), (math.cos(g), math.sin(g)), .5)
        return round(t+.2, 3)
    def _roi(s, t, c, d, v, lan=1.):
        """Chạm đất ở c, đang đi hướng d với v m/s: bóng nảy rồi lăn chậm dần, món khác trượt một chút rồi yên."""
        l = math.hypot(*d) or 1.; d = (d[0]/l, d[1]/l); them = min(3., v*.28)*lan if s.tron else min(.25, v*.03); s.viec.append(dict(k='nam', t=t, q=c[0]+d[0]*them, n=c[1]+d[1]*them, q0=c[0], n0=c[1], lan=max(.5, 2.2*them/max(v*.55, .3)) if s.tron else .25, v=v))

    # ---- dựng đường đi sau khi mọi người đã xong dáng
    def _dat_dat(s, q, n): q = min(max(q, 0.), s.p.dai); P = s.p.kho_tn.tren_mat_dat(q, n, min(s.ro, .3)); return A(P[:])
    def _trong_tay(s, nv):
        """(giữa chỗ nắm, góc quay người) theo khung, thế giới."""
        k = nv._dung_san(); X, R = nv.X, k['R']; Z = quanh(LEN, k['h']); b = X.do['ban_tay']; ds = []
        for t in 'P' if s.mot else 'TP': c = X.chi['tay_'+t]; f = chuan(X.C[c.ban]-X.D[c.ban]); ds.append(R.P[:, c.ban]+nhan(R.G[:, c.ban], f*.50*b+X.long0[t]*.12*b))
        M = [k['pos']+nhan(Z, x)*nv.co for x in ds]; rong = np.linalg.norm(M[0]-M[-1], axis=1); return sum(M)/len(M), k['h'], rong
    def _than(s, nv):
        """(da lưng ngực lúc dựng, độ cao vai, độ cao hông), chưa nhân cỡ; không tính đuôi, cánh, tóc."""
        X = nv.X; ds = []
        for (o, w), V in zip(nv.t.da, nv.t.V):
            q = sum((np.asarray(w[k], float) for k in ('nguc', 'lung', 'hong') if k in w), np.zeros(len(V))); ds.append(np.asarray(V)[q > .6])
        V = np.concatenate(ds) if ds else np.zeros((0, 3)); V = V if len(V) > 30 else nv._V/nv.co; return V, float(X.D[X.vai_tro['co'][0]][2]), float(X.D[X.vai_tro['hong']][2])
    def _sau_lung(s, nv):
        """(chỗ đáy món, hướng) theo khung: quai áp lưng, bám theo ngực khi cúi, nhảy, chạy."""
        k = nv._dung_san(); X, R = nv.X, k['R']; i = X.vai_tro['nguc']; V, vai, _ = s._than(nv); co_ = s.co*s.vua/nv.co; dinh = vai+.02*nv._cao/nv.co; z0 = dinh-s.cao/s.co*co_; g = V[(V[:, 2] > z0+.02) & (V[:, 2] < dinh) & (np.abs(V[:, 0]) < .6*s.ro/s.co*co_)]
        lung = float(np.percentile(g[:, 1], 96)) if len(g) else .1; y = lung+float(s.V[:, 1].max())/s.co*co_*.55; Z = quanh(LEN, k['h']); G = R.G[:, i]
        return k['pos']+nhan(Z, R.diem(i, A((0, y, z0))))*nv.co, Z@G@quanh(LEN, math.pi)
    def _chan(s, nv): k = nv._dung_san(); c = nv.X.chi['chan_P']; f = nv.X.C[c.ban]; return k['pos']+nhan(quanh(LEN, k['h']), nhan(k['R'].G[:, c.ban], np.broadcast_to(f-nv.X.D[c.ban], k['pos'].shape))+k['R'].P[:, c.ban])*nv.co
    def chay(s):
        from dien_vien import ghi_khoa
        n = round((s.p.giay+s.p._dau_duoi/F_)*F_)+3; T = (np.arange(n)-1)/F_; P = np.zeros((n, 3)); H = np.tile(np.eye(3), (n, 1, 1)); N = A((0, 0, s.zn)); tay = {}; gh = 0.; Hc = np.eye(3)      # P: giữa chỗ nắm
        for i, a in enumerate(s.viec):
            if a['k'] == 'cam': tay.setdefault(id(a['nv']), s._trong_tay(a['nv']))
        giu = A((0, 0, s.zn if not s.tron else s.r)); V = s.viec
        if V[0]['k'] == 'deo': P, H = s._sau_lung(V[0]['nv']); s.duong_ = P; s.o.rotation_mode = 'QUATERNION'; ghi_khoa(s.o, 'location', P); ghi_khoa(s.o, 'rotation_quaternion', quat(H)); ghi_khoa(s.o, 'scale', np.full((n, 3), s.co*s.vua)); return
        def nghi(a): return s._dat_dat(a['q'], a['n'])+giu
        for i, a in enumerate(V):
            sau = V[i+1]['t'] if i+1 < len(V) else 1e9; g = (T >= a['t']-1e-6) & (T < sau-1e-6) if i else T < sau-1e-6; j = np.flatnonzero(g)
            if not len(j): continue
            u = T[j]; truoc = P[j[0]-1].copy() if j[0] else None
            if a['k'] == 'cam':
                M, h, rong = tay[id(a['nv'])]; W = M[j]; w = muot((u-a['t'])/.22)[:, None] if truoc is not None else 1.; P[j] = W if truoc is None else truoc*(1-w)+W*w
                if truoc is None: s._goc = 0.; Hb = quanh(LEN, h[j]+s.goc0)
                else: lech = quanh(LEN, np.full(len(j), -h[j[0]]))@Hc; Hb = quanh(LEN, h[j])@lech
                H[j] = Hb
                if s.ma in O: H[j] = H[j]@quanh(chuan(A((-.69, -.72, 0))), np.full(len(j), -.20))      # nghiêng tán về phía đầu
                elif s.mot: nghi_ = .07*np.sin(u*2.1)[:, None]; H[j] = H[j]@quanh(TRAI, nghi_[:, 0])
                if truoc is not None and a.get('tu') and np.linalg.norm(truoc-W[0]) > .30: s.nhac.append(f"{s.ten}: tay {a['nv'].ten} còn cách {np.linalg.norm(truoc-W[0]):.1f} m lúc {dict(nhat='nhặt', bat='bắt')[a['tu']]} ở giây {a['t']:.1f}; để hai việc cách nhau thêm chút")
            elif a['k'] == 'nam':
                D = nghi(a); dau = truoc if truoc is not None else D
                if 'q0' in a:      # vừa bay tới: nảy, lăn
                    C0 = s._dat_dat(a['q0'], a['n0'])+giu; x = np.clip((u-a['t'])/a['lan'], 0, 1); e = 1-(1-x)**2; gh_ = np.stack([s._dat_dat(a['q0']+(a['q']-a['q0'])*k, a['n0']+(a['n']-a['n0'])*k)+giu for k in np.linspace(0, 1, 7)]); Q = np.stack([np.interp(e, np.linspace(0, 1, 7), gh_[:, k]) for k in range(3)], 1); vz = a.get('vz', 3.); t0 = a['t']; n_ = NAY.get(s.ma, 0.)
                    while vz*n_ > .6: vz *= n_; d = 2*vz/G_; b = (u >= t0) & (u < t0+d); Q[b, 2] += vz*(u[b]-t0)-G_/2*(u[b]-t0)**2; t0 += d
                    P[j] = Q
                    if s.tron: ds_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q[:, :2], axis=0), axis=1))]; d = Q[-1]-C0; l = np.linalg.norm(d[:2]) or 1.; tr = A((-d[1]/l, d[0]/l, 0)); H[j] = quanh(tr, ds_/s.r)@Hc
                    else: H[j] = Hc
                elif a.get('tu'):      # đặt xuống
                    w = muot((u-a['t'])/.2)[:, None]; Dt = A((dau[0], dau[1], 0)); z = s.p.kho_tn.mat_dat(dau[0], dau[1], D[2]) if abs(a['n']) >= 4.2 else D[2]-giu[2]; Dt[2] = z+giu[2]; P[j] = dau*(1-w)+Dt*w; H[j] = Hc; a['P'] = Dt
                else: P[j] = D; H[j] = quanh(LEN, s.p.duong(a['q'])[1]+s.goc0) if not i else Hc
            elif a['k'] == 'bay':
                b = V[i+1]; d_ = a['den']-a['t']; k = ((u-a['t'])/d_)[:, None]
                if a.get('da'): C = s._chan(a['tu'])[j[0]]; h_ = float(np.linalg.norm(C-truoc))-s.r; h_ > .30 and s.nhac.append(f"{a['tu'].ten} đá chưa chạm {s.ten} (hở {h_:.1f} m) ở giây {a['t']:.1f}")
                den = tay[id(b['nv'])][0][min(np.searchsorted(T, a['den']), n-1)] if b['k'] == 'cam' else s._dat_dat(b['q0'], b['n0'])+giu; dau = truoc; W = dau*(1-k)+den*k; W[:, 2] += G_/2*d_*d_*(k*(1-k))[:, 0]; P[j] = W; b['vz'] = abs((den[2]-dau[2])/d_-G_/2*d_); d = den-dau; l = np.linalg.norm(d[:2]) or 1.; tr = A((-d[1]/l, d[0]/l, 0))
                H[j] = quanh(tr, (u-a['t'])*(l/d_/s.r*.8 if a.get('da') else -4.))@Hc if s.tron else quanh(LEN, .9*muot(k[:, 0]))@Hc
            else:
                x = u-a['t']; P[j] = truoc+np.stack([.35*x+.25*np.sin(x*1.1), .2*x+.2*np.sin(x*.8), 1.15*x+.25*x*x], 1); H[j] = quanh(LEN, .5*np.sin(x*.9))@Hc
            Hc = H[j[-1]]
        Q = P-(nhan(H, np.broadcast_to(N if not s.tron else A((0, 0, s.r)), (n, 3))) if not s.mot else nhan(H, np.broadcast_to(N, (n, 3))))
        s.duong_ = P; s.o.rotation_mode = 'QUATERNION'; ghi_khoa(s.o, 'location', Q); ghi_khoa(s.o, 'rotation_quaternion', quat(H))


XA_DA, LECH_DA = 1.0, .10      # chỗ đứng sau quả bóng lúc bắt đầu sút, bề dài chân


def chay(p):
    """Phim.hoan_tat gọi sau khi mọi nhân vật đã ghi xong chuyển động."""
    for m in p._mon_do: m.chay()
    return [x for m in p._mon_do for x in m.nhac]
def chot(p):
    """Trước khi giải dáng: ai còn đang cầm thì ôm tới hết phim."""
    for m in p._mon_do: m._het_om(p.giay+1.)
