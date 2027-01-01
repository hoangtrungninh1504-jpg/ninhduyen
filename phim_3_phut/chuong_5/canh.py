"""Một câu: tuyết rơi dày, Bọ Tí mải tìm Bánh Kem, ngoái lại thì các bạn đã đi đâu mất, rồi trong màn tuyết một đốm nến hiện ra.
Đáng nhớ nhất: giây 26, ba tiếng chuông và ngọn nến lấp lánh giữa phố tuyết."""
# CÚ 1 | 0-3 | toàn cảnh | tiến gần | Tuyết dày, Bọ Tí chở Ếch và Robot đi chậm dần, rọi đèn tìm Bánh Kem
# CÚ 2 | 3-6 | toàn thân | tiến vào | Cả ba ngó trái ngó phải, xe dừng lại
# CÚ 3 | 6-7.5 | toàn cảnh | đi cùng | Bọ Tí mải nhìn bên kia, Ếch lén nhảy xuống
# CÚ 4 | 7.5-9.5 | trung | đứng cạnh Ếch | Ếch vẫy tay tạm biệt trìu mến, xe đi mất
# CÚ 5 | 9.5-11.5 | toàn cảnh | đi cùng | Ếch nhón chân đi, Robot cũng lén nhảy xuống
# CÚ 6 | 11.5-14 | trung | trước mặt Robot | Robot suỵt với khán giả, Bọ Tí không hay
# CÚ 7 | 14-15.5 | cận mặt | tiến nhẹ | Bọ Tí dừng, cười tươi ngoái ra sau khoe
# CÚ 8 | 15.5-16.5 | trung | nhìn từ sau xuống | Hai ghế trống không
# CÚ 9 | 16.5-18.5 | cận mặt | đứng yên | Nụ cười tắt, nhìn phải, nhìn trái
# CÚ 10 | 18.5-20.5 | dài cảnh | bay cao dần | Bọ Tí nhỏ xíu giữa phố tuyết
# CÚ 11 | 20.5-22 | cận mặt | tiến nhẹ | Mắt rưng rưng, một tiếng tin nhỏ xíu, không ai đáp
# CÚ 12 | 22-24 | trung | đứng yên | Ở góc phố xa, Bánh Kem ôm má lo cho bạn rồi quyết định chạy về
# CÚ 13 | 24-26 | cận mặt | tiến nhẹ | Bọ Tí cúi mũi, mắt nhìn xuống
# CÚ 14 | 26-28 | toàn cảnh | qua vai Bọ Tí | Chuông ngân, đốm nến lấp lánh hiện ra, Bánh Kem vẫy tay
# CÚ 15 | 28-30 | cận mặt | tiến vào | Mắt Bọ Tí sáng bừng, cười, nhún lên vì mừng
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
    return [Doan('mau_pho_tuyet', 14, co_ban), Doan('mau_pho_tuyet', 16, mot_minh)]


