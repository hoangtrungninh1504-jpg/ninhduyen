"""Một câu: giữa phố đêm đầy pháo hoa, Bọ Tí rượt Bánh Kem trong tiếng cười rồi bay vút qua bầu trời.
Đáng nhớ nhất: giây 18 đến 23, Bọ Tí bay thật chậm giữa pháo hoa."""
# CÚ 1 | 0-2 | toàn cảnh | đứng yên sát đất | Phố đêm rực rỡ, Gió chở Bánh Kem rồi Bọ Tí vọt qua máy
# CÚ 2 | 2-4 | toàn cảnh | trước mũi Gió | Bánh Kem ngoái lại vẫy, Bọ Tí đuổi phía sau
# CÚ 3 | 4-6 | cận mặt | tiến vào | Bọ Tí quyết tâm, bấm còi tin tin
# CÚ 4 | 6-7.5 | toàn thân | bám sau | Phụt lửa vọt đi
# CÚ 5 | 7.5-9 | đặc tả | sát bánh xe | Bánh xe quay tít, lách sang lách về
# CÚ 6 | 9-10.5 | toàn thân | ngang hông | Trượt đuôi, khói mù mịt
# CÚ 7 | 10.5-11.5 | cận mặt | trên xe Gió | Bánh Kem reo vui gọi bạn
# CÚ 8 | 11.5-12.5 | toàn cảnh | từ trên xuống | Bọ Tí đuổi kịp, hai xe sóng đôi
# CÚ 9 | 12.5-14 | toàn thân | trước mũi hai xe | Hai bạn nhìn nhau cười
# CÚ 10 | 14-15 | toàn thân | lùi trước mũi | Bọ Tí vượt lên
# CÚ 11 | 15-16 | toàn cảnh | sát đất nhìn lên | Lao về phía trời pháo hoa
# CÚ 12 | 16-18 | cận mặt | tiến vào | Lặng đi, Bọ Tí nhìn lên dốc, hít một hơi
# CÚ 13 | 18-19.5 | toàn thân | từ dưới nhìn lên | VÙ! Bọ Tí bật khỏi dốc
# CÚ 14 | 19.5-21 | toàn thân | ngang hông | Bay thật chậm ngang trời pháo hoa
# CÚ 15 | 21-22.5 | cận mặt | hạ dần cùng xe | Mặt sung sướng, sao và pháo hoa nở quanh
# CÚ 16 | 22.5-24 | toàn thân | tiến vào | Đáp xuống đúng giây 23, khói, phanh, phố tối dần
from phim import Phim, Doan

# Dán nguyên khối này vào đầu mọi canh.py (app không cho import tệp riêng).
NEN = [dict(hinh='tru', co=[.065, .065, .25], khop='dau', vi_tri=[0, 0, .64], mau='#ffffff', mem=True),
       *[dict(hinh='vong', co=[.085, .03, .085], khop='dau', vi_tri=[0, 0, z], xoay=[78, 0, 0], mau='#2f8fff', mem=True) for z in (.57, .64, .71)]]
LUA = [dict(hinh='cau', co=[.12, .12, .20], khop='dau', vi_tri=[0, 0, .87], mau='#ff8a10', sang=1.6, mem=True), dict(hinh='non', co=[.10, .10, .14], khop='dau', vi_tri=[0, 0, .98], mau='#ff8a10', sang=1.6, mem=True),
       dict(hinh='cau', co=[.075, .135, .12], khop='dau', vi_tri=[0, 0, .84], mau='#fff3a0', sang=3., mem=True)]
BANH = {'mau': 'dv_banh_kem', 'ten': 'Bánh Kem', 'ma': 'banh', 'khoi': NEN + LUA, 'gia_tri': {'mat_to': 1.25, 'mieng_to': 1.2, 'cao': 1.35}}
S0 = 428      # mét lúc bắt đầu chương nhỏ thứ hai: dốc ở giữa cầu, trời thoáng
BANH_TAT = {**BANH, 'khoi': NEN}      # sau khi thổi nến
BONG = {'mau': 'dv_bong_bay', 'ten': 'Bóng Bay', 'ma': 'bong', 'gia_tri': {'mau_chinh': '#ffc81e', 'mau_tay_chan': '#ff8a1f'}}
QUA, ECH, ROBOT, CUT = 'dv_qua', 'Ếch Thể Thao', 'rb_ti_tach', 'Chim Cánh Cụt'


