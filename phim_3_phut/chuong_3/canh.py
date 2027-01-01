"""Một câu: Bánh Kem rủ cả nhóm chơi "một, hai, ba, đứng im!" giữa đường biển; tới lần thứ ba sát tận mũi thì cả nhóm chụp hụt, húc vui vào nhau.
Đáng nhớ nhất: giây 18, mặt kề mặt mà ai cũng phải đứng im, cố nhịn cười."""
# CÚ 1 | 0-2 | toàn cảnh | đứng yên, biển rực rỡ | Bánh Kem nhún nhảy quay lưng, xa xa Bọ Tí chở Ếch và Robot chạy tới
# CÚ 2 | 2-4 | trung cảnh | chạy trước mũi xe | Cả nhóm thấy bánh, phanh kít, mắt sáng lên
# CÚ 3 | 4-5.5 | trung cảnh | thấp, trước mặt Bánh | Bánh quay lưng, úp mặt đếm một hai ba, sau lưng cả nhóm bò tới từng chút
# CÚ 4 | 5.5-7 | toàn thân | ngang hông, đứng yên | Giây 6 Bánh quay phắt lại: tất cả đứng hình
# CÚ 5 | 7-8 | cận mặt | đứng yên | Ba gương mặt đông cứng, một giọt mồ hôi
# CÚ 6 | 8-10 | trung cảnh | trước mặt Bánh | Bánh quay đi nhảy tiếp, cả nhóm thở phào, xuống xe
# CÚ 7 | 10-11.5 | toàn thân | thấp, ngang hông | Bánh lại úp mặt đếm, cả nhóm nhón chân rón rén như ăn trộm kẹo
# CÚ 8 | 11.5-13 | toàn thân | chếch trước, đứng yên | Giây 12 đứng hình lần hai, một chân còn giơ giữa trời
# CÚ 9 | 13-14 | cận mặt | đứng yên | Ếch và Robot nghiêng ngả mà không dám thở
# CÚ 10 | 14-16 | trung cảnh | trước mặt Bánh | Hết bị nhìn, hai bạn lảo đảo đứng vững rồi tiến nữa
# CÚ 11 | 16-18 | toàn thân | trượt theo | Cả nhóm tới sát ngay sau lưng Bánh
# CÚ 12 | 18-19 | cận mặt | đứng yên | Giây 18 Bánh quay lại: mặt kề mặt
# CÚ 13 | 19-19.5 | cận mặt | đứng yên | Ếch phồng má nhịn cười
# CÚ 14 | 19.5-20 | cận mặt | đứng yên | Robot bịt miệng nhịn cười
# CÚ 15 | 20-21 | toàn thân | trước mũi, thấp | Cả nhóm chồm tới chụp
# CÚ 16 | 21-23 | toàn cảnh | ngang hông | Bánh né nhẹ sang bên, giây 22 cả nhóm húc vui vào nhau, bánh kẹo văng
# CÚ 17 | 23-24 | cận mặt | tiến vào | Ai cũng cười lăn
# CÚ 18 | 24-26 | trung cảnh | chạy trước xe Gió | Bánh đã ngồi trên Gió, vẫy gọi cả nhóm
# CÚ 19 | 26-27 | trung cảnh | ngang hông | Bánh chỉ tay về phía trước: theo tớ nhé
# CÚ 20 | 27-28 | trung cảnh | chạy trước mũi xe | Cả nhóm hớn hở đuổi theo
from phim import Phim, Doan

NEN = [dict(hinh='tru', co=[.065, .065, .25], khop='dau', vi_tri=[0, 0, .64], mau='#ffffff', mem=True),
       *[dict(hinh='vong', co=[.085, .03, .085], khop='dau', vi_tri=[0, 0, z], xoay=[78, 0, 0], mau='#2f8fff', mem=True) for z in (.57, .64, .71)]]
LUA = [dict(hinh='cau', co=[.12, .12, .20], khop='dau', vi_tri=[0, 0, .87], mau='#ff8a10', sang=1.6, mem=True), dict(hinh='non', co=[.10, .10, .14], khop='dau', vi_tri=[0, 0, .98], mau='#ff8a10', sang=1.6, mem=True),
       dict(hinh='cau', co=[.075, .135, .12], khop='dau', vi_tri=[0, 0, .84], mau='#fff3a0', sang=3., mem=True)]
