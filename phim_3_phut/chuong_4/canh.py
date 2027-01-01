"""Một câu: Phố tuyết trơn làm ai cũng quay tít như múa; Bánh Kem giả làm người tuyết, Bọ Tí đi qua rồi mới khựng lại vì ngọn nến vẫn cháy.
Đáng nhớ nhất: giây 18, Bọ Tí lùi lại nhìn kỹ, người tuyết màu hồng cười toe."""
# CÚ 1 | 0-2 | toàn cảnh | đứng yên trên cao | Phố tuyết Giáng sinh lung linh, Gió chạy trước, Bọ Tí đuổi theo
# CÚ 2 | 2-4 | trung cảnh | chạy trước mũi xe | Bọ Tí, Ếch và Robot ngẩn ngơ ngắm tuyết
# CÚ 3 | 4-5.5 | toàn thân | trượt theo | Giây 4 đường trơn, Gió quay tít, Bánh cười khoái chí
# CÚ 4 | 5.5-7.5 | toàn thân | trượt theo, thấp | Giây 6 tới lượt Bọ Tí quay tít, tuyết tung
# CÚ 5 | 7.5-9 | toàn cảnh | phía trước, cao | Trượt qua trượt lại như múa trên băng
# CÚ 6 | 9-10 | cận mặt | chạy trước mũi xe | Sao quay trên đầu, cả ba cười khanh khách
# CÚ 7 | 10-11 | trung cảnh | đứng yên trước Gió | Ghế sau trống trơn, Bánh đâu mất rồi
# CÚ 8 | 11-12 | cận mặt | tiến vào | Bọ Tí ngơ ngác, dấu hỏi trên đầu
# CÚ 9 | 12-13.5 | toàn thân | ngang đường | Một hàng người tuyết, có một bạn màu hồng đứng cứng đờ
# CÚ 10 | 13.5-14.5 | cận mặt | đứng yên | Bánh nín thở, nến vẫn cháy, Bọ Tí lướt ngang
# CÚ 11 | 14.5-16 | cận mặt | đứng yên | Cánh Cụt biết bí mật: liếc Bánh, liếc theo Bọ Tí, rồi áp má cười khúc khích với ta
# CÚ 12 | 16-17.5 | toàn thân | ngang đường | Bọ Tí khựng lại, rồi lùi từng chút
# CÚ 13 | 17.5-19 | cận mặt | tiến vào | Nhìn kỹ, giây 18: Ồ! Bánh cười toe
# CÚ 14 | 19-20 | toàn thân | trước mũi xe Gió | Bánh vọt đi, Bọ Tí quay đầu xe đuổi
# CÚ 15 | 20-21.5 | trung cảnh | chạy trước mũi xe | Bọ Tí cười lớn, lao theo
# CÚ 16 | 21.5-23 | trung cảnh | chạy trước xe Gió | Manh mối ba: Bánh vẫy gọi
# CÚ 17 | 23-24 | trung cảnh | ngang hông | Bánh chỉ tay về phía trước
# CÚ 18 | 24-25 | toàn cảnh | đứng yên | Hai xe vụt qua dưới hàng đèn
# CÚ 19 | 25-28 | cận mặt | chạy trước mũi xe | Ếch và Robot nhìn nhau, gật đầu, suỵt; Bọ Tí không hay biết
from phim import Phim, Doan

NEN = [dict(hinh='tru', co=[.065, .065, .25], khop='dau', vi_tri=[0, 0, .64], mau='#ffffff', mem=True),
       *[dict(hinh='vong', co=[.085, .03, .085], khop='dau', vi_tri=[0, 0, z], xoay=[78, 0, 0], mau='#2f8fff', mem=True) for z in (.57, .64, .71)]]
LUA = [dict(hinh='cau', co=[.12, .12, .20], khop='dau', vi_tri=[0, 0, .87], mau='#ff8a10', sang=1.6, mem=True), dict(hinh='non', co=[.10, .10, .14], khop='dau', vi_tri=[0, 0, .98], mau='#ff8a10', sang=1.6, mem=True),
       dict(hinh='cau', co=[.075, .135, .12], khop='dau', vi_tri=[0, 0, .84], mau='#fff3a0', sang=3., mem=True)]
