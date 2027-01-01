from phim import Phim
def tao():
    p = Phim('mau_rung_thu', giay=7.5)
    n = p.doi_hinh(['Chó Đốm', 'Ngựa Nâu', 'Lợn Ủn Ỉn', 'Sói Rừng'], s=200, ngang=0, kieu='so_le', cach=1.6, quay=180)
    for x in n: x.cam_xuc(0, 'vui')
    p.quay('hai_nguoi', [n[0], n[-1]], tu=0.0, den=1.5, co='toan')
    p.quay('day_vao', n[1], tu=1.5, den=3.0, co=('trung', 'can'))
    p.quay('ngang_mat', n[0], tu=3.0, den=4.5, co='toan')
    p.quay('hai_nguoi', [n[1], n[2]], tu=4.5, den=6.0, co='can')
    p.quay('cau_xuong', n[1], tu=6.0, den=7.5)
    return p