# 'ma' chọn sao cho nhịp chớp mắt tự động không rơi vào sáu giây đứng hình (6-8, 12-14, 18-20)
BANH = {'mau': 'dv_banh_kem', 'ten': 'Bánh Kem', 'ma': 'banh104', 'khoi': NEN + LUA, 'gia_tri': {'mat_to': 1.25, 'mieng_to': 1.2, 'cao': 1.35}}
ECH = {'mau': 'Ếch Thể Thao', 'ten': 'Ếch', 'ma': 'ech106'}
ROBOT = {'mau': 'rb_ti_tach', 'ten': 'Robot', 'ma': 'robot2'}
NHIP = {'bpm': 120, 'nhip': [i*.5 for i in range(80)], 'i_dau': 0, 'phach': 4, 'cao_trao': [], 'nang': [.8]*80, 'tin': 1, 'dai': 40, 'deu': True}
TINH_TANG = {'loai': 'tu_do', 'gia_tri': {'dai': 1.6, 'vang': .25, 'lop': [{'song': 'chuong', 'dai': .8, 'tan_so': 784, 'tat': .3}, {'song': 'chuong', 'bat_dau': .25, 'dai': .8, 'tan_so': 988, 'tat': .3}, {'song': 'chuong', 'bat_dau': .5, 'dai': 1.1, 'tan_so': 1319, 'tat': .45}]}}
L = -1.7


def tao():
    return [Doan('mau_dao_dua', 20, dung_im_ba_lan), Doan('mau_dao_dua', 4, chup_hut), Doan('mau_dao_dua', 4, manh_moi)]


def dung_im(nv, t, den, **dang):
    """Giữ nguyên một dáng, không thở, không nhún."""
    nv.lam(t, [(0, dict(dang)), (1, dict(dang))], bpm=60, den=den, vao=.14, ra=.25, tho=False, sua=False)


def dem(banh, t, den):
    """Bánh quay lưng, hai tay úp mặt, nhún đầu đếm một hai ba theo nhịp nhạc."""
    im = dict(dang='đứng', tay='ngực, xoè, vào 0.3, trước 0.24, lên 0.12'); gat = dict(im, hong='thấp 0.12')
    banh.lam(t, [(0, im), (.5, gat), (1, im)], bpm=120, den=den, vao=.25, ra=.15)


def xe_im(xe, t, den, nhin_x, nhin_z=0., **nut):
    """Xe đứng hình: nét mặt nhắc lại mỗi nửa giây để mắt không tự chớp."""
    xe.dat(t, trong=.1, nhin_x=nhin_x, nhin_z=nhin_z, **nut)
    i = t
    while i < den+.3:
        xe.cam_xuc(i, 'ngac_nhien', trong=.1); i += .5


def san(p, bo_s, bo_v, banh_s, gio_s=240):
    p.mau_sac(0, 'ruc_ro'); p.nen('bien', to=.2); p.tu_dong(dong_co=False, nen=False)
    bo = p.them('nv_boti01', s=bo_s, lan=L, toc_do=bo_v); p.do_vat('dv_musn01', .44, -.3, cao=.93, co=.34, xoay=0, theo=bo)
    gio = p.them('gio', s=gio_s, lan=L, toc_do=0); gio.cam_xuc(0, 'cuoi')
    banh = p.dien_vien(BANH, s=banh_s, ngang=-1.5)
    return bo, gio, banh


