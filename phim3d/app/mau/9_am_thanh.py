"""Mẫu 9, NHIỀU TIẾNG ĐỘNG, 10 giây, khung ngang. Người dùng xin còi, phanh, tiếng mèo.
Một câu: Gió phóng ẩu bị Lam Lam bóp còi gọi giật lại, vì phía trước có mèo con.
Đáng nhớ nhất: giây 6, hai xe đứng im phăng phắc, chỉ nghe một tiếng meo.
"""
# CÚ 1 | 0-2 | toàn thân | xe vút qua máy | Gió phóng vèo qua phố
# CÚ 2 | 2-4.9 | trung cảnh | máy cầm tay | Lam Lam bóp còi, hét dừng lại
# CÚ 3 | 4.9-6.8 | cận mặt | phóng nhanh vào | Gió phanh cháy lốp, nghe tiếng mèo kêu
# CÚ 4 | 6.8-10 | toàn thân | cả hai cùng khung | Hai bạn thở phào nhìn nhau cười
from phim import Phim


def tao():
    p = Phim('pho', giay=10)
    lam = p.them('lam_lam', s=130, lan=-1.7, toc_do=12)
    gio = p.them('gio', s=87, lan=1.7, toc_do=20)

    # Âm chưa có sẵn thì tạo: hai nốt chuông xe, nốt sau cao hơn
    p.tao_am('tinh_tang', {'loai': 'tu_do', 'gia_tri': {'dai': 1.4, 'vang': .2, 'lop': [
        {'song': 'chuong', 'dai': .8, 'tan_so': 880, 'tat': .3},
        {'song': 'chuong', 'bat_dau': .16, 'dai': 1.2, 'tan_so': 1320, 'tat': .4}]}})
    p.nhac('nhac_vui', to=.25)                                   # tự nhỏ lại khi có người nói
    p.tu_dong(dong_co=True, phanh=True, vut=True)                # tiếng máy theo tốc độ, phanh, vụt qua khớp với hình

    gio.cam_xuc(0, 'cuoi', trong=.1); lam.cam_xuc(0, 'so', trong=.1); lam.dat(0, nhin_x=.7)
    p.am('coi_xe', 2.2, nv=lam); lam.dat(2.2, nhun=0); lam.dat(2.3, nhun=.1); lam.dat(2.5, nhun=0)      # còi kêu thì xe cũng nảy

    # Câu sau luôn tính từ giây nói xong thật của câu trước
    het = lam.noi(3, 'Dừng lại, có mèo con kìa!', luc=1.3)       # xong 4,9
    lam.toc(4.5, 12); lam.toc(5.6, 0)
    gio.phanh(5, trong=.8); gio.giat_minh(5.05)
    p.am('meo_keu', 6)                                           # mèo ở ngoài hình, chỉ cần nghe tiếng
    gio.dat(6.1, trong=.2, nhin_x=0, nhin_z=-.6)

    xong = gio.noi(max(7.1, het+.4), 'Ôi, may quá!')
    lam.cam_xuc(6.8, 'cuoi'); gio.cam_xuc(xong, 'cuoi'); gio.dat(6.9, trong=.2, nhin_x=-.8, nhin_z=0)
    p.am('tinh_tang', xong+.4); lam.bieu_tuong(xong+.4, 'tim')
    lam.chop(5.9); gio.chop(xong+.5)

    p.quay('vut_qua', gio, tu=0, den=2)
    p.quay('cam_tay', lam, tu=2, den=4.9)
    p.quay('zoom_nhanh', gio, tu=4.9, den=6.8, co='can')
    p.quay('hai_nguoi', [lam, gio], tu=6.8, den=10)
    return p
