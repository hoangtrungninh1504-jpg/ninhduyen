"""Diễn viên: nhân vật có tay chân đi lại, nhảy múa, diễn trong phim. Dùng chung mọi lệnh nét mặt, lời nói, máy quay với xe và thú.

    na = p.dien_vien('na', s=100, ngang=-2)
    na.di(0, s=104); na.lam(3, 'nhay_lac_hong', den=8, bpm=120); na.lam(8.2, {0: dict(tay_P=(.3, .3, .9)), ...}, nhip=2)
"""
import copy, math, json, os, zlib, random
import numpy as np
import bpy
from mathutils import Vector
from chung import vat_the, bo_suu_tap
from phim import Phim, NhanVat, KHUNG_GIAY, _so, _moc, canh_bao, muot01, _tim_tep
from xuong import *
from dong_tac_chay import *
from dong_tac_chay import _loi
import net_mat, tao_hinh, thu_vien_dt, nv_ghep, chan_phu, doi_thuong, len_xe as LX, tua_nhau as TN
F_ = KHUNG_GIAY
RU = ('duoi', 'tai_', 'phu_voi', 'phu_choang', 'phu_khan')      # thứ mềm rủ xuống: chạm đất thì nằm bẹp, không đội thân lên


class DienVien(NhanVat):
    def __init__(s, phim, t, ten, ma, s0, ngang, quay=0., co=1.):
        """t: Than đã nặn. s0, ngang: chỗ đứng (mét dọc đường, mét lệch tim đường, dương là trái)."""
        c = bo_suu_tap('DV_'+ma, phim.cot); goc = vat_the(ma, None, c); X = t.X
        for k, (g, a, b) in {'ham': (0, 0, 1), 'cuoi': (.3, -1, 1), 'tron': (0, 0, 1), 'nham_mat': (0, 0, 1), 'may': (0, -1, 1), 'nhin_x': (0, -1, 1), 'nhin_z': (0, -1, 1), 'quang_duong': (0, -1e5, 1e5)}.items(): goc[k] = float(g); goc.id_properties_ui(k).update(min=a, max=b, soft_min=a, soft_max=b)
        goc['ten_nhan_vat'] = ten; super().__init__(phim, goc, None, s0, ngang, 0.); s.ten, s.ma, s.X, s.t, s.co = ten, ma, X, t, co; s.la_nguoi = True; s.ghep = getattr(t, 'r', None) is not None
        if s.ghep: t._len(ma, c, goc); s.ox, s.luoi = t.ox, t.luoi; nv_ghep.moc_da(t)
        else: s.ox, s.luoi = tao_hinh.len_blender(t, ma, c, goc)
        s.lenh, s.di_, s.quay_, s.ke, s.ganh, s.tua, s.tren, s.tuong_ = [], [], [], [], [], [], [], []; s._bu_tren, s._bay_tren = {}, []; s.huong0 = math.radians(quay); s.L = X.L*co; s._kq = None; s.kiem = {}; s.mau_nen = 'dung_tho'
        s.cam_do = [(o, k[-1], (getattr(t, 'cam', None) or {}).get(k[-1])) for o, k in (t.cung if s.ghep else ()) if k.startswith('ban_tay') and o.type == 'MESH' and o.name.split('.')[0].endswith('vat_'+k[-1])]; s.cat, s.lui, s.hat_, s.chuyen_xe, s.giu_o = [], [], [], [], []      # hat_: các quãng đang hát; đồ cầm sẵn trong tay; cat: các quãng cất đi cho rảnh tay
        V = np.concatenate([*t.V, *(nv_ghep._dinh(o) for o in t.dau_vat)] if s.ghep else [m['v'] for m in t.manh])*co; s._V = V; s._cao, s._truoc = float(V[:, 2].max()), float(-V[:, 1].min())*.75; s._than_ = _Than(s); s._goc_ro = 90.

    # ── lệnh cho cảnh
    def di(self, t, s=None, ngang=None, kieu='di', toc=None, den=None, quay_mat=True, _qua=None):
        """Đi tới mét s, lệch ngang mét. Bắt đầu ở giây t; toc m/giây hoặc den: giây tới nơi. Trả về giây tới nơi.
        kieu: di, chay, ron_ren, nhun_nhay, hung_dung, met. quay_mat=False: vẫn nhìn hướng cũ (đi lùi, đi ngang)."""
        dt = None
        if kieu == 'di' and self.ghep and self.t.r.get('goc_loai') == 'con_trung' and 'canh_T_2' in self.t.r['khop']: kieu = 'côn trùng bay'      # ong, bướm thì bay
        if kieu == 'di' and self.ghep and self.t.r.get('tay_dang'): kieu = 'chim vỗ cánh'      # dơi vỗ cánh bay
        if kieu == 'di' and self.ghep and self.t.r.get('goc_loai') == 'ech': kieu = '4 nhảy cóc'      # ếch, cóc nhảy chứ không bước
        if kieu == 'di' and self.ghep and self.t.r.get('kieu_di'): kieu = self.t.r['kieu_di']      # cua bò ngang, rùa biển trườn
        if kieu not in DANG_DI and self.ghep and getattr(self.X, 'chan_them', ()) and 'cóc' not in kieu: self.tim_dt(kieu); kieu = 'chay' if any(x in kieu.lower() for x in ('chạy', 'chay', 'phi', 'kiệu')) else 'ron_ren' if 'rình' in kieu or 'rén' in kieu else 'di'      # nhện, bọ: mọi kiểu đi đều bước bằng đủ sáu, tám chân
        if kieu not in DANG_DI:
            dt = self.tim_dt(kieu)
            if not (getattr(dt, 'lap', False) and math.hypot(*getattr(dt, 'di', (0, 0))[:2]) > .05): raise ValueError(f"'{kieu}' không phải kiểu đi. Có sẵn: {', '.join(DANG_DI)}, và các kiểu đi, chạy trong thư viện động tác như 'đi vui', 'đi buồn', 'chạy trốn'")
        cat_o = dt is not None and any(l == 'o' for _, _, l in self.cam_do) and __import__('dong_tac').chuan(kieu) in ('lan', 'bo', 'boi')
        d = dict(dt=dt, t=_so(t, 'thời điểm'), s=None if s is None else _so(s, 's'), ngang=None if ngang is None else _so(ngang, 'ngang'), kieu=kieu, toc=toc and _so(toc, 'toc'), den=den and _so(den, 'den'), quay=quay_mat, qua=_qua)      # qua: các điểm (mét dọc, mét ngang) của đường vòng, len_xe.py tính
        self.di_.append(d); self._kq = None; het = next(q['den'] for q in self._xep_di() if q['ma'] == id(d))
        if cat_o: self.cat.append((d['t'], het))      # lăn, bò, bơi thì cất ô
        return het

    def quay(s, t, goc=None, nhin=None, trong=.6):
        """Quay người: goc độ so với chiều đường (0 nhìn theo chiều chạy, 90 quay trái, 180 quay lại), hoặc nhin=nhân vật khác."""
        if (goc is None) == (nhin is None): raise ValueError('quay cần goc hoặc nhin')
        s.quay_.append((_so(t, 'thời điểm'), None if goc is None else math.radians(_so(goc, 'goc')), nhin, _so(trong, 'trong'))); s._kq = None

    def _cam_o(s, dt, goi=None):
        """Động tác không cần tới tay cầm ô thì cứ cầm ô mà làm: tay kia vẫy, chỉ thay; nhảy lên, ngồi, cúi thì tay cầm ô đứng yên. Trả về (động tác, có giữ được ô không)."""
        o = [b for _, b, l in s.cam_do if l == 'o']
        if len(o) != 1 or s.X.kieu != 'hai_chan': return dt, False
        b = o[0]; kia = 'P' if b == 'T' else 'T'; from dong_tac import chuan as bo_dau; ten = bo_dau(goi) if isinstance(goi, str) else ''
        if _tay_ban(dt, b) and (not _tay_ban(dt, kia) or b == 'P' and ten in TAY_PHAI): dt = _guong_dt(dt, s.X)
        if _tay_ban(dt, b) and ten not in TAY_PHU and ten not in TAY_PHAI and goi != 'dien': return dt, False
        return _bo_tay(dt, b), True
    def lam(s, t, dt, den=None, bpm=None, lan=None, nhip=None, to=1., vao=.35, ra=.4, guong=False, nhip_dau=0., chi=None, **bo):
        """Diễn động tác từ giây t. dt: tên trong thư viện, hoặc {nhịp: tư thế} kèm nhip. den: giây hết; lan: số lần lặp; bpm: nhịp nhạc. Trả về giây xong."""
        t = _so(t, 'thời điểm')
        if isinstance(dt, str) and (viec := doi_thuong.tim(dt)): return doi_thuong.dat(s, t, viec, None if den is None else _so(den, 'den'), None if bpm is None else _so(bpm, 'bpm'), lan, to)      # vẽ, câu cá, đọc sách...: có đồ đi kèm
        if isinstance(dt, str) and dt not in thu_vien_dt.KHO and not dt.endswith('.json') and self_di(s.tim_dt(dt)):      # 'đi vui', 'cá bơi'...: động tác có quãng đường thì người dời chỗ theo
            d = s.tim_dt(dt); a = s._cuoi_duong(); het = den if den is not None else t+d.nhip*60/(bpm or d.bpm)*(lan or 1); g = s._goc_luc(t); l = s._toc_dt(d)*(bpm or d.bpm)/d.bpm*max(het-t-.15, .1); return s.di(t, s=a[0]+math.cos(g)*l, ngang=a[1]+math.sin(g)*l, kieu=dt, den=het)
        goi = dt if isinstance(dt, str) else None
        if isinstance(dt, dict): dt = DongTac('rieng', nhip or max(dt) or 1, dt, lap=(den is not None or lan is not None), **bo)
        elif isinstance(dt, str): dt = s.tim_dt(dt)
        elif isinstance(dt, (list, tuple)): dt = s.dt_nhip(dt, bpm, den, lan, **bo)      # cú pháp chữ của dong_tac.py
        elif not hasattr(dt, 'duong'): raise ValueError('dt là tên động tác, dict {nhịp: tư thế} hoặc danh sách [(nhịp, dict)]')
        b = _so(bpm, 'bpm') if bpm else dt.bpm; dai = dt.nhip*60/b
        het = _so(den, 'den') if den is not None else t+dai*(lan or 1)
        if not dt.lap: het = min(het, t+dai*(lan or 1)+ra) if den is None else het
        dt = _guong_dt(dt, s.X) if guong else dt
        if s.X.kieu == 'bon_chan' and 'dung' not in dt.duong and any(k.startswith('tay') for k in dt.duong): dt = _dung_len(dt)      # động tác có tay: con bốn chân đứng lên mà diễn
        dt, giu = s._cam_o(dt, goi)
        if giu: s.giu_o.append((t, het))
        if s.cam_do and any(k.startswith('tay') for k in dt.duong) and any(l != 'mic' for _, _, l in s.cam_do): s.cat.append((t, het))      # cần tay để diễn: cất đồ kẻo che mặt
        for nut, v in (getattr(dt, 'nut', None) or {}).items():      # nét mặt bắt từ video đi cùng động tác
            if not isinstance(v, np.ndarray): continue      # động tác thư viện ghi (nhịp, giá trị), không phải từng khung
            x = t+np.arange(len(v))/24*dt.bpm/b-nhip_dau*60/b; g = (x >= t) & (x <= het)
            if g.sum() > 3 and np.ptp(v[g]) > .05: s._them_nut(nut, np.stack([x[g], .9*v[g]], 1))
        for nut, m in getattr(dt, 'mat_giu', {}).items(): s._them_nut(nut, [*((t+q*60/b, v) for q, v in m if t+q*60/b < het), (max(het, t+m[-1][0]*60/b), m[-1][1]), (max(het, t+m[-1][0]*60/b)+.3, 0)])      # nhắm mắt giữ tới hết động tác
        if getattr(dt, 'mat_giu', None): s._mi_sang()
        l = Lop(dt, t, het, b, vao, ra, to, nhip_dau, chi); l.tu_het = den is None; s.lenh.append(l); s._kq = None; return round(het, 3)

    def len_xe(s, t, xe, cho=None):
        """Đi tới cửa xe rồi nhảy lên ngồi; t=0 là ngồi sẵn từ đầu. cho: 'lai' 'ben' 'sau' 'sau_2'..., bỏ trống thì ghế trống đầu tiên. Trả về giây ngồi xong."""
        return LX.len_xe(s, t, xe, cho)
    def nam(s, t, dang='ngửa', den=None, mat='ngu', quay=0.):
        """Nằm (ngửa, nghiêng, sấp) hoặc ngồi bệt một mình, thở đều."""
        return TN.nam(s, t, dang, den, mat, quay)
    def di_tren(s, t, lon, den=None, tu=None, toi=None, cho=None, quay=None):
        """Đi (tu, toi) hoặc đứng (cho) trên mình con lớn đang nằm, chân bám theo cả lúc nó thở."""
        return TN.di_tren(s, t, lon, den, tu, toi, cho, quay)
    def xuong_xe(s, t):
        """Nhảy xuống cạnh cửa, trả về giây chạm đất; sau đó đi, diễn như thường."""
        return LX.xuong_xe(s, t)
    def _them_nut(s, ten, moc):
        """Nút mặt đi kèm động tác: ham, cuoi, tron..."""
        s.nut_dt = getattr(s, 'nut_dt', [])+[(ten, A(moc, float))]
    def dien(s, t, ten, den=None, muc=.8, trong=.5):
        """Đứng tại chỗ diễn cảm xúc bằng cả người: mặt, dáng, tay, nhịp thở. ten: xem cam_xuc_than.CAM_XUC. Trả về giây xong."""
        import cam_xuc_than as C, tuong_tac as TT
        if ten not in C.CAM_XUC: raise _loi(ten, list(C.CAM_XUC), 'cảm xúc')
        t = _so(t, 'thời điểm'); den = t+3 if den is None else _so(den, 'den'); muc = min(1., max(.1, _so(muc, 'muc')))
        if not s.ghep or s.X.kieu != 'hai_chan' or 'tay_T' not in s.X.chi: s.cam_xuc(t, ten); return den      # thân khác người thì chỉ diễn mặt và dáng
        if not hasattr(s, '_than_tt'): s._than_tt = _than(s)
        d = C.dung_im(s._than_tt, C.DongCam(ten, muc), giay=den-t); k, giu = s._cam_o(nv_ghep.kenh_tu_dt(s.X, d), 'dien'); s.lenh.append(Lop(k, t, den, 60, trong, .5)); s.cat.append((t, den)); s._kq = None
        if giu: s.giu_o.append((t, den))
        for nut, m in (d.get('nut') or {}).items():
            if nut in ('may', 'cuoi', 'ham', 'tron', 'nham_mat', 'nhin_x', 'nhin_z', 'buon'): s._them_nut(nut, [(t+q[0], q[1]) for q in m])
        return den
    def so_do(s, loai=None):
        kho = s.__dict__.setdefault('_sd', {})
        if loai not in kho: import dong_tac; r = s.t.r; kho[loai] = dong_tac.do_tu_da(r['khop'], r['da'], r.get('cung', ()), r.get('cha'), loai)
        return kho[loai]
    def tim_dt(s, ten):
        """Tìm động tác theo tên: thư viện của bộ này, thư viện động tác, rồi các điệu nhảy."""
        if ten in thu_vien_dt.KHO: return thu_vien_dt.lay(ten, s.X)
        if ten.endswith('.dongtac.json'):      # động tác bắt từ video
            import dong_tac_ngoai as N
            if s.X.kieu != 'hai_chan' or 'tay_T' not in s.X.chi: raise ValueError(f'{s.ten} không có hai tay hai chân nên không theo được động tác của người')
            d = N.doc(_tim_tep(ten)); vi = N.ho_vay(d) if 'vay_0_1' in s.X.ten else None
            if vi: raise ValueError(f'{ten}: động tác này {vi}, {s.ten} đang mặc váy nên váy sẽ mở ra trước máy. Bỏ tệp này, dùng động tác đứng hay ngồi ghế khác, hoặc cho {s.ten} mặc quần dài')
            ra = N.kenh(d, s.X); [canh_bao(f'{ten}: {c}') for c in d['ghi_chu']]; return ra
        kho = s.p.__dict__.setdefault('_dt_kho', {}); k = (s.ma, ten)
        if k not in kho:
            import nhay_mua, dong_tac
            if not s.ghep: raise _loi(ten, list(thu_vien_dt.KHO), 'động tác')
            if ten in nhay_mua.DIEU: kho[k] = nv_ghep.kenh_tu_dt(s.X, nhay_mua.nhay(ten, nhay_mua.so_do_tu(s.t.r['khop'], vay=s.t.r.get('vay'))))
            else:
                c = dong_tac.chuan(ten); rieng_ = s.t.r.get('goc_loai') or ('bon_chan' if s.X.kieu == 'bon_chan' else 'nguoi'); rieng_ = {'hai_chan': 'nguoi'}.get(rieng_, rieng_)
                loai = None if c in dong_tac._TT.get(rieng_, {}) else next((t for t, v in dong_tac.TEN.items() if any(dong_tac.chuan(x) == c for x in v)), None)      # côn trùng, chim, cá có động tác riêng
                try: kho[k] = nv_ghep.kenh_tu_dt(s.X, _lay_dt(dong_tac, ten, loai, s)); kho[k].canh_bay = {'chim vỗ cánh': 1., 'chim lượn': .1}.get(ten.strip().lower())      # độ đập của cánh tay chim, dơi
                except ValueError as e: raise LoiDongTac(f"{e} Điệu nhảy: {', '.join(nhay_mua.DIEU)}. Việc đời thường: {', '.join(doi_thuong.TEN)}") from None
            if ten == '4 thu mình' and s.X.kieu == 'bon_chan': kho[k] = s._cui_vua(lambda q, r: nv_ghep.kenh_tu_dt(s.X, _lay_dt(dong_tac, ten, None, s, cui=q, co=r)))
        return kho[k]
    def _cui_vua(s, lay):
        """Thu mình sợ hãi: đầu thấp hết mức mà mõm chỉ vừa chạm đất, bốn chân vẫn đứng. Chân ngắn, đầu to mà gập lưng sâu thì mõm lún rồi cả thân bị nhấc lên, nên tìm riêng hai độ:
        gập lưng từ sâu tới nông, mỗi mức lại gập cổ cho mõm vừa chạm đất, lấy cặp có đầu thấp nhất. Đo trên nền phẳng nên đứng đường, cỏ hay vỉa hè đều cúi như nhau."""
        giu = {a: getattr(s, a) for a in ('lenh', 'di_', 'ke', 'quay_', 'cat', 'lui', 'hat_', '_kq', 'kiem', 'chuyen_xe', '_cho', '_ra_le', '_dang_bay', '_T', '_di_lop', '_w_ap') if hasattr(s, a)}; X = s.X; L = X.L; D, J, W = s._mau_da(); nang = J[:, 0]; chan = [np.isin(nang, [c.ban, *([] if c.mui is None else [c.mui])]) for c in X.chi.values()]; dau = nang == X.vai_tro['dau']; tot = None; n = 6
        def thu(q, r):
            dt = lay(q, r); s.lenh = [Lop(dt, -4., 9., None, .01, .01)]; M = s._giai(n)['R'].ma_tran()[3, :, 2]; z = np.einsum('vkj,vk,vj->v', M[J], W, D); return dt, max([z[g].min() for g in chan if g.any()] or [0.])/L, -z.min()/L, float(z[dau].mean())/L if dau.any() else 0.
        try:
            for a in ('di_', 'ke', 'quay_', 'cat', 'lui', 'hat_', 'chuyen_xe'): setattr(s, a, [])
            s._ra_le, s._dang_bay = np.zeros(n, bool), np.zeros(n); s._cho = s._khoa_cho(), (np.zeros((n, 3)), np.zeros(n), np.full(n, 'di', object)); s._doi = (None,)
            khoa_ = s._khoa_cho; s._khoa_cho = lambda: s._cho[0]
            for q in (1., .85, .7, .56, .43, .31, .2, .1, 0.):
                a, b = -8., 78.; k = thu(q, a)
                if k[2] > .05:      # mới gập lưng mà mõm đã lún: để dành, phòng khi mức nào cũng vậy
                    loi = max(k[1]-.05, 0)+k[2]-.05; tot = (1e3+loi, k[0]) if tot is None or 1e3+loi < tot[0] else tot; continue
                for lan in range(5):
                    r = 24. if lan == 0 else (a+b)/2; m = thu(q, r)
                    if m[2] > .04 or m[1] > max(k[1], .03)+.01: b = r
                    else: a, k = r, m
                diem = k[3]+20*max(k[1]-.05, 0)
                if tot is None or diem < tot[0]-.02: tot = diem, k[0]
                elif tot[0] < 1e3: break      # gập lưng ít hơn nữa thì đầu chỉ cao thêm
        finally:
            for a in ('_khoa_cho', '_cho', '_kq', '_ra_le', '_dang_bay', '_w_ap'): s.__dict__.pop(a, None)
            s._doi = (None,)
            for a, v in giu.items(): setattr(s, a, v)
        dt = tot[1]; t = dt.b; u = muot((t-.5)/.8); dt.mat_giu = {'nham_mat': [(.5, 0), (1.2, 1.3)]}      # mắt nhắm tịt suốt lúc co ro
        g = [max(0., float(chuan(X.C[k[0]]-X.D[k[0]])[2])) if (k := X.chuoi.get('tai_'+b) or X.chuoi.get('tai')) else 0. for b in 'TP']; dt.duong['tai'] = np.stack([2.3*q*u for q in g], 1)      # tai dựng thì cụp ra sau, tai rủ sẵn thì thôi
        return dt
    def _mi_sang(s):
        """Bóng tĩnh in lên da lúc mắt còn mở, mí nằm khuất dưới mày nên sạm đen; nhắm mắt lâu thì vệt đen lộ ra: cho mí sáng tối thiểu."""
        for o in getattr(s.t.mat, 'children_recursive', ()):
            if o.type == 'MESH' and any(k in o.name for k in ('mi_tren_', 'mi_duoi_')) and not o.data.attributes.get('sang_min'): o.data.attributes.new('sang_min', 'FLOAT', 'POINT').data.foreach_set('value', np.full(len(o.data.vertices), .88, 'f'))
    def dt_nhip(s, nhip, bpm, den, lan, **bo):
        import dong_tac
        if not s.ghep: raise ValueError(f'{s.ten} chỉ nhận động tác dạng dict {{nhịp: tư thế}}')
        return nv_ghep.kenh_tu_dt(s.X, dong_tac.lam('rieng', nhip=list(nhip), bpm=bpm or 100, lap=den is not None or lan is not None, so_do=s.so_do(), **bo))

    def cam_xuc(s, t, ten, trong=.3, _xe=False):
        """Nét mặt: tên, hoặc trộn {'vui': .6, 'ngac_nhien': .4}, hoặc từng phần {'may_T': 1, 'mi_P': 1}."""
        net_mat.mat_cua(ten); s.mat_doi.append((_so(t, 'thời điểm'), ten if isinstance(ten, str) else 'tron')); s.nm = getattr(s, 'nm', [])+[(_so(t, 'thời điểm'), ten, trong)]; s._kq = None

    # ── chỗ đứng
    def _toa(s, q, n):
        P, h = s.p.duong(min(max(q, 0.), s.p.dai)); return P+Vector((math.cos(h), math.sin(h), 0))*n, h
    def _doi_goc(s):
        """Nhào lộn, nhảy xa, vồ, sút bóng... đưa cả thân lẫn hai chân tới chỗ khác: độ dời đó chuyển dần vào gốc vị trí trong lúc thân đang đi, để xong động tác thì
        đứng lại ngay chỗ vừa tới, mọi lệnh sau tính từ chỗ mới. -> [dict(l: lớp, a, b: giây bắt đầu và giây tới nơi, sn: đã dời (dọc, ngang) theo khung, bu: dời ngoài đời theo khung)]"""
        ung = [(l, D) for l in sorted(s.lenh, key=lambda l: l.t0) if (D := _do_doi(s.X, l)) is not None]
        if not ung: return []
        khoa = s._khoa_cho()
        if getattr(s, '_doi', (None,))[0] == khoa: return s._doi[1]
        n = round((s.p.giay+s.p._dau_duoi/F_)*F_)+3; T = (np.arange(n)-1)/F_; ra = []
        for l, (D, kenh) in ung:
            chan = min([q.t0 for q in s.lenh if q is not l and q.t0 >= l.t0 and not q.chi and 'hong' in q.dt.duong and (q.t0 > l.t0 or s.lenh.index(q) > s.lenh.index(l))], default=1e9)      # động tác khác chen vào giữa chừng thì chỉ dời tới đó
            if chan <= l.t0 or any(a < l.t1 and b > l.t0 for a, b, *_ in s.ke) or any(r.t0 < l.t1 and r.t3 > l.t0 for r in s.chuyen_xe): continue
            x = np.minimum(np.clip(T, l.t0, l.t1), chan); v = l.dt.lay(kenh[0], l.nhip(x))[:, :2] if len(kenh) == 1 else np.mean([l.dt.lay(k, l.nhip(x))[:, :2]*(s.X.chi[k].ben, 1) for k in kenh], 0)
            m = np.maximum.accumulate(np.clip(v@D/max(float(l.dt.lay(kenh[0], l.nhip(A([l.t1])))[0, :2]@D) if len(kenh) == 1 else float(D@D), 1e-6), 0, 1)); m = np.where(T < l.t0, 0, m); k = np.flatnonzero(np.diff(m) > 0)
            if not len(k) or m[-1] < .05: continue
            a, b = float(T[k[0]]), float(T[k[-1]+1]); di = s._xep_di(ra)
            if any(d['t'] <= a+.02 and d['den'] > a+.15 for d in di) or any(a < d['t'] < b and ('chuyen' in d or d['den'] and d['den']-b < .5*(d['den']-d['t'])) for d in [*s.di_, *LX.doan(s)]): continue      # đang chạy mà nhảy thì bước chạy đã lo chỗ tới
            _, h, hr = s._cho_dung(T, ra); g = h-hr; dm = np.diff(m, prepend=0)*s.L; sn = np.cumsum(np.stack([(np.cos(g)*D[1]-np.sin(g)*D[0])*dm, (np.sin(g)*D[1]+np.cos(g)*D[0])*dm], 1), 0)
            o = A(s._cuoi_duong(a, ra)); P0 = A(tuple(s._toa(*o)[0]))[:2]; nho = {}; bu = np.zeros((n, 2))
            for i in range(k[0], n):
                q = tuple(sn[i])
                if q not in nho: nho[q] = A(tuple(s._toa(*(o+sn[i]))[0]))[:2]-P0
                bu[i] = nho[q]
            ra.append(dict(l=l, a=a, b=b, sn=sn, bu=bu))
        s._doi = khoa, ra; return ra
    def _bu_lop(s, l, doi, h):
        """Phần đã chuyển vào gốc vị trí thì trừ khỏi kênh hông và chân của lớp đó: thân và chân ngoài đời không nhích chút nào."""
        for d in doi:
            if d['l'] is not l: continue
            q = nhan(quanh(LEN, -h), np.c_[d['bu'][:len(h)], np.zeros(len(h))])/s.L; ra = {'hong': np.stack([q[:, 0], -q[:, 1], 0*h], 1)}
            for c in s.X.chi.values():
                if c.loai == 'chan' and not getattr(s.X, 'chan_them', ()): ra[('chan_' if c.ten.startswith('chan') else 'truoc_')+c.ten[-1]] = np.stack([c.ben*q[:, 0], -q[:, 1], 0*h], 1)
            return ra
    def _cuoi_duong(s, t=1e9, doi=None):
        """(mét dọc, mét ngang) chỗ đứng sau mọi quãng đi, mọi động tác đưa thân đi xa bắt đầu trước giây t."""
        doi = s._doi_goc() if doi is None else doi; ds = [d for d in s._xep_di(doi) if d['t'] < t]; o = ds[-1]['b'] if ds else (s.s0, s.lan)
        for d in doi:
            if d['a'] < t and (not ds or d['a'] >= ds[-1]['t']): o = (o[0]+d['sn'][-1, 0], o[1]+d['sn'][-1, 1])
        return o
    def _dang_doi(s, t, j, ds):
        """Đã dời bao nhiêu mét (j: 0 dọc, 1 ngang) ở giây t, kể từ quãng đi gần nhất."""
        ra = 0.
        for d in s._doi_goc():
            if t >= d['a'] and not any(d['a'] < q['t'] <= t for q in ds): x = d['sn'][:, j]; ra += float(np.interp(t*F_+1, np.arange(len(x)), x))
        return ra
    def _xep_di(s, doi=None):
        """Các quãng đi nối nhau: [(t, den, từ, tới)] theo (mét dọc, mét ngang)."""
        o = (s.s0, s.lan); ra = []; ban = -1e9; doi = s._doi_goc() if doi is None else doi
        for d in sorted([*s.di_, *LX.doan(s), *(dict(t=d['a'], doi=d) for d in doi)], key=lambda d: d['t']):
            if 'doi' in d: q = d['doi']; o = (o[0]+q['sn'][-1, 0], o[1]+q['sn'][-1, 1]); ban = max(ban, q['b']); continue
            if 'chuyen' in d: q = d['chuyen'].cua(d['den'], d['chuyen'].lech); ra.append(dict(d, ma=0, dt=None, kieu='di', quay=False, a=o, b=q)); o = q; ban = d['den']; continue
            t = max(d['t'], ban); q = (o[0] if d['s'] is None else d['s'], o[1] if d['ngang'] is None else d['ngang']); vong = LX.DuongVong(o, d['qua'], q) if d.get('qua') else None; l = vong.dai if vong else math.hypot(q[0]-o[0], q[1]-o[1]); v = d['toc'] or (s._toc_dt(d['dt']) if d['dt'] else DANG_DI[d['kieu']]['chuan']*math.sqrt(s.L/.8)*.92*((s.t.r.get('nhanh') or 1.) if s.ghep else 1.)); dai = l/v+.35 if not d['den'] else max(d['den']-t, .2)
            ra.append(dict(d, ma=id(d), t=t, den=round(t+dai, 3), a=o, b=q, vong=vong)); o = q; ban = t+dai
        return ra

    def _goc_luc(s, t):
        """Hướng nhìn so với chiều đường ở giây t."""
        k = s._noi_cho(); i = min(max(int(t*F_)+1, 0), len(k[1])-1); return float(k[1][i])-s._toa(s.s0+s._s(t), 0)[1]
    def _toc_dt(s, dt): return max(math.hypot(*dt.di[:2])*s.L*dt.bpm/60/dt.nhip, .9 if s.t.r.get('goc_loai') == 'con_trung' and 'canh_T_2' in s.t.r['khop'] else 0)      # ong bướm bé mà bay nhanh
    def _cho_dung(s, T, doi=None):
        """(pos (n,3), hướng (n,), dáng đi) theo giây T. doi: mới biết các độ dời này thôi, chỉ hỏi hướng -> (pos, hướng, hướng của đường)."""
        hoi = doi is not None; roi_goc = s._doi_goc() if doi is None else doi; ds = s._xep_di(roi_goc); n = len(T); SN = np.tile(A((s.s0, s.lan), float), (n, 1)); kieu = np.full(n, 'di', object); hd = np.full(n, np.nan)
        for d in sorted([*ds, *(dict(t=d['a'], doi=d) for d in roi_goc)], key=lambda d: d['t']) if roi_goc else ds:
            if 'doi' in d: SN += d['doi']['sn']; continue      # SN bằng 0 trước giây a
            a, b = A(d['a'], float), A(d['b'], float); D = d['den']-d['t']; e = min(.28, D*.3); x = np.clip(T-d['t'], 0, D); v = 1/(D-e); u = np.where(x < e, v*x*x/(2*e), np.where(x > D-e, 1-v*(D-x)**2/(2*e), v*(x-e/2))); g = T >= d['t']; SN[g] = d['vong'].toi(u[g]) if d.get('vong') else a+(b-a)*u[g][:, None]; g2 = (T >= d['t']-.15) & (T <= d['den']+.2); kieu[T >= d['t']-.3] = 'di' if d['dt'] else d['kieu']
            if d['quay'] and d.get('vong'): g = (T >= d['t']-.30) & (T < d['den']); hd[g] = d['vong'].huong(u[g])
            elif d['quay'] and np.linalg.norm(b-a) > .05:
                g = math.atan2((b-a)[1], (b-a)[0])
                if d['kieu'] == 'bo_ngang': co = hd[~np.isnan(hd)]; cu_ = max([(q[0], q[1]) for q in s.quay_ if q[0] <= d['t'] and q[1] is not None], default=(0, s.huong0))[1] if not len(co) else co[-1]; g += math.copysign(math.pi/2, math.sin(cu_-g) or 1)      # cua đi ngang: giữ mặt gần hướng đang nhìn
                hd[(T >= d['t']-.30) & (T < d['den'])] = g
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
        toc = em(muon, 6); h = hr+toc
        goc_ = pos[:, :2].copy()
        for v in sorted([*s.ke, *s.lui], key=lambda v: v[0]):      # đang làm chung với người khác: đi tới đúng chỗ rồi đứng theo đường của động tác chung
            if len(v) == 2: pos[:, :2] += muot((T-v[0])/.8)[:, None]*v[1]; continue      # xong việc trước thì lùi ra, việc sau tính từ chỗ đã lùi
            t0, t1, X_, H_, tt, vong = v; i0, i1 = np.searchsorted(T, t0), min(np.searchsorted(T, t1), n-1)
            if i0 >= n: continue
            di_ = _loi_vong(pos[i0, :2], X_[0], *vong['tranh']); can_ = s._giay_toi(di_[1]); tron_ = None; dia = []
            for lan in range(7):      # đi thẳng tới mà vướng người thứ ba, đồ vật thì tìm lối khác, lối dài hơn thì đi sớm hơn
                san = not vong['ban'] and t0 < .9*can_      # san: chưa bận gì mà không đủ giờ đi tới, mở phim đã ở gần hoặc đứng sẵn tại chỗ
                a = 0 if san else min(max(0, i0-int(can_*F_)), i0); doi = pos[a:i0, :2].copy(); q = np.linspace(0, 1, i0-a) if i0 > a else np.zeros(0)
                if i0 > a: di_ = tron_ or _loi_vong(doi[0], X_[0], *vong['tranh'])
                xa = di_[1]; f0 = max(0., 1-t0/(.9*can_)) if san else 0.
                if i0 <= a or xa < .25 or san and t0 < 1. or vong['voi'] is None: break
                if lan == 0: vat_ = s._vat_can(vong, max(0., t0-2.2*can_-1), t0)
                if not vat_ or lan == 6: break
                u = f0+(1-f0)*muot((np.arange(a, i0)-a)/max(i0-a, 1)); P_ = np.stack([np.interp(u*xa, di_[2], di_[0][:, j]) for j in (0, 1)], 1)+(doi-doi[0])*(1-u)[:, None]; moi = [x for v_ in vat_ for x in _cham_dau(P_, T[a:i0], v_)]
                if not moi: break
                dia += [x for x in moi if not any(np.allclose(x[0], y[0], atol=.01) for y in dia)]; L = _loi_tranh(doi[0], X_[0], dia, *vong['tranh'])
                if L is None or L[1] > 2*di_[1]+4: break
                tron_ = L; can_ = s._giay_toi(L[1])
            vong['tu'] = max(0., float(T[a])); vong['dung'] = vong['tu'] if xa > .25 else t0-.15; vong['can'] = can_
            if san and (t0 < 1. or xa < .25):
                pos[:i0, :2] = X_[0]; h[:i0] = H_[0]; c_, r_, *g_ = vong['tranh']
                if t0 >= .3 and g_ and g_[0] is not None: pos[:i0, :2] += .9*r_*A((math.cos(g_[0]), math.sin(g_[0])))*(1-muot((T[:i0]-t0+.5)/.5))[:, None]      # sắp được cõng: đứng sau lưng rồi mới lên
            elif i0 > a:
                u = muot((np.arange(a, i0)-a)/max(i0-a, 1)); u = f0+(1-f0)*u; P_ = np.stack([np.interp(u*xa, di_[2], di_[0][:, j]) for j in (0, 1)], 1); pos[a:i0, :2] = P_+(doi-doi[0])*(1-u)[:, None]
                if xa > .25:
                    d_ = np.stack([np.interp(np.minimum(u*xa+.06, xa), di_[2], di_[0][:, j])-np.interp(np.minimum(u*xa+.06, xa)-.12, di_[2], di_[0][:, j]) for j in (0, 1)], 1); hg = np.unwrap(np.arctan2(d_[:, 0], -d_[:, 1])); hg = hg+2*math.pi*round((h[a]-hg[0])/(2*math.pi)); hc = hg[-1]+math.remainder(H_[0]-hg[-1], 2*math.pi)
                    if san: h[a] = hg[0]
                    ve = min(.5, max(.25, .5*F_/(i0-a)))      # quay về phía nhau trong nửa giây cuối
                    h[a:i0] = (h[a]*(1-muot(q/.2))+hg*muot(q/.2))*(1-muot((q-1+ve)/ve))+hc*muot((q-1+ve)/ve)
                else: h[a:i0] = h[a]+math.remainder(H_[0]-h[a], 2*math.pi)*muot(q)
            cuoi = h[i0-1] if i0 else h[0]; g = np.unwrap(H_); g = g+2*math.pi*round((cuoi-g[0])/(2*math.pi)); k = T[i0:i1+1]; pos[i0:i1+1, :2] = np.stack([np.interp(k, tt, X_[:, j]) for j in (0, 1)], 1); h[i0:i1+1] = np.interp(k, tt, g); d_ = pos[i1, :2]-(pos[i1+1, :2] if i1+1 < n else pos[i1, :2]); pos[i1+1:, :2] += d_
            if i1+1 < n: h[i1+1:] += h[i1]-h[i1+1]
        if hoi: return pos, h, hr
        dung = pos
        roi = np.linalg.norm(dung[:, :2]-goc_, axis=1) > .02      # bước tới ôm, bắt tay người khác: đo đất ở chỗ đang đứng thật
        if s.p._bc not in ('phong',) and (abs(SN[:, 1]).max() > 2.6 or roi.any()): pos[:, 2] = s._mat_dat(dung, SN, roi)
        s._ra_le = (abs(SN[:, 1]) >= 2.6) | roi; s._dang_bay = np.max([0*T, *(muot((T-d['a']+.25)/.2)*(1-muot((T-(d['b'] if s._nhieu_chan() else min([q['t'] for q in ds if q['t'] >= d['b']-.01], default=1e9))-.1)/.25)) for d in roi_goc)], 0)      # hai chân: đạp đúng đất dưới từng bàn chân tới khi bước đi tiếp
        if s.chuyen_xe: LX.dat_cho(s, T, pos, h)      # sau khi đo đất, kẻo người ngồi trên xe bị kéo xuống đường
        s._doc_da = 0*T
        if s.tren: pos, s._doc_da = TN.mat_da(s, pos, h, T)      # đang ở trên mình con khác
        return pos, h, kieu
    def _giay_toi(s, xa): return max(.35, xa/(DANG_DI['di']['chuan']*math.sqrt(s.L/.8)*.85)+.3)      # đi bộ tới chỗ làm chung mất bao lâu

    def _tho(s, t):
        """Chỗ đứng gần đúng ở giây t, không cần giải cả đường đi: đủ để người khác tránh."""
        P = A(s._toa(s.s0+s._s(t), s._lan(t))[0])[:2]
        for t0, t1, X_, _, tt, v in sorted(s.ke, key=lambda v: v[0]):
            if t >= t0: P = A([np.interp(t, tt, X_[:, j]) for j in (0, 1)])
            elif t > t0-v['lau']: P = P+(X_[0]-P)*muot((t-t0+v['lau'])/v['lau'])
        return P
    def _vat_can(s, vong, ta, tb):
        """Người khác, con vật, xe, đồ vật có thể chắn lối trong khoảng giây ta..tb: [(các giây, các chỗ (k, m, 2) của m đĩa tròn phủ kín nó, bán kính)]."""
        global _DANG_TRANH
        if _DANG_TRANH: return []
        _DANG_TRANH = True; ra = []; G = np.arange(ta, tb+.25, .25); z = A(s._toa(s.s0, s.lan)[0])[2]
        try:
            for m in s.p.nv:
                if m is s or m is vong['voi']: continue
                nguoi_ = getattr(m, 'la_nguoi', False)
                if nguoi_ and m.X.kieu == 'hai_chan': ra.append((G, A([[m._tho(t)] for t in G]), _vai(s)+_vai(m))); continue
                if (b := _hop_dat(m)) is None: continue
                if nguoi_: C = A([m._tho(t) for t in G]); d = C[-1]-C[0]; H = np.full(len(G), math.atan2(d[0], -d[1]) if np.linalg.norm(d) > .3 else m._toa(m.s0, m.lan)[1]+m.huong0)
                else: V = [m._vi_tri(t)[:2] for t in G]; C = A([tuple(v[0])[:2] for v in V]); H = A([v[1] for v in V])
                D, k = _dia_phu(b[0][:2], b[1][:2]); ra.append((G, np.stack([C+np.stack([d[0]*np.cos(H)-d[1]*np.sin(H), d[0]*np.sin(H)+d[1]*np.cos(H)], 1) for d in D], 1), k+_vai(s)))
            for w in s.p.kho_tn.vat:
                if w['cha']: continue
                if '_chan_loi' not in w:
                    o = w['o']; V = np.empty(len(o.data.vertices)*3, 'f'); o.data.vertices.foreach_get('co', V); M = np.array(o.matrix_basis); V = V.reshape(-1, 3).astype(float); Z = V[:, 2]*M[2, 2]; g = (Z > Z.min()+.12) & (Z < Z.min()+1.9); w['_chan_loi'] = None
                    if g.any() and Z.min()+M[2, 3] < z+1.6: c = np.linalg.norm(M[:3, 0]); D, k = _dia_phu(V[g].min(0)[:2], V[g].max(0)[:2]); w['_chan_loi'] = D@M[:2, :2].T+M[:2, 3], k*c
                if w['_chan_loi']: D, k = w['_chan_loi']; ra.append((G, np.broadcast_to(D, (len(G), *D.shape)), k+_vai(s)))
        finally: _DANG_TRANH = False
        return ra
    def _soi_chung(s):
        """Nhắc người viết cảnh về việc làm chung: app dời chỗ đứng đã ghi; lối đi tới có người, đồ vật chắn; đang ngồi mà được ôm, bắt tay."""
        import tuong_tac as TT
        for j, (t0, t1, X_, _, _, v) in enumerate(s.ke):
            if v.get('voi') is None: continue
            viec = TT.TUONG_TAC[v['ten']][0].lower(); a = v['voi']; s._vi_tri(0.); tu = v.get('tu', t0)
            if not v['ban']:      # a. mở phim không ở chỗ đã ghi
                c0 = A(s._toa(s.s0, s.lan)[0])[:2]; c1 = A(s._vi_tri(0.)[0])[:2]; l = float(np.linalg.norm(c1-c0))
                if l > .5:
                    q = np.arange(max(0., s.s0-l-2), min(s.p.dai, s.s0+l+2), .05); P = [s._toa(x, 0.) for x in q]; i = int(np.argmin([abs((c1-A(o)[:2])@A((-math.sin(h), math.cos(h)))) + .01*np.linalg.norm(c1-A(o)[:2]) for o, h in P])); o, h = P[i]; n = float((c1-A(o)[:2])@A((math.cos(h), math.sin(h))))
                    canh_bao(f"{s.ten} không kịp đi từ s={s.s0:g}, ngang={s.lan:g} tới {viec} với {a.ten} ở giây {t0:g}, nên app cho mở phim đứng ở s={q[i]:.1f}, ngang={n:.1f} (dời {l:.1f} m): đặt lại máy quay theo chỗ này, hoặc đặt tương tác từ giây {max(v['lau'], v.get('can', 0))+.1:.1f} trở đi để giữ chỗ đã ghi")
            T = np.arange(tu, t0+.01, 1/12) if t0-tu > .05 else A([t0]); L = A([A(s._vi_tri(t)[0]) for t in T]); chan_ = None      # b. lối đi
            for m in s.p.nv:
                if m is s or m is a or chan_: continue
                nguoi_ = getattr(m, 'la_nguoi', False) and m.X.kieu == 'hai_chan'; hop = None if nguoi_ else _hop_dat(m)
                if not nguoi_ and hop is None: continue
                for t, P in zip(T, L):
                    M, h = m._vi_tri(t)[:2]; d = P-A(M)
                    if abs(d[2]) > 1.5: continue
                    if nguoi_: cham = math.hypot(d[0], d[1]) < _vai(s)+_vai(m)
                    else: x, y = d[0]*math.cos(h)+d[1]*math.sin(h), -d[0]*math.sin(h)+d[1]*math.cos(h); cham = hop[0][0]-_vai(s) < x < hop[1][0]+_vai(s) and hop[0][1]-_vai(s) < y < hop[1][1]+_vai(s)
                    if cham: chan_ = m.ten, t; break
            for w in s.p.kho_tn.vat:
                if chan_ or w['cha']: continue
                V = s.p.kho_tn.diem(w)
                for t, P in zip(T, L):
                    d = V-P; d = d[(d[:, 2] > .15) & (d[:, 2] < s._cao)]
                    if len(d) and np.hypot(d[:, 0], d[:, 1]).min() < _vai(s): chan_ = w['ten'], t; break
            if chan_: canh_bao(f"{s.ten} {'đi' if t0-tu > .05 else 'đứng'} xuyên vào {chan_[0]} ở giây {chan_[1]:.1f} trên lối tới {viec} với {a.ten}: dời {chan_[0]} ra chỗ khác, hoặc đổi s, ngang, quay của {a.ten}, {s.ten}")
            for x in (s, a):      # c. đang ngồi, nằm
                if x._dang_ngoi(t0): canh_bao(f"{x.ten} đang ngồi hoặc nằm, không kịp đứng dậy trước lúc {viec} với {(a if x is s else s).ten} ở giây {t0:g}, sẽ bật dậy giữa chừng: cho việc đang ngồi xong (den=, xuống xe) sớm hơn, hoặc đặt tương tác muộn hơn")
    def _dang_ngoi(s, t):
        """Tới giây t (lúc bắt đầu làm chung) mà người vẫn còn ngồi, quỳ, nằm, app không cho đứng dậy kịp."""
        return any(r.t0 < t and r.t3 > t for r in s.chuyen_xe) or any(k[0] < t-.01 and k[1] > t+.01 for k in s.ke) or any(abs(k[0]-t) < .01 and k[5].get('kip') is False for k in s.ke)
    def _dung_truoc(s, ra, ca, cao):
        """Đang ngồi, quỳ, nằm mà tới giờ làm chung: cắt ngắn động tác ngồi để kịp đứng thẳng dậy rồi mới bước tới, mới ôm."""
        co_do = [q['t'] for q in getattr(s, 'viec_dt', None) or ()]
        for t0, _, _, _, _, v in s.ke:
            if not v.get('hai') or 'dung' not in v: continue
            v['kip'] = True; het = v['dung']
            for l in ra:
                if not ca(l) or l.t0 >= t0-.25 or l.to != 1: continue
                giu = getattr(l, 'tu_het', False) and getattr(l.dt, 'giu_cuoi', False); cuoi = min([q.t0 for q in ra if q is not l and ca(q) and q.t0 > l.t0], default=1e9)
                if cuoi < t0-.25 or not giu and l.t1+.65*l.ra <= het+.05 or (z := cao(l, max(l.t0, min(l.t1, het)))) > -.2: continue
                r_ = min(1.2, .6-z, max(.5, het-l.t0-.7)); t1 = het-.65*r_
                if t1-.35*r_ < l.t0+.55 or any(abs(x-l.t0) < .01 for x in co_do): v['kip'] = False; continue      # vừa ngồi xuống, hoặc đang ngồi với đồ vật (câu cá, vẽ): không cắt được
                l.t1, l.ra, l.tu_het, l.da_dung = t1, r_, False, True

    def _mat_dat(s, pos, SN, roi):
        """Độ cao mặt đất dưới chân khi ra khỏi lòng đường (vỉa hè, bãi cỏ)."""
        from may_quay import can
        c = can(s.p); ra = pos[:, 2].copy(); nho = {}
        if c is None: return ra
        c.quanh(pos)
        for i, (q, g) in enumerate(SN):
            if abs(g) < 2.6 and not roi[i]: continue
            k = (round(pos[i, 0]*8), round(pos[i, 1]*8))
            if k not in nho: z = c.cao_dat(pos[i, 0], pos[i, 1], ra[i]+1.2); nho[k] = z if z > min(ra[i]-3, ra[i] if c.bien is None else c.bien-1.3) else ra[i]
            ra[i] = nho[k]
        ra = em(ra, 2)
        if c.bien is not None:      # chèo thuyền trên biển: cả người cả thuyền nổi
            T = (np.arange(len(ra))-1)/F_
            for v in getattr(s, 'viec_dt', None) or ():
                if v['ten'] == 'chèo thuyền': ra = ra+np.maximum(c.bien+.03-ra, 0)*muot((T-v['t']+.15)/.4)*(1-muot((T-v['den']-.0)/.4))
        return ra

    def _nhieu_chan(s): return bool(s.X.kieu == 'bon_chan' or getattr(s.X, 'chan_them', ()) or s.ghep and s.t.r.get('chan_phu'))
    def _cao_chan(s, pos):
        """Con nhiều chân xoè rộng đứng bắc qua bó vỉa, sườn cỏ: mỗi chân đạp lên đất ngay dưới nó. Trả về hàm(chỗ bàn chân (T,3)) -> đất ở đó cao hơn đất dưới thân bao nhiêu (T,)."""
        from may_quay import can
        X = s.X; n = len(pos); ra = s._ra_le[:n]; c = None; nhieu = s._nhieu_chan(); bay = s._dang_bay[:n]      # hai chân thì chỉ lúc nhào, nhảy qua mép vỉa hè mới cần
        if not nhieu: ra = ra & (bay > 0)
        if s.p._bc != 'phong' and not s.chuyen_xe and ra.any(): c = can(s.p)
        if c is None: return lambda P: np.zeros(n)
        L = X.L*s.co; nho = {}; c.quanh(pos)
        def dat_o(x, y, z):
            k = (round(x*50), round(y*50))
            if k not in nho: nho[k] = max(c.cao_dat(x+a, y+b, z+1.2) for a, b in ((0, 0), (.015, 0), (-.015, 0), (0, .015), (0, -.015)))
            return nho[k]
        def do(P):
            g = pos[:, 2].copy()
            for i in np.flatnonzero(ra): z = dat_o(P[i, 0], P[i, 1], pos[i, 2]); g[i] = z if abs(z-pos[i, 2]) < 1 else pos[i, 2]
            d = np.clip(em_tran(g, 2)-pos[:, 2], -.2*L, .5*L); return d if not bay.any() else np.clip(em_tran(g, 2)-pos[:, 2], -.3, .3)*bay+d*(1-bay)*nhieu
        return do

    def _s(s, t):
        q = s._xep_di(); v = s.s0
        for d in q:
            if t >= d['t']: k = min(1, (t-d['t'])/max(d['den']-d['t'], .01)); v = float(d['vong'].toi(k)[0]) if d.get('vong') else d['a'][0]+(d['b'][0]-d['a'][0])*k
        return v-s.s0+s._dang_doi(t, 0, q)
    def _lan(s, t):
        v = s.lan; q = s._xep_di()
        for d in q:
            if t >= d['t']: k = min(1, (t-d['t'])/max(d['den']-d['t'], .01)); v = float(d['vong'].toi(k)[1]) if d.get('vong') else d['a'][1]+(d['b'][1]-d['a'][1])*k
        return v+s._dang_doi(t, 1, q)

    def _dung_san(s):
        n = round((s.p.giay+s.p._dau_duoi/F_)*F_)+3
        if s._kq is None or len(s._kq['T']) != n: s._kq = s._giai(n)
        return s._kq
    def _vi_tri(s, t):
        k = s._noi_cho(); i = min(max(t*F_+1, 0), len(k[0])-1); a = int(i); b = min(a+1, len(k[0])-1); u = i-a; P = k[0] if not s.chuyen_xe else k[0]+s._ha; return Vector(P[a]*(1-u)+P[b]*u), float(k[1][a]*(1-u)+k[1][b]*u), 0., s._s(t)
    def _khoa_cho(s): return (len(s.di_), len(s.quay_), len(s.ke), len(s.lui), str([(d['t'], d['s'], d['ngang'], d['kieu'], d['toc'], d['den'], d.get('qua')) for d in s.di_]), LX.khoa(s), tuple((id(l), l.t0, l.t1, l.bpm, l.to) for l in s.lenh) if any(_do_doi(s.X, l) is not None for l in s.lenh) else 0, s.p.giay, s.p._dau_duoi, [(m.s0, m.lan, len(getattr(m, 'di_', ())), len(m.ke) if isinstance(getattr(m, 'ke', None), list) else 0) for m in s.p.nv]+[len(s.p.kho_tn.vat)] if s.ke else 0)      # _dau_duoi: khung hòa với đoạn sau, viết xong đoạn mới biết
    def _noi_cho(s):
        khoa = s._khoa_cho()
        if getattr(s, '_cho', (None,))[0] != khoa: s._cho = khoa, s._cho_dung((np.arange(round((s.p.giay+s.p._dau_duoi/F_)*F_)+3)-1)/F_)
        return s._cho[1]

    def _ngoi_dung(s, di_lop, T):
        """Động tác hết lúc đang ngồi, quỳ, nằm: đứng lên, hạ xuống từ từ chứ không bật dậy. Động tác bắt từ video thì ngồi nguyên tới việc kế tiếp. -> (các lớp, chỗ nào đang ngồi chờ, các quãng đứng lên)."""
        ra = [copy.copy(l) for l in s.lenh]; tho = np.zeros(len(T)); quang = []; di = [d['t'] for d in s._xep_di()]; cao = lambda l, t: float(l.dt.lay('hong', A([l.nhip(A([t]))[0]]), None)[0, 2])
        ca = lambda l: 'hong' in l.dt.duong and not l.chi and any(k.startswith('chan') for k in l.dt.duong)
        s._dung_truoc(ra, ca, cao)
        for l in ra:
            if getattr(l, 'da_dung', False): quang.append((l.t1-.35*l.ra, l.t1+.65*l.ra)); continue
            if not ca(l) or getattr(l.dt, 'lap', False) or l.to != 1: continue
            if l.t0 <= .05 and getattr(l.dt, 'giu_cuoi', False) and cao(l, l.t0) < -.2:      # phim mở ra là đã ngồi, nằm sẵn, không trượt từ dáng đứng vào
                l.pha = lambda t, g=copy.copy(l): g.nhip(np.maximum(t, g.t0)); l.t0 -= 2
            if l.t0 > .3 and l.vao <= .5 and (z := cao(l, l.t0)) < -.2: l.vao = min(1.1, .5-z, max(.35, (l.t1-l.t0)*.4))
            z = cao(l, l.t1)
            if z > -.2: continue
            len_ = min(2.3, .6-z+1.6*max(0., -z-.7)); ke = min([t for t in [*di, *(q.t0 for q in ra if q is not l and ca(q))] if t >= l.t1-l.ra-.15], default=None)
            if getattr(l, 'tu_het', False) and getattr(l.dt, 'giu_cuoi', False):
                xong = l.t1; l.t1 = 1e4 if ke is None else max(l.t1, ke+.45*len_-min(max(ke-xong, 0.), .45*len_));      # còn thì giờ thì đứng dậy trước rồi mới làm việc sau
                tho = np.maximum(tho, muot((T-xong)/.6)*(1-muot((T-l.t1+len_)/.4)))
            l.ra = max(l.ra, min(len_, max(.4, (l.t1-l.t0)*.5))); quang.append((l.t1-.35*l.ra, l.t1+.65*l.ra))
            for q in ra:
                if ke is not None and q.t0 == ke and ca(q): q.vao = max(q.vao, .8*len_); quang[-1] = (ke-.6*q.vao, ke+.4*q.vao)
        return ra, tho, quang

    def _than_nguoi(s): return not s.ghep or (s.t.r.get('so_do') or {}).get('kieu') == 'nguoi'
    def _mau_da(s):
        """Khoảng năm trăm điểm da (thú, robot: hai nghìn) kèm bốn xương nặng nhất, để biết thân đang cao thấp ra sao. Vải váy không tính: váy quét đất thì người vẫn phải ngồi sát sàn.
        Đuôi, vòi, khăn choàng, cánh cũng không tính: chúng tự nằm dạt trên đất, không đội cả thân lên."""
        if getattr(s, '_mau_d', None) is None:
            D, J, W = [], [], []; day = 500 if s._than_nguoi() else 2000; bo = ('vay_',) if s._than_nguoi() else ('vay_', 'phu_vay', 'phu_chan', 'canh', *RU) if s.X.kieu == 'hai_chan' else ('vay_', *RU)
            for o in s.luoi:
                g = [s.X.so(v.name) for v in o.vertex_groups]; n = len(o.data.vertices)
                chon = range(0, n, max(1, n*len(s.luoi)//day))
                if not s._than_nguoi(): h_ = A([(x, y, z) for x in (-1, -.5, 0, .5, 1) for y in (-1, -.5, 0, .5, 1) for z in (-1, -.5, 0, .5, 1)]); chon = sorted({*chon, *(int(k) for k in np.argmax(nv_ghep._dinh(o, np.eye(4))@h_.T, 0))})      # góc nhọn của hộp, sách ít đỉnh: không được sót
                for i in chon:
                    v = o.data.vertices[i]; q = sorted(((x.weight, g[x.group]) for x in v.groups), reverse=True)[:4]
                    if q and not (any(s.X.ten[j].startswith(bo) for _, j in q) if s._than_nguoi() else s.X.ten[q[0][1]].startswith(bo) or sum(w for w, j in q if s.X.ten[j].startswith(RU)) > .15): q += [(0., q[0][1])]*(4-len(q)); D.append((*v.co, 1.)); W.append([x for x, _ in q]); J.append([x for _, x in q])
            if s.X.kieu == 'hai_chan' and not s._than_nguoi():      # đầu hộp, mũ kính, vỏ ngực, vỏ tay chân robot là khối cứng gắn vào khớp, không nằm trong da: cũng phải nằm trên đất
                for o, k in s.t.cung:
                    if o.type != 'MESH' or '_c_' not in o.name or k not in s.X.ten or k.startswith(('phu_', *bo)): continue
                    V = nv_ghep._dinh(o); lo, hi = V.min(0), V.max(0)
                    if k == 'dau' and not ((lo < s.X.tam_dau) & (s.X.tam_dau < hi)).all(): continue      # sừng, mào, nơ: không phải cái đầu
                    for i in {*range(0, len(V), max(1, len(V)//40)), *(int(i) for i in np.argmax(V@h_.T, 0))}: D.append((*V[i], 1.)); W.append([1., 0., 0., 0.]); J.append([s.X.so(k)]*4)
            W = A(W, float).reshape(-1, 4); s._mau_d = A(D, float).reshape(-1, 4), A(J, int).reshape(-1, 4), W/np.maximum(W.sum(1, keepdims=True), 1e-9)
        return s._mau_d
    def _ap(s):
        """Lúc nào động tác bảo thân nằm, ngồi bệt trên đất (0 tới 1), mỗi khung."""
        ra = np.zeros(len(s._T))
        for l in (*s.lenh, *s._di_lop):
            d = getattr(l.dt, 'dt', None); d = d if isinstance(d, dict) else {}
            if 'ap' in d and not l.chi: x = l.nhip(s._T); x = np.mod(x, l.dt.nhip) if l.dt.lap else np.clip(x, 0, l.dt.nhip); ra = np.maximum(ra, l.nang(s._T)*np.interp(x, [m[0] for m in d['moc']], d['ap']))
        return ra
    def _ap_san(s, K, dat, pos, bay, dung_len=()):
        s._ap_mot(K, dat, pos, bay, dung_len)
        if s._w_ap.any(): s._ap_mot(K, dat, pos, bay, dung_len)      # hạ xong thì đùi xoay khác đi: đo lại lần nữa
    def _ap_mot(s, K, dat, pos, bay, dung_len):
        """Nằm, ngồi bệt, lăn: cả người hạ cho chạm sàn, hoặc nhấc cho khỏi chìm. Đứng thì bàn chân đã lo."""
        X = s.X; thap = K['hong'][:, 2] < -.42; nguoi_ = s._than_nguoi(); s._w_ap = ap = np.zeros(len(thap))
        if not nguoi_ and X.kieu == 'hai_chan': ap = s._ap(); thap = thap | (ap > .5)
        for r in s.chuyen_xe: k = LX.khung(s, r, s._T+.3) | LX.khung(s, r, s._T-.3); thap = thap & ~k; ap = ap*~k      # đang trên xe thì ghế lo
        if X.kieu != 'hai_chan' or not s.ghep or not thap.any() or not s.luoi: return
        i = np.flatnonzero(em(thap*1., 6) > 1e-3); q = {k: (v[0][i], v[1][i], v[2][i]) for k, v in dat.items()}; R = giai(X, {k: v[i] for k, v in K.items()}, len(i), {}, q); s._vay_thu(R); M = R.ma_tran()[:, :, 2]; D, J, W = s._mau_da(); z = np.full(len(i), np.inf); z2 = z.copy()
        if not nguoi_:      # thú, robot nằm hay ngồi bệt: thân, đầu phải chạm đất; tay thì nhấc riêng (_tay_dat), ngồi thì bàn chân đã có chỗ đặt
            s._w_ap = ap; ten = [X.ten[k] for k in J[:, 0]]; tay = A([k.startswith(('vai', 'khuyu', 'co_tay', 'ban_tay', 'ngon', 'phu_vai2', 'phu_khuyu2', 'phu_tay2')) for k in ten])*1.; chan = A([k.startswith(('goi', 'co_chan', 'mui')) for k in ten])*1.; w_ = muot(ap[i]*1.25); dung = np.clip((R.G[:, X.vai_tro['hong'], 2, 2]-.55)/.25, 0, 1); cong = tay*9.+(dung*9+.04*s._cao/s.co)[:, None]*chan
        for a in range(0, len(D), 128):
            v_ = np.einsum('tvkj,vk,vj->tv', M[:, J[a:a+128]], W[a:a+128], D[a:a+128]); z = np.minimum(z, v_.min(1))
            if not nguoi_: z2 = np.minimum(z2, (v_+cong[:, a:a+128]).min(1))
        if not nguoi_: z = z*(1-w_)+z2*w_
        toi = .3*X.L if nguoi_ else .3*X.L*(1-w_)+max(.3*X.L, .45*s._cao/s.co)*w_      # thú chân ngắn mình to nằm, ngồi bệt: phải dời xa hơn mới tới sàn; ngồi ghế thì không
        if not nguoi_ and (d_ := X.chuoi.get('duoi')):      # gốc đuôi to (khủng long) là khối thịt, cũng đỡ thân: lún quá vài phần trăm chiều cao thì nâng lên
            r_ = [r for x, r in s._day_xuong(tuple(d_))[0][2] if x < .6*s._day_xuong(tuple(d_))[0][1]]
            if r_: z = np.minimum(z, (R.P[:, d_[0], 2]-max(r_)+.045*s._cao/s.co)*w_+z*(1-w_))
        c = np.zeros(len(thap)); c[i] = np.clip(np.where(abs(z) > (.01 if nguoi_ else .002), -z, 0)*(bay[i] < .01), -toi, toi); c = em(c, 2)*np.clip(em(thap*1., 5)*1.6, 0, 1)
        for a, b in dung_len: w = np.clip(em(((s._T > a+.1) & (s._T < b+.3))*1., 4), 0, 1); c = c*(1-w)+em(np.max([np.roll(np.pad(c, 9, 'edge'), j)[9:-9] for j in range(-1, 2)], 0), 3)*w      # đang đứng lên: nâng sớm, hạ muộn, không hất hông mà cũng không lún sàn
        K['hong'] = K['hong']+np.stack([0*c, 0*c, c/X.L], 1)
        for k, v in dat.items(): v[0][:, 2] = np.maximum(v[0][:, 2]+c, 0)

    # ── giải cả phim
    def _giai(s, n):
        X, L, co = s.X, s.L, s.co; T = s._T = (np.arange(n)-1)/F_; dt = 1/F_; pos, h, kieu = s._noi_cho(); pos, h, kieu = pos[:n], h[:n], kieu[:n]; Z = quanh(LEN, h); tay = {}
        if s.tren:
            if not s._bu_tren: pos = pos.copy()
            elif 'than' in s._bu_tren: pos = pos+s._bu_tren['than'][:, None]*A((0, 0, 1.))
        doi = s._doi_goc(); rieng = [(max(0, int(np.flatnonzero(d['sn'].any(1))[0])-1), min(n-1, int(round(d['b']*F_))+2)) for d in doi]; bay_ = list(rieng); di_lop = []
        for d in s._xep_di():
            if 'chuyen' in d: rieng.append(tuple(np.flatnonzero(LX.khung(s, d['chuyen'], T))[[0, -1]]) if LX.khung(s, d['chuyen'], T).any() else (0, 0)); continue
            if not d['dt']: continue
            l = d['vong'].dai if d.get('vong') else math.dist(d['a'], d['b']); D = max(d['den']-d['t'], .01); e = min(.28, D*.3); vong = l/(math.hypot(*d['dt'].di[:2])*L)*d['dt'].nhip
            pha = lambda t, d=d, D=D, e=e, vong=vong: vong*(lambda x: np.where(x < e, x*x/(2*e)/(D-e), np.where(x > D-e, 1-(D-x)**2/(2*e)/(D-e), (x-e/2)/(D-e))))(np.clip(t-d['t'], 0, D)); di_lop.append(Lop(d['dt'], d['t'], d['den'], None, .25, .3, pha=pha)); rieng.append((int(np.clip(round((d['t']-.05)*F_)+1, 0, n-1)), int(np.clip(round((d['den']+.1)*F_)+1, 0, n-1))))
        s._di_lop = di_lop
        nen = Lop(thu_vien_dt.lay(s.mau_nen, X), -9, 1e4, 60, vao=.01); nen.nhip0 = (zlib.crc32(s.ma.encode()) % 100)/25; lenh, tho, dung_len = s._ngoi_dung(di_lop, T)
        for l, l0 in zip(lenh, s.lenh): l.bu = s._bu_lop(l0, doi, h) if doi else None
        cam_ = [_tay_cam(t_, lo_, -9, 1e4) for _, t_, lo_ in s.cam_do if lo_ == 'o']; lenh = [*cam_, *lenh]
        K, M, truot, can = tron_lop(X, [nen, *sorted([*lenh, *di_lop], key=lambda l: (l not in di_lop, getattr(l, 'uu', 0), l.t0))], T)
        for a, b in dung_len:      # đứng lên: từng chân một nhấc đặt về chỗ, không lết cả hai
            i, k = (int(np.clip(round(x*F_)+1, 0, n-1)) for x in (a, b))
            if X.kieu == 'hai_chan' and k-i >= 8 and (cao_ := float(K['hong'][k, 2]-K['hong'][i, 2])) > .15:      # lấy đà: gập người ra trước rồi mới duỗi chân, không dựng thẳng đơ
                u = np.linspace(0, 1, k-i+1); g = np.sin(math.pi*u**.75)**1.5*min(1., cao_/.5); K['hong_x'][i:k+1, 0] += 13*g; K['lung'][i:k+1, 0] += 12*g; K['dau'][i:k+1, 0] -= 10*g
            for j, q in enumerate(('chan_T', 'chan_P')):
                if q not in K or k-i < 8 or np.linalg.norm(K[q][k, :2]-K[q][i, :2]) < .04: continue
                u = np.clip((np.arange(k-i+1)/(k-i)-(.08+.42*j))/.42, 0, 1); K[q][i:k+1, :2] = K[q][i, :2]+(K[q][k, :2]-K[q][i, :2])*muot(u)[:, None]; K[q][i:k+1, 2] = np.maximum(K[q][i:k+1, 2], .09*np.sin(math.pi*u))
            if X.kieu == 'hai_chan' and k-i >= 8 and cao_ > .15 and 'chan_T' in K:      # hông lên tới đâu tuỳ chân đã thu về gần chưa, kể cả chân đang đưa; không thì chân vừa nhấc là hông bật lên, chạm lại thì bị kéo xuống
                z = K['hong'][:, 2].copy(); x = np.minimum(z, np.min([np.sqrt(np.maximum(1-(b*K[q][:, 0]-K['hong'][:, 0])**2-(K[q][:, 1]-K['hong'][:, 1])**2, .02))-1 for q, b in (('chan_T', BEN['T']), ('chan_P', BEN['P']))], 0)); v = .75/F_/(L*co)
                for t in range(i+1, n):
                    if t > k and z[t] <= z[t-1]+v: break
                    z[t] = min(x[t] if t <= k else z[t], z[t-1]+v)
                j = min(n, t+8); i0 = max(0, i-8); K['hong'][i:j, 2] = em(z[i0:j+8], 3)[i-i0:j-i0]
        K['lung'][:, 0] += 1.1*np.sin(T*1.75)*tho; K['dau'][:, 0] -= .8*np.sin(T*1.75-.3)*tho      # ngồi yên vẫn thở
        rieng += [(int(np.clip(round(a_*F_)+1, 0, n-1)), int(np.clip(round(b_*F_)+1, 0, n-1))) for a_, b_ in s.ganh]
        if s.tren: rieng += s._bay_tren; bay_ += s._bay_tren
        dm = 8; dem = lambda x: np.concatenate([np.repeat(x[:1], dm, 0), x]); dd = (LX.DuongDiXe if s.chuyen_xe else DuongDi)(X, np.r_[T[0]-np.arange(dm, 0, -1)/F_, T], dem(pos), dem(h), dem(kieu), co, [(a+dm, b+dm) for a, b in rieng], [(a+dm, b+dm) for a, b in bay_]); D, w = dd.than(); D = {k: v[dm:] for k, v in D.items()}; w = w[dm:]      # vài khung đứng yên trước đầu phim: đi ngay từ giây 0 vẫn cất bước đàng hoàng
        chiem = np.zeros(n)      # chiem: phần tay đã có động tác riêng thì không vung theo bước
        for l in [*cam_, *s.lenh]:
            if any(k.startswith('tay') for k in l.dt.duong) and not getattr(l.dt, 'canh_bay', None): chiem = np.maximum(chiem, l.nang(T))
        for k, v in D.items():
            if k.split('_')[0] in ('tay', 'long', 'ngon', 'gap', 'khuyu'): q = (w*(1-chiem))[:, None]; K[k] = K[k]*(1-q)+v*q
            else: K[k] = K[k]+v
        vo = [l for l in (*s.lenh, *di_lop) if getattr(l.dt, 'canh_bay', None)] if s.ghep and 'tay_T' in X.chi else []; doi = s.ghep and s.t.r.get('tay_dang')
        if doi or vo and s.t.r.get('goc_loai') == 'chim':      # bay: hai cánh đập quanh dọc thân; dơi lúc không bận gì thì cánh giang hé như áo choàng
            by = np.max([0*T, *(l.nang(T) for l in vo)], 0)[:, None]; do_ = np.max([0*T, *(l.nang(T)*l.dt.canh_bay for l in vo)], 0); q = (1-chiem)[:, None]*(1 if doi else by); f = .12+.85*do_*np.sin(T*2*math.pi*2.6); dap = np.stack([.93*np.cos(f), .93*np.sin(f), .10+0*f], 1)
            for b in 'TP':
                for k, v in (('tay_', (A((.74, .02, -.22))+np.stack([0*T, 0*T, .05*np.sin(T*2.4)], 1))*(1-by)+dap*by if doi else dap), ('long_', A((.1, 1., .1))*(1-by)+np.stack([-np.sin(f), np.cos(f), 0*f], 1)*by if doi else np.stack([-np.sin(f), np.cos(f), 0*f], 1)), ('khuyu_', 0.), ('ngon_', A((0., 0, 0, 0, 0, .3)))): K[k+b] = K[k+b]*(1-q)+v*q
        for (t0, ten, trong), sau in zip(getattr(s, 'nm', []), [*getattr(s, 'nm', [])[1:], (1e9, '', .3)]):
            q = muot((T-t0)/max(trong*1.5, .01))*(1-muot((T-sau[0])/max(sau[2]*1.5, .01)))
            for k, v in net_mat.mat_cua(ten)[1].items(): K[k] = K[k]+q[:, None]*A(v)*(.5 if X.kieu == 'bon_chan' else 1)
        if not any(c.loai == 'chan' for c in X.chi.values()):      # rắn, cá, sâu: đi bằng cách uốn mình, sóng chạy dọc thân theo quãng đường
            q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pos[:, :2], axis=0), axis=1))]; v = np.gradient(q)*F_; w_ = em(np.clip(v/(.25*L+.05), 0, 1), 3); ds = [i for t in X.chuoi if t.startswith('duoi') for i in X.chuoi[t]]; dai = max(.3, float(np.ptp(s._V[:, 1]))); f = q/(dai*.55)*2*math.pi; bi = (26. if s.ghep and s.t.loai == 'ran' else 12.)*(s.t.r.get('uon', 1.) if s.ghep else 1.)
            K['lung'] = K['lung']+np.stack([0*f, 0*f, bi*.45*np.sin(f+.9)*w_], 1); K['dau'] = K['dau']-np.stack([0*f, 0*f, bi*.35*np.sin(f+.9)*w_], 1)
            for j, i in enumerate(ds): k_ = '@'+X.ten[i]; K[k_] = K.get(k_, np.zeros((n, 3)))+np.stack([0*f, 0*f, bi*np.sin(f-.85*(j+1))*w_], 1)
        for k_, (do_, hz, ph_) in ((s.t.r.get('vo_canh') or {}) if s.ghep else {}).items(): f = 2*math.pi*(T*hz+ph_); K['@'+k_] = K.get('@'+k_, np.zeros((n, 3)))+np.stack([0*f, do_*np.sin(f), 0*f], 1)      # cánh chuồn chuồn vỗ suốt
        bam = LX.tron(s, T, K, M, tron_lop, nen, truot, can) if s.chuyen_xe else {}
        he = float(((s.t.r.get('he_so') or {}) if s.ghep else {}).get('dau', 1)); K['dau'] = K['dau']*he; K['giu_dau'] = K['giu_dau']*he      # mặt nằm trên thân (ly, sách...) thì đầu chỉ quay một phần
        for _, t, lo_ in s.cam_do: c_ = s._co_do(T, lo_)[:, None]; K['ngon_'+t] = K['ngon_'+t]*(1-c_)+A((.8, 1., 1., 1., 1., 0.))*c_; K.update({k: v*(1-c_) for k, v in K.items() if k[:6] == '@ngon_' and f'_{t}_' in k})      # nắm lấy đồ đang cầm
        if s.ghep: chan_phu.hop_dang(K, s.t.r)
        if s.ghep and s.t.r.get('chan_phu'): can = can*0      # sáu, tám chân thì không phải dồn người về chân trụ
        # bàn chân: bước đi và động tác cùng nằm trong một hệ, rồi giữ yên chỗ chạm đất
        buoc_ = {k: tuple(x[dm:] for x in v) for k, v in dd.giai().items()}; dat = {}; s.kiem = bao = {}; bay = K['bay'][:, 0]*L; cao_chan = s._cao_chan(pos)
        if s.tren: cao_chan = TN.cao_chan(s, pos, T, cao_chan); K['hong_x'] = K['hong_x']-np.stack([s._doc_da[:n]*(.85 if X.kieu == 'bon_chan' else 0), 0*T, 0*T], 1)
        for c in X.chi.values():
            if c.loai != 'chan': continue
            P, H, G, cham, cao = buoc_[c.ten]; t = c.ten[-1]; kc = 'chan_'+t if c.ten.startswith('chan') else 'truoc_'+t; kb = 'ban_'+t if c.ten.startswith('chan') else 'ban_truoc_'+t; o = K[kc]
            lech = nhan(quanh(LEN, H), np.stack([c.ben*o[:, 0], -o[:, 1], 0*o[:, 0]], 1))*L; W = P+lech; z = np.maximum(o[:, 2]*L, 0)+cao; W, them = giu_chan(W, z, L, dt, np.maximum(truot, np.clip(w*4, 0, 1)*(cao > 0)), bao); z = z+them; cham2 = np.clip(1-z/(.03*L), 0, 1)*cham; W[:, 2] = pos[:, 2]+z+cao_chan(W)+(s._bu_tren.get(c.ten, 0) if s.tren else 0)
            K[kb] = K[kb]+np.stack([G, 0*G], 1); q = nhan(T_(Z), W-pos)/co; q[:, 2] += bay/co; dat[c.ten] = (q, H-h, cham2*np.clip(1-bay/(.03*L), 0, 1))
        s._thang_bang(K, dat, can*(1-np.clip(w, 0, 1)), bay); s._ap_san(K, dat, pos, bay, dung_len)
        # giải, đặt tay vào mốc, đẩy tay khỏi thân
        R = giai(X, K, n, {}, dat); dich = dich_tay(X, R, M, K); day = {}; dung_ = {}; mic = s._mic(R, K, T)
        for l in s.lenh:      # động tác chung: cổ tay phải tới đúng điểm chạm
            for ten, V in getattr(l.dt, 'dich', {}).items():
                w_ = l.nang(T); x = l.nhip(T); dung_[ten] = np.stack([np.interp(x, l.dt.b, V[:, j]) for j in range(3)], 1), w_
        dung_.update(bam)
        for lan in range(4):
            q = {k: (v[0]+day.get(k, 0), v[1], v[2], v[3]) for k, v in dich.items()}
            for k, v in day.items():
                if k not in q: c = X.chi[k]; g = np.linalg.norm(v, axis=1); q[k] = (goc_tay[k]+v, np.clip(g/.004, 0, 1), None, None)
            for k, (P_, w_) in dung_.items(): c0 = q.get(k); q[k] = (P_ if c0 is None else c0[0]*(1-w_[:, None])+P_*w_[:, None], np.maximum(w_, 0 if c0 is None else c0[1]), None if c0 is None else c0[2], None if c0 is None else c0[3])
            for k, (P_, w_, f_, toi_, do_) in mic.items():      # đang hát: tay cầm micro ở trước miệng, đè lên động tác múa
                c0 = q.get(k); w1 = w_[:, None]; q[k] = (P_ if c0 is None else c0[0]*(1-w1)+P_*w1, np.maximum(w_, 0 if c0 is None else c0[1]), f_ if c0 is None or c0[2] is None else chuan(c0[2]*(1-w1)+f_*w1), None if c0 is None else c0[3])
            R = giai(X, K, n, q, dat)
            for k, m in mic.items():
                for _ in range(3): l_ = m[3]-m[4](R); m[0] = m[0]+l_; c0 = q[k]; q[k] = (c0[0]+l_*m[1][:, None], *c0[1:]); R = giai(X, K, n, q, dat)      # bàn tay xoay chưa đúng hẳn thì dời cổ tay bù lại
                bao['mic'] = max(bao.get('mic', 0), float((np.linalg.norm(m[3]-m[4](R), axis=1)*(m[1] > .99)).max()))
            if X.kieu == 'bon_chan':      # chân trước với chưa tới đất: hạ cả thân xuống một chút
                hut_ = lambda R_: np.max([R_.loi['hut_'+c.ten]*(dat[c.ten][2] > .9)*(R_.dung < .05) for c in X.chi.values() if c.ten.startswith('truoc') and c.ten in dat] or [np.zeros(n)], 0)
                ha = hut_(R)
                for _ in range(3):
                    if ha.max() < .004: break
                    K2 = {**K, 'hong': K['hong']-np.stack([0*ha, 0*ha, em_tran(np.minimum(ha, .12*X.L), 3)*1.6/X.L], 1)}; R2 = giai(X, K2, n, q, dat); ha2 = hut_(R2)
                    if not np.isfinite(ha2).all() or ha2.max() > .9*ha.max(): break      # thân thấp sẵn (ếch, cóc): hạ thêm chỉ làm hỏng dáng
                    K, R, ha = K2, R2, ha2
            if lan == 0: goc_tay = {c.ten: R.P[:, c.ban].copy() for c in X.chi.values()}
            if lan == 0 and dich: dich = dich_tay(X, R, M, {k: v.copy() for k, v in K.items()}); 
            d, sau = day_ra(X, R, {**{k: v[1] for k, v in dich.items()}, **{k: v[1] for k, v in dung_.items()}, **{k: np.maximum(v[1], dich[k][1] if k in dich else 0) for k, v in mic.items()}}); bao.setdefault('xuyen_truoc', sau); bao['xuyen'] = sau
            if sau < .006 or lan == 3: break
            for k, v in d.items():
                if abs(v).max() > .003: day[k] = day.get(k, 0)+em(v*1.15, 2)
        if s.ghep: chan_phu.buoc_theo(X, R, s.t.r, dat, lambda q: cao_chan(pos+nhan(Z, q)*co)/co)
        if s.tua: TN.dat(s, R, T, pos, h)      # đang nằm tựa nhau: giữ đúng dáng đã xếp khít với các con kia
        for ten in X.chuoi:
            if ten.startswith(('toc', 'phu')) and not any('@'+X.ten[i] in K for i in X.chuoi[ten]): lo_xo_chuoi(X, R, ten, pos, h, F_, 55, 7.5, 1.0, lech=.7 if ten.startswith('phu_voi') else None); s._giu_toc(R, ten, pos, h)
            elif ten.startswith('tai'): lo_xo_chuoi(X, R, ten, pos, h, F_, 140, 13, 0., s._dang_tai(ten, K, T))
            elif ten == 'duoi' and not any('@'+X.ten[i] in K for i in X.chuoi[ten]): 
                lo_xo_chuoi(X, R, ten, pos, h, F_, 75, 9, 0., s._dang_duoi(K, T)); he_d = float(((s.t.r.get('he_so') or {}) if s.ghep else {}).get('duoi', 1))
                if he_d < 1:      # bụng nhện nặng, chỉ nhún nhẹ
                    rieng_ = [(i, T_(R.G[:, X.cha[i]])@R.G[:, i]) for i in X.chuoi[ten]]
                    for i, q in rieng_: R.dat(i, R.G[:, X.cha[i]]@tron_xoay(np.broadcast_to(np.eye(3), q.shape), q, np.full(n, he_d)))
        if not s.tren: s._duoi_dat(R, bay)      # đang ở trên mình con khác thì đuôi không kéo xuống đất
        if s.tua: TN.dat(s, R, T, pos, h, 'duoi')
        if s.tren: TN.nang_duoi(s, R); R.do_gian = R.do_gian*0
        s._chan_them(R, buoc_, pos, h, Z, bay, cao_chan); s._theo(R); s._vay_thu(R); s.tua and TN.dat(s, R, T, pos, h, ('vay_', 'phu_', 'tai', 'toc')); s._mat_xuong(R, T); s._do_kiem(R, dat, pos, Z, bao); kq = dict(R=R, pos=pos, h=h, K=K, T=T, dat=dat)
        if s.tren and TN.sua_chan(s, kq): return s._giai(n)      # chân còn lún hay hở so với mình con dưới: bù rồi giải lại
        s._bu_tren = {}; return kq

    def _giu_toc(s, R, ten, pos, h):
        """Tóc dài bay, rủ theo đà nhưng không văng ra trước mặt, quấn cằm, và không chui vào lưng."""
        if not ten.startswith(('phu_toc', 'toc')): return
        X = s.X; ds = X.chuoi[ten]; cha = X.cha[ds[0]]; G = R.G[:, cha]; sg = {'_T': 1, '_P': -1}.get(ten[-2:], 0); chan_ = lambda v, m, e=.06: m+e*np.logaddexp(0, (v-m)/e)      # chặn dưới êm, không khựng
        ng = X.vai_tro['nguc']; Gn = R.G[:, ng]
        for i in ds:
            do = X.C[i]-X.D[i]; l = np.linalg.norm(do); r = do/l; Gi = R.G[:, i].copy(); d = nhan(T_(G), nhan(Gi, np.broadcast_to(r, (R.T, 3))))
            y = chan_(d[:, 1], r[1]-(.36 if sg else .12)); x = d[:, 0] if not sg else sg*chan_(sg*d[:, 0], sg*r[0]-.12)
            if not sg:      # phần dưới vai: nằm ngoài lưng
                q = nhan(T_(Gn), R.P[:, i]+nhan(G, d)*l-R.P[:, ng])-(X.C[i]-X.D[ng]); y = y+np.maximum(-q[:, 1]-.01, 0)/l*(q[:, 2]+X.C[i][2] < X.D[int(np.ravel(X.vai_tro['co'])[0])][2])*.9
            y = np.clip(y, -.97, .97); xz = np.stack([x, d[:, 2]], 1); xz = xz/np.maximum(np.linalg.norm(xz, axis=1, keepdims=True), 1e-6)*np.sqrt(1-y**2)[:, None]; v = np.stack([xz[:, 0], y, xz[:, 1]], 1)
            if sg: z = -chan_(-v[:, 2], min(.5, -r[2]), .08); x = v[:, 0]; v = np.stack([x+sg*(np.sqrt(x**2+np.maximum(1-(v[:, :2]**2).sum(1)-z**2, 0))-np.abs(x)), v[:, 1], z], 1)      # bím, chùm hai bên: bay lên vừa phải, không đâm ngang như que
            m = nhan(G, chuan(v))
            for P0, n in s.tuong_:      # dựa tường: tóc nằm trước mặt tường
                Zi = T_(quanh(LEN, h)); n_ = nhan(Zi, np.broadcast_to(n, (R.T, 3))); sau_ = .056*s._cao-((pos+nhan(quanh(LEN, h), R.P[:, i]+m*l)*s.co-P0)*n).sum(1); m = chuan(m+n_*np.clip(sau_/(l*s.co), 0, 1.5)[:, None])
            R.dat(i, huong_toi(nhan(Gi, np.broadcast_to(r, (R.T, 3))), m)@Gi)
    def _co_do(s, T, loai=None):
        """1 khi đồ cầm sẵn đang ở trong tay, 0 khi đã cất. Micro thì nhảy, diễn vẫn cầm, chỉ cất khi bắt tay, ôm (mục có thêm True)."""
        if loai == 'o': return s._ga_o(T)[1]
        w = np.ones(len(T))
        for a, b, *chung in s.cat:
            if loai == 'mic' and not chung: continue
            w = np.minimum(w, 1-muot((T-a+.3)/.25)*(1-muot((T-b)/.25)))
        return w
    def _ga_o(s, T):
        """Ô: (tán mở 0..1, cán còn dài 0..1). Cần rảnh tay thì cụp tán, thụt cán vào tay rồi tay mới rời đi; tay về chỗ thì kéo cán ra rồi bung tán. Hai việc sát nhau thì không mở ra giữa chừng."""
        mo, can = np.ones(len(T)), np.ones(len(T)); ds = []
        for a, b, *_ in sorted(tuple(c)[:2] for c in s.cat if tuple(c) not in s.giu_o): ds = [*ds[:-1], (ds[-1][0], max(b, ds[-1][1]))] if ds and a < ds[-1][1]+4 else [*ds, (a, b)]
        for a, b in ds: mo = np.minimum(mo, 1-muot((T-a+1.4)/.6)*(1-muot((T-b-.85)/.6))); can = np.minimum(can, 1-muot((T-a+.8)/.4)*(1-muot((T-b-.45)/.4)))
        return mo, can
    def _dang_hat(s, T):
        """1 khi đang hát và có micro trong tay, lên xuống êm. Hai câu hát sát nhau thì không hạ micro ở giữa."""
        w = np.zeros(len(T)); ds = []
        if not any(l == 'mic' for _, _, l in s.cam_do): return w
        for a, b in sorted(s.hat_): ds = [*ds[:-1], (ds[-1][0], max(b, ds[-1][1]))] if ds and a < ds[-1][1]+2 else [*ds, (a, b)]
        for a, b in ds: w = np.maximum(w, muot((T-a+.65)/.6)*(1-muot((T-b-.15)/.6)))
        return w
    def _mic(s, R, K, T):
        """Đích cổ tay để đầu micro ở ngay trước miệng, thân micro chếch xuống phía tay cầm; đi theo đầu. Trả về {tay: (cổ tay, độ mạnh, hướng ngón)}, hàm đo chỗ đầu micro, chỗ cần tới."""
        X = s.X; ra = {}
        if not (s.ghep and s.hat_ and X.kieu == 'hai_chan' and 'mieng_T' in (X.moc or {})): return ra
        for o, t, loai in s.cam_do:
            c = X.chi.get('tay_'+t); w = s._dang_hat(T)
            for a, b, *chung in s.cat: w = w if not chung else w*(1-muot((T-a+.75)/.65)*(1-muot((T-b-.05)/.65)))      # hạ tay thong thả rồi mới cất, lấy lại rồi mới đưa lên
            if loai != 'mic' or c is None or w.max() < 1e-3: continue
            if not hasattr(s, '_mic0'): s._mic0 = {}
            if t not in s._mic0:      # lúc dựng hình: micro nằm dọc theo ngón cái, đầu micro ở phía trước nhất
                V = nv_ghep._dinh(o); s._mic0[t] = V[V[:, 1] <= V[:, 1].min()+1e-4].mean(0)
            dau0, D = s._mic0[t], X.D[c.ban]; sg = c.ben; i, p, h = X.moc['mieng_'+t]; e = X.vai_tro['dau']; G = R.G[:, e]; v = lambda x: nhan(G, np.broadcast_to(A(x, float), (len(T), 3)))
            mieng = R.diem(e, p*(0, 1, 1)); truc = chuan(v((-.30*sg, .74, .66))); f = v((-.85*sg, -.30, .45)); f = chuan(f-truc*(f*truc).sum(1, keepdims=True)); n = np.cross(truc, f)*(-sg)
            toi = mieng+v((.004*sg, -.17*X.do['ban_tay'], -.10*X.do['ban_tay'])); F0 = khung(X.C[c.ban]-X.D[c.ban], X.long0[t]); Gb = khung(f, n)@F0.T; N = R.G[:, c.goc]@X.he_nguc[None]; l = nhan(T_(N), n); w1 = w[:, None]
            K['long_'+t] = K['long_'+t]*(1-w1)+l*(sg, 1, 1)*w1; K['gap_'+t] = K['gap_'+t]*(1-w1); K['khuyu_'+t] = K['khuyu_'+t]*(1-w1)
            if 'huong_'+t in K: K['huong_'+t] = K['huong_'+t]*(1-w1)
            ra['tay_'+t] = [toi-nhan(Gb, np.broadcast_to(dau0-D, (len(T), 3))), w, f, toi, lambda R_, b=c.ban, q=dau0: R_.diem(b, q)]
        return ra
    def _ghi_do(s, R, T):
        """Đồ cầm sẵn: cất đi lúc bắt tay, ôm, nhảy; gậy thì luôn dựng đứng để chống đất."""
        for o, t, loai in s.cam_do:
            w = np.maximum(s._co_do(T, loai), 1e-3); M = np.array(o.matrix_basis); D = s.X.D[i := s.X.chi['tay_'+t].ban] if 'tay_'+t in s.X.chi else None
            if loai == 'o' and s._ga_o(T)[0].min() < .99: ghi_khoa(_o_cup(o).data.shape_keys, 'key_blocks["cup"].value', 1-s._ga_o(T)[0][:, None])
            if w.min() < .99: ghi_khoa(o, 'scale', w[:, None]*np.linalg.norm(M[:3, :3], axis=0)[None])
            elif loai not in ('gay', 'o'): continue
            if D is None: continue
            H = np.broadcast_to(np.eye(3), (len(T), 3, 3))
            if loai == 'gay': H = T_(R.G[:, i])@quanh(TRAI, np.full(len(T), -math.pi/2))
            if loai == 'o':      # thân cúi, nhún thì cán ô xoay trong tay cho tán vẫn ở trên đầu, chỉ ngả theo một chút
                truc = nhan(R.G[:, i], np.broadcast_to(A((0, -1., 0)), (len(T), 3))); nga = np.arccos(np.clip(truc[:, 2], -1, 1)); dich = chuan(A((0, 0, 1.))+(truc-truc[:, 2:]*A((0, 0, 1.)))/np.maximum(np.sin(nga), 1e-6)[:, None]*np.tan(np.minimum(nga*.5, math.radians(14)))[:, None]); H = T_(R.G[:, i])@huong_toi(truc, dich)@R.G[:, i]
            C = A(s.X.D[i]); tam = M[:3, 3]; ghi_khoa(o, 'location', C+nhan(H, np.broadcast_to(tam-C, (len(T), 3)))+(1-w)[:, None]*nhan(H, np.broadcast_to(C-tam, (len(T), 3)))); o.rotation_mode = 'QUATERNION'; ghi_khoa(o, 'rotation_quaternion', quat(H@(M[:3, :3]/np.linalg.norm(M[:3, :3], axis=0))))

    def _dang_duoi(s, K, T):
        m = len(s.X.chuoi['duoi']); d = K['duoi']; vui = s._vui(T); g = d[:, 0]*28+(6+22*vui)*np.sin(T*(2.2+9*vui)*1.0); return np.stack([cnx(np.stack([-d[:, 1]*22, 0*g, g*(.6+.4*np.sin(j*.7))], 1)) for j in range(m)], 1)
    def _day_xuong(s, ds):
        """Mỗi xương trong chuỗi: (hướng, dài, [(chỗ dọc xương, da dày bao nhiêu ở đó)])."""
        X = s.X; kho = s.__dict__.setdefault('_day_x', {}); khoa = tuple(ds)
        if khoa not in kho:
            V, J = [], []; con = {i: i for i in ds}
            for i in range(X.n):
                if i not in con and X.cha[i] in con and X.ten[i].startswith(('ngon', 'ban_tay')): con[i] = con[X.cha[i]]      # ngón tay đi cùng bàn tay
            for o, w in s.t.da: k = [q for q in w if q in X.ten]; V.append(nv_ghep._dinh(o)); J.append(A([con.get(X.so(q), -1) for q in k])[np.stack([np.asarray(w[q], float) for q in k], 1).argmax(1)])
            V, J = np.concatenate(V), np.concatenate(J); kho[khoa] = ra = []
            for i in ds:
                d = X.C[i]-X.D[i]; l = max(float(np.linalg.norm(d)), 1e-6); p = V[J == i]-X.D[i]; u = p@d/(l*l); day = np.linalg.norm(p-u[:, None]*d, axis=1); q = []
                for a in np.arange(.3, 1.01 if i != ds[-1] else max(1.1, u.max(initial=1)+.05), .1):
                    g = abs(u-a) < .08
                    if g.any(): q.append((a*l, float(np.percentile(day[g], 96))))
                if ra: g = u < .5; ra[-1][2].append((ra[-1][1], max(float(np.percentile(day[g], 96)) if g.any() else 0., float(X.r[i])*.5)))      # khớp nối phải chừa chỗ cho phần đầu của đốt sau
                ra.append((d/l, l, q))
        return kho[khoa]
    def _nam_dat(s, R, ds, w, ngang, ngoc=.55):
        """Chuỗi xương chạm đất thì ngả ra nằm trên mặt đất chứ không chui xuống. w: độ mạnh mỗi khung, ngang: hướng ngả khi xương chĩa thẳng xuống, ngoc: ngóc lên nhiều nhất bao nhiêu (sin góc)."""
        X = s.X; con = []      # các xương treo trên chuỗi này (ngón tay, xoắn cổ tay) đi theo
        for i in range(X.n):
            if i in ds or X.cha[i] in con: con.append(i)
        goc = {i: T_(R.G[:, X.cha[i]])@R.G[:, i] for i in con}; cu = R.G[:, con].copy(); dung = dict(zip(ds, s._day_xuong(ds))); doi = False; dau_ = R.T
        for i in con:
            if doi: R.dat(i, R.G[:, X.cha[i]]@goc[i])
            if i not in dung or not dung[i][2]: continue
            d0, l, q = dung[i]; d = nhan(R.G[:, i], np.broadcast_to(d0, (R.T, 3))); z = R.P[:, i, 2]; can = np.clip(np.max([(r-z)/x for x, r in q], 0), -1, ngoc); hut = np.maximum(can-d[:, 2], 0)*w
            if hut.max() < 1e-4 and not doi: continue
            dz = d[:, 2]+hut; n = d+ngang*np.clip(hut, 0, 1)[:, None]; n[:, 2] = 0; n = chuan(n)*np.sqrt(np.maximum(1-dz**2, 0))[:, None]; n[:, 2] = dz; doi = True; n = np.where((hut > 1e-6)[:, None], n, d); d_ = [tuple(x) for x in nhan(cu[:, con.index(i)], np.broadcast_to(d0, d.shape))]; n_ = [tuple(x) for x in n]; k = dau_ = min(dau_, *np.flatnonzero(hut > 1e-6)[:1].tolist(), R.T); lech = np.zeros(R.T, bool); lech[hut > 1e-6] = True; cu_ = n_[max(k-1, 0)]
            goc_ = lambda a, b: math.acos(max(-1., min(1., a[0]*b[0]+a[1]*b[1]+a[2]*b[2])))
            for t in range(max(k, 1), R.T):      # thân lăn đè qua đuôi: đuôi quét vòng sang bên kia dần dần, không bật trong một khung
                g = goc_(cu_, n_[t]); toi = min(max(.30, 1.05*goc_(d_[t-1], d_[t])), .5)
                if g > toi:
                    a, b = math.sin(g-toi), math.sin(toi); m = [a*x+b*y for x, y in zip(cu_, n_[t])]; l_ = math.sqrt(sum(x*x for x in m)) or 1.; m = [x/l_ for x in m]; lech[t] = True
                    n_[t] = tuple(m)
                cu_ = n_[t]
            R.dat(i, np.where(lech[:, None, None], huong_toi(d, A(n_))@R.G[:, i], R.G[:, i]))
    def _duoi_dat(s, R, bay):
        """Đuôi, vòi chạm đất thì nằm bẹp trên mặt đất, hơi dạt sang một bên; tay thú lúc lăn, ngã cũng không thọc xuống đất."""
        X = s.X; ds = X.chuoi.get('duoi') or []; H = X.vai_tro['hong']
        if s._than_nguoi() or s.chuyen_xe or not any(c.loai == 'chan' for c in X.chi.values()): return
        huong = lambda *v: nhan(R.G[:, H], np.broadcast_to(A(v, float), (R.T, 3)))
        if ds: s._nam_dat(R, ds, (bay < .01)*(R.P[:, ds[0], 2] > -.2*X.L), huong(0, 0, -.35)+huong(.10, .30, 0))
        for k, v in X.chuoi.items():
            if k.startswith(RU) and k != 'duoi': s._nam_dat(R, v, (bay < .01)*1., huong(.25, -.5, 0) if k == 'phu_voi' else huong(1. if k == 'tai_T' else -1., .3, 0) if k.startswith('tai_') else huong(.1, .5, 0)+np.clip(R.G[:, H, 2, 2]*2, 0, 1)[:, None]*A((0, 2.5, 0)))      # áo choàng: còn ngồi thì xoè ra sau lưng, không luồn qua mông ra trước
        if getattr(s, '_w_ap', None) is not None and s._w_ap.any():
            for c in X.chi.values():
                if c.loai == 'tay': s._nam_dat(R, [c.tren, c.duoi, c.ban], muot(s._w_ap*4)*(bay < .01), huong(.5*c.ben, -.3, 0), .75)
    def _vay_thu(s, R):
        """Váy của thú: tám nan nằm theo đùi nên ngồi, đá, nhảy, lộn đều không lật."""
        X = s.X
        if s.ghep and s.t.r.get('doi_ao') and not getattr(s, '_nhac_ao', False):      # mỗi con chỉ nhắc một lần
            s._nhac_ao = True; import vay_thu; canh_bao(vay_thu.loi_nhac(s.ten, *s.t.r['doi_ao']))
        if not (s.ghep and 'phu_vay_0' in X.ten): return
        import vay_thu
        for k, M in vay_thu.xoay(s.t.r['khop'], R.G[:, X.so('hong')], {k: R.P[:, X.so(k)] for k in ('hang_T', 'hang_P', 'goi_T', 'goi_P', 'co_chan_T', 'co_chan_P')}, s.t.r.get('do'), {b: R.G[:, X.so('co_chan_'+b)] for b in 'TP'}).items(): R.dat(X.so(k), M)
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
        X = s.X; L = X.L; thap = 0.; ngoai = 1. if not s.chuyen_xe else ~np.any([LX.khung(s, r, s._T+.35) | LX.khung(s, r, s._T-.35) for r in s.chuyen_xe], 0)      # trên xe thì không có mặt đất để mà chìm
        for c in X.chi.values():
            if c.loai == 'chan' and c.ten in dat:
                W = pos+nhan(Z, R.P[:, c.ban])*s.co; ch = (dat[c.ten][2] > .95) & ((R.dung < .05) | (c.goc == X.vai_tro['hong'])); q = R.loi['hut_'+c.ten]*ch*ngoai; bao['hut'] = max(bao.get('hut', 0), float(np.minimum(q[1:], q[:-1]).max()/L))      # lỡ đúng một khung lúc nhấc chân thì mắt không thấy
            if c.loai != 'chan': bao['hut_tay'] = max(bao.get('hut_tay', 0), float(R.loi['hut_'+c.ten].max()/c.dai))
        for i in (X.vai_tro['hong'], X.vai_tro['dau'], *(c.ban for c in X.chi.values() if c.loai == 'tay')): thap = min(thap, float(((R.P[:, i, 2]-X.r[i]*.5)*ngoai).min()))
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
        for ten, M in getattr(s, 'nut_dt', []):      # nét mặt ghi sẵn trong động tác, bài hát
            v = np.interp(T, M[:, 0], M[:, 1], left=0, right=0); w = np.interp(T, [M[0, 0]-.15, M[0, 0], M[-1, 0], M[-1, 0]+.15], [0, 1, 1, 0])
            for q in {'ham': ('mo',), 'nham_mat': ('mi_T', 'mi_P'), 'may': ('may_T', 'may_P'), 'cuoi': ('cuoi_T', 'cuoi_P'), 'buon': ('buon_T', 'buon_P')}.get(ten, (ten,)):
                if q in F: F[q] = F[q]*(1-w)+v*w if ten in ('ham', 'tron') else np.clip(F[q]+v*w, -1, 1)
        x = np.zeros(n); t = rg.uniform(.6, 1.6)      # liếc nhẹ cho mắt sống
        while t < T[-1]: d = rg.uniform(.5, 1.2); g = (T >= t) & (T < t+d); x[g] = rg.choice((-1, 1))*rg.uniform(.12, .35); t += d+rg.uniform(1., 2.6)
        F['nhin_x'] = np.clip(F['nhin_x']+em(x, 1), -1, 1); return F

    def _chan_them(s, R, buoc_, pos, h, Z, bay, cao_chan):
        """Chân thứ 5 tới 8 (nhện, bọ): bàn chân đứng yên chỗ nó chạm đất, gối giữ hướng gập lúc dựng. Chống hai chân sau đứng lên thì các chân này co theo thân."""
        X = s.X; kh = lambda u, v: np.stack([u, v, np.cross(u, v)], -1)
        for c in getattr(X, 'chan_them', ()):
            P, H, G, cham, cao = buoc_[c.ten]; W = P.copy(); W[:, 2] = pos[:, 2]+cao+cao_chan(P); E = nhan(T_(Z), W-pos)/s.co; E[:, 2] += bay/s.co+X.D[c.ban][2]; Gg = R.G[:, c.goc]; R.dat(c.tren, Gg); a = R.P[:, c.tren]; g = muot(R.dung)[:, None]
            E = E*(1-g)+(R.P[:, c.goc]+nhan(Gg, np.broadcast_to(X.D[c.ban]-X.D[c.goc], E.shape)))*g; A0, B0, C0 = X.D[c.tren], X.D[c.duoi], X.D[c.ban]; d1, d2 = np.linalg.norm(B0-A0), np.linalg.norm(C0-B0); n0 = chuan(np.cross(C0-A0, B0-A0)); d = E-a; l = np.clip(np.linalg.norm(d, axis=1), abs(d1-d2)*1.05+1e-4, (d1+d2)*.998); u = chuan(d); n_ = nhan(Gg, np.broadcast_to(n0, d.shape)); n_ = chuan(n_-u*(n_*u).sum(1, keepdims=True)); v = np.cross(n_, u)
            x = (d1*d1-d2*d2+l*l)/(2*l); y = np.sqrt(np.maximum(d1*d1-x*x, 0)); goi = a+u*x[:, None]+v*y[:, None]; co = a+u*l[:, None]
            R.dat(c.tren, kh(chuan(goi-a), n_)@kh(chuan(B0-A0), n0).T); R.dat(c.duoi, kh(chuan(co-goi), n_)@kh(chuan(C0-B0), n0).T); R.dat(c.ban, quanh(LEN, H-h))

    def _theo(s, R):
        """Khớp phụ bắt chước khớp chính (cặp tay thứ hai của quái vật)."""
        X = s.X; th = (s.t.r.get('theo') or {}) if s.ghep else {}
        if s.ghep and 'vay_0_1' in X.ten:      # khung váy của người: nan nằm trên đùi, váy không lật, không lọt giữa hai chân
            import nguoi
            for k, M in nguoi.xoay_vay(s.t.r['khop'], R.G[:, X.so('hong')], {k: R.P[:, X.so(k)] for k in X.ten if k[:5] in ('hang_', 'goi_T', 'goi_P', 'co_ch')}, set(X.ten), (s.t.r.get('vay') or {}).get('gau')).items(): R.dat(X.so(k), M)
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
        if s.chuyen_xe: s._that, s._kq, s._cho = True, None, (None,)      # xe đã chạy xong: bám theo đúng từng cú nhún, góc lái
        k = s._dung_san(); R, pos, h, T = k['R'], k['pos'], k['h'], k['T']; X = s.X; n = len(T); g = np.clip(R.do_gian, -.35, .5); M = R.ma_tran(); x = s.xe; F = s.F; ph_ = getattr(R, 'phong', None)
        if ph_ is not None and ph_.any():      # nằm thở: bụng phồng lên xẹp xuống
            for i in TN.bung(X): c_ = nhan(M[:, i, :, :3], (X.D[i]+X.C[i])/2)+M[:, i, :, 3]; M[:, i, :, 3] = (1+ph_)[:, None]*M[:, i, :, 3]-ph_[:, None]*c_; M[:, i, :, :3] *= (1+ph_)[:, None, None]
        ghi_khoa(x, 'location', pos); ghi_khoa(x, 'rotation_euler', np.stack([0*h, 0*h, h], 1) if not s.chuyen_xe else LX.euler(s._nghieng[:n], h)); b = 1/np.sqrt(1+g); ghi_khoa(x, 'scale', np.stack([b, b, 1+g], 1)*s.co*(s._co_xe[:n] if s.chuyen_xe else 1))
        G0 = A([np.array(s.ox.data.bones[q].matrix_local) for q in X.ten]); S = np.zeros((n, X.n, 4, 4)); S[..., :3, :] = M; S[..., 3, 3] = 1; P = S @ G0; I0 = np.linalg.inv(G0)
        for i, b in enumerate(s.ox.pose.bones[q] for q in X.ten):      # Blender tự xếp lại thứ tự xương nên tra theo tên
            c = X.cha[i]; B = I0[i] @ (np.linalg.inv(S[:, c]) if c >= 0 else np.eye(4)) @ P[:, i]; b.rotation_mode = 'QUATERNION'; ten = f'pose.bones["{X.ten[i]}"].'
            if X.ten[i][:4] == 'vay_' and abs(np.linalg.norm(M[:, [i, c], :, :3], axis=2)-1).max() > 1e-4:      # nan váy giãn vải lúc ngồi: xương con không lấy độ giãn của xương cha, chỗ khớp thì vẫn theo
                thang = lambda j: M[:, j, :, :3]/np.linalg.norm(M[:, j, :, :3], axis=1)[:, None]; r0 = G0[i][:3, :3]; B3 = r0.T @ T_(thang(c)) @ M[:, i, :, :3] @ r0; gi = np.linalg.norm(B3, axis=1); b.bone.inherit_scale = 'NONE'; ghi_khoa(s.ox, ten+'scale', gi); ghi_khoa(s.ox, ten+'rotation_quaternion', quat(B3/gi[:, None])); ghi_khoa(s.ox, ten+'location', B[:, :3, 3]); continue
            co_ = np.linalg.norm(B[:, :3, 0], axis=1) if ph_ is not None and ph_.any() else np.ones(n); q = quat(B[:, :3, :3]/co_[:, None, None]); 
            if abs(co_-1).max() > 1e-5: ghi_khoa(s.ox, ten+'scale', np.repeat(co_[:, None], 3, 1))
            if abs(B[:, :3, 3]).max() > 1e-6: ghi_khoa(s.ox, ten+'location', B[:, :3, 3])
            if abs(q-A((1, 0, 0, 0))).max() > 1e-6: ghi_khoa(s.ox, ten+'rotation_quaternion', q)
        for o in s.luoi:
            if not o.data.shape_keys or s.ghep: continue      # nhân vật ghép: khoá hình chạy theo nút trên mat
            for q in o.data.shape_keys.key_blocks[1:]:
                if abs(F[q.name]).max() > 1e-4: ghi_khoa(o.data.shape_keys, f'key_blocks["{q.name}"].value', np.clip(F[q.name], -1.2, 1.3)[:, None])
        if s.cam_do: s._ghi_do(R, T)
        if getattr(s, 'viec_dt', None): doi_thuong.chay(s, k)
        ghi_khoa(x, '["ham"]', np.clip(F['mo'], 0, 1)[:, None])
        if s.ghep:
            m = s.t.mat; tb = lambda k: (F[k+'_T']+F[k+'_P'])/2; co_buon = 'buon' in m
            for kn, V in dict(ham=np.clip(F['mo']+.25*F['be']+.30*F['rang'], 0, 1), tron=np.clip(F['tron'], 0, 1), cuoi=np.clip(tb('cuoi')-(0 if co_buon else 1)*tb('buon'), -1, 1), buon=np.clip(tb('buon'), 0, 1), may=np.clip(tb('may')-.9*tb('cau'), -1, 1), nham_mat=np.clip(np.maximum(tb('mi'), .45*F['hi']), 0, 1), nhin_x=np.clip(F['nhin_x'], -1, 1), nhin_z=np.clip(F['nhin_z'], -1, 1)).items():
                if kn in m: ghi_khoa(m, f'["{kn}"]', V[:, None])
        v = np.linalg.norm(np.gradient(pos[:, :2], axis=0), axis=1)*F_
        for i in range(n): s.vet.append(dict(P=Vector(pos[i]), h=float(h[i]), h0=float(h[i]), v=float(v[i]), khong=float(np.clip(k['K']['bay'][i, 0]*3, 0, 1)), lan=0., nhac=0., z0=float(pos[i, 2]), M=np.block([[np.array(quanh(LEN, h[i]))*s.co, pos[i][:, None]], [np.zeros((1, 3)), np.ones((1, 1))]])))
        if s.chuyen_xe:
            for i, q in enumerate(s.vet): q['P'] = Vector(pos[i]+s._ha[i]); q['M'][:3, :3] = s._nghieng[i]*s.co*s._co_xe[i]
        for loi in LX.dam_bao(s, s.bao_kiem()): canh_bao(loi)

    def bao_kiem(s):
        b, ra = s.kiem, []
        if s.ghep and s.t.r.get('kieu_di'): return ra      # cua, rùa biển, hải cẩu bò sát đất: ngưỡng đo cho chân đứng không hợp, báo ra chỉ làm Claude sửa nhầm
        if b.get('hut', 0) > .05: ra.append(f'{s.ten}: chân với không tới chỗ đặt, dáng đứng quá rộng')
        if not getattr(s.X, 'chan_them', ()) and b.get('xuyen', 0) > (.20 if s.X.kieu == 'bon_chan' else .03): ra.append(f'{s.ten}: tay còn chạm sâu vào người {b["xuyen"]*100:.0f} cm, đưa tay ra xa hơn')
        if b.get('chim', 0) > .03: ra.append(f'{s.ten}: người chìm xuống đất, nâng hông lên')
        return ra

    def tay_che(s, khung):
        """0 khi tay ở xa mặt, lên 3 khi che ngay trước mặt: lúc nướng bóng tĩnh cho da thì tránh khung có tay (ăn, chụp ảnh) kẻo mặt sạm cả phim."""
        R = s._dung_san()['R']; X = s.X; i = np.clip(np.asarray(khung, int), 0, R.T-1); g = [np.linalg.norm(R.P[i, c.ban]-R.P[i, X.vai_tro['dau']], axis=1)/max(c.dai, 1e-6) for c in X.chi.values() if c.loai == 'tay']; return 3*np.clip(1.3-np.min(g, 0), 0, 1) if g else np.zeros(len(i))
    # ── cho máy quay, hiệu ứng
    def khung_anh(s):
        """(cao, cỡ lớn nhất nhìn từ trước) mét, để chụp ảnh giới thiệu vừa khung."""
        lo, hi = s._V.min(0), s._V.max(0); return float(hi[2]), float(max(hi[2], (hi[0]-lo[0])*.62, (hi[1]-lo[1])*.55))
    def truc_mat(s, f):
        """Hai mắt, hướng lên đầu, hướng mặt ở khung f (đếm từ 1), cho phân cảnh."""
        k = s._dung_san(); i = min(max(int(f), 0), len(k['T'])-1); X, R = s.X, k['R']; Z = quanh(LEN, k['h'][i]); d = X.vai_tro['dau']; W = lambda p: Vector(k['pos'][i]+Z@(R.P[i, d]+R.G[i, d]@(A(p, float)-X.D[d]))*s.co); G = Z@R.G[i, d]; c = A(X.mat['c'], float); c[0] = max(abs(c[0]), .3*X.co_mat); return [W(c*(-1, 1, 1)), W(c)], Vector(G@A(LEN)), Vector(G@A(TRUOC))
    def khuon_mat(s, t):
        k = s._dung_san(); i = min(max(round(t*F_)+1, 0), len(k['T'])-1); X, R = s.X, k['R']; Z = quanh(LEN, k['h'][i]); d = X.vai_tro['dau']; W = lambda p: Vector(k['pos'][i]+Z@(R.P[i, d]+R.G[i, d]@(A(p, float)-X.D[d]))*s.co); m = X.mat; c = X.co_mat; z = X.mieng_z; y = m['c'][1]-m['r']*.8
        return [(W(m['c']*(sg, 1, 1)), m['r']*s.co) for sg in (1, -1)]+[(W((x*c, y, z+u*c)), 0.) for x in (-.4, 0, .4) for u in (-.15, .15)]
    def _do(s):
        if not s._kt: s._kt = dict(lo=s._V.min(0), hi=s._V.max(0), banh=[[x, y, .05, .03] for x in (-.1, .1) for y in (-.05, .05)], truoc=-.05, sau=.05); m = s.X.mat['c']*s.co; c = s.X.co_mat*s.co; s._kt['mat'] = A([[x, m[1]-c*.2, z] for x in (-c, c) for z in (s.X.mieng_z*s.co-.4*c, m[2]+.6*c)])
        return s._kt


def _loi_vong(p, q, tam=None, r=0., goc=None):
    """Đường đi từ p tới q, vòng qua người đứng ở tam (bán kính r) chứ không xuyên qua. goc: chỗ tới trùng với chỗ người kia (cõng) thì vào từ hướng này. Trả về (các điểm, tổng dài, độ dài dồn)."""
    p, q = A(p, float), A(q, float); n = max(2, int(np.linalg.norm(q-p)/.03)+2); D = p+(q-p)*np.linspace(0, 1, n)[:, None]
    if tam is not None:
        v = D-tam; l = np.linalg.norm(v, axis=1); gq = math.atan2(*(q-tam)[::-1]) if goc is None else goc; lq, lp = l[-1], l[0]; lech = np.abs([math.remainder(math.atan2(y, x)-gq, 2*math.pi) for x, y in v])
        if goc is not None: lech = np.where(l > .06, lech, 0)
        if ((l < r*.97) & (lech > math.radians(50))).any():      # đường thẳng đi qua người kia: men theo vòng tròn quanh người ấy, bên nào gần hơn thì đi
            gp = math.atan2(*(p-tam)[::-1]); mo = math.acos(min(1, r/max(lp, 1e-6))); dong = math.acos(min(1, r/max(lq, 1e-6))); ds = []
            for sg in (1, -1): quet = max(0., (sg*(gq-gp)) % (2*math.pi)-mo-dong); g = gp+sg*(mo+np.linspace(0, quet, max(2, int(quet/.05)))); ds.append((quet, np.concatenate([p[None], tam+r*np.stack([np.cos(g), np.sin(g)], 1), q[None]])))      # men quanh rồi mới bước vào
            V = min(ds, key=lambda x: x[0])[1]; c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(V, axis=0), axis=1))]; m = max(8, int(c[-1]/.03)); k = np.linspace(0, c[-1], m); D = np.stack([np.interp(k, c, V[:, j]) for j in (0, 1)], 1); D = em(D, min(5, m//6)); D[0], D[-1] = p, q
    c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(D, axis=0), axis=1))]; return D, float(c[-1]), c