# ───────── 0-20: chạy tới, rón rén, đứng hình ba lần
def dung_im_ba_lan(p):
    bo, gio, banh = san(p, 194.2, 10, 234.5)
    ech = p.dien_vien(ECH, s=187, ngang=-4); ech.len_xe(0, bo, 'lai'); rb = p.dien_vien(ROBOT, s=186, ngang=-4); rb.len_xe(0, bo, 'sau')
    p.nen('dong_co', tu=0, den=3.6, nv=bo, to=.6)
    bo.cam_xuc(0, 'cuoi'); ech.cam_xuc(0, 'vui'); rb.cam_xuc(0, 'vui')
    bo.toc(2.9, 10); bo.phanh(2.9, trong=.8); bo.toc(4, 0); bo.toc(4.2, 1.6); bo.toc(5.75, 1.6); bo.toc(5.95, 0)
    bo.cam_xuc(2.7, 'ngac_nhien'); bo.cam_xuc(3.8, 'nham_hiem'); ech.cam_xuc(2.8, {'ngac_nhien': 1}); ech.cam_xuc(3.7, 'treu'); rb.cam_xuc(2.8, {'ngac_nhien': 1}); rb.cam_xuc(3.8, 'treu')
    ech.lam(3.3, 'suỵt', den=5)
    for i, x in enumerate((.8, -.8, .8, -.8)): bo.dat(4.2+i*.35, trong=.1, nhin_x=x)
    p.nhay('nhay_vui', banh, t=0, den=3.7, nhac=NHIP); dem(banh, 3.7, 5.8); banh.cam_xuc(0, 'vui')

    # giây 6: quay phắt lại, đứng hình lần một
    banh.quay(5.72, goc=180, trong=.2); banh.cam_xuc(5.8, {'vui': .5, 'nghi_ngo': .5}, trong=.1); dung_im(banh, 5.8, 8.25, dang='đứng', tay='hông', than='cúi 12', dau='nghiêng trái 12')
    xe_im(bo, 5.9, 8, 1.4, .3, nghieng=.1, ham=.35)
    ech.cam_xuc(5.85, {'ngac_nhien': .9}, trong=.1); dung_im(ech, 5.8, 8.25, tay_P='giơ cao, xoè', tay_T='giơ cao, xoè', dau='quay trái 25'); ech.dat(5.9, trong=.1, nhin_x=-1.4)
    rb.cam_xuc(5.85, {'ngac_nhien': .9}, trong=.1); dung_im(rb, 5.8, 8.25, tay_P='miệng', tay_T='dang chéo lên, xoè', dau='nghiêng phải 22'); rb.dat(5.9, trong=.1, nhin_x=1.4)
    ech.bieu_tuong(7.1, 'mo_hoi')

    # giây 8: thở phào, xuống xe nhón chân
    banh.quay(8.25, goc=0, trong=.3); banh.cam_xuc(8.05, 'vui'); p.nhay('nhay_vui', banh, t=8.5, den=10, nhac=NHIP); dem(banh, 10, 11.8)
    bo.dat(8.1, trong=.2, nhin_x=0, nhin_z=0, nghieng=0, ham=0); bo.cam_xuc(8.5, 'cuoi'); bo.bieu_tuong(8.5, 'mo_hoi')
    ech.lam(8.2, [(0, dict(tay='trước cao', dau='ngửa 8')), (1, dict(tay_P='đỉnh đầu', dau='cúi 14')), (2, dict(tay_P='trán', dau='cúi 6'))], bpm=120, den=9.1)
    for nv in (ech, rb): nv.dat(8.1, trong=.1, nhin_x=0); nv.cam_xuc(8.2, 'met'); nv.cam_xuc(9.2, 'treu')
    a = ech.xuong_xe(9.15); b = rb.xuong_xe(8.3)      # Robot xuống trước, chạy vòng sau đuôi xe sang bên kia
    ech.di(a, s=231.9, ngang=-.2, kieu='ron_ren', den=11.8); rb.di(b, s=227.5, ngang=-.75, kieu='chay', den=b+.5); rb.di(b+.5, s=227.4, ngang=-3.25, kieu='chay', den=b+1.15); rb.di(b+1.15, s=232.2, ngang=-3.3, kieu='chay', den=11.75)
    bo.toc(9.9, 0); bo.toc(10.2, 1); bo.toc(11.7, 1); bo.toc(11.95, 0)

    # giây 12: đứng hình lần hai
    banh.quay(11.72, goc=180, trong=.2); banh.cam_xuc(11.8, {'vui': .5, 'nghi_ngo': .5}, trong=.1); dung_im(banh, 11.8, 14.25, dang='đứng', tay='hông', than='cúi 16', dau='nghiêng phải 14')
    xe_im(bo, 11.9, 14, -1.4, .3, nghieng=-.1, ham=.5)
    ech.cam_xuc(11.85, {'ngac_nhien': .9}, trong=.1); ech.dat(11.9, trong=.1, nhin_x=-1.4)
    dung_im(ech, 11.75, 14.25, dang='đứng', chan_T='nhón', chan_P='co cao', tay='dang ngang, xoè', than='nghiêng trái 14', dau='nghiêng phải 14')
    rb.cam_xuc(11.85, {'ngac_nhien': .9}, trong=.1); rb.dat(11.9, trong=.1, nhin_x=1.4)
    dung_im(rb, 11.75, 14.25, dang='đứng', chan_P='đứng', chan_T='đá sau', tay='trước cao, xoè', than='cúi 20, quay trái 20', dau='ngửa 14, quay trái 45')
    rb.bieu_tuong(13.1, 'mo_hoi')

    # giây 14: lảo đảo, đứng vững, tiến nữa
    banh.quay(14.25, goc=0, trong=.25); banh.cam_xuc(14, 'vui'); p.nhay('nhay_vui', banh, t=14.5, den=16, nhac=NHIP); dem(banh, 16, 17.8)
    for nv, c in ((ech, 1), (rb, -1)):
        nv.cam_xuc(14.1, 'so'); nv.cam_xuc(15.1, 'treu'); nv.dat(14.1, trong=.1, nhin_x=0)
        nv.lam(14.02, [(0, dict(dang='đứng', tay='dang ngang', than=(0, 16*c, 0))), (1, dict(tay_P='giơ cao', tay_T='dang chéo xuống', than=(8, -18*c, 0))), (2, dict(tay_T='giơ cao', tay_P='dang chéo xuống', than=(-6, 14*c, 0))), (3, dict(dang='đứng', tay='trước thấp', than=(6, 0, 0)))], bpm=170, den=15.05)
    ech.di(15.1, s=232.3, ngang=-.2, kieu='ron_ren', den=17.75); rb.di(15.1, s=233.2, ngang=-3.1, kieu='ron_ren', den=17.75)
    bo.cam_xuc(14.5, 'nham_hiem'); bo.dat(14.3, trong=.2, nhin_x=0, nhin_z=0, nghieng=0, ham=0); bo.toc(14.7, 0); bo.toc(15, .32); bo.toc(17.6, .32); bo.toc(17.95, 0)

    # giây 18: mặt kề mặt, đứng hình lần ba
    banh.quay(17.72, goc=180, trong=.2); banh.cam_xuc(17.8, {'vui': .8, 'ngac_nhien': .2}, trong=.1); dung_im(banh, 17.8, 20.6, dang='đứng', tay='gối', than='cúi 20', dau='ngửa 12')
    xe_im(bo, 17.9, 20, .2, .5, ham=.1)
    ech.cam_xuc(17.85, {'phung_phiu': 1, 'ngac_nhien': .3}, trong=.1); dung_im(ech, 17.8, 20.6, dang='đứng', tay='má, xoè', than='cúi 14'); ech.dat(17.9, trong=.1, nhin_x=-1.4)
    rb.cam_xuc(17.85, {'vui': .5, 'ngac_nhien': .5}, trong=.1); dung_im(rb, 17.8, 20.6, dang='đứng', tay_P='miệng, xuống 0.1', tay_T='bụng', than='cúi 8', dau='nghiêng trái 12'); rb.dat(17.9, trong=.1, nhin_x=1.4)

    p.am('coi_xe', .9, nv=bo, toc=1.5, to=.7); p.am('phanh_hoi', 2.95, nv=bo, to=.5); p.am('cuoi', 1.6, nv=banh, to=.5, toc=1.3)
    for t in (4.25, 4.75, 5.25, 10.25, 10.75, 11.25, 15.5, 16.25, 16.75, 17.25): p.am('buoc_chan', t, to=.35)
    for t in (4.5, 5, 5.5, 10.5, 11, 11.5, 16.5, 17, 17.5): p.am('coc_dau', t, to=.45)      # một, hai, ba
    for t in (5.95, 11.95, 17.95): p.am('boing', t, to=.6)
    p.am('chim_hot', 6.6, to=.3, dai=.7); p.am('giot_nuoc', 7.15, to=.5); p.am('hit_ha', 8.3, to=.6); p.am('nhay', 9.5, to=.5)
    p.am('chim_hot', 12.6, to=.3, dai=.7); p.am('giot_nuoc', 13.15, to=.5); p.am('truot_xuong', 14.1, to=.5); p.am('pop', 19, to=.4)

    p.may_dung(p.ven_duong(240.4, 2.6, 2), p.ven_duong(224, -3.3, .5), 30, tu=0, den=2)
    p.may_theo(bo, lech=(3.3, -3.4, 1.35), nhin=(0, 0, 1.1), tieu_cu=28, tu=2, den=4)
    p.may_dung(p.ven_duong(237.8, -.2, 1.3), p.ven_duong(231, -1.75, 1), 36, tu=4, den=5.5)
    p.may_dung(p.ven_duong(232, 3.9, 1.5), p.ven_duong(231.9, -2, 1.05), 27, tu=5.5, den=7)
    p.may_dung(p.ven_duong(232.9, .3, 1.75), p.ven_duong(229.5, -1.7, 1.05), 29, tu=7, den=8)
    p.may_dung(p.ven_duong(237.8, 0, 1.4), p.ven_duong(231, -1.85, 1), 38, tu=8, den=10)
    p.may_dung(p.ven_duong(232, 3.5, .8), p.ven_duong(232, -2, .9), 24, tu=10, den=11.5)
    p.may_dung(p.ven_duong(236.6, 1.9, 1.4), p.ven_duong(232.2, -1.75, .85), 31, tu=11.5, den=13)
    p.may_dung(p.ven_duong(234.6, .1, .9), p.ven_duong(231.4, -1.65, .8), 24, tu=13, den=14)
    p.may_dung(p.ven_duong(237.8, -.3, 1.3), p.ven_duong(232, -1.75, .95), 34, tu=14, den=16)
    p.may_dung(p.ven_duong(233.4, 3.2, 1.2), p.ven_duong(233.2, -2, .85), 27, tu=16, den=18)
    p.may_dung(p.ven_duong(235.1, .75, 1.15), p.ven_duong(233.75, -1.7, .95), 30, tu=18, den=19)
    p.may_theo(ech, lech=(.5, -1.9, 1.1), nhin=(0, 0, .95), tieu_cu=34, tu=19, den=19.5, rung=0)
    p.may_theo(rb, lech=(.2, -2.5, 1.15), nhin=(0, 0, 1.02), tieu_cu=34, tu=19.5, den=20, rung=0)