def tao():
    return [Doan('mau_pho_dem', 16, ruot), Doan('mau_pho_dem', 8, bay)]


def bong_no(p, t, q, ngang, cao, i=0, to=3):
    # một bông pháo hoa tự đặt trên trời: chùm tia vàng và sao màu
    c = p.ven_duong(q, ngang, cao); p.hieu_ung(t, 'tia_lua', tai=c, to=to)
    for k in range(3): p.hieu_ung(t+.04+.05*k, 'lap_lanh', tai=c, to=to*.8, mau=((1, .45, .7), (.4, .9, 1), (1, .85, .3))[(i+k) % 3])


def ruot(p):
    bo = p.them('nv_boti01', s=42, lan=-1.7, toc_do=16)
    p.do_vat('dv_musn01', .44, -.3, cao=.93, co=.34, xoay=0, theo=bo)
    gio = p.them('gio', s=54, lan=-1.7, toc_do=16)
    banh = p.dien_vien(BANH, s=54, ngang=-4); banh.len_xe(0, gio, 'sau')
    p.mau_sac(0, 'ruc_ro'); bo.dat(0, sang=1); gio.dat(0, sang=1); gio.cam_xuc(0, 'cuoi'); bo.cam_xuc(0, 'cuoi'); banh.cam_xuc(0, 'vui')
    banh.lam(1.9, 'vẫy', den=4); p.am('coi_vui', 2.5, to=.6, nv=gio)
    bo.cam_xuc(3.9, 'nham_hiem'); p.am('coi_xe', 4.5, to=.7, toc=1.5, nv=bo)
    bo.tang_toc(6, dai=1.2, them=5)
    bo.doi_lan(7.3, .6, trong=.8); bo.doi_lan(8.3, -1.7, trong=.7)
    bo.truot(9, 'trai', dai=1.5, goc=.9)
    banh.cam_xuc(10.3, 'cuoi'); banh.lam(10.4, 'reo mừng', den=11.6); p.am('cuoi', 10.6, to=.6)
    gio.doi_lan(10.4, 1.7, trong=1); bo.toc(10.5, 16); bo.toc(11.5, 22); bo.toc(12.5, 16); bo.cam_xuc(10.5, 'cuoi')
    bo.dat(12.6, trong=.2, nhin_x=.9); gio.dat(12.8, trong=.2, nhin_x=-.9); banh.lam(12.6, 'vẫy', den=14.4); banh.dat(12.6, trong=.2, nhin_x=-.8)
    bo.dat(14.4, trong=.2, nhin_x=0); gio.dat(13.8, trong=.2, nhin_x=0); gio.tang_toc(13.7, dai=1.8, them=13); gio.toc(13.6, 16); gio.toc(14.6, 20); gio.cam_xuc(13.7, 'cuoi'); bo.tang_toc(14.2, dai=1.4, them=6)      # Gió vọt lên trước: Bánh phải tới tiệc trước
    p.may_dung(p.ven_duong(74, .5, .5), p.ven_duong(58, -1.5, 1.4), 22, tu=0, den=2)
    p.may_theo(gio, lech=(1.6, -3.2, 1.9), nhin=(0, .5, 1.5), tieu_cu=28, tu=2, den=4)
    p.may_theo(bo, lech=(1.3, -3.4, 1), lech2=(1, -2.7, 1.1), nhin=(0, 0, .85), tieu_cu=34, tu=4, den=6)
    p.may_theo(bo, lech=(2.6, 4.5, 1.3), lech2=(2.8, 6.5, 1.8), nhin=(0, -2, 1), tieu_cu=24, tu=6, den=7.5)
    p.may_theo(bo, lech=(1.7, .9, .35), nhin=(.2, -4, .9), tieu_cu=22, tu=7.5, den=9)
    p.may_theo(bo, lech=(3.6, -3.6, .7), lech2=(4.6, .5, 1), nhin=(0, .3, .7), tieu_cu=24, tu=9, den=10.5)
    p.may_theo(gio, lech=(1.3, -1.6, 1.9), nhin=(0, .6, 1.6), tieu_cu=32, tu=10.5, den=11.5)
    p.may_theo(bo, lech=(4, -4, 8), nhin=(1, -.8, .5), tieu_cu=25, tu=11.5, den=12.5)
    p.may_theo(bo, lech=(2.6, -5.4, 1.4), lech2=(2.1, -4.6, 1.3), nhin=(2, 0, 1), tieu_cu=25, tu=12.5, den=14)
    p.may_theo(bo, lech=(1.5, -4.4, .6), lech2=(1.2, -3.2, .7), nhin=(.2, 0, .9), tieu_cu=24, tu=14, den=15)
    p.may_theo(bo, lech=(.7, 4.2, .6), lech2=(.7, 5.4, .6), nhin=(.6, -6, 2.5), tieu_cu=21, tu=15, den=16)
    for t, x, z, m in ((14.9, -5, 11, 0), (15.1, 3, 12, 1), (15.4, -1, 13, 2)): bong_no(p, t, 336, x, z, m)


