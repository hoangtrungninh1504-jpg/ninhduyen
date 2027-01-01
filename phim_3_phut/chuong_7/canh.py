"""Một câu: trong bóng tối Bọ Tí ngơ ngác dừng lại, đèn bừng lên, hóa ra cả cuộc rượt đuổi là để dẫn bạn tới bữa tiệc sinh nhật của mình.
Đáng nhớ nhất: giây 11, Bọ Tí thổi phù cây nến mà cả phim đuổi theo."""
# CÚ 1 | 0-1.5 | cận mặt | lùi nhẹ trước mũi xe | Trong bóng tối, Bọ Tí lăn chậm rồi dừng, mắt nhìn quanh hồi hộp
# CÚ 2 | 1.5-2.5 | toàn thân | thấp ngang mắt, sát nhóm | HÚ! Đèn bừng sáng, cả sáu bạn nhảy lên reo mừng, ai cũng thấy mặt
# CÚ 3 | 2.5-4 | toàn cảnh | bên vai Bọ Tí | Bọ Tí giật nảy trước cả bữa tiệc, pháo giấy bay khắp nơi
# CÚ 4 | 4-5.5 | trung | đứng yên | Ếch giả vờ che Quà, Cánh Cụt cười khúc khích, rồi ta đa: Quà vẫy tay!
# CÚ 5 | 5.5-7 | trung | đứng yên | Robot cũng thôi giấu: Bóng Bay nhảy ra
# CÚ 6 | 7-8.5 | cận mặt | tiến vào | Bọ Tí ngỡ ngàng, hiểu ra, mắt rưng rưng cười
# CÚ 7 | 8.5-10 | cận hai mặt | đứng yên ngang hông | Bánh Kem chạy tới trước mặt, cười tươi, nghiêng nến về phía Bọ Tí
# CÚ 8 | 10-11 | cận mặt | đứng yên | Cả nhóm nín thở, Bọ Tí ngả ra sau lấy hơi thật sâu
# CÚ 9 | 11-12 | cận hai mặt | đứng yên ngang hông | Phù! Luồng hơi lấp lánh bay tới, lửa tắt, khói nhỏ, Bánh cười toe
# CÚ 10 | 12-14 | toàn cảnh | tiến vào | Cả nhóm nhảy múa kín khung hình, Bánh dẫn đầu
# CÚ 11 | 14-16 | toàn thân | lướt ngang hàng nhảy | Từng bạn nhún nhảy đúng nhịp
# CÚ 12 | 16-18 | trung | sát đất nhìn lên | Bánh Kem nhảy giữa trời pháo hoa
# CÚ 13 | 18-20 | trung | đứng yên | Bọ Tí nhún nhảy cùng Bánh Kem và Cánh Cụt
# CÚ 14 | 20-22 | trung | đứng yên | Quà, Ếch, Bóng Bay, Robot và xe Gió tưng bừng
# CÚ 15 | 22-24 | toàn cảnh | vòng quanh | Cả nhóm quây quanh, Ếch lên xe Bọ Tí vẫy tay
# CÚ 16 | 24-26 | cận hai mặt | tiến vào rồi dừng | Bọ Tí và Bánh Kem áp má cười, tim bay, hình khép tròn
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
NHIP = {'bpm': 120, 'nhip': [i*.5 for i in range(80)], 'i_dau': 0, 'phach': 4, 'cao_trao': [], 'nang': [.8]*80, 'tin': 1, 'dai': 40, 'deu': True}
CHE = dict(tay='dang ngang')                                  # đúng dáng Ếch chắn che ở chương 2
CHE_RB = dict(tay_P='dang ngang', tay_T='hông')               # đúng dáng Robot chắn che ở chương 2
MOI = dict(tay_T='dang ngang, trước 0.2, xoè', tay_P='hông', than='cúi 6')                       # đưa tay mời bạn bước ra
NGHIENG = dict(tay='dang chéo xuống, trước 0.3, xoè', than='cúi 5, nghiêng trái 11', dau='nghiêng trái 9', hong=(0, 0, -.1))      # quay 3/4 về máy, nghiêng nến về phía Bọ Tí, hai tay mời
# nhảy riêng cho Bánh và Quà (mặt nằm ngay trên thân): tay chỉ đi vòng ngoài, không ngang mặt; lắc hông và nhún đúng phách
CAO, NGANG, CHEO, THAP = 'giơ cao, ra 0.3, xoè', 'dang ngang, ra 0.05, xoè', 'dang chéo lên, xoè', 'dang chéo xuống, xoè'
def dieu(ds): return [x for i, (P, T, h) in enumerate(ds) for x in ((i, dict(tay_P=P, tay_T=T, hong=(.1*h, 0, -.07), than=f"nghiêng {'trái' if h < 0 else 'phải'} 7", dau=f"nghiêng {'trái' if h < 0 else 'phải'} 4")), (i+.5, dict(hong=(.05*h, 0, .03))))]
MUA_1 = dieu([(NGANG, NGANG, 1), (CHEO, CHEO, -1), (CAO, THAP, 1), (THAP, CAO, -1), (NGANG, NGANG, 1), (CHEO, CHEO, -1), (CAO, CAO, 1), (CHEO, CHEO, -1)])
MUA_2 = dieu([(CAO, CAO, 1), (CHEO, CHEO, -1), (CAO, CAO, 1), (NGANG, NGANG, -1), (CAO, NGANG, 1), (NGANG, CAO, -1), (CAO, CAO, 1), (CHEO, CHEO, -1)])