TAY_PHU = {'nhay len', 'nhay', 'nhay xa', 'ngoi', 'ngoi xuong', 'dung day', 'cui', 'cui chao', 'nhun vai', 'reo mung', 'an mung', 'da bong', 'da banh', 'nhay chan sao'}      # tay chỉ phụ theo: một tay cầm ô vẫn làm được
TAY_PHAI = {'nem', 'suy nghi', 'chao khan gia'}      # tay phải làm chính
def _tay_ban(dt, b):
    """Động tác có đưa tay b đi đâu không, hay chỉ buông yên bên hông."""
    q = dt.duong.get('tay_'+b, ()); v = list(q) if isinstance(q, np.ndarray) else [x for _, x in q]; return any(isinstance(x, tuple) or np.linalg.norm(A(x, float)-A((.2, .1, -.9))) > .45 for x in v)
def _bo_tay(dt, b): dt = copy.copy(dt); dt.duong = {k: v for k, v in dt.duong.items() if not (k.endswith('_'+b) and k.split('_')[0] in ('tay', 'khuyu', 'long', 'gap', 'huong', 'vai', 'ngon') or k.startswith('@ngon_') and f'_{b}_' in k)}; return dt
_DANG_TRANH = False
def _dia_phu(lo, hi):
    """Phủ hình chữ nhật (góc thấp, góc cao) bằng vài đĩa tròn cùng cỡ: (tâm (m, 2), bán kính)."""
    lo, hi = A(lo, float), A(hi, float); c, n = (lo+hi)/2, (hi-lo)/2; j = int(np.argmax(n)); w = max(float(n[1-j]), .03); m = min(12, max(1, math.ceil(n[j]/w))); b = float(n[j])/m; D = np.tile(c, (m, 1)); D[:, j] += -n[j]+b*(2*np.arange(m)+1); return D, math.hypot(w, b) if m > 1 else max(w, b)*1.1
