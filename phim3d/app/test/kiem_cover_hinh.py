"""Tự dựng video có đáp án rồi đo máy mổ hình và bảng điểm bằng số.

    python kiem_cover_hinh.py <thư mục tạm> [tên bài ...]      -> in từng bài, thoát mã 1 nếu có bài hỏng

Hình lấy từ ảnh có sẵn của app, máy quay và nhân vật do chương trình tự cho chạy nên biết chính xác khung nào cắt, máy đi bao nhiêu.
"""
import json, math, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.join(GOC, 'nguon'))
import cover_hinh as H
import cover_cham as C
W, HH = 640, 360
PHONG = os.path.join(GOC, 'app/web/phong/be-vietnam-pro-bold.ttf')
_anh = {}
# bộ ảnh cất riêng cho bài kiểm: ảnh giao diện có vẽ lại thì video thử vẫn như cũ, điểm đo so được với trước
ANH = 'mau_dao_dua mau_dem_trang mau_halloween mau_hoang_hon mau_hoi_xuan mau_pha_le mau_pho_bien mau_pho_dao mau_pho_dem mau_pho_keo mau_pho_tet mau_pho_tuyet mau_rung_dao mau_rung_nam mau_rung_thu mau_rung_tuyet mau_sa_mac mau_xu_keo pho rung'.split()


