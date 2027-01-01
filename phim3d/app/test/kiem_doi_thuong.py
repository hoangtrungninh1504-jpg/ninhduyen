"""Kiểm việc đời thường: mọi động tác trên nhiều vóc người, lặp êm, chân không trượt, đồ nằm trong tay, hiện và cất đúng lúc, gọi sai thì nói rõ.
    python kiem_doi_thuong.py nguoi|thu|goi <thư mục tạm>      -> dòng cuối là JSON {"loi": [...], "so": số việc đã thử}"""
import json, os, sys
G = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); sys.path.insert(0, os.path.join(G, 'nguon'))
phan, tam = sys.argv[1], os.path.abspath(sys.argv[2]); os.environ['NTV_KHO_DEM'] = os.path.join(tam, 'kho'); os.chdir(tam)
import numpy as np
from phim import *
import doi_thuong as D, xuat_nhanh, do_vat
from xuong import *
xuat_nhanh.che_do_nhe(); do_vat.noi_xuat_nhanh(); loi, so = [], 0; T0, T1, GIAY = .8, 4.2, 5.2
# món phải nằm trong tay nào
TAY = {'vẽ': {'co_ve': 'P', 'bang_mau': 'T'}, 'viết': {'but': 'P'}, 'câu cá': {'can_cau': 'P', 'day_cau': ''}, 'chụp ảnh': {'may_anh': 'TP'}, 'đạp xe tại chỗ': {'khung_xe': 'TP'}, 'chèo thuyền': {'mai_cheo': 'TP'}, 'quét nhà': {'choi': 'TP'}, 'rửa bát': {'dia': 'T', 'mieng_rua': 'P'},
       'ăn': {'bat_com': 'T', 'dua': 'P'}, 'ngủ': {'chan': ''}, 'đọc sách': {'sach': 'T'}, 'chơi đàn': {'dan': 'P'}, 'thả diều': {'day_dieu': 'P', 'cuon_day': 'T', 'dieu': ''}}


def can(dung, ten):
    if not dung: loi.append(ten)
def sai(ten, f, chu):
    try: f()
    except ValueError as e: can(chu in str(e), f'{ten}: báo lỗi không rõ: {e}')
    else: loi.append(f'{ten}: không báo lỗi')
def xem(a, viec, rong=1.):
    """Soi một diễn viên đã làm viec từ T0 tới T1 trong phim đã hoan_tat."""
    global so
    so += 1; ten = f'{a.ten} {viec}'; k = a._dung_san(); R, X, T, b = k['R'], a.X, k['T'], a.kiem; can(np.isfinite(R.ma_tran()).all(), f'{ten}: ma trận hỏng')
    for x, n in (('hut', .06), ('chim', .05), ('xuyen', .12 if X.kieu == 'bon_chan' else .05)): can(b.get(x, 0) <= n, f'{ten}: {x} {b.get(x, 0):.3f}')
    kc = a.lenh[-1].dt; e = 1e-3; v = {}      # cuối vòng nối liền đầu vòng, cả chỗ lẫn tốc độ
    for c in kc.duong:
        q = kc.lay(c, A([0, e, kc.nhip-2*e, kc.nhip-e])); n_ = 90. if abs(kc.duong[c]).max() > 4 else 1.; v[c] = abs(q[3]-q[0]).max()/n_
        d = np.abs(np.diff(kc.lay(c, np.arange(0, 2*kc.nhip, kc.bpm/60/24)), axis=0)).max(1); bien = d[abs(np.arange(len(d))*kc.bpm/60/24-kc.nhip) < 2*kc.bpm/60/24].max(initial=0); can(bien <= d.max()+1e-9 and v[c] < .02, f'{ten}: kênh {c} giật ở chỗ lặp {v[c]:.3f}')
    Z = quanh(LEN, k['h']); giua = (T > T0+.6) & (T < T1-.6)
    for c in X.chi.values():
        if c.loai != 'chan' or c.ten not in k['dat'] or viec in ('đạp xe tại chỗ', 'ngủ'): continue
        W = k['pos']+nhan(Z, R.diem(c.ban, A(c.mui_diem)))*a.co; W2 = k['pos']+nhan(Z, R.diem(c.ban, A(c.got_diem)))*a.co; ch = (k['dat'][c.ten][2] > .98) & giua & (R.dung < .05 if X.kieu == 'bon_chan' else True); ch = ch[1:] & ch[:-1]; s_ = np.minimum(np.linalg.norm(np.diff(W, axis=0), axis=1), np.linalg.norm(np.diff(W2, axis=0), axis=1))*ch; can(s_.max() < .012*a.L, f'{ten}: chân {c.ten} trượt {s_.max()/a.L:.3f}')
    do = a.viec_dt_xong[-1][1].ds if getattr(a, 'viec_dt_xong', None) else []; kenh = dict(do); sc = bpy.context.scene
    for t, hien in ((T0-.45, False), (T0+1, True), (T1-.6, True), (T1+.5, False)):
        f = round(t*24)+1; sc.frame_set(f); i = f
        for mon, o in do:
            s_ = max(abs(np.linalg.norm(np.array(o.matrix_world)[:3, j])) for j in range(3))
            if not hien: can(s_ < .003, f'{ten}: {mon} còn lộ lúc {t:.1f}, cỡ {s_:.3f}')
            elif mon in TAY.get(viec, {}):
                can(s_ > .5 and np.isfinite(np.array(o.matrix_world)).all(), f'{ten}: {mon} chưa hiện lúc {t:.1f}')
                for t_ in TAY[viec][mon]:      # từ giữa lòng bàn tay tới mặt món đồ
                    c = X.chi['tay_'+t_]; p = k['pos'][i]+Z[i]@(a.viec_dt_xong[-1][1].ban(t_)[0][i])*a.co; M = np.array(o.matrix_world); q = np.linalg.inv(M)@np.r_[p, 1]; ok, g, *_ = o.closest_point_on_mesh(Vector(q[:3])); l = np.linalg.norm(M[:3, :3]@(A(g)-q[:3]))/(X.do['ban_tay']*a.co); can(ok and l < .75*rong, f'{ten}: {mon} cách lòng bàn tay {t_} {l:.2f} bàn tay')
    for mon in TAY.get(viec, {}): can(mon in kenh or X.kieu == 'bon_chan', f'{ten}: thiếu {mon}')


