"""Một câu: Bọ Tí rủ thêm Ếch và Robot đuổi theo bánh, không biết hai bạn đang giấu giúp một bí mật sau lưng.
Đáng nhớ nhất: giây 19 đến 21, cả ba bay qua dốc trong quay chậm."""
# CÚ 1 | 0-2.5 | trung | đứng yên | Ếch đang chơi với hộp Quà thì nghe tiếng bíp bíp, giật bắn mình
# CÚ 2 | 2.5-4 | toàn thân | đứng yên | Bọ Tí dừng lại, Ếch vội đứng chắn trước Quà
# CÚ 3 | 4-5.5 | cận mặt | tiến vào | Ếch cười gượng toát mồ hôi, Quà ló ra, Ếch đưa tay che
# CÚ 4 | 5.5-7 | trung | chạy trước mũi | Ếch đã ngồi trên xe Bọ Tí, hò reo
# CÚ 5 | 7-9 | toàn thân | thấp, đứng yên | Robot nghịch với Bóng Bay, nghe bíp bíp thì nảy lên
# CÚ 6 | 9-10.5 | cận mặt | thấp | Robot che, Bóng Bay cứ ló ra hết bên này tới bên kia
# CÚ 7 | 10.5-12 | trung | chạy trước mũi | Cả Ếch lẫn Robot đã ngồi trên xe, đuổi thôi
# CÚ 8 | 12-13.5 | trung | chạy trước mũi Gió | Bánh ngoái nhìn cả nhóm đuổi phía sau, reo lên
# CÚ 9 | 13.5-15 | toàn thân | sát đất | Bọ Tí lách trái lách phải
# CÚ 10 | 15-16.5 | toàn thân | sau lưng | Bánh xe khói mù, bám sát đuôi Gió
# CÚ 11 | 16.5-18 | trung | bên hông Gió | Sắp chạm tới nơi, Bánh thích chí vẫy
# CÚ 12 | 18-19 | cận mặt | tiến vào | Cả ba nín thở nhìn con dốc
# CÚ 13 | 19-21 | toàn thân | ngang hông, quay chậm | Bay! Ếch và Robot giơ tay reo
# CÚ 14 | 21-22 | trung | trước mũi | Đáp xuống, nảy tưng, sao bay, cả ba cười
# CÚ 15 | 22-24 | toàn cảnh | lùi lên cao | Gió chở Bánh khuất dần cuối đường
from phim import Phim, Doan

# Dán nguyên khối này vào đầu mọi canh.py (app không cho import tệp riêng).
NEN = [dict(hinh='tru', co=[.065, .065, .25], khop='dau', vi_tri=[0, 0, .64], mau='#ffffff', mem=True),
       *[dict(hinh='vong', co=[.085, .03, .085], khop='dau', vi_tri=[0, 0, z], xoay=[78, 0, 0], mau='#2f8fff', mem=True) for z in (.57, .64, .71)]]
LUA = [dict(hinh='cau', co=[.12, .12, .20], khop='dau', vi_tri=[0, 0, .87], mau='#ff8a10', sang=1.6, mem=True), dict(hinh='non', co=[.10, .10, .14], khop='dau', vi_tri=[0, 0, .98], mau='#ff8a10', sang=1.6, mem=True),
       dict(hinh='cau', co=[.075, .135, .12], khop='dau', vi_tri=[0, 0, .84], mau='#fff3a0', sang=3., mem=True)]
BANH = {'mau': 'dv_banh_kem', 'ten': 'Bánh Kem', 'ma': 'banh', 'khoi': NEN + LUA, 'gia_tri': {'mat_to': 1.25, 'mieng_to': 1.2, 'cao': 1.35}}
BANH_TAT = {**BANH, 'khoi': NEN}      # sau khi thổi nến
BONG = {'mau': 'dv_bong_bay', 'ten': 'Bóng Bay', 'ma': 'bong', 'gia_tri': {'mau_chinh': '#ffc81e', 'mau_tay_chan': '#ff8a1f'}}
QUA, ECH, ROBOT, CUT = 'dv_qua', 'Ếch Thể Thao', 'rb_ti_tach', 'Chim Cánh Cụt'

MU = dict(cao=.93, co=.34, xoay=0)


def tao():
    return [Doan('rung', 5.5, gap_ech), Doan('rung', 5, gap_robot), Doan('rung', 13.5, duoi_bat)]


def bip(p, bo, t):
    p.am('coi_xe', t, toc=1.5, nv=bo, to=.8); p.am('coi_xe', t+.2, toc=1.5, nv=bo, to=.8)


