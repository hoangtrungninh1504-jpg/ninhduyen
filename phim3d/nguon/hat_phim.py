"""Lệnh p.hat của phim: một người, một xe hay cả nhóm hát một bài có giai điệu và nhạc đệm, miệng khớp từng chữ. Phần soạn bài và tiếng hát nằm ở hat.py."""
import json, os, re, zlib


class Xong(float):
    """Giây hát xong, dùng như số thường. cau: [(từ, tới, câu)]; nhip: nhịp của bài, đưa cho p.nhay(nhac=...)."""
    cau, nhip, tu = (), None, 0.


def _dang_mieng(phim, x, t, nut, het):
    """Đặt khẩu hình hát cho một nhân vật: diễn viên có tay chân thì qua nút mặt, xe và thú thì như lúc nói."""
    if getattr(x, 'la_nguoi', False):
        for ten, m in nut.items():
            if m: x._them_nut(ten, [(t+float(a), float(b)*(.85 if ten == 'ham' else 1)) for a, b in m])
        x._kq = None
    else: o = x._mat(False); k = lambda ten, s: [(t, 0.)]+[(t+float(a), float(b)*s) for a, b in nut.get(ten) or []]+[(het, 0.)]; x._them_loi(o, t, het, k('ham', .9), k('tron', 1.))