# ───────── 20-24: chụp hụt, húc vui (giờ ở đây trừ đi 20)
def chup_hut(p):
    bo, gio, banh = san(p, 231.95, 0, 234.5)
    ech = p.dien_vien(ECH, s=232.3, ngang=-.2); rb = p.dien_vien(ROBOT, s=233.2, ngang=-3.1)
    bo.cam_xuc(0, 'cuoi'); bo.nhay(.15, cao=.45, doc=False); bo.toc(1, 0); bo.toc(1.4, 7); bo.va(gio, 2, roi='banh_keo'); bo.toc(2.4, 0)
    for nv in (ech, rb):
        nv.cam_xuc(0, 'vui'); nv.lam(.05, [(0, dict(dang='ngồi xổm', tay='ra sau')), (1, dict(dang='đứng', tay='ra trước, lên 0.2, xoè', than=(16, 0, 0)))], bpm=120, den=1)
    banh.quay(0, goc=180, trong=.05); banh.cam_xuc(0, 'ngac_nhien'); banh.cam_xuc(.9, 'vui')
    banh.lam(.5, [(0, dict(dang='ngồi xổm', tay='đỉnh đầu'))], bpm=60, den=.9, vao=.2, ra=.15); banh.di(.88, s=234, ngang=.9, kieu='chay', den=1.36, quay_mat=False); banh.quay(1.4, goc=60, trong=.3)
    ech.di(1, s=235.2, ngang=-1, kieu='chay', den=2); rb.di(1, s=234.3, ngang=-2, kieu='chay', den=2)
    for nv, d in ((ech, 0), (rb, .1)):
        nv.cam_xuc(2, 'ngac_nhien', trong=.1); nv.bieu_tuong(2.3+d, 'sao'); nv.dien(2.8+d, 'cuoi_lan', den=4)
    banh.lam(1.95, [(0, dict(dang='đứng', tay='ngực, xoè', than='cúi 4')), (1, dict(than='ngửa 4'))], bpm=120, den=4)
    bo.cam_xuc(2.8, 'cuoi'); gio.cam_xuc(2.8, 'cuoi'); p.hieu_ung(2, 'nuoc', tai=bo, to=1.6, lech=(0, -1.4, .3)); p.hieu_ung(2.02, 'lap_lanh', tai=bo, to=1.2, lech=(0, -1.2, 1.2))
    p.chu(2.02, 'Ụp!', cho='tren_trai', mau='cam', dai=.9, to=.9); p.rung_may(2, manh=.6)
    p.am('vut', 1.05, to=.7); p.am('va_cham', 2, to=.7); p.am('nuoc_ban', 2.05, to=.8); p.am('cuoi', 2.9, to=.9); p.am('ech_keu', 3.3, nv=ech, to=.6)

    p.may_dung(p.ven_duong(237.2, .6, 1.0), p.ven_duong(233.2, -1.75, 1), 29, tu=0, den=1)
    p.may_dung(p.ven_duong(236.6, 5.3, 1.5), p.ven_duong(236.3, -2, .95), 26, tu=1, den=3)
    p.may_theo(bo, lech=(1.5, -3.4, 2), lech2=(1.4, -3.1, 1.8), nhin=(.2, .3, .95), tieu_cu=28, tu=3, den=4)


