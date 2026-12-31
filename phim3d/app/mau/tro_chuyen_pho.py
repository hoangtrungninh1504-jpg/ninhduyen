"""Mẫu 2: hai xe trò chuyện trên phố. Lam Lam hỏi đường, Bác Buýt chỉ giúp. 10 giây, 4 cú máy."""
from phim import Phim

# CÚ 1 | 0-2.8 | hai nhân vật | chạy phía trước | Lam Lam chạy cạnh Bác Buýt, hỏi đường tới chợ hoa
# CÚ 2 | 2.8-6.4 | trung cảnh | ngang tầm mắt | Bác Buýt hiền hậu chỉ đường
# CÚ 3 | 6.4-8.2 | cận mặt | tiến vào | Lam Lam vui mừng cảm ơn
# CÚ 4 | 8.2-10 | toàn thân | lùi ra | Bác Buýt dặn đi cẩn thận

def tao():
    p = Phim('pho', giay=10)
    lam = p.them('lam_lam', s=30, lan=-1.9, toc_do=5)     # bên phải đường
    bac = p.them('bac_buyt', s=30, lan=1.9, toc_do=5)     # bên trái Lam Lam

    # Nhìn nhau: xe ở làn trái (+X) thì nhìn sang +1, xe ở làn phải thì nhìn sang -1
    lam.dat(0, nhin_x=.8); bac.dat(0, nhin_x=-.6)

    lam.cam_xuc(0, 'ngac_nhien', trong=.1)
    bac.cam_xuc(0, 'thuong', trong=.1)
    lam.noi(.4, 'Bác ơi, chợ hoa ở đâu ạ?', toc=4.8)       # xong khoảng 2,6
    bac.chop(2.0)

    bac.cam_xuc(2.8, 'cuoi')
    bac.noi(3.2, 'Qua ngã tư, rẽ phải là tới cháu nhé.', toc=4)   # xong khoảng 6,3

    lam.cam_xuc(6.2, 'cuoi')
    lam.noi(6.8, 'Cháu cảm ơn bác!', toc=4.8)
    lam.chop(8.3)
    bac.noi(8.3, 'Đi cẩn thận!', toc=4)

    p.quay('hai_nguoi', [lam, bac], tu=0)             # ai, ở đâu
    p.quay('ngang_mat', bac, tu=2.8, co='trung')      # người trả lời
    p.quay('day_vao', lam, tu=6.4, co=('trung', 'can'))         # niềm vui: tiến vào
    p.quay('keo_ra', bac, tu=8.2, co=('trung', 'toan'))         # lời dặn cuối, lùi ra kết
    return p