BANH = {'mau': 'dv_banh_kem', 'ten': 'Bánh Kem', 'ma': 'banh', 'khoi': NEN + LUA, 'gia_tri': {'mat_to': 1.25, 'mieng_to': 1.2, 'cao': 1.35}}
ECH, ROBOT, CUT = 'Ếch Thể Thao', 'rb_ti_tach', 'Chim Cánh Cụt'
TINH_TANG = {'loai': 'tu_do', 'gia_tri': {'dai': 1.6, 'vang': .25, 'lop': [{'song': 'chuong', 'dai': .8, 'tan_so': 784, 'tat': .3}, {'song': 'chuong', 'bat_dau': .25, 'dai': .8, 'tan_so': 988, 'tat': .3}, {'song': 'chuong', 'bat_dau': .5, 'dai': 1.1, 'tan_so': 1319, 'tat': .45}]}}
L = -1.7


def tao():
    return [Doan('mau_pho_tuyet', 10, truot_bang), Doan('mau_pho_tuyet', 10, nguoi_tuyet), Doan('mau_pho_tuyet', 8, bi_mat)]


def dung_im(nv, t, den, **dang):
    """Giữ nguyên một dáng, không thở, không nhún."""
    nv.lam(t, [(0, dict(dang)), (1, dict(dang))], bpm=60, den=den, vao=.14, ra=.25, tho=False, sua=False)


def canh_nen(p):
    p.mau_sac(0, 'ruc_ro'); p.thoi_tiet('tuyet', manh=.45)


def nhom(p, s, v):
    bo = p.them('nv_boti01', s=s, lan=L, toc_do=v); p.do_vat('dv_musn01', .44, -.3, cao=.93, co=.34, xoay=0, theo=bo)
    ech = p.dien_vien(ECH, s=s-2, ngang=-4); ech.len_xe(0, bo, 'lai'); rb = p.dien_vien(ROBOT, s=s-3, ngang=-4); rb.len_xe(0, bo, 'sau')
    return bo, ech, rb