def co_ban(p):
    bo = p.them('nv_boti01', s=190, lan=-1.7, toc_do=5)
    p.do_vat('dv_musn01', .44, -.3, cao=.93, co=.34, xoay=0, theo=bo)
    ech = p.dien_vien(ECH, s=188, ngang=-4); ech.len_xe(0, bo, 'lai')
    rb = p.dien_vien(ROBOT, s=187, ngang=-4); rb.len_xe(0, bo, 'sau')
    p.mau_sac(0, 'mat'); p.nen('gio', to=.25); bo.dat(0, sang=.42)
    # đi chậm dần, dừng ngó 5,5-8; nhích; dừng 9,5-11,5; nhích tiếp
    bo.toc(3, 4); bo.toc(5.5, 0); bo.toc(7.5, 0); bo.toc(8.5, 2.2); bo.toc(9, 2.2); bo.toc(10, 0); bo.toc(11.2, 0); bo.toc(12.2, 2.2); bo.toc(14, 2.5)
    bo.cam_xuc(0, 'cuoi')
    for t, x in ((.8, .8), (2, -.8), (3.2, .8), (4.4, -.7), (5.6, -.8), (6.8, -.9), (8, .2), (10, -.8), (11.4, 0)): bo.dat(t, trong=.35, nhin_x=x, nhin_z=.1)
    ech.cam_xuc(0, 'vui'); rb.cam_xuc(0, 'vui'); ech.lam(3.2, 'chỉ', den=4.6); p.am('ech_keu', 3.5, to=.5, nv=ech); p.am('robot_noi', 4.5, to=.4, nv=rb)
    # Ếch lén xuống
    ech.cam_xuc(5.5, 'treu'); ech.xuong_xe(6.2); p.am('pop', 6.3, to=.4)
    ech.quay(7.3, goc=0); ech.cam_xuc(7.4, 'thuong'); ech.cam_xuc(7.9, 'yeu'); ech.lam(8, 'vẫy', den=9.8)
    ech.di(10.3, s=196.5, ngang=6, kieu='ron_ren', toc=1.6)
    # Robot cũng lén xuống
    rb.cam_xuc(9.5, 'treu'); rb.xuong_xe(10.2); p.am('pop', 10.3, to=.4)
    rb.quay(11.15, goc=0); rb.cam_xuc(11.4, 'vui'); rb.lam(11.6, 'suỵt', den=13.3); p.am('robot_noi', 11.7, to=.3, toc=1.4, nv=rb)
    rb.di(13.5, s=219, ngang=.8, kieu='ron_ren', toc=1.6)
    p.may_theo(bo, lech=(4.2, -8.5, 2.6), lech2=(3, -6.3, 2), nhin=(0, 0, 1.1), tieu_cu=28, tu=0, den=3)
    p.may_theo(bo, lech=(1.8, -4.2, 1.5), lech2=(1.6, -3.8, 1.5), nhin=(0, 0, 1.05), tieu_cu=30, tu=3, den=6)
    p.may_theo(bo, lech=(4, -3.6, 1.5), nhin=(.5, .4, .9), tieu_cu=26, tu=6, den=7.5)
    p.may_theo(ech, lech=(1, -2.9, 1.1), nhin=(0, 0, .8), tieu_cu=30, tu=7.5, den=9.5)
    p.may_theo(bo, lech=(4, -3.6, 1.5), nhin=(.5, .4, .9), tieu_cu=26, tu=9.5, den=11.5)
    p.may_theo(rb, lech=(.9, -2.6, .9), nhin=(0, 0, .7), tieu_cu=30, tu=11.5, den=14)
    for _ in range(2): p.hieu_ung(0, 'tuyet', to=3)
    p.thoi_tiet('tuyet', manh=2)