def bay(p):
    bo = p.them('nv_boti01', s=S0, lan=-1.7, toc_do=14)
    p.do_vat('dv_musn01', .44, -.3, cao=.93, co=.34, xoay=0, theo=bo)
    p.mau_sac(0, 'ruc_ro'); bo.dat(0, sang=1); bo.cam_xuc(0, 'thuong'); bo.dat(.2, trong=.5, nhin_z=.9); bo.chop(.9); p.am('hit_ha', .9, to=.5, nv=bo)
    bo.dat(1, trong=.4, nhun=-.1); bo.dat(1.7, trong=.15, nhun=.1); bo.dat(1.9, trong=.2, nhun=0, nhin_z=.3)
    p.cham_lai(2.25, 4.4, .25)
    dap = bo.nhay(1.72, cao=3); p.chu(2, 'VÙ!', kieu='no', cho='tren_trai', mau='hong', dai=.9); p.am('boing', 2, to=.6)
    bo.cam_xuc(1.9, 'cuoi'); bo.dat(2.3, ham=.7, may=1, nham_mat=0); bo.dat(6.6, ham=.6); bo.dat(7.2, ham=.1)
    bo.toc(7.05, 14); bo.toc(7.9, 0); p.mau_sac(7.2, 'cang_thang', trong=.8); bo.dat(7.9, trong=.1, sang=.6)
    for t, q, x, z, m in ((2.1, 22, -11, 11, 0), (2.6, 24, -1, 12, 1), (3.3, 30, -14, 9, 2), (3.8, 34, -12, 11, 0), (4.3, 29, -9, 8, 1), (4.8, 31, -12, 8, 2), (5.1, 29, -3, 9.5, 0), (5.7, 31, -9, 9, 1), (6.2, 34, -12, 8, 2)): bong_no(p, t, S0+q, x, z, m)
    p.hieu_ung(5.1, 'lap_lanh', tai=bo, to=.45, lech=(0, 1.2, 1.5), dai=.5); p.am('phep_thuat', 4.9, to=.5)
    p.may_theo(bo, lech=(.9, -2.9, 1.05), lech2=(.65, -2.2, 1), nhin=(0, 0, .8), tieu_cu=36, tu=0, den=2)
    p.may_theo(bo, lech=(1.6, -5.4, .35), lech2=(1.6, -4, .35), nhin=(0, .5, 2.7), tieu_cu=25, tu=2, den=3.5)
    p.may_theo(bo, lech=(4.4, -3.6, 1.6), lech2=(3.8, -3.6, 1.6), nhin=(0, .1, 3.4), tieu_cu=30, tu=3.5, den=5)
    p.may_theo(bo, lech=(1.2, -3.7, 2.2), lech2=(1.1, -3.3, 1.1), nhin=(-6, 12, 4.3), tieu_cu=32, tu=5, den=6.5)
    p.may_theo(bo, lech=(4, -6, .8), lech2=(3, -4.5, 1), nhin=(0, 0, 1.2), tieu_cu=26, tu=6.5, den=8)
