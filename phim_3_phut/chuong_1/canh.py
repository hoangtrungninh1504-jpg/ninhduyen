"""Một câu: Bọ Tí sắp thổi được nến sinh nhật thì chiếc bánh nhảy dựng lên, mọc chân chạy mất, lại còn vẫy gọi đuổi theo.
Đáng nhớ nhất: giây 3, chiếc bánh bật nhảy; giây 10, Bọ Tí phụt lửa đuổi theo."""
# CÚ 1 | 0-2 | trung | tiến vào | Bọ Tí rón rén tới sát Bánh Kem, hít một hơi thật sâu định thổi nến
# CÚ 2 | 2-3 | cận mặt | đứng yên | Bánh Kem liếc sang ta, tinh nghịch: có trò rồi
# CÚ 3 | 3-4.5 | toàn thân | đứng yên | Boing! Bánh bật nhảy rồi co giò chạy, Bọ Tí giật nảy mình
# CÚ 4 | 4.5-6 | toàn thân | sát đất, xe lao qua máy | Bánh đã ngồi trên xe Gió, phóng vút đi
# CÚ 5 | 6-8 | cận mặt | tiến vào chậm | Bọ Tí ngẩn ra, chớp mắt: ơ, bánh của mình?
# CÚ 6 | 8-10 | toàn thân | thấp, trước mũi | Mày chau lại, nhún xuống lấy đà
# CÚ 7 | 10-11.5 | toàn thân | từ hông ra đuôi | Phụt lửa vọt đi
# CÚ 8 | 11.5-13 | đặc tả | sát bánh xe | Bánh xe quay tít, lá bay
# CÚ 9 | 13-14.5 | toàn thân | trước mũi | Bọ Tí văng đuôi, bẻ lái
# CÚ 10 | 14.5-16 | hai xe | trượt dọc hai xe | Bọ Tí vượt lên ngang Gió, hai bên nhìn nhau cười
# CÚ 11 | 16-17 | trung | chạy trước mũi Gió | Bánh ngoái lại vẫy gọi
# CÚ 12 | 17-18.5 | trung | ngang hông | Bánh chỉ tay về phía trước: theo tớ nhé
# CÚ 13 | 18.5-20 | cận mặt | tiến vào | Bọ Tí hiểu là trò đuổi bắt, cười khoái chí lao theo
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

TINH_TANG = {'loai': 'tu_do', 'gia_tri': {'dai': 1.6, 'vang': .25, 'lop': [{'song': 'chuong', 'dai': .8, 'tan_so': 784, 'tat': .3}, {'song': 'chuong', 'bat_dau': .25, 'dai': .8, 'tan_so': 988, 'tat': .3}, {'song': 'chuong', 'bat_dau': .5, 'dai': 1.1, 'tan_so': 1319, 'tat': .45}]}}


def tao():
    return [Doan('rung', 4.5, sap_thoi_nen), Doan('rung', 15.5, duoi_theo)]


def sap_thoi_nen(p):
    bo = p.them('nv_boti01', s=162.6, lan=-1.7, toc_do=.9)
    p.do_vat('dv_musn01', .44, -.3, cao=.93, co=.34, xoay=0, theo=bo)
    gio = p.them('gio', s=174, lan=-1.7, toc_do=0); gio.cam_xuc(0, 'cuoi')
    banh = p.dien_vien(BANH, s=165.7, ngang=-1.9, quay=118)
    p.mau_sac(0, 'ruc_ro')

    # 0 - 2: nhích tới sát, mắt long lanh, hít hơi
    bo.toc(1, .9); bo.toc(1.5, 0)
    bo.cam_xuc(0, 'cuoi'); bo.dat(0, nhin_x=.1, nhin_z=.35); bo.bieu_tuong(.3, 'tim', dai=1.1)
    bo.dat(1.1, tron=0, chui=0, nhun=0); bo.dat(1.6, tron=1, chui=-.14, nhun=.1); bo.dat(2.9, tron=1, chui=-.14, nhun=.1)
    p.am('hit_ha', 1.1, nv=bo)
    banh.cam_xuc(0, 'vui'); banh.dat(0, nhin_x=-.35)
    p.may_dung(p.ven_duong(166.9, 1.6, 1.15), p.ven_duong(164.8, -1.75, .95), 32, tu=0, den=2)

    # 2 - 3: liếc sang máy
    banh.dat(2.15, nhin_x=-.5); banh.dat(2.35, nhin_x=.1); banh.cam_xuc(2.3, {'cuoi': .8, 'mi_T': 0, 'mi_P': 0, 'may_T': .9}, trong=.2); p.am('pop', 2.35, to=.7)
    banh.quay(1.9, goc=62, trong=.4)
    p.may_dung(p.ven_duong(167, .6, .95), p.ven_duong(165.55, -1.9, 1), 34, tu=2, den=3)

    # 3 - 4.5: bật nhảy, chạy
    banh.cam_xuc(2.95, 'cuoi', trong=.1); banh.lam(2.3, 'nhảy lên', den=3.55); p.am('boing', 3, nv=banh, to=1.2)
    bo.giat_minh(3.1); bo.dat(3.2, tron=0, chui=0, nhun=0)
    p.hieu_ung(3.5, 'bui', tai=banh, to=.7)
    banh.di(3.5, s=170.2, ngang=-1.5, kieu='chạy trốn', den=4.9)
    p.may_dung(p.ven_duong(168.6, 2.9, .95), p.ven_duong(165.9, -1.7, 1.1), 32, tu=3, den=4.5)