def nen(i, w=W, h=HH):
    """Ảnh nền thứ i, đủ to để máy lia và phóng mà không lộ mép."""
    ds = [os.path.join(GOC, 'app/test/nen_cover', f'bc-{t}.jpg') for t in ANH]
    if (i, w, h) not in _anh:
        im = Image.open(ds[i % len(ds)]).convert('RGB'); k = max(2.4*w/im.width, 2.4*h/im.height); im = im.resize((round(im.width*k), round(im.height*k)), Image.BICUBIC)
        a = np.asarray(im, np.float32); g = np.random.default_rng(i); n = Image.fromarray((g.random((im.height//24, im.width//24))*255).astype(np.uint8)).resize(im.size, Image.BICUBIC)
        _anh[i, w, h] = Image.fromarray(np.clip(a+(np.asarray(n, np.float32)[..., None]-128)*.22, 0, 255).astype(np.uint8))      # thêm vân để ảnh phóng to không bị trơn
    return _anh[i, w, h]


def khung(i, x=0., y=0., z=1., r=0., w=W, h=HH, nv=None):
    """Khung nhìn: tâm lệch x, y (bề ngang, cao hình; phải và lên là dương), phóng z, xoay r độ (hình xoay thuận kim đồng hồ). nv: [(x, y, cỡ, màu)] nhân vật tròn."""
    im = nen(i, w, h); c, s = math.cos(math.radians(r))/z, math.sin(math.radians(r))/z; cx, cy = im.width/2+x*w, im.height/2-y*h
    o = im.transform((w, h), Image.AFFINE, (c, s, cx-c*w/2-s*h/2, -s, c, cy+s*w/2-c*h/2), Image.BICUBIC)
    for X, Y, k, mau in nv or (): ve_nv(o, X*w, Y*h, k*h, mau)
    return o


def ve_nv(im, x, y, k, mau):
    d = ImageDraw.Draw(im); e = lambda a, b, r, m, r2=None: d.ellipse((x+a*k-r*k, y+b*k-(r2 or r)*k, x+a*k+r*k, y+b*k+(r2 or r)*k), fill=m)
    e(0, .28, .2, mau, .26); e(0, -.12, .2, (250, 214, 180)); e(-.08, -.15, .035, (20, 20, 30)); e(.08, -.15, .035, (20, 20, 30)); e(0, -.26, .19, (90, 50, 30), .09)


def ghi(tep, khungs, fps=24, tieng=None, them=(), w=W, h=HH):
    if os.path.exists(tep): return      # chạy lại trong cùng thư mục thì dùng phim đã dựng
    c = subprocess.Popen([H.tim_ffmpeg(), '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-framerate', str(fps), '-i', 'pipe:0', *(['-i', tieng, '-c:a', 'aac'] if tieng else []), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', *them, tep], stdin=subprocess.PIPE)
    n = 0
    for k in khungs: c.stdin.write(np.asarray(k, np.uint8).tobytes()); n += 1
    c.stdin.close(); assert c.wait() == 0; return n


def ff(*a): subprocess.run([H.tim_ffmpeg(), '-y', '-v', 'error', *a], check=True, stdin=subprocess.DEVNULL)


# ───────────────────────── phim nhiều cú với đủ kiểu chuyển ─────────────────────────
MAY = {'yen': lambda t, T: {}, 'phai': lambda t, T: dict(x=-.3+.6*t/T), 'trai': lambda t, T: dict(x=.2-.4*t/T), 'len': lambda t, T: dict(y=-.2+.4*t/T), 'tien': lambda t, T: dict(z=1.05*1.4**(t/T)), 'lui': lambda t, T: dict(z=1.6*1.4**(-t/T)),
       'xoay': lambda t, T: dict(z=1.2, r=-6+12*t/T), 'rung': lambda t, T: dict(x=.012*math.sin(t*31)+.008*math.sin(t*47+1), y=.014*math.sin(t*37+2)+.007*math.sin(t*53)), 'nhanh': lambda t, T: dict(x=-.55+1.1*t/T)}
DAP_MAY = {'yen': ('dung_yen', 0, 0, 1, 0), 'phai': ('lia', .6, 0, 1, 0), 'trai': ('lia', -.4, 0, 1, 0), 'len': ('lia', 0, .4, 1, 0), 'tien': ('tien', 0, 0, 1.4, 0), 'lui': ('lui', 0, 0, 1/1.4, 0), 'xoay': ('xoay', 0, 0, 1, 12), 'rung': ('rung', 0, 0, 1, 0), 'nhanh': ('lia', 1.1, 0, 1, 0)}


def tron(A, B, k, s, huong):
    """Trộn hình A sang B theo kiểu k, phần s."""
    a, b = np.asarray(A, np.float32), np.asarray(B, np.float32); h, w = a.shape[:2]; y, x = np.mgrid[:h, :w]
    if k == 'hoa': return a+(b-a)*s
    if k in ('den', 'trang'): m = 0. if k == 'den' else 255.; return a+(m-a)*min(1, 2*s) if s < .5 else m+(b-m)*(2*s-1)
    if k == 'quet': q = {'phai': x/w, 'trai': 1-x/w, 'xuong': y/h, 'len': 1-y/h}[huong]; return np.where((q < s)[..., None], b, a)
    if k == 'tron': q = np.hypot(x-w/2, y-h/2)/math.hypot(w/2, h/2); return np.where((q < s)[..., None], b, a)
    if k == 'day': n = int(round(s*w)); return np.concatenate([a, b], 1)[:, n:n+w] if huong == 'trai' else np.concatenate([b, a], 1)[:, w-n:2*w-n]
    if k == 'lia':      # trượt nhòe rồi cắt ở giữa rồi trượt nhòe tiếp
        u = 2*s if s < .5 else 2-2*s; v = .5*u**2.2; q = a if s < .5 else b; n = int(v*w)*(1 if s < .5 else -1); l = max(1, int(.3*u*w)); q = np.roll(q, -n, 1); cs = np.cumsum(np.concatenate([q[:, -l:], q], 1), 1); return (cs[:, l:]-cs[:, :-l])/l


def phim_cu(cus, fps, nhieu=0., w=W, h=HH, chu=()):
    """cus: [(ảnh, giây, máy, chuyển vào, giây chuyển, hướng)]. Trả về khung và đáp án (khung bắt đầu mỗi cú là giữa chỗ chuyển)."""
    dau, t = [], 0
    for c in cus: dau.append(t); t += round(c[1]*fps)
    tong = t; dap = [dict(khung=dau[i], kieu=c[3], huong=c[5] if len(c) > 5 else '', may=c[2]) for i, c in enumerate(cus)]; g = np.random.default_rng(5)
    def cua(i, f):
        a, giay, may, *_ = cus[i]; T = giay; tt = (f-dau[i])/fps; nv = [(.35+.12*math.sin(tt*1.7+i), .62+.02*math.sin(tt*9), .5, (200, 60+20*i % 150, 70)), (.7+.05*math.cos(tt*2+i), .66, .42, (60, 90, 200))]
        return khung(a, **MAY[may](min(max(tt, -.8), T+.8), T), w=w, h=h, nv=nv)
    def sinh():
        for f in range(tong):
            i = max(j for j in range(len(cus)) if dau[j] <= f); im = None
            for j in (i, i+1):      # đang trong lúc chuyển vào cú j?
                if j < 1 or j >= len(cus) or cus[j][3] == 'cat': continue
                n = round(cus[j][4]*fps); s = (f-dau[j]+n/2)/n
                if 0 < s < 1: im = tron(cua(j-1, f), cua(j, f), cus[j][3], s, cus[j][5] if len(cus[j]) > 5 else ''); break
            im = np.asarray(im if im is not None else cua(i, f), np.float32)
            if nhieu: im = im+g.normal(0, nhieu, im.shape)
            im = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))
            for t0, t1, s, x, y, co in chu:
                if t0 <= f < t1: ImageDraw.Draw(im).text((x*w, y*h), s, font=ImageFont.truetype(PHONG, round(co*h)), fill='white', stroke_width=max(1, round(co*h/12)), stroke_fill='black')
            yield im
    return sinh(), dap, tong


def so_cat(hinh, dap, lech=2):
    """So chỗ cắt đo được với đáp án: đúng, sót, thừa, lệch lớn nhất."""
    a = [c['khung_tu'] for c in hinh['cu']][1:]; con = list(a); sot, xa, kieu = [], 0, []
    for d in dap[1:]:
        if not con: sot.append(d); continue
        j = min(con, key=lambda x: abs(x-d['khung'])); cho = lech if d['kieu'] in ('cat', 'lia') else max(lech, 4)
        if abs(j-d['khung']) > cho: sot.append(d); continue
        con.remove(j); xa = max(xa, abs(j-d['khung'])); c = hinh['cu'][a.index(j)+1]; mong = 'lia' if d['kieu'] == 'day' else d['kieu']
        if c['chuyen'] != mong or (d['huong'] and c.get('chuyen_ct', {}).get('huong') != d['huong']): kieu.append((d['khung'], d['kieu'], d['huong'], c['chuyen'], c.get('chuyen_ct', {}).get('huong')))
    return dict(sot=[(d['khung'], d['kieu']) for d in sot], thua=con, xa=xa, sai_kieu=kieu)


BAI = {}
def bai(f): BAI[f.__name__] = f; return f


def mo(tep, d, **k): return H.mo_hinh_video(tep, os.path.join(d, 'ra_'+os.path.basename(tep).split('.')[0]), bao_=lambda **k: None, **k)


@bai
def cat_thang(d):
    """Cắt thẳng xen đủ kiểu máy quay, có nhiễu hạt."""
    ds = ['yen', 'phai', 'tien', 'rung', 'len', 'lui', 'xoay', 'trai', 'nhanh', 'yen']; k, dap, n = phim_cu([(i*3+1, 1.2+.31*(i % 4), m, 'cat', 0) for i, m in enumerate(ds)], 24, 4)
    ghi(f'{d}/cat.mp4', k); h = mo(f'{d}/cat.mp4', d, chu=False); r = so_cat(h, dap, 0); print('  ', r); assert not r['sot'] and not r['thua'] and r['xa'] == 0 and not r['sai_kieu']
    assert h['so_khung'] == n
    for c, a in zip(h['cu'], dap):
        g, m = DAP_MAY[a['may']], c['may']; T = (c['den']-c['tu']); tl = 1-1/(T*24); print('  ', a['may'], m)
        assert m['kieu'] == g[0], (a['may'], m); assert abs(m['dx']-g[1]*tl) < .03+.08*abs(g[1]) and abs(m['dy']-g[2]*tl) < .03+.08*abs(g[2]) and abs(math.log(m['zoom'])-math.log(g[3])*tl) < .04 and abs(m['xoay']-g[4]*tl) < 1.2, (a['may'], m)


@bai
def chuyen_canh(d):
    """Hòa mờ, tối dần, trắng, quét bốn hướng, vòng tròn, đẩy, lia nhanh."""
    ds = [('yen', 'cat', 0, ''), ('phai', 'hoa', .6, ''), ('yen', 'den', .8, ''), ('tien', 'quet', .6, 'phai'), ('yen', 'quet', .5, 'trai'), ('trai', 'hoa', 1.2, ''), ('yen', 'quet', .6, 'len'), ('rung', 'trang', .6, ''), ('yen', 'tron', .8, ''), ('yen', 'day', .5, 'trai'), ('phai', 'lia', .5, ''), ('yen', 'quet', .6, 'xuong'), ('yen', 'day', .6, 'phai'), ('yen', 'hoa', .4, '')]
    sai = 0
    for hat, fps in ((0, 24), (11, 30)):
        k, dap, n = phim_cu([(i*3+hat, 2., *m) for i, m in enumerate(ds)], fps, 2); ghi(f'{d}/chuyen{hat}.mp4', k, fps); h = mo(f'{d}/chuyen{hat}.mp4', d, chu=False, anh=False); r = so_cat(h, dap); print('  ', r)
        assert not r['sot'] and not r['thua']; sai += len(r['sai_kieu'])
    assert sai <= 2, sai


@bai
def cat_tron_khung(d):
    """Phim đổi kiểu quét hay tốc độ khung: chỗ cắt bị trộn vào một khung, hai cú cùng tông và máy rung; người cử động mạnh thì không báo nhầm."""
    dau = [0, 40, 85, 130, 170]; n = 210
    def cua(i, f):      # mọi cú cùng một nền, chỉ khác chỗ đứng và nhân vật, nên độ tụt ở chỗ cắt nhỏ
        t = f/24; return np.asarray(khung(5, x=.35*(i % 2)+.02*math.sin(t*19+i), y=.03*math.sin(t*23), z=1.25+.25*(i % 3), nv=[(.3+.4*(i % 2)+.10*math.sin(t*7), .55+.08*math.sin(t*11), .9, ((210, 60, 50), (60, 90, 200), (70, 170, 80))[i % 3])]), np.float32)
    def sinh():
        for f in range(n):
            i = max(j for j in range(5) if dau[j] <= f); im = cua(i, f)
            if i and f == dau[i]: im = (cua(i-1, f)+im)/2
            yield np.clip(im, 0, 255).astype(np.uint8)
    ghi(f'{d}/tronkhung.mp4', sinh()); h = mo(f'{d}/tronkhung.mp4', d, chu=False, anh=False); a = [(c['khung_tu'], c['chuyen']) for c in h['cu']][1:]; print('  ', a)
    assert len(a) == 4 and all(abs(x-y) <= 1 and k == 'cat' for (x, k), y in zip(a, dau[1:])), a


@bai
def khong_cat(d):
    """Chớp sáng, khung lỗi, máy rung mạnh, máy lia nhanh rồi dừng, nhân vật to chạy ngang: không được báo là cắt."""
    def sinh():
        for f in range(24*10):
            t = f/24
            if t < 2: im = khung(2, **MAY['rung'](t*1.5, 2))
            elif t < 4: im = khung(2, x=.02*math.sin(t*40), y=.02*math.sin(t*33))
            elif t < 6: u = min(1, max(0, (t-4.5)/.6)); im = khung(2, x=.5*u*u*(3-2*u))
            elif t < 8: im = khung(2, x=.5, nv=[(-.5+2*(t-6)/1.4, .5, 1.3, (220, 60, 40))])
            else: im = khung(2, x=.5, z=1+.5*(t-8)/2)
            a = np.asarray(im, np.float32)
            if f in (30, 31): a = a*.25+255*.75
            if f == 60: a = a*.05+250
            if f in (110+40, 113+40): a = a*.4+255*.6
            yield np.clip(a, 0, 255).astype(np.uint8)
    ghi(f'{d}/khong.mp4', sinh()); h = mo(f'{d}/khong.mp4', d, chu=False, anh=False); print('  ', [(c['khung_tu'], c['chuyen']) for c in h['cu']], h['cu'][0].get('chop')); assert len(h['cu']) == 1 and len(h['cu'][0].get('chop', [])) >= 3


@bai
def giong_nhau(d):
    """Hai cú cùng chỗ, chỉ khác cỡ hình: vẫn phải thấy chỗ cắt."""
    def sinh():
        for f in range(120): t = f/24; yield khung(5, z=1.1 if f < 50 else 1.45 if f < 90 else 1.2, x=0 if f < 90 else .15, nv=[(.5, .6, .5 if f < 50 else .66, (200, 60, 70))])
    ghi(f'{d}/giong.mp4', sinh()); h = mo(f'{d}/giong.mp4', d, chu=False, anh=False); a = [c['khung_tu'] for c in h['cu']]; print('  ', a); assert a == [0, 50, 90]


@bai
def tep_la(d):
    """Quay dọc bằng thẻ xoay, tốc độ khung thay đổi, HDR, không tiếng, bị cắt cụt, không phải video, nhiều khung mỗi giây."""
    ds = [(1, 1.5, 'yen', 'cat', 0), (4, 1.5, 'phai', 'cat', 0), (9, 1.5, 'tien', 'cat', 0), (12, 1.5, 'yen', 'cat', 0)]
    k, dap, n = phim_cu(ds, 30); ghi(f'{d}/goc.mp4', k, 30, them=('-g', '15')); g = f'{d}/goc.mp4'
    ff('-display_rotation', '90', '-i', g, '-c', 'copy', f'{d}/xoay.mp4'); h = mo(f'{d}/xoay.mp4', d); print('   xoay', h['rong'], h['cao'], [c['khung_tu'] for c in h['cu']]); assert (h['rong'], h['cao']) == (360, 640) and [c['khung_tu'] for c in h['cu']] == [0, 45, 90, 135]; assert Image.open(f'{d}/ra_xoay/cu/01.jpg').size[0] < Image.open(f'{d}/ra_xoay/cu/01.jpg').size[1]
    ff('-i', g, '-vf', "select='not(between(mod(n,10),3,5)*lt(n,90))'", '-fps_mode', 'vfr', f'{d}/vfr.mp4'); h = mo(f'{d}/vfr.mp4', d, chu=False); print('   vfr', h['fps'], h.get('toc_do_thay_doi'), [c['tu'] for c in h['cu']]); assert h.get('toc_do_thay_doi') and all(abs(c['tu']-t) < .07 for c, t in zip(h['cu'], (0, 1.5, 3, 4.5))) and len(h['cu']) == 4
    ff('-i', g, '-vf', 'format=yuv420p10le,setparams=color_primaries=bt2020:color_trc=smpte2084:colorspace=bt2020nc', '-c:v', 'libx265', '-x265-params', 'log-level=error', '-tag:v', 'hvc1', f'{d}/hdr.mp4'); h = mo(f'{d}/hdr.mp4', d, chu=False); print('   hdr', h.get('hdr'), [c['khung_tu'] for c in h['cu']], h['ghi_chu']); assert h.get('hdr') and len(h['cu']) == 4
    b = open(g, 'rb').read(); open(f'{d}/cut.mp4', 'wb').write(b[:len(b)//2]); open(f'{d}/chu.mp4', 'w').write('#EXTM3U\n#EXTINF:1,\nfile:///etc/passwd\n'*30); open(f'{d}/rong.mp4', 'wb').close()
    ff('-f', 'lavfi', '-i', 'sine=d=2', f'{d}/tieng.m4a')
    for t in ('cut.mp4', 'chu.mp4', 'rong.mp4', 'tieng.m4a', 'khong_co.mp4'):
        try: mo(f'{d}/{t}', d); assert False, t
        except H.LoiVideo as e: print('  ', t, '->', e)
    ff('-i', g, '-c', 'copy', f'{d}/ts.ts'); x = bytearray(open(f'{d}/ts.ts', 'rb').read()); r = np.random.default_rng(3)
    for i in r.integers(len(x)//4, len(x)*3//4, 25): x[i:i+40] = bytes(r.integers(0, 255, 40, np.uint8))
    open(f'{d}/hong.ts', 'wb').write(x); h = mo(f'{d}/hong.ts', d, chu=False); print('   hỏng giữa', h['dai'], [c['tu'] for c in h['cu']], h['ghi_chu']); assert h['dai'] > 4
    ff('-i', g, '-c', 'copy', f'{d}/cat.mkv'); b = open(f'{d}/cat.mkv', 'rb').read(); open(f'{d}/cut.mkv', 'wb').write(b[:len(b)*6//10]); h = mo(f'{d}/cut.mkv', d, chu=False); print('   mkv cụt', h['dai'], h['ghi_chu']); assert h['dai'] > 1.5
    ff('-i', g, '-vf', 'minterpolate=fps=120:mi_mode=dup', f'{d}/nhanh.mp4'); h = mo(f'{d}/nhanh.mp4', d, chu=False); print('   120 hình', h['fps'], [c['tu'] for c in h['cu']]); assert h['fps'] <= 60.1 and len(h['cu']) == 4 and all(abs(c['tu']-t) < .04 for c, t in zip(h['cu'], (0, 1.5, 3, 4.5)))


@bai
def chu_hien(d):
    """Chữ hiện, tắt đúng lúc, đúng chỗ."""
    chu = [(20, 60, 'Chào mừng bạn đến với phố Tết', .12, .82, .07), (60, 100, 'Đừng quên đăng ký kênh nhé!', .14, .82, .07), (48, 130, 'SIÊU HOT', .3, .1, .14)]
    k, dap, n = phim_cu([(3, 2., 'phai', 'cat', 0), (8, 2., 'yen', 'cat', 0), (14, 2., 'tien', 'cat', 0)], 24, 0, chu=chu); ghi(f'{d}/chu_h.mp4', k); h = mo(f'{d}/chu_h.mp4', d)
    ds = {(q['tu'], q['noi_dung']): q for c in h['cu'] for q in c['chu']}.values(); co = H.DocChu().o is not None; print('   bộ đọc chữ:', co)
    for q in ds: print('  ', q)
    dung = 0
    for t0, t1, s, x, y, c in chu:
        g = [q for q in ds if abs(q['vi_tri']['y']+q['vi_tri']['cao']/2-y-c*.6) < .06]
        dung += any(abs(q['tu']*24-t0) <= 2 and abs(q['den']*24-t1) <= 2 for q in g)
    print('   đúng giờ hiện và tắt:', dung, '/ 3', '| tất cả', len(ds)); gan = sum(any(abs(q['tu']*24-t0) <= 5 and abs(q['den']*24-t1) <= 5 for q in ds) for t0, t1, *_ in chu); assert (dung == 3 and len(ds) == 3) if co else gan >= 2      # không có bộ đọc chữ thì chỉ đo được áng chừng


@bai
def doc_nhanh(d):
    """Video dọc 60 hình mỗi giây, cú rất ngắn, chữ nhảy từng tiếng như phim ngắn trên điện thoại."""
    w, h, ds = 270, 480, [(1, .4, 'rung', 'cat', 0), (6, .25, 'yen', 'cat', 0), (11, .5, 'tien', 'cat', 0), (16, .3, 'phai', 'cat', 0), (21, .8, 'yen', 'cat', 0), (3, .9, 'len', 'hoa', .3), (9, .6, 'yen', 'cat', 0)]
    k, dap, n = phim_cu(ds, 60, 3, w, h, chu=[(20+i*18, 38+i*18, t, .2, .55, .05) for i, t in enumerate(('NHÌN', 'KÌA', 'ĐẸP', 'QUÁ'))]); ghi(f'{d}/doc.mp4', k, 60, w=w, h=h); q = mo(f'{d}/doc.mp4', d); r = so_cat(q, dap, 1); print('  ', r, q['rong'], q['cao'], q['fps'])
    assert (q['rong'], q['cao'], q['fps']) == (w, h, 60) and not r['sot'] and not r['thua'] and not r['sai_kieu'] and all(c['anh'] for c in q['cu']); print('  ', [(x['tu'], x['noi_dung'], x['kieu']) for c in q['cu'] for x in c['chu']])


@bai
def tep_hiem(d):
    """Tốc độ hình lẻ, trình chiếu một hình mỗi giây, cú cuối chỉ ba khung, một khung, hinh.json sửa tay, phim đen một nửa."""
    ds = [(2, 1.2, 'phai', 'cat', 0), (8, 1., 'yen', 'cat', 0), (13, .1, 'yen', 'cat', 0)]; k, dap, n = phim_cu(ds, 30, w=320, h=180); k = list(k)
    for ten, fps in (('le', 17), ('gan30', 29.9)):
        ghi(f'{d}/{ten}.mp4', k, fps, w=320, h=180); h = mo(f'{d}/{ten}.mp4', d, chu=False); a = [round(c['tu']*fps, 1) for c in h['cu']]; print('  ', ten, h['fps'], a, [len(c['anh']) for c in h['cu']]); assert all(abs(x-c['khung']) < .4 for x, c in zip(a, dap)) and len(a) == 3 and all(c['anh'] for c in h['cu'])
        assert not [t for t in os.listdir(f'{d}/ra_{ten}') if t.startswith('ntv_')]
    ghi(f'{d}/chieu.mp4', [k[0], k[0], k[50], k[50], k[50]], 1, w=320, h=180); h = mo(f'{d}/chieu.mp4', d, chu=False); print('   trình chiếu', h['dai'], [c['tu'] for c in h['cu']]); assert abs(h['dai']-5) < .3 and [c['tu'] for c in h['cu']] == [0, 2]
    ghi(f'{d}/mot.mp4', k[:1], 30, w=320, h=180)
    try: mo(f'{d}/mot.mp4', d); assert False
    except H.LoiVideo as e: print('  ', e)
    ghi(f'{d}/nua_den.mp4', k[:36]+[Image.new('RGB', (320, 180))]*80, 30, w=320, h=180); q = C.cham(f'{d}/nua_den.mp4', f'{d}/nd', bao_=lambda **k: None); print('   nửa đen', q['diem_hoat_anh'], [l['cau'] for l in q['loi_hoat_anh']]); assert q['diem_hoat_anh'] < 40 and [l['loai'] for l in q['loi_hoat_anh']] == ['hinh_trong']
    h = json.load(open(f'{d}/ra_le/hinh.json', encoding='utf-8')); h['cu'][0].update(chu=None, chuyen_ct=None, mau=['#fff'], co_canh='cận mặt'); h['cu'][1].pop('tong_mau'); h['cu'][1]['may'] = dict(kieu='lia', zoom=None); json.dump(h, open(f'{d}/sua.json', 'w', encoding='utf-8-sig'), ensure_ascii=False)
    q = C.cham(f'{d}/le.mp4', f'{d}/sua', hinh_mau=f'{d}/sua.json', bao_=lambda **k: None); print('   hinh.json sửa tay', q['diem_giong'], q['ghi_chu']); assert q['muc']['nhip_cat']['diem'] == 100 and any('cận mặt' in x for x in q['ghi_chu'])


# ───────────────────────── bảng điểm ─────────────────────────
def tieng_go(tep, giay, luc):
    """Tệp wav có tiếng gõ ở các giây cho trước trên nền rì rào nhỏ."""
    if os.path.exists(tep): return tep
    x = np.random.default_rng(1).normal(0, .004, int(giay*24000))
    for t in luc: i = int(t*24000); n = min(3600, len(x)-i); k = np.arange(n)/24000; x[i:i+n] += .7*np.exp(-k*30)*np.sin(2*np.pi*180*k)+.2*np.exp(-k*90)*np.random.default_rng(2).normal(0, 1, n)
    with wave.open(tep, 'wb') as w: w.setparams((1, 2, 24000, 0, 'NONE', '')); w.writeframes((np.clip(x, -1, 1)*32000).astype('<i2').tobytes())
    return tep


@bai
def bang_diem(d):
    """Cover giống hệt cách dựng nhưng khác hình thì điểm cao; làm lệch từng thứ thì bảng điểm phải chỉ đúng giây, đúng thứ."""
    goc = [(3, 1.5, 'yen', 'cat', 0), (7, 1.5, 'phai', 'cat', 0), (11, 2., 'tien', 'hoa', .5), (15, 1.5, 'lui', 'cat', 0), (19, 1.5, 'trai', 'cat', 0), (23, 2., 'yen', 'cat', 0)]
    khac = [(c[0]+1, *c[1:]) for c in goc]; hong = list(khac); hong[1] = (8, 1.5, 'trai', 'cat', 0); hong[2] = (12, 2.25, 'tien', 'cat', 0); hong[3] = (16, 1.25, 'lui', 'cat', 0)
    nhip = np.arange(.25, 9.9, .5); a, b = tieng_go(f'{d}/a.wav', 10, nhip), tieng_go(f'{d}/b.wav', 10, nhip+.2); chu = [(40, 80, 'Chào cả nhà', .3, .8, .09)]
    for ten, cu, t, c in (('mau', goc, a, chu), ('giong', khac, a, chu), ('lech', hong, b, ())):
        ghi(f'{d}/{ten}.mp4', phim_cu(cu, 24, chu=c)[0], tieng=t)
    im = lambda **k: None; k1 = C.cham(f'{d}/giong.mp4', f'{d}/k1', mau=f'{d}/mau.mp4', bao_=im); k2 = C.cham(f'{d}/lech.mp4', f'{d}/k2', mau=f'{d}/mau.mp4', bao_=im); k3 = C.cham(f'{d}/mau.mp4', f'{d}/k3', mau=f'{d}/mau.mp4', bao_=im)
    for k in (k3, k1, k2): print('  ', k['diem_giong'], {t: v['diem'] for t, v in k['muc'].items()}, k['diem_hoat_anh']); [print('     ', l['cau']) for l in k['lech']+k['loi_hoat_anh']]
    assert k3['diem_giong'] > 99 and not k3['lech']; m = k1['muc']; assert m['nhip_cat']['diem'] == 100 and m['chuyen_canh']['diem'] == 100 and m['may_quay']['diem'] > 90 and m['nhip_tieng']['diem'] > 95 and m['chu']['diem'] > 90
    co = lambda muc, t: any(l['muc'] == muc and abs(l['tu']-t) < .15 for l in k2['lech']); print('  ', [co(*x) for x in (('nhip_cat', 5), ('may_quay', 1.5), ('chuyen_canh', 3), ('chu', 1.67), ('nhip_tieng', 0))])
    assert co('nhip_cat', 5) and co('may_quay', 1.5) and co('chuyen_canh', 3) and co('chu', 1.67) and abs(k2['muc']['nhip_tieng']['lech_giay']-.2) < .04; assert k2['diem_giong'] < k1['diem_giong']-15
    assert not k1['loi_hoat_anh'], k1['loi_hoat_anh']


@bai
def loi_hoat_anh(d):
    """Phim sạch không được báo lỗi; cấy từng lỗi vào thì phải tìm ra đúng loại, đúng giây."""
    def sinh(loi):
        cu = None
        for f in range(24*12):
            t = f/24; q = 0 if t < 6 else 1; x = .3+.35*(.5-.5*math.cos(t*1.3)); y = .62+.02*math.sin(t*8); X = .75
            if loi and f >= 60 and f < 200: x -= .3 if f < 144 else 0      # nhảy chỗ ở khung 60
            im = khung(4+q*5, x=.05*t if q == 0 else .02*t, nv=[(x, y, .5, (210, 70, 60)), (X+.02*math.sin(t*5), .6+.01*math.sin(t*7), .45, (60, 90, 210))]); a = np.asarray(im).copy()
            if loi and f in range(170, 186, 2): a[40:150, 60:220] = np.clip(a[40:150, 60:220].astype(int)+60, 0, 255)      # nhấp nháy
            if loi and (100 <= f < 118 or f in (220, 230)): a = cu      # đứng hình 18 khung; giật ở 220, 230
            if loi and f == 260: a = np.asarray(khung(9, x=.02*t+.1, nv=[(x, y, .5, (210, 70, 60)), (X, .6, .45, (60, 90, 210))]))      # máy giật một khung
            cu = a; yield a
    ghi(f'{d}/sach.mp4', sinh(False)); ghi(f'{d}/loi.mp4', sinh(True)); im = lambda **k: None
    k = C.cham(f'{d}/sach.mp4', f'{d}/s', bao_=im); print('   sạch:', k['diem_hoat_anh'], [l['cau'] for l in k['loi_hoat_anh']]); q = C.cham(f'{d}/loi.mp4', f'{d}/l', bao_=im)
    print('   lỗi:', q['diem_hoat_anh']); [print('     ', l['loai'], l['nang'], l['cau']) for l in q['loi_hoat_anh']]
    co = lambda loai, f: any(l['loai'] == loai and l['tu']-.1 <= f/24 <= l['den']+.1 for l in q['loi_hoat_anh']); assert not k['loi_hoat_anh']
    for x in (('nhay_cho', 60), ('dung_hinh', 108), ('nhap_nhay', 176), ('giat', 220), ('giat', 230)): assert co(*x), x
    assert len(q['loi_hoat_anh']) <= 8 and q['diem_hoat_anh'] < 70
    # lỗi máy giật mang số float32 của numpy: trước đây cả bảng điểm không ghi được, phim mất mục máy quay, màu, hoạt ảnh
    goc = C.soi_loi
    def nhu_numpy(*a, **b):
        r = goc(*a, **b)
        for l in (r if isinstance(r, list) else r['loi'] if isinstance(r, dict) else r[0]): l['nang'] = np.float32(l['nang'])
        return r
    C.soi_loi = nhu_numpy
    try: C.cham(f'{d}/loi.mp4', f'{d}/g', bao_=im)
    finally: C.soi_loi = goc
    with open(f'{d}/g/bang_diem.json', encoding='utf-8') as t: assert json.load(t)['loi_hoat_anh']


@bai
def cung_nguoi_khac_co(d):
    """Cắt giữa hai cú cùng cảnh chỉ khác cỡ thì phải thấy; phóng thật nhanh trong một cú thì không được báo là cắt."""
    def sinh():
        for f in range(150):
            nv = [(.5, .6, .5, (200, 60, 70))]
            if f < 40: z = 1.05+.001*f
            elif f < 90: z = 1.32+.0008*(f-40)      # khung 40: cắt sang cỡ gần hơn, tâm gần như cũ
            else: u = min(1, max(0, (f-110)/6)); z = (1.36*1.0)*(2.3**(u*u*(3-2*u)))
            yield np.asarray(khung(5, x=.02*(f >= 40), z=z, nv=[(.5, .6, .5*z, (200, 60, 70))]))
    ghi(f'{d}/khacco.mp4', sinh()); h = mo(f'{d}/khacco.mp4', d, chu=False, anh=False); a = [(c['khung_tu'], c['chuyen']) for c in h['cu']][1:]; print('  ', a); assert a == [(40, 'cat')], a


@bai
def chu_roi(d):
    """Chữ lớn rơi vào từng chữ cái không phải nhấp nháy; một chỗ chớp tắt liên tục thì vẫn phải bắt được."""
    f0 = ImageFont.truetype(PHONG, 30)
    def sinh(nhay):
        for f in range(72):
            im = khung(4).copy(); v = ImageDraw.Draw(im)
            for i, c in enumerate('TINY WHEELS HUGE CRUSH'):
                u = f-10-i*.9
                if u >= 0: v.text((60+i*23, 300-130*max(0, 1-u/3)), c, font=f0, fill=(255, 170, 40), stroke_width=3, stroke_fill='black')
            if nhay and 50 <= f < 60 and f % 2: v.ellipse((280, 60, 360, 140), fill=(255, 255, 255))
            yield np.asarray(im)
    for nhay in (False, True):
        t = f'{d}/churoi{int(nhay)}.mp4'; ghi(t, sinh(nhay)); k = C.cham(t, f'{d}/cham_churoi{int(nhay)}', chu=False, bao_=lambda **k: None); x = [(l['loai'], l['tu'], l['nang']) for l in k['loi_hoat_anh'] if l['loai'] == 'nhap_nhay' and l['nang'] >= .45]; print('  ', x); assert bool(x) == nhay and all(l[1] > 1.9 for l in x), x


if __name__ == '__main__':
    import time, traceback
    for s in (sys.stdout, sys.stderr): s.reconfigure(encoding='utf-8', errors='replace')
    d = os.path.abspath(sys.argv[1]); os.makedirs(d, exist_ok=True); hong = []
    for t in sys.argv[2:] or BAI:
        t0 = time.time(); print('BÀI', t, '-', BAI[t].__doc__.strip(), flush=True)
        try: BAI[t](d); print(f'  ĐẠT {t} ({time.time()-t0:.1f} giây)', flush=True)
        except Exception as e: hong.append(t); traceback.print_exc(); print('  HỎNG', t, flush=True)
    print('HỎNG: '+', '.join(hong) if hong else 'TẤT CẢ ĐẠT'); sys.exit(bool(hong))