# ───────── 0-10: đường trơn như múa
def truot_bang(p):
    canh_nen(p); gio = p.them('gio', s=194, lan=L, toc_do=11); bo, ech, rb = nhom(p, 180, 12)
    banh = p.dien_vien(BANH, s=192, ngang=-4); banh.len_xe(0, gio, 'sau')
    for nv in (bo, gio): nv.cam_xuc(0, 'cuoi')
    for nv in (ech, rb, banh): nv.cam_xuc(0, 'vui')
    gio.toc(4, 11); gio.toc(5.4, 8); gio.toc(10, 8); bo.toc(4, 11); bo.toc(6, 10); bo.toc(7.4, 7); bo.toc(10, 6)
    rb.lam(2.1, 'chỉ', den=3.8); ech.lam(2.4, [(0, dict(tay_P='giơ cao, xoè', dau='ngửa 18'))], bpm=60, den=3.8); ech.cam_xuc(2.2, 'ngac_nhien'); ech.cam_xuc(3, 'vui')
    bo.dat(2, trong=.2, nhin_x=.5, nhin_z=.6); bo.dat(3.6, trong=.2, nhin_x=0, nhin_z=0)
    # giây 4: Gió quay tít; giây 6: Bọ Tí quay tít
    gio.cam_xuc(3.95, 'ngac_nhien', trong=.1); gio.xoay(4, vong=2, trong=1.4); gio.cam_xuc(5.2, 'cuoi'); gio.bieu_tuong(5.1, 'sao', dai=1.6); gio.truot(7.2, 'phai', dai=1.3, goc=.7)
    banh.lam(4.1, 'reo mừng', den=5.6); banh.cam_xuc(4, 'vui')
    bo.cam_xuc(5.95, 'ngac_nhien', trong=.1); bo.xoay(6, vong=2, trong=1.4); bo.cam_xuc(7.1, 'cuoi'); bo.bieu_tuong(8.9, 'sao', dai=1.1); bo.truot(7.9, 'trai', dai=1.2, goc=.8)
    for nv in (ech, rb): nv.cam_xuc(5.95, 'ngac_nhien', trong=.1); nv.cam_xuc(6.8, 'vui'); nv.lam(6.05, [(0, dict(tay_P='giơ cao, xoè', dau='nghiêng trái 14')), (1, dict(tay_P='dang chéo lên, xoè', dau='nghiêng phải 14'))], bpm=120, den=9.9)
    for i in range(4): bo.dat(8.9+i*.25, nhin_x=.7*(-1)**i, nghieng=.12*(-1)**(i//2))
    p.am('chuong', .5, to=.5); p.am('truot_len', 4, to=.7); p.am('coi_vui', 5.2, nv=gio, to=.6); p.am('truot_len', 6, to=.7, toc=1.2); p.am('ech_keu', 6.5, nv=ech, to=.7); p.am('chong_mat', 7.5, to=.5); p.am('cuoi', 8.8, to=.8)

    p.may_dung(p.ven_duong(222, 3.6, 3), p.ven_duong(198, -2.2, 1.6), 26, tu=0, den=2)
    p.may_theo(bo, lech=(1.8, -4.2, 1.5), nhin=(0, 0, 1), tieu_cu=28, tu=2, den=4)
    p.may_theo(gio, lech=(3.4, -5.2, 2.2), nhin=(0, 0, 1), tieu_cu=28, tu=4, den=5.5)
    p.may_theo(bo, lech=(2.6, -4.2, 1.4), nhin=(0, 0, .9), tieu_cu=28, tu=5.5, den=7.5)
    p.may_theo(bo, lech=(3.8, 6, 2.6), nhin=(-.3, -4, .7), tieu_cu=27, tu=7.5, den=9)
    p.may_theo(bo, lech=(1.4, -3.8, 1.55), nhin=(0, 0, 1.3), tieu_cu=29, tu=9, den=10)


# ───────── 10-20: hàng người tuyết (giờ ở đây trừ đi 10)
def nguoi_tuyet(p):
    canh_nen(p); gio = p.them('gio', s=213, lan=L, toc_do=0); bo, ech, rb = nhom(p, 189, 6)
    R = -4.1
    ta = p.dien_vien({'mau': 'dv_nguoi_tuyet', 'ma': 'tuyeta'}, s=200, ngang=R, quay=90); banh = p.dien_vien(BANH, s=201.5, ngang=R, quay=90)
    tb = p.dien_vien({'mau': 'dv_nguoi_tuyet', 'ma': 'tuyetb'}, s=203, ngang=R, quay=90); cut = p.dien_vien(CUT, s=204.5, ngang=R, quay=90)
    for nv in (ta, tb): dung_im(nv, 0, 10, dang='đứng', tay='dang chéo xuống, xoè'); nv.cam_xuc(0, 'vui')
    gio.cam_xuc(0, 'cuoi'); gio.dat(.3, trong=.1, nhin_x=.9, nhin_z=.5); gio.dat(.7, trong=.1, nhin_x=-.9, nhin_z=.5)
    bo.cam_xuc(0, 'cuoi'); ech.cam_xuc(0, 'vui'); rb.cam_xuc(0, 'vui')
    bo.toc(.6, 6); bo.toc(1, 0); bo.toc(2.35, 0); bo.toc(2.75, 3.8); bo.toc(5.6, 3.8); bo.toc(5.85, 0); bo.doi_lan(1.2, -1.3, trong=1.6)
    bo.cam_xuc(1, 'ngac_nhien'); bo.bieu_tuong(1.15, 'cham_hoi'); bo.dat(1.1, trong=.15, nhin_x=.9); bo.dat(1.5, trong=.15, nhin_x=-.9)
    bo.cam_xuc(2, 'thuong')
    for i, x in enumerate((-.4, -1, -.5, -1, -.4, -1)): bo.dat(2.5+i*.5, trong=.12, nhin_x=x)
    for nv in (ech, rb): nv.cam_xuc(2, 'treu'); nv.dat(2.2, trong=.2, nhin_x=.9)
    # Bánh giả người tuyết
    dung_im(banh, 0, 7.9, dang='đứng', tay='dang chéo xuống, xoè'); banh.cam_xuc(0, {'phung_phiu': .7, 'ngac_nhien': .3}); banh.dat(3.5, trong=.1, nhin_x=0); banh.dat(3.9, trong=.2, nhin_x=-.9); banh.dat(4.5, trong=.3, nhin_x=.9)
    cut.cam_xuc(0, 'vui'); cut.quay(4.2, goc=42, trong=.3); cut.quay(6.1, goc=90, trong=.3); cut.lam(4.5, [(0, dict(dang='đứng', tay_P='miệng', than='cúi 8'))], bpm=60, den=6.2, vao=.1);
    # Cánh Cụt biết bí mật: liếc Bánh, liếc theo Bọ Tí, nhìn ta, hai cánh áp má cười khúc khích, gật một cái; giây 6 trở lại dáng cũ
    rung = [(.78+j*.11, dict(tay='mắt', hong=(.03*(-1)**j, 0, -.05*(j % 2)), than=(6, 5*(-1)**j, 0), dau=(3, -5*(-1)**j, 0))) for j in range(5)]
    cut.lam(4.5, [(0, dict(dang='đứng', dau='quay trái 24')), (.34, dict(dau='quay trái 28')), (.56, dict(dau='quay phải 26')), (.66, dict(dau='quay phải 26')), *rung, (1.31, dict(tay='mắt', hong=(0, 0, 0), than=(4, 0, 0), dau=(20, 0, 0))), (1.43, dict(tay='mắt', than=(0, 0, 0), dau=(0, 0, 0))), (1.5, dict(tay='mắt'))], bpm=60, den=6, vao=.1, ra=.03, tho=False)
    for t, x in ((4.5, 1.2), (4.9, -1.2), (5.2, 0)): cut.dat(t, trong=.1, nhin_x=x)
    cut.cam_xuc(4.52, {'vui': .5, 'ngac_nhien': .6}, trong=.1); cut.cam_xuc(5.25, {'vui': .8, 'ngac_nhien': .5, 'mi': -.35}, trong=.1); cut.cam_xuc(5.88, 'vui', trong=.1)
    # khựng, lùi lại, nhìn kỹ
    bo.cam_xuc(5.9, 'ngac_nhien', trong=.1); bo.dat(5.9, trong=.1, nhin_x=0); xong = bo.lui(6.4, met=3.6, trong=1)
    bo.dat(6.6, trong=.2, nhin_x=-1); bo.cam_xuc(7.2, 'nham_hiem'); bo.dat(7.4, trong=.2, chui=.06)
    bo.giat_minh(8); bo.dat(7.95, trong=.1, chui=0); p.chu(8.02, 'Ồ!', cho='tren_trai', mau='cam', dai=.9, to=.9); p.rung_may(8, manh=.3)
    banh.cam_xuc(7.95, {'vui': 1, 'ngac_nhien': .2}, trong=.12); banh.lam(7.95, [(0, dict(dang='đứng', tay='dang chéo lên, xoè', than='nghiêng trái 6')), (1, dict(tay='dang chéo lên, xoè', than='nghiêng phải 6'))], bpm=120, den=8.7, vao=.15); banh.di(8.6, ngang=-3.02, kieu='di', den=9); banh.di(9, s=211, ngang=-3.02, kieu='chay', den=10.8)
    for nv in (ech, rb): nv.cam_xuc(7.95, 'vui')
    ech.lam(8.1, [(0, dict(tay_P='giơ cao, xoè'))], bpm=60, den=9.5)
    bo.cam_xuc(9, 'cuoi'); bo.toc(9.1, 0); bo.toc(10, 5); cut.lam(8.9, 'vẫy', den=10)
    p.nen('gio', to=.15); p.tu_dong(dong_co=False); p.nen('dong_co', nv=bo, to=.3)
    p.am('coi_xe', 1.1, nv=bo, toc=1.5, to=.6); p.am('pop', 5.1, to=.5); p.am('phanh_hoi', 5.8, nv=bo, to=.4); p.am('ta_da', 8, to=.7); p.am('cuoi', 8.7, nv=banh, to=.8, toc=1.3)

    p.may_theo(gio, lech=(1.6, -3.2, 1.9), nhin=(0, .5, 1.5), tieu_cu=30, tu=0, den=1)
    p.may_theo(bo, lech=(1.3, -3.9, 1.4), lech2=(1.1, -3.2, 1.35), nhin=(0, 0, 1.05), tieu_cu=32, tu=1, den=2)
    p.may_dung(p.ven_duong(202.3, 3.6, 2.1), p.ven_duong(202.2, R, .95), 36, tu=2, den=3.5)
    p.may_dung(p.ven_duong(201.6, 2.7, 2.7), p.ven_duong(201.5, R, .98), 44, tu=3.5, den=4.5)
    p.may_dung(p.ven_duong(205.75, -2.8, 1), p.ven_duong(204.25, R, .8), 30, tu=4.5, den=6)
    p.may_dung(p.ven_duong(204.2, 3.9, 1.9), p.ven_duong(203.5, R, .9), 31, tu=6, den=7.5)
    p.may_dung(p.ven_duong(205.6, -.2, 1.6), p.ven_duong(201.8, -2.9, .95), 29, tu=7.5, den=9)
    p.may_dung(p.ven_duong(209.5, .6, 1.5), p.ven_duong(203.5, -2.9, .9), 26, tu=9, den=10)


# ───────── 20-28: manh mối ba, rồi bí mật của các bạn (giờ ở đây trừ đi 20)
def bi_mat(p):
    canh_nen(p); gio = p.them('gio', s=222, lan=L, toc_do=10); bo, ech, rb = nhom(p, 208, 9)
    banh = p.dien_vien(BANH, s=220, ngang=-4); banh.len_xe(0, gio, 'sau'); p.tao_am('tinh_tang', TINH_TANG)
    gio.cam_xuc(0, 'cuoi'); banh.cam_xuc(0, 'vui'); bo.cam_xuc(0, 'cuoi'); ech.cam_xuc(0, 'vui'); rb.cam_xuc(0, 'vui')
    bo.toc(1.5, 10); bo.toc(8, 9); gio.toc(4, 10); gio.toc(5, 13); bo.toc(4, 10); gio.toc(8, 13)
    bo.nhay(.3, cao=.3, doc=False); rb.lam(.2, 'reo mừng', den=1.5)
    banh.lam(1.7, 'vẫy', den=2.9); banh.lam(3, 'chỉ', den=4.2); banh.lam(3, [(0, dict(tay_P='ra trước, lên 0.35, chỉ', tay_T='gối', than='cúi 6')), (.5, dict(tay_P='ra trước, lên 0.5, chỉ', tay_T='gối', than='cúi 16')), (1, dict(tay_P='ra trước, lên 0.35, chỉ', tay_T='gối', than='cúi 6'))], bpm=120, den=4, vao=.2, ra=.04); p.am('tinh_tang', 3)
    # bí mật
    for nv in (ech, rb): nv.cam_xuc(5, 'treu')
    ech.lam(5.1, [(0, dict(dau='quay trái 18', than='quay trái 14')), (2, dict(dau='quay trái 18')), (2.5, dict(dau='quay trái 18, cúi 12')), (3, dict(dau='quay trái 18')), (3.5, dict(dau='quay trái 18, cúi 12')), (4, dict(dau='quay trái 14'))], bpm=150, den=6.6)
    ech.dat(5.1, trong=.15, nhin_x=1.3); ech.dat(6.5, trong=.15, nhin_x=0)
    rb.lam(5.3, [(0, dict(dau='cúi 4')), (2, dict(dau='cúi 4')), (2.5, dict(dau='cúi 22')), (3, dict(dau='cúi 2')), (3.5, dict(dau='cúi 22')), (4, dict(dau='cúi 2'))], bpm=150, den=7)
    ech.lam(6.5, [(0, dict(tay_P=dict(o=(.0, .92, .38), ngon='chỉ', long='vào', huong='lên'), dau='quay trái 8, ngửa 6'))], bpm=60, den=8); ech.cam_xuc(6.8, {'vui': .7, 'tron': .3}); rb.cam_xuc(6.8, 'vui'); rb.lam(6.9, 'suỵt', den=8)
    bo.cam_xuc(5, 'cuoi'); bo.dat(5, nhin_x=0); bo.dat(6.5, trong=.2, nhin_x=.3); bo.dat(7.2, trong=.2, nhin_x=0)
    p.am('coi_xe', .4, nv=bo, toc=1.5, to=.8); p.am('coi_vui', 4.2, nv=gio, to=.6); p.am('robot_noi', 6, nv=rb, to=.4); p.am('pop', 7, to=.5)

    p.may_theo(bo, lech=(1.8, -4.2, 1.5), nhin=(0, 0, 1), tieu_cu=28, tu=0, den=1.5)
    p.may_theo(gio, lech=(1.6, -3.2, 1.9), nhin=(0, .5, 1.5), tieu_cu=30, tu=1.5, den=3)
    p.may_theo(gio, lech=(3.1, -2.1, 1.9), nhin=(0, .1, 1.55), tieu_cu=36, tu=3, den=4)      # ngang hông: thấy rõ tay chỉ về phía trước
    p.may_dung(p.ven_duong(281, 3, 1.5), p.ven_duong(258, -1.5, 1.4), 30, tu=4, den=5)
    p.may_theo(bo, lech=(1.75, -3.2, 1.9), lech2=(1.6, -2.95, 1.85), nhin=(0, .1, 1.05), tieu_cu=32, tu=5, den=8)