def tao():
    return [Doan('mau_pho_dem', 11, bat_ngo), Doan('mau_pho_dem', 11, nhay_mua), Doan('mau_pho_dem', 4, ap_ma)]


def bo_ti(p, s, lan, toc_do=0):
    bo = p.them('nv_boti01', s=s, lan=lan, toc_do=toc_do); p.do_vat('dv_musn01', .44, -.3, cao=.93, co=.34, xoay=0, theo=bo); return bo


def phao_giay(p, t, cho, to=1.8):
    for c in cho: p.hieu_ung(t, 'phao_giay', tai=p.ven_duong(*c), to=to)


def trong_xe(p, s, lan):
    """Đổi chỗ (mét dọc, mét ngang, cao) sang lech của máy bám theo xe đứng ở s, lan."""
    O = p.ven_duong(s, lan, 0); u = p.ven_duong(s, lan+1, 0)-O
    def doi(a, b, c): d = p.ven_duong(a, b, c)-O; return (d.x*u.x+d.y*u.y, -d.x*u.y+d.y*u.x, d.z)
    return doi


# ───────── 0 - 11: tối, òa sáng, hiểu ra, chìa nến (nến đang cháy) ─────────
def bat_ngo(p):
    V = p.ven_duong
    bo = bo_ti(p, 317.9, -1.7, 1.6); bo.toc(.35, 1.6); bo.toc(1., 0)
    banh = p.dien_vien(BANH, s=323, ngang=-1.7, quay=180)
    ech = p.dien_vien(ECH, s=323.7, ngang=.3, quay=180); qua = p.dien_vien(QUA, s=324.5, ngang=-.6, quay=180)
    rb = p.dien_vien(ROBOT, s=323.7, ngang=-2.85, quay=180); bong = p.dien_vien(BONG, s=324.9, ngang=-1.45, quay=180)
    cut = p.dien_vien(CUT, s=323.1, ngang=1.2, quay=180)
    gio = p.them('gio', s=329, lan=.3, toc_do=0, nguoc=True)
    ban = (ech, qua, rb, bong, cut, banh)

    # 0 - 1.5: bóng tối, chỉ thấy mắt và đèn
    for k in range(36): p.hieu_ung(max(0, k/24-.001), 'loe_sang', to=.6, dai=.1, mau=(.004, .006, .03))
    p.mau_sac(0, 'cang_thang', .01); bo.dat(0, sang=1); bo.dat(1.46, trong=.03, sang=.3); bo.cam_xuc(0, 'so', trong=.01); bo.dat(0, nhin_x=0, cuoi=-.2)
    bo.dat(.3, trong=.15, nhin_x=-.9); bo.dat(.75, trong=.15, nhin_x=.9); bo.dat(1.2, trong=.12, nhin_x=0); bo.chop(1.15)
    p.may_theo(bo, lech=(1.1, -3.2, 1.1), lech2=(.95, -2.8, 1.1), nhin=(0, 0, .85), tieu_cu=33, tu=0, den=1.5)

    # 1.5 - 2.5: HÚ! nhìn qua vai Bọ Tí
    p.mau_sac(1.5, 'vui', .05); p.hieu_ung(1.5, 'loe_sang', to=.45, dai=.3, mau=(1, .93, .7)); p.chu(1.5, 'HÚ!', kieu='no', cho=(-.55, .72), mau='cam', dai=1, to=.8)
    bo.giat_minh(1.55); bo.dat(1.6, trong=.1, ham=.6); bo.dat(3.2, ham=.45); bo.nhay(2.6, cao=.4, doc=False)
    for i, x in enumerate(ban): x.cam_xuc(0, 'hao_hung'); x.lam(1.3, 'reo mừng', den=(3.9, 3.7, 5.3, 5.2, 3.9, 4)[i], bpm=120, vao=.2)
    gio.cam_xuc(0, 'cuoi'); gio.nhay(1.6, cao=.5, doc=False); gio.lac_lu(2.5, 4)
    phao_giay(p, 1.5, ((326, 3.4, .5), (326, -5.4, .5))); phao_giay(p, 2.5, ((325.5, 3.8, .5), (322, -5.3, .5)), 1.8)
    p.am('pop', 1.5, to=1.2); p.am('ta_da', 1.5); p.am('reo_ho', 1.6, to=.9); p.am('boing', 1.65, nv=bo, to=.8); p.am('coi_vui', 2.5, nv=gio, to=.6)
    p.may_dung(V(318.9, -.1, 1.2), V(323.4, -.85, 1.16), 31, tu=1.5, den=2.5)
    # 2.5 - 4: toàn cảnh tiệc
    p.may_dung(V(317.7, 1.45, 1.45), V(322.1, -1.4, 1), 26, tu=2.5, den=4)

    # 4 - 5.5: Ếch nhảy ra che Quà cho vui (dáng chương 2), rồi bước sang bên: ta đa!
    ech.di(3.95, s=323.7, ngang=-.45, den=4.3, quay_mat=False); bong.di(3.97, s=324.8, ngang=-3, den=4.35, quay_mat=False); ech.lam(3.9, [(0, CHE), (1, CHE)], bpm=60, den=4.65, vao=.15, ra=.2); ech.cam_xuc(3.9, 'treu'); cut.cam_xuc(3.9, 'cuoi'); cut.lam(3.9, [(0, dict(tay='buông, ra 0.15', hong=(0, 0, -.06), dau='nghiêng trái 12')), (.5, dict(hong=(0, 0, .05), dau='nghiêng trái 6')), (1, dict(hong=(0, 0, -.06), dau='nghiêng phải 12')), (1.5, dict(hong=(0, 0, .05), dau='nghiêng phải 6'))], bpm=240, den=4.85, vao=.1)      # cười khúc khích, rồi ta đa
   
    cut.di(4.35, s=323.3, ngang=1.95, den=4.8, quay_mat=False); ech.di(4.6, s=323.6, ngang=.75, den=5.05, quay_mat=False); ech.lam(5.05, [(0, MOI), (1, MOI)], bpm=60, den=7.8); ech.cam_xuc(4.9, 'cuoi')
    qua.di(4.7, s=323.5, ngang=-.5, den=5.15, kieu='chay'); qua.lam(5.1, 'vẫy', den=7.8); qua.cam_xuc(4.5, 'vui'); cut.lam(4.9, [(0, dict(tay='dang ngang, lên 0.25, xoè', than='cúi -8')), (1, dict(tay='dang ngang, lên 0.35, xoè', than='cúi -8', hong=(0, 0, -.04)))], bpm=120, den=7.8, vao=.15)
    p.am('ech_keu', 4.1, nv=ech, to=.7); p.am('boing', 4.65, nv=ech, to=.7); p.am('pop', 5, nv=qua); p.hieu_ung(5.05, 'lap_lanh', tai=qua, to=.7, lech=(0, .7, 1.3))
    p.may_dung(V(319.9, .3, 1.2), V(323.5, .62, .9), 33, tu=4, den=5.5)
    # 5.5 - 7: Robot y như vậy: Bóng Bay!
    rb.lam(5.35, [(0, CHE_RB), (1, CHE_RB)], bpm=60, den=6.1, vao=.12, ra=.2); rb.cam_xuc(5.3, 'treu')
    rb.di(6.05, s=323.7, ngang=-4.3, den=6.5, quay_mat=False); rb.cam_xuc(6.3, 'cuoi'); rb.lam(6.5, 'vỗ tay', den=8)
    bong.di(6.1, s=323.5, ngang=-3, den=6.55, kieu='chay'); bong.lam(6.5, 'reo mừng', den=8, bpm=120); bong.cam_xuc(6, 'vui')
    p.am('robot_noi', 5.6, nv=rb, to=.7); p.am('boing', 6.1, nv=rb, to=.7); p.am('pop', 6.4, nv=bong); p.hieu_ung(6.45, 'lap_lanh', tai=bong, to=.7, lech=(0, .7, 1.5))
    p.may_dung(V(320.2, -3, 1.2), V(323.5, -3.65, .95), 33, tu=5.5, den=7)

    # 7 - 8.5: Bọ Tí ngỡ ngàng, rồi mắt rưng rưng cười
    bo.cam_xuc(5, 'ngac_nhien', trong=.3); bo.dat(6.8, nhin_x=-.5, ham=.35, nhin_z=.1); bo.dat(7.15, nhin_x=.5); bo.dat(7.4, nhin_x=0); bo.chop(7.5)
    bo.dat(7.55, trong=.3, cuoi=1, may=1, ham=.15, nham_mat=.16, tron=0); bo.dat(8.5, nhun=0); bo.bieu_tuong(7.85, 'tim', dai=1.2)
    bo.dat(7.6, nghieng=0); bo.dat(7.9, nghieng=.1); bo.dat(8.3, nghieng=-.05); bo.dat(8.6, nghieng=0)
    p.am('coi_xe', 7.9, nv=bo, toc=1.5, to=.5)
    p.may_theo(bo, lech=(.95, -3.1, 1.1), lech2=(.75, -2.65, 1.05), nhin=(0, 0, .78), tieu_cu=35, tu=7, den=8.5)

    # 8.5 - 10: Bánh tới trước mặt, nghiêng nến mời thổi
    banh.cam_xuc(4, 'vui'); banh.lam(4, 'vỗ tay', den=7.9); banh.quay(8.85, goc=112, trong=.25); banh.di(8, s=321.7, ngang=-1.8, den=8.9, kieu='nhun_nhay'); banh.cam_xuc(8.5, 'cuoi')
    banh.lam(8.85, [(0, dict(tay='dang chéo xuống, xoè')), (1, dict(tay='dang chéo xuống, xoè'))], bpm=60, den=9.45, vao=.2); banh.lam(9.35, [(0, NGHIENG), (1, NGHIENG)], bpm=60, den=11.5, vao=.35); banh.dat(9, trong=.2, nhin_x=.75, nhin_z=-.2); p.am('hit_ha', 9.9, to=.5)
    p.may_dung(V(321.9, 1.9, 1.2), V(320.45, -1.72, 1), 34, tu=8.5, den=10)
    for x in ban[:-1]: x.cam_xuc(8.5, 'ngac_nhien')
    for x, a, b in ((ech, 316.6, -.5), (cut, 315.2, -1)): x.di(8.05, s=319, ngang=4.1 if x is ech else 5.2, den=8.85, kieu='chay'); x.di(8.9, s=a, ngang=b, den=9.6, kieu='chay'); x.quay(9.6, goc=0, trong=.2)      # chạy vòng ra sau lưng Bọ Tí, nín thở chờ
    # 10 - 11: Bọ Tí ngả ra sau lấy hơi
    bo.dat(9, trong=.2, nhin_z=.25, nham_mat=0, ham=0); bo.dat(9.3, chui=0, nhun=0); bo.dat(9.75, chui=-.16, nhun=.08, nhin_z=.5); bo.dat(10.75, chui=-.3, nhun=.14, ham=.6, tron=.5, may=1); bo.dat(11, chui=-.3)
    p.may_theo(bo, lech=(1.5, -2.3, 1.2), nhin=(.3, 0, .95), tieu_cu=30, tu=10, den=11)