def duoi_theo(p):
    g = lambda t: round(t-4.5, 3)          # viết theo giây của chương cho dễ đối chiếu
    p.tao_am('tinh_tang', TINH_TANG); p.mau_sac(0, 'ruc_ro')
    bo = p.them('nv_boti01', s=163.9, lan=-1.7, toc_do=0)
    p.do_vat('dv_musn01', .44, -.3, cao=.93, co=.34, xoay=0, theo=bo)
    gio = p.them('gio', s=174, lan=-1.7, toc_do=0)
    banh = p.dien_vien(BANH, s=174, ngang=-4); banh.len_xe(0, gio, 'sau')

    # 4.5 - 6: Gió phóng vút
    gio.cam_xuc(0, 'cuoi'); banh.cam_xuc(0, 'cuoi'); banh.lam(g(4.6), 'reo mừng', den=g(6))
    gio.toc(g(4.9), 0); gio.tang_toc(g(4.9), dai=1, them=8); gio.toc(g(5.7), 14); gio.toc(g(6.2), 14); gio.toc(g(6.8), 0)
    p.am('coi_vui', g(4.6), nv=gio, to=.8); p.hieu_ung(g(5), 'khoi', tai=gio, to=1, lech=(0, 2.3, .2))
    p.may_dung(p.ven_duong(180.3, 1.4, .8), gio, 27, tu=0, den=g(6))

    # 6 - 8: ngẩn ra
    bo.cam_xuc(0, 'ngac_nhien'); bo.dat(0, nhin_x=.1, nhin_z=0)
    bo.dat(g(6.1), cuoi=-.3, tron=.55, ham=.18); bo.dat(g(8.1), cuoi=-.3, tron=.55, ham=.18); bo.dat(g(8.4), tron=0, ham=0); bo.chop(g(6.5)); bo.chop(g(6.85)); bo.bieu_tuong(g(7), 'cham_hoi', dai=1); p.chu(g(7), 'Ơ?', cho='tren_trai', dai=.9); p.am('pop', g(7), nv=bo)
    bo.dat(g(7), nghieng=0); bo.dat(g(7.25), nghieng=.13); bo.dat(g(7.9), nghieng=.13); bo.dat(g(8.1), nghieng=0)
    p.may_theo(bo, lech=(1.3, -3.5, 1.2), lech2=(1.05, -2.9, 1.15), nhin=(0, 0, .85), tieu_cu=33, tu=g(6), den=g(8))

    # 8 - 10: quyết tâm, nhún lấy đà
    bo.cam_xuc(g(8.2), 'gian', trong=.25); bo.dat(g(8.3), cuoi=0, may=-.4); bo.dat(g(8.6), may=-1); bo.dat(g(11.4), may=-1); bo.dat(g(11.6), may=.2); bo.dat(g(8.6), cuoi=.25)
    bo.dat(g(8.9), nhun=0, chui=0); bo.dat(g(9.15), nhun=-.16); bo.dat(g(9.35), nhun=.08); bo.dat(g(9.6), nhun=-.2, chui=-.12); bo.dat(g(9.95), nhun=-.2, chui=-.12); bo.dat(g(10.2), nhun=0, chui=0)
    p.am('coi_xe', g(8.5), toc=1.5, nv=bo, to=.8); p.am('lo_xo', g(9.1), nv=bo, to=.6); p.hieu_ung(g(9.6), 'bui', tai=bo, to=.6, lech=(0, 1.3, .1))
    p.may_theo(bo, lech=(2, -3.6, .6), lech2=(1.6, -2.9, .5), nhin=(0, 0, .8), tieu_cu=27, tu=g(8), den=g(10))

    # 10 - 11.5: phụt lửa
    bo.toc(g(10), 0); bo.tang_toc(g(10), dai=1.4, them=8); bo.toc(g(11.5), 14)
    p.may_theo(bo, lech=(4.2, -1, .7), lech2=(3, 4.6, 1.3), nhin=(0, 0, .75), tieu_cu=26, tu=g(10), den=g(11.5))

    # 11.5 - 13: sát bánh, lá bay
    bo.toc(g(11.7), 17); bo.toc(g(13), 16); bo.cam_xuc(g(11.5), 'cuoi')
    p.hieu_ung(g(11.5), 'la', dai=4)
    gio.toc(g(10.6), 0); gio.toc(g(11.5), 13); gio.toc(g(15.2), 14)
    p.quay('sat_banh', bo, tu=g(11.5), den=g(13))

    # 13 - 14.5: văng đuôi
    bo.truot(g(13.1), 'trai', dai=1.2, goc=.7)
    p.may_theo(bo, lech=(3.4, -3.6, .7), lech2=(2.2, -4.4, 1), nhin=(0, 0, .8), tieu_cu=26, tu=g(13), den=g(14.5))

    # 14.5 - 16: vượt lên ngang Gió
    bo.doi_lan(g(13.4), 1.7, trong=.9); bo.toc(g(13.5), 22); bo.toc(g(15), 22); bo.toc(g(15.5), 15); bo.toc(g(15.9), 15); bo.toc(g(16.3), 7); bo.toc(g(16.8), 14)
    bo.dat(g(14.9), nhin_x=-.8); bo.dat(g(15.9), nhin_x=-.8); bo.dat(g(16.1), nhin_x=0)
    gio.dat(g(15), nhin_x=.8); banh.dat(g(15), nhin_x=.7); banh.cam_xuc(g(14.6), 'cuoi')
    p.am('cuoi', g(15), nv=banh, to=.7)
    p.may_theo(gio, lech=(5.4, -7.2, 1.3), lech2=(5, -6.2, 1.4), nhin=(1.5, 0, .95), tieu_cu=27, tu=g(14.5), den=g(16))

    # 16 - 18.5: manh mối 1
    banh.dat(g(15.9), nhin_x=.9); banh.dat(g(16.9), nhin_x=.9); banh.dat(g(17.15), nhin_x=-.2)
    gio.toc(g(15.5), 14); gio.toc(g(16), 22); gio.toc(g(17), 15); gio.toc(g(20), 15)
    bo.doi_lan(g(16.25), -.3, trong=.7); bo.doi_lan(g(18.3), -1.7, trong=.9); bo.toc(g(20), 15)
    banh.cam_xuc(g(15.9), 'hao_hung'); banh.quay(g(15.8), nhin=bo); banh.lam(g(15.7), 'vẫy', den=g(16.9)); banh.quay(g(17), goc=0); banh.lam(g(17), [(0, dict(tay_P='ra trước, lên 0.35, chỉ', tay_T='gối', than='cúi 6')), (.5, dict(tay_P='ra trước, lên 0.5, chỉ', tay_T='gối', than='cúi 16')), (1, dict(tay_P='ra trước, lên 0.35, chỉ', tay_T='gối', than='cúi 6'))], bpm=120, den=g(18.5)); p.am('tinh_tang', g(17), nv=banh)
    p.may_theo(gio, lech=(1.6, -3.2, 1.9), nhin=(0, .5, 1.5), tieu_cu=30, tu=g(16), den=g(17))
    p.may_theo(gio, lech=(3.1, -2.1, 1.9), nhin=(0, .1, 1.55), tieu_cu=36, tu=g(17), den=g(18.5))      # ngang hông: thấy rõ tay chỉ về phía trước

    # 18.5 - 20: cười khoái chí lao theo
    bo.cam_xuc(g(18.3), 'cuoi'); bo.bieu_tuong(g(18.7), 'sao', dai=1); bo.dat(g(18.6), nhun=0); bo.dat(g(18.8), nhun=.12); bo.dat(g(19), nhun=-.08); bo.dat(g(19.2), nhun=0)
    p.am('coi_xe', g(19), toc=1.5, nv=bo); p.am('coi_xe', g(19.25), toc=1.5, nv=bo)
    p.may_theo(bo, lech=(1.4, -3.7, 1.1), lech2=(1, -2.8, 1.1), nhin=(0, 0, .85), tieu_cu=33, tu=g(18.5), den=g(20))