# ───────── 24-28: manh mối hai (giờ ở đây trừ đi 24)
def manh_moi(p):
    bo, gio, banh = san(p, 237, 0, 245, gio_s=247); banh.len_xe(0, gio, 'sau')
    ech = p.dien_vien(ECH, s=235, ngang=-4); ech.len_xe(0, bo, 'lai'); rb = p.dien_vien(ROBOT, s=234, ngang=-4); rb.len_xe(0, bo, 'sau')
    p.tao_am('tinh_tang', TINH_TANG); p.tu_dong(dong_co=True)
    gio.toc(0, 7); gio.toc(2, 8); gio.toc(4, 13); bo.toc(.1, 0); bo.toc(1.2, 8); bo.toc(4, 13)
    banh.cam_xuc(0, 'vui'); banh.lam(.7, 'vẫy', den=1.9); banh.lam(2, 'chỉ', den=3.2); banh.lam(2, [(0, dict(tay_P='ra trước, lên 0.35, chỉ', tay_T='gối', than='cúi 6')), (.5, dict(tay_P='ra trước, lên 0.5, chỉ', tay_T='gối', than='cúi 16')), (1, dict(tay_P='ra trước, lên 0.35, chỉ', tay_T='gối', than='cúi 6'))], bpm=120, den=3, vao=.2, ra=.04); p.am('tinh_tang', 2)
    for nv in (ech, rb): nv.cam_xuc(0, 'vui')
    bo.cam_xuc(0, 'cuoi'); ech.lam(2.6, 'chỉ', den=3.9); rb.lam(2.5, 'reo mừng', den=4); bo.nhay(2.9, cao=.3, doc=False)
    p.am('coi_vui', .1, nv=gio, to=.6); p.am('coi_xe', 2.9, nv=bo, toc=1.5, to=.8)

    p.may_theo(gio, lech=(1.6, -3.2, 1.9), nhin=(0, .5, 1.5), tieu_cu=30, tu=0, den=2)
    p.may_theo(gio, lech=(3.1, -2.1, 1.9), nhin=(0, .1, 1.55), tieu_cu=36, tu=2, den=3)      # ngang hông: thấy rõ tay chỉ về phía trước
    p.may_theo(bo, lech=(1.8, -4.2, 1.5), nhin=(0, 0, 1), tieu_cu=28, tu=3, den=4)