def hat(phim, nv, t, tep=None, loi=None, bai=None, giong=None, den=None, kieu=None):
    import dien_vien as D, hat as H, phan_canh
    so, canh_bao = D._so, D.canh_bao; ds = list(nv) if isinstance(nv, (list, tuple)) else [nv]; t = so(t, 'thời điểm')
    if not ds or not all(hasattr(x, 'mat') and hasattr(x, 'loi') for x in ds): raise ValueError('p.hat cần nhân vật, hoặc danh sách nhân vật, vd p.hat(na, 1, bai="câu một / câu hai")')
    if not tep and not (bai or loi): bai = ' / '.join(H.BAI_ANH) if phim._anh else 'nang_sang'; canh_bao('p.hat không có lời nên app hát bài có sẵn'+('' if phim._anh else ' "Nắng sáng"')+'. Muốn bài hợp câu chuyện thì đưa lời: bai="câu một / câu hai"')
    if tep and isinstance(tep, str) and not bai and not os.path.splitext(tep)[1] and tep not in phim._mon: raise ValueError(f"không có bài '{tep}' trong phim. Muốn app tự hát thì đưa lời vào bai=...")
    cau, nhip, f = [], None, None
    if tep:
        for x in ds:
            if getattr(x, 'la_nguoi', False): het, f = D.hat(phim, x, t, tep=tep, loi=loi, tieng=x is ds[0])
            else: k = H.nhep(D._tim_tep(str(phim._mon[tep].get('tep') or tep+'.wav')) if tep in phim._mon else D._tim_tep(tep), loi=loi); het = t+max([m[-1][0] for m in k['nut'].values() if m], default=1.); _dang_mieng(phim, x, t, k['nut'], het); f = f or (x is ds[0] and phim.tieng.append((max(0., t), D._tim_tep(str(phim._mon[tep].get('tep') or tep+'.wav')) if tep in phim._mon else D._tim_tep(tep))))
        phim._hat.append((t, float(het))); return Xong(round(float(het), 3))
    import giong_noi as G
    lo = bai or loi; anh = phim._anh and not (isinstance(lo, str) and lo in H.BAI or G.cau_viet(lo if isinstance(lo, str) else ' '.join(map(str, lo)))); het_phim = phim.giay if den is None else min(phim.giay, so(den, 'den')); giay = het_phim-t
    if giay < 3: canh_bao(f'bài hát ở giây {t:g} chỉ còn {max(0, giay):.1f} giây nên chưa kịp thành câu. Cho hát sớm hơn hoặc đổi den, cần ít nhất 3 giây'); giay = 3.
    chon = kieu; kieu = kieu or H.kieu_hop(H.BAI[lo][1] if lo in H.BAI else lo) if isinstance(lo, str) else kieu or H.kieu_hop(lo)
    if anh and not chon: kieu = H.kieu_hop(lo, 'en')
    if kieu not in H.KIEU_DEM: raise ValueError(f"không có kiểu nhạc '{kieu}', chọn trong: {', '.join(H.KIEU_DEM)}")
    b = H.soan_bai(lo, nhip=H.KIEU_DEM[kieu][0], nhanh_nhat=H.KIEU_DEM[kieu][1], giay=giay, **({'ngon_ngu': 'en'} if anh else {})); q = 60/b['nhip']
    if b['bo']: canh_bao(f"bài hát chỉ có {giay:.1f} giây nên bỏ bớt {len(b['bo'])} câu cuối: {' / '.join(b['bo'])}. Cho hát từ sớm hơn, hoặc viết ít câu hơn (mỗi câu 5 đến 7 {'âm tiết' if anh else 'chữ'} cần khoảng 4 giây, bài êm khoảng 5 giây, thêm 3 giây dạo đầu và kết)")
    gi = [giong]*len(ds) if giong and not isinstance(giong, (list, tuple)) else list(giong) if giong else [phim._giong_cua(x) for x in ds]
    them = ['en'] if anh else []
    try:
        nhom = []      # cả nhóm hát: tối đa bốn giọng khác nhau là đủ dày, thêm nữa thì lời nhòe
        for g in gi:
            g = G.chon_giong(g)
            if len(nhom) < 4 and g not in nhom: nhom.append(g)
        if not phim._co_giong(): raise G.LoiGiong('giọng đọc đang tắt hoặc chưa cài')
        f = os.path.join(os.getcwd(), f"hat_{zlib.crc32(json.dumps([lo, kieu, round(giay, 3), nhom, H.PHIEN_BAN, *them], ensure_ascii=False, sort_keys=True).encode()):08x}.wav"); k = H.tu_hat(b, giong=nhom, ra=f, kieu=kieu); nut, chu, nhip = k['nut'], k['chu'], k['nhip']
    except G.LoiGiong as e:      # máy chưa có bộ giọng: vẫn có nhạc, đàn đánh thay giai điệu, miệng theo lời
        canh_bao(f'chưa hát ra tiếng được ({e}), chỉ nhép miệng theo lời'); chu = [(n[0]*q, (n[0]+n[1])*q, n[3]) for n in b['not']]; nut, nhip = H.mieng_tu_chu(chu), H.thong_tin_nhip(b)
        f = os.path.join(os.getcwd(), f"nhac_hat_{zlib.crc32(json.dumps([lo, kieu, round(giay, 3), H.PHIEN_BAN, *them], ensure_ascii=False).encode()):08x}.wav"); H.chi_nhac(b, kieu, f)
    nhieu = [n[4] for n in b['not']]; cau = [(round(t+min(c[0] for c, i in zip(chu, nhieu) if i == j), 2), round(t+max(c[1] for c, i in zip(chu, nhieu) if i == j), 2), H.ghep([c[2] for c, i in zip(chu, nhieu) if i == j])) for j in sorted(set(nhieu))]
    goc = [c.strip(' ,;') for c in (H.BAI[lo][1] if isinstance(lo, str) and lo in H.BAI else re.split(r'[/\n]+', lo) if isinstance(lo, str) else lo) if c.strip()]
    if len(goc) == len(cau)+len(b['bo']): cau = [(a, c, goc[i]) for i, (a, c, _) in enumerate(cau)]      # phụ đề giữ chữ hoa, dấu câu như lời gốc
    het = max(t, min(het_phim, t+b['het']*q+.6)); xong = Xong(round(het, 3)); xong.cau, xong.nhip, xong.tu = cau, nhip, t;
    for x in ds:
        _dang_mieng(phim, x, t, nut, cau[-1][1]+.1)
        if getattr(x, 'la_nguoi', False): D.dang_hat(phim, x, t, cau[-1][1]+.2, nhip)
    if f: phim.tieng.append((max(0., t), f)); phim._hat.append((t, xong))
    phim.__dict__.setdefault('_gio_hat', []).append((t, ds, cau))
    if cau[0][0]-t > 1.5: canh_bao(f'bài hát dạo nhạc, tới giây {cau[0][0]:.1f} mới có giọng, hát tới giây {cau[-1][1]:.1f}: cú cận mặt người hát đặt trong khoảng đó, cú toàn cảnh hay khán giả thì đặt lúc dạo nhạc')
    for a, c, chu_ in cau: phan_canh.ghi_hat(ds[0], ' và '.join(str(x.ten) for x in ds) if len(ds) < 3 else f'{ds[0].ten} và các bạn', a, c, chu_[:1].upper()+chu_[1:], ds)
    return xong