# ───────── 11 - 22: thổi nến, nhảy múa (nến đã tắt) ─────────
def nhay_mua(p):
    V = p.ven_duong; p.mau_sac(0, 'vui')
    p.tao_am('phu', {'loai': 'tu_do', 'gia_tri': {'dai': .9, 'vang': .1, 'lop': [{'song': 'on_hong', 'dai': .7, 'to': .9, 'tat': .25, 'vao': .05, 'loc': 'dai', 'loc_hz': [[0, 500], [.3, 1800], [1, 500]]}]}})
    bo = bo_ti(p, 319, -3); gio = p.them('gio', s=316.8, lan=3, toc_do=0)
    banh = p.dien_vien(BANH_TAT, s=321.7, ngang=-3.1, quay=112); lua = p.dien_vien({**BANH, 'ma': 'banhlua'}, s=321.7, ngang=-3.1, quay=112)      # bản còn lửa đứng trùng khít, biến mất khi hơi thổi tới nến
    ech = p.dien_vien(ECH, s=321.8, ngang=1.75); rb = p.dien_vien(ROBOT, s=320.9, ngang=2.9); cut = p.dien_vien(CUT, s=319, ngang=-.45); qua = p.dien_vien(QUA, s=320.5, ngang=.5); bong = p.dien_vien(BONG, s=319.4, ngang=1.1, co=1.2)
    nhom = (banh, ech, rb, cut, qua, bong)

    # 11 - 12: phù! tắt nến
    bo.cam_xuc(0, 'cuoi', trong=.01); bo.dat(0, chui=-.3, nhun=.14, ham=.3, tron=1, nhin_z=.5); bo.dat(.1, chui=-.2, nhun=.1, tron=1); bo.dat(.5, chui=-.2, nhun=.1, tron=1, ham=.25); bo.dat(.75, chui=0, nhun=0, nhin_z=.1, tron=0, ham=.5, cuoi=1)
    
    for x in (banh, lua): x.lam(-1, [(0, NGHIENG), (1, NGHIENG)], bpm=60, den=.5, vao=.1, ra=.2); x.cam_xuc(-1, 'cuoi'); x.dat(0, nhin_x=.75, nhin_z=-.2)
    lua.lam(.24, {0: dict(bay=400), 1: dict(bay=400)}, nhip=1, bpm=60, den=12, vao=.02); banh.dat(.5, nhin_x=.75, nhin_z=-.2); banh.dat(.8, nhin_x=.2, nhin_z=0)
    banh.lam(.45, [(0, dict(tay=CHEO, hong=(0, 0, -.1))), (.5, dict(tay=CAO, hong=(0, 0, .14))), (1, dict(tay=CAO, hong=(0, 0, -.05)))], bpm=120, den=1, vao=.12, ra=.1)
    p.am('phu', 0, nv=bo, to=1.3); p.am('pop', .5); p.am('reo_ho', .5); p.am('vo_tay', .9, to=.7)
    MIENG, TIM_NEN = V(320.25, -3, .7), V(321.85, -2.95, 1.5)
    for i in range(5): p.hieu_ung(.02+i*.04, 'khoi', tai=MIENG+(TIM_NEN-MIENG)*(i/5), to=.2, dai=.1, mau=(1, 1, 1)); p.hieu_ung(max(0, i*.03-.05), 'lap_lanh', tai=MIENG+(TIM_NEN-MIENG)*((i+.5)/5.5), to=.2, mau=(1, 1, 1))      # luồng hơi trắng từ miệng tới nến
    p.hieu_ung(.26, 'khoi', tai=TIM_NEN, to=.2, dai=.4); phao_giay(p, .5, ((322.6, -5.2, .5), (319, -5.2, .5)))
    p.may_dung(V(321.9, .6, 1.2), V(320.45, -3.02, 1), 34, tu=0, den=1)

    # 12 - 22: nhảy, 120 nhịp một phút
    banh.di(.94, s=322.2, ngang=-1.2, den=1.18, quay_mat=False); banh.quay(.9, goc=0, trong=.1)      # nhảy phắt lên vị trí dẫn đầu đúng lúc cắt máy
    for x in nhom: x.cam_xuc(.9, 'vui')
    p.nhay('nhay_vui', [ech, rb, cut, bong], t=1, den=7, nhac=NHIP); p.nhay('an_mung', [ech, rb, cut, bong], t=7, den=11.5, nhac=NHIP)
    for x in (banh, qua): x.lam(1, MUA_1, bpm=120, den=7, vao=.15, ra=.1); x.lam(7, MUA_2, bpm=120, den=11.5, vao=.1)
    ech.di(7.1, s=321.5, ngang=0, den=8.6, quay_mat=False); rb.di(7.1, s=320.9, ngang=4.1, den=8.6, quay_mat=False)      # dời chỗ lúc khuất hình, để cú 14 thấy mặt Bóng Bay và Gió
    for x in (bo, gio): x.cam_xuc(.8, 'cuoi')
    bo.lac_lu(1, 4.8); bo.nhay(5, cao=.5, doc=False); bo.lac_lu(6, 11); gio.lac_lu(1, 8.8); gio.nhay(9, cao=.5, doc=False); gio.lac_lu(10, 11)
    for t, x in ((1, bo), (3, gio), (7.2, bo), (9.2, gio)): x.bieu_tuong(t+.3, 'not_nhac')
    p.hieu_ung(1, 'bong_bong', dai=10)
    phao_giay(p, 1, ((317, 5, .5), (317, -5, .5)), 1.7); phao_giay(p, 5, ((317.5, -5, .4), (317.5, 5, .4)), 1.8); phao_giay(p, 9, ((316, 5.2, .5), (315.5, -3, .5)), 1.6)
    p.am('coi_vui', 3, nv=gio, to=.6); p.am('ech_keu', 3.5, nv=ech, to=.6); p.am('boing', 5, nv=bo, to=.7); p.am('coi_xe', 7, nv=bo, toc=1.5, to=.6); p.am('coi_xe', 7.5, nv=bo, toc=1.5, to=.6); p.am('robot_noi', 9.5, nv=rb, to=.6); p.am('reo_ho', 9, to=.6)
    g = trong_xe(p, 319, -3)
    p.may_theo(bo, lech=g(327.6, -.5, 1.35), lech2=g(326.8, -.2, 1.25), nhin=g(320.6, .05, 1.3), tieu_cu=30, tu=1, den=3); p.mo_nen(1, 3, 0)
    p.may_theo(bo, lech=g(325.2, -3.5, 1.2), lech2=g(325.8, -2.1, 1.15), nhin=g(320.7, -.35, 1.25), tieu_cu=29, tu=3, den=5); p.mo_nen(3, 5, 0)
    p.may_dung(V(326, -.15, .55), V(321, 0, 1.5), 26, tu=5, den=7)
    p.may_dung(V(324.3, -3.3, 1.1), V(320.6, -1.72, 1.05), 29, tu=7, den=9)
    p.may_dung(V(325.3, 2.2, 1.25), V(320.5, 1.85, 1.1), 27, tu=9, den=11)