def gap_ech(p):
    p.mau_sac(0, 'ruc_ro')
    bo = p.them('nv_boti01', s=168.5, lan=-1.7, toc_do=14); p.do_vat('dv_musn01', .44, -.3, theo=bo, **MU)
    ech = p.dien_vien(ECH, s=200, ngang=-4, quay=-25); qua = p.dien_vien(QUA, s=201.1, ngang=-5, quay=35)
    bo.cam_xuc(0, 'cuoi'); bo.toc(1, 14); bo.toc(3, 0)

    # 0 - 2.5: Ếch với Quà, nghe bíp bíp thì nảy lên
    ech.cam_xuc(0, 'cuoi'); qua.cam_xuc(0, 'cuoi'); ech.lam(0, 'vỗ tay', den=1.3); qua.lam(0, 'reo mừng', den=1.7)
    bip(p, bo, 1.25); ech.dat(1.6, nhin_x=0); ech.dat(1.75, nhin_x=.8)
    ech.cam_xuc(1.85, {'ngac_nhien': 1.}, trong=.1); qua.cam_xuc(2, 'ngac_nhien', trong=.1); ech.lam(1.25, 'nhảy lên', den=2.5); p.am('ech_keu', 2, nv=ech); p.am('boing', 2, to=.6)
    p.may_dung(p.ven_duong(203.7, -2.9, 1.15), p.ven_duong(200.4, -4.2, .8), 32, tu=0, den=2.5)

    # 2.5 - 4: chắn trước Quà
    ech.quay(2.45, goc=128, trong=.25); qua.quay(2.5, goc=120, trong=.25); qua.di(2.5, s=200.9, ngang=-4.9, den=2.85, quay_mat=False); qua.quay(3.95, goc=140, trong=.1)
    ech.lam(2.65, [(0, dict(tay='dang ngang'))], den=3.9); ech.cam_xuc(2.7, {'cuoi': .8, 'so': .35}); ech.dat(2.7, nhin_x=0); ech.bieu_tuong(3.1, 'mo_hoi', dai=2.2)
    bo.dat(3, nhin_x=0); bo.dat(3.3, nhin_x=-.6); bo.bieu_tuong(3.3, 'cham_hoi')
    p.may_dung(p.ven_duong(202.1, -.2, 1.2), p.ven_duong(199.1, -3.5, .8), 29, tu=2.5, den=4)

    # 4 - 5.5: Quà ló ra, Ếch che
    ech.lam(3.9, [(0, dict(tay='hông'))], den=4.7); ech.lam(4.7, [(0, dict(tay_P='dang ngang', tay_T='hông'))], den=6)
    ech.dat(4.5, nhin_x=0); ech.dat(4.65, nhin_x=-.9); ech.dat(5, nhin_x=-.9); ech.dat(5.15, nhin_x=.1)
    qua.di(4, s=201.5, ngang=-4.3, den=4.4, quay_mat=False); qua.cam_xuc(4, 'cuoi'); qua.di(4.85, s=200.9, ngang=-4.9, den=5.2, quay_mat=False); p.am('pop', 4.35, nv=qua); p.am('vut', 4.85, to=.6)
    p.may_dung(p.ven_duong(198.2, -1.9, 1.1), p.ven_duong(200.4, -4.05, .9), 35, tu=4, den=5.5)