def _cham_dau(P, T, vat):
    """Đi theo P (giây T) có đụng vat không: trả về [(tâm, bán kính nên tránh)] của các đĩa phủ vật đó lúc đụng lần đầu."""
    G, C, k = vat; i = np.clip(np.round((T-G[0])/max(G[1]-G[0], 1e-6)).astype(int) if len(G) > 1 else 0*T.astype(int), 0, len(G)-1); D = np.linalg.norm(C[i]-P[:, None], axis=2); x = np.argwhere(D < k+.02)
    return [(c.copy(), k+.09) for c in C[i[x[0][0]]]] if len(x) else []
def _loi_tranh(p, q, dia, tam=None, r=0., goc=None):
    """Đường ngắn nhất từ p tới q mà không chạm các đĩa dia [(tâm, bán kính)] và người đứng ở tam; không có lối thì None. Trả về như _loi_vong."""
    p, q = A(p, float), A(q, float); E = q; V = [(A(c, float), float(k)) for c, k in dia]
    if tam is not None:
        d = q-tam
        if np.linalg.norm(d) < r: g = math.atan2(d[1], d[0]) if goc is None else goc; E = tam+r*1.02*A((math.cos(g), math.sin(g)))      # men tới trước mặt (sau lưng) người ấy rồi mới bước vào
        V.append((A(tam, float), r))
    V = [(c, min(k, .96*np.linalg.norm(p-c), .96*np.linalg.norm(E-c))) for c, k in V]; C, K = A([v[0] for v in V]), A([v[1] for v in V]); g = np.arange(20)*math.pi/10
    N = np.concatenate([p[None], E[None], *(c+k*1.03/math.cos(math.pi/20)*np.stack([np.cos(g), np.sin(g)], 1) for c, k in V if k > .02)]); N = N[(np.linalg.norm(N[:, None]-C, axis=2) >= K*.999).all(1)]; n = len(N); D = np.full(n, 1e9); D[0] = 0; tr = np.zeros(n, int); con = np.ones(n, bool)
    while True:
        i = int(np.argmin(np.where(con, D, 2e9)))
        if D[i] > 1e8 or not con[i]: return None
        if i == 1: break
        con[i] = False; v = N-N[i]; l2 = np.maximum((v**2).sum(1), 1e-12); w = C-N[i]; u = np.clip(v@w.T/l2[:, None], 0, 1); cach = np.linalg.norm(w[None]-u[..., None]*v[:, None], axis=2); d = np.where((cach >= K*.999).all(1), D[i]+np.sqrt(l2), 1e9); g = con & (d < D); D[g] = d[g]; tr[g] = i
    L = [q] if E is not q else []; i = 1
    while True:
        L.append(N[i])
        if i == 0: break
        i = tr[i]
    L = A(L[::-1]); c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]; m = max(8, int(c[-1]/.03)); k = np.linspace(0, c[-1], m); D = em(np.stack([np.interp(k, c, L[:, j]) for j in (0, 1)], 1), min(5, m//6)); D[0], D[-1] = p, q; c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(D, axis=0), axis=1))]; return D, float(c[-1]), c
def _vai(x): return float(x.X.do['vai_x'])+.10      # nửa bề ngang người đứng thả tay
def _hop_dat(m):
    """Khung bao con vật, xe trong hệ của nó: (góc thấp, góc cao)."""
    if getattr(m, 'la_nguoi', False): return m._V.min(0), m._V.max(0)
    I = np.linalg.inv(np.array(m.xe.matrix_world)); B = [np.array([c[:] for c in o.bound_box]) @ (I @ np.array(o.matrix_world))[:3, :3].T+(I @ np.array(o.matrix_world))[:3, 3] for o in m.xe.children_recursive if o.type == 'MESH' and not o.hide_render]
    return (np.concatenate(B).min(0), np.concatenate(B).max(0)) if B else None
def _than(x):
    import tuong_tac as TT
    r = x.t.r; return TT.Than({**r, 'cung': [(o, k) for o, k in r.get('cung') or () if hasattr(getattr(o, 'data', None), 'vertices')]}, ten=x.ten)      # điểm mốc rỗng, chữ... không có da để đo
def _lay_dt(D, ten, loai, s, **bo):
    try: return D.lay(ten, so_do=s.so_do(loai), **bo)
    except IndexError: return D.lay(ten, loai, **bo)      # thân thiếu khớp để đo: lấy góc của thân mẫu, khớp không có thì bỏ qua
def _do_doi(X, l):
    """Động tác không lặp mà lúc xong cả hai bàn chân (con không chân: cả thân) đã ở chỗ khác: (độ dời (sang trái, tới trước) theo bề dài chân, các kênh để đo đã đi được bao xa), còn lại None."""
    dt = l.dt; khoa = (l.t0, l.t1, l.bpm, l.to)
    if getattr(l, '_nho_doi', (None,))[0] == khoa: return l._nho_doi[1]
    ra = None; ds = [c for c in X.chi.values() if c.loai == 'chan' and c.goc == X.vai_tro['hong']]; ks = ['chan_'+c.ten[-1] for c in ds]
    if not getattr(dt, 'lap', False) and not l.chi and l.to == 1 and l.pha is None and not getattr(dt, 'dich', None) and l.t1 < 1e3 and 'hong' in dt.duong and all(k in dt.duong for k in ks):
        x = l.nhip(A([l.t0, l.t1])); H = dt.lay('hong', x)[1, :2]
        if ds and not getattr(X, 'chan_them', ()):
            C = A([dt.lay(k, x)[1, :2]*(c.ben, 1) for k, c in zip(ks, ds)]); D = C.mean(0); d = np.linalg.norm(D)
            if d > .3 and (C@D/d).min() > .3 and (X.kieu == 'bon_chan' or H@D/d > .2): ra = D, ks if X.kieu == 'bon_chan' else ['hong']
        elif np.linalg.norm(H) > .6: ra = H, ['hong']      # nhện, bọ: bàn chân không có kênh dời riêng, đi theo gốc
    l._nho_doi = khoa, ra; return ra


def self_di(dt): return bool(getattr(dt, 'lap', False)) and math.hypot(*(getattr(dt, 'di', None) or (0, 0))[:2]) > .05
def _dung_len(dt):
    import copy
    q = copy.copy(dt); q.khoa = [(t, dict(p, dung=A((1.,)))) for t, p in dt.khoa]; q._lap(); return q
def _guong_dt(dt, X):
    import copy
    if isinstance(dt, nv_ghep.KenhDT): import dong_tac; return nv_ghep.kenh_tu_dt(X, dong_tac.guong_xong({'cham': (), 'nut': {}, **dt.dt}))      # động tác thư viện: lật từ góc khớp
    q = copy.copy(dt); q.khoa = [(t, guong(p)) for t, p in dt.khoa]; q._lap(); return q


class _Than:
    """Khối bao cho máy quay, đo từ dáng đứng (tay buông)."""
    def __init__(s, nv):
        from may_quay import _bao_loi as bl
        V = nv._V; X, co = nv.X, nv.co; r = X.do['vai_x']*co*1.9+.05; V = V[abs(V[:, 0]) < r]; s.lo, s.hi = V.min(0), V.max(0); s.dai, s.rong, s.cao = s.hi[1]-s.lo[1], s.hi[0]-s.lo[0], s.hi[2]; c = X.tam_dau*co; k = X.co_mat*co; D = V[V[:, 2] > c[2]-1.0*k]; Mx = D[D[:, 1] < c[1]]; m = X.mat; N = np.concatenate([m['c']*co*(sg, 1, 1)+HUONG_CAU*m['r']*co for sg in (1, -1)]); N = np.concatenate([N, A([(0, N[:, 1].min(), X.mieng_z*co-.45*k), (0, N[:, 1].min(), m['c'][2]*co+.75*k)])])      # sát mặt vẫn thấy từ trán tới cằm
        s.than, s.tren, s.mat, s.nhin = bl(V), bl(V[V[:, 2] > X.D[X.vai_tro['nguc']][2]*co]), bl(Mx if len(Mx) > 8 else D), bl(N); y = N[:, 1].min(); e = m['c']*co; s.diem = A([(0, y, e[2]), (e[0], y, e[2]), (-e[0], y, e[2]), (0, y, X.mieng_z*co)]); s.giua = lambda q: (getattr(s, q).min(0)+getattr(s, q).max(0))/2
    def ra(s, tam, h):
        with np.errstate(divide='ignore', invalid='ignore'): t = np.where(h > 0, (s.hi-tam)/h, np.where(h < 0, (s.lo-tam)/h, np.inf))
        return np.maximum(t.min(-1), 0)
_g = np.arange(24)+.5; HUONG_CAU = np.stack([np.sin(np.arccos(1-2*_g/24))*np.cos(2.4*_g), np.sin(np.arccos(1-2*_g/24))*np.sin(2.4*_g), 1-2*_g/24], 1)


def _o_cup(o):
    """Thêm khoá hình "cup" cho cây ô: các nan gập xuôi theo cán. Lúc dựng, cán ô nằm dọc trục y, tán ở phía -y."""
    if o.data.shape_keys: return o
    if o.data.users > 1: o.data = o.data.copy()
    V = nv_ghep._dinh(o, np.eye(4)); y = -V[:, 1]; h = np.ptp(y)/.92; z0 = y.max()-.775*h; z = (y-z0)/h; th = z > .5; tren = V[y > z0+.765*h].mean(0); ro = (V-tren)*(1, 0, 1)/h; l = np.linalg.norm(ro, axis=1); k = th & (l > .012)
    day = z-(.74-.20*np.clip(l/.5, 0, 1)**2.1); l2 = .010+.05*l+.25*np.clip(day, -.02, .02); W = V.copy(); W[k] = tren*(1, 0, 1)+(ro/np.maximum(l, 1e-6)[:, None]*l2[:, None]*h)[k]; W[k, 1] = -(z0+h*(.74-.93*l[k]))
    o.shape_key_add(name='Goc'); q = o.shape_key_add(name='cup'); q.data.foreach_set('co', W.astype('f').ravel()); return o
def _tay_cam(b, loai, t0, t1):
    """Tay cầm đồ lúc không diễn gì: đồ thường thì buông bên hông, ô thì dựng đứng che đầu."""
    o = loai == 'o'; d = DongTac('cam_o' if o else 'cam_thap', 4, {q: {'tay_'+b: (.30+c, .46, .02) if o else (.26+c, .16+c, -.86), 'long_'+b: (-1, .1, 0), 'khuyu_'+b: 0, 'gap_'+b: (0, 0), **({'huong_'+b: (0, 1, .05)} if o else {})} for q, c in ((0, 0), (2, .02 if o else .05))}, lap=True)
    return Lop(d, t0, t1, 60, .45, .5, chi=[k+'_'+b for k in ('tay', 'khuyu', 'long', 'gap', 'huong', 'vai')])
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


# ───────────────────────── nhảy theo nhạc, đội hình, hát ─────────────────────────
def _nhac_cua(phim, nhac):
    """Tên âm trong phim (kho, tự tạo, có sẵn) hoặc đường dẫn tệp -> dữ liệu nhịp."""
    import nhay_mua as N, am_thanh as AT
    kho = phim.__dict__.setdefault('_nhip_kho', {})
    if nhac not in kho:
        if os.path.splitext(str(nhac))[1] and nhac not in phim._mon: nguon = _tim_tep(nhac)
        elif nhac in phim._mon: nguon = _tim_tep(str(phim._mon[nhac].get('tep') or nhac+'.wav'))
        else: ct = phim._tao.get(nhac) or AT.CO_SAN[phim._ten_am(nhac)]; nguon = (np.asarray(AT.tao({**ct, 'gia_tri': {**(ct.get('gia_tri') or {}), 'dai': phim.giay}} if ct.get('loai') == 'nhac' else ct, 48000), float), 48000)
        kho[nhac] = N.bat_nhip(nguon)
    return kho[nhac]


def nhay(phim, dieu, ds, t=0., den=None, nhac=None, lech=0., cach=None):
    """Một hoặc nhiều diễn viên cùng nhảy một điệu. nhac: bài nhạc đang mở từ giây t thì bước rơi đúng nhịp, chỗ cao trào nhảy mạnh. lech: mỗi người trễ bao nhiêu nhịp. Trả về giây xong."""
    import nhay_mua as N
    if dieu not in N.DIEU: raise _loi(dieu, list(N.DIEU), 'điệu nhảy')
    ds = list(ds) if isinstance(ds, (list, tuple)) else [ds]; t = _so(t, 'thời điểm'); den = phim.giay+.5 if den is None else _so(den, 'den')
    nhac = getattr(nhac, 'nhip', nhac)      # đưa thẳng kết quả của p.hat cũng được
    nh = nhac if isinstance(nhac, dict) else _nhac_cua(phim, nhac) if nhac else None
    if nh is not None and nh.get('tin', 1) < .25: phim._nhac_loi(f"không nghe rõ nhịp của '{nhac}' nên nhảy theo nhịp gần đúng")
    for i, x in enumerate(ds):
        x.cat.append((t, den))
        if not x.ghep: x.lam(t, N.kenh(N.nhay(dieu, N.so_do_xuong(x.X))), den=den); continue
        sd = N.so_do_tu(x.t.r['khop'], vay=x.t.r.get('vay')); dt = N.nhay_theo_nhac(dieu, nh, so_do=sd) if nh and nh.get('bpm') else N.nhay(dieu, sd); kc = nv_ghep.kenh_tu_dt(x.X, dt); le = _so(lech, 'lech')*i
        pha = (lambda T, dt=dt, le=le: np.maximum(N.nhip_tai(dt, np.asarray(T)-t)-le, 0)) if nh and nh.get('bpm') else None; x.lenh.append(Lop(kc, t, den, dt['bpm'], .4, .5, nhip0=-le, pha=pha)); x._kq = None
        for nut, m in (dt.get('nut') or {}).items():
            if nut not in ('ham', 'tron') and len(m) > 1: g = N.nhip_tai(dt, np.arange(0, den-t, .1)) if pha else np.arange(0, den-t, .1)*dt['bpm']/60; v = np.interp(np.mod(np.maximum(g-le, 0), dt['dai']), [q[0] for q in m], [q[1] for q in m]); x._them_nut(nut, [(t+.1*j, .6*float(u)) for j, u in enumerate(v)])
    return den


def dang_hat(phim, x, t, het, nhip=None):
    """Dáng người đang hát từ giây t tới het: micro đưa lên miệng; chưa có động tác gì thì đung đưa, đưa tay theo câu hát."""
    x._kq = None; x.hat_.append((t, het)); nh = nhip if isinstance(nhip, dict) else None
    if x.ghep and x.X.kieu == 'hai_chan' and 'tay_T' in x.X.chi and not any(l.t0 <= t+.5 and l.t1 >= t+1 for l in x.lenh) and not any(d['t'] < het and d['den'] > t for d in x._xep_di()):
        giu = list(x.cat); so = len(x.lenh); nhay(phim, 'mua_mem', x, max(0., t-.05), het, nhac=nh); x.cat = giu
        for l in x.lenh[so:]: l.to = .5
        for _, b, loai in x.cam_do:      # chỉ micro mới đưa lên miệng; tay cầm đồ khác buông thấp bên hông, ô thì che trên đầu, tay kia múa
            if loai in ('mic', 'dan_ghita'): continue
            for l in x.lenh[so:]: l.dt = _bo_tay(l.dt, b)      # điệu đung đưa không kéo tay này
            x.lenh.append(_tay_cam(b, loai, max(0., t-.04), het))


def hat(phim, x, t, tep, loi=None, tieng=True):
    """Hát nhép theo tệp giọng hát hoặc bài hát có sẵn. tieng=False: người khác trong nhóm đã phát tiếng rồi. Trả về (giây xong, tên tệp để nhảy theo). App tự hát thì xem hat_phim.py."""
    import hat as H
    t = _so(t, 'thời điểm'); f = _tim_tep(str(phim._mon[tep].get('tep') or tep+'.wav')) if tep in phim._mon else _tim_tep(tep); k = H.nhep(f, loi=loi)      # mã am_... trong Kho hoặc tên tệp
    for nut, m in k['nut'].items():
        if m: x._them_nut(nut, [(t+float(a), float(b)*(.85 if nut == 'ham' else 1)) for a, b in m])
    het = t+max([m[-1][0] for m in k['nut'].values() if m], default=1.); dau = next((float(q) for q, v in k['nut'].get('ham') or [] if v > .2), 0.)
    dang_hat(phim, x, t if dau < 8 else t+dau-2.5, het, k.get('nhip'))      # dạo nhạc dài thì gần tới lúc có giọng mới đưa micro lên
    if tieng: phim.tieng.append((max(0., t), f))
    if tieng and dau > 1.5: canh_bao(f'bài hát dạo nhạc, tới giây {t+dau:.1f} mới có giọng: cú cận mặt đang hát nên đặt từ lúc đó')
    return round(het, 3), f


# ───────────────────────── làm chung: bắt tay, ôm, khiêu vũ, cầm cốc, ngồi ghế... ─────────────────────────
def _giai_chung(ten, than, ts):
    """Giải một tương tác rồi nhớ lại: thử hàng trăm chỗ đặt tay mất vài giây, mà kết quả chỉ tùy thân hai người và ts, không tùy giờ hay chỗ đứng trong phim."""
    import types, tuong_tac as TT, kho_tinh
    def giai(): k = TT.tao(ten, *than, **ts); return dict(dai=k.dai, bpm=k.bpm, chan_dat=list(k.chan_dat), vat=k.vat, dts=k.nuong(), duong_vat=k.nuong_vat(), vat_dau={v: k.vat_tai(v, 0) for v in k.vat}, thay=(getattr(k, 'ghi_chu', None) or {}).get('thay'))
    r = kho_tinh.nho(f'chung_{ten}', 'tuong_tac', (ten, [{a: b for a, b in vars(x).items() if a != 'ten'} for x in than], ts), giai)
    return types.SimpleNamespace(**r, nv=than, vat_tai=lambda v, t: r['vat_dau'][v])      # đủ cho TT.dung_vat


def tuong_tac(phim, ten, t, a, b=None, **ts):
    """Hai (hoặc một) diễn viên làm chung một động tác, tay chạm đúng chỗ. a đứng yên tại chỗ của mình, b tự đi tới. Trả về giây xong."""
    import tuong_tac as TT
    if ten not in TT.TUONG_TAC: raise _loi(ten, list(TT.TUONG_TAC), 'tương tác')
    ds = [x for x in (a, b) if x is not None]; can_ = TT.TUONG_TAC[ten][1]; t = _so(t, 'thời điểm')
    if len(ds) != can_: raise ValueError(f"'{ten}' cần {can_} nhân vật, đang có {len(ds)}")
    for x in ds:
        if not getattr(x, 'ghep', False) or x.X.kieu != 'hai_chan' or 'tay_T' not in x.X.chi: raise ValueError(f'{x.ten} không có đủ hai tay hai chân để {ten}')
    if len({round(x.co, 3) for x in ds}) > 1 or ds[0].co != 1: raise ValueError('làm chung thì mọi nhân vật phải để co=1')
    for x in ds:
        if not hasattr(x, '_than_tt'): x._than_tt = _than(x)
    k = _giai_chung(ten, [x._than_tt for x in ds], ts); dts = k.dts; thay_ = k.thay
    if thay_: canh_bao(f"{' và '.join(x.ten for x in ds)} không {TT.TUONG_TAC[ten][0].lower()} trọn vẹn được vì vóc dáng, app đổi sang cách gần nhất: {thay_ if isinstance(thay_, str) else ', '.join(map(str, thay_))}")
    giay = k.dai*60/k.bpm; P, h, _, _ = a._vi_tri(t); c0 = dts[0]['cho'][0]; P0 = A(P); f = h-math.radians(c0[3]); Z = quanh(LEN, f); goc = P0-Z@A((c0[1], c0[2], 0.))
    be = [max(TT.nua_vai(x._than_tt), TT.bung_truoc(x._than_tt))+.13 for x in ds]; cho_ = [A(x._vi_tri(t)[0])[:2] for x in ds]
    for i, (x, dt, dung_) in enumerate(zip(ds, dts, k.chan_dat)):
        if not dung_: x.ganh.append((t-.1, t+giay+.1))      # đang được cõng: chân do động tác lo, không tự bước theo đường đi
        kc = nv_ghep.kenh_tu_dt(x.X, dt); nv_ghep.them_dich(x.X, dt, kc); C = A(dt['cho']); W = goc+(C[:, 1:3]@Z[:2, :2].T @ np.eye(2, 3)); 
        ban = max([0., *(d['den'] for d in x._xep_di() if d['t'] < t), *(v[1] for v in x.ke if v[0] < t)]); tranh = (cho_[0], sum(be), f+math.radians(dts[0]['cho'][0][3])+math.pi/2 if np.linalg.norm(W[0, :2]-cho_[0]) < .5*sum(be) else None) if i else (None, 0.); lau = x._giay_toi(_loi_vong(cho_[i], W[0, :2], *tranh)[1])
        if ban and t-ban < .45*lau: canh_bao(f"{x.ten} không kịp đi tới chỗ {ds[0].ten if i else 'mình'} để {TT.TUONG_TAC[ten][0].lower()} ở giây {t:g} vì tới giây {ban:g} mới rảnh, sẽ thấy lướt đi; đặt tương tác từ giây {ban+lau:.1f} trở đi, hoặc cho hai người đứng gần nhau hơn")
        x.ke.append((t, t+giay, W[:, :2], np.radians(C[:, 3])+f, t+C[:, 0]*60/k.bpm, dict(tranh=tranh, ban=bool(ban), voi=ds[0] if i else None, hai=len(ds) == 2, ten=ten, lau=lau))); x.cat.append((t, t+giay, True)); x.lenh.append(Lop(kc, t-.18, t+giay+.12, k.bpm, .75, .7, pha=lambda q: (q-t)*k.bpm/60)); x._kq = None      # rời việc đang làm (múa, cầm micro) sớm và thong thả, xong trước lúc chạm như cũ; hết thì cũng về từ từ
        for nut, m in (dt.get('nut') or {}).items(): x._them_nut(nut, [(t+q[0]*60/k.bpm, q[1]) for q in m])
    if len(ds) == 2 and ten in ('khieu_vu', 'om', 'dap_tay', 'cong', 'dau_vo'):      # xong thì mỗi người lùi nửa bước, không đứng dính nhau
        D = ds[1].ke[-1][2][-1]-ds[0].ke[-1][2][-1]; l = float(np.linalg.norm(D)); can_l = .55*(ds[0].X.do['vai_x']+ds[1].X.do['vai_x'])*2+.35
        if ten == 'cong': h_ = float(C[-1, 3]); ds[1].lui.append((t+giay, -A((math.sin(math.radians(h_)+f), -math.cos(math.radians(h_)+f)))*can_l))      # cõng thì hai người chung một chỗ: thả xuống sau lưng
        elif .02 < l < can_l:
            for x, sg in zip(ds, (-1, 1)): x.lui.append((t+giay, D/l*sg*(can_l-l)/2))
    gio = np.arange(round(phim.giay*F_)+3)/F_-1/F_
    vat = TT.dung_vat(k, phim.cot, dat=False)
    for tv, duong in k.duong_vat.items():
        o = vat[tv]; o.rotation_mode = 'QUATERNION'
        if tv == 'tuong': a.tuong_.append((goc+Z@A(duong[0][1], float), Z@A((0, -1., 0))))
        m = t+A([q[0] for q in duong])*60/k.bpm; X_ = goc+A([q[1] for q in duong])@Z.T; Q = quat(Z@tu_quat(A([q[2] for q in duong]))); ghi_khoa(o, 'location', np.stack([np.interp(gio, m, X_[:, j]) for j in range(3)], 1)); ghi_khoa(o, 'rotation_quaternion', chuan(np.stack([np.interp(gio, m, Q[:, j]) for j in range(4)], 1)))
        if tv in ('coc', 'qua') and duong[-1][1][2]-duong[0][1][2] > .05: ghi_khoa(o, 'scale', np.repeat(np.maximum(1-muot((gio-t-giay+.15)/.25), 1e-3)[:, None], 3, 1))      # làm xong thì cất, không để cốc lơ lửng khi tay đã buông
    return round(t+giay, 3)


# ───────────────────────── tựa nhau: nhiều con nằm, ngồi dựa vào nhau ─────────────────────────
Phim.tua_nhau = TN.tua_nhau      # p.tua_nhau(t, [con to, con nhỏ...], kieu='goi_dau', den=8)