def mot_minh(p):
    bo = p.them('nv_boti01', s=222, lan=-1.7, toc_do=2.5)
    p.do_vat('dv_musn01', .44, -.3, cao=.93, co=.34, xoay=0, theo=bo)
    gio = p.them('gio', s=251, lan=-1.7, toc_do=0)
    banh = p.dien_vien(BANH, s=247, ngang=-.1, quay=180)
    p.tao_am('tinh_tang', TINH_TANG)
    p.mau_sac(0, 'mat'); p.mau_sac(3, 'buon', trong=2.5); p.mau_sac(7.96, 'mat', trong=.03); p.mau_sac(9.96, 'buon', trong=.03); p.mau_sac(12, 'am', trong=1.5); p.nen('gio', to=.3); bo.dat(0, sang=.42)
    bo.toc(.5, 2); bo.toc(1, 0)
    # cười khoe ra sau, rồi nụ cười tắt, nhìn trái nhìn phải
    bo.cam_xuc(0, 'cuoi'); bo.dat(.5, trong=.25, nhin_x=.9, nhin_z=.5, nghieng=.08)
    bo.cam_xuc(2.9, 'thuong', trong=.3); bo.dat(1.6, trong=.3, nghieng=0, nhin_x=.9, nhin_z=.3); bo.dat(3, trong=.25, nhin_x=-.9, nhin_z=0); bo.dat(3.6, trong=.25, nhin_x=.9); bo.dat(4.3, trong=.3, nhin_x=.2)
    bo.cam_xuc(3.5, 'buon', trong=.8)
    bo.dat(6.6, trong=.8, chui=.1, nhin_z=-.5, nghieng=.06); p.am('coi_xe', 7.5, to=.45, toc=1.5, nv=bo); bo.dat(7.4, trong=.1, nhun=.1); bo.dat(7.6, trong=.3, nhun=0)
    bo.dat(8.2, trong=.4, nhin_x=-.5); bo.dat(10, trong=.5, nhin_x=.2, nhin_z=-.8, chui=.14)
    # Bánh ở xa lo cho bạn
    banh.cam_xuc(0, {'buon': .4, 'so': .2}); banh.lam(7.7, [(0, dict(tay='má, xuống 0.5', dau='nghiêng trái 10')), (1, dict(tay='má, xuống 0.5', dau='nghiêng phải 10'))], bpm=90, den=9.1); banh.cam_xuc(9.1, 'quyet_tam'); banh.di(9.2, s=230, ngang=-.1, kieu='chay', den=11.9)
    banh.cam_xuc(11.5, 'vui'); banh.lam(12, 'vẫy', den=16); p.am('tinh_tang', 12)
    p.mo_nen(12, 14, manh=0); p.hieu_ung(12, 'lap_lanh', tai=banh, to=1.2, lech=(0, 0, 2), dai=2.2)
    # thấy rồi
    bo.cam_xuc(12.2, 'ngac_nhien', trong=.15); bo.dat(12.1, trong=.2, nhin_x=0, nhin_z=.2, chui=0, nghieng=0); bo.cam_xuc(14.2, 'cuoi', trong=.3); bo.nhay(15, cao=.3, doc=False); p.am('coi_xe', 15, to=.6, toc=1.5, nv=bo); p.am('cuoi', 15.2, to=.5, toc=1.3)
    bo.bieu_tuong(15, 'sao')
    p.may_theo(bo, lech=(1.5, -3.4, 1.7), lech2=(1.4, -3.2, 1.7), nhin=(0, .1, .95), tieu_cu=32, tu=0, den=1.5)
    p.may_theo(bo, lech=(.9, 2.7, 2.6), nhin=(0, -.1, .6), tieu_cu=28, tu=1.5, den=2.5)
    p.may_theo(bo, lech=(1, -2.9, 1.2), nhin=(0, 0, .85), tieu_cu=36, tu=2.5, den=4.5)
    p.may_theo(bo, lech=(5, -12, 5), lech2=(5.5, -17, 9), nhin=(0, 1, .8), tieu_cu=26, tu=4.5, den=6.5)
    p.may_theo(bo, lech=(1, -3.1, 1.15), lech2=(.9, -2.8, 1.1), nhin=(0, 0, .74), tieu_cu=36, tu=6.5, den=8)
    p.may_theo(banh, lech=(-.9, -2.8, .8), nhin=(0, 0, .95), tieu_cu=28, tu=8, den=10)
    p.may_theo(bo, lech=(.4, -2.9, .95), lech2=(.35, -2.6, .9), nhin=(0, 0, .74), tieu_cu=38, tu=10, den=12)
    p.may_theo(bo, lech=(2, 5, 1.6), lech2=(1.9, 4.2, 1.5), nhin=(.9, -8, 1.0), tieu_cu=46, tu=12, den=14)
    p.may_theo(bo, lech=(1.3, -3.6, 1.1), lech2=(1, -2.7, 1.05), nhin=(0, 0, .95), tieu_cu=32, tu=14, den=16)
    for _ in range(2): p.hieu_ung(0, 'tuyet', to=3)
    p.thoi_tiet('tuyet', manh=2)