if phan == 'nguoi':
    than = ('co_lan', 'cu_ti', 'Hổ Lửa', 'rb_ti_tach', 'dv_tra_sua')
    for j, viec in enumerate(D.VIEC):
        p = Phim('phong', giay=GIAY); ds = [p.dien_vien(m, s=90, ngang=i*3-6) for i, m in enumerate(than[:2]+(than[2+j % 3],))]
        for a in ds: can(abs(a.lam(T0, viec, den=T1)-T1) < 1e-6, f'{viec}: trả về giây sai')
        p.may_dung(p.ven_duong(96, 1, 1.4), ds[1], 30); p.hoan_tat(); [xem(a, viec, 1.6 if a.ma.startswith('dv_') else 1.) for a in ds]
        if viec in ('câu cá', 'ngủ'):      # máy vẽ nhanh nhận đủ đồ
            d = os.path.join(tam, f'canh_{j}'); xuat_nhanh.xuat_canh(p, d, 320, 180); J = json.load(open(os.path.join(d, 'canh.json'), encoding='utf-8')); n_ = sum(len(a.viec_dt_xong[-1][1].ds) for a in ds); can(len(J['dong']) >= n_+3 and any(v['ten'].startswith('DT_') for v in J['vat_lieu']), f"{viec}: máy vẽ nhanh không thấy đủ {n_} món đồ, chỉ có {len(J['dong'])} vật động")
if phan == 'thu':
    for viec in D.VIEC4:
        p = Phim('phong', giay=GIAY); ds = [p.dien_vien(m, s=90, ngang=i*3-3) for i, m in enumerate(('Chó Đốm', 'Ngựa Nâu', 'Mèo Vàng'))]; [a.lam(T0, viec, den=T1) for a in ds]; p.may_dung(p.ven_duong(96, 1, 1.4), ds[1], 30); p.hoan_tat(); [xem(a, viec) for a in ds]
if phan == 'goi':
    for x, y in (('ve', 'vẽ'), ('Vẽ tranh', 'vẽ'), ('cau_ca', 'câu cá'), ('đạp xe', 'đạp xe tại chỗ'), ('rua chen', 'rửa bát'), ('ngu', 'ngủ'), ('AN', 'ăn'), ('tha dieu', 'thả diều'), ('co dau', 'cọ đầu'), ('dui', 'dụi'), ('vẫy', None), ('ngồi', None), ('nấu ăn', None), ('uống nước', None)): can(D.tim(x) == y, f'tên {x} ra {D.tim(x)}')
    import dong_tac; trung = [k for t in dong_tac.TEN.values() for k in t if D.tim(k) and k != 'quét nhà']; can(not trung, f'đè lên động tác cũ: {trung}')
    p = Phim('phong', giay=8); a, c, v, x = (p.dien_vien(m, s=90, ngang=i*3-4) for i, m in enumerate(('be_na', 'Chó Đốm', 'Rắn Lục', 'ca_si_vy')))
    sai('chó vẽ', lambda: c.lam(1, 'vẽ'), 'giơ chân trước'); sai('người dụi', lambda: a.lam(1, 'dụi'), 'bốn chân'); sai('rắn viết', lambda: v.lam(1, 'viết'), 'hai tay hai chân'); sai('tên lạ', lambda: a.lam(1, 'xoay vũ trụ'), 'câu cá')
    h = a.lam(.5, 'đọc sách'); can(7 < h-.5 < 9, f'một lượt đọc sách dài {h-.5}'); h = x.lam(.5, 'viết', den=3); h = x.lam(3.2, 'vẽ', den=6); x.di(6.3, s=92); p.may_dung(p.ven_duong(96, 1, 1.4), a, 30); p.hoan_tat()      # hai việc liền nhau, xong đứng dậy đi
    can(len(x.viec_dt_xong) == 2, 'hai việc liền nhau mất một'); f = a.lam.__self__.viec_dt_xong[0][1]; can(x._co_do(x._dung_san()['T'], 'mic')[int(2*24)] < .01, 'làm việc khác mà vẫn cầm micro'); so = 1
print(json.dumps(dict(loi=loi, so=so), ensure_ascii=False))
