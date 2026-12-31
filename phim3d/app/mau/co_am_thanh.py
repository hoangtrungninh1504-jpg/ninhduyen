"""Mẫu 5: cảnh có âm thanh. Gió phóng tới, Lam Lam bóp còi, cả hai phanh gấp vì mèo con rồi cười. 10 giây, 3 cú máy."""
from phim import Phim


def tao():
    p = Phim('pho', giay=10)
    lam = p.them('lam_lam', s=130, lan=-1.7, toc_do=12)
    gio = p.them('gio', s=95, lan=1.7, toc_do=20)

    # Âm chưa có sẵn thì tạo: hai nốt chuông xe, nốt sau cao hơn
    p.tao_am('tinh_tang', {'loai': 'tu_do', 'gia_tri': {'dai': 1.4, 'vang': .2, 'lop': [
        {'song': 'chuong', 'dai': .8, 'tan_so': 880, 'tat': .3},
        {'song': 'chuong', 'bat_dau': .16, 'dai': 1.2, 'tan_so': 1320, 'tat': .4}]}})
    p.nhac('nhac_vui', to=.25)                       # tự nhỏ lại khi có người nói
    p.tu_dong(dong_co=True, phanh=True, vut=True, nen=True)     # tiếng máy theo tốc độ, phanh, vụt qua, phố xá

    # Nhịp 1 (0-3): Gió vụt qua máy, Lam Lam bóp còi
    gio.cam_xuc(0, 'cuoi', trong=.1); lam.cam_xuc(0, 'so', trong=.1)
    p.am('coi_xe', 2.2, nv=lam)

    # Nhịp 2 (3-6,4): hét xong thì cả hai phanh gấp. Câu sau luôn tính từ giây nói xong thật của câu trước
    het = lam.noi(3.2, 'Dừng lại, có mèo con kìa!', luc=1.3)
    lam.toc(4.6, 12); lam.toc(5.6, 0)
    gio.toc(4.2, 20); gio.toc(5.6, 0)
    gio.cam_xuc(4.4, 'ngac_nhien')

    p.am('meo_keu', 5.9, to=.8)                      # mèo ở ngoài hình, chỉ cần nghe tiếng

    # Nhịp 3 (6,4-10): hoàn hồn, cười, chuông vui đúng lúc cười
    xong = gio.noi(max(6.9, het+.4), 'Ôi, may quá!')
    lam.cam_xuc(6.4, 'cuoi'); gio.cam_xuc(xong, 'cuoi')
    p.am('tinh_tang', xong+.4)
    lam.chop(5.9); gio.chop(xong+.5)

    p.may_dung(p.ven_duong(128, 5, 1.2), gio, tieu_cu=28, tu=0, den=2)
    p.may_theo(lam, lech=(1.4, -5.8, 1.3), nhin=(0, -.8, 1.05), tieu_cu=35, tu=2, den=6.2)
    p.may_theo(gio, lech=(-2.6, -5, 1.3), nhin=(0, 0, .8), tieu_cu=32, tu=6.2, den=10)
    return p