# ───────── 22 - 26: cả nhóm quây quanh, áp má ─────────
def ap_ma(p):
    V = p.ven_duong; p.mau_sac(0, 'vui')
    bo = bo_ti(p, 319, -.75); gio = p.them('gio', s=313.5, lan=2.9, toc_do=0)
    banh = p.dien_vien(BANH_TAT, s=320, ngang=.35)
    ech = p.dien_vien(ECH, s=316.3, ngang=-3); ech.len_xe(0, bo, 'sau'); rb = p.dien_vien(ROBOT, s=317, ngang=2.65); cut = p.dien_vien(CUT, s=317.5, ngang=-2.6); qua = p.dien_vien(QUA, s=317.8, ngang=1.6); bong = p.dien_vien(BONG, s=315.7, ngang=-1.75, co=1.3)
    ban = (ech, rb, cut, qua, bong)
    for x in (*ban, banh): x.cam_xuc(0, 'vui')
    bo.cam_xuc(0, 'cuoi', trong=.01); gio.cam_xuc(0, 'cuoi'); bo.lac_lu(0, 1.9); gio.lac_lu(0, 2.9)
    p.nhay('an_mung', [*ban[1:], banh], t=0, den=2, nhac=NHIP); ech.lam(0, [(0, dict(tay='giơ cao, xoè')), (1, dict(tay='trước cao, nắm'))], bpm=120, den=2, vao=.1)
    p.hieu_ung(0, 'bong_bong', dai=4); phao_giay(p, 0, ((315.5, 4.8, .5), (315.5, -4.8, .5)), 2); phao_giay(p, 2, ((315.5, 4.6, .5), (315.5, -4.6, .5)), 2)
    g = trong_xe(p, 319, -.75)
    p.may_theo(bo, lech=g(324, .9, 1.85), lech2=g(322.9, -3.4, 1.7), nhin=g(318.5, .1, 1.1), tieu_cu=30, tu=0, den=2); p.mo_nen(0, 2, 0)
    # 24 - 26: áp má; đúng 25 là dáng cuối
    for i, x in enumerate(ban): x.lam(2, [(0, dict(tay='giơ cao, 80%, nắm', hong=(0, 0, -.08))), (1, dict(tay='giơ cao, xoè', hong=(0, 0, 0))), (6, dict(tay='giơ cao, xoè', hong=(0, 0, 0)))], bpm=120, den=5, vao=.2); x.cam_xuc(2, 'vui')
    OM = dict(tay_P='ra sau', tay_T='buông', than='nghiêng phải 9', dau='nghiêng phải 7, ngửa 12')
    banh.lam(2, [(0, dict(tay='trước thấp')), (2, OM), (6, OM)], bpm=120, den=5, vao=.2); banh.cam_xuc(2.2, 'cuoi')
    bo.dat(2.3, nghieng=0, chui=0, nhin_x=0); bo.dat(3, nghieng=.1, nhin_x=.25, ham=.1, nham_mat=.1, cuoi=1); bo.dat(4, nghieng=.1, nhin_x=.25, nham_mat=.1)
    bo.bieu_tuong(2.9, 'tim', to=1.2, dai=2); banh.bieu_tuong(3.1, 'tim', dai=2)
    p.am('cuoi', 2.1, nv=banh, to=.8); p.am('coi_xe', 3, nv=bo, toc=1.5, to=.6)
    p.may_theo(bo, lech=(.95, -4.4, 1.25), lech2=(.85, -3.75, 1.2), nhin=(.45, 0, 1), tieu_cu=33, tu=2, den=4)
    bo.khuon_mat = lambda t: [(V(320.2, -.08, .82), 1.05)]      # vòng tròn ôm cả hai mặt: tâm ở chỗ hai má chạm nhau
    p.chuyen(4, 'tron', trong=.5, tam=bo)
