"""Phim 4 giây để thử gói nhẹ: một người, một xe, có lời nói và nhạc, ở bối cảnh mẫu."""
from phim import Phim


def tao():
    p = Phim('mau_pho_tet', giay=4)
    na = p.dien_vien('be_na', s=228, ngang=1.2, quay=180)
    lam = p.them('lam_lam', s=216, lan=-1.4, toc_do=4)
    p.nhac('nhac_vui', to=.3)
    na.cam_xuc(0, 'cuoi')
    na.noi(.4, 'Chào Lam Lam!')
    lam.noi(2.1, 'Chúc mừng năm mới!')
    p.quay('ngang_mat', na, tu=0, den=2, co='trung')
    p.quay('ngang_mat', lam, tu=2, den=4, co='trung')
    return p
