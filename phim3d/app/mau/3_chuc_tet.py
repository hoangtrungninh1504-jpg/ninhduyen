"""Mẫu 3, CHÚC TẾT, 12 giây, khung ngang.
Một câu: Rồng con xúng xính ra phố khoe với ông buýt già, được ông mừng tuổi bằng một lời khen.
Đáng nhớ nhất: giây 8,2, hai ông cháu cụng vè nhau giữa pháo giấy, rồi Rồng quay sang chúc người xem.
"""
# CÚ 1 | 0-2.5 | toàn cảnh | từ trên cao hạ xuống | Phố Tết rực rỡ, Rồng con nhảy cẫng
# CÚ 2 | 2.5-5.2 | trung cảnh | tiến vào | Ông buýt già cười hiền, khen cháu
# CÚ 3 | 5.2-7.3 | cận mặt | ngang tầm mắt | Rồng con lễ phép chúc ông
# CÚ 4 | 7.3-9.3 | toàn thân | cả hai cùng khung | Hai ông cháu cụng vè, pháo giấy tung bay
# CÚ 5 | 9.3-12 | trung cảnh | tiến vào chậm | Rồng con nhìn thẳng, chúc Tết cả nhà
from phim import Phim


def tao():
    p = Phim('mau_pho_tet', giay=12)
    rong = p.them('mau_rong', s=22, lan=-2, toc_do=4)
    ong = p.them('mau_ong_buyt', s=22, lan=2, toc_do=4)
    rong.cam_xuc(0, 'cuoi', trong=.1); ong.cam_xuc(0, 'cuoi', trong=.1)
    p.mau_sac(0, 'am')

    rong.nhay(.7, cao=.5, doc=False)                             # có động tác ngay trong giây đầu
    rong.nhay(1.7, cao=.35, doc=False)
    ong.dat(0, nhin_x=-.7); rong.dat(0, nhin_x=.1)

    ong.noi(2.9, 'Năm mới, cháu ngoan nhé!', toc=3.8)            # xong 4,8
    rong.dat(2.5, nhin_x=.1); rong.dat(2.8, nhin_x=.8)
    rong.noi(5.6, 'Cháu chúc ông khỏe ạ!', toc=4.6)              # xong 7,0
    rong.dat(5.4, trong=.3, dau_xoay=.5); rong.dat(5.9, trong=.3, dau_gat=1); rong.dat(6.9, trong=.3, dau_gat=0)   # cúi đầu lễ phép
    rong.chop(7.05); ong.chop(5.0)

    rong.cham_ve(ong, 8.2)                                       # chạy song song, cùng mét đường thì mới cụng được
    p.hieu_ung(8.25, 'phao_giay', tai=rong, to=2)

    ong.toc(8.8, 4); ong.toc(9.6, 1)                             # ông lùi lại sau, nhường hình cho cháu
    rong.dat(8.9, trong=.3, dau_xoay=0)
    rong.dat(9.0, nhin_x=.8); rong.dat(9.4, nhin_x=.35)          # quay sang người xem rồi mới nói
    rong.noi(9.6, 'Chúc mừng năm mới cả nhà!', toc=4.8, luc=1.1)   # xong 11,1
    for i in range(6): rong.dat(10.8+i*.2, duoi_vay=(-1)**i)     # vẫy đuôi mừng
    rong.lac_lu(11.2, 12)

    p.quay('cau_xuong', rong, tu=0, den=2.5)
    p.quay('day_vao', ong, tu=2.5, den=5.2, co=('toan', 'trung'))
    p.quay('ngang_mat', rong, tu=5.2, den=7.3, co='can')
    p.quay('hai_nguoi', [rong, ong], tu=7.3, den=9.3)
    p.quay('day_vao', rong, tu=9.3, den=12, co=('trung', 'can'), manh=.6)
    p.chuyen(12, 'tron', trong=.5)                               # vòng tròn khép vào mặt Rồng, sau khi đã nói xong
    return p