def gap_robot(p):
    g = lambda t: round(t-5.5, 3)
    p.mau_sac(0, 'ruc_ro')
    bo = p.them('nv_boti01', s=268.5, lan=-1.7, toc_do=11); p.do_vat('dv_musn01', .44, -.3, theo=bo, **MU)
    ech = p.dien_vien(ECH, s=272, ngang=-4); ech.len_xe(0, bo, 'lai')
    rb = p.dien_vien(ROBOT, s=300, ngang=-4, quay=75); bong = p.dien_vien(BONG, s=301.1, ngang=-4.3, quay=110)

    # 5.5 - 7: Ếch đã lên xe
    bo.cam_xuc(0, 'cuoi'); ech.cam_xuc(0, 'cuoi'); ech.lam(0, 'vẫy', den=g(7)); p.am('ech_keu', g(6), nv=ech)
    p.may_theo(bo, lech=(2.9, -3, 1.9), lech2=(2.6, -2.5, 1.8), nhin=(0, -.1, 1), tieu_cu=29, tu=0, den=g(7))

    # 7 - 9: Robot với Bóng Bay
    bo.toc(g(7.2), 11); bo.toc(g(8.8), 0); bo.dat(g(8.7), nhin_x=0); bo.dat(g(9), nhin_x=-.6)
    rb.cam_xuc(0, 'cuoi'); bong.cam_xuc(0, 'cuoi'); rb.lam(g(6.6), 'reo mừng', den=g(7.3)); bong.lam(g(6.6), 'vẫy', den=g(7.8))
    bip(p, bo, g(7.25)); rb.cam_xuc(g(7.85), {'ngac_nhien': 1.}, trong=.1); bong.cam_xuc(g(8), 'ngac_nhien', trong=.1); rb.lam(g(7.25), 'nhảy lên', den=g(8.5)); p.am('robot_noi', g(8), nv=rb); p.am('boing', g(8), to=.6)
    p.may_dung(p.ven_duong(298.3, 1, .45), p.ven_duong(300.1, -4.1, .95), 39, tu=g(7), den=g(9))

    # 9 - 10.5: che không nổi
    rb.quay(g(8.5), goc=140, trong=.3); bong.quay(g(8.5), goc=140, trong=.3); bong.di(g(8.4), s=300.7, ngang=-4.7, den=g(8.8), quay_mat=False); bong.di(g(9), s=301.2, ngang=-4, den=g(9.3), quay_mat=False); bong.di(g(9.6), s=300.7, ngang=-4.7, den=g(9.85), quay_mat=False); bong.di(g(9.9), s=300, ngang=-5.2, den=g(10.2), quay_mat=False)
    rb.cam_xuc(g(8.7), {'cuoi': .8, 'so': .35}); rb.bieu_tuong(g(9.1), 'mo_hoi', dai=1.5); bong.cam_xuc(g(9), 'cuoi')
    rb.lam(g(8.6), [(0, dict(tay='hông'))], den=g(9.5)); rb.lam(g(9.5), [(0, dict(tay_P='dang ngang, xuống 0.35', tay_T='hông'))], den=g(10.15)); rb.lam(g(10.15), [(0, dict(tay_T='dang ngang, xuống 0.35', tay_P='hông'))], den=g(10.5))
    rb.dat(g(9.2), nhin_x=0); rb.dat(g(9.35), nhin_x=-.9); rb.dat(g(9.8), nhin_x=-.9); rb.dat(g(10), nhin_x=.9)
    p.am('pop', g(9.25), nv=bong); p.am('vut', g(9.6), to=.6); p.am('pop', g(10.15), nv=bong)
    p.may_dung(p.ven_duong(298.1, -1.9, .8), p.ven_duong(300.2, -4.15, 1.02), 31, tu=g(9), den=g(10.5))


