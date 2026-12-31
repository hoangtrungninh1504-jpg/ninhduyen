"""Bộ công cụ làm phim: ghép bối cảnh + nhân vật, cho chạy, cười, nói, đặt máy quay, render.

    p = Phim('rung', giay=5)                     # 'rung' | 'pho'
    ho = p.them('ho', s=40, lan=1.8, toc_do=14)  # thú trên xe bánh lớn của nó
    bu = p.them('bac_buyt', s=55, lan=-1.8)      # xe biết nói
    p.them(('soi', 'cuu_hoa'), s=70)             # sói ngồi trên xe cứu hỏa
    ho.cam_xuc(1, 'cuoi'); ho.noi(1.5, 'Đường này là của ta!')
    p.may_theo(ho, lech=(3.5, -7, 1.8), tieu_cu=32)
    p.xuat('canh_01')
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chung import *
import unicodedata, subprocess, shutil, wave

THU_TEN = ('ho', 'soi', 'te', 'sau')
CAM_XUC = {   # may, cuoi, nham_mat
    'thuong': (-.15, .3, 0), 'cuoi': (.2, 1, .12), 'nham_hiem': (-1, .8, .08), 'gian': (-1, -.7, .0),
    'buon': (.55, -1, .3), 'ngac_nhien': (1, .1, 0), 'so': (.9, -.7, 0), 'ngu': (.2, .1, .85)}
# khẩu hình theo nguyên âm: (há hàm, tròn môi)
NGUYEN_AM = dict(a=(.75, 0), e=(.45, 0), i=(.22, 0), y=(.22, 0), o=(.50, .75), u=(.25, 1.))


class NhanVat:
    def __init__(s, phim, xe, thu, s0, lan, toc_do):
        s.p, s.xe, s.thu, s.s0, s.lan, s.toc_do = phim, xe, thu, s0, lan, toc_do
        s.mat = thu or xe
        s.moc_toc = [(0., toc_do)]; s.moc_lan = [(0., lan)]

    def _k(s, o, tt, t, v):
        o[tt] = float(v); o.keyframe_insert(f'["{tt}"]', frame=1+t*24)

    def dat(s, t, _xe=False, **tt):
        """Đặt nút điều khiển bất kỳ tại giây t, vd: dat(1, ham=.5, nhin_x=-1). _xe=True: mặt của xe thay vì thú."""
        for k, v in tt.items():
            s._k(s.xe if _xe or k not in s.mat else s.mat, k, t, v)

    def toc(s, t, v): s.moc_toc.append((t, v))        # m/giây, nội suy tuyến tính giữa các mốc
    def doi_lan(s, t, lan): s.moc_lan.append((t, lan))

    def cam_xuc(s, t, ten, trong=.3, _xe=False):
        o = s.xe if _xe else s.mat
        for k, v in zip(('may', 'cuoi', 'nham_mat'), CAM_XUC[ten]):
            s._k(o, k, t, o[k]); s._k(o, k, t+trong, v)

    def chop(s, t, _xe=False):
        o = s.xe if _xe else s.mat; g = o['nham_mat']
        for d, v in ((0, g), (.08, 1), (.21, g)): s._k(o, 'nham_mat', t+d, v)

    def noi(s, t, loi, toc=4.6, luc=1., _xe=False):
        """Khớp miệng theo từng tiếng của lời thoại tiếng Việt. Trả về thời điểm nói xong."""
        o = s.xe if _xe else s.mat; s._k(o, 'ham', t, 0); s._k(o, 'tron', t, 0)
        for tu in loi.split():
            goc = ''.join(c for c in unicodedata.normalize('NFD', tu.lower()) if not unicodedata.combining(c))
            na = [c for c in goc if c in NGUYEN_AM] or ['i']; d = 1/toc
            mo = goc.strip('.,!?…')[-1:] in 'mpb'
            for i, c in enumerate(na[:2]):
                h, tr = NGUYEN_AM[c]; x = t+d*(.38+.3*i)
                s._k(o, 'ham', x, h*luc); s._k(o, 'tron', x, tr)
            s._k(o, 'ham', t+d, 0 if mo else .10*luc)
            t += d
            if tu[-1] in ',.!?…': s._k(o, 'ham', t+.05, 0); s._k(o, 'tron', t+.05, 0); t += .28
        s._k(o, 'ham', t+.1, 0); s._k(o, 'tron', t+.1, 0)
        return t

    def noi_theo_tieng(s, t, tep_wav, luc=1., _xe=False):
        """Khớp hàm theo âm lượng file WAV 16-bit và đưa tiếng vào phim."""
        o = s.xe if _xe else s.mat
        with wave.open(tep_wav) as w:
            assert w.getsampwidth() == 2, 'cần WAV 16-bit'
            x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(float).reshape(-1, w.getnchannels()).mean(1); hz = w.getframerate()
        n = hz//24; e = A_ = np.array([np.sqrt((x[i:i+n]**2).mean()) for i in range(0, max(1, len(x)-n), n)])
        e = np.convolve(e, [.25, .5, .25], 'same'); e = np.clip(e/max(np.percentile(e, 95), 1), 0, 1)**.7
        for i, v in enumerate(e): s._k(o, 'ham', t+i/24, v*.8*luc)
        s._k(o, 'ham', t+len(e)/24+.05, 0); s.p.tieng.append((t, os.path.abspath(tep_wav)))
        return t+len(e)/24

    def _s(s, t):   # quãng đường tại giây t (tích phân vận tốc)
        m = sorted(s.moc_toc); tt = np.linspace(0, max(t, 1e-6), 60)
        v = np.interp(tt, [a for a, _ in m], [b for _, b in m]); return float(np.trapezoid(v, tt)) if t > 0 else 0.

    def _vi_tri(s, t):
        q = s._s(t); m = sorted(s.moc_lan); d = np.interp(t, [a for a, _ in m], [b for _, b in m])
        P, h = s.p.duong(s.s0+q); P1, _ = s.p.duong(s.s0+q+1.5); P0, _ = s.p.duong(s.s0+q-1.5)
        ngang = Vector((math.cos(h), math.sin(h), 0))
        return P+ngang*d, h, -math.atan2(P1.z-P0.z, 3.), q

    def _chay(s, giay):
        x = s.xe; hat = hash(x.name) % 97; hoc = 0
        truoc = None
        for f in range(0, int(giay*24)+2):
            t = f/24; P, h, doc, q = s._vi_tri(t); P2, h2, _, q2 = s._vi_tri(t+.15)
            if truoc is not None: h += 2*math.pi*round((truoc-h)/(2*math.pi))
            truoc = h; dh = math.remainder(h2-h, 2*math.pi); v = (q2-q)/.15
            di = Vector((P2.x-P.x, P2.y-P.y)); lech = 0
            if di.length > .05: lech = max(-.35, min(.35, math.remainder(math.atan2(di.x, -di.y)-h, 2*math.pi)))
            x.location, x.rotation_euler = P, (doc, 0, h+lech)
            x.keyframe_insert('location', frame=f+1); x.keyframe_insert('rotation_euler', frame=f+1)
            s._k(x, 'quang_duong', t, q)
            s._k(x, 'lai', t, max(-.5, min(.5, dh/max(q2-q, .3)*3.2+lech*.6)))
            r = min(v/14, 1.3)
            s._k(x, 'nhun', t, r*(.022*math.sin(q*1.9+hat)+.014*math.sin(q*4.3+hat*2))+.006*math.sin(t*50+hat))
            s._k(x, 'nghieng', t, r*(.018*math.sin(q*1.3+hat))+max(-.12, min(.12, dh/.15*v*.012)))
            v3 = (s._s(t+.3)-q2)/.15
            s._k(x, 'chui', t, r*.012*math.sin(q*1.7+hat*3)+max(-.09, min(.09, -(v3-v)*.05)))


class Phim:
    def __init__(s, boi_canh, giay=4):
        canh_moi(); s.giay = giay; s.nv = []; s.may = []; s.tieng = []
        c = bo_suu_tap('BOI_CANH')
        if boi_canh == 'rung': import duong_rung as b
        elif boi_canh == 'pho': import thanh_pho as b
        else: raise ValueError("bối cảnh: 'rung' hoặc 'pho'")
        s.duong = b.dung(c)['duong']; s.cot = bo_suu_tap('NHAN_VAT')

    def them(self, ten, s=40, lan=0., toc_do=12., mat_do=1.):
        """ten: 'ho' (thú trên xe của nó) | 'bac_buyt' (xe sống) | ('soi', 'cuu_hoa') (thú ngồi trên xe sống)."""
        import thu
        cuoi, xe = ten if isinstance(ten, tuple) else (None, ten); t = None
        if xe in THU_TEN: x, t = thu.dung_xe_thu(xe, self.cot, mat_do)
        else:
            import xe_song; x = xe_song.dung(xe, self.cot)
            if cuoi: t = thu.dung_thu(cuoi, self.cot, mat_do); thu.gan_ngoi(t, x, bpy.data.objects[xe+'_GHE'])
        n = NhanVat(self, x, t, s, lan, toc_do); self.nv.append(n); return n

    def _may(s, ten, tieu_cu):
        o = may_quay((0, 0, 0), (0, 1, 0), tieu_cu, ten); s.may.append(o); return o

    def may_theo(s, nv, lech=(3.5, -7, 1.8), nhin=(0, -.3, 1.9), tieu_cu=32, tu=0., den=None, lech2=None, rung=.012):
        """Máy chạy cùng nhân vật. lech tính theo xe (-Y là phía trước); lech2 = lệch lúc kết thúc để máy trượt dần."""
        o = s._may('May_theo', tieu_cu); den = den or s.giay
        for f in range(int(tu*24), int(den*24)+2):
            t = f/24; k = (t-tu)/max(den-tu, .01); k = k*k*(3-2*k)
            L = Vector(lech).lerp(Vector(lech2 or lech), k); P, h, _, _ = nv._vi_tri(t)
            R = lambda v: Vector((v.x*math.cos(h)-v.y*math.sin(h), v.x*math.sin(h)+v.y*math.cos(h), v.z))
            o.location = P+R(L)+Vector((math.sin(t*23), math.sin(t*19+1), math.sin(t*27+2)))*rung
            nhin_vao(o, P+R(Vector(nhin))); s._khoa(o, f)
        s._cat(o, tu); return o

    def may_dung(s, vi_tri, nhin, tieu_cu=35, tu=0., den=None):
        """Máy đặt cố định. nhin: toạ độ, hoặc nhân vật thì máy lia theo."""
        o = s._may('May_dung', tieu_cu); den = den or s.giay
        for f in range(int(tu*24), int(den*24)+2):
            o.location = vi_tri; nhin_vao(o, nhin._vi_tri(f/24)[0]+Vector((0, 0, 1.6)) if isinstance(nhin, NhanVat) else nhin); s._khoa(o, f)
        s._cat(o, tu); return o

    def ven_duong(s, q, ngang, cao):
        """Toạ độ cạnh đường tại quãng q, lệch ngang mét, cao mét: dùng cho may_dung."""
        P, h = s.duong(q); return P+Vector((math.cos(h)*ngang, math.sin(h)*ngang, cao))

    def _khoa(s, o, f):
        o.rotation_mode = 'QUATERNION'; q = o.rotation_euler.to_quaternion()
        if f and o.rotation_quaternion.dot(q) < 0: q.negate()
        o.rotation_quaternion = q; o.keyframe_insert('location', frame=f+1); o.keyframe_insert('rotation_quaternion', frame=f+1); o.rotation_mode = 'QUATERNION'

    def _cat(s, o, t):
        m = bpy.context.scene.timeline_markers.new(o.name, frame=1+int(t*24)); m.camera = o

    def hoan_tat(s):
        for n in s.nv: n._chay(s.giay)
        sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, int(s.giay*24)
        sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .4
        if s.may: sc.camera = s.may[0]

    def anh(s, tep, t=0., rong=1280, cao=720, mau=48):
        s.hoan_tat(); bpy.context.scene.frame_set(1+int(t*24)); render(tep, rong, cao, mau)

    def xuat(s, ten, rong=1280, cao=720, mau=32, thu_muc=None, luu_blend=False):
        """Render ra thu_muc/ten.mp4"""
        s.hoan_tat(); d = os.path.join(thu_muc or os.path.join(GOC, 'phim'), ten); os.makedirs(d, exist_ok=True)
        if luu_blend: luu(d+'.blend')
        bpy.context.scene.render.use_overwrite = False     # chạy lại thì render tiếp chỗ dở
        render(os.path.join(d, 'f_'), rong, cao, mau, 1, int(s.giay*24))
        ghep(d, d+'.mp4', s.tieng, s.giay); return d+'.mp4'


def ghep(thu_muc, mp4, tieng=(), giay=None):
    c = ['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '24', '-i', os.path.join(thu_muc, 'f_%04d.png')]
    for _, w in tieng: c += ['-i', w]
    if tieng:
        loc = ''.join(f'[{i+1}:a]adelay={int(t*1000)}:all=1[a{i}];' for i, (t, _) in enumerate(tieng))
        c += ['-filter_complex', loc+''.join(f'[a{i}]' for i in range(len(tieng)))+f'amix=inputs={len(tieng)}:normalize=0[a]', '-map', '0:v', '-map', '[a]']
    c += ['-c:v', 'libx264', '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart']+(['-t', str(giay)] if giay else [])+[mp4]
    subprocess.run(c, check=True)
