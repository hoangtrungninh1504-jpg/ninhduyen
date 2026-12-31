"""Mẫu 15 giây ĐUA XE TẾT: Hổ và Rồng mải giành nhau, bé Kem Dâu chạy sau cùng lại về nhất.
Dùng món tự tạo (nv_..., bc_...): công thức nằm ở dua_xe_tet.json. Việc khác thì thay bằng mã có trong lời nhắc,
hoặc nhân vật, bối cảnh có sẵn: bối cảnh 'pho', Rồng -> 'soi', Kem Dâu -> 'lam_lam'."""
from phim import Phim


def tao():
    p = Phim('bc_7e0a03', giay=15)
    ho = p.them('ho', s=215, lan=-2.1, toc_do=14)
    rong = p.them('nv_7e0a01', s=226, lan=2.3, toc_do=14)
    kem = p.them('nv_7e0a02', s=190, lan=-2.1, toc_do=15.5)
    ho.cam_xuc(0, 'gian'); rong.cam_xuc(0, 'cuoi'); kem.cam_xuc(0, 'cuoi')
    p.mau_sac(0, 'ruc_ro')

    # 0 - 1,3: rồng bay qua đầu máy quay, hổ bay theo sát ngay bên cạnh, tên phim hiện trên trời
    rong.nhay(0, cao=2.3); ho.nhay(.45, cao=1.7)
    p.chu(.45, 'ĐUA XE TẾT!', cho=(.55, .62), dai=1.5, to=.72)
    p.may_dung(p.ven_duong(236.4, 1.7, .45), p.ven_duong(229, .5, 2.4), 22, tu=0, den=1.3)

    # 1,3 - 3,05: hổ quát thẳng vào máy
    ho.noi(2, 'Ta về nhất!', toc=5, luc=1.3)
    p.may_theo(ho, lech=(2, -10.6, 1.2), lech2=(1.9, -7.2, 2), nhin=(0, -.6, 2.3), tieu_cu=30, tu=1.3, den=3.05)

    # 3,05 - 4,3: phụt lửa, máy vòng từ hông ra đuôi
    ho.tang_toc(3, dai=.9, them=5); p.chu(3.3, 'VÚT!', kieu='vut', cho='tren_trai', dai=.8, to=.8)
    p.may_theo(ho, lech=(7.6, -3.5, .8), lech2=(5.6, 8, 2.2), nhin=(0, .4, 1.7), tieu_cu=24, tu=3.05, den=4.3)

    # 4,3 - 5,4: rồng trượt đuôi vào vòng xoay
    rong.truot(4.4, 'trai', dai=1.2, goc=.8); rong.noi(4.4, 'Còn lâu nhé!', toc=5)
    p.may_theo(rong, lech=(7, -2.5, .8), lech2=(4.4, -8.2, 1.4), nhin=(0, .3, 1.7), tieu_cu=24, tu=4.3, den=5.4)

    # 5,4 - 7,2: khoảng lặng, bé Kem lạch bạch phía sau
    kem.noi(5.7, 'Chờ em với!', toc=4.4); kem.cam_xuc(5.5, 'buon'); kem.bieu_tuong(6.3, 'mo_hoi')
    p.may_theo(kem, lech=(2, -5.6, 1.3), lech2=(1.1, -4.8, 1.4), nhin=(0, -.6, 1.25), tieu_cu=36, tu=5.4, den=7.2)

    # 7,2 - 8,25: hổ đuổi kịp, hai bên lườm nhau
    ho.toc(6.3, 14); ho.toc(7.2, 22); ho.toc(8, 14)
    ho.dat(7.3, nhin_x=.8); rong.dat(7.3, nhin_x=-.8); ho.cam_xuc(7.2, 'gian'); rong.cam_xuc(7.2, 'nham_hiem')
    p.may_theo(rong, lech=(-6.4, -12, 2.6), lech2=(-5.6, -10.6, 1), nhin=(-2.1, -.3, 1.8), tieu_cu=26, tu=7.2, den=8.25)

    # 8,25 - 10,2: máy lao vào, cụng vè, nổ, hất văng, quay chậm, giật lùi, cả hai quay tít
    ho.cham_ve(rong, 8.6); p.hieu_ung(8.62, 'no', tai=ho, to=1.3, lech=(2.1, .4, 1.6)); p.hieu_ung(8.66, 'phao_giay', tai=ho, to=2, lech=(2.1, 0, 2.6))
    p.cham_lai(8.68, .6, .3); p.chu(8.74, 'BÙM!', cho='tren_trai', mau='do', dai=.9)
    ho.toc(8.7, 14); rong.toc(8.7, 14); ho.toc(9.4, 5); ho.toc(10.3, 0); rong.toc(9.4, 14); rong.toc(10.3, 0)      # rồng trôi xa hơn 4 m để hai xe quay không quệt đuôi
    ho.doi_lan(9.35, -3, trong=.7); rong.doi_lan(9.35, 3, trong=.7); ho.xoay(9.55, -1); rong.xoay(9.55, 1)
    p.may_theo(ho, lech=(6.8, -10.5, .8), lech2=(4.6, -7.4, .7), nhin=(2.1, 0, 1.9), tieu_cu=24, tu=8.25, den=8.66)
    p.may_theo(ho, lech=(4.6, -7.4, .7), lech2=(5.4, -15.5, 1.6), nhin=(2.1, 0, 2.2), tieu_cu=24, tu=8.66, den=10.2)

    # 10,2 - 10,85: hai anh say xe, mắt đảo, người lảo đảo
    for x, c in ((ho, 1), (rong, -1)):
        x.cam_xuc(9.9, 'ngac_nhien'); x.bieu_tuong(10.2, 'sao')
        for i in range(8): x.dat(9.9+i*.25, nhin_x=c*(-1)**i, nhin_z=.6*(-1)**(i//2), nghieng=.17*c*(-1)**(i//2), ham=.35)
        x.dat(12, nghieng=0, nhin_x=0, nhin_z=0, ham=0)
    p.may_theo(rong, lech=(-3, -9.5, .9), lech2=(-2.4, -8.6, 1), nhin=(-2.4, 1, 2.3), tieu_cu=22, tu=10.2, den=10.85)

    # 10,85 - 11,75: máy thấp sát đất trước mũi Kem, lọt qua khe giữa hai anh
    kem.doi_lan(8.4, 0, trong=1.2); kem.cam_xuc(9.5, 'cuoi'); kem.tang_toc(10.5, dai=1.1, them=6); p.hieu_ung(10.85, 'vach_toc', dai=.9)
    p.may_theo(kem, lech=(.6, -4.4, .6), lech2=(-.6, -4.8, .7), nhin=(0, 0, 1.35), tieu_cu=22, tu=10.85, den=11.75)

    # 11,75 - 12,8: nhảy qua vạch đích
    kem.nhay(12.05, cao=1.3, doc=False); kem.toc(12.2, 15); kem.toc(13.1, 0)
    p.chu(12.05, 'VỀ NHẤT!', cho='tren_trai', mau='hong', dai=.75, to=.75)
    for x, l, v in ((ho, -2.6, 17), (rong, 2.6, 13)): x.toc(11.4, 0); x.toc(12, v); x.toc(12.4, v); x.toc(13.3, 0); x.cam_xuc(12, 'cuoi'); x.doi_lan(11.7, l, trong=1)
    p.may_dung(p.ven_duong(388, -4, .45), kem, 40, tu=11.75, den=12.8)

    # 12,8 - 15: cả ba nhún nhảy lệch nhịp, cùng nhảy lên chúc Tết
    for x, t in ((kem, 13.1), (ho, 13.2), (rong, 13.35)): x.lac_lu(t, 14.15); x.nhay(t+1.1, cao=.8, doc=False)
    p.hieu_ung(12.9, 'phao_giay', tai=kem, to=1.5, lech=(-4.6, -1, .3)); p.hieu_ung(13.05, 'phao_giay', tai=kem, to=1.5, lech=(4.6, -1, .3)); rong.bieu_tuong(14, 'tim')
    p.chu(13.1, 'CHÚC MỪNG NĂM MỚI!', kieu='no', cho=(0, -.8), dai=2.3, to=.9)
    p.may_theo(kem, lech=(1.6, -6.2, .8), lech2=(0, -8, 1.7), nhin=(0, 0, 1.9), tieu_cu=23, tu=12.8, den=15)
    return p