def duoi_bat(p):
    g = lambda t: round(t-10.5, 3)
    p.mau_sac(0, 'ruc_ro')
    bo = p.them('nv_boti01', s=292, lan=-.3, toc_do=14); p.do_vat('dv_musn01', .44, -.3, theo=bo, **MU)
    gio = p.them('gio', s=304, lan=-1.7, toc_do=14)
    ech = p.dien_vien(ECH, s=292, ngang=-5); ech.len_xe(0, bo, 'lai')
    rb = p.dien_vien(ROBOT, s=292, ngang=5); rb.len_xe(0, bo, 'sau')
    banh = p.dien_vien(BANH, s=304, ngang=-4); banh.len_xe(0, gio, 'sau')
    for x in (bo, gio, ech, rb, banh): x.cam_xuc(0, 'cuoi')

    # 10.5 - 12: cả ba lên đường
    ech.lam(0, 'chỉ', den=g(12)); rb.lam(0, 'reo mừng', den=g(12)); bip(p, bo, g(11)); p.am('robot_noi', g(11.5), nv=rb, to=.7)
    p.may_theo(bo, lech=(2.6, -3.1, 1.6), lech2=(3, -3.6, 1.7), nhin=(0, .1, 1.1), tieu_cu=28, tu=0, den=g(12))

    # 12 - 13.5: Bánh ngoái nhìn
    banh.cam_xuc(g(12), 'hao_hung'); banh.dat(g(12), nhin_x=.8); banh.lam(g(11.8), 'reo mừng', den=g(13.5)); p.am('coi_vui', g(12.5), nv=gio, to=.7)
    p.may_theo(gio, lech=(1.6, -3.2, 1.9), nhin=(0, .5, 1.5), tieu_cu=30, tu=g(12), den=g(13.5))

    # 13.5 - 15: lách
    bo.doi_lan(g(13.5), 1.9, trong=.6); bo.doi_lan(g(14.25), -1.7, trong=.6); bo.toc(g(13.5), 14); bo.toc(g(14), 15); gio.toc(g(13), 15); gio.toc(g(15), 15)
    bo.dat(g(13.5), nghieng=0); bo.dat(g(13.75), nghieng=.14); bo.dat(g(14.1), nghieng=0); bo.dat(g(14.5), nghieng=-.14); bo.dat(g(14.9), nghieng=0); p.am('vut', g(13.5), nv=bo); p.am('vut', g(14.25), nv=bo)
    p.hieu_ung(g(13.5), 'la', dai=4)
    p.may_theo(bo, lech=(1.6, -5, .45), lech2=(2.2, -4, .6), nhin=(0, 0, 1.05), tieu_cu=26, tu=g(13.5), den=g(15))

    # 15 - 16.5: bánh cháy
    bo.truot(g(15.1), 'phai', dai=1.2, goc=.6); bo.toc(g(15), 15); bo.toc(g(16.3), 20); p.hieu_ung(g(15.3), 'tia_lua', tai=bo, to=.9, lech=(.6, .9, .1))
    p.may_theo(bo, lech=(3.6, 4.4, 1.5), lech2=(2.8, 4.8, 1.1), nhin=(0, -2, .9), tieu_cu=25, tu=g(15), den=g(16.5))

    # 16.5 - 18: sắp chạm
    bo.doi_lan(g(16), -.3, trong=.6); bo.toc(g(17), 20); bo.toc(g(17.5), 15); bo.toc(g(18), 14); bo.doi_lan(g(17), .7, trong=.7); bo.doi_lan(g(21.6), -1.7, trong=1); gio.toc(g(17.4), 15); gio.toc(g(18.2), 21); gio.toc(g(22), 20)
    banh.dat(g(16.5), nhin_x=.8); banh.lam(g(16.6), 'vẫy', den=g(18)); p.am('cuoi', g(16.5), nv=banh, to=.8); ech.lam(g(16.4), 'chỉ', den=g(17.9))
    p.may_theo(gio, lech=(4.4, -3.2, 1.4), lech2=(4, -2.6, 1.5), nhin=(.3, 2, 1.1), tieu_cu=25, tu=g(16.5), den=g(18))

    # 18 - 19: lấy đà
    gio.doi_lan(g(16.5), -2.3, trong=.7); bo.cam_xuc(g(18), 'ngac_nhien'); ech.cam_xuc(g(18), 'ngac_nhien'); rb.cam_xuc(g(18), 'ngac_nhien')
    bo.dat(g(18.4), chui=0); bo.dat(g(18.8), chui=.1); bo.dat(g(19), chui=0)
    p.may_theo(bo, lech=(1.7, -3.5, 1.7), lech2=(1.6, -3.1, 1.65), nhin=(0, 0, .98), tieu_cu=28, tu=g(18), den=g(19))

    # 19 - 21: bay
    bo.toc(g(21), 14); p.cham_lai(g(19.05), .92, .35); xuong = bo.nhay(g(18.75), cao=1.9)      # lên dốc 18.75, rời dốc 19.0, đáp 21.0
    if abs(xuong-g(21)) > .05: raise ValueError(f'đáp ở {xuong+10.5}, phải là 21')
    for x in (bo, ech, rb): x.cam_xuc(g(19.3), 'cuoi')
    ech.lam(g(19.1), 'reo mừng', den=g(22)); rb.lam(g(19.1), 'reo mừng', den=g(22))
    p.chu(g(19.6), 'OA!', cho='tren_phai', dai=1.1); p.am('truot_len', g(19), nv=bo, to=.7); p.am('reo_ho', g(19.5), to=.5)
    p.may_theo(bo, lech=(4.6, -4, .8), nhin=(0, 0, 1.75), tieu_cu=29, tu=g(19), den=g(21))

    # 21 - 22: đáp, nảy, cười
    p.am('boing', xuong, nv=bo); p.am('cuoi', g(21.5), nv=ech); p.hieu_ung(xuong, 'lap_lanh', tai=bo, to=1.4, lech=(0, .6, .5)); p.hieu_ung(xuong, 'bui', tai=bo, to=1.3); bo.bieu_tuong(g(21.2), 'sao')
    p.may_theo(bo, lech=(2.3, -3.9, 1.5), lech2=(2, -3.3, 1.6), nhin=(0, 0, 1.05), tieu_cu=28, tu=g(21), den=g(22))

    # 22 - 24: mở rộng
    ech.lam(g(22), 'chỉ', den=g(24)); rb.lam(g(22), 'vẫy', den=g(24)); bip(p, bo, g(22.5))
    p.may_theo(bo, lech=(3, 5.5, 2), lech2=(5, 12, 6.5), nhin=(0, -9, .8), tieu_cu=25, tu=g(22), den=g(24))
